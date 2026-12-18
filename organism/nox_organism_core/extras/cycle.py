"""cycle — один цикл в ≥15 мин. STOP первым; чат приоритетнее; резервы измеряются (VRAM неизвестна -> без LLM).
dry (по умолчанию, soul/MIND_MODE): только continuity + проверка ядра + метрики по уже накопленным парам, LLM не вызывается, ставок нет.
live: ставка -> think->analyze -> разрешение ставки по реальному исходу (critic_ok = получен разбираемый PASS/FIX)."""
import os, json
from ..common import *
from . import critic as C
from .calibration import PredictionCalibrator
from .continuity import snapshot
from .beliefs import BeliefGraph

INTERVAL = 900
def mind_mode(p):
    try: m = open(p.o("MIND_MODE")).read().strip().lower()
    except Exception: m = "dry"
    return m if m in ("dry", "live") else "dry"

def run_cycle(p, force=False, caller=C.call, mode=None):
    if stop_active(p): return {"skipped": "STOP"}
    d = os.path.join(p.state, "mind"); last = jload(os.path.join(d, "last_cycle.json"), {})
    if not force and now() - last.get("ts", 0) < INTERVAL: return {"skipped": "interval"}
    if chat_busy(p): return {"skipped": "chat_busy"}
    res = reserves(p); mode = mode or mind_mode(p)
    if not res["ok"]: return {"skipped": "reserves", "reserves": res}
    out = {"ts": now(), "iso": iso(), "mode": mode, "reserves": res}
    atomic_write(os.path.join(d, "last_cycle.json"), json.dumps({"ts": now()}))
    bg = BeliefGraph(p); out["core_ok"] = bg.verify(); out["continuity"] = snapshot(p)
    cal = PredictionCalibrator(p)
    if mode == "live":
        if res["vram_free_gb"] is None: out["llm"] = "skipped_vram_unmeasured"
        else:
            m = cal.metrics()
            goal = f"Дай план из 3 шагов, как набрать больше разрешённых пар прогноз/факт для калибровки (сейчас {m['resolved']})."
            pid = cal.bet("think_critic:probe"); t0 = now()
            r = C.think_critic(p, goal, "NOX. Кратко.", caller=caller, busy=lambda: chat_busy(p) or stop_active(p))
            ms = int((now() - t0) * 1000)
            if r.get("critic_ok") is None: out["llm"] = "yielded_not_counted"
            else:
                out["resolve"] = cal.resolve(pid, r["critic_ok"], ms); out["llm"] = {k: r.get(k) for k in ("stage", "verdict", "verdict_from", "critic_ok", "think", "critic")}
                bg.upsert("probe:think_critic", f"последняя проба: verdict={r['verdict']}", 0.6 if r["critic_ok"] else 0.3, f"calibration:{pid}", "авто-проба цикла")
    out["calibration"] = cal.metrics(); out["beliefs"] = bg.stats()
    atomic_write(os.path.join(d, "cycle_latest.json"), json.dumps(out, ensure_ascii=False, indent=1)); return out
