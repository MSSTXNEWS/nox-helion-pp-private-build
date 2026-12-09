#!/usr/bin/env python3
"""ИНСТРУМЕНТ ВЛАДЕЛЬЦА (owner-side, НЕ часть контура NOX; NOX его не импортирует и менять не может: tools/* в protected_core).

Запускает владелец на K1 вручную. Всё, что здесь пишется (мандат, манифест ядра, флаг, STOP, потолок ступени, подтверждения),
NOX сам создать/изменить/снять не умеет. Секреты: ключ владельца — ТОЛЬКО файл вне репо (keygen), в stdout/логи не выводится.

  python3 -I tools/owner_tool.py --state DIR [--key-file F] <команда> [опции]
  keygen                      создать ключ владельца (0600), не перезаписывает
  sign-core-manifest          подписать манифест RO-ядра (nox/safety/* + blocker_classifier)
  sign-mandate --ttl-hours H --seconds S --tokens T --units U [--scope sandbox] [--reset-spent]
  enable-exec | disable-exec  создать/удалить state/EXEC_ENABLED_BY_OWNER (снимает reference-only)
  set-step {0,1,3,6,10,15}    потолок ступени пула (state/STEP_CAP)
  seen                        отметка «владелец здесь» (dead-man)
  stop [--hard]               STOP-кран: state/STOP (+ --hard: supervisorctl stop контуров и STOP очереди)
  clear-stop                  снять state/STOP (только владелец; мандат должен быть валиден и stop=false)
  accept TASK_ID --native-receipt SHA256 | reject TASK_ID   принять/отклонить PROPOSED (нативная приёмка владельцем)
  confirm OP                  подтвердить заявку cool-off (канарейка и пр.) после отсрочки
  bringup [--down]            упорядоченный подъём body->brain->cascade->web->bridge по config + health (или обратный останов)
  print-units                 вывести секции supervisor для nox_council/nox_taskadmin/nox_loop (текст; на диск не пишется)
  backup [--keep N]           снимок состояния (поколение с SHA+CRC) в state/backups; verify-backup — restore-проверка последнего поколения (во временный каталог)
  clarify                     список вопросов владельцу: ID со статусом CLARIFY/OWNER (state/passport_dispositions.json + индекс), сгруппировано
  decide SPACE {BUILD|CLOSE|KEEP}   подписанное решение по группе CLARIFY (state/owner_decisions.json); BUILD -> задачи строителям при следующем ingest
  opguards [--storage PATH ...] [--min-free-gib G] [--clock] [--fg-slo S] [--off]   подписанные флаги стражей оборота (state/owner_opguards.json); без флагов стражи выкл
  status                      состояние
"""
from __future__ import annotations
import argparse, hashlib, hmac, json, os, secrets, subprocess, sys, time
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))


