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

# ДЕФОЛТ-ПЛАН (предложено координатором, NOX_DECISIONS_AUTO.md §2; владелец может сменить; наблюдение реального VRAM/RAM — на K1). Не подписанная матрица: не активирует правил жёстче.
DEFAULT_PLAN = {
    "proposed_by": "coordinator", "state": "DEFAULT_SET_AWAITING_OWNER_CONFIRMATION", "hardware_assumed": {"vram_gb": 48, "ram_gb": 128, "note": "K1; факт — замером"},
    "HOT": {"where": "VRAM (всегда)", "roles": ["body", "fast", "context"], "plus": "1–2 активных советника текущей волны (бюджет ~24 ГБ)"},
    "WARM": {"where": "RAM (mmap/page-cache), подъём в VRAM 1–1.5 с (замер K1)", "roles": ["r1", "r2", "srch", "r4", "critic", "assembler"], "also": ["генераторы flux/ACE-Step", "модели свода"], "prefetch": "следующая волна RAM->VRAM в фоне"},
    "COLD": "нет нигде; вне HOT/WARM — самоудаление по retention только при repo+SHA+лицензии",
    "preemption": "простой 60 с: советники HOT->WARM, рой берёт VRAM; fast и body/context остаются горячими -> мгновенный ответ при возврате",
}

def default_plan() -> dict: return DEFAULT_PLAN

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
