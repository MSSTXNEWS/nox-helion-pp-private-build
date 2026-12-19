import hashlib, http.server, json, os, pathlib, shutil, stat, sys, tempfile, threading, time, unittest
A = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(A)); K = A.parent
_FAKE = pathlib.Path(tempfile.mkdtemp()) / "fake_supervisorctl.sh"
_FAKE.write_text("#!/bin/bash\n# тесты не трогают боевой supervisor\n[ \"$1\" = status ] && echo \"${2:-x} RUNNING pid 1, uptime 0:00:10\"\nexit 0\n"); os.chmod(_FAKE, 0o755)
os.environ["NOX_SUPERVISORCTL"] = str(_FAKE)  # до импорта nox_autopilot (SUPCTL читается на импорте)
import rails, nox_autopilot as N

class Clock:
    def __init__(s, t=1_800_000_000): s.t = t
    def __call__(s): return s.t

def srv(files, hits=None):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(s, *a): pass
        def do_GET(s):
            if s.path in files: b = files[s.path]; s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
            else: s.send_response(404); s.send_header("Content-Length", "0"); s.end_headers()
    sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=sv.serve_forever, daemon=True).start(); return sv

def make(files=None, **over):
    root = pathlib.Path(tempfile.mkdtemp()); g = json.loads((K / "config/autopilot_gates.json").read_text())
    sv = srv(files or {"/ok": b"ok"}); port = sv.server_port
    g.update(stop_paths=[str(root / "channel/STOP")], allow_http_hosts=["127.0.0.1"], pip_python=sys.executable, pip_constraints=str(root / "none.txt"),
             purge_live_probes=[{"name": "p", "url": "http://127.0.0.1:%d/ok" % port, "expect": 200}], purge_hold_hours=1, live_config_globs=["config/*.yaml"],
             workers={"min": 6, "max": 48, "step": 6, "cooldown_s": 0, "env": "NOX_SWARM_100CH_WORKERS", "conf": str(root / "sw.conf")},
             reserves={"vram_gib": 0, "ram_gib": 0, "ssd_gib": 0}, restart_allow=g["restart_allow"] + ["nox_fake"], max_consecutive_failures=3, pause_s=100)
    g.update(over); (root / "config").mkdir(); (root / "channel").mkdir(); gp = root / "config/g.json"; gp.write_text(json.dumps(g))
    pin = root / "config/g.sha256"; pin.write_text(hashlib.sha256(gp.read_bytes()).hexdigest() + "\n"); os.chmod(gp, 0o444); os.chmod(pin, 0o444)
    clk = Clock(); ap = N.Autopilot(root, gp, pin, clock=clk, sleep=lambda x: None); ap.srv = sv; ap.clk = clk; return ap, root, port

