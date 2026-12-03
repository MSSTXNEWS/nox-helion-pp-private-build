import math
import sys
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import svod


def softmax(logits, dimension):
    assert dimension == -1
    result = []
    for row in logits:
        weights = [math.exp(value - max(row)) for value in row]
        result.append([weight / sum(weights) for weight in weights])
    return result


class NliLabelsTests(unittest.TestCase):
    def run_stage(self, config, logits=()):
        model = Mock(config=SimpleNamespace(**config))
        model.side_effect = [SimpleNamespace(logits=[row]) for row in logits]
        tokenizer = Mock(side_effect=lambda left, right, **kwargs: {"pair": (left, right)})
        torch = SimpleNamespace(softmax=softmax, no_grad=nullcontext)
        with patch.object(svod, "_load", return_value=(tokenizer, model)), patch.dict(sys.modules, torch=torch):
            result = svod.stage_nli(["Да", "Нет"])
        return result, [call.kwargs["pair"] for call in model.call_args_list]

    def test_numeric_id_at_end(self):
        config = {"id2label": {0: "Entailment", 1: "Neutral", 2: "CONTRADICTION"}}
        result, pairs = self.run_stage(config, [[0, 0, 8], [8, 0, 0]])
        self.assertEqual(result, ([1, 0], "nli"))
        self.assertEqual(pairs, [("Да", "Нет"), ("Нет", "Да")])

    def test_json_keys_and_reordered_labels(self):
        config = {"id2label": {"0": "contradiction", "1": "neutral", "2": "entailment"},
                  "label2id": {"neutral": 1, "contradiction": 0, "entailment": 2}}
        result, _ = self.run_stage(config, [[0, 0, 8], [8, 0, 0]])
        self.assertEqual(result, ([0, 1], "nli"))

    def test_reverse_mapping(self):
        labels = {"entailment": "0", "contradiction": "1", "neutral": "2"}
        for field in ("id2label", "label2id"):
            with self.subTest(field=field):
                result, _ = self.run_stage({field: labels}, [[0, 8, 0], [0, 0, 8]])
                self.assertEqual(result, ([1, 0], "nli"))

    def test_uncertain_label_metadata_holds_before_forward(self):
        for config in (
            {},
            {"id2label": {0: "LABEL_0", 1: "LABEL_1"}},
            {"id2label": {0: "contradiction", 1: "Contradiction"}},
            {"id2label": {0: "contradiction"}, "label2id": {"entailment": 0}},
            {"id2label": {0: "contradiction"}, "label2id": {"contradiction": 1}},
            {"id2label": {"-1": "contradiction"}},
        ):
            with self.subTest(config=config):
                self.assertEqual(self.run_stage(config), (([0, 0], "HOLD:nli-labels"), []))

    def test_short_logit_vector_discards_partial_penalties(self):
        config = {"id2label": {0: "neutral", 1: "contradiction"}}
        result, _ = self.run_stage(config, [[0, 8], [0]])
        self.assertEqual(result, ([0, 0], "HOLD:nli-labels"))

    def test_no_pair_skips_loading(self):
        with patch.object(svod, "_load") as load:
            self.assertEqual(svod.stage_nli(["Да"]), ([0], "skip"))
            self.assertEqual(svod.stage_nli([]), ([], "skip"))
            load.assert_not_called()


if __name__ == "__main__":
    unittest.main()
