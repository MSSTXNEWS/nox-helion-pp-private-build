"""Integration tests for the standalone journal. No packages, internet or GPU required."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET

import interest_journal as j


class InterestTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.q = j.grant(self.root, "atlas-demo", "ATLAS-LABEL-1", approved=True, now=0, interval=3600)

    def complete(self, start=0):
        return [j.tick(self.root, now=start + 3600 * i) for i in range(4)]

    def test_temporal_progress_and_independent_observations(self):
        first = j.tick(self.root, now=0)
        self.assertEqual(j.tick(self.root, now=3599), {"state": "idle"})
        rows = [first] + [j.tick(self.root, now=i * 3600) for i in range(1, 4)]
        self.assertEqual([r["geometry"]["passes"] for r in rows], [False, False, True, True])
        self.assertEqual(len({r["artifact_sha256"] for r in rows}), 4)
        self.assertEqual([r["geometry"]["gap_px"] for r in rows], [-15, -17, 18, 18])
        self.assertEqual([r["geometry"]["inside"] for r in rows], [False, False, True, True])
        self.assertEqual(rows[-1]["state"], "verified")
        self.assertEqual(j.tick(self.root, now=999999), {"state": "idle"})
        self.assertTrue(j.inspect(self.root, verify=True)["all_receipts_valid"])

    def test_late_correction_preserves_history_and_budget(self):
        old = self.complete()
        self.assertEqual(j.correct(self.root, self.q, 20, "owner requires 20px", now=12000), 2)
        new = self.complete(start=12000)
        self.assertEqual(new[-1]["state"], "no_fit")
        self.assertEqual(len(j.inspect(self.root)["receipts"]), 8)
        self.assertEqual(old[2]["artifact_sha256"], new[2]["artifact_sha256"])
        self.assertNotEqual(old[2]["receipt_sha256"], new[2]["receipt_sha256"])
        self.assertTrue(j.inspect(self.root, verify=True)["all_receipts_valid"])
        self.assertEqual(j.correct(self.root, self.q, 20, "same rule"), 2)
        self.assertEqual(j.correct(self.root, self.q, 6, "third revision"), 3)
        with self.assertRaises(ValueError):
            j.correct(self.root, self.q, 7, "out of budget")

    def test_explicit_source_unique_input_and_concurrent_claim(self):
        with self.assertRaises(ValueError):
            j.grant(self.root, "other", "chat-text")
        with self.assertRaises(ValueError):
            j.grant(self.root, "tmp/accidental", "X", approved=True)
        self.assertEqual(self.q, j.grant(self.root, "atlas-demo", "ATLAS-LABEL-1", approved=True))
        with ThreadPoolExecutor(max_workers=6) as pool:
            rows = list(pool.map(lambda _: j.tick(self.root, now=0), range(6)))
        self.assertEqual(sum("receipt_sha256" in r for r in rows), 1)
        self.assertEqual(len(j.inspect(self.root)["questions"]), 1)

    def test_verifier_and_atlas_contract_reject_modified_artifact(self):
        r = j.tick(self.root, now=0)
        folder = self.root / "atlas"
        item = j.export_atlas(self.root, r["receipt_sha256"], folder)
        self.assertEqual(item["schema"], "nox.atlas.receipt.v1")
        self.assertEqual(item["outcome"], "refuted")
        self.assertEqual(item["project_id"], "atlas-demo")
        body = (folder / item["artifact_name"]).read_bytes()
        self.assertEqual(hashlib.sha256(body).hexdigest(), item["artifact_sha256"])
        # Independent XML oracle: the right end of the first label is x=111, the next starts at 96.
        txt = ET.fromstring(body).findall("{http://www.w3.org/2000/svg}text")
        a, b = txt
        self.assertEqual(int(b.get("x")) - int(a.get("x")) - int(a.get("textLength")), -15)
        self.assertEqual(j.export_atlas(self.root, r["receipt_sha256"], folder), item)
        (self.root / r["artifact"]).write_bytes(b"tampered")
        self.assertFalse(j.inspect(self.root, verify=True)["all_receipts_valid"])
        with self.assertRaises(ValueError):
            j.export_atlas(self.root, r["receipt_sha256"], folder)

    def test_atlas_exports_authenticated_rule_and_revision_for_changed_result(self):
        old = self.complete()
        j.correct(self.root, self.q, 32, "owner requests larger clearance", now=16000)
        new = self.complete(start=16000)
        folder = self.root / "paired"
        before = j.export_atlas(self.root, old[-1]["receipt_sha256"], folder)
        after = j.export_atlas(self.root, new[-1]["receipt_sha256"], folder)
        self.assertEqual(before["artifact_name"], after["artifact_name"])
        self.assertNotEqual(before["event_id"], after["event_id"])
        self.assertEqual((before["outcome"], after["outcome"]), ("confirmed", "refuted"))
        self.assertEqual(before["geometry_rule"], {"version": "label-box-v1", "min_gap": 4, "revision": 1})
        self.assertEqual(after["geometry_rule"], {"version": "label-box-v1", "min_gap": 32, "revision": 2})
        self.assertEqual(j.inspect(self.root, verify=True)["all_receipts_valid"], True)

    def test_rechecks_all_supporting_files_and_recovers_without_extra_vote(self):
        for i in range(3):
            third = j.tick(self.root, now=3600 * i)
        file = self.root / third["artifact"]
        backup = file.read_bytes()
        file.write_bytes(b"damaged")
        self.assertEqual(j.tick(self.root, now=10800)["state"], "hold")
        self.assertEqual(j.tick(self.root, now=14400)["state"], "hold")
        file.write_bytes(backup)
        self.assertEqual(j.tick(self.root, now=18000)["state"], "verified")
        self.assertEqual(len(j.inspect(self.root)["receipts"]), 4)

    def test_persistent_stop_process_restart_and_serve_without_chat(self):
        j.pause(self.root, True)
        exe = [sys.executable, str(Path(j.__file__).resolve()), "--root", str(self.root)]
        def run(*args):
            return json.loads(subprocess.check_output([*exe, *args], text=True, timeout=8))
        self.assertEqual(run("--once"), {"state": "paused"})
        self.assertEqual(run("--resume"), {"paused": False})
        worker = subprocess.Popen([*exe, "--serve", "--poll", "1"], stdout=subprocess.PIPE)
        try:
            until = time.monotonic() + 6
            while time.monotonic() < until and not j.inspect(self.root)["receipts"]:
                time.sleep(0.05)
            self.assertEqual(len(j.inspect(self.root)["receipts"]), 1)
            worker.terminate()
            stdout, _ = worker.communicate(timeout=4)
            self.assertEqual(worker.returncode, 0)
            self.assertEqual(json.loads(stdout)["fixture"], "build")
        finally:
            if worker.poll() is None:
                worker.kill()
                worker.wait(timeout=3)
        self.assertEqual(run("--once"), {"state": "idle"})
        self.assertEqual(run("--stop"), {"paused": True})
        self.assertEqual(run("--once"), {"state": "paused"})


if __name__ == "__main__":
    unittest.main()
