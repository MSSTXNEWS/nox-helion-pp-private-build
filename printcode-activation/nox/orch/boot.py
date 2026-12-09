"""ACT-START: запуск и самовозобновление контура. Готовность: TL2 в клоне; K1-native — по NOX_LAUNCH_PROCEDURE.md.

ACT-START-01 инициирует владелец (STOP в руке: валидный подписанный мандат) либо согласованный им триггер; не само-эскалируется.
ACT-START-02 порядок: body -> brain -> cascade -> taskadmin -> пул воркеров (ступень 1) -> наращивание при свободном чате.
ACT-START-03 авто-возобновление ТОЛЬКО упавшего контура, при том же мандате (sha мандата не изменился), без новых прав.
ACT-START-04 чат занят — воркеры уступают (см. worker/resource_gate).
Файлы supervisor-юнитов здесь только как ТЕКСТ (units()); на сервер НЕ ставятся. Секретов нет.
"""
from __future__ import annotations
import json, sys, time
from ..common import Hold, state_dir, read_json, atomic_write_json, now
from ..safety import guard, mandate, refonly, journal, stop
from . import cascade, wiring, readiness
from .loop import owner_step_cap
from .taskadmin import TaskAdmin

START_ORDER = ("body", "brain", "cascade", "web", "bridge", "taskadmin", "workers")

def units() -> dict:
    """Текст supervisor-секций (reference): имя -> содержимое. Не записывается на диск этим модулем."""
    def sec(name, cmd, prio):
        return (f"[program:{name}]\ncommand={cmd}\ndirectory=%(ENV_NOX_HOME)s\nautostart=false\nautorestart=unexpected\nstartretries=3\n"
                f"startsecs=0\nexitcodes=0,3,4,5,6\nstopasgroup=true\nkillasgroup=true\nstopwaitsecs=30\npriority={prio}\n"
                f"environment=NOX_STATE_DIR=\"%(ENV_NOX_STATE_DIR)s\",NOX_OWNER_MAC_KEY_FILE=\"%(ENV_NOX_OWNER_MAC_KEY_FILE)s\",PYTHONDONTWRITEBYTECODE=\"1\"\n")
    py = "python3 -E -s -m nox.orch.boot"          # -E: env PYTHON* игнорируется; -s: без user-site; cwd=NOX_HOME кладёт nox в sys.path
    return {"nox_council": sec("nox_council", f"{py} council", 30),
            "nox_taskadmin": sec("nox_taskadmin", f"{py} taskadmin", 40),
            "nox_loop": sec("nox_loop", f"{py} loop", 50)}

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



def run_taskadmin(cfg: dict, stop_after=None, sleep=time.sleep, interval: float = 30.0) -> str:
    """Служба очереди: приём паспорта (идемпотентно), снятие протухших lock по TTL, отчёт владельцу. Предохранители — каждый тик."""
    from ..passport import queue as pqueue
    refonly.require_exec_permission("taskadmin.run")
    admin = TaskAdmin()
    rep = pqueue.ingest(admin, types=cfg.get("passport_types"), limit=cfg.get("passport_limit"))
    journal.append("TASKADMIN_INGEST", "taskadmin", "ok", **{k: v for k, v in rep.items() if isinstance(v, int)})
    n = 0
    while stop_after is None or n < stop_after:
        d = guard.turn_check()
        if not d.allow:
            return "WAITING_OWNER:" + d.reason
        released = admin.release_stale()
        atomic_write_json(state_dir() / "queue_report.json", {"ts": now(), "counts": admin.counts(), "owner": admin.owner_report(), "stale_released": released})
        n += 1
        sleep(interval)
    return "MAX_TICKS"

def run_council(cfg: dict, backend=None) -> None:
    """Полный режим консилиума (после флага владельца): SSE /council + health с mode=full."""
    from ..council import server
    refonly.require_exec_permission("council.run")
    c = cfg.get("council", {})
    lc = wiring.build_live_chat(cfg, backend)                    # /live*, /owner/*, /api/draft, /api/turn на том же порту (HOLD без назначения консилиума)
    server.serve(wiring.build_council(cfg, backend), c.get("host", "127.0.0.1"), int(c.get("port", 8792)), live=lc["live"], chat=lc["chat"])

