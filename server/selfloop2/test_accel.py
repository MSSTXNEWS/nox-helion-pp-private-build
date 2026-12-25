"""Тесты accel на мок-llama-server (loopback). Реальные модели K1 не проверяются."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import accel  # noqa: E402


def server(model, slots=None, delay=0.0, fail=False, finish="stop"):
    st = {"log": [], "peak": 0, "now": 0, "conns": set(), "processing": set()}
    lock = threading.Lock()

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def send(self, code, obj):
            b = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == "/v1/models":
                return self.send(200, {"data": [{"id": model}]})
            if slots and self.path == "/props":
                return self.send(200, {"total_slots": slots})
            if slots and self.path == "/slots":
                return self.send(200, [{"id": i, "is_processing": i in st["processing"]} for i in range(slots)])
            self.send(404, {})

        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with lock:
                st["log"].append(req)
                st["conns"].add(self.client_address[1])
                st["now"] += 1
                st["peak"] = max(st["peak"], st["now"])
            time.sleep(delay)
            with lock:
                st["now"] -= 1
            try:
                if fail:
                    return self.send(500, {})
                self.send(200, {"choices": [{"message": {"content": "ok"}, "finish_reason": finish}]})
            except OSError:
                pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/v1" % srv.server_address[1], st


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.tmp.name, "state"))
        self.srvs = []

    def tearDown(self):
        for s in self.srvs:
            s.shutdown()
            s.server_close()
        self.tmp.cleanup()

    def mk(self, *specs, body=None, env=None):
        urls, sts = [], []
        for kw in specs:
            s, u, st = server(**kw)
            self.srvs.append(s)
            urls.append(u)
            sts.append(st)
        e = {"SELFLOOP_ACCEL_BODY_PORT": urls[body].split(":")[2].split("/")[0] if body is not None else "1"}
        e.update(env or {})
        p = accel.Pool(root=self.tmp.name, env=e, endpoints=urls)
        p.probes = {"vram": lambda: 8.0, "ram": lambda: 64.0, "disk": lambda: 100.0}
        p.refresh(force=True)
        return p, sts

    def test_swarm_limits_keepalive_slot0(self):
        p, (st,) = self.mk({"model": "a", "slots": 4, "delay": 0.1}, body=0)
        res = list(p.map(lambda i: p.call("sys", str(i)), range(9)))
        self.assertEqual(len(res), 9)
        self.assertTrue(all(r[1][0] == "ok" for r in res), res)
        self.assertLessEqual(st["peak"], 3)
        self.assertGreater(st["peak"], 1)
        self.assertNotIn(0, {q["id_slot"] for q in st["log"]})
        self.assertTrue(all(q["cache_prompt"] for q in st["log"]))
        self.assertLess(len(st["conns"]), 9)

    def test_review_excludes_author(self):
        p, _ = self.mk({"model": "a"}, {"model": "b"})
        self.assertEqual(p.call("s", "u", role="review", exclude_models=["a"])[1]["model"], "b")
        t, m = p.call("s", "u", role="review", exclude_models=["a", "b"])
        self.assertIsNone(t)
        self.assertTrue(m["hold"])

    def test_failover_and_truncation(self):
        p, _ = self.mk({"model": "bad", "fail": True}, {"model": "good"})
        self.assertEqual(p.call("s", "u")[1]["model"], "good")
        p, _ = self.mk({"model": "a", "finish": "length"})
        self.assertEqual(p.call("s", "u"), (None, {"error": "truncated_by_max_tokens", "model": "a"}))

    def test_stop_and_chat_and_reserves(self):
        p, (st,) = self.mk({"model": "a"})
        for name in ("STOP", "bus/OFF", "chat_active.lock"):
            path = os.path.join(self.tmp.name, "state", name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w").close()
            self.assertTrue(p.call("s", "u")[1]["hold"], name)
            self.assertEqual(list(p.map(lambda i: i, [1])), [], name)
            os.replace(path, path + ".off")
        p.probes["vram"] = lambda: 2.0
        p._res = (0, {})
        self.assertEqual(p.call("s", "u")[1]["error"], "vram_below_reserve")
        self.assertEqual(st["log"], [])

    def test_inflight_abort_on_stop_and_chat(self):
        for kind in ("stop", "chat"):
            p, (st,) = self.mk({"model": "a", "slots": 3, "delay": 6}, body=0)

            def fire():
                time.sleep(0.5)
                if kind == "stop":
                    open(os.path.join(self.tmp.name, "state", "STOP"), "w").close()
                else:
                    st["processing"].add(0)

            threading.Thread(target=fire, daemon=True).start()
            t0 = time.time()
            t, m = p.call("s", "u")
            self.assertIsNone(t)
            self.assertTrue(m["hold"], m)
            self.assertLess(time.time() - t0, 2.5, kind)
            if kind == "stop":
                os.replace(os.path.join(self.tmp.name, "state", "STOP"), os.path.join(self.tmp.name, "state", "x"))

    def test_loopback_only_and_floors(self):
        with self.assertRaises(ValueError):
            accel.Pool(env={}, endpoints=["http://10.0.0.2:8104/v1"])
        p = accel.Pool(env={"SELFLOOP_ACCEL_MIN_VRAM_GIB": "0", "SELFLOOP_MIN_FREE_GIB": "1"})
        self.assertEqual((p.min_vram, p.min_disk), (3.0, 22.0))


class Core(unittest.TestCase):
    """Стык с ядром selfloop и регрессии S2."""

    def setUp(self):
        import selfloop
        self.sl = selfloop
        self.tmp = tempfile.TemporaryDirectory()
        self.srv, self.url, self.st = server("m", slots=3)
        self.cfg = selfloop.Cfg({"NOX_ROOT": self.tmp.name, "SELFLOOP_API": self.url, "SELFLOOP_REVIEW_APIS": self.url,
                                 "SELFLOOP_RAM_GIB_TEST": "64", "SELFLOOP_VRAM_GIB_TEST": "8",
                                 "SELFLOOP_FREE_GIB_TEST": "100",
                                 "SELFLOOP_ACCEL_BODY_PORT": str(self.srv.server_address[1])})
        selfloop.ensure_dirs(self.cfg)

    def tearDown(self):
        if self.cfg.pool:
            self.cfg.pool.close()
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def test_core_call_uses_pool(self):
        txt, meta = self.sl.call_model(self.cfg, "s", "u")
        self.assertEqual((txt, meta["model"], meta["api"]), ("ok", "m", self.url))
        self.assertIn(self.st["log"][0]["id_slot"], (1, 2))
        self.assertTrue(self.st["log"][0]["cache_prompt"])

    def test_bad_proposal_id_cannot_escape(self):
        path, err = self.sl.write_candidate(self.cfg, {"id": "../../ops", "target": "ops/generated/p.py", "code": "x=1"})
        self.assertEqual((path, err), (None, "bad_id"))

    def test_verdict_forging_and_scanner_configs_denied(self):
        for code in ("sys.modules['__main__'].nonce", "import os\nos._exit(0)", "import __main__"):
            self.assertTrue(self.sl.scan_content(code), code)
        self.assertFalse(self.sl.scan_content("if __name__ == '__main__':\n    unittest.main()"))
        for target in ("ops/generated/.gitleaks.toml", ".semgrepignore", ".gitattributes"):
            self.assertFalse(self.sl.staging_allowed(self.cfg, target)[0], target)


if __name__ == "__main__":
    unittest.main(verbosity=2)
