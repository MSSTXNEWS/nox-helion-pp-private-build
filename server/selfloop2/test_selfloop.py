# -*- coding: utf-8 -*-
"""Тесты selfloop с мок-окружением: мок-каскад (HTTP), поддельные semgrep/gitleaks, временный NOX_ROOT.
Запуск: python3 test_selfloop.py   (stdlib unittest; сеть наружу и реальный каскад не используются)"""
import json
import os
import stat
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import selfloop as sl  # noqa: E402

MOCK = {"reply": "готов", "models_ok": True, "chat_ok": True, "lat": 0.0}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.server.role == "review" and self.path.endswith("/models"):
            return self._send(200, {"data": [{"id": MOCK["review_id"]}]})
        if self.path.endswith("/models") and MOCK["models_ok"]:
            self._send(200, {"data": [{"id": "mock-model"}]})
        else:
            self._send(503, {"error": "down"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        self.rfile.read(n)
        if not MOCK["chat_ok"]:
            return self._send(500, {"error": "boom"})
        r = MOCK["review" if self.server.role == "review" else "reply"]
        r = r() if callable(r) else r
        self._send(200, {"choices": [{"message": {"content": r}}]})


def fake_tool(path, rc):
    with open(path, "w") as f:
        f.write("#!/bin/sh\nexit %d\n" % rc)
    os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC)


GOOD_CODE = "def hello():\n    return 'ok'\n"
GOOD_TEST = ("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertTrue(True)\n"
             "if __name__=='__main__':\n    unittest.main()\n")


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), H)
        cls.srv.role = "body"
        cls.rsrv = HTTPServer(("127.0.0.1", 0), H)
        cls.rsrv.role = "review"
        cls.rport = cls.rsrv.server_address[1]
        threading.Thread(target=cls.rsrv.serve_forever, daemon=True).start()
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.rsrv.shutdown()

    def setUp(self):
        MOCK.update(reply="готов", models_ok=True, chat_ok=True, review='{"verdict":"PASS"}', review_id="critic-model")
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        self.bin = os.path.join(self.root, "_bin")
        os.makedirs(self.bin)
        fake_tool(os.path.join(self.bin, "semgrep"), 0)
        fake_tool(os.path.join(self.bin, "gitleaks"), 0)
        self.env = {"NOX_ROOT": self.root, "SELFLOOP_API": "http://127.0.0.1:%d/v1" % self.port,
                    "NOX_ROLE": "leader", "NOX_NODE": "K1", "SELFLOOP_RUN_STOP": os.path.join(self.root, "run_STOP"),
                    "SELFLOOP_SEMGREP_BIN": os.path.join(self.bin, "semgrep"),
                    "SELFLOOP_GITLEAKS_BIN": os.path.join(self.bin, "gitleaks"),
                    "SELFLOOP_FREE_GIB_TEST": "100", "SELFLOOP_RAM_GIB_TEST": "64", "SELFLOOP_VRAM_GIB_TEST": "8",
                    "SELFLOOP_REVIEW_APIS": "http://127.0.0.1:%d/v1" % self.rport, "SELFLOOP_CANON_TASKS": "",
                    "SELFLOOP_PLUGINS_DIR": os.path.join(self.root, "_noplugins"), "SELFLOOP_HEALTH_URLS": "http://127.0.0.1:%d/v1/models" % self.port,
                    "SELFLOOP_HTTP_TIMEOUT": "5"}
        self.cfg = sl.Cfg(self.env)
        sl.ensure_dirs(self.cfg)

    def tearDown(self):
        self.tmp.cleanup()

    def prop(self, pid="P-1", target="ops/generated/hello.py", code=GOOD_CODE, test=GOOD_TEST):
        return {"id": pid, "target": target, "code": code, "test_code": test}

    def receipts(self):
        d = self.cfg.p("receipts")
        return [json.load(open(os.path.join(d, f))) for f in sorted(os.listdir(d))]


