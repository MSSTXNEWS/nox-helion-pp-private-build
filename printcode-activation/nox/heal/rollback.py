"""ACT-HEAL-03 авто-откат канарейки при провале метрик (rollback к последней зелёной сборке). Готовность: TL2 (K1).

Ведёт реестр зелёных сборок (state/green_builds.json: упорядоченный список sha). Метрики канарейки сравниваются с порогами;
при провале возвращает ПЛАН отката (argv git/supervisor), исполнение — только через refonly+guard вызывающим.
Откат никогда не трогает защищённое ядро и не удаляет данные.
"""
from __future__ import annotations
from ..common import state_dir, read_json, atomic_write_json, Hold

def record_green(sha: str) -> None:
    p = state_dir() / "green_builds.json"
    lst = read_json(p, default=[]) or []
    if sha not in lst: lst.append(sha)
    atomic_write_json(p, lst[-20:])

def last_green(exclude: str = "") -> str:
    for sha in reversed(read_json(state_dir() / "green_builds.json", default=[]) or []):
        if sha != exclude: return sha
    raise Hold("NO_GREEN_BUILD_TO_ROLL_BACK")

def evaluate_canary(metrics: dict, thresholds: dict) -> list:
    """Возвращает список нарушений. Отсутствующая метрика = нарушение (fail-closed)."""
    bad = []
    for k, (op, lim) in thresholds.items():
        v = metrics.get(k)
        if v is None or (op == "<=" and v > lim) or (op == ">=" and v < lim):
            bad.append(k)
    return bad

def rollback_plan(current_sha: str, metrics: dict, thresholds: dict) -> dict:
    bad = evaluate_canary(metrics, thresholds)
    if not bad:
        return {"action": "KEEP", "violations": []}
    tgt = last_green(exclude=current_sha)
    return {"action": "ROLLBACK_PLAN", "violations": bad, "to": tgt,
            "argv": [["git", "checkout", "--detach", tgt]], "executes": "ONLY_VIA_GUARD_AND_REFONLY"}
