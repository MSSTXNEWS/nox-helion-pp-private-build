import dataclasses
from datetime import date
import unittest

from cascade_016_provenance import Claim, CheckResult, Source, arithmetic_subject, check_arithmetic, project


class Claims(unittest.TestCase):
    def setUp(self):
        self.day = date(2026, 12, 4)
        self.sources = {"m:known": Source("m:known", self.day)}

    def projection(self, c, *e, enabled=True):
        return project(c, e, sources=self.sources, enabled=enabled, today=self.day)

    def test_exact_arithmetic_and_confident_wrong_arithmetic(self):
        h = arithmetic_subject("0.1", "+", "0.2")
        c = Claim("calc", "arithmetic", "same-model", h, "0.3")
        true = check_arithmetic(c, "0.1", "+", "0.2", source_id="m:known")
        self.assertEqual(self.projection(c, true)["status"], "verified")
        wrong = dataclasses.replace(c, statement="0.4")
        false = check_arithmetic(wrong, "0.1", "+", "0.2", source_id="m:known")
        self.assertEqual(self.projection(wrong, false)["status"], "contradicted")
        self.assertEqual(self.projection(wrong, true)["status"], "unverified")
        with self.assertRaises(ValueError):
            check_arithmetic(c, "0.2", "+", "0.2", source_id="m:known")

    def test_failed_patch_check_and_wrong_ocr_frame_do_not_pass(self):
        for kind, checker in (("patch", "apply_and_test"), ("ocr_number", "frame_number_check")):
            c = Claim("claim", kind, "holder-model", "a" * 64, "proposed")
            r = CheckResult(checker, "oracle", c.digest(), "a" * 64, "m:known", "supported", True)
            self.assertEqual(self.projection(c, r)["status"], "verified")
            self.assertEqual(self.projection(c, dataclasses.replace(r, prerequisites_met=False))["status"], "unverified")
            self.assertEqual(self.projection(c, dataclasses.replace(r, subject_sha256="b" * 64))["status"], "unverified")

    def test_model_preference_and_self_review_do_not_prove_retrieval(self):
        c = Claim("fact", "retrieval", "holder-model", "b" * 64, "statement")
        r = CheckResult("source_freshness", "holder-model", c.digest(), "b" * 64, "m:known", "supported", True)
        self.assertEqual(self.projection(c, r)["status"], "unverified")
        r = dataclasses.replace(r, checker_kind="preference", producer="different-model")
        self.assertEqual(self.projection(c, r)["status"], "unverified")

    def test_unknown_sources_never_emitted_and_cannot_be_fabricated(self):
        c = Claim("fact", "retrieval", "holder-model", "b" * 64, "statement")
        checks = [CheckResult("source_freshness", "oracle", c.digest(), "b" * 64, f"m:{i}", "supported", True)
                  for i in range(50)]
        for r in checks:
            actual = self.projection(c, r)
            self.assertEqual(actual["evidence"], [])
            self.assertIn("не проверено", actual["label"])
        self.assertEqual(self.projection(c, checks[0], enabled=False)["status"], "disabled")

    def test_conflict_retained_and_memory_ref_dated(self):
        c = Claim("fact", "retrieval", "holder-model", "b" * 64, "statement")
        r = CheckResult("source_freshness", "oracle", c.digest(), "b" * 64, "m:known", "supported", True)
        actual = self.projection(c, r, r, dataclasses.replace(r, verdict="contradicted"))
        self.assertEqual(actual["status"], "disputed")
        self.assertEqual(len(actual["evidence"]), 2)
        self.assertEqual(actual["evidence"][0]["date"], "2026-12-04")
