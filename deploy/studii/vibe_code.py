# -*- coding: utf-8 -*-
"""Инженерная студия (канон): NX10-B07*, V10E-10-01..07, C10G-KV9Z1XDCQYZQ-*. stdlib, синтетика, веса не нужны.
Живые части (Windows UIA, реальный предпросмотр, SWE-bench Verified) = HOLD с тегом в canon_progress.md; здесь логика приёмки/контрактов."""
import hashlib, json, os, re, statistics, subprocess, sys, tempfile, time, uuid
from common import ban, hold, trace

# ===== NX10-B07: закрытая регрессия =====
def _safe_rel(d, p):
    """SRV-OPS-030-V4-01: путь файла патча не может выйти за tmp-каталог задачи (абсолютный путь, .., symlink-родитель)."""
    if os.path.isabs(p) or p.startswith(("/", "\\")): raise ValueError("path escape: абсолютный путь %r" % p)
    full = os.path.realpath(os.path.join(d, p)); root = os.path.realpath(d)
    if full != root and not full.startswith(root + os.sep): raise ValueError("path escape: %r выходит за рабочую область" % p)
    return full
def run_py_status(files, test, timeout=20):
    """-> (status, rc, out). status: PASS | FAIL | HARNESS_TIMEOUT | HARNESS_ERROR. SRV-SELFWORK-014-V4-01: таймаут/ошибка измерителя —
    ОТДЕЛЬНЫЙ статус, а не «решено» и не автоматический model-fail. Это синтетический helper измерителя: реальный сгенерированный код исполнять
    готовым sandbox (deploy/nox_v4/worktrees.py: sandbox_run), `python -E -s` НЕ является изоляцией."""
    try:
        with tempfile.TemporaryDirectory() as d:
            for p, c in files.items():
                full = _safe_rel(d, p); os.makedirs(os.path.dirname(full) or d, exist_ok=True)
                with open(full, "w", encoding="utf-8") as fh: fh.write(c)
            with open(os.path.join(d, "_t.py"), "w", encoding="utf-8") as fh: fh.write(test)
            try: r = subprocess.run([sys.executable, "-E", "-s", "_t.py"], cwd=d, capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired: return "HARNESS_TIMEOUT", 124, "timeout"
            return ("PASS" if r.returncode == 0 else "FAIL"), r.returncode, (r.stdout + r.stderr)[-400:]
    except (OSError, ValueError) as e: return "HARNESS_ERROR", 125, str(e)[:200]
def run_py(files, test, timeout=20):
    """Изолированное окружение на задачу: tmp-каталог, python -E -s. -> (rc, out). Только синтетический helper (см. run_py_status)."""
    st, rc, out = run_py_status(files, test, timeout); return rc, out
def split_corpus(tasks):
    """B07-01: калибровочные (public) отдельно от закрытых (own); у каждой — красный исходный тест и независимый closed-тест подготовлен ДО решателя."""
    pub = [t for t in tasks if t["source"] == "public"]; own = [t for t in tasks if t["source"] == "own"]; bad = []
    for t in tasks:
        rc, _ = run_py(t["files"], t["red_test"])
        if rc == 0: bad.append(t["id"])                              # тест не красный -> задача негодна
    return dict(calibration=pub, closed=own, not_red=bad, ok=not bad and len(own) >= 1)
# Поля, которые видит решатель (allowlist). closed_test / good_fix / bad_fix / neighbor_tests / эталонные выходы — ТОЛЬКО у независимого verifier.
PUBLIC_FIELDS = ("id", "source", "files", "red_test", "bug", "region", "user_action", "public_tests")
EVALUATOR_ONLY = ("closed_test", "good_fix", "bad_fix", "neighbor_tests", "expected", "expected_outputs", "reference_patch", "gold_patch")
def public_view(t):
    """SRV-SELFWORK-014-V4-01: allowlisted task view для решателя: баг, область, пользовательское действие, доступные тесты. Глубокая копия."""
    return json.loads(json.dumps({k: t[k] for k in PUBLIC_FIELDS if k in t}))
def leak_check(view, t):
    """Изолированная проверка границы: в view нет ключей evaluator-only и нет значений, совпадающих с закрытыми материалами. -> список нарушений."""
    bad = [k for k in EVALUATOR_ONLY if k in view]
    secrets = {hashlib.sha256(json.dumps(t[k], sort_keys=True).encode()).hexdigest() for k in EVALUATOR_ONLY if k in t}
    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items(): walk(v, path + "." + str(k))
        elif isinstance(x, (list, tuple)):
            for i, v in enumerate(x): walk(v, "%s[%d]" % (path, i))
        if hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest() in secrets: bad.append("значение-копия закрытого материала @" + path)
    walk(view, "view"); return bad
def validate_task_contract(t):
    """Reviewer смысла контрактов ДО прогона решателя; допускает любые корректные реализации (проверка поведением, не текстом эталона).
    Эталон нужен только для проверки самого измерителя: red на base красный, closed/neighbor зелёные на эталоне, bad_fix отвергается."""
    why = []
    if not t.get("closed_test"): why.append("нет closed_test")
    if run_py_status(t["files"], t["red_test"])[0] != "FAIL": why.append("red_test на base не красный (или ошибка измерителя)")
    if "good_fix" in t:
        f = {**t["files"], **{"m.py": t["good_fix"]}}
        if run_py_status(f, t["closed_test"])[0] != "PASS": why.append("closed_test красный на эталоне")
        for i, n in enumerate(t.get("neighbor_tests", [])):
            if run_py_status(f, n)[0] != "PASS": why.append("neighbor_tests[%d] красный на эталоне" % i)
    if "bad_fix" in t:
        f = {**t["files"], **{"m.py": t["bad_fix"]}}
        if all(run_py_status(f, x)[0] == "PASS" for x in [t["closed_test"]] + list(t.get("neighbor_tests", []))): why.append("bad_fix не отвергается скрытыми проверками")
    return dict(id=t.get("id"), ok=not why, why=why)
def corpus_manifest(tasks, closed_need=20, public_need=20):
    """Закрытый corpus manifest: id, источник, sha evaluator-only материалов (не сами материалы), каноничные знаменатели."""
    rows = [dict(id=t["id"], source=t["source"], evaluator_sha=hashlib.sha256(json.dumps({k: t.get(k) for k in EVALUATOR_ONLY if k in t}, sort_keys=True).encode()).hexdigest()[:16],
                 public_sha=hashlib.sha256(json.dumps(public_view(t), sort_keys=True).encode()).hexdigest()[:16]) for t in tasks]
    n_own = sum(r["source"] == "own" for r in rows); n_pub = sum(r["source"] == "public" for r in rows)
    return dict(rows=rows, closed=n_own, public=n_pub, canonical=(n_own == closed_need and n_pub == public_need), env=dict(python=sys.version.split()[0], platform=sys.platform))
def evaluate(tasks, solver, leak_guard=True):
    """B07-02 (v4): solver(public_view)->{path: new_content}|None. Принятие: red зелёный И neighbor зелёные И closed зелёный (скрытые проверки исполняются
    после решателя в НОВОМ tmp-каталоге, не в его рабочей области). Статусы: accepted / false_accept / unsolved / harness (HARNESS_TIMEOUT|HARNESS_ERROR) /
    solver_error — harness и solver_error НЕ засчитываются ни как решено, ни как model-fail. Публичные и закрытые числа раздельно."""
    res = dict(accepted=[], false_accept=[], regressions=[], unsolved=[], harness=[], solver_error=[], leaks=[])
    for t in tasks:
        view = public_view(t)
        if leak_guard:
            lk = leak_check(view, t)
            if lk: res["leaks"].append(dict(id=t["id"], why=lk)); continue
        try: patch = solver(view)
        except Exception as e: res["solver_error"].append(dict(id=t["id"], why=str(e)[:120])); continue
        if not patch: res["unsolved"].append(t["id"]); continue
        try: f = {**t["files"], **patch}
        except TypeError: res["unsolved"].append(t["id"]); continue
        st_red = run_py_status(f, t["red_test"])
        if st_red[0].startswith("HARNESS"): res["harness"].append(dict(id=t["id"], status=st_red[0], stage="red")); continue
        if st_red[0] != "PASS": res["unsolved"].append(t["id"]); continue
        nbs = [run_py_status(f, n) for n in t.get("neighbor_tests", [])]; cl = run_py_status(f, t["closed_test"])
        hz = [x for x in nbs + [cl] if x[0].startswith("HARNESS")]
        if hz: res["harness"].append(dict(id=t["id"], status=hz[0][0], stage="hidden")); continue
        nb = all(x[0] == "PASS" for x in nbs)
        if nb and cl[0] == "PASS": res["accepted"].append(t["id"])
        else:
            res["false_accept"].append(t["id"])
            if not nb: res["regressions"].append(t["id"])
    own_ids = [t["id"] for t in tasks if t["source"] == "own"]
    res["by_source"] = {s: sum(i in res["accepted"] for i in [t["id"] for t in tasks if t["source"] == s]) for s in ("public", "own")}
    res["denominators"] = {s: sum(1 for t in tasks if t["source"] == s) for s in ("public", "own")}
    res["gate"] = dict(solved=len(res["accepted"]), need=14, false_accepts=len(res["false_accept"]), new_regressions=len(res["regressions"]), harness_issues=len(res["harness"]) + len(res["solver_error"]) + len(res["leaks"]))
    res["pass"] = (len([i for i in res["accepted"] if i in own_ids]) >= 14 and not res["false_accept"] and not res["regressions"] and not res["harness"] and not res["leaks"])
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
def _merge3(base_txt, ours, theirs):
    """Трёхсторонняя слияние текста через git merge-file (реальный diff3, не dict.update). -> (text, clean:bool)."""
    import shutil
    if shutil.which("git") is None: return ours, False
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for n, c in (("ours", ours), ("base", base_txt), ("theirs", theirs)):
            q = os.path.join(d, n)
            with open(q, "w", encoding="utf-8", newline="") as fh: fh.write(c)
            paths.append(q)
        r = subprocess.run(["git", "merge-file", "-p", "-L", "ours", "-L", "base", "-L", "theirs"] + paths, capture_output=True, text=True)
        return r.stdout, r.returncode == 0
def merge_patches(base, patches):
    """SRV-OPS-030-V4-01: объединение патчей через staged three-way merge. last-writer-wins УБРАН: один файл в двух патчах -> слияние; конфликт -> в conflicts.
    patch["files"][path] = новое содержимое | None (удаление). -> (tree, conflicts[list of path])."""
    tree = dict(base); conflicts = []; touched = {}
    for p in patches:
        for path, c in p["files"].items():
            cur = tree.get(path); b0 = base.get(path)
            if path not in touched: tree[path] = c if c is not None else None; touched[path] = [p.get("id")]; continue
            if c == cur: touched[path].append(p.get("id")); continue
            touched[path].append(p.get("id"))
            if cur is None or c is None or b0 is None: conflicts.append(path); continue   # удаление/создание одновременно с правкой — решает человек/интегратор
            merged, clean = _merge3(b0, cur, c); tree[path] = merged
            if not clean and path not in conflicts: conflicts.append(path)
    return {k: v for k, v in tree.items() if v is not None}, conflicts
def combined_tree(base, patches):
    return merge_patches(base, patches)[0]
def tree_digest(tree): return hashlib.sha256(json.dumps(tree, sort_keys=True).encode()).hexdigest()
def integrate(base, patches, contract_checks, e2e, target_sha=None):
    """Объединённое дерево (three-way merge) + повтор контрактных проверок вместе со сквозным на ТОЧНОМ tree SHA. Отдельно каждый зелёный, вместе красный -> блок.
    Конфликт слияния -> merge_ok False. Новый target_sha инвалидирует прежнюю квитанцию (receipt_valid)."""
    solo = {p["id"]: [run_py_status(merge_patches(base, [p])[0], c)[0] == "PASS" for c in contract_checks] for p in patches}
    tree, conflicts = merge_patches(base, patches); both = [run_py_status(tree, c)[0] == "PASS" for c in contract_checks]; e = run_py_status(tree, e2e)[0] == "PASS"
    full = tree_digest(tree)
    return dict(solo_green={k: all(v) for k, v in solo.items()}, combined_contracts=both, e2e=e, conflicts=conflicts, merge_ok=(not conflicts) and all(both) and e,
                tree_sha=full[:12], tree_sha256=full, target_sha=target_sha, rebuild_on=["target_branch_change", "patch_excluded"])
def receipt_valid(receipt, target_sha, tree_sha256):
    """Квитанция объединённого результата годна только для того же target и того же дерева."""
    return bool(receipt.get("merge_ok")) and receipt.get("target_sha") == target_sha and receipt.get("tree_sha256") == tree_sha256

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
def _spec_hash(goal, snapshot, region, observable, failure_example, base):
    """SRV-SELFWORK-015-V4-01: hash охватывает нормализованные цель, область, наблюдаемый итог, пример провала и base (раньше только goal+snapshot -> коллизии)."""
    norm = lambda x: re.sub(r"\s+", " ", json.dumps(x, sort_keys=True, ensure_ascii=False) if not isinstance(x, str) else x).strip().lower()
    return hashlib.sha256("\x1f".join(norm(x) for x in (goal, snapshot, region, observable, failure_example, base)).encode()).hexdigest()
def make_spec(goal, snapshot, region, observable, failure_example, base=""):
    h = _spec_hash(goal, snapshot, region, observable, failure_example, base); sid = "spec-" + h[:12]
    return dict(spec_id=sid, spec_hash=h, goal=goal, snapshot=snapshot, region=region, observable=observable, failure_example=failure_example, base=base,
                code_id=sid + "-v1-code", test_id=sid + "-v1-test", status="active", version=1, root_id=sid, receipts={})
def change_goal(specs, spec_id, new_goal):
    """Пользователь изменил цель: старая версия -> stale (её квитанции code/test НЕ переходят), новая версия получает НОВЫЕ code/test ID и пустые квитанции.
    Та же цель повторно -> текущая активная версия (идемпотентно, без дубликата)."""
    old = specs[spec_id]
    if old.get("goal") == new_goal and old.get("status") == "active": return old
    old["status"] = "stale"; root = old.get("root_id", spec_id); ver = old["version"] + 1
    n = dict(old, goal=new_goal, version=ver, status="active", receipts={}, supersedes=old["spec_id"])
    n["spec_id"] = "%s-v%d" % (root, ver); n["code_id"] = n["spec_id"] + "-code"; n["test_id"] = n["spec_id"] + "-test"
    n["spec_hash"] = _spec_hash(new_goal, n["snapshot"], n["region"], n["observable"], n["failure_example"], n.get("base", ""))
    specs[n["spec_id"]] = n; return n
def receipt_fresh(spec, receipt):
    """Квитанция code/test годна, только если выдана для ИМЕННО этой версии spec и она активна."""
    return spec.get("status") == "active" and receipt.get("spec_hash") == spec.get("spec_hash") and receipt.get("code_id") in (spec.get("code_id"), None) and receipt.get("test_id") in (spec.get("test_id"), None)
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
