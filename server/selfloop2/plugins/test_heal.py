"""Тесты plugins/heal.py (stdlib unittest, без сети и без реальных служб)."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heal  # noqa: E402


class FakeCtx:
    def __init__(self, root, state_dir, responses=None, stops=None, env=None):
        self.root = root
        self.state_dir = state_dir
        self.env = env or {}
        self.is_leader = False
        self._stops = stops or []
        self.responses = responses or {}
        self.calls = []  # (url) — проверяем, что только GET
        self.receipts = []

    def stopped(self):
        return list(self._stops)

    def http_get(self, url):
        self.calls.append(url)
        r = self.responses.get(url, (200, None))
        return r

    def receipt(self, *a, **k):  # не должен вызываться из on_event
        self.receipts.append((a, k))


def good_res(vram=10.0, ram=20.0, disk=100.0):
    return (lambda: (vram, None), lambda: (ram, None), lambda p: (disk, None))


def ok_responses():
    r = {"http://127.0.0.1:%s/v1/models" % p: (200, None) for p in heal.MODEL_PORTS_DEFAULT.split(",")}
    r[heal.WEB_URL_DEFAULT] = (200, None)
    return r


class HealTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="heal_test_")
        self.root = os.path.join(self.tmp, "root")
        os.makedirs(self.root)
        self.state = os.path.join(self.tmp, "state")
        self.patches = []

    def tearDown(self):
        for p in self.patches:
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def res(self, vram=10.0, ram=20.0, disk=100.0, vram_err=None):
        vals = {
            "vram": mock.patch.object(heal, "_vram_free_gib", return_value=(vram, vram_err) if vram is not None else (None, vram_err or "nvidia-smi не найден")),
            "ram": mock.patch.object(heal, "_ram_avail_gib", return_value=(ram, None)),
            "disk": mock.patch.object(heal, "_disk_free_gib", return_value=(disk, None)),
        }
        for p in vals.values():
            p.start()
            self.patches.append(p)

    def ctx(self, **kw):
        return FakeCtx(self.root, self.state, **kw)

    # --- health -----------------------------------------------------------
    def test_health_all_ok(self):
        self.res()
        checks = heal.health(self.ctx(responses=ok_responses()))
        names = [c["name"] for c in checks]
        self.assertIn("web", names)
        self.assertIn("model:8190", names)
        self.assertTrue(all(c["ok"] for c in checks if c["kind"] in ("model", "web", "vram", "ram", "disk")))

    def test_health_model_down_and_web_500(self):
        self.res()
        resp = ok_responses()
        resp["http://127.0.0.1:8190/v1/models"] = (None, "ConnectionRefusedError")
        resp[heal.WEB_URL_DEFAULT] = (500, None)
        by = {c["name"]: c for c in heal.health(self.ctx(responses=resp))}
        self.assertFalse(by["model:8190"]["ok"])
        self.assertIn("Connection", by["model:8190"]["detail"])
        self.assertFalse(by["web"]["ok"])
        self.assertTrue(by["model:8104"]["ok"])

    def test_vram_unknown_is_none_not_false(self):
        self.res(vram=None, vram_err="nvidia-smi не найден")
        by = {c["name"]: c for c in heal.health(self.ctx(responses=ok_responses()))}
        self.assertIsNone(by["vram"]["ok"])
        self.assertTrue(by["vram"]["detail"].startswith("Нет данных"))

    def test_reserve_thresholds(self):
        self.res(vram=2.9, ram=9.9, disk=21.9)
        by = {c["name"]: c for c in heal.health(self.ctx(responses=ok_responses()))}
        self.assertFalse(by["vram"]["ok"])
        self.assertFalse(by["ram"]["ok"])
        self.assertFalse(by["disk"]["ok"])
        self.res(vram=3.0, ram=10.0, disk=22.0)
        by = {c["name"]: c for c in heal.health(self.ctx(responses=ok_responses()))}
        self.assertTrue(by["vram"]["ok"] and by["ram"]["ok"] and by["disk"]["ok"])

    def test_health_without_ctx_uses_stdlib_probe(self):
        self.res()
        with mock.patch.object(heal, "_probe", return_value=(200, None)) as p:
            checks = heal.health(None)
        self.assertEqual(p.call_count, len(heal.MODEL_PORTS_DEFAULT.split(",")) + 1)
        self.assertTrue(all(c["ok"] for c in checks if c["kind"] == "model"))

    # --- gate -------------------------------------------------------------
    def test_gate_ok(self):
        self.res()
        self.assertIsNone(heal.gate(self.ctx()))

    def test_gate_stop_beacon(self):
        self.res()
        self.assertIn("STOP", heal.gate(self.ctx(stops=["/x/STOP"])))

    def test_gate_bus_off_file(self):
        self.res()
        os.makedirs(os.path.join(self.root, "state", "bus"))
        open(os.path.join(self.root, "state", "bus", "OFF"), "w").close()
        self.assertIn("STOP", heal.gate(self.ctx()))

    def test_gate_low_reserve_holds(self):
        self.res(disk=1.0)
        self.assertIn("disk", heal.gate(self.ctx()))

    def test_gate_does_not_probe_http(self):
        self.res()
        c = self.ctx(responses=ok_responses())
        heal.gate(c)
        self.assertEqual(c.calls, [])

    # --- tick -------------------------------------------------------------
    def test_tick_stop_writes_nothing(self):
        self.res()
        c = self.ctx(responses=ok_responses(), stops=["/x/STOP"])
        out = heal.tick(c)
        self.assertEqual(out["heal"], "STOP")
        self.assertFalse(os.path.exists(os.path.join(self.state, "queue.json")))
        self.assertEqual(c.calls, [])

    def test_tick_failed_model_is_proposal_only(self):
        self.res()
        resp = ok_responses()
        resp["http://127.0.0.1:8122/v1/models"] = (503, None)
        c = self.ctx(responses=resp)
        out = heal.tick(c)
        self.assertEqual(out["heal"], "HOLD")
        self.assertIn("model:8122", out["failed"])
        with open(os.path.join(self.state, "queue.json"), encoding="utf-8") as f:
            q = json.load(f)
        e = q["heal-model-8122"]
        self.assertEqual(e["action"], "propose_restart")
        self.assertFalse(e["executed"])
        self.assertEqual(e["status"], "PROPOSED_TO_LEADER")
        # все запросы — GET к loopback, никаких POST/перезапусков
        self.assertTrue(all(u.startswith("http://127.0.0.1:") for u in c.calls))

    def test_tick_resolves_recovered(self):
        self.res()
        resp = ok_responses()
        resp["http://127.0.0.1:8122/v1/models"] = (503, None)
        heal.tick(self.ctx(responses=resp))
        out = heal.tick(self.ctx(responses=ok_responses()))
        self.assertEqual(out["heal"], "REPORT")
        with open(os.path.join(self.state, "queue.json"), encoding="utf-8") as f:
            q = json.load(f)
        self.assertEqual(q["heal-model-8122"]["status"], "RESOLVED")
        self.assertEqual(out["open_proposals"], 0)

    def test_tick_low_ram_is_reserve_low_proposal(self):
        self.res(ram=5.0)
        heal.tick(self.ctx(responses=ok_responses()))
        with open(os.path.join(self.state, "queue.json"), encoding="utf-8") as f:
            q = json.load(f)
        self.assertEqual(q["heal-ram"]["action"], "reserve_low")

    # --- collect ----------------------------------------------------------
    def fix_env(self, mapping):
        return {"SELFLOOP_HEAL_FIX_TARGETS": json.dumps(mapping)}

    def test_collect_empty_without_mapping(self):
        self.res()
        self.assertEqual(heal.collect(self.ctx(responses=ok_responses())), [])

    def test_collect_task_for_failed_mapped_check(self):
        self.res()
        resp = ok_responses()
        resp[heal.WEB_URL_DEFAULT] = (500, None)
        env = self.fix_env({"web": {"target": "tools/generated/web_probe.py", "goal": "починить пробу",
                                     "tests": {"test_web_probe.py": "import unittest"}}})
        tasks = heal.collect(self.ctx(responses=resp, env=env))
        self.assertEqual(len(tasks), 1)
        t = tasks[0]
        self.assertEqual(t["id"], "HEAL-web")
        self.assertEqual(t["target"], "tools/generated/web_probe.py")
        self.assertIn("test_web_probe.py", t["tests"])

    def test_collect_no_task_when_check_ok(self):
        self.res()
        env = self.fix_env({"web": {"target": "tools/x.py", "tests": {"test_x.py": "x"}}})
        self.assertEqual(heal.collect(self.ctx(responses=ok_responses(), env=env)), [])

    def test_collect_rejects_bad_targets(self):
        self.res()
        resp = ok_responses()
        resp[heal.WEB_URL_DEFAULT] = (500, None)
        for bad in ["../etc/x.py", "/abs/x.py", "plugins/heal.py", "models/m.py", "STOP", "config/x.yaml", "secrets/k"]:
            env = self.fix_env({"web": {"target": bad, "tests": {"test_x.py": "x"}}})
            self.assertEqual(heal.collect(self.ctx(responses=resp, env=env)), [], bad)

    def test_collect_rejects_missing_tests(self):
        self.res()
        resp = ok_responses()
        resp[heal.WEB_URL_DEFAULT] = (500, None)
        env = self.fix_env({"web": {"target": "tools/x.py"}})
        self.assertEqual(heal.collect(self.ctx(responses=resp, env=env)), [])

    def test_collect_stopped_returns_empty(self):
        self.res()
        resp = ok_responses()
        resp[heal.WEB_URL_DEFAULT] = (500, None)
        env = self.fix_env({"web": {"target": "tools/x.py", "tests": {"test_x.py": "x"}}})
        self.assertEqual(heal.collect(self.ctx(responses=resp, env=env, stops=["/s"])), [])

    # --- on_event ---------------------------------------------------------
    def test_on_event_writes_outbox_only_for_bad_decisions(self):
        c = self.ctx()
        heal.on_event(c, {"ts": "t", "kind": "selfheal", "id": "w", "decision": "FAIL", "extra": 1})
        heal.on_event(c, {"ts": "t", "kind": "selfheal", "id": "w", "decision": "PASS"})
        with open(os.path.join(self.state, "outbox.jsonl"), encoding="utf-8") as f:
            lines = [json.loads(x) for x in f]
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["decision"], "FAIL")
        self.assertNotIn("extra", lines[0])
        self.assertEqual(c.receipts, [])

    def test_module_contract(self):
        self.assertEqual(heal.NAME, "heal")
        for fn in ("tick", "collect", "gate", "on_event", "health"):
            self.assertTrue(callable(getattr(heal, fn)))


if __name__ == "__main__":
    unittest.main()
