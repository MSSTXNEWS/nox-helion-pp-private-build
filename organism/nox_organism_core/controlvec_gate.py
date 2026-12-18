"""controlvec_gate — ТОЛЬКО заготовка. Не волна 1 (SOUL-155, ступень S3): llama-server задаёт control vectors при старте, профили 2-4,
смена только в простое/сне. applied=False по умолчанию. Здесь НЕТ кода, трогающего модель/сервер: гейт лишь решает «можно ли».
Включение: слово владельца (controlvec_owner_approval.json) + receipt тестов; откат одной командой: python -m nox_organism_core.controlvec_gate rollback"""
import sys, json
from .common import *

RANGE = (0.15, 0.45)
PROFILES = (2, 3, 4)

class Gate:
    def __init__(self, p): self.p = p; self.f = p.o("controlvec.json")
    def state(self): return jload(self.f, {"applied": False, "strength": None, "reason": "default_off"})
    def request(self, strength, profile=2):
        if stop_active(self.p): return {"allowed": False, "reason": "STOP", "applied": False}
        if strength != strength or not (RANGE[0] <= strength <= RANGE[1]): return {"allowed": False, "reason": f"strength outside {RANGE}", "applied": False}
        if profile not in PROFILES: return {"allowed": False, "reason": "profile must be 2..4", "applied": False}
        ap = jload(self.p.o("controlvec_owner_approval.json"), None)
        if not ap or ap.get("approved") is not True or not ap.get("owner_word"): return {"allowed": False, "reason": "no_owner_approval", "applied": False}
        tp = jload(self.p.o("controlvec_tests_passed.json"), None)
        if not tp or tp.get("passed") is not True or not tp.get("receipt"): return {"allowed": False, "reason": "no_tests_receipt", "applied": False}
        if chat_busy(self.p): return {"allowed": False, "reason": "change_only_in_idle_or_sleep", "applied": False}
        return {"allowed": True, "reason": "gate_open", "strength": strength, "profile": profile, "applied": False,
                "note": "gate only; applying (llama-server start flags) is a separate owner-run step, not implemented here"}
    def mark_applied(self, strength, profile=2):
        d = self.request(strength, profile)
        if not d["allowed"]: return d
        atomic_write(self.f, json.dumps({"applied": True, "strength": strength, "profile": profile, "ts": now()})); return {**d, "applied": True}
    def rollback(self):
        atomic_write(self.f, json.dumps({"applied": False, "strength": None, "reason": "rolled_back", "ts": now()})); return self.state()

if __name__ == "__main__":
    g = Gate(Paths())
    print(g.rollback() if "rollback" in sys.argv else g.state())
