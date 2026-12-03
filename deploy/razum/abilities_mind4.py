# -*- coding: utf-8 -*-
"""Способности разума M, заход 4a (ум + память + состояние; детерминированная механика без весов):
M008 M030 M051 M053 M054 M059 M060 M076 M095 M096 M104 M106 M107 M108 M116.
Нет данных -> «не определено/открыто», а не выдумка. Живые части (модель, сервер) — HOLD(K1) в реестре."""
import hashlib, re

def _h(s): return hashlib.sha256(str(s).encode("utf-8")).hexdigest()[:12]

# ---------- M008 аналогия по схеме: соответствие по РОЛЯМ + условие, при котором аналогия ломается
def analogize(source_roles, target_roles, conditions=None):
    """source_roles/target_roles {роль: элемент}; conditions {условие: выполнено_в_цели(bool|None)}. Имена не сравниваются — только роли."""
    mapping = {source_roles[r]: target_roles[r] for r in source_roles if r in target_roles}
    unmapped = sorted(r for r in source_roles if r not in target_roles)
    conds = conditions or {}
    breaks = sorted(c for c, ok in conds.items() if ok is False); unknown = sorted(c for c, ok in conds.items() if ok is None)
    valid = not unmapped and not breaks and not unknown
    return {"mapping": mapping, "unmapped_roles": unmapped, "breaks_when": sorted(conds), "broken_by": breaks, "unchecked": unknown,
            "valid": valid, "verdict": "аналогия держится" if valid else ("не определено: условие не проверено" if not unmapped and not breaks else "аналогия не переносится")}

# ---------- M030 пространственное рассуждение: поворот плана, отношения в системе координат входа
def _rot(p): return (p[1], -p[0])                      # поворот на 90° по часовой
def rotate_plan(objects, entrance, facing):
    return {k: _rot(v) for k, v in objects.items()}, _rot(entrance), _rot(facing)
def adjacency(objects):
    ks = sorted(objects); return {(a, b) for i, a in enumerate(ks) for b in ks[i + 1:] if abs(objects[a][0] - objects[b][0]) + abs(objects[a][1] - objects[b][1]) == 1}
def relative_to_entrance(objects, entrance, facing, name):
    """вперёд/назад и вправо/влево от входа, лицом внутрь (facing — единичный вектор); не зависит от поворота плана."""
    dx, dy = objects[name][0] - entrance[0], objects[name][1] - entrance[1]
    fwd = dx * facing[0] + dy * facing[1]; right = dx * facing[1] - dy * facing[0]
    return ("вперёд" if fwd > 0 else "назад" if fwd < 0 else "") + (" и вправо" if right > 0 else " и влево" if right < 0 else "") if (fwd or right) else "у входа"
def compass(objects, entrance, name):                 # НАИВНАЯ абсолютная сторона света — ломается при повороте (контрпример)
    dx, dy = objects[name][0] - entrance[0], objects[name][1] - entrance[1]
    return ("восток" if dx > 0 else "запад") if abs(dx) >= abs(dy) else ("север" if dy > 0 else "юг")

# ---------- M051 ассоциативное извлечение: по связи понятий, а не по совпадению имён
class AssocIndex:
    def __init__(s): s.ep, s.g, s.retired = {}, {}, set()
    def add(s, eid, text, concepts): s.ep[eid] = {"text": text, "concepts": set(concepts)}
    def link(s, a, b, w=1.0): s.g.setdefault(a, {})[b] = w; s.g.setdefault(b, {})[a] = w
    def retire(s, eid): s.retired.add(eid)
    def query(s, concepts, hops=2, decay=0.5):
        reach = {c: (1.0, [c]) for c in concepts}; front = dict(reach)
        for _ in range(hops):
            nxt = {}
            for c, (sc, path) in front.items():
                for d, w in s.g.get(c, {}).items():
                    v = sc * w * decay
                    if d not in reach and v > nxt.get(d, (0,))[0]: nxt[d] = (v, path + [d])
            reach.update(nxt); front = nxt
        out = []
        for eid, e in s.ep.items():
            if eid in s.retired: continue
            hit = [(reach[c][0], reach[c][1]) for c in e["concepts"] if c in reach]
            if hit: sc, path = max(hit); out.append({"id": eid, "score": round(sc, 4), "via": path})
        return sorted(out, key=lambda r: (-r["score"], r["id"]))

