"""K-15 CAN-FORG: забытые, но дешёвые пункты переносятся в код до удаления исходников. Готовность: TL1 (клон; живые эндпоинты/хост — K1).

FORG-001 монитор советников (данные для /v7/advisors/status; HTTP-слой — чат-шлюз на K1) · FORG-002 флаг ModelScope (по умолчанию ВЫКЛ) ·
FORG-003 реестр cpu_roles и порты 8301-8309 вне скана 8090-8200 · FORG-004 проверка reasoning-budget (0 у reasoning-модели = дефект) ·
FORG-006 план ionice/oom_score_adj (только ПЛАН; применение — supervisor на K1 под refonly).
"""
from __future__ import annotations
import os
from ..common import state_dir, read_json

SCAN_RANGE = (8090, 8200)
CPU_ROLE_PORTS = (8301, 8309)


def advisors_status(probe) -> dict:
    """probe(name)->{ok,latency_ms}|None. Нет ответа = DOWN/UNKNOWN, не OK."""
    from ..council import advisors
    out = {}
    names = [a.name for a in advisors.DEFAULT_ADVISORS]
    for n in names:
        try: r = probe(n)
        except Exception: r = None
        out[n] = ("UNKNOWN" if r is None else "UP" if r.get("ok") else "DOWN")
    return {"advisors": out, "up": sum(v == "UP" for v in out.values()), "total": len(out)}


def modelscope_enabled() -> bool:
    return os.environ.get("NOX_USE_MODELSCOPE", "0") == "1"           # на сервере DNS-блок: по умолчанию выключено


def validate_cpu_roles(reg) -> list:
    """Реестр {role: {port, ...}}: порт в 8301-8309 и вне 8090-8200, без дублей."""
    if not isinstance(reg, dict): return ["NOT_A_DICT"]
    bad, seen = [], {}
    for role, spec in reg.items():
        p = (spec or {}).get("port")
        if type(p) is not int or not (CPU_ROLE_PORTS[0] <= p <= CPU_ROLE_PORTS[1]): bad.append(f"PORT_OUT_OF_RANGE:{role}")
        elif p in seen: bad.append(f"PORT_DUP:{role}:{seen[p]}")
        else: seen[p] = role
    return bad


def load_cpu_roles() -> dict:
    return read_json(state_dir() / "cpu_roles.json", default={}) or {}


def check_reasoning_budget(model_cfg: dict) -> list:
    """FORG-004: у reasoning-модели бюджет 0 выключает рассуждения (ФАКТ из баг-репорта) -> дефект."""
    bad = []
    for name, c in (model_cfg or {}).items():
        if c.get("reasoning") and (c.get("reasoning_budget") in (0, None)): bad.append(f"REASONING_BUDGET_ZERO:{name}")
    return bad


def priority_plan(services: dict) -> list:
    """FORG-006: план (не выполнение). {svc: {pid?}} -> команды для supervisor; применять только под refonly/мандатом на K1."""
    plan = []
    for svc, s in services.items():
        if svc == "judge_service": plan.append({"svc": svc, "op": "ionice", "args": ["-c3"]})
        if svc == "distill_v2": plan.append({"svc": svc, "op": "oom_score_adj", "args": [700]})
    return plan
