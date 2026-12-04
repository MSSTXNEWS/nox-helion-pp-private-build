from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from staging_acceptance import (Hold, append_acceptance, candidate_record, canonical,
                                manifest_sha256, reduce_ledger, seal)

NOW = datetime(2026, 12, 4, 23, 0, tzinfo=timezone.utc)
BASE = "a" * 40
KEY = b"k" * 32
TRUST = {"verifier-k1": KEY}


def fields(candidate="b" * 40, run="run-1"):
    proposal = {"author": "builder", "base": BASE, "candidate": candidate,
                "files": {"publish/01-backend/core/handler.py": "c" * 64}}
    receipt = {"schema": "nox.isolated-stage.receipt.v1", "author": "builder",
               "verifier": "verifier-k1", "run_id": run, "checked_at": "2026-12-04T22:59:49Z",
               "scope": "isolated-staging", "status": "PASS", "base": BASE,
               "candidate": candidate, "manifest_sha256": manifest_sha256(proposal["files"]),
               "evidence_sha256": "d" * 64}
    return proposal, receipt


def packet(receipt):
    return {"receipt": receipt, "hmac_sha256": seal(KEY, receipt)}


class AcceptanceTest(unittest.TestCase):
    def setUp(self):
        dir = tempfile.TemporaryDirectory()
        self.addCleanup(dir.cleanup)
        self.file = Path(dir.name) / "acceptance.jsonl"

    def record(self, p, r):
        return append_acceptance(self.file, p, packet(r), BASE, TRUST, now=NOW)

    def test_isolated_success_and_idempotent_exact_retry(self):
        p, r = fields()
        event = self.record(p, r)
        self.assertEqual(event["decision"], "ACCEPTED_ISOLATED_STAGING_ONLY")
        self.assertEqual(event["sequence"], 1)
        self.assertEqual(self.record(p, r), event)
        self.assertEqual(reduce_ledger(self.file.read_bytes()), (event,))

    def test_wrong_base_or_manifest_or_author_denied(self):
        p, r = fields()
        with self.assertRaisesRegex(Hold, "BASE_MISMATCH"):
            candidate_record(p, packet(r), "e" * 40, TRUST, now=NOW)
        p["files"]["publish/01-backend/core/handler.py"] = "e" * 64
        with self.assertRaisesRegex(Hold, "RECEIPT_IDENTITY_MISMATCH"):
            self.record(p, r)
        p, r = fields()
        p["author"] = "fake_other_author"
        with self.assertRaisesRegex(Hold, "RECEIPT_IDENTITY_MISMATCH"):
            self.record(p, r)
        self.assertFalse(self.file.exists())

    def test_wrong_signer_or_stale_or_non_stage_receipt_denied(self):
        p, r = fields()
        with self.assertRaisesRegex(Hold, "UNTRUSTED_VERIFIER"):
            candidate_record(p, {"receipt": r, "hmac_sha256": "e" * 64}, BASE, TRUST, now=NOW)
        for key, value, reason in (("scope", "production", "NO_ISOLATED_STAGE_PASS"),
                                   ("status", "FIXTURE", "NO_ISOLATED_STAGE_PASS"),
                                   ("checked_at", "2026-12-04T22:45:00Z", "STALE_OR_FUTURE_RECEIPT"),
                                   ("checked_at", "2026-12-04T23:00:01Z", "STALE_OR_FUTURE_RECEIPT")):
            with self.subTest(key=key, val=value), self.assertRaisesRegex(Hold, reason):
                self.record(p, dict(r, **{key: value}))
        p["author"] = "verifier-k1"
        with self.assertRaisesRegex(Hold, "INDEPENDENT_VERIFIER_REQUIRED"):
            self.record(p, dict(r, author="verifier-k1"))

    def test_control_workflow_and_path_escape_denied(self):
        for name in ("control/slot422.cmd", ".github/workflows/ci.yml",
                     "publish/09-ops/run/apply.py", "publish/01-backend/a/../escape.py",
                     "publish/01-backend/core/install.sh", "publish/01-backend/core/policy.json"):
            p, r = fields()
            p["files"] = {name: "c" * 64}
            with self.subTest(name=name), self.assertRaisesRegex(Hold, "PATH_OR_DIGEST_NOT_ALLOWED"):
                self.record(p, r)
        self.assertFalse(self.file.exists())

    def test_replay_conflict_and_tamper_are_rejected(self):
        p, r = fields()
        e = self.record(p, r)
        p2, r2 = fields("e" * 40)
        with self.assertRaisesRegex(Hold, "REPLAY_OR_CANDIDATE_CONFLICT"):
            self.record(p2, r2)
        with self.assertRaisesRegex(Hold, "BROKEN_CHAIN"):
            reduce_ledger(canonical(dict(e, author="someone-else")) + b"\n")
        with self.assertRaisesRegex(Hold, "TRUNCATED_LEDGER"):
            reduce_ledger(self.file.read_bytes()[:-1])

    def test_concurrent_append_keeps_chain_valid(self):
        data = [fields(str(i) * 40, f"run-x{i}") for i in range(8)]
        with ThreadPoolExecutor(max_workers=8) as pool:
            result = list(pool.map(lambda item: self.record(*item), data))
        chain = reduce_ledger(self.file.read_bytes())
        self.assertEqual(len(result), len(chain))
        self.assertEqual(set(x["event_sha256"] for x in result), set(x["event_sha256"] for x in chain))

    def test_symlink_and_world_readable_ledger_never_written(self):
        p, r = fields()
        outside = self.file.with_name("outside")
        outside.write_bytes(b"untouched")
        self.file.symlink_to(outside)
        with self.assertRaises(OSError):
            self.record(p, r)
        self.assertEqual(outside.read_bytes(), b"untouched")
        self.file.unlink()
        self.file.write_bytes(b"")
        self.file.chmod(0o644)
        with self.assertRaisesRegex(Hold, "UNSAFE_LEDGER"):
            self.record(p, r)
        self.assertEqual(self.file.read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()
