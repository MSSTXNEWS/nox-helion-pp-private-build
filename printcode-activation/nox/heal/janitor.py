"""ACT-ROLE-HEAL (janitor): единый вход само-исцеления. Готовность: TL2.

janitor_pass() собирает: здоровье эндпоинтов, деградацию ресурсов, протухшие lock, план рестартов. Всё в пределах репо;
ничего не удаляет, не обходит гейты, не выходит за границы мандата.
"""
from __future__ import annotations
from . import healthcheck, evict, supervisor
from ..orch.taskadmin import TaskAdmin

def janitor_pass(admin: TaskAdmin, metrics, registry, base_url: str, fetch=None, watchdog_cfg=None, wd_state=None,
                 models_root=None, apply_retention: bool = False) -> dict:
    rep = {}
    if fetch is not None:
        res = healthcheck.probe(base_url, fetch)
        rep["health"] = [(r.endpoint, r.ok) for r in res]
        rep["isolated"] = healthcheck.isolate_degraded(res)
    rep["evict_plan"] = evict.plan(metrics, registry)
    if models_root is not None:                      # ACT-MODEL-RETAIN: план всегда; удаление — только apply_retention + флаг владельца + guard
        from ..models import retention
        rp = retention.plan(registry, models_root)
        rep["retention_plan"] = {"delete_files": len(rp["delete"]), "hold": rp["hold"], "keep": rp["keep"]}
        if apply_retention:
            rep["retention_applied"] = retention.apply(rp, registry, models_root)
    rep["stale_locks_released"] = admin.release_stale()
    if watchdog_cfg is not None:
        rep["supervisor"] = supervisor.step(watchdog_cfg, wd_state if wd_state is not None else {}, apply=False)
    return rep
