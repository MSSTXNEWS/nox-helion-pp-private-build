"""nox_advisor_scan: asks analyze+reflex (:8200) for stopper/blocker HYPOTHESES; each is verified by a whitelisted fact check.
Never executes advice; output only to hypotheses.jsonl + journal."""
import json, os, re
from .common import *
from .selfheal import run_check, sup_status

NAME = "nox_advisor_scan"
HYP = os.path.join(HEAL, "hypotheses.jsonl")
PROMPT = ("Ты аналитик инфраструктуры NOX. По данным назови до 5 возможных стопперов/блокеров. Ответ СТРОГО JSON-список: "
          '[{"hypothesis":"...","check":{"type":"file_exists|file_absent|port_health|supervisor_state|disk_free_gib|file_min_size","path":"","port":0,"program":"","state":"RUNNING","min":0,"min_bytes":0}}]. '
          "Только проверяемые фактом гипотезы; check описывает ЗДОРОВОЕ состояние (провал check = стоппер подтверждён).\n")

def extract_json(txt):
    m = re.search(r"\[.*\]", txt or "", re.S)
    try: return json.loads(m.group(0)) if m else []
    except Exception: return []

def tick():
    ctx = {"sup_not_running": {k: v for k, v in sup_status().items() if v != "RUNNING"}, "reserves": reserves(),
           "recent": [j for j in journal_tail(100) if j.get("kind") in ("error", "restart", "reserve_breach", "restart_budget_exhausted")][-15:]}
    seen = 0
    for role in ("analyze", "reflex"):
        out, why = role_call(role, [{"role": "user", "content": PROMPT + json.dumps(ctx, ensure_ascii=False)[:6000]}], 500)
        if out is None: journal(NAME, "skip", role=role, why=why); continue
        for h in extract_json(out)[:5]:
            if not isinstance(h, dict) or not isinstance(h.get("check"), dict): continue
            try: ok, ev = run_check(h["check"])
            except Exception as e: ok, ev = None, f"check_error {e}"
            status = "UNVERIFIABLE" if ok is None else ("REFUTED" if ok else "CONFIRMED")  # check = 'healthy condition'
            rec = {"ts": iso(), "role": role, "hypothesis": str(h.get("hypothesis"))[:300], "check": h["check"], "status": status, "evidence": ev}
            with open(HYP, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            journal(NAME, "hypothesis", status=status, text=rec["hypothesis"][:120], evidence=ev); seen += 1
    heartbeat(NAME, state="ok", hypotheses=seen)

if __name__ == "__main__":
    run_service(NAME, tick, 900)