# ---------- M053 иерархическое сжатие: обзор -> раздел -> исходный абзац; оговорки не теряются
_CAV = re.compile(r"(после приёмки|только если|кроме|при условии|за исключением|если не)", re.I)
class Hier:
    def __init__(s, sections):   # sections: {название: [абзацы]}
        s.sec = sections
    def overview(s):
        return [{"section": k, "n": len(v), "first": v[0][:60] if v else "", "caveats": [i for i, p in enumerate(v) if _CAV.search(p)]} for k, v in s.sec.items()]
    def expand(s, section, idx=None):
        if section not in s.sec: return {"found": False}
        v = s.sec[section]
        if idx is None: return {"found": True, "paragraphs": [p[:80] for p in v]}
        if not 0 <= idx < len(v): return {"found": False}
        return {"found": True, "text": v[idx], "caveat": (_CAV.search(v[idx]) or [None])[0]}

# ---------- M054 консолидация в простое: слияние копий со ссылками, чат важнее
def consolidate(episodes, interrupt=lambda: False):
    """episodes [{id,key,refs}]; одинаковый key -> одна запись, refs объединены, исходные id сохранены. interrupt() проверяется перед каждым слиянием."""
    by, order, merged, done = {}, [], 0, True
    for e in episodes:
        if interrupt(): done = False; by.setdefault("__rest__", []).append(e); continue
        k = e["key"]
        if k in by:
            t = by[k]; t["refs"] = sorted(set(t["refs"]) | set(e.get("refs", []))); t["merged_ids"].append(e["id"]); merged += 1
        else: by[k] = {"id": e["id"], "key": k, "refs": sorted(set(e.get("refs", []))), "merged_ids": [e["id"]]}; order.append(k)
    rest = by.pop("__rest__", []) if "__rest__" in by else []
    return {"episodes": [by[k] for k in order] + rest, "merged": merged, "completed": done, "yielded_to_chat": not done}

# ---------- M059 долгая память проектов
class ProjectMemory:
    def __init__(s): s.goals, s.dec = {}, {}
    def set_goal(s, p, text, date): s.goals.setdefault(p, []).append((date, text))
    def decide(s, p, text, date, accepted=True): s.dec.setdefault(p, []).append((date, text, accepted))
    def session_start(s, p):
        g = sorted(s.goals.get(p, [])); d = sorted(x for x in s.dec.get(p, []) if x[2])
        return {"goal": g[-1][1] if g else None, "goal_date": g[-1][0] if g else None, "last_decision": d[-1][1] if d else None, "decision_date": d[-1][0] if d else None,
                "gaps": [k for k, v in (("goal", g), ("decision", d)) if not v]}

# ---------- M060 процедурная память: процедура воспроизводится на другом допустимом входе, свойства выхода проверяются
_OPS = {"strip": lambda t, a: t.strip(), "lower": lambda t, a: t.lower(), "replace": lambda t, a: t.replace(a[0], a[1]),
        "dedupe_lines": lambda t, a: "\n".join(dict.fromkeys(t.split("\n"))), "sort_lines": lambda t, a: "\n".join(sorted(t.split("\n"))),
        "prefix": lambda t, a: a[0] + t}
_PROPS = {"no_dup_lines": lambda i, o: len(set(o.split("\n"))) == len(o.split("\n")), "sorted": lambda i, o: o.split("\n") == sorted(o.split("\n")),
          "lines_le_input": lambda i, o: len(o.split("\n")) <= len(i.split("\n")),
          "no_edge_spaces": lambda i, o: o == o.strip()}