def run_loop(cfg: dict, backend=None, tester=None, probe=None, max_turns=None) -> str:
    """Пул воркеров. Любая причина остановки по предохранителю -> 'WAITING_OWNER:...' (код выхода 0, supervisor не перезапускает)."""
    refonly.require_exec_permission("loop.run")
    pf = preflight()
    if not pf["allow"]:
        return "WAITING_OWNER:" + pf["reason"]
    pool = wiring.build_pool(cfg, backend, tester, probe)
    atomic_write_json(state_dir() / "loop_state.json", {"running": True, "crashed": False, "mandate_sha": pf["mandate_sha"], "ts": now()})
    try:
        res = pool.run(max_turns=max_turns)
    except BaseException:
        mark_crashed(); raise                       # упал контур (не остановка по предохранителю) -> ACT-START-03 резюм при том же мандате
    st = read_json(state_dir() / "loop_state.json", default={}) or {}
    st.update(running=False, crashed=False, ts=now()); atomic_write_json(state_dir() / "loop_state.json", st)   # штатный выход: резюм не нужен
    journal.append("LOOP_EXIT", "boot", res, stats=json.dumps(pool.stats.get("by_status", {})))
    return res


USAGE = "usage: cd $NOX_HOME && python3 -E -s -m nox.orch.boot {preflight|readiness [--phase pre|post] [--smoke]|ingest|taskadmin|loop|council|resume|status}"

def main(argv=None) -> int:
    """Точка входа supervisor-юнитов. Коды: 0 ок/ожидание владельца · 2 usage · 3 reference-only · 4 guard запретил · 5 конфиг HOLD · 6 readiness не готов."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(USAGE); return 2
    cmd = argv[0]
    if cmd == "status":
        print(json.dumps({"preflight": preflight(), "exec_enabled": refonly.exec_enabled(), "stopped": stop.is_stopped(),
                          "step_cap": owner_step_cap()}, ensure_ascii=False)); return 0
    if cmd == "preflight":
        pf = preflight(); print(json.dumps(pf, ensure_ascii=False)); return 0 if pf["allow"] else 4
    if cmd == "readiness":
        phase = argv[argv.index("--phase") + 1] if "--phase" in argv else "pre"
        rep = readiness.run(phase, smoke="--smoke" in argv)
        print(json.dumps(rep, ensure_ascii=False, indent=2)); return 0 if rep["ready"] else 6
    if cmd not in ("ingest", "taskadmin", "loop", "council", "resume"):
        print(USAGE); return 2
    pf = preflight(); print(json.dumps(pf, ensure_ascii=False))
    if cmd == "council" and not refonly.exec_enabled():
        # слой «cascade» поднимается ДО флага владельца: только health на 127.0.0.1, без доступа к моделям (/council -> 503)
        from ..council import server
        try: cfg = wiring.load_config(allow_placeholders=False)
        except Hold as h: print(str(h)); return 5
        c = cfg.get("council", {})
        print("council: HEALTH-ONLY (reference-only: нет state/EXEC_ENABLED_BY_OWNER)")
        server.serve(None, c.get("host", "127.0.0.1"), int(c.get("port", 8792)), health_only=True); return 0
    if not refonly.exec_enabled():
        print("HOLD_NATIVE_EVIDENCE: reference-only, ничего не запущено (нет state/EXEC_ENABLED_BY_OWNER)"); return 3
    if not pf["allow"]:
        print("HOLD_GUARD:" + pf["reason"]); return 4
    try:
        cfg = wiring.load_config()
    except Hold as h:
        print(str(h)); return 5
    try:
        if cmd == "ingest":
            from ..passport import queue as pqueue
            print(json.dumps(pqueue.ingest(TaskAdmin(), types=cfg.get("passport_types"), limit=cfg.get("passport_limit")), ensure_ascii=False)); return 0
        if cmd == "taskadmin":
            print(run_taskadmin(cfg)); return 0
        if cmd == "loop":
            print(run_loop(cfg)); return 0
        if cmd == "council":
            run_council(cfg); return 0
        if cmd == "resume":                         # ACT-START-03: только упавший контур, тот же мандат
            sup = wiring.Supervisorctl(wiring.all_service_names(cfg) + list(units()))
            res = resume_if_crashed(wiring.layers(cfg), sup.start, sup.stop)
            print("RESUMED" if res else "NOTHING_TO_RESUME"); return 0 if (res is None or res.ok) else 1
    except Hold as h:
        print("HOLD:" + str(h)); return 0 if str(h).startswith(("RESUME_REFUSED", "MANDATE", "QUEUE_STOPPED")) else 4
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
