"""ПРОЦЕДУРА ОБНОВЛЕНИЯ NOX (STOP -> удаление старого по правилу удержания -> загрузка нового -> полный запуск по канону). Готовность: TL1 (клон; исполнение на K1 — владелец).
Фазы и их предохранители (ничего не запускается при импорте; каждое исполнение: EXEC_ENABLED_BY_OWNER + guard.turn_check + журнал):
 A. phase_stop      корректный STOP (fail-closed): stop.engage -> службы в ОБРАТНОМ порядке bringup (мост->веб->каскад->мозг->тело) -> проверка «ничего не запущено» -> свидетельство quiesced.json.
 B. phase_remove    ТОЛЬКО retention.plan/apply: удаляются лишь COLD-файлы с проверенным источником (repo + 40-hex SHA + открытая лицензия); на диске остаются HOT+WARM; единственные копии/архив кода/pinned-советники
                    не трогаются (HOLD_NO_SOURCE / keep); требует свидетельство quiesced + отсутствие STOP (снимает ВЛАДЕЛЕЦ после остановки служб) + журнал по каждому файлу.
 C. phase_load      планы загрузки HOT/WARM (pinned revision + лицензия), 3 советника HOT резидентно (residency.validate), 3 ядра памяти, суперконтекст; загрузка — инъектируемый runner под флагом.
 D. phase_bringup   cascade.ordered_bringup: body -> brain -> cascade -> web -> bridge (+taskadmin, workers); затем verify_complete(): ничего не забыто (службы, роли, ядра памяти, советники HOT,
                    Шаг 0 каскад, осознанность), иначе INCOMPLETE со списком пропущенного.
Автономный цикл НЕ стартует: лестница 1->15 — под STEP_CAP владельца, подпись мандата и снятие STOP — действия владельца (OWNER_GATES)."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Callable, Optional
from ..common import Hold, state_dir, now, atomic_write_json, read_json, sha256_text
from ..safety import guard, journal, refonly, stop, mandate

ORDER = ("body", "brain", "cascade", "web", "bridge", "taskadmin", "workers")
QUIESCED = "update_quiesced.json"
OWNER_GATES = ("1. подписать мандат (tools/owner_tool) и выставить NOX_OWNER_MAC_KEY_FILE", "2. создать state/EXEC_ENABLED_BY_OWNER (после PREFLIGHT, readiness --phase pre = READY)",
               "3. после фазы A и проверки «службы остановлены» — снять STOP (только владелец; код снять не может)", "4. state/STEP_CAP=1, затем 3/6/10/15 по результатам замеров (лестница 1->15)",
               "5. назначить 3 советника суперконтекста и подписать матрицу HOT/WARM/COLD (CAN-BLK-018/RULE-410)")
REQUIRED_CORES = ("LONG", "WORKING", "TASK")


def checklist() -> list:
    """Пошаговый чек-лист (ID шагов стабильны). Возвращает список {id, phase, what, guard, evidence}."""
    S = []
    def a(i, ph, what, g, ev): S.append({"id": i, "phase": ph, "what": what, "guard": g, "evidence": ev})
    a("UPD-00", "PRE", "readiness --phase pre = READY; бэкап (архив кода и веса не трогаем)", "read-only", "readiness JSON")
    a("UPD-01", "A", "STOP: stop.engage(reason)", "fail-closed", "state/STOP")
    a("UPD-02", "A", "остановить службы bridge->web->cascade->brain->body (+workers/taskadmin) и дождаться не-запущенности", "refonly", "update_quiesced.json")
    a("UPD-03", "A", "владелец проверяет quiesced и снимает STOP", "OWNER", "STOP отсутствует")
    a("UPD-04", "B", "retention.plan: что удалить (COLD с источником), что держать (HOT+WARM+pinned), что HOLD", "plan чистый", "отчёт плана")
    a("UPD-05", "B", "retention.apply: поштучно, журнал, только после quiesced", "refonly+guard+quiesced", "журнал DELETE_FILE")
    a("UPD-06", "C", "download_plan HOT/WARM (pinned revision, лицензия AUTO_OK) и загрузка runner-ом", "refonly+guard", "манифест SHA")
    a("UPD-07", "C", "residency.validate: 3 советника назначены, источник проверен; promote до HOT (VRAM+RAM)", "guard", "observed_hot=3")
    a("UPD-08", "C", "3 ядра памяти (LONG/WORKING/TASK) доступны; чтение LONG после рестарта", "read", "verify_complete.cores")
    a("UPD-09", "D", "ordered_bringup body->brain->cascade->web->bridge; health-хуки; откат при сбое", "refonly+guard", "journal BRINGUP_LAYER_OK")
    a("UPD-10", "D", "verify_complete: все службы/роли/ядра/советники/Шаг0/осознанность на месте", "read", "complete=True")
    a("UPD-11", "D", "readiness --phase post = READY; авто-цикл НЕ стартует, пока владелец не поставит STEP_CAP и не запустит loop", "OWNER", "readiness post")
    return S


def phase_stop(running: Callable[[], list], stop_svc: Callable[[str], int], reason: str = "update") -> dict:
    refonly.require_exec_permission("update.stop")
    stop.engage("update:" + reason)                          # STOP первым: fail-closed, дальше любой guard запрещает работу
    stopped, failed = [], []
    for layer in reversed(ORDER):
        for svc in [s for s in running() if layer in s]:
            (stopped if stop_svc(svc) == 0 else failed).append(svc)
    left = list(running())
    ok = not left and not failed
    ev = {"ts": now(), "ok": ok, "stopped": stopped, "failed": failed, "left_running": left}; ev["sha"] = sha256_text(json.dumps(ev, sort_keys=True))
    atomic_write_json(state_dir() / QUIESCED, ev); journal.append("UPDATE_STOP", "update", "ok" if ok else "NOT_QUIESCED", left=",".join(left))
    return ev


def _quiesced() -> dict:
    ev = read_json(state_dir() / QUIESCED, default=None)
    if not isinstance(ev, dict) or ev.get("ok") is not True or ev.get("left_running"): raise Hold("UPDATE_NOT_QUIESCED")
    body = {k: v for k, v in ev.items() if k != "sha"}
    if sha256_text(json.dumps(body, sort_keys=True)) != ev.get("sha"): raise Hold("UPDATE_QUIESCED_TAMPERED")
    return ev


def phase_remove(reg, models_root, apply: bool = False, deleter=None) -> dict:
    from ..models import retention
    plan = retention.plan(reg, models_root)
    rep = {"plan": {"delete_files": len(plan["delete"]), "hold": plan["hold"], "keep": plan["keep"], "truncated": plan.get("truncated", False)}, "applied": None}
    if apply:
        _quiesced()                                           # без остановки служб ничего не удаляем
        if stop.is_stopped(): raise Hold("UPDATE_STOP_NOT_LIFTED_BY_OWNER")
        rep["applied"] = retention.apply(plan, reg, models_root, **({"deleter": deleter} if deleter else {}))
        journal.append("UPDATE_REMOVE", "update", "applied", deleted=len(rep["applied"].get("deleted", [])))
    return rep


def phase_load(reg, residency=None, runner: Optional[Callable[[list], int]] = None) -> dict:
    from ..models import absorb
    plans = {m.name: absorb.download_plan(m) for m in list(reg._m.values()) if m.tier in ("HOT", "WARM")}
    if residency is not None: residency.validate()
    out = {"plans": {k: v["status"] for k, v in plans.items()}, "downloaded": [], "blocked": sorted(k for k, v in plans.items() if v["status"] != "PLANNED_REFERENCE_ONLY")}
    if runner is not None:
        for k, v in plans.items():
            if v["status"] == "PLANNED_REFERENCE_ONLY": (out["downloaded"] if absorb.execute_download(v, runner) == 0 else out["blocked"]).append(k)
    return out


def phase_bringup(layers: list, start_svc, stop_svc, sleep=lambda s: None):
    from . import boot
    return boot.start(layers, start_svc, stop_svc, sleep=sleep)


def verify_complete(expected_services, up_services, expected_roles, active_roles, cores: dict, residency=None, awareness=None, step0_ok: bool = False) -> dict:
    """Ничего не забыто: каждое пропущенное — в missing (пустой список = complete). Не подменяет нативные доказательства: только сверка множеств."""
    missing = []
    missing += [f"service:{s}" for s in sorted(set(expected_services) - set(up_services))]
    missing += [f"role:{r}" for r in sorted(set(expected_roles) - set(active_roles))]
    missing += [f"core:{c}" for c in REQUIRED_CORES if not cores.get(c)]
    if residency is None: missing.append("advisors:NOT_DESIGNATED")
    elif not residency.advisors_hot(): missing.append("advisors:NOT_OBSERVED_HOT")
    if awareness is None or not awareness.fresh(awareness.last or {}): missing.append("awareness:STALE")
    if not step0_ok: missing.append("step0_cascade:NOT_VERIFIED")
    return {"complete": not missing, "missing": missing, "order": list(ORDER)}
