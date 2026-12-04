from dataclasses import replace
import hashlib
import json
import unittest

from verifier_boundary import Evidence, Status, public_payload, verifier_export, verdict


class TestBoundary(unittest.TestCase):
    def setUp(self):
        self.public = {"id":"fixture", "source":"own", "files":{"m.py":"def f(): return 0"},
                       "bug":"wrong result", "region":"m.py:f", "user_action":"obtain f",
                       "red_test":"check the public example"}
        self.private = {"closed_test":"evaluate the unseen behavior",
                        "neighbor_tests":["preserve the neighboring output"],
                        "good_fix":"reference implementation ordered by fixture",
                        "bad_fix":"incomplete implementation ordered by fixture",
                        "expected_outputs":{"separate":"secret expected output"}}

    def receipts(self):
        proof_sha = hashlib.sha256(public_payload(self.public)).hexdigest()
        return [Evidence(stage, "fixture", "a"*40 if stage in ("review", "red_before") else "b"*40,
                         "c"*64, proof_sha, Status.FAIL if stage == "red_before" else Status.PASS)
                for stage in ("review", "red_before", "red_after", "neighbor", "closed")]

    def decide(self, proofs, extra=()):
        return verdict(self.public, baseline="a"*40, combined="b"*40,
                       environment="c"*64, proofs=proofs, extra=extra)

    def test_solver_receives_only_public_serialized_fields(self):
        data = verifier_export(self.public, self.private)
        view = json.loads(data)
        for key in ("closed_test", "good_fix", "bad_fix", "neighbor_tests", "expected_outputs"):
            self.assertNotIn(key, view)
        self.assertNotIn(self.private["closed_test"].encode(), data)
        self.assertEqual(public_payload(view), data)
        view["files"]["m.py"] = "changed"
        self.assertEqual(public_payload(self.public), data)

    def test_unknown_top_level_and_nested_paths_fail_closed(self):
        with self.assertRaises(ValueError):
            public_payload({**self.public, "closed_test": self.private["closed_test"]})
        for path in ("../m.py", "/m.py", ".git/config", "obj/closed_test.py"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                public_payload({**self.public, "files":{path:"test"}})
        with self.assertRaises(ValueError):
            public_payload({**self.public, "public_tests":[{"closed_test":"test"}]})

    def test_verbatim_private_artifacts_rejected_in_curated_field(self):
        with self.assertRaisesRegex(ValueError, "verbatim"):
            verifier_export({**self.public, "bug":"Notes: "+self.private["closed_test"]}, self.private)
        with self.assertRaisesRegex(ValueError, "verbatim"):
            verifier_export({**self.public, "red_test":"Trace: "+self.private["expected_outputs"]["separate"]}, self.private)
        with self.assertRaises(ValueError):
            verifier_export(self.public, {**self.private, "neighbor_tests":[]})

    def test_correct_different_candidate_only_needs_behavior_evidence(self):
        self.assertEqual(self.decide(self.receipts()), "ACCEPTED")

    def test_public_fix_with_neighbor_regression_rejected(self):
        rows = self.receipts()
        rows[3] = replace(rows[3], status=Status.FAIL)
        self.assertEqual(self.decide(rows), "REJECT_REGRESSION")
        rows = self.receipts()
        rows[4] = replace(rows[4], status=Status.FAIL)
        self.assertEqual(self.decide(rows), "REJECT_CLOSED")

    def test_harness_outcomes_not_model_failures(self):
        rows = self.receipts()
        rows[-1] = replace(rows[-1], status=Status.TIMEOUT)
        self.assertEqual(self.decide(rows), "HARNESS_TIMEOUT")
        rows[-1] = replace(rows[-1], status=Status.ERROR)
        self.assertEqual(self.decide(rows), "HARNESS_ERROR")
        self.assertEqual(self.decide(rows[:-1]), "HOLD_NOT_RUN")

    def test_revision_environment_duplicates_and_required_rollback(self):
        rows = self.receipts()
        for altered in (replace(rows[-1], revision="d"*40),replace(rows[-1], environment="d"*64),
                        replace(rows[-1], public_sha256="d"*64),replace(rows[-1], task_id="other")):
            self.assertEqual(self.decide(rows[:-1]+[altered]), "HOLD_EVIDENCE_MISMATCH")
        self.assertEqual(self.decide(rows+[rows[-1]]), "HOLD_EVIDENCE_MISMATCH")
        self.assertEqual(self.decide(rows, ("rollback",)), "HOLD_NOT_RUN")

    def test_unreviewed_or_not_red_before_blocks_acceptance(self):
        rows = self.receipts()
        rows[1] = replace(rows[1], status=Status.PASS)
        self.assertEqual(self.decide(rows), "HOLD_INVALID_CONTRACT")


if __name__ == "__main__":
    unittest.main()