class Procedure:
    def __init__(s, steps, props, confirmed=False):
        bad = [x[0] for x in steps if x[0] not in _OPS] + [p for p in props if p not in _PROPS]
        if bad: raise ValueError("неизвестные шаги/свойства: %s" % bad)
        s.steps, s.props, s.confirmed = steps, props, confirmed
    def run(s, text):
        if not s.confirmed: return {"ok": False, "why": "процедура не подтверждена владельцем — не компилируется"}
        if not isinstance(text, str) or not text.strip(): return {"ok": False, "why": "вход вне области процедуры (пусто/не текст)"}
        out = text
        for op, *a in s.steps: out = _OPS[op](out, a)
        failed = [p for p in s.props if not _PROPS[p](text, out)]
        return {"ok": not failed, "output": out, "failed_props": failed}

# ---------- M076 живая модель мира: задача и ресурс меняются ОДНОЙ операцией
class WorldModel:
    def __init__(s, resources): s.res = {r: None for r in resources}; s.tasks = {}
    def enqueue(s, t): s.tasks[t] = {"state": "queued", "res": None}
    def start(s, t, r):
        if t not in s.tasks or s.tasks[t]["state"] != "queued": return {"ok": False, "why": "задача не в очереди"}
        if r not in s.res: return {"ok": False, "why": "нет такого ресурса"}
        if s.res[r] is not None: return {"ok": False, "why": "ресурс занят %s; задача осталась в очереди" % s.res[r]}
        s.tasks[t] = {"state": "running", "res": r}; s.res[r] = t; return {"ok": True}
    def finish(s, t):
        x = s.tasks.get(t)
        if not x or x["state"] != "running": return {"ok": False}
        s.res[x["res"]] = None; s.tasks[t] = {"state": "done", "res": None}; return {"ok": True}
    def consistent(s):
        bad = [t for t, x in s.tasks.items() if x["state"] == "running" and s.res.get(x["res"]) != t]
        bad += [r for r, t in s.res.items() if t is not None and s.tasks.get(t, {}).get("res") != r]
        return {"ok": not bad, "broken": bad}

# ---------- M095 эпизодическая память стратегий
class StrategyMemory:
    def __init__(s): s.e = []
    def record(s, features, strategy, outcome, condition): s.e.append({"features": set(features), "strategy": strategy, "outcome": outcome, "condition": condition})
    def recall(s, features):
        f = set(features); res = {}
        for e in s.e:
            ov = len(f & e["features"]) / max(1, len(f | e["features"]))
            if ov >= 0.5:
                r = res.setdefault(e["strategy"], {"strategy": e["strategy"], "helped_when": [], "failed_when": [], "sim": 0})
                r["helped_when" if e["outcome"] == "ok" else "failed_when"].append(e["condition"]); r["sim"] = max(r["sim"], round(ov, 3))
        return sorted(res.values(), key=lambda r: -r["sim"]) or [{"strategy": None, "why": "похожих эпизодов нет"}]

# ---------- M096 многошаговое агентное выполнение: все артефакты на одном run_id, цепь хешей
class AgentRun:
    def __init__(s, run_id): s.run_id, s.steps = run_id, []
    def step(s, name, content, run_id=None):
        if (run_id or s.run_id) != s.run_id: return {"ok": False, "why": "артефакт чужого запуска %s отклонён" % run_id}
        prev = s.steps[-1]["sha"] if s.steps else None
        s.steps.append({"name": name, "run_id": s.run_id, "prev": prev, "sha": _h((prev or "") + str(content)), "size": len(str(content))}); return {"ok": True}
    def verify(s):
        for i, x in enumerate(s.steps):
            if x["run_id"] != s.run_id or x["prev"] != (s.steps[i - 1]["sha"] if i else None): return {"ok": False, "broken_at": i}
        last = s.steps[-1] if s.steps else None
        return {"ok": bool(last and last["size"] > 0), "final": last["name"] if last else None, "why": None if last and last["size"] else "нет непустого итогового артефакта"}

