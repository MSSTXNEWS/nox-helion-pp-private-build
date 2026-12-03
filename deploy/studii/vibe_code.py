# -*- coding: utf-8 -*-
"""Инженерная студия (канон): NX10-B07*, V10E-10-01..07, C10G-KV9Z1XDCQYZQ-*. stdlib, синтетика, веса не нужны.
Живые части (Windows UIA, реальный предпросмотр, SWE-bench Verified) = HOLD с тегом в canon_progress.md; здесь логика приёмки/контрактов."""
import hashlib, json, os, re, statistics, subprocess, sys, tempfile, time, uuid
from common import ban, hold, trace

# ===== NX10-B07: закрытая регрессия =====
def run_py(files, test, timeout=20):
    """Изолированное окружение на задачу: tmp-каталог, python -E -s (пустой tmp-каталог), без сети по смыслу. -> (rc, out)."""
    with tempfile.TemporaryDirectory() as d:
        for p, c in files.items():
            os.makedirs(os.path.dirname(os.path.join(d, p)) or d, exist_ok=True)
            with open(os.path.join(d, p), "w", encoding="utf-8") as fh: fh.write(c)
        with open(os.path.join(d, "_t.py"), "w", encoding="utf-8") as fh: fh.write(test)
        try: r = subprocess.run([sys.executable, "-E", "-s", "_t.py"], cwd=d, capture_output=True, text=True, timeout=timeout); return r.returncode, (r.stdout + r.stderr)[-400:]
        except subprocess.TimeoutExpired: return 124, "timeout"
def split_corpus(tasks):
    """B07-01: калибровочные (public) отдельно от закрытых (own); у каждой — красный исходный тест и независимый closed-тест подготовлен ДО решателя."""
    pub = [t for t in tasks if t["source"] == "public"]; own = [t for t in tasks if t["source"] == "own"]; bad = []
    for t in tasks:
        rc, _ = run_py(t["files"], t["red_test"])
        if rc == 0: bad.append(t["id"])                              # тест не красный -> задача негодна
    return dict(calibration=pub, closed=own, not_red=bad, ok=not bad and len(own) >= 1)
def evaluate(tasks, solver):
    """B07-02: solver(task)->{path: new_content}|None. Принятие: red-тест зелёный И сохранённые сценарии (neighbor) зелёные И closed зелёный.
    ложное принятие = красный closed/neighbor при зелёном red; новая регрессия = принятый патч ломает neighbor."""
    res = dict(accepted=[], false_accept=[], regressions=[], unsolved=[]); 
    for t in tasks:
        patch = solver(t)
        if not patch: res["unsolved"].append(t["id"]); continue
        f = {**t["files"], **patch}; red = run_py(f, t["red_test"])[0] == 0
        if not red: res["unsolved"].append(t["id"]); continue
        nb = all(run_py(f, n)[0] == 0 for n in t.get("neighbor_tests", [])); cl = run_py(f, t["closed_test"])[0] == 0
        if nb and cl: res["accepted"].append(t["id"])
        else:
            res["false_accept"].append(t["id"])
            if not nb: res["regressions"].append(t["id"])
    own = [t for t in tasks if t["source"] == "own"]
    res["by_source"] = {s: sum(i in res["accepted"] for i in [t["id"] for t in tasks if t["source"] == s]) for s in ("public", "own")}
    res["gate"] = dict(solved=len(res["accepted"]), need=14, false_accepts=len(res["false_accept"]), new_regressions=len(res["regressions"]))
    res["pass"] = len([i for i in res["accepted"] if i in [t["id"] for t in own]]) >= 14 and not res["false_accept"] and not res["regressions"]
    return res
def synth_tasks(n_own=20, n_pub=20):
    """Синтетика для проверки измерителя (не SWE-bench!). Баг: add(a,b) вычитает; соседний сценарий: sub() нужен рабочим."""
    T = []
    for i in range(n_own + n_pub):
        src = "own" if i < n_own else "public"; k = i + 1
        files = {"m.py": f"def f(a,b):\n    return a - b - {k}\n\ndef g(a):\n    return a * {k}\n"}
        T.append(dict(id=f"{src[:1].upper()}{i:02d}", source=src, files=files, red_test=f"from m import f\nassert f(2,3)=={5}+0 or f(2,3)==5\nassert f(2,3)==5\n",
                      closed_test="from m import f\nassert f(10,1)==11\nassert f(0,0)==0\n", neighbor_tests=[f"from m import g\nassert g(2)=={2 * k}\n"], good_fix=f"def f(a,b):\n    return a + b\n\ndef g(a):\n    return a * {k}\n",
                      bad_fix=f"def f(a,b):\n    return 5 if (a,b)==(2,3) else a - b\n\ndef g(a):\n    return a * {k} + 1\n"))
    return T

