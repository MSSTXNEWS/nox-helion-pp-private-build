"""CAN-BLK-018 TIER_POLICY_DRIFT (K-17: BUILD): черновая матрица HOT/WARM/COLD + детектор дрейфа. Готовность: TL1 (клон).

Матрица — ЧЕРНОВИК: числа лимитов не выдуманы (None = задаёт владелец/замер K1). Активной считается только матрица, подписанная владельцем
(state/tier_policy.json с mac как у мандата, ВО-42). Неподписанная -> DRAFT_UNSIGNED, правила жёстче «по умолчанию» не вводятся.
drift(live): сравнивает живой набор тиров с активной матрицей; нет подписи/нет живых данных -> UNKNOWN (не PASS).
"""
from __future__ import annotations
from ..common import state_dir, read_json
from ..safety import mandate

DRAFT = {
 "version": "draft-1",
 "tiers": {
  "HOT": {"residency": "VRAM", "max_models": None, "evict_order": 3, "note": "резидентно для чата/консилиума"},
  "WARM": {"residency": "RAM", "max_models": None, "evict_order": 2, "note": "быстрый подъём в HOT"},
  "COLD": {"residency": "DISK", "max_models": None, "evict_order": 1, "note": "не удаляется без проверки handles/owner (ACT-MODEL-RETAIN)"},
},
 "supercontext": {"advisors": 3, "dialog": "HOT: VRAM+RAM резидентно", "swarm": "WARM: на диск, веса не удаляются", "idle_threshold_s": 60,
                  "return_deadline_s": None, "note": "return_deadline_s=None: измеряет K1/задаёт владелец; имена моделей назначает владелец (не выдуманы)"},
}

def active() -> dict:
    d = read_json(state_dir() / "tier_policy.json", default=None)
    if isinstance(d, dict) and mandate.verify_mac(d) and isinstance(d.get("tiers"), dict):
        return {"state": "SIGNED", **d}
    return {"state": "DRAFT_UNSIGNED", **DRAFT}

def drift(live: dict) -> dict:
    """live: {model: tier}. Возвращает {state, problems}. UNKNOWN, пока матрица не подписана или нет live."""
    pol = active()
    if pol["state"] != "SIGNED" or not live:
        return {"state": "UNKNOWN", "problems": ["POLICY_UNSIGNED" if pol["state"] != "SIGNED" else "NO_LIVE_DATA"]}
    probs = [f"UNKNOWN_TIER:{m}={t}" for m, t in live.items() if t not in pol["tiers"]]
    for t, spec in pol["tiers"].items():
        mx = spec.get("max_models")
        if mx is not None and sum(1 for v in live.values() if v == t) > mx: probs.append(f"OVER_LIMIT:{t}")
    return {"state": "DRIFT" if probs else "OK", "problems": probs}