def _canon(d: dict) -> bytes:
    return json.dumps({k: v for k, v in d.items() if k != "mac"}, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def _key(a) -> bytes:
    p = a.key_file or os.environ.get("NOX_OWNER_MAC_KEY_FILE")
    if not p: sys.exit("нужен --key-file или env NOX_OWNER_MAC_KEY_FILE")
    k = Path(p).read_bytes().strip()
    if not 32 <= len(k) <= 128: sys.exit("ключ должен быть 32..128 байт")
    return k


def _sign(d: dict, k: bytes) -> dict:
    d = {x: y for x, y in d.items() if x != "mac"}; d["mac"] = hmac.new(k, _canon(d), hashlib.sha256).hexdigest(); return d


def _w(path: Path, data) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp"); tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)); os.replace(tmp, path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", required=True); ap.add_argument("--key-file")
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("keygen"); sp.add_parser("sign-core-manifest"); sp.add_parser("enable-exec"); sp.add_parser("disable-exec")
    bk = sp.add_parser("backup"); bk.add_argument("--keep", type=int, default=5); sp.add_parser("verify-backup"); sp.add_parser("clarify")
    dc = sp.add_parser("decide"); dc.add_argument("space"); dc.add_argument("action", choices=["BUILD", "CLOSE", "KEEP"])
    og = sp.add_parser("opguards"); og.add_argument("--storage", action="append", default=[]); og.add_argument("--min-free-gib", type=float, default=5.0)
    og.add_argument("--clock", action="store_true"); og.add_argument("--fg-slo", type=float, default=0.0); og.add_argument("--off", action="store_true")
    sp.add_parser("seen"); sp.add_parser("clear-stop"); sp.add_parser("status"); sp.add_parser("print-units")
    m = sp.add_parser("sign-mandate")
    m.add_argument("--ttl-hours", type=float, required=True); m.add_argument("--seconds", type=float, required=True)
    m.add_argument("--tokens", type=float, required=True); m.add_argument("--units", type=float, required=True)
    m.add_argument("--scope", default="sandbox"); m.add_argument("--reset-spent", action="store_true")
    s = sp.add_parser("set-step"); s.add_argument("n", type=int, choices=[0, 1, 3, 6, 10, 15])
    st = sp.add_parser("stop"); st.add_argument("--hard", action="store_true")
    ac = sp.add_parser("accept"); ac.add_argument("task_id"); ac.add_argument("--native-receipt", required=True)
    rj = sp.add_parser("reject"); rj.add_argument("task_id")
    cf = sp.add_parser("confirm"); cf.add_argument("op")
    bu = sp.add_parser("bringup"); bu.add_argument("--down", action="store_true"); bu.add_argument("--health-tries", type=int, default=30)
    a = ap.parse_args(argv)
    sd = Path(a.state); sd.mkdir(parents=True, exist_ok=True); os.environ["NOX_STATE_DIR"] = str(sd.resolve())
    if a.key_file: os.environ["NOX_OWNER_MAC_KEY_FILE"] = a.key_file

    if a.cmd == "keygen":
        p = Path(a.key_file or sys.exit("нужен --key-file"))
        if p.exists(): sys.exit("файл ключа уже есть: не перезаписываю")
        fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600); os.write(fd, secrets.token_hex(32).encode()); os.close(fd)
        print("ключ создан:", p, "(0600; храните ВНЕ репозитория, резервную копию — офлайн)"); return 0
    if a.cmd == "sign-core-manifest":
        from nox.safety import protected_core
        _w(sd / "core_manifest.json", _sign({"files": protected_core.core_digest()}, _key(a))); print("манифест ядра подписан:", len(protected_core.core_digest()), "файлов"); return 0
    if a.cmd == "sign-mandate":
        if a.ttl_hours <= 0 or min(a.seconds, a.tokens, a.units) <= 0: sys.exit("TTL и бюджеты должны быть > 0")
        _w(sd / "mandate.json", _sign({"stop": False, "not_after": time.time() + a.ttl_hours * 3600,
                                       "budget": {"seconds": a.seconds, "tokens": a.tokens, "units": a.units}, "scope": [a.scope]}, _key(a)))
        if a.reset_spent: _w(sd / "mandate_spent.json", {"seconds": 0, "tokens": 0, "units": 0})
        print(f"мандат подписан: TTL {a.ttl_hours} ч, бюджет seconds={a.seconds} tokens={a.tokens} units={a.units}"); return 0
    if a.cmd == "enable-exec":
        (sd / "EXEC_ENABLED_BY_OWNER").write_text(f"owner enabled {time.time()}\n"); print("reference-only СНЯТ (EXEC_ENABLED_BY_OWNER создан)"); return 0
    if a.cmd == "disable-exec":
        (sd / "EXEC_ENABLED_BY_OWNER").unlink(missing_ok=True); print("reference-only ВОССТАНОВЛЕН"); return 0
    if a.cmd == "set-step":
        (sd / "STEP_CAP").write_text(str(a.n) + "\n"); print("потолок ступени:", a.n); return 0
    if a.cmd == "seen":
        (sd / "owner_seen").write_text(str(time.time())); print("отметка владельца записана"); return 0
    if a.cmd == "stop":
        (sd / "STOP").write_text(f"{time.time()}\towner stop\n"); print("STOP установлен: воркеры остановятся за один оборот")
        if a.hard:
            _hard_stop(sd)
        return 0
    if a.cmd == "clear-stop":
        from nox.safety import mandate
        try: mandate.load()
        except Exception as e: sys.exit(f"мандат не валиден ({e}); сначала sign-mandate")
        (sd / "STOP").unlink(missing_ok=True); print("STOP снят (владельцем)"); return 0
    if a.cmd in ("accept", "reject"):
        import sqlite3
        db = sqlite3.connect(sd / "taskadmin.sqlite", timeout=20, isolation_level=None)
        if a.cmd == "accept":
            n = db.execute("UPDATE tasks SET status='DONE', receipt_sha=? WHERE task_id=? AND status='PROPOSED'", (a.native_receipt, a.task_id)).rowcount
        else:
            n = db.execute("UPDATE tasks SET status='PARKED' WHERE task_id=? AND status='PROPOSED'", (a.task_id,)).rowcount
        from nox.safety import journal
        journal.append("OWNER_" + a.cmd.upper(), "owner", a.task_id, native_receipt=getattr(a, "native_receipt", ""))
        print(a.cmd, a.task_id, "->", "ok" if n else "нет такого PROPOSED"); return 0 if n else 1
    if a.cmd == "confirm":
        from nox.common import read_json
        pend = read_json(sd / f"owner_pending_{a.op}.json")
        if not pend: sys.exit("нет заявки owner_pending_" + a.op)
        mac = hmac.new(_key(a), f"{a.op}|{pend['requested']}".encode(), hashlib.sha256).hexdigest()
        _w(sd / f"owner_confirm_{a.op}.json", {"op": a.op, "mac": mac}); print("подтверждено:", a.op, "(действует после отсрочки cool-off)"); return 0
    if a.cmd == "backup":
        from nox.heal import backup
        print(json.dumps(backup.backup_state(sd / "backups", keep=a.keep), ensure_ascii=False)); return 0
    if a.cmd == "verify-backup":
        from nox.heal import backup
        gens = sorted((sd / "backups").glob("gen_*"), key=lambda p: int(p.name[4:]))
        if not gens: sys.exit("нет поколений: сначала backup")
        r = backup.restore_check(gens[-1]); print(json.dumps(r, ensure_ascii=False)); return 0 if r.get("restore_ok") else 1
    if a.cmd == "decide":
        from nox.common import read_json
        cur = (read_json(sd / "owner_decisions.json", default={}) or {}).get("decisions", {}); cur[a.space] = a.action
        _w(sd / "owner_decisions.json", _sign({"decisions": cur}, _key(a))); print("решение записано:", a.space, "->", a.action); return 0
    if a.cmd == "opguards":
        d = {}
        if not a.off:
            if a.storage: d["storage"] = {"on": True, "paths": a.storage, "min_free_gib": a.min_free_gib, "min_inode_frac": 0.05}
            if a.clock: d["clock"] = {"on": True, "max_skew_s": 5}
            if a.fg_slo > 0: d["fg_slo"] = {"on": True, "slo_s": a.fg_slo}
        _w(sd / "owner_opguards.json", _sign(d, _key(a))); print("стражи оборота:", sorted(d) or "ВЫКЛ"); return 0
    if a.cmd == "clarify":
        from nox.passport import index
        from collections import defaultdict
        g = defaultdict(list)
        for r in index.load().values():
            if r["disposition"] in ("CLARIFY", "OWNER"): g[(r["disposition"], r["type"], r["space"])].append(r["id"])
        for (d, t, sp_), ids in sorted(g.items()): print(f"{d}\t{t}/{sp_}\t{len(ids)}\t{ids[0]}..{ids[-1]}")
        return 0
    if a.cmd == "print-units":
        from nox.orch import boot
        for name, text in boot.units().items(): print(text)
        return 0
    if a.cmd == "bringup":
        return _bringup(sd, a)
    if a.cmd == "status":
        from nox.orch import boot
        print(json.dumps({"state": str(sd), "exec_enabled": (sd / "EXEC_ENABLED_BY_OWNER").exists(), "stop": (sd / "STOP").exists(),
                          "step_cap": (sd / "STEP_CAP").read_text().strip() if (sd / "STEP_CAP").exists() else None,
                          "preflight": boot.preflight()}, ensure_ascii=False, indent=2)); return 0
    return 2