# ===== V10E-10-01: голосовая правка =====
class VoiceEdit:
    def __init__(s, ctx): s.ctx = None; s.snap = None; s.intents = {}; s.final_seen = set(); s.partial = None; s.begin(ctx)
    def begin(s, ctx):
        """в момент НАЧАЛА реплики фиксируем контекст; смена вкладки потом на него не влияет."""
        s.snap = json.loads(json.dumps(ctx))
    def partial_hint(s, cands, symbol_name):
        m = [c for c in cands if c["symbol"] == symbol_name]
        s.partial = m[0] if len(m) == 1 else None; return dict(highlight=s.partial, ambiguous=m if len(m) > 1 else [])
    def finalize(s, segment_id, text, cands=()):
        """Только окончательная реплика создаёт intent_id; дубль финального сегмента — тот же intent; «нет, N» отменяет предыдущую версию."""
        if segment_id in s.final_seen: return s.intents[segment_id]
        s.final_seen.add(segment_id); sel = s.snap.get("selection"); tgt = sel or s.partial
        sym = [c for c in cands if c["symbol"] == s.snap.get("symbol")]
        if not tgt and len(cands) > 1: out = dict(status="ASK", options=list(cands)[:2], reason="омоним: две цели")
        else:
            val = _last_number(text); out = dict(status="OK", intent_id="int-" + hashlib.sha1((segment_id + text).encode()).hexdigest()[:10], base_sha=s.snap["base_sha"], file=s.snap["file"], symbol=s.snap["symbol"], value=val, supersedes=[i["intent_id"] for i in s.intents.values() if i.get("status") == "OK" and i.get("symbol") == s.snap["symbol"] and i.get("task") == s.snap.get("task")], task=s.snap.get("task"))
            for i in s.intents.values():
                if i.get("status") == "OK" and i["intent_id"] in out["supersedes"]: i["status"] = "SUPERSEDED"
        s.intents[segment_id] = out; return out
_NUMW = dict(zip("ноль один два три четыре пять шесть семь восемь девять десять пятнадцать двадцать тридцать сорок пятьдесят шестьдесят сто".split(), [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 20, 30, 40, 50, 60, 100]))
def _last_number(t):
    """«задержку пятнадцать, нет, пятьдесят» -> 50 (поправка перекрывает)."""
    t = t.lower(); parts = re.split(r"\b(?:нет|не то|точнее|вернее)\b", t); seg = parts[-1]
    m = re.findall(r"\d+", seg) or [str(_NUMW[w]) for w in re.findall(r"[а-яё]+", seg) if w in _NUMW]
    if not m and len(parts) > 1: return _last_number(" ".join(parts[:-1]))
    return int(m[-1]) if m else None
def apply_intent(files, intent):
    """Применяет к первоначально выбранному символу: <symbol>_delay = N. Единственная правка."""
    f = dict(files); src = f[intent["file"]]; rx = re.compile(r"(%s\s*=\s*)(\d+)" % re.escape(intent["symbol"] + "_delay")); f[intent["file"]] = rx.sub(lambda m: m.group(1) + str(intent["value"]), src, count=1); return f

# ===== V10E-10-02: приёмка Windows-экрана =====
def accept_window(fx):
    """fx: renders(bool, снимок окна), uia: {tab_reachable, automation_id, name}, file_saved(bool), env{scale,locale,exe_sha}. Различает три фикстуры."""
    miss = []
    if not fx.get("renders"): miss.append("снимок окна: экран не отрисован")
    if not fx.get("uia", {}).get("automation_id"): miss.append("UIA: нет AutomationId")
    if not fx.get("uia", {}).get("tab_reachable"): miss.append("UIA: кнопка недостижима с клавиатуры")
    if not fx.get("file_saved"): miss.append("конечный результат: файл не сохранён")
    env = fx.get("env", {}); need = [k for k in ("scale", "locale", "exe_sha") if not env.get(k)]
    if need: miss.append("нет среды: " + ",".join(need))
    return dict(accepted=not miss, missing=miss, evidence=dict(window_png=bool(fx.get("renders")), uia_tree=bool(fx.get("uia")), env=env))
def windows_live(): return hold("HOLD:windows-vm — UI Automation/снимок окна требуют живой Windows-стенд; accept_window() проверяет только логику свидетельств")

# ===== V10E-10-03: совместный эффект параллельных патчей =====
def combined_tree(base, patches):
    t = dict(base)
    for p in patches: t.update(p["files"])
    return t
def integrate(base, patches, contract_checks, e2e):
    """Временное объединённое дерево; повтор контрактных проверок вместе со сквозным. Отдельно каждый зелёный, вместе красный -> блок."""
    solo = {p["id"]: [run_py(combined_tree(base, [p]), c)[0] == 0 for c in contract_checks] for p in patches}
    tree = combined_tree(base, patches); both = [run_py(tree, c)[0] == 0 for c in contract_checks]; e = run_py(tree, e2e)[0] == 0
    return dict(solo_green={k: all(v) for k, v in solo.items()}, combined_contracts=both, e2e=e, merge_ok=all(both) and e, tree_sha=hashlib.sha256(json.dumps(tree, sort_keys=True).encode()).hexdigest()[:12],
                rebuild_on=["target_branch_change", "patch_excluded"])

