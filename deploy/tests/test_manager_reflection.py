import concurrent.futures
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import types

spec = importlib.util.spec_from_file_location("nox_manager_loop", Path(__file__).resolve().parents[1] / "nox_manager_loop.py")
manager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manager)


class TestManagerReflection(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state = self.root / "state"
        (self.state / "razum_traces").mkdir(parents=True)
        self.live = {"a", "b", "c"}
        self.calls = []
        self.topology(self.live)

    def topology(self, names):
        (self.state / "nox_topology.json").write_text(json.dumps(
            {"swap": {"url": "http://127.0.0.1:8200", "status": "up", "models": sorted(names)}}))

    def trace(self, name, stamp):
        p = self.state / "razum_traces" / "chat.jsonl"
        p.write_text(json.dumps({"path": name, "ts": stamp, "q": "private"}) + "\n")

    def tick(self, now):
        def call(root):
            self.calls.append(root)
            return "fixture"
        return manager.reflection_tick(self.root, now=now, probe=lambda: self.live, invoke=call)

    def test_100_healthy_ticks_three_aliases(self):
        for tick in range(100):
            self.assertIn("healthy", self.tick(1000 + tick * 600))
        self.assertEqual(self.calls, [])

    def test_missing_one_of_nine_dedup_restart_and_unknown(self):
        self.live = set("abcdefghi")
        self.topology(set("abcdefghX"))
        self.tick(1000); self.tick(1000+7200)
        self.assertEqual(len(self.calls), 1)
        live = self.live
        self.live = None
        self.assertIn("unknown", self.tick(9000))
        self.live = live
        self.tick(10000)
        self.assertEqual(len(self.calls), 1)
        self.topology(self.live)
        self.tick(11000)
        self.topology(set("abcdefghX"))
        self.tick(12000)
        self.assertEqual(len(self.calls), 2)

    def test_fallback_fresh_stale_and_no_sensitive_content(self):
        self.trace("body(no-advisors)", 20000)
        self.assertIn("healthy", self.tick(19000))
        self.assertIn("fixture", self.tick(20001))
        self.assertIn("healthy", self.tick(22000))
        self.assertNotIn(b"private", (self.state/"manager_reflection.sqlite3").read_bytes())
        self.assertEqual(len(self.calls), 1)

    def test_different_incidents_share_cooldown(self):
        self.topology({"x"})
        self.tick(10000)
        self.topology({"y"})
        self.tick(10100)
        self.assertEqual(len(self.calls), 1)
        self.tick(13700)
        self.assertEqual(len(self.calls), 2)

    def test_concurrent_claims_single_intent(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            claims=list(pool.map(lambda _:manager.claim_reflection(self.state,"same",50),range(5)))
        self.assertEqual(sum(claims), 1)

    def test_partial_rollout_can_retry_after_cooldown(self):
        self.topology({"missing"})
        manager.reflection_tick(self.root, now=1000, probe=lambda: self.live,
                                invoke=lambda root: "reflection:HOLD-version")
        self.assertIn("held", self.tick(2000))
        self.assertIn("fixture", self.tick(4700))
        self.assertIn("held", self.tick(8500))
        self.assertEqual(len(self.calls), 1)

    def test_missing_or_old_module_never_runs_legacy_cycle(self):
        with patch.object(manager, "__file__", str(self.root / "x.py")):
            self.assertIn("HOLD-module",manager.call_reflection(self.root))
            d=self.root / "razum";d.mkdir()
            (d/"self_reflect.py").write_text("def cycle():\n    open('called','w').close()\n")
            self.assertIn("HOLD-version",manager.call_reflection(self.root))
            self.assertFalse((d/"called").exists())
            (d/"self_reflect.py").write_text("REFLECTION_PROTOCOL=2\ndef cycle():\n    open('called','w').close()\n")
            self.assertEqual(manager.call_reflection(self.root),"reflection:cycle-returned")
            self.assertTrue((d/"called").exists())

if __name__ == "__main__":
    unittest.main()
