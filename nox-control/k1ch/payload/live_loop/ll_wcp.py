#!/usr/bin/env python3
"""WorkingContextPacket: S03 только на чтение, пункты ядра по теме хода, токены считает токенизатор BODY. Ничего не пишет (кроме CLI)."""
import json, os, re, sqlite3, sys, time, urllib.request
R = "/workspace/nox"; DB = R + "/state/memory/s03_unified_mind.sqlite"
HERE = os.path.dirname(os.path.abspath(__file__))
CORE = next((p for p in (HERE + "/ll_data/core.md", R + "/staging/canon/NOX_CANON_CORE_v10_1.md") if os.path.exists(p)), "")
BODY = next((p for p in (R + "/staging/live_loop/body_state.json",) if p), "")
TOK_URL = "http://127.0.0.1:6020/v1/chat/completions/input_tokens"
BUDGET = {"constitution": 500, "biography_oaths": 800, "goals_deadlines": 700, "facts": 1000, "body_axes": 400}
ALWAYS = ("CORE-06", "CORE-09")

def est(s): return int(len(s) / 2.6) + 1

def count(s, deadline):
    left = deadline - time.perf_counter()
    if left <= 0.01: return None
    try:
        q = urllib.request.Request(TOK_URL, json.dumps({"model": "nox", "messages": [{"role": "user", "content": s}]}).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(q, timeout=min(left, 0.08)) as r:
            return int(json.load(r)["input_tokens"])
    except Exception:
        return None

def stems(s): return {w[:5] for w in re.findall(r"\w{4,}", s.lower())}

def epoch(v):
    if v in (None, "", 0): return None
    try: return float(v)
    except (TypeError, ValueError): return -1.0

def rows(c, sql, errors):
    try: return c.execute(sql).fetchall()
    except sqlite3.Error as e:
        errors.append(str(e)[:80]); return []

def core_lines(q, errors):
    try: L = [l.strip()[2:] for l in open(CORE, encoding="utf-8") if l.startswith("- CORE-")]
    except OSError:
        errors.append("canon core missing"); return []
    base = [l for l in L if l.split()[0] in ALWAYS]
    scored = sorted(((len(q & stems(l)), -i, l) for i, l in enumerate(L) if l not in base), reverse=True)
    return base + [l for s, _, l in scored if s > 0]

def build(query=""):
    t0 = time.perf_counter(); deadline = t0 + 0.18; errors = []; now = time.time(); q = stems(query)
    sec = {"constitution": core_lines(q, errors)}
    try:
        c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=0.05); c.execute("pragma query_only=1")
        bio = ["БИО %s: %s -> %s" % r for r in rows(c, "select kind,title,impact_on_behavior from v69_biography_events order by created_ts desc limit 20", errors)]
        bio += ["ШРАМ %s: %s | проверка: %s" % r for r in rows(c, "select severity,lesson,preventive_check from v122_scars order by created_ts desc limit 20", errors)]
        bio += ["ПРАВИЛО %s: %s" % r for r in rows(c, "select title,guidance from v120_constitutional_virtues order by priority_rank limit 8", errors)]
        sec["biography_oaths"] = bio
        sec["goals_deadlines"] = ["ЦЕЛЬ %s [%s] %s/%s" % r for r in rows(c, "select title,status,accumulated_points,target_points from savings_goals order by updated_ts desc limit 20", errors)]
        facts = []
        for s, p, o, vf, vt, inv, sup, dis in rows(c, "select subject,predicate,object_json,valid_from,valid_to,invalid_at,superseded_by,disputed from v132_bitemporal_facts where superseded_by is null order by observed_at desc limit 300", errors):
            a, b = epoch(vf), epoch(vt)
            if inv not in (None, "", 0) or (b is not None and (b < 0 or b <= now)) or (a is not None and a > now): continue
            line = "ФАКТ %s %s %s (с %s%s)" % (s, p, str(o)[:200], vf, ", СПОРНО" if dis else "")
            facts.append((-len(q & stems(line)), len(facts), line))
        sec["facts"] = [x[2] for x in sorted(facts)]
        c.close()
    except sqlite3.Error as e:
        errors.append(str(e)[:80])
    try:
        b = json.load(open(BODY)); age = int(now - b["ts"])
        sec["body_axes"] = ["ТЕЛО: UNKNOWN (снимку %d с)" % age] if age > 30 else ["ТЕЛО (%d с назад): %s" % (age, json.dumps({k: b.get(k) for k in ("gpu", "disk_workspace", "ram")}, ensure_ascii=False))]
    except (OSError, ValueError, KeyError):
        sec["body_axes"] = ["ТЕЛО: UNKNOWN"]
    packet, stats, exact = {}, {}, True
    for k, budget in BUDGET.items():
        chosen, used = [], 0
        for x in sec.get(k, []):
            if used + est(x) <= budget: chosen.append(x); used += est(x)
        n = count("\n".join(chosen), deadline) if chosen else 0
        while n is not None and n > budget and chosen:
            chosen.pop(); n = count("\n".join(chosen), deadline) if chosen else 0
        if n is None: exact = False; n = used
        if chosen: packet[k] = chosen
        stats[k] = {"budget": budget, "tokens": n, "items": len(chosen)}
    meta = {"build_ms": round((time.perf_counter() - t0) * 1000, 1), "tokens": sum(v["tokens"] for v in stats.values()),
            "token_method": "BODY tokenizer" if exact else "частично оценка chars/2.6", "sections": stats, "errors": errors}
    meta["le_200ms"] = meta["build_ms"] <= 200
    return packet, meta

if __name__ == "__main__":
    print(json.dumps(build(" ".join(sys.argv[1:]))[1], ensure_ascii=False))