# ===== V10E-10-04: правка в предпросмотре =====
def bind_element(dom, node_id):
    n = dom[node_id]; shared = sum(1 for x in dom.values() if x.get("component") == n.get("component")) 
    return dict(route_id=n["route"], component=n["component"], symbol=n.get("symbol"), instance=node_id, instances_of_component=shared, scope="instance" if shared > 1 else "component")
def preview_style(dom, node_id, prop, value, media=None):
    """Быстрый стиль: только экземпляр + media-запрос; ничего вне его не меняется; доступное имя и порядок фокуса сохраняются."""
    b = bind_element(dom, node_id); d2 = json.loads(json.dumps(dom)); d2[node_id].setdefault("style", []).append(dict(prop=prop, value=value, media=media)); return d2, b
def effective_style(dom, node_id, prop, width):
    v = None
    for r in dom[node_id].get("style", []):
        m = r.get("media")
        if m is None or (m.get("max_width") and width <= m["max_width"]): v = r["value"]
    return v

# ===== V10E-10-05: spec =====
def make_spec(goal, snapshot, region, observable, failure_example):
    sid = "spec-" + hashlib.sha1((goal + snapshot).encode()).hexdigest()[:8]
    return dict(spec_id=sid, goal=goal, snapshot=snapshot, region=region, observable=observable, failure_example=failure_example, code_id=sid + "-code", test_id=sid + "-test", status="active", version=1)
def change_goal(specs, spec_id, new_goal):
    """Пользователь изменил цель: старый результат помечается устаревшим, создаётся новая версия."""
    old = specs[spec_id]; old["status"] = "stale"; n = dict(old, goal=new_goal, version=old["version"] + 1, status="active"); n["spec_id"] = spec_id + "-v%d" % n["version"]; specs[n["spec_id"]] = n; return n
def clarify(request, ambiguity_cost):
    """простое -> сразу; дорогая неоднозначность -> короткий вопрос/два обратимых варианта."""
    return dict(mode="direct") if ambiguity_cost < 3 else dict(mode="ask", options=2, reversible=True)

# ===== V10E-10-06: продолжение и откат =====
class Workbench:
    def __init__(s, base_sha): s.base = base_sha; s.edits = {}; s.order = []; s.cursor = None; s.receipts = {}
    def edit(s, eid, files, depends=()):
        s.edits[eid] = dict(files=files, depends=list(depends), active=True); s.order.append(eid); s.cursor = dict(last=eid, n=len(s.order)); return s.cursor
    def resume(s, cursor): return cursor is not None and cursor.get("last") in s.edits
    def revoke(s, eid, migration_incompatible=False):
        if eid in s.receipts: return s.receipts[eid]                       # одна квитанция отмены (идемпотентно)
        dep = [k for k, e in s.edits.items() if eid in e["depends"] and e["active"]]
        if dep: return dict(status="BLOCKED", reason="зависимые правки", depends=dep)
        s.edits[eid]["active"] = False; r = dict(status="OK", receipt=uuid.uuid4().hex[:8], revoked=eid, kept=[k for k, e in s.edits.items() if e["active"]], return_condition="миграция: отдельное условие возврата" if migration_incompatible else None)
        s.receipts[eid] = r; return r
    def tree(s, base):
        t = dict(base)
        for k in s.order:
            if s.edits[k]["active"]: t.update(s.edits[k]["files"])
        return t

# ===== V10E-10-07: каскад проверки и стоимость =====
def cascade_metrics(runs):
    """runs: [{path:'ordinary'|'nox', sec, first_try:bool, reverts, owner_min, cost, critical_regress:bool}]. Ускорение отвергается при критическом регрессе."""
    out = {}
    for p in ("ordinary", "nox"):
        r = [x for x in runs if x["path"] == p]
        if not r: continue
        s = sorted(x["sec"] for x in r)
        q = lambda f: s[min(len(s) - 1, int(round(f * (len(s) - 1))))]
        out[p] = dict(n=len(r), p50=q(.5), p95=q(.95), first_try=sum(x["first_try"] for x in r) / len(r), reverts=sum(x["reverts"] for x in r), owner_min=sum(x["owner_min"] for x in r), cost=round(sum(x["cost"] for x in r), 4), critical=sum(x["critical_regress"] for x in r))
    ok = "nox" in out and "ordinary" in out and out["nox"]["critical"] == 0 and out["nox"]["p50"] < out["ordinary"]["p50"]
    out["speedup_accepted"] = ok; out["reason"] = None if ok else ("критический регресс" if out.get("nox", {}).get("critical") else "ускорения нет"); return out
def short_route(change):
    """Одна правка литерала без неоднозначности -> короткий маршрут."""
    return bool(re.fullmatch(r"literal:[\w.]+=[\w\"'.-]+", change))
