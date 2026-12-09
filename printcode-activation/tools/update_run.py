#!/usr/bin/env python3
"""ИСПОЛНИТЕЛЬ ФАЗ ОБНОВЛЕНИЯ (owner-side; тонкая обёртка над nox/orch/update_procedure.py; все предохранители — внутри фаз: EXEC_ENABLED_BY_OWNER + guard + журнал).
  python3 -I tools/update_run.py --state DIR stop                 фаза A: STOP + остановка служб в обратном порядке + update_quiesced.json
  python3 -I tools/update_run.py --state DIR remove [--apply]     фаза B: без --apply только ПЛАН удаления (COLD с repo+SHA+лицензией); --apply — поштучно, после quiesced и снятого STOP
  python3 -I tools/update_run.py --state DIR load [--download]    фаза C: план загрузки HOT/WARM (pinned SHA + лицензия); --download выполняет runner'ом (huggingface-cli по плану)
  python3 -I tools/update_run.py --state DIR verify [--observed a,b,c] [--live URL]   фаза D: verify_complete (службы/роли/ядра/советники/осознанность/Шаг 0); --observed — имена моделей, которые ВАШ зонд видит в VRAM+RAM
Коды: 0 успех · 1 INCOMPLETE/HOLD · 2 usage. Ничего не запускает автономно; STOP снимает только владелец (owner_tool clear-stop)."""
from __future__ import annotations
import argparse, json, os, subprocess, sys, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--state", required=True); sp = ap.add_subparsers(dest="cmd", required=True); sp.add_parser("stop")
    r = sp.add_parser("remove"); r.add_argument("--apply", action="store_true"); l = sp.add_parser("load"); l.add_argument("--download", action="store_true")
    v = sp.add_parser("verify"); v.add_argument("--observed", default=""); v.add_argument("--live", default="")
    a = ap.parse_args(argv); os.environ["NOX_STATE_DIR"] = str(Path(a.state).resolve())
    from nox.common import Hold
    from nox.orch import update_procedure as U, wiring
    try:
        cfg = wiring.load_config(); sup = wiring.Supervisorctl(wiring.all_service_names(cfg), extra=cfg.get("supervisorctl") or []); reg = wiring.build_registry(cfg)
        up = lambda: [s for s in wiring.all_service_names(cfg) if "RUNNING" in sup.status(s)]
        if a.cmd == "stop": ev = U.phase_stop(up, sup.stop); print(json.dumps(ev, ensure_ascii=False)); return 0 if ev["ok"] else 1
        if a.cmd == "remove": print(json.dumps(U.phase_remove(reg, cfg.get("models_root", "."), apply=a.apply), ensure_ascii=False)); return 0
        if a.cmd == "load":
            lc = wiring.build_live_chat(cfg); runner = (lambda argv: subprocess.run(argv, timeout=36000).returncode) if a.download else None
            print(json.dumps(U.phase_load(reg, lc.get("residency"), runner), ensure_ascii=False)); return 0
        lc = wiring.build_live_chat(cfg); res = lc.get("residency")
        if res is not None: res.mark_observed([x for x in a.observed.split(",") if x])
        aw = None
        if a.live:
            from nox.orch import awareness
            d = json.loads(urllib.request.urlopen(a.live.rstrip("/") + "/live/signals", timeout=5).read()); ok = (d.get("presence") or {}).get("status") == "LIVE"
            aw = type("A", (), {"last": {"ok": ok}, "fresh": lambda s, last: bool(last.get("ok"))})()
        from nox.memory.s03 import S03; ok_core = S03.open().integrity()["ok"]; cores = {"LONG": ok_core, "WORKING": ok_core, "TASK": ok_core}
        from nox.orch import step0cascade as S0
        try: S0.run("VERIFY", "v", {"spec": "verify_complete", "acceptance": ["ok"]}, S0.Sources()); s0 = True
        except Hold: s0 = False
        up_s = up(); mm = cfg["backend"]["model_map"]; roles = [k for k in mm if not k.startswith("_") and mm[k]]
        rep = U.verify_complete(wiring.all_service_names(cfg), up_s, roles, roles, cores, res, aw, s0); print(json.dumps(rep, ensure_ascii=False)); return 0 if rep["complete"] else 1
    except Hold as h: print(json.dumps({"status": "HOLD", "reason": str(h)}, ensure_ascii=False)); return 1


if __name__ == "__main__": sys.exit(main())
