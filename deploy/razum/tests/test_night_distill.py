"""Standalone CPU distillation regression; artificial soft targets, no network or model downloads."""

import copy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import night_distill as d


def samples():
    train, holdout = [], []
    descriptions = ("печальный-неудачный", "описание-предмет", "радостный-успешный")
    for group, count, output in (("учеб", 24, train), ("экзам", 12, holdout)):
        for label, suffix in enumerate(descriptions):
            for i in range(count):
                scores = [
                    [0.92 if j == label else 0.04 for j in range(3)],
                    [0.84 if j == label else 0.08 for j in range(3)],
                ]
                row = {
                    "text": f"{group}{i}-{suffix}",
                    "labels": d.CLASSES,
                    "family": d.FAMILY,
                    "teachers": dict(zip(d.TEACHERS, scores)),
                }
                if output is holdout:
                    row["gold"] = d.CLASSES[label]
                output.append(row)
    return train, holdout


class NightDistillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.train, self.gold = samples()

    def run_sample(self):
        return d.distill(
            self.root,
            self.train,
            self.gold,
            provenance={"source": "synthetic test fixtures"},
        )

    def test_actual_weights_metrics_and_persistent_receipt(self):
        r = self.run_sample()
        self.assertEqual(r["status"], "accepted")
        report = d.status(self.root)["last"]
        self.assertEqual(report["counts"], {"train": 72, "holdout": 36})
        self.assertEqual(report["metrics"]["student"]["macro_f1"], 1.0)
        self.assertEqual(set(report["metrics"]["teachers"]), set(d.TEACHERS))
        self.assertTrue(
            d.verify_acceptance(self.root, r["receipt_sha"], r["student_sha256"])
        )
        model = d._object(d._root(self.root), "students", r["student_sha256"])
        self.assertTrue(any(abs(w) > 0.01 for w in model["weights"][0]))
        self.assertGreater(d.predict(model, "радостный-успешный")["positive"], 0.50)
        hint = d.predict_if_active(self.root, "радостный")
        self.assertEqual(hint["scope"], "isolated_ru_term")
        self.assertFalse(hint["authoritative"])
        self.assertIsNone(d.predict_if_active(self.root, "Я счастлив"))
        self.assertEqual(self.run_sample()["status"], "unchanged")

    def test_rejection_retains_active_and_does_not_certify_candidate(self):
        original = self.run_sample()
        for row in self.gold:
            row["gold"] = d.CLASSES[(d.CLASSES.index(row["gold"]) + 1) % 3]
        bad = self.run_sample()
        self.assertEqual(bad["status"], "rejected")
        self.assertFalse(
            d.verify_acceptance(self.root, bad["receipt_sha"], bad["student_sha256"])
        )
        self.assertEqual(
            d.status(self.root)["active"]["receipt_sha"], original["receipt_sha"]
        )

    def test_snapshots_roll_back_after_new_fit_and_corruption_fails_closed(self):
        first = self.run_sample()
        for row in self.train:
            values = row["teachers"][d.TEACHERS[1]]
            row["teachers"][d.TEACHERS[1]] = [0.72 * x + 0.28 / 3 for x in values]
        second = self.run_sample()
        self.assertEqual(second["status"], "accepted")
        self.assertNotEqual(first["student_sha256"], second["student_sha256"])
        self.assertEqual(
            d.rollback(self.root)["active"]["receipt_sha"], first["receipt_sha"]
        )
        self.assertFalse(
            d.verify_acceptance(
                self.root, second["receipt_sha"], second["student_sha256"]
            )
        )
        path = d._root(self.root) / "students" / (first["student_sha256"] + ".json")
        path.write_bytes(b"bad fixture")
        self.assertFalse(
            d.verify_acceptance(
                self.root, first["receipt_sha"], first["student_sha256"]
            )
        )
        self.assertIsNone(d.predict_if_active(self.root, "радостный"))
        self.assertEqual(d.status(self.root)["status"], "hold")

    def test_data_validity_and_ontology(self):
        for mode in (
            "missing_teacher",
            "cross_family",
            "labels",
            "bad_scores",
            "leak",
            "shared_group",
            "train_has_gold",
        ):
            with self.subTest(mode=mode):
                training, gold = copy.deepcopy(self.train), copy.deepcopy(self.gold)
                if mode == "missing_teacher":
                    training[0]["teachers"].pop(d.TEACHERS[0])
                if mode == "cross_family":
                    training[0]["family"] = "silero_vad"
                if mode == "labels":
                    training[0]["labels"] = list(reversed(d.CLASSES))
                if mode == "bad_scores":
                    training[0]["teachers"][d.TEACHERS[0]][0] = float("nan")
                if mode == "leak":
                    gold[0]["text"] = training[0]["text"]
                if mode == "shared_group":
                    gold[0]["text"] = training[0]["text"] + "а"
                if mode == "train_has_gold":
                    training[0]["gold"] = "neutral"
                with self.assertRaises(ValueError):
                    d.distill(self.root, training, gold, provenance={})
        self.assertIsNone(d.status(self.root)["active"])
        self.assertEqual(d.tick(self.root)["status"], "hold")

    def test_worst_teacher_gate_and_source_inventory(self):
        for row in self.gold:
            probs = row["teachers"][d.TEACHERS[1]]
            row["teachers"][d.TEACHERS[1]] = [probs[2], probs[0], probs[1]]
        report = self.run_sample()
        self.assertEqual(report["status"], "rejected")
        self.assertFalse(report["gate"]["checks"]["all_teachers"])
        self.assertIsNone(d.predict_if_active(self.root, "радость"))
        self.assertTrue(
            all(
                d.coverage()[n]["status"] == "hold"
                for n in ("Silero VAD", "RuBERT tiny NLI", "ML-SentiCon")
            )
        )


if __name__ == "__main__":
    unittest.main()
