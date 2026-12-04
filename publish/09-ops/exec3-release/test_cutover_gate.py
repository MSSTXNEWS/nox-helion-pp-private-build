import copy
from datetime import datetime, timezone
import unittest

from cutover_gate import evaluate, parse

SHA = "a" * 40
PREVIOUS = "b" * 40
ORIGIN = "https://candidate.example.test"
NOW = datetime(2026, 12, 4, 22, 30, tzinfo=timezone.utc)


def evidence():
    details = {
        "stage": {"integrity_verified": True, "checks_passed": 11},
        "browser": {"owner_authenticated": True, "ordinary_entry": True,
                    "real_turns": 2, "observed_deployment_id": SHA},
        "live": {"nonempty_backend_response": True, "no_hold": True, "observed_deployment_id": SHA},
        "rollback": {"rehearsed": True, "restored_entry_healthy": True, "restored_deployment_id": PREVIOUS},
    }
    return {k: {"deployment_id": SHA, "target": ORIGIN, "status": "PASS",
                "checked_at": "2026-12-04T22:29:00Z", "details": v} for k, v in details.items()}


class CutoverGateTest(unittest.TestCase):
    def test_all_verified(self):
        self.assertEqual(evaluate(evidence(), SHA, ORIGIN, NOW), [])

    def test_not_run_and_missing(self):
        e = evidence()
        e["browser"]["status"] = "NOT_RUN"
        del e["live"]
        self.assertEqual(evaluate(e, SHA, ORIGIN, NOW), ["browser:NOT_RUN", "live:MISSING"])

    def test_live_cannot_use_another_build(self):
        e = evidence()
        e["live"]["details"]["observed_deployment_id"] = PREVIOUS
        e["stage"]["deployment_id"] = PREVIOUS
        e["browser"]["target"] = "https://legacy.example.test"
        self.assertEqual(evaluate(e, SHA, ORIGIN, NOW), ["browser:MISMATCH", "live:UNPROVEN", "stage:MISMATCH"])

    def test_no_old_future_or_fake_receipts(self):
        e = evidence()
        e["browser"]["checked_at"] = "2026-12-04T21:59:59Z"
        e["live"]["checked_at"] = "2026-12-04T22:30:16Z"
        e["rollback"]["details"]["restored_deployment_id"] = SHA
        e["stage"]["details"]["checks_passed"] = True
        self.assertEqual(evaluate(e, SHA, ORIGIN, NOW),
                         ["browser:STALE_OR_FUTURE", "live:STALE_OR_FUTURE", "rollback:UNPROVEN", "stage:UNPROVEN"])

    def test_rejects_duplicate_key_and_malformed_inputs(self):
        with self.assertRaises(ValueError):
            parse(b'{"browser":{},"browser":{}}')
        with self.assertRaises(ValueError):
            parse(b" " * 32769)
        for target in ("https://user@example.com", "https://foo/path", "http://foo", "https://foo:99999"):
            self.assertEqual(evaluate(evidence(), SHA, target, NOW), ["INPUT:INVALID_EXPECTATION"])

    def test_original_smoke_receipt_not_an_attestation(self):
        self.assertEqual(evaluate({"slot": 421, "rc": 0}, SHA, ORIGIN, NOW), ["INPUT:INVALID_SCHEMA"])