def _cfg(sd: Path) -> dict:
    from nox.orch import wiring
    return wiring.load_config(sd / "nox_config.json")


def _sup(cfg, verb, name) -> int:
    return subprocess.run([cfg.get("supervisorctl", "supervisorctl"), verb, name], capture_output=True, text=True, timeout=120).returncode


def _hard_stop(sd: Path) -> None:
    import sqlite3
    try:
        cfg = _cfg(sd); names = ["nox_loop", "nox_taskadmin", "nox_council"]
        for n in names: print("supervisorctl stop", n, "rc=", _sup(cfg, "stop", n))
    except Exception as e:
        print("конфиг не прочитан (" + type(e).__name__ + "); выполните вручную: supervisorctl stop nox_loop nox_taskadmin nox_council")
    try:
        db = sqlite3.connect(sd / "taskadmin.sqlite", timeout=20, isolation_level=None)
        db.execute("UPDATE state SET epoch=epoch+1, stopped=1 WHERE id=1"); print("очередь TaskAdmin: STOP защёлкнут (epoch+1)")
    except Exception as e:
        print("очередь не тронута:", type(e).__name__)


def _bringup(sd: Path, a) -> int:
    """Owner-run: упорядоченный подъём слоёв (или обратный останов). Критерий «поднято» = health слоя 2xx (до health-tries секунд)."""
    from nox.orch import cascade, wiring
    cfg = _cfg(sd); lays = cascade.plan(wiring.layers(cfg))
    if a.down:
        for lay in reversed(lays):
            for s in reversed(lay.services): print("stop", s, "rc=", _sup(cfg, "stop", s))
        return 0
    started = []
    for lay in lays:
        for s in lay.services:
            rc = _sup(cfg, "start", s); print("start", s, "rc=", rc); started.append(s)
            if rc != 0: return _rollback(cfg, started, lay.name)
        ok = False
        for i in range(a.health_tries):
            if lay.health(): ok = True; break
            time.sleep(2)
        print(f"слой {lay.name}:", "ПОДНЯТ (health 2xx)" if ok else "НЕ ПОДНЯЛСЯ")
        if not ok: return _rollback(cfg, started, lay.name)
    print("все слои подняты по порядку:", " -> ".join(l.name for l in lays)); return 0


def _rollback(cfg, started, layer) -> int:
    for s in reversed(started): print("rollback stop", s, "rc=", _sup(cfg, "stop", s))
    print("ПОДЪЁМ ПРЕРВАН на слое", layer); return 1


if __name__ == "__main__":
    raise SystemExit(main())
