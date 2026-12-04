from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import os
import subprocess
import sys
import unittest

from verifier_pipeline import authenticate_envelope, packed


HERE = Path(__file__).parent
BOUNDARY = Path(os.environ.get("NOX_VERIFIER_BOUNDARY", HERE.parent.parent / "nox-wave3/verifier/verifier_boundary.py"))
SCRIPT = HERE / "verifier_pipeline.py"
KEY = b"\x7c" * 32


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.public = {"id":"case", "source":"own", "files":{"app.py":"def f(): return 0"},
                       "bug":"f incorrectly returns 0", "region":"app.py:f", "user_action":"call f",
                       "red_test":"run the public sample"}
        self.private = {"closed_test":"evaluator secret argument only",
                        "neighbor_tests":["preserve the separate functionality"],
                        "good_fix":"a private reference implementation", "bad_fix":"a known invalid example"}
        self.fixture("input", self.public)
        self.fixture("hidden", self.private)
        self.location("key").write_bytes(KEY.hex().encode() + b"\n")
        self.location("key").chmod(0o600)
        self.assertEqual(self.step("publish-public", "--public", "input", "--private", "hidden",
                                   "--out", "view").returncode, 0)
        self.digest = hashlib.sha256(self.location("view").read_bytes()).hexdigest()
        self.policy = {"task_id":"case", "run_id":"r1", "baseline":"a"*40, "combined":"b"*40,
                       "environment":"c"*64, "public_sha256":self.digest, "extra":[]}
        self.fixture("policy", self.policy)
        self.rows = [{"stage":stage, "task_id":"case", "revision":"a"*40 if stage in ("review", "red_before") else "b"*40,
                      "environment":"c"*64, "public_sha256":self.digest,
                      "status":"FAIL" if stage == "red_before" else "PASS"}
                     for stage in ("review", "red_before", "red_after", "neighbor", "closed")]
        self.seal()

    def location(self, name):
        return self.root / name

    def fixture(self, name, obj):
        self.location(name).write_bytes(packed(obj))
        self.location(name).chmod(0o600)

    def seal(self, run_id="r1"):
        self.fixture("receipts", authenticate_envelope(KEY, run_id=run_id, receipts=self.rows))

    def step(self, step, *args, boundary=BOUNDARY):
        return subprocess.run([sys.executable, "-BI", str(SCRIPT), "--boundary", str(boundary), step,
                               *[a if a.startswith("--") else str(self.location(a)) for a in args]],
                              capture_output=True, check=False)

    def verdict(self):
        result = self.step("collect", "--public", "view", "--policy", "policy",
                           "--receipts", "receipts", "--key", "key")
        return result.returncode, json.loads(result.stdout)["decision"]

    def test_public_step_does_not_need_any_private_file(self):
        self.location("hidden").unlink()
        self.location("key").unlink()
        result = self.step("read-public", "--public", "view")
        self.assertEqual(result.returncode, 0)
        self.assertNotIn(b"secret", result.stdout)
        self.assertNotIn("closed_test", json.loads(result.stdout))

    def test_export_never_overwrites(self):
        before = self.location("view").read_bytes()
        result = self.step("publish-public", "--public", "input", "--private", "hidden", "--out", "view")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.location("view").read_bytes(), before)

    def test_noncanonical_hidden_field_or_duplicate_rejected(self):
        self.location("view").write_bytes(b'{"id":"case","id":"other"}')
        self.assertEqual(self.step("read-public", "--public", "view").returncode, 2)
        self.fixture("view", {**self.public, "closed_test":"secret"})
        self.assertEqual(self.step("read-public", "--public", "view").returncode, 2)

    def test_legitimate_receipts_and_neighbor_failure(self):
        self.assertEqual(self.verdict(), (0, "ACCEPTED"))
        self.rows[3]["status"] = "FAIL"
        self.seal()
        self.assertEqual(self.verdict(), (1, "REJECT_REGRESSION"))

    def test_tampering_and_cross_run_replay_rejected(self):
        body = json.loads(self.location("receipts").read_bytes())
        body["receipts"][3]["status"] = "FAIL"
        self.fixture("receipts", body)
        self.assertEqual(self.verdict(), (2, "HOLD_INVALID_PIPELINE_INPUT"))
        self.seal(run_id="r2")
        self.assertEqual(self.verdict(), (2, "HOLD_INVALID_PIPELINE_INPUT"))

    def test_wrong_boundary_pins_and_exposed_key_hold(self):
        self.location("fake").write_text("raise RuntimeError('must never execute')")
        r = self.step("read-public", "--public", "view", boundary=self.location("fake"))
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(b"must never execute", r.stdout + r.stderr)
        self.location("key").chmod(0o644)
        self.assertEqual(self.verdict(), (2, "HOLD_INVALID_PIPELINE_INPUT"))

    def test_missing_and_harness_status_not_accepted(self):
        self.rows[-1]["status"] = "HARNESS_TIMEOUT"
        self.seal()
        self.assertEqual(self.verdict(), (1, "HARNESS_TIMEOUT"))
        self.rows.pop()
        self.seal()
        self.assertEqual(self.verdict(), (1, "HOLD_NOT_RUN"))


if __name__ == "__main__":
    unittest.main()
