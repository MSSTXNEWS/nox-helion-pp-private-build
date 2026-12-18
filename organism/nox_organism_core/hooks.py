"""Hooks для nox_life: on_tick / on_turn_start / on_turn_end / on_sleep.
MODE (soul/MODE): diagnose (по умолчанию) — считаем и пишем только в soul/, ответы не затрагиваются, шина не используется;
apply — дополнительно effects.json, identity_thread.md и записи шины (существующие опкоды). STOP: только status.json.
Чат приоритетнее: необязательные шаги пропускаются при chat_busy или после YIELD_S."""
import os, json
from .common import *
from . import neurochem as N
from .efferent import Efferent, pymdp_adapter
from .chrono_body import chrono_state, Gestalts
from .autobio import Genesis, Chapters, identity_thread
from . import bus

class Organism:
    def __init__(self, root=None):
        self.p = Paths(root); self.nc = N.Neurochem(self.p); self.eff = Efferent(self.p)
        self.chain = Genesis(self.p).verify()          # contract inv.7: chain checked at start
        if not self.chain["ok"]: jappend(self.p.o("errors.jsonl"), {"ts": now(), "err": "organism.genesis_chain_broken", "at": self.chain.get("broken_at")})

    def status(self, extra=None):
        d = {"ts": now(), "iso": iso(), "mode": mode(self.p), "stop": stop_active(self.p), "pymdp": pymdp_adapter()["status"], **(extra or {})}
        atomic_write(self.p.o("status.json"), json.dumps(d, ensure_ascii=False, indent=1)); return d

    def _guard(self):   # STOP is checked first; under STOP only status is written
        if stop_active(self.p): self.status({"state": "stopped_by_STOP", "writes": "status_only"}); return False
        return True

    def on_tick(self):
        t0 = now()
        if not self._guard(): return {"skipped": "STOP"}
        if not self.chain["ok"]: self.status({"state": "genesis_chain_broken"}); return {"skipped": "chain_broken"}
        busy = chat_busy(self.p); res = reserves(self.p)
        snap = self.nc.step(N.collect(self.p))           # cheap math, no LLM
        N.save(self.p, self.nc)
        out = {"axes": snap["axes"], "effects": snap["effects"], "chat_busy": busy, "reserves_ok": res["ok"]}
        if not busy and res["ok"] and now() - t0 < YIELD_S:
            ch = chrono_state(self.p); atomic_write(self.p.o("chrono.json"), json.dumps(ch, ensure_ascii=False, indent=1)); out["phase"] = ch["phase_msk"]
            b = Genesis(self.p).birth()
            gs = Gestalts(self.p).open_items()
            thread = identity_thread(self.p, gs)
            if mode(self.p) == "apply":
                if b: bus.mem_genesis(self.p, b)
                atomic_write(self.p.o("effects.json"), json.dumps(snap["effects"], ensure_ascii=False))
                atomic_write(self.p.o("identity_thread.md"), thread)
                bus.ev_axes(self.p, snap["axes"], reason_refs=["tick"])
                bus.prefix_thread(self.p, thread)
            else:
                atomic_write(self.p.o("identity_thread.preview.md"), thread)
        jappend(self.p.o("axes.jsonl"), {"ts": now(), "mode": mode(self.p), "axes": snap["axes"], "dur_s": round(now() - t0, 3)})
        self.status({"state": "ok", "last_tick_s": round(now() - t0, 3)})
        return out

    def on_turn_start(self, turn_id, who="owner", expected=None, kind="reply"):
        if not self._guard(): return {"skipped": "STOP"}
        jappend(self.p.o("turns.jsonl"), {"ev": "turn_start", "turn": str(turn_id), "who": who, "ts": now()})
        if expected:
            self.eff.expect(turn_id, kind, expected)
            if mode(self.p) == "apply": bus.thought_predict(self.p, turn_id, canon(expected), 0.5)
        return {"ok": True, "mode": mode(self.p)}

    def on_turn_end(self, turn_id, actual=None):
        if not self._guard(): return {"skipped": "STOP"}
        jappend(self.p.o("turns.jsonl"), {"ev": "turn_end", "turn": str(turn_id), "ts": now()})
        r = self.eff.observe(turn_id, actual, self.nc) if actual else {"error": None, "reflect": False, "scar": None}
        if r.get("reflect"):
            N.save(self.p, self.nc)
            if mode(self.p) == "apply": bus.ev_pe(self.p, turn_id, {"turn": str(turn_id)}, actual, r["error"], "turn")
        return r

    def on_sleep(self, day=None, refs=None, summary=None):
        """Chapter only if real refs resolve; otherwise nothing is written for the day."""
        if not self._guard(): return {"skipped": "STOP"}
        if not reserves(self.p)["ok"]: return {"skipped": "reserves"}
        day = day or time.strftime("%Y-%m-%d", time.gmtime(now() + MSK))
        if refs is None: refs = auto_refs(self.p, day)
        ch = Chapters(self.p).write_day(day, refs, summary or f"за {day}: ссылок на реальные записи: {len(refs)}")
        if ch and mode(self.p) == "apply": bus.mem_chapter(self.p, ch)
        return {"chapter": ch, "written": ch is not None}

def auto_refs(p, day):
    """Real refs only: receipts in state/receipts modified on that MSK day."""
    d = os.path.join(p.state, "receipts"); out = []
    try:
        for f in sorted(os.listdir(d))[-200:]:
            if time.strftime("%Y-%m-%d", time.gmtime(os.path.getmtime(os.path.join(d, f)) + MSK)) == day:
                out.append({"type": "receipt", "id": f[:-5] if f.endswith(".json") else f})
    except Exception: pass
    return out[:20]