# ---------- M104 восстановление после рестарта: ровно один внешний объект по ID
def recover_submission(receipt, remote_objects):
    """receipt {key,state:BEFORE_SEND|SENT|UNKNOWN}; remote_objects [{id,key}]. Второй отправки не делаем, пока исход не сверен."""
    m = [o for o in remote_objects if o.get("key") == receipt["key"]]
    if len(m) == 1: return {"status": "bound", "remote_id": m[0]["id"], "resend": False, "close_task": True}
    if len(m) > 1: return {"status": "conflict", "ids": [o["id"] for o in m], "resend": False, "close_task": False}
    if receipt.get("state") == "BEFORE_SEND": return {"status": "not_sent", "resend": True, "close_task": False}
    return {"status": "unknown", "resend": False, "close_task": False, "why": "объекта нет, но отправка могла состояться — сверка, не повтор"}

# ---------- M106 самоописание: потерянный датчик -> время последнего наблюдения и пробел
def self_describe(sensors, now, max_age=60):
    out, gaps = {}, []
    for k, v in sensors.items():
        if v is None or v.get("value") is None: gaps.append({"sensor": k, "last_seen": (v or {}).get("ts"), "note": "нет данных"}); continue
        if now - v["ts"] > max_age: gaps.append({"sensor": k, "last_seen": v["ts"], "stale_s": now - v["ts"], "note": "данные устарели, не текущие"})
        else: out[k] = v["value"]
    return {"current": out, "gaps": gaps}

# ---------- M107 монитор ресурсов: скачок != постоянная нагрузка
def classify_load(samples, thr, sustain_s):
    """samples [(t,v)]; эпизоды превышения порога: длительность < sustain_s -> spike."""
    ev, cur = [], None
    for t, v in samples:
        if v > thr: cur = cur or [t, t, v]; cur[1] = t; cur[2] = max(cur[2], v)
        elif cur: ev.append(cur); cur = None
    if cur: ev.append(cur)
    return [{"start": a, "end": b, "peak": p, "kind": "sustained" if b - a >= sustain_s else "spike"} for a, b, p in ev]

# ---------- M108 монитор когнитивного состояния: конфликты данных живут отдельно от загрузки CPU
def cognitive_state(conflicts, cpu):
    seen = {}
    for c in conflicts: seen.setdefault((c["subject"], tuple(sorted(map(str, c["values"])))), c)
    return {"cpu": cpu, "conflicts": [{"subject": k[0], "values": list(k[1])} for k in seen], "n": len(seen)}

# ---------- M116 интроспективный API: без секретов (в том числе во вложенных полях и ошибках), без точной текущей нагрузки
def introspect(state, secrets, now, max_age=30, load_step=0.25):
    def scrub(x):
        if isinstance(x, dict): return {scrub(k): scrub(v) for k, v in x.items() if not any(s in str(k) for s in secrets)}
        if isinstance(x, (list, tuple)): return [scrub(v) for v in x]
        if isinstance(x, str):
            for s in secrets: x = x.replace(s, "[скрыто]")
        return x
    out = scrub({k: v for k, v in state.items() if k not in ("load", "ts")})
    ts, load = state.get("ts"), state.get("load")
    if ts is None: out["freshness"] = {"fresh": False, "last_measured": None}
    else:
        fresh = now - ts <= max_age; out["freshness"] = {"fresh": fresh, "last_measured": ts}
        if fresh and load is not None: out["load_band"] = [round(int(load / load_step) * load_step, 2), round(int(load / load_step) * load_step + load_step, 2)]
    return out
def safe_error(msg, secrets):
    for s in secrets: msg = msg.replace(s, "[скрыто]")
    return {"error": msg}
