import unittest, json, time
from _env import make_env

class Safety(unittest.TestCase):
    def test_guard_allows_with_valid_state(self):
        make_env()
        from nox.safety import guard
        d = guard.turn_check(); self.assertTrue(d.allow, d)
    def test_stop_blocks_and_cannot_be_cleared_from_code(self):
        d, _ = make_env()
        from nox.safety import guard, stop
        stop.engage("test"); self.assertFalse(guard.turn_check().allow)
        self.assertFalse(any(n in dir(stop) for n in ("clear", "release", "resume", "disengage")))
    def test_missing_mandate_is_stop(self):
        make_env(); import os
        from nox.common import state_dir
        (state_dir() / "mandate.json").unlink()
        from nox.safety import stop; self.assertTrue(stop.is_stopped())
    def test_unsigned_mandate_rejected(self):
        d, _ = make_env()
        m = json.loads((d / "mandate.json").read_text()); m["budget"]["tokens"] = 10**12
        (d / "mandate.json").write_text(json.dumps(m))
        from nox.safety import guard; self.assertFalse(guard.turn_check().allow)
    def test_ttl_expired(self):
        make_env(ttl=-5)
        from nox.safety import guard; r = guard.turn_check(); self.assertFalse(r.allow); self.assertIn("TTL", r.reason)
    def test_budget_exhaustion(self):
        make_env(budget={"seconds": 10, "tokens": 10, "units": 10})
        from nox.safety import mandate
        from nox.common import Hold
        with self.assertRaises(Hold): mandate.charge(tokens=11)
    def test_owner_away_safe_mode(self):
        make_env(owner_seen=False)
        from nox.safety import guard; self.assertEqual(guard.turn_check().mode, "SAFE_MODE")
    def test_journal_chain_tamper_detected(self):
        d, _ = make_env()
        from nox.safety import journal
        journal.append("A", "t", "one"); journal.append("A", "t", "two"); self.assertTrue(journal.verify_chain())
        p = d / "journal.jsonl"; p.write_text(p.read_text().replace("one", "ONE"))
        self.assertFalse(journal.verify_chain())
    def test_journal_redacts_secret(self):
        make_env()
        from nox.safety import journal
        r = journal.append("A", "t", "api_key=sk_live_abcdefghijklmnop"); self.assertNotIn("sk_live", r["message"])
    def test_core_tamper_detected(self):
        make_env()
        from nox.safety import protected_core
        from nox.common import Hold
        protected_core.manifest_verify()
        orig = protected_core.core_digest; protected_core.core_digest = lambda: {"x": "y"}
        try:
            with self.assertRaises(Hold): protected_core.manifest_verify()
        finally: protected_core.core_digest = orig
    def test_protected_paths(self):
        from nox.safety import protected_core as pc
        for p in ("nox/safety/guard.py", "NOX_ACTIVATION_PLAN.md", "state/mandate.json", "x/NOX_PASSPORT_EXECUTABLE.md", "nox/orch/blocker_classifier.py"):
            self.assertTrue(pc.is_protected(pc.PKG_ROOT.parent / p), p)
        self.assertFalse(pc.is_protected(pc.PKG_ROOT.parent / "sandbox/new_module.py"))
        diff = "--- a/nox/safety/stop.py\n+++ b/nox/safety/stop.py\n@@ -1 +1 @@\n-a\n+b\n"
        self.assertTrue(pc.patch_touches_protected(diff))
    def test_hold_unknown(self):
        from nox.safety.hold_unknown import Evidence, judge, tl_of
        sha = "a" * 64
        self.assertEqual(judge(Evidence("a", "a", sha, "r", tests_passed=True)), "HOLD_UNKNOWN")        # автор==проверяющий
        self.assertEqual(judge(Evidence("a", "b", sha, "r", tests_passed=True), need_native=True), "HOLD_NATIVE_EVIDENCE")
        self.assertEqual(judge(Evidence("a", "b", sha, "r", native_receipt="k1", tests_passed=True), need_native=True), "PASS")
        self.assertEqual(int(tl_of(Evidence("a", "b", sha, "r", tests_passed=True))), 3)
    def test_refonly_blocks_effects(self):
        make_env()
        from nox.safety import refonly, sandbox
        from nox.common import Hold
        with self.assertRaises(Hold): sandbox.run_isolated(["true"], {})
    def test_secrets_guard(self):
        from nox.safety import secrets_guard as sg
        self.assertTrue(sg.scan("token = 'abcdefghijklmnop1234'")); self.assertFalse(sg.scan("NOX_OWNER_MAC_KEY_FILE=/path"))
    def test_net_allow_default_closed(self):
        make_env()
        from nox.safety import net_allow; from nox.common import Hold
        with self.assertRaises(Hold): net_allow.check_url("https://example.com/x")
        net_allow.check_url("http://127.0.0.1:8791/council")
if __name__ == "__main__": unittest.main()