class T(Base):
    def test_01_stop_beacon_file(self):
        for rel in ("channel/STOP", "STOP", "state/STOP"):
            p = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w").close()
            self.assertEqual(sl.preflight(self.cfg)[0], "STOP", rel)
            os.replace(p, p + ".off")

    def test_02_stop_env_and_run_beacon(self):
        env = dict(self.env, NOX_STOP="1")
        self.assertEqual(sl.preflight(sl.Cfg(env))[0], "STOP")
        open(self.env["SELFLOOP_RUN_STOP"], "w").close()
        self.assertEqual(sl.preflight(self.cfg)[0], "STOP")

    def test_03_disk_below_reserve_hold(self):
        cfg = sl.Cfg(dict(self.env, SELFLOOP_FREE_GIB_TEST="21.9"))
        dec, d = sl.preflight(cfg)
        self.assertEqual((dec, d["reason"]), ("HOLD", "disk_below_reserve"))
        self.assertEqual(sl.preflight(sl.Cfg(dict(self.env, SELFLOOP_FREE_GIB_TEST="22")))[0], "PASS")

    def test_04_cascade_dead_hold(self):
        MOCK["models_ok"] = False
        dec, d = sl.preflight(self.cfg)
        self.assertEqual((dec, d["reason"]), ("HOLD", "cascade_not_alive"))

    def test_05_deny_list_blocks_core_paths(self):
        for t in ("core/x.py", "services/nox_core/a.py", "organs/channels/c.py", "patches/p.sh",
                  "deploy/supervisor/x.conf", "secrets/k", "bonds/b", "channel/STOP", "state/TRAIN_OK",
                  "config/soul/core.yaml", "weights/w.bin", "staging/selfloop/selfloop.py"):
            ok, why = sl.promote_allowed(self.cfg, t)
            self.assertFalse(ok, t)
        self.assertFalse(sl.promote_allowed(self.cfg, "ops/other/x.py")[0])  # вне allow-списка
        self.assertTrue(sl.promote_allowed(self.cfg, "ops/generated/x.py")[0])

    def test_06_path_traversal_rejected(self):
        for t in ("../etc/passwd", "ops/generated/../../core/x", "/etc/passwd", ""):
            self.assertFalse(sl.promote_allowed(self.cfg, t)[0], t)

    def test_07_content_deny_scan(self):
        self.assertTrue(sl.scan_content("import os\nos.remove('x')"))
        self.assertTrue(sl.scan_content("x = 'secrets/key'"))
        self.assertTrue(sl.scan_content("run('" + "supervisor" + "ctl restart a')"))
        self.assertFalse(sl.scan_content(GOOD_CODE))
        dec, steps, _ = sl.verify_candidate(self.cfg, self.prop(code="import os\nos.remove('x')\n"))
        self.assertEqual(dec, "FAIL")

    def test_10_semgrep_fail_blocks_promote(self):
        fake_tool(self.env["SELFLOOP_SEMGREP_BIN"], 1)
        pj = self.cfg.p("proposals", "P-1.json")
        json.dump(self.prop(), open(pj, "w"))
        dec, _ = sl.process_proposal(self.cfg, pj)
        self.assertEqual(dec, "FAIL")
        self.assertFalse(os.path.exists(os.path.join(self.root, "ops/generated/hello.py")))

    def test_11_semgrep_missing_is_hold_not_pass(self):
        cfg = sl.Cfg(dict(self.env, SELFLOOP_SEMGREP_BIN="/nonexistent/semgrep"))
        dec, steps, _ = sl.verify_candidate(cfg, self.prop())
        self.assertEqual((dec, steps["semgrep"]["decision"]), ("HOLD", "HOLD"))

    def test_12_no_tests_or_compile_error(self):
        dec, steps, _ = sl.verify_candidate(self.cfg, self.prop(pid="P-2", test=""))
        self.assertEqual((dec, steps["tests"]["decision"]), ("HOLD", "HOLD"))
        dec, steps, _ = sl.verify_candidate(self.cfg, self.prop(pid="P-3", code="def x(:\n"))
        self.assertEqual((dec, steps["py_compile"]["decision"]), ("FAIL", "FAIL"))

    def test_17_stop_during_cycle_halts(self):
        os.makedirs(os.path.join(self.root, "state"))
        open(os.path.join(self.root, "state", "STOP"), "w").close()
        self.assertEqual(sl.run_once(self.cfg), "STOP")
        self.assertEqual(sl.promote(self.cfg, self.prop(), "/dev/null")[0], "STOP")

    def test_18_single_leader_flock(self):
        a, b = sl.Lock(self.cfg), sl.Lock(self.cfg)
        self.assertTrue(a.acquire())
        self.assertFalse(b.acquire())

    def test_19_selfheal_read_only_report(self):
        d = self.cfg.p("selfloop")
        os.makedirs(d)
        for f in ("selfloop.py", "selfloop.conf"):
            open(os.path.join(d, f), "w").write("v1 " + f)
        self.assertEqual(sl.selfheal_cycle(self.cfg)[0], "REPORT")  # baseline
        open(os.path.join(d, "selfloop.py"), "w").write("tampered")
        dec, rep = sl.selfheal_cycle(self.cfg)
        self.assertEqual(rep["self_files"][os.path.join(d, "selfloop.py")], "RESTORED_FROM_STAGING_BACKUP")
        self.assertEqual(open(os.path.join(d, "selfloop.py")).read(), "v1 selfloop.py")

    def test_20_selfheal_unhealthy_is_hold_no_restart(self):
        cfg = sl.Cfg(dict(self.env, SELFLOOP_HEALTH_URLS="http://127.0.0.1:1/dead"))
        dec, rep = sl.selfheal_cycle(cfg)
        self.assertEqual(dec, "HOLD")
        self.assertEqual(self.receipts()[-1]["actions"], "read_only_report")

    def test_21_selfimprove_accept_and_reject(self):
        import time as _t
        calls = {"n": 0}

        def reply():
            calls["n"] += 1
            if calls["n"] == 4:  # вызов гипотезы после 3 замеров baseline
                return '{"max_tokens": 512}'
            _t.sleep(0.12 if calls["n"] <= 3 else 0.0)  # baseline медленнее кандидата
            return "готов"
        MOCK["reply"] = reply
        dec, _ = sl.selfimprove_cycle(self.cfg)
        self.assertEqual(dec, "ACCEPT")
        self.assertEqual(sl.tuning_load(self.cfg)["max_tokens"], 512)
        MOCK["reply"] = '{"max_tokens": 99999}'  # вне границ → REJECT, без записи
        calls["n"] = 0
        dec, _ = sl.selfimprove_cycle(self.cfg)
        self.assertEqual(dec, "REJECT")
        self.assertEqual(sl.tuning_load(self.cfg)["max_tokens"], 512)

    def test_22_selfimprove_model_down_hold(self):
        MOCK["chat_ok"] = False
        self.assertEqual(sl.selfimprove_cycle(self.cfg)[0], "HOLD")