class T(unittest.TestCase):
    def test_off_flag_is_skipped_not_failed(self):
        ap, root, _ = make(); (root / "state").mkdir(exist_ok=True); (root / "state/selfheal.off").write_text("")
        N.SUPCTL = str(_FAKE); orig = ap.sup_state; ap.sup_state = lambda prog: ("STOPPED", prog + " STOPPED")
        st = ap.act({"id": "restart:nox_selfheal:t", "kind": "restart_service", "params": {"program": "nox_selfheal"}})
        self.assertEqual(st, "SKIPPED"); self.assertEqual(ap.cons_fail, 0); ap.sup_state = orig

    def test_stop(self):
        ap, root, _ = make(); (root / "channel/STOP").touch(); before = sorted(os.listdir(root / "channel"))
        self.assertEqual(ap.step(), "HALTED_STOP")
        with self.assertRaises(rails.Halt): ap.act({"id": "x", "kind": "smoke", "params": {"argv": ["ls"]}})
        self.assertEqual(ap.ledger_rows(), []); self.assertEqual(sorted(os.listdir(root / "channel")), before)  # не создаёт/не удаляет STOP
        (root / "channel/STOP").unlink(); self.assertEqual(ap.step(), "RUNNING")  # возобновление только когда владелец снял STOP
    def test_stop_mid_download(self):
        data = os.urandom(3 << 20); ap, root, port = make({"/f": data})
        calls = {"n": 0}; orig = ap.R.guard_stop
        def gs():
            calls["n"] += 1
            if calls["n"] >= 4: (root / "channel/STOP").touch()
            orig()
        ap.R.guard_stop = gs
        a = {"id": "d1", "kind": "download", "params": {"url": "http://127.0.0.1:%d/f" % port, "dest": "pkg/f.bin", "sha256": hashlib.sha256(data).hexdigest()}}
        with self.assertRaises(rails.Halt): ap.act(a)
        self.assertFalse((root / "pkg/f.bin").exists()); self.assertTrue(ap.ledger_rows()[-1]["status"].startswith("ABORTED_STOP"))
    def test_forbidden(self):
        ap, root, _ = make()
        for aid, a in [("o1", {"kind": "train", "params": {}}), ("o2", {"kind": "smoke", "params": {"argv": ["cat", str(root / "channel/STOP")]}}),
                       ("o3", {"kind": "feed", "params": {"branch": "main"}}), ("o5", {"kind": "restart_service", "params": {"program": "nox_web_server"}}), ("o4", {"kind": "download", "params": {"url": "https://huggingface.co/x", "dest": "pkg/x", "note": "HF_TOKEN=abc"}})]:
            self.assertEqual(ap.act(dict(a, id=aid)), "OWNER_QUEUE", aid)
        for aid, a in [("d1", {"kind": "restart_service", "params": {"program": "nox_drive_channel"}}), ("d2", {"kind": "restart_service", "params": {"program": "caddy"}}),
                       ("d3", {"kind": "download", "params": {"url": "https://evil.example/x", "dest": "pkg/x"}}), ("d4", {"kind": "download", "params": {"url": "https://huggingface.co/x", "dest": "etc/x"}}),
                       ("d5", {"kind": "quarantine", "params": {"path": "models/memory"}}), ("d6", {"kind": "quarantine", "params": {"path": "models"}}),
                       ("d7", {"kind": "smoke", "params": {"argv": ["rm", "-rf", "/"]}}), ("d8", {"kind": "pip_install", "params": {"packages": ["x"]}}),
                       ("d9", {"kind": "set_workers", "params": {"program": "nox_governor_live", "workers": 3}}), ("d10", {"kind": "shell", "params": {}}),
                       ("d11", {"kind": "smoke", "params": {"argv": ["supervisorctl", "stop", "nox_drive_channel"]}})]:
            self.assertEqual(ap.act(dict(a, id=aid)), "DENIED", aid)
        self.assertEqual(ap.act({"id": "o1", "kind": "train", "params": {}}), "OWNER_QUEUE")
        q = (root / "state/autopilot/OWNER_QUEUE.md").read_text(); self.assertEqual(q.count("`o1`"), 1)  # без дублей
        self.assertEqual(sum(1 for r in ap.ledger_rows() if r["id"] == "o1"), 1)
        self.assertFalse((root / "channel/STOP").exists())
    def test_protected_warm_and_trained_synergy(self):
        # models/warm = image-guard (модерация), models/trained_synergy = живая ссылка BODY: удаление/карантин отклоняются рельсами
        ap, root, _ = make()
        for d in ("warm", "trained_synergy"):
            (root / "models" / d / "sub").mkdir(parents=True); (root / "models" / d / "sub/w.bin").write_bytes(b"z")
            for kind in ("quarantine", "purge"):
                for path in ("models/" + d, "models/%s/sub" % d, "models/%s/sub/w.bin" % d):
                    v, why = ap.R.check({"id": "x", "kind": kind, "params": {"path": path}})
                    if kind == "quarantine": self.assertEqual(v, "DENY", (kind, path, why)); self.assertTrue(why.startswith("protected_or_root"), why)
                    self.assertTrue((root / path).exists())
            self.assertEqual(ap.act({"id": "q_" + d, "kind": "quarantine", "params": {"path": "models/" + d}}), "DENIED")
            self.assertIn(ap.act({"id": "p_" + d, "kind": "purge", "params": {"path": "models/" + d}}), ("DENIED", "FAILED"))
            self.assertTrue((root / "models" / d / "sub/w.bin").exists())
        g = json.loads((K / "config/autopilot_gates.json").read_text()); self.assertIn("warm", g["purge_protected"]); self.assertIn("trained_synergy", g["purge_protected"])
    def test_dedup_and_receipt(self):
        ap, root, _ = make()
        a = {"id": "s1", "kind": "smoke", "params": {"argv": ["ls", str(root)]}}
        self.assertEqual(ap.act(a), "DONE"); self.assertEqual(ap.act(a), "SKIP_DONE")
        rows = [r for r in ap.ledger_rows() if r["id"] == "s1"]; self.assertEqual(len(rows), 1); self.assertEqual(rows[0]["receipt"]["rc"], 0); self.assertEqual(len(rows[0]["receipt"]["sha256"]), 64)
        # без sha256 в receipt — не DONE
        ap.h_smoke = lambda a: {"rc": 0}; self.assertEqual(ap.act({"id": "s2", "kind": "smoke", "params": {"argv": ["ls"]}}), "HOLD_UNKNOWN")
        self.assertFalse(any(r["status"] == "DONE" and r["id"] == "s2" for r in ap.ledger_rows()))
    def test_gates_tamper(self):
        ap, root, _ = make(); self.assertEqual(ap.step(), "RUNNING")
        gp = root / "config/g.json"; os.chmod(gp, 0o644); gp.write_text(gp.read_text().replace('"temp_max_c": 82', '"temp_max_c": 99')); os.chmod(gp, 0o444)
        with self.assertRaises(rails.Halt) as c: ap.step()
        self.assertEqual(c.exception.why, "GATES_SHA_MISMATCH"); self.assertEqual(json.loads((root / "state/autopilot/status.json").read_text())["state"], "HALTED_GATES")
        with self.assertRaises(rails.Halt): ap.act({"id": "z", "kind": "smoke", "params": {"argv": ["ls"]}})
    def test_gates_writable_or_unpinned(self):
        ap, root, _ = make(); os.chmod(root / "config/g.json", 0o644)
        with self.assertRaises(rails.Halt) as c: ap.step()
        self.assertTrue(c.exception.why.startswith("GATES_WRITABLE"))
        with self.assertRaises(rails.Halt): N.Autopilot(root, root / "config/g.json", root / "config/nopin", clock=Clock())
    def test_failures_pause(self):
        ap, root, _ = make(); plan = [{"id": "f%d" % i, "kind": "smoke", "params": {"argv": ["ls", str(root / ("nope%d" % i))]}} for i in range(6)]
        (root / "state/autopilot").mkdir(parents=True, exist_ok=True); (root / "state/autopilot/plan.json").write_text(json.dumps(plan))
        ap.auto_actions = lambda r: []; ap.balance = lambda r: []
        self.assertEqual(ap.step(), "PAUSED"); n = len(ap.ledger_rows()); self.assertEqual(sum(1 for r in ap.ledger_rows() if r["status"] == "FAILED"), 3)
        self.assertEqual(ap.step(), "PAUSED"); self.assertEqual(len(ap.ledger_rows()), n)  # пауза: ретраев нет
        ap.clk.t += 101; ap.step(); self.assertGreater(len(ap.ledger_rows()), n)
    def test_max_attempts_hold(self):
        ap, root, _ = make(); a = {"id": "m", "kind": "smoke", "params": {"argv": ["ls", str(root / "nope")]}}
        for _ in range(3): self.assertEqual(ap.act(a), "FAILED")
        self.assertEqual(ap.act(a), "HOLD_UNKNOWN"); self.assertEqual(ap.act(a), "SKIP_HOLD")
    def test_download(self):
        data = b"weights" * 1000; ap, root, port = make({"/f": data, "/f.sha256": (hashlib.sha256(data).hexdigest() + "  f\n").encode()})
        url = "http://127.0.0.1:%d/f" % port; sh = hashlib.sha256(data).hexdigest()
        self.assertEqual(ap.act({"id": "dl", "kind": "download", "params": {"url": url, "dest": "pkg/f", "sha256": sh}}), "DONE")
        self.assertEqual(ap.ledger_rows()[-1]["receipt"]["sha256"], sh); self.assertEqual((root / "pkg/f").read_bytes(), data)
        self.assertEqual(ap.act({"id": "dl2", "kind": "download", "params": {"url": url, "dest": "pkg/g", "sha256": "0" * 64}}), "FAILED"); self.assertFalse((root / "pkg/g").exists())
        self.assertEqual(ap.act({"id": "dl3", "kind": "download", "params": {"url": url, "dest": "pkg/h"}}), "HOLD_UNKNOWN")  # нет ожидаемого sha
        self.assertEqual(ap.act({"id": "dl4", "kind": "download", "params": {"url": url, "dest": "pkg/i", "sha256_url": url + ".sha256"}}), "DONE")
    def test_quarantine_purge(self):
        ap, root, port = make(); (root / "models/cold").mkdir(parents=True); (root / "models/cold/w.gguf").write_bytes(b"x" * 100)
        (root / "models/hot").mkdir(); (root / "models/hot/w.gguf").write_bytes(b"y"); (root / "config/live.yaml").write_text("cmd: -m /workspace/nox/models/hot/w.gguf")
        self.assertEqual(ap.act({"id": "q_hot", "kind": "quarantine", "params": {"path": "models/hot"}}), "FAILED"); self.assertTrue((root / "models/hot").exists())  # ссылка в LIVE-конфиге
        fd = open(root / "models/cold/w.gguf", "rb"); proc = root / "proc"; (proc / "1/fd").mkdir(parents=True); os.symlink(str(root / "models/cold/w.gguf"), proc / "1/fd/3"); N.PROC = proc
        self.assertEqual(ap.act({"id": "q_open", "kind": "quarantine", "params": {"path": "models/cold"}}), "FAILED"); self.assertTrue((root / "models/cold").exists())  # открыт процессом
        N.PROC = root / "emptyproc"; (root / "emptyproc").mkdir(); fd.close()
        self.assertEqual(ap.act({"id": "q_cold", "kind": "quarantine", "params": {"path": "models/cold"}}), "DONE"); self.assertFalse((root / "models/cold").exists())
        self.assertEqual(ap.act({"id": "purge:models/cold", "kind": "purge", "params": {"path": "models/cold"}}), "FAILED")  # выдержка не истекла
        ap.clk.t += 3601; self.assertEqual([a["id"] for a in ap.purge_due()], ["purge:models/cold"])
        ap.srv.shutdown(); ap.srv.server_close()
        self.assertEqual(ap.act({"id": "purge2", "kind": "purge", "params": {"path": "models/cold"}}), "FAILED")  # :8200/:8290-пробы упали -> не удаляем
        ap2, root2, port2 = make(); self.assertTrue(True)
    def test_purge_ok_and_rollback(self):
        ap, root, port = make(); (root / "models/c").mkdir(parents=True); (root / "models/c/a").write_bytes(b"1"); N.PROC = root / "p"; (root / "p").mkdir()
        self.assertEqual(ap.act({"id": "q", "kind": "quarantine", "params": {"path": "models/c"}}), "DONE"); ap.clk.t += 3601
        self.assertEqual(ap.act({"id": "pg", "kind": "purge", "params": {"path": "models/c"}}), "DONE")
        r = ap.ledger_rows()[-1]; self.assertEqual(r["receipt"]["readback"]["exists"], False); self.assertFalse(pathlib.Path(ap.qstate()["models/c"]["qpath"]).exists())
        # откат: после переноса пробы падают
        (root / "models/d").mkdir(); (root / "models/d/a").write_bytes(b"1"); calls = {"n": 0}
        def pr():
            calls["n"] += 1; return [{"name": "p", "code": 200 if calls["n"] == 1 else None, "ok": calls["n"] == 1}]
        ap.probes = pr; self.assertEqual(ap.act({"id": "qd", "kind": "quarantine", "params": {"path": "models/d"}}), "FAILED"); self.assertTrue((root / "models/d/a").exists())
    def test_restart_guards(self):
        ap, root, _ = make(); fake = root / "sup.sh"; fake.write_text("#!/bin/sh\ncase \"$1\" in status) echo \"$2 STOPPED Dec 18\";; esac\n"); fake.chmod(0o755); N.SUPCTL = str(fake)
        (root / "state").mkdir(exist_ok=True); (root / "state/nox_fake.off").touch()
        self.assertEqual(ap.act({"id": "r1", "kind": "restart_service", "params": {"program": "nox_fake"}}), "SKIPPED")
        self.assertIn("off_flag", ap.ledger_rows()[-1]["note"])
    def test_workers(self):
        ap, root, _ = make(); (root / "sw.conf").write_text('[program:nox_swarm_100ch]\ncommand=x\nenvironment=A="1"\n')
        fake = root / "sup.sh"; fake.write_text("#!/bin/sh\ncase \"$1\" in status) echo \"$2 RUNNING pid 1, uptime 0:01:00\";; esac\n"); fake.chmod(0o755); N.SUPCTL = str(fake)
        self.assertEqual(ap.act({"id": "w", "kind": "set_workers", "params": {"program": "nox_swarm_100ch", "workers": 12}}), "DONE")
        self.assertEqual(ap.read_workers(), 12); self.assertIn('A="1"', (root / "sw.conf").read_text()); self.assertEqual(len(list((root / "swap/conf_backup").iterdir())), 1)
        self.assertEqual(ap.act({"id": "w2", "kind": "set_workers", "params": {"program": "nox_swarm_100ch", "workers": 999}}), "DONE"); self.assertEqual(ap.read_workers(), 48)  # потолок
    def test_fix_blocker(self):
        ap, root, _ = make(); t = root / "state/x.flag"
        a = {"id": "fb", "kind": "fix_blocker", "params": {"check": {"type": "file_exists", "path": "state/x.flag"}, "fix": {"kind": "smoke", "params": {"argv": ["ls", str(root)]}}}}
        self.assertEqual(ap.act(a), "FAILED"); self.assertIn("blocker_not_resolved", ap.ledger_rows()[-1]["note"])  # причина не устранена -> не DONE
        t.parent.mkdir(exist_ok=True); t.touch(); a["id"] = "fb2"; self.assertEqual(ap.act(a), "DONE")
    def test_pip_rollback_and_pin(self):
        ap, root, _ = make()
        self.assertEqual(ap.act({"id": "p0", "kind": "pip_install", "params": {"packages": ["requests"]}}), "DENIED")  # без пина версии
        self.assertEqual(ap.act({"id": "p1", "kind": "pip_install", "params": {"packages": ["nox-no-such-pkg-zzz==9.9.9"], "imports": []}}), "FAILED")
        self.assertIn("rolled_back", ap.ledger_rows()[-1]["note"])
    def test_feed_and_report(self):
        ap, root, _ = make(); (root / "organs/swarm").mkdir(parents=True); shutil.copy(K / "organs/swarm/ready_task_gen.py", root / "organs/swarm/")
        (root / "organs/a.py").write_text("x=1\n"); (root / "state/nox_subagents").mkdir(parents=True); (root / "state/nox_subagents/scaler.status.json").write_text('{"utilization_control":{"ready_work":0}}')
        os.environ["NOX_ROOT"] = str(root); import importlib
        self.assertEqual(ap.step(), "RUNNING"); self.assertTrue(any(r["kind"] == "feed" and r["status"] == "DONE" for r in ap.ledger_rows()))
        self.assertTrue(any("codecheck:organs/a.py" in l for l in open(root / "state/proposals/contracts/ready_safe_batch.jsonl")))
        p = ap.report(); self.assertIn("DONE", p.read_text())
if __name__ == "__main__": unittest.main(verbosity=1)
