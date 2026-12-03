"""Exercise the actual CAS, gates, leases and SQLite in isolated temporary projects."""

from datetime import datetime
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distill_cache as cache
import night_cycle
import night_distill
import night_studio
from test_night_distill import samples


class CacheTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.receipt = night_distill.distill(
            self.root, *samples(), provenance={"case": "artificial teachers"}
        )
        self.assertEqual(self.receipt["status"], "accepted")

    def stage(self):
        result = cache.stage_intermediate(self.receipt, self.root, now=0)
        self.assertEqual(result["status"], "cached")
        return result["digest"], result["bytes"]

    def test_real_acceptance_age_lease_and_idempotent_removal(self):
        d, n = self.stage()
        anchor = self.root / "state" / "actual_teacher_weights.gguf"
        anchor.write_bytes(b"permanent")
        self.assertIn("retention", cache.collect(self.root, cache.DAY)["retained"])
        with cache.lease(d, self.root, 0) as handle:
            self.assertTrue(handle.read())
            self.assertIn("leased", cache.collect(self.root, 4 * cache.DAY)["retained"])
        result = cache.collect(self.root, 4 * cache.DAY)
        self.assertEqual((result["removed"], result["bytes"]), (1, n))
        self.assertEqual(cache.collect(self.root, 5 * cache.DAY)["removed"], 0)
        self.assertEqual(anchor.read_bytes(), b"permanent")
        self.assertTrue(
            night_distill.verify_acceptance(
                self.root, self.receipt["receipt_sha"], self.receipt["student_sha256"]
            )
        )

    def test_stale_receipt_and_source_hash_fail_closed(self):
        d, _ = self.stage()
        bad = dict(self.receipt, receipt_sha="0" * 64)
        self.assertEqual(
            cache.stage_intermediate(bad, self.root)["status"], "unverified"
        )
        with patch.object(night_distill, "verify_acceptance", return_value=False):
            self.assertEqual(
                cache.collect(self.root, 4 * cache.DAY)["retained"],
                {"acceptance_unverified": 1},
            )
        p = cache._base(self.root) / "blobs" / d
        p.write_bytes(b"wrong")
        self.assertEqual(
            cache.collect(self.root, 4 * cache.DAY)["retained"], {"integrity": 1}
        )
        with self.assertRaises(ValueError):
            with cache.lease(d, self.root):
                pass

    def test_symlinks_and_path_from_registry_cannot_select_external_files(self):
        d, _ = self.stage()
        pending = cache._base(self.root) / "blobs" / d
        original = self.root / "unique"
        original.write_bytes(b"my project")
        pending.unlink()
        pending.symlink_to(original)
        self.assertIn(
            "unsafe_object", cache.collect(self.root, 4 * cache.DAY)["retained"]
        )
        with sqlite3.connect(cache._base(self.root) / "registry.sqlite3") as db:
            db.execute("UPDATE entry SET digest='../unique'")
        self.assertIn(
            "unrecognized", cache.collect(self.root, 4 * cache.DAY)["retained"]
        )
        self.assertEqual(original.read_bytes(), b"my project")

    def test_weight_opt_in_pinned_round_trip_and_usage(self):
        data = b"reproducible optional test bytes"
        digest = hashlib.sha256(data).hexdigest()
        item = {
            "name": "fixture.onnx",
            "sha256": digest,
            "bytes": len(data),
            "url": "https://example.invalid/pinned",
        }
        with patch.object(
            cache, "_weight_info", return_value=({"revision": "test-fixed"}, item)
        ):

            def stage():
                return cache.stage_weight_copy(
                    "vad",
                    data,
                    self.receipt["receipt_sha"],
                    self.receipt["student_sha256"],
                    self.root,
                    0,
                )

            self.assertEqual(stage()["status"], "weight_eviction_disabled")
            cache.set_weight_eviction(True, self.root)
            with patch.object(
                cache.urllib.request, "urlopen", return_value=io.BytesIO(b"not equal")
            ):
                self.assertEqual(stage()["status"], "reacquisition_failed")
            with patch.object(
                cache.urllib.request, "urlopen", return_value=io.BytesIO(data)
            ):
                self.assertEqual(stage()["status"], "cached")
            for day in (10, 11, 12):
                with cache.lease(digest, self.root, day * cache.DAY) as stream:
                    self.assertEqual(stream.read(), data)
            self.assertIn(
                "recent_or_frequent",
                cache.collect(self.root, 31 * cache.DAY)["retained"],
            )
            cache.set_weight_eviction(False, self.root)
            self.assertIn(
                "weight_opt_in_required",
                cache.collect(self.root, 60 * cache.DAY)["retained"],
            )
            cache.set_weight_eviction(True, self.root)
            self.assertEqual(
                cache.collect(self.root, 60 * cache.DAY)["bytes"], len(data)
            )
        for forbidden in ("ctx", "body", "bootstrap", "student", "../../outside"):
            with self.assertRaises(ValueError):
                cache._weight_info(forbidden)


class NightPipelineTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.now = datetime(2026, 12, 3, 2, 15, tzinfo=ZoneInfo("Europe/Moscow"))

    def test_shared_night_is_idempotent_and_legacy_authorization_is_separate(self):
        self.assertEqual(night_cycle.run(self.root, self.now)["status"], "disabled")
        night_studio.set_enabled(True, self.root)
        with patch.dict(os.environ, {"NOX_MICRO_DIR": str(self.root / "missing")}):
            result = night_cycle.run(self.root, self.now)
        receipt = result["receipt"]
        self.assertEqual(receipt["studio"], "created")
        self.assertEqual(receipt["generative_sft"]["status"], "GATED")
        self.assertEqual(receipt["distill"]["status"], "hold")
        self.assertEqual(receipt["gc"]["removed"], 0)
        self.assertEqual(night_cycle.run(self.root, self.now)["receipt"], receipt)
        self.assertFalse((self.root / "state/TRAIN_OK").exists())

    def test_both_family_entry_points_use_independent_modules(self):
        night_studio.set_enabled(True, self.root)
        (self.root / "state/TRAIN_OK").write_text("temporary private test gate")
        report = night_cycle.run(self.root, self.now)["receipt"]
        self.assertEqual(report["generative_sft"]["status"].upper(), "HOLD")
        self.assertIn("status", report["distill"])
        self.assertNotEqual(report["generative_sft"].get("reason"), "family_failed")

    def test_family_timeout_and_detached_claim(self):
        slow = self.root / "slow.py"
        slow.write_text("import time\ntime.sleep(15)\n")
        a = time.monotonic()
        r = night_cycle._family(slow, [], self.root, 0.15)
        self.assertEqual(r["reason"], "family_timeout")
        self.assertLess(time.monotonic() - a, 4)
        night_studio.set_enabled(True, self.root)
        with patch.dict(os.environ, {"NOX_MICRO_DIR": str(self.root / "missing")}):
            self.assertEqual(
                night_cycle.dispatch(self.root, self.now)["status"], "started"
            )
            self.assertIn(
                night_cycle.dispatch(self.root, self.now)["status"],
                ("running", "already_ran"),
            )
            for i in range(100):
                if night_cycle.dispatch(self.root, self.now)["status"] == "already_ran":
                    break
                time.sleep(0.02)
            self.assertLess(i, 99)


if __name__ == "__main__":
    unittest.main()