def block(code=GOOD_CODE, test=None, target="ops/generated/hello.py"):
    test = test if test is not None else (
        "import unittest, hello\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertEqual(hello.hello(), 'ok')\n")
    return "===TITLE===\nt\n===TARGET===\n%s\n===CODE===\n%s\n===TEST===\n%s" % (target, code, test)


def _have_sandbox():
    with tempfile.TemporaryDirectory() as td:
        cfg = sl.Cfg({"NOX_ROOT": td})
        sl.ensure_dirs(cfg)
        return bool(sl.sandbox_backend(cfg))


HAVE_SANDBOX = _have_sandbox()
NEEDS_SB = unittest.skipUnless(HAVE_SANDBOX, "на хосте нет рабочей песочницы: код кандидата не исполняется (HOLD)")


class Pipeline(Base):
    def add(self, tid="t1", **kw):
        self.assertTrue(sl.add_task(self.cfg, dict({"id": tid, "goal": "hello() == 'ok'", "target": "ops/generated/hello.py"}, **kw)))
        return json.load(open(self.cfg.p("queue", tid + ".json")))

    def live(self, rel="ops/generated/hello.py"):
        return os.path.join(self.root, rel)

    def test_sandbox_verified_or_hold(self):
        if not HAVE_SANDBOX:
            self.assertEqual(sl.check_tests(self.cfg, self.root)[0], "HOLD")
        self.assertEqual(bool(sl.sandbox_backend(self.cfg)), HAVE_SANDBOX)

    @NEEDS_SB
    def test_staged_then_explicit_promote_then_rollback(self):
        MOCK["reply"] = block()
        t = self.add()
        self.assertEqual(sl.process_task(self.cfg, t), "PASS", self.receipts()[-1])
        self.assertEqual(sl.task_state(self.cfg, "t1")["status"], "STAGED")
        self.assertFalse(os.path.exists(self.live()))  # в боевое само не попадает
        self.assertIn("merge t1", sl.git_ok(self.cfg, "log", "--oneline"))
        worker = sl.Cfg(dict(self.env, NOX_ROLE=""))
        self.assertEqual(sl.promote_task(worker, "t1")[0], "HOLD")
        self.assertEqual(sl.promote_task(self.cfg, "t1")[0], "PROMOTED")
        self.assertEqual(sl.rollback_task(self.cfg, "t1")[0], "ROLLED_BACK")
        self.assertFalse(os.path.exists(self.live()))
        self.assertFalse(os.path.exists(os.path.join(sl.repo_dir(self.cfg), "ops/generated/hello.py")))

    @NEEDS_SB
    def test_review_reject_feeds_back_and_budget(self):
        MOCK["reply"] = block()
        MOCK["review"] = '{"verdict":"FAIL","reasons":["stub"]}'
        t = self.add()
        for _ in range(3):
            self.assertEqual(sl.process_task(self.cfg, t), "FAIL")
        self.assertEqual(sl.task_state(self.cfg, "t1")["status"], "FAILED")
        self.assertEqual(sl.process_task(self.cfg, t), "SKIP")

    @NEEDS_SB
    def test_same_model_is_not_independent(self):
        MOCK["review_id"] = "mock-model"
        MOCK["reply"] = block()
        self.assertEqual(sl.process_task(self.cfg, self.add()), "HOLD")
        self.assertEqual(sl.task_state(self.cfg, "t1")["attempts"], 0)

    @NEEDS_SB
    def test_unreadable_review_is_hold(self):
        MOCK["reply"] = block()
        MOCK["review"] = "выглядит хорошо"
        self.assertEqual(sl.process_task(self.cfg, self.add()), "HOLD")

    @NEEDS_SB
    def test_acceptance_test_beats_authors_test(self):
        MOCK["reply"] = block(code="def hello():\n    return 'no'\n",
                              test="import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n")
        acc = "import unittest, hello\nclass A(unittest.TestCase):\n    def test_a(self):\n        self.assertEqual(hello.hello(), 'ok')\n"
        self.assertEqual(sl.process_task(self.cfg, self.add(tests={"test_acc.py": acc})), "FAIL")

    @NEEDS_SB
    def test_exit_zero_does_not_fake_pass(self):
        MOCK["reply"] = block(code="import os\nos._exit(0)\n")
        self.assertEqual(sl.process_task(self.cfg, self.add()), "FAIL")

    @NEEDS_SB
    def test_sandbox_hides_root_and_network(self):
        secret = os.path.join(self.root, "secrets_probe")
        open(secret, "w").write("s")
        acc = ("import unittest, os, socket\nclass A(unittest.TestCase):\n    def test_a(self):\n"
               "        self.assertFalse(os.path.exists(%r))\n"
               "        with self.assertRaises(OSError):\n"
               "            socket.create_connection(('127.0.0.1', %d), 2)\n") % (secret, self.port)
        MOCK["reply"] = block()
        self.assertEqual(sl.process_task(self.cfg, self.add(tests={"test_iso.py": acc})), "PASS", self.receipts()[-1])

    def test_no_sandbox_never_executes(self):
        cfg = sl.Cfg(dict(self.env, SELFLOOP_SANDBOX="none"))
        MOCK["reply"] = block()
        self.assertEqual(sl.process_task(cfg, self.add()), "HOLD")
        self.assertEqual(sl.check_tests(cfg, self.root)[0], "HOLD")

    @NEEDS_SB
    def test_protected_targets(self):
        for i, t in enumerate(("selfloop.py", "plugins/heal.py", "tests/test_x.py", "state/bus/OFF",
                               "config/soul/core.yaml", "models/a.py", "ops/test_guard.py")):
            self.assertEqual(sl.process_task(self.cfg, self.add("p%d" % i, target=t)), "FAIL", t)

    @NEEDS_SB
    def test_regression_of_earlier_task_blocks_merge(self):
        MOCK["reply"] = block()
        self.assertEqual(sl.process_task(self.cfg, self.add()), "PASS")
        MOCK["reply"] = block(code="def hello():\n    return 'changed'\n",
                              test="import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n")
        self.assertEqual(sl.process_task(self.cfg, self.add("t2")), "FAIL")
        self.assertIn("'ok'", open(os.path.join(sl.repo_dir(self.cfg), "ops/generated/hello.py")).read())

    @NEEDS_SB
    def test_modify_live_copy_and_live_untouched(self):
        os.makedirs(os.path.dirname(self.live("services/x/hello.py")))
        open(self.live("services/x/hello.py"), "w").write("def hello():\n    return 'old'\n")
        MOCK["reply"] = block(target="services/x/hello.py")
        self.assertEqual(sl.process_task(self.cfg, self.add(target="services/x/hello.py")), "PASS", self.receipts()[-1])
        self.assertIn("'old'", open(self.live("services/x/hello.py")).read())
        self.assertEqual(sl.promote_task(self.cfg, "t1")[0], "FAIL")  # вне allow-списка

    def test_bus_off_stops_cycle(self):
        os.makedirs(os.path.join(self.root, "state", "bus"))
        open(os.path.join(self.root, "state", "bus", "OFF"), "w").close()
        self.assertEqual(sl.run_once(self.cfg), "STOP")

    @NEEDS_SB
    def test_full_cycle_from_bus_and_canon_queue_with_plugins(self):
        inbox = os.path.join(self.root, "state", "lanes_repo", "bus", "inbox", "selfloop")
        os.makedirs(inbox)
        json.dump({"id": "bus1", "goal": "hello", "target": "ops/generated/hello.py"}, open(os.path.join(inbox, "a.json"), "w"))
        cq = os.path.join(self.root, "canon.jsonl")
        open(cq, "w").write(json.dumps({"id": "BUS-603", "text": "пункт", "status": "open", "topics": ["self_write"]}) + "\n")
        cfg = sl.Cfg(dict(self.env, SELFLOOP_CANON_TASKS=cq, SELFLOOP_WORKERS="1",
                          SELFLOOP_PLUGINS_DIR=os.path.join(sl.HERE, "plugins"),
                          SELFLOOP_HEAL_MODEL_PORTS=str(self.port), SELFLOOP_HEAL_MIN_RAM_GIB="0",
                          SELFLOOP_HEAL_MIN_VRAM_GIB="0", SELFLOOP_HEAL_MIN_DISK_GIB="0"))
        MOCK["reply"] = lambda: block()
        sl.ensure_dirs(cfg)
        sl.load_plugins(cfg)
        self.assertEqual(sl.run_once(cfg), "PASS", self.receipts()[-3:])
        led = sl.ledger_load(cfg)["tasks"]
        self.assertEqual(led["bus1"]["status"], "STAGED", self.receipts()[-5:])
        self.assertIn("BUS-603", led)
        self.assertTrue(os.listdir(os.path.join(self.root, "state", "bus", "receipts")))
        self.assertFalse([r for r in self.receipts() if r["kind"] == "plugin"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
