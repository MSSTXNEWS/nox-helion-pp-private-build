import unittest

from life_017 import Calibrator, Channel, Cohort, ExecutionStatus, Observation


RU = Cohort("ru", "route", "v4")
ES = Cohort("es", "route", "v4")
E, P = Channel.EVIDENCE, Channel.PLAN


def obs(sample_id, score, outcome, cohort=RU, channel=E):
    return Observation(sample_id, cohort, channel, score, outcome)


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.c = Calibrator([
            obs("a", .9, True), obs("b", 1, True),
            obs("a", .9, True, channel=P), obs("b", 1, False, channel=P),
            obs("c", .9, False, ES), obs("d", 1, False, ES),
        ], min_bin_count=2)

    def test_channels_and_execution_independent(self):
        self.assertEqual(self.c.assess(RU, evidence_score=.9, plan_score=.9), {
            "evidence_confidence": 1.0, "plan_success_probability": .5, "execution_status": "UNKNOWN",
        })
        self.assertEqual(self.c.assess(RU, evidence_score=.9, observed_execution=ExecutionStatus.ERROR)
                         ["execution_status"], "ERROR")
        with self.assertRaises(ValueError):
            self.c.assess(RU, observed_execution="SUCCESS")

    def test_no_pool_across_language_revision_or_task_class(self):
        self.assertEqual(self.c.predict(ES, E, .9), 0)
        self.assertIsNone(self.c.predict(Cohort("ru", "route", "v5"), E, .9))
        self.assertIsNone(self.c.predict(Cohort("ru", "translate", "v4"), E, .9))

    def test_sparse_data_is_unknown(self):
        self.assertIsNone(self.c.predict(RU, E, .3))
        self.assertIsNone(self.c.predict(RU, E, None))
        self.assertIsNone(Calibrator([obs("a", .9, True)]).predict(RU, E, .9))

    def test_brier_ece_and_selective_coverage(self):
        rows = [obs("h1", .9, True), obs("h2", 1, False),
                obs("h3", .5, False), obs("h4", None, True)]
        p = self.c.evaluate(rows, RU, E)
        self.assertEqual((p.total, p.answered, p.coverage, p.brier, p.ece), (4, 2, .5, .5, .5))
        z = self.c.evaluate(rows, ES, E)
        self.assertEqual((z.total, z.coverage, z.brier, z.ece), (0, None, None, None))

    def test_all_abstain_has_zero_coverage_not_perfect_error(self):
        p = self.c.evaluate([obs("h1", .3, True)], RU, E)
        self.assertEqual((p.total, p.answered, p.coverage, p.brier, p.ece), (1, 0, 0, None, None))

    def test_holdout_ids_cannot_leak_across_cohorts(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            self.c.evaluate([obs("a", .6, True, ES)], ES, E)
        with self.assertRaises(ValueError):
            self.c.evaluate([obs("x", .9, True), obs("x", .9, False)], RU, E)

    def test_rejects_nonfinite_and_non_boolean(self):
        for bad in (float("nan"), float("inf"), -.1, True, "0.9", 10 ** 400):
            with self.subTest(bad=str(bad)[:12]), self.assertRaises(ValueError):
                self.c.predict(RU, E, bad)
        with self.assertRaises(ValueError):
            obs("h", .9, 1)


if __name__ == "__main__":
    unittest.main()
