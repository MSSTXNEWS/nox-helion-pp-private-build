"""Swarm pilot orchestrator. Slots<=3, waves 5->15->30 (<=50 tasks), TTL 24h, extend only on green gates.
Pairs: A and B each do a part, then swap and cross-review. A result counts ONLY with a receipt: ok=True + sha256 of artifact + both reviews OK.
Sandbox: executors only write state/pilot/work/<id>/ (text artifacts). No registry mutation, no system commands, moderation untouched."""
import json, os, sys, time, hashlib, threading
sys.path.insert(0, os.environ.get("NOX_SVC", "/workspace/nox/services"))
from nox_svc.common import *
NAME = "nox_pilot"; PD = os.path.join(STATE, "pilot"); LEASE = os.path.join(PD, "lease.json")
SLOTS = 3; TTL = 24 * 3600
ROLE_A, ROLE_B = "think", "reflex"   # mind/analyze are reasoning models (empty content at low max_tokens)
def lease():
    l = jload(LEASE)
    if not l: l = {"start": now(), "expires": now() + TTL, "slots": SLOTS, "extended": 0}; atomic_write(LEASE, json.dumps(l))
    return l
def gates(res):
    r = reserves(); n = len(res); ok = [x for x in res if x["ok"]]
    return {"reserves_ok": r["ok"], "no_stop": not stop_active(), "min_evidence": (len(ok) == n) if n else True,
            "no_errors": all(not x.get("error") for x in res)}
def ask(role, prompt, mt=500):
    for _ in range(3):
        o, why = role_call(role, [{"role": "user", "content": prompt}], mt, 150)
        if o: return o, "ok"
        if why in ("STOP", "reserves"): return None, why
        time.sleep(20 if why == "chat_busy" else 5)
    return None, why
def verdict(txt): return bool(txt) and txt.strip().upper().startswith("OK")
def do_task(t):
    tid = str(t["id"]); wd = os.path.join(PD, "work", tid); os.makedirs(wd, exist_ok=True); spec = json.dumps(t["job_spec"], ensure_ascii=False)[:3000]
    rec = {"id": tid, "ok": False, "ts": iso()}
    a, w = ask(ROLE_A, f"Задача (job_spec): {spec}\nВыполни свою часть: дай результат-артефакт текстом. Не выдумывай факты; если данных нет — напиши 'НЕТ ДАННЫХ'.", 700)
    if not a: rec["error"] = w; return rec
    b, w = ask(ROLE_B, f"Задача (job_spec): {spec}\nНезависимо составь критерии проверки результата (3-5 пунктов).", 300)
    if not b: rec["error"] = w; return rec
    ra, _ = ask(ROLE_B, f"Критерии: {b}\nРезультат: {a}\nОтветь 'OK' или 'НЕТ: причина'.", 80)   # swap: B reviews A
    rb, _ = ask(ROLE_A, f"Критерии: {b}\nРезультат: {a}\nНет ли выдуманных фактов, пустых 'DONE' и нарушений правил? 'OK' или 'НЕТ: причина'.", 80)  # swap: A reviews B's criteria use
    art = json.dumps({"a": a, "criteria": b}, ensure_ascii=False); sha = hashlib.sha256(art.encode()).hexdigest()
    atomic_write(os.path.join(wd, "artifact.json"), art)
    nodata = "НЕТ ДАННЫХ" in a.upper()
    rec.update(ok=bool(verdict(ra) and verdict(rb) and not nodata), receipt={"sha256": sha, "review_b": (ra or "")[:80], "review_a": (rb or "")[:80], "pair": [ROLE_A, ROLE_B]}, nodata=nodata)
    atomic_write(os.path.join(wd, "receipt.json"), json.dumps(rec, ensure_ascii=False)); return rec
def run_wave(tasks, results):
    q = list(tasks); lock = threading.Lock()
    def worker():
        while True:
            if stop_active(): return
            with lock:
                if not q: return
                t = q.pop(0)
            r = do_task(t)
            with lock:
                results.append(r)
                with open(os.path.join(PD, "results.jsonl"), "a") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
            journal(NAME, "task" if not r.get("error") else "error", id=r["id"], ok=r["ok"], err=r.get("error"))
            heartbeat(NAME, done=len(results), ok=sum(1 for x in results if x["ok"]))
    th = [threading.Thread(target=worker) for _ in range(SLOTS)]
    [x.start() for x in th]; [x.join() for x in th]
def main():
    os.makedirs(PD, exist_ok=True); sel = jload(os.path.join(PD, "selected.json"))
    if not sel: print("run pilot_select.py first"); return 1
    l = lease(); results = []; journal(NAME, "start", slots=SLOTS, expires=iso(l["expires"]))
    for i, wave in enumerate(sel["waves"]):
        if not wave: continue
        if stop_active() or now() > l["expires"]: journal(NAME, "halt", wave=i, why="stop_or_ttl"); break
        run_wave(wave, results); g = gates(results)
        journal(NAME, "wave_done", wave=i, size=len(wave), ok=sum(1 for x in results if x["ok"]), gates=g)
        if not all(g.values()):
            # honest: non-evidence results are NOT counted; next wave only if reserves/stop/errors fine
            if not (g["reserves_ok"] and g["no_stop"] and g["no_errors"]): journal(NAME, "halt", wave=i, why="gates", gates=g); break
        else:
            l["expires"] = max(l["expires"], now() + TTL); l["extended"] += 1; atomic_write(LEASE, json.dumps(l))
    summ = {"ts": iso(), "tasks": len(results), "with_evidence": sum(1 for x in results if x["ok"]), "errors": sum(1 for x in results if x.get("error")), "nodata": sum(1 for x in results if x.get("nodata"))}
    atomic_write(os.path.join(PD, "summary.json"), json.dumps(summ)); journal(NAME, "pilot_summary", **summ); print(summ); return 0
if __name__ == "__main__": sys.exit(main())
