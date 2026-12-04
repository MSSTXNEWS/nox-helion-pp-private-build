import unittest
from selfwork_008 import validate


def fixture():
    runs = []
    summary = {}
    for d in range(4):
        runs.extend(dict(d=d, ok=i > 1, secs=i + d) for i in range(18))
        summary[str(d)] = dict(n=18, null_share=.111, median_s=d+9, p_max_s=d+17)
    return dict(check="perf", ok=True, expected_runs=72, got_runs=72, summary=summary, runs=runs)


class PerfBaselineTest(unittest.TestCase):
    def test_exact_legacy_baseline_and_actual_median(self):
        result = validate(fixture())
        self.assertEqual(result["0"], dict(runs=18, null_share=.111, median_s=8.5, max_s=17))
        self.assertEqual(result["3"]["median_s"], 11.5)

    def test_incomplete_exception_bad_depth_or_wrong_stats(self):
        for alter in (
            lambda x: x["runs"].pop(),
            lambda x: x["runs"][0].update(err="timeout"),
            lambda x: x["runs"][0].update(d=1),
            lambda x: x["runs"][0].update(secs=float("nan")),
            lambda x: x["summary"]["0"].update(null_share=0),
            lambda x: x["summary"]["0"].update(median_s=8.5),
            lambda x: x["summary"]["0"].update(p_max_s=18),
        ):
            with self.subTest(alter=alter):
                data = fixture()
                alter(data)
                with self.assertRaises(ValueError):
                    validate(data)


if __name__ == "__main__":
    unittest.main()
