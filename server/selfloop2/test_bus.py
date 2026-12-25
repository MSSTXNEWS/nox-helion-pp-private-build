# -*- coding: utf-8 -*-
"""Тесты H3 plugins/bus.py на временном корне. Сеть и subprocess не используются."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "plugins"))
import bus  # noqa: E402


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.realpath(self.tmp.name)
        self.env = {"SELFLOOP_RUN_STOP": os.path.join(self.root, "run_STOP")}

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_status_under_state_bus(self):
        dec, path = bus.publish_status(self.root, "selfloop2", {"tests": "PASS"}, self.env)
        self.assertEqual(dec, "PASS")
        self.assertTrue(path.startswith(os.path.join(self.root, "state", "bus", "status")))
        self.assertEqual(json.load(open(path, encoding="utf-8"))["tests"], "PASS")

    def test_02_bus_off_blocks_every_write(self):
        os.makedirs(os.path.join(self.root, "state", "bus"))
        open(os.path.join(self.root, "state", "bus", "OFF"), "w").close()
        self.assertEqual(bus.publish_status(self.root, "x", {}, self.env)[0], "STOP")
        self.assertEqual(bus.sync_receipts(self.root, self.env)[0], "STOP")
        self.assertEqual(bus.write_letter(self.root, "K1", "s", "b", self.env)[0], "STOP")
        self.assertFalse(os.path.exists(os.path.join(self.root, "bus")))
        self.assertFalse(os.path.exists(os.path.join(self.root, "state", "bus", "status")))

    def test_03_env_stop_and_run_beacon(self):
        env = {"NOX_STOP": "1", "SELFLOOP_RUN_STOP": os.path.join(self.root, "none")}
        self.assertEqual(bus.publish_status(self.root, "x", {}, env)[0], "STOP")
        open(self.env["SELFLOOP_RUN_STOP"], "w").close()
        self.assertEqual(bus.publish_status(self.root, "x", {}, self.env)[0], "STOP")

    def test_04_bad_ids_rejected(self):
        for bad in ("../x", "", "a/b", ".hidden", "x" * 70):
            with self.assertRaises(ValueError):
                bus.publish_status(self.root, bad, {}, self.env)
            with self.assertRaises(ValueError):
                bus.write_letter(self.root, bad, "s", "b", self.env)
        self.assertFalse(os.path.exists(os.path.join(self.root, "bus")))

    def test_05_letter_lands_in_inbox_and_is_idempotent(self):
        d1, p1 = bus.write_letter(self.root, "K1", "тема", "текст", self.env)
        self.assertEqual(d1, "PASS")
        self.assertTrue(p1.startswith(os.path.join(self.root, "bus", "inbox", "K1")))
        d2, _ = bus.write_letter(self.root, "K1", "тема", "текст", self.env)
        self.assertEqual(d2, "SKIP")
        self.assertEqual(len(os.listdir(os.path.join(self.root, "bus", "inbox", "K1"))), 1)
        with self.assertRaises(ValueError):
            bus.write_letter(self.root, "K1", "s", "x" * (65 * 1024), self.env)

    def test_06_receipts_copy_then_skip_bad_is_counted(self):
        src = os.path.join(self.root, "staging", "receipts")
        os.makedirs(src)
        with open(os.path.join(src, "20261225T000000-preflight-start-ab12cd34.json"), "w") as f:
            json.dump({"decision": "HOLD"}, f)
        with open(os.path.join(src, "broken.json"), "w") as f:
            f.write("{не json")
        dec, c1 = bus.sync_receipts(self.root, self.env)
        self.assertEqual((dec, c1), ("PASS", {"copied": 1, "skipped": 0, "bad": 1}))
        dec, c2 = bus.sync_receipts(self.root, self.env)
        self.assertEqual(c2, {"copied": 0, "skipped": 1, "bad": 1})

    def test_07_no_network_no_subprocess_no_push(self):
        with open(os.path.join(HERE, "plugins", "bus.py"), encoding="utf-8") as f:
            text = f.read()
        for word in ("urllib", "requests", "socket", "subprocess", "http.client"):
            self.assertNotIn("import " + word, text)
            self.assertNotIn(word + ".", text)

    def test_08_cli_codes(self):
        self.assertEqual(bus.main(["--root", self.root, "status", "selfloop2", "tests=PASS"]), 0)
        self.assertEqual(bus.main(["--root", self.root, "status", "selfloop2", "bad key=1"]), 2)
        self.assertEqual(bus.main(["--root", os.path.join(self.root, "nope"), "sync"]), 2)
        os.makedirs(os.path.join(self.root, "state", "bus"), exist_ok=True)
        open(os.path.join(self.root, "state", "bus", "OFF"), "w").close()
        self.assertEqual(bus.main(["--root", self.root, "status", "selfloop2", "tests=PASS"]), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
