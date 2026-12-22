#!/usr/bin/env python3
"""WorkingContextPacket из S03 (mode=ro + query_only). Бюджет ~3400 токенов (оценка: символы/2.6).
В stdout — только счётчики и время; содержимое памяти остаётся в staging/live_loop/packet_last.json (0600)."""
import json, os, re, sqlite3, sys, time
R = "/workspace/nox"; H = R + "/staging/live_loop"
DB = R + "/state/memory/s03_unified_mind.sqlite"
CORE = R + "/staging/canon/NOX_CANON_CORE_v10_1.md"
BUDGET = {"constitution": 500, "biography_oaths": 800, "goals_deadlines": 700, "facts": 1000, "body_axes": 400}

def tok(s):
    return int(len(s) / 2.6) + 1

def fit(lines, budget):
    out, used = [], 0
    for x in lines:
        n = tok(x)
        if used + n > budget:
            continue
        out.append(x); used += n
    return out, used

def rows(c, sql, errors):
    try:
        return c.execute(sql).fetchall()
    except sqlite3.Error as e:
        errors.append(str(e)[:80]); return []

def epoch(v):
    if v in (None, "", 0): return None
    try: return float(v)
    except (TypeError, ValueError): pass
    try: return time.mktime(time.strptime(str(v)[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S"))
    except ValueError:
        try: return time.mktime(time.strptime(str(v)[:10], "%Y-%m-%d"))
        except ValueError: return -1.0   # формат неизвестен

def build(query=""):
    t0 = time.perf_counter(); errors = []; now = time.time()
    c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=0.15)
    c.execute("pragma query_only=1")
    words = {w for w in re.findall(r"\w{4,}", query.lower())}
    sec = {}
    core = []
    try:
        core = [l.strip() for l in open(CORE, encoding="utf-8") if re.match(r"\s*- CORE-", l)]
    except OSError:
        errors.append("canon core missing")
    sec["constitution"] = core
    bio = ["БИО %s: %s -> %s" % r for r in rows(c, "select kind,title,impact_on_behavior from v69_biography_events order by created_ts desc limit 20", errors)]
    bio += ["ШРАМ %s: %s | проверка: %s" % r for r in rows(c, "select severity,lesson,preventive_check from v122_scars order by created_ts desc limit 20", errors)]
    bio += ["ПРАВИЛО %s: %s" % r for r in rows(c, "select title,guidance from v120_constitutional_virtues order by priority_rank limit 8", errors)]
    sec["biography_oaths"] = bio
    sec["goals_deadlines"] = ["ЦЕЛЬ %s [%s] %s/%s" % r for r in rows(c, "select title,status,accumulated_points,target_points from savings_goals order by updated_ts desc limit 20", errors)]
    facts, skipped = [], 0
    q = ("select subject,predicate,object_json,valid_from,valid_to,invalid_at,superseded_by,disputed,observed_at "
         "from v132_bitemporal_facts order by observed_at desc limit 1200")
    for s, p, o, vf, vt, inv, sup, dis, obs in rows(c, q, errors):
        a, b = epoch(vf), epoch(vt)
        if inv not in (None, "", 0) or sup not in (None, "", 0) or (b is not None and (b < 0 or b <= now)) or (a is not None and a > now):
            skipped += 1; continue
        line = "ФАКТ %s %s %s (с %s по %s%s)" % (s, p, str(o)[:200], vf, vt or "сейчас", ", СПОРНО" if dis else "")
        facts.append((sum(w in line.lower() for w in words), len(facts), line))
    facts.sort(key=lambda x: (-x[0], x[1]))
    sec["facts"] = [x[2] for x in facts]
    c.close()
    try:
        b = json.load(open(H + "/body_state.json"))
        age = int(now - b["ts"])
        sec["body_axes"] = ["ТЕЛО (возраст %d с%s): %s" % (age, ", УСТАРЕЛО=UNKNOWN" if age > 30 else "",
                            json.dumps({k: b.get(k) for k in ("gpu", "disk_workspace", "ram")}, ensure_ascii=False)), "ОСИ: UNKNOWN"]
    except (OSError, ValueError, KeyError):
        sec["body_axes"] = ["ТЕЛО: UNKNOWN", "ОСИ: UNKNOWN"]
    packet, stats = {}, {}
    for k, budget in BUDGET.items():
        packet[k], used = fit(sec[k], budget)
        stats[k] = {"budget": budget, "used_est": used, "items": len(packet[k]), "candidates": len(sec[k])}
    ms = round((time.perf_counter() - t0) * 1000, 1)
    meta = {"schema": "nox.staging.wcp.v1", "ts": int(now), "build_ms": ms, "le_200ms": ms <= 200,
            "tokens_est": sum(v["used_est"] for v in stats.values()), "token_method": "chars/2.6 (оценка)",
            "sections": stats, "facts_skipped_not_current": skipped, "errors": errors}
    fd = os.open(H + "/packet_last.json", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"meta": meta, "packet": packet}, f, ensure_ascii=False, indent=1)
    return meta

if __name__ == "__main__":
    print(json.dumps(build(" ".join(sys.argv[1:])), ensure_ascii=False))
