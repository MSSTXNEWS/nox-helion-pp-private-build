#!/usr/bin/env python3
"""Ежедневный E2E живости: один служебный qa-ход /api/turn (обычный путь чата, не incognito) + чтение статусов. STOP не ставит и не снимает."""
import json, os, time, urllib.request
R = "/workspace/nox"; H = R + "/staging/live_loop"; WEB = "http://127.0.0.1:8091"
STOPS = ["/run/nox/STOP", R + "/STOP", R + "/channel/STOP", R + "/state/STOP"]

def turn():
    # префикс qa-: отдельный служебный пользователь, память владельца не трогается; incognito уводит ход в другой backend (private)
    body = {"conversation_id": "qa-e2e-%d" % int(time.time()), "message": "Ответь одним словом: столица Франции?"}
    r = {"backend": None, "ttft_s": None, "done_status": None, "answer_ok": False}
    text = ""; t0 = time.time()
    try:
        q = urllib.request.Request(WEB + "/api/turn", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(q, timeout=60) as s:
            for line in s:
                if time.time() - t0 > 100:
                    r["error"] = "total timeout"; break
                try: j = json.loads(line)
                except ValueError: continue
                if j.get("t") == "meta" and j.get("backend"): r["backend"] = j["backend"]
                elif j.get("t") == "delta":
                    if r["ttft_s"] is None: r["ttft_s"] = round(time.time() - t0, 2)
                    text += j.get("text", "")
                elif j.get("t") == "done": r["done_status"] = j.get("status"); break
    except Exception as e:
        r["error"] = repr(e)[:160]
    r["total_s"] = round(time.time() - t0, 2); r["answer_ok"] = "париж" in text.lower(); r["answer_head"] = text[:80]
    return r

def core():
    try:
        with urllib.request.urlopen(WEB + "/api/nox/status", timeout=5) as s:
            j = json.load(s)
        return {"ok": (j.get("core") or {}).get("ok"), "error": str(j.get("error") or "")[:120]}
    except Exception as e:
        return {"ok": None, "error": repr(e)[:120]}

def restic():
    try:
        j = json.load(open(R + "/state/restic_dr_last_verify.json"))
        age = round((time.time() - j["ts"]) / 3600, 1)
        off = (j.get("details") or {}).get("offsite_dr_verified") is True
        return {"age_h": age, "verify_ok": j.get("ok"), "mode": j.get("mode"), "offsite": off,
                "fresh": bool(j.get("ok") and off and age <= 24)}
    except (OSError, ValueError, KeyError, TypeError) as e:
        return {"fresh": False, "error": repr(e)[:120]}

def run():
    stops = [p for p in STOPS if os.path.lexists(p)]
    t = {"skipped": "STOP"} if stops else turn()
    c, b = core(), restic()
    checks = {"no_stop": not stops, "answer": bool(t.get("answer_ok") and t.get("done_status") == "done"),
              "core_ok": c.get("ok") is True, "ttft_le_2s": t.get("ttft_s") is not None and t["ttft_s"] <= 2,
              "restic_offsite_le_24h": b.get("fresh") is True}
    nc = ["факт S03 в ответе", "самоотчёт о теле = nvidia-smi", "DREAM не в FACT", "STOP останавливает фон <=1с"]
    res = {"ts": int(time.time()), "status": "ALIVE" if all(checks.values()) and not nc else "ALIVE_PARTIAL" if checks["answer"] else "NO_ANSWER_OR_STOPPED",
           "checks": checks, "not_checked": nc, "turn": t, "core": c, "restic": b, "stop": stops}
    os.makedirs(H + "/e2e", exist_ok=True)
    with open(H + "/e2e/E2E-%s.json" % time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()), "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return res

if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False))
