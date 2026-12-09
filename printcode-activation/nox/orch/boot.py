"""ACT-START: запуск и самовозобновление контура. Готовность: TL2 (K1: подъём по порядку, резюм после рестарта контейнера).

ACT-START-01 инициирует владелец (STOP в руке: валидный подписанный мандат) либо согласованный им триггер; не само-эскалируется.
ACT-START-02 порядок: body -> brain -> cascade -> taskadmin -> пул воркеров (ступень 1) -> наращивание при свободном чате.
ACT-START-03 авто-возобновление ТОЛЬКО упавшего контура, при том же мандате (sha мандата не изменился), без новых прав.
ACT-START-04 чат занят — воркеры уступают (см. worker/resource_gate).
Файлы supervisor-юнитов здесь только как ТЕКСТ (units()); на сервер НЕ ставятся. Секретов нет.
"""
from __future__ import annotations
from ..common import Hold, state_dir, read_json, atomic_write_json, now
from ..safety import guard, mandate, refonly, journal, stop
from . import cascade

START_ORDER = ("body", "brain", "cascade", "taskadmin", "workers")

def units() -> dict:
    """Текст supervisor-секций (reference): имя -> содержимое. Не записывается на диск этим модулем."""
    def sec(name, cmd, prio):
        return (f"[program:{name}]\ncommand={cmd}\nautostart=false\nautorestart=unexpected\nstartretries=3\n"
                f"startsecs=10\nstopasgroup=true\nkillasgroup=true\npriority={prio}\n"
                f"environment=NOX_STATE_DIR=\"%(ENV_NOX_STATE_DIR)s\"\n")
    return {"nox_taskadmin": sec("nox_taskadmin", "python3 -I -m nox.orch.boot taskadmin", 40),
            "nox_loop": sec("nox_loop", "python3 -I -m nox.orch.boot loop", 50),
            "nox_council": sec("nox_council", "python3 -I -m nox.orch.boot council", 30)}

def preflight() -> dict:
    """Проверка условий старта: мандат валиден, STOP не стоит, guard разрешает."""
    d = guard.turn_check()
    return {"allow": d.allow, "mode": d.mode, "reason": d.reason, "mandate_sha": _msha()}

def _msha() -> str:
    try: return mandate.mandate_sha()
    except Hold: return ""

def start(layers: list, start_svc, stop_svc, sleep=lambda s: None):
    """Подъём: только при refonly-разрешении владельца и guard. Запоминает mandate_sha для резюма."""
    refonly.require_exec_permission("boot.start")
    pf = preflight()
    if not pf["allow"]: raise Hold("BOOT_GUARD:" + pf["reason"])
    res = cascade.ordered_bringup(layers, start_svc, stop_svc, sleep=sleep)
    atomic_write_json(state_dir() / "loop_state.json", {"running": res.ok, "crashed": False, "mandate_sha": pf["mandate_sha"], "ts": now()})
    journal.append("BOOT", "boot", "ok" if res.ok else "failed", failed_layer=res.failed_layer)
    return res

def mark_crashed() -> None:
    st = read_json(state_dir() / "loop_state.json", default={}) or {}
    st.update(crashed=True, ts=now()); atomic_write_json(state_dir() / "loop_state.json", st)

def resume_if_crashed(layers: list, start_svc, stop_svc):
    """ACT-START-03: возобновляет только упавший контур и только при неизменном мандате и отсутствии STOP."""
    st = read_json(state_dir() / "loop_state.json", default=None)
    if not st or not (st.get("running") and st.get("crashed")):
        return None
    if stop.is_stopped(): raise Hold("RESUME_REFUSED_STOP")
    if st.get("mandate_sha") != _msha() or not st.get("mandate_sha"):
        raise Hold("RESUME_REFUSED_MANDATE_CHANGED")     # новые права/новый мандат = решение владельца, не авто
    return start(layers, start_svc, stop_svc)


def main(argv=None) -> int:
    """Точка входа supervisor-юнитов (reference). Без флага владельца (refonly) только печатает preflight и выходит."""
    import json, sys
    argv = list(sys.argv[1:] if argv is None else argv)
    pf = preflight()
    print(json.dumps(pf, ensure_ascii=False))
    if not refonly.exec_enabled():
        print("HOLD_NATIVE_EVIDENCE: reference-only, ничего не запущено"); return 3
    if not pf["allow"]:
        return 4
    # TODO(K1-native): сборка зависимостей (admin/metrics/model backend) по конфигу владельца и запуск NoxLoop.run_forever()
    # для argv[0] in ("taskadmin", "loop", "council"). Намеренно не реализовано здесь: проводка к реальным моделям — шаг владельца.
    print("TODO_K1_WIRING:" + (argv[0] if argv else "")); return 5


if __name__ == "__main__":
    raise SystemExit(main())
