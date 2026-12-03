"""CPU-only parameter learning from explicit reviews, including held-out synthetic contexts."""
import json
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import night_preference as model


def synthetic_utility(context):
    w, p, e = [2 * context[k] - 1 for k in model.FEATURES]
    return {"overview": -0.12 - 0.64 * p - 0.21 * e, "focus": 0.1 - 0.65 * w + 0.22 * p,
            "timeline": -0.04 + 0.58 * w + 0.6 * e}


def benchmark():
    """Two seeded disjoint samples; no owner data or text/model-prompt generation."""
    training = random.Random(451)
    holdout = random.Random(1994)
    rows = []
    for i in range(120):
        context = {k: training.random() for k in model.FEATURES}
        style = training.choice(model.STYLES)
        utility = synthetic_utility(context)[style]
        rating = min(5, max(1, round(3 + 2 * utility)))
        rows.append({"id": f"training-{i}", "style": style, "features": context, "rating": rating})
    sums = {label: {"hits": 0, "total_regret": 0.0} for label in ("prior", "fitted")}
    for _ in range(100):
        context = {k: holdout.random() for k in model.FEATURES}
        utility = synthetic_utility(context)
        winner = max(model.STYLES, key=utility.get)
        for label, examples in (("prior", ()), ("fitted", rows)):
            selected = model.choose(context, examples)["style"]
            sums[label]["hits"] += int(selected == winner)
            sums[label]["total_regret"] += utility[winner] - utility[selected]
    return {"training_reviews": len(rows), "held_out": 100, "prior_sha256": model.PRIOR_SHA256,
            **{k: {"top1": v["hits"] / 100, "mean_regret": round(v["total_regret"] / 100, 6)}
               for k, v in sums.items()}}


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        self.neutral = {k: .5 for k in model.FEATURES}
        self.review = {"id": "draft-7", "style": "timeline", "features": self.neutral, "rating": 5}

    def test_baseline_tie_policy_and_no_synthetic_reviews(self):
        cold = model.choose({})
        self.assertEqual(cold, model.choose(self.neutral))
        self.assertEqual((cold["style"], cold["ratings_used"]), ("overview", 0))
        self.assertEqual(cold["prior_sha256"], "f538f5865a9967d46d82fd0d627dd6447662beaad5fc979b6820d771fe10b009")
        self.assertEqual(set(cold["predictions"]), set(model.STYLES))
        for name in model.STYLES:
            self.assertEqual(cold["predictions"][name]["n"], 0)

    def test_one_review_has_known_analytic_posterior(self):
        pair = model.update(self.neutral, [], self.review)
        before, after = pair["before"], pair["after"]
        self.assertTrue(pair["changed"])
        self.assertEqual(after["style"], "timeline")
        self.assertAlmostEqual(after["parameters"]["timeline"]["weights"][0], 1 / 3)
        self.assertAlmostEqual(after["predictions"]["timeline"]["uncertainty"], 1 / 3**.5, places=6)
        self.assertEqual(after["parameters"]["focus"], before["parameters"]["focus"])
        self.assertLess(after["predictions"]["timeline"]["uncertainty"], before["predictions"]["timeline"]["uncertainty"])

    def test_replay_correction_and_retraction_restore_parameter_hash(self):
        second = dict(self.review, id="draft-8", rating=4, style="focus")
        changed = dict(self.review, rating=1)
        original = model.choose({}, [self.review, second])
        self.assertEqual(original, model.choose({}, [second, self.review, self.review]))
        revised = model.update({}, [self.review, second], changed)["after"]
        self.assertEqual(revised, model.choose({}, [changed, second]))
        removed = model.update({}, [self.review, second, changed], {"id": "draft-7", "rating": None})
        self.assertEqual(removed["after"], model.choose({}, [second]))
        self.assertEqual(model.choose({}, [self.review, {"id": "draft-7", "rating": None}]), model.choose({}))

    def test_same_model_scores_different_project_states(self):
        busy = model.choose({"workload": 1}, [self.review])
        idle = model.choose({"workload": 0}, [self.review])
        self.assertEqual(busy["model_sha256"], idle["model_sha256"])
        self.assertGreater(busy["predictions"]["focus"]["expected_rating"], idle["predictions"]["focus"]["expected_rating"])

    def test_review_updates_the_observed_context(self):
        rated = {**self.review, "features": {"workload": 1}}
        full = model.update({"workload": 1}, [], rated)
        empty = model.update({"workload": 0}, [], rated)
        def estimate(view):
            return view["predictions"]["timeline"]["expected_rating"]
        self.assertGreater(estimate(full["after"]), estimate(full["before"]))
        self.assertEqual(estimate(empty["after"]), estimate(empty["before"]))

    def test_corrupt_feedback_raises_and_unrated_is_not_a_vote(self):
        for bad in (float("nan"), 1.5, -1, True, "0.8"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                model.choose({"workload": bad})
        for row in ({"id": "x"}, dict(self.review, rating=True), dict(self.review, rating=6),
                    dict(self.review, style="other"), dict(self.review, id=" ")):
            with self.subTest(row=row), self.assertRaises(ValueError):
                model.choose({}, [row])
        clean = model.choose({}, [{"id": "unknown", "rating": None}])
        self.assertEqual(clean["ratings_used"], 0)

    def test_partial_or_reassigned_feedback_never_relabels_a_design(self):
        prior = model.choose({}, [self.review])
        for invalid in ({"id": "draft-7", "rating": 4}, dict(self.review, style="focus"),
                        dict(self.review, features={"workload": 1})):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                model.update({}, [self.review], invalid)
        with self.assertRaises(ValueError):
            model.choose({"worklaod": .2})
        self.assertEqual(prior, model.choose({}, [self.review]))

    def test_heldout_synthetic_contexts(self):
        result = benchmark()
        self.assertGreaterEqual(result["fitted"]["top1"], .85)
        self.assertGreater(result["fitted"]["top1"], result["prior"]["top1"] + .2)
        self.assertLess(result["fitted"]["mean_regret"], result["prior"]["mean_regret"])


if __name__ == "__main__":
    if "--benchmark" in sys.argv:
        print(json.dumps(benchmark(), sort_keys=True, indent=2))
    else:
        unittest.main()
