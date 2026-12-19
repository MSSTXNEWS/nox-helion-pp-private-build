import json, os, pathlib, sys, tempfile, threading, unittest, socket, importlib, time
from http.server import BaseHTTPRequestHandler, HTTPServer
K = pathlib.Path(__file__).resolve().parent.parent
for s in ("organs/svod", "ops/health", "ops/registry"): sys.path.insert(0, str(K / s))

class FakeSwap(BaseHTTPRequestHandler):  # тестовый стенд llama-swap (только в тестах)
    def log_message(self, *a): pass
    def do_GET(self):
        b = json.dumps({"data": [{"id": m} for m in ("skywork-reward-1.7b", "gen_fuser_3b", "pairrm", "gen1", "gen2")]}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        u = d["messages"][-1]["content"]
        if d["model"] in ("gen1", "gen2"): out = "ответ-" + d["model"]
        elif "Какой ответ лучше" in u:  # судья: предпочитает ответ, содержащий 'gen2'
            a = u.split("Ответ A:\n")[1].split("\n\nОтвет B")[0]; out = "A" if "gen2" in a else "B"
        else: out = "FUSED"
        b = json.dumps({"choices": [{"message": {"content": out}}]}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(b)

class T(unittest.TestCase):
    def test_svod(self):
        srv = HTTPServer(("127.0.0.1", 0), FakeSwap); threading.Thread(target=srv.serve_forever, daemon=True).start()
        root = tempfile.mkdtemp(); os.environ.update(NOX_ROOT=root, NOX_SWAP_URL="http://127.0.0.1:%d" % srv.server_port)
        os.makedirs(root + "/models/svod/pairrm"); open(root + "/models/svod/pairrm/w.bin", "wb").write(b"x" * 1000)
        import svod_adapter as S; importlib.reload(S)
        r = S.consilium({"question": "q", "generators": ["gen1", "gen2"]})
        self.assertEqual(r["status"], "OK"); self.assertEqual(r["best"], "ответ-gen2"); self.assertEqual(r["fused"], "FUSED")
        self.assertEqual(r["roles"]["pairrm"]["status"], "OK_WEIGHTS_SUSPECT_STUB")
        open(root + "/STOP", "w").close(); S.STOPS[:] = [root + "/STOP"]
        self.assertEqual(S.consilium({"question": "q", "candidates": ["a", "b"]})["status"], "STOPPED")
        os.unlink(root + "/STOP")
        self.assertEqual(S.consilium({"question": "q"})["why"], "no_candidates_and_no_generators")
        # шина: сервер на unix-сокете, кадр msgpack+zstd
        sp = root + "/s.sock"; threading.Thread(target=S.serve, args=(sp,), daemon=True).start(); time.sleep(.3)
        r2 = S.bus_call({"question": "q", "candidates": ["x gen2", "y"]}, sock=sp); self.assertEqual(r2["best"], "x gen2")
        self.assertEqual(S.selftest()["selftest"], "ok")
    def test_svod_hold_no_swap(self):
        os.environ["NOX_SWAP_URL"] = "http://127.0.0.1:1"; import svod_adapter as S; importlib.reload(S)
        self.assertEqual(S.consilium({"question": "q", "candidates": ["a", "b"]})["status"], "HOLD")
    def test_health(self):
        import health_contract as H
        d = tempfile.mkdtemp(); rep = H.HealthReporter("svc", d); rep.beat("OK", [{"name": "c", "ok": True}])
        self.assertEqual(H.evaluate(d + "/svc.json")["status"], "OK")
        self.assertEqual(H.evaluate(d + "/svc.json", now=time.time() + 1000)["status"], "FAIL")
        self.assertEqual(H.evaluate(d + "/none.json")["status"], "UNKNOWN")
        with self.assertRaises(ValueError): H.make_record("a", "OK", [{"name": "c", "ok": None}])
        sup = {"p": {"state": "RUNNING", "pid": 1, "uptime_s": 5, "raw": ""}, "q": {"state": "STOPPED", "pid": None, "uptime_s": None, "raw": ""}}
        self.assertEqual(H.probe_service("p", sup, {})["status"], "DEGRADED")  # uptime<20 -> flapping
        self.assertEqual(H.probe_service("q", sup, {})["status"], "FAIL")
        self.assertEqual(H.probe_service("z", sup, {})["status"], "UNKNOWN")
        self.assertEqual(H.probe_service("z", None, {})["status"], "UNKNOWN")
    def test_diag(self):
        root = tempfile.mkdtemp(); os.environ.update(NOX_ROOT=root, NOX_SUPERVISORCTL="/bin/echo")
        os.makedirs(root + "/ops/nox_manager"); os.makedirs(root + "/agent/out"); os.makedirs(root + "/state")
        open(root + "/ops/nox_manager/nox_manager_loop.py", "w").write('lock = open(root+"/state/mm.lock","w")\nfcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)\n')
        open(root + "/agent/out/nox_model_manager.err", "w").write("BlockingIOError: [Errno 11]")
        import fcntl; f = open(root + "/state/mm.lock", "w"); fcntl.flock(f, fcntl.LOCK_EX)  # держатель — этот процесс
        import diag_stopped as D; importlib.reload(D)
        r = D.diag_one("nox_model_manager")
        self.assertTrue(any("BlockingIOError" in c for c in r["causes"]))
        self.assertIn(os.getpid(), r["locks"][root + "/state/mm.lock"]["pids"]); self.assertFalse(r["safe_to_start"])
    def test_registry(self):
        import build_registry_glob_fix as B
        root = pathlib.Path(tempfile.mkdtemp()); (root / "bin/llama-swap_284").mkdir(parents=True); (root / "bin/llama-swap_284/llama-swap").write_text("x")
        (root / "bin/ik-llama-server").write_text("y")
        doc = [{"name": "llama-swap", "status": "HOLD:entry_not_found"}, {"name": "ik_llama-server", "status": "HOLD:entry_not_found"},
               {"name": "ghost-bin", "status": "HOLD:entry_not_found"}, {"name": "ok", "status": "OK"},
               {"name": "viaport", "status": "HOLD:entry_not_found", "port": 8111}]
        s = B.fix(doc, root, port_lookup=lambda p: ("/bin/sh", 7) if p == 8111 else None)
        self.assertEqual((s["hold_before"], s["resolved"], s["still_hold"]), (4, 3, 1))
        self.assertTrue(doc[1]["resolved"]["via"].startswith("name_variant")); self.assertEqual(doc[2]["status"], "HOLD:entry_not_found")
        self.assertEqual(doc[4]["resolved"]["via"], "port:8111")
        reg = root / "REGISTRY.json"; reg.write_text(json.dumps({"entries": [{"name": "llama-swap", "status": "HOLD:x"}]}))
        B.main(["--registry", str(reg), "--root", str(root), "--apply"]); self.assertEqual(json.loads(reg.read_text())["entries"][0]["status"], "OK")
if __name__ == "__main__": unittest.main(verbosity=1)
