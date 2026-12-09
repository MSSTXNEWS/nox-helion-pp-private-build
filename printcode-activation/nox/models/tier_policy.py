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
  "HOT": {"residency": "VRAM+RAM", "max_models": None, "evict_order": 3, "note": "только АКТИВНЫЙ набор: 2..4 советника по сложности + критик + сборщик + быстрый подсказчик (fast всегда HOT)"},
  "WARM": {"residency": "DISK", "max_models": None, "evict_order": 2, "note": "пул советников вне активного набора и всё при простое: на диске, быстрый подъём в HOT"},
  "COLD": {"residency": "NONE", "max_models": 0, "evict_order": 1, "note": "ЗАПРЕЩЁН (решение владельца): веса вне HOT/WARM самоудаляются через retention ТОЛЬКО при проверенном источнике (repo+SHA+лицензия); без источника — HOLD владельцу (ACT-MODEL-RETAIN)"},
},
 "supercontext": {"advisors": "2..4 адаптивно (простая 2, средняя 3, сложная 4)", "pool_max": 4, "dialog": "HOT: VRAM+RAM резидентно", "swarm": "простой >60 с: все роли каскада HOT->WARM на диск (кроме fast), рой до 15 AUTO берёт GPU+RAM; веса не удаляются", "idle_threshold_s": 60,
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
    probs = [f"COLD_ON_DISK:{m}" for m, t in live.items() if t == "COLD"] + [f"UNKNOWN_TIER:{m}={t}" for m, t in live.items() if t not in pol["tiers"] and t != "COLD"]
    for t, spec in pol["tiers"].items():
        mx = spec.get("max_models")
        if mx is not None and sum(1 for v in live.values() if v == t) > mx: probs.append(f"OVER_LIMIT:{t}")
    return {"state": "DRIFT" if probs else "OK", "problems": probs}
