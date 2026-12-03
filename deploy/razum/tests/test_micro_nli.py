import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import micro_nli as nli


class NliContractTests(unittest.TestCase):
    def test_out_of_scope_does_not_load_model(self):
        with patch.object(nli, "_infer") as infer:
            for source, claim, reason in [("Источник", "", "invalid_input"), ("Si llueve", "Caen gotas", "outside_ru_scope"),
                                          ("а" * 8200, "заявка", "input_too_long")]:
                with self.subTest(reason=reason):
                    out = nli.check_pair(source, claim)
                    self.assertEqual((out["status"], out["label"], out["reason"]), ("abstain", None, reason))
            infer.assert_not_called()

    def test_missing_runtime_is_explicit(self):
        with patch.object(nli, "_infer", side_effect=FileNotFoundError):
            self.assertEqual(nli.check_pair("Был снег.", "Шёл снег.")["status"], "unavailable")

    def test_threshold_and_non_authoritative_two_way_contract(self):
        for scores, label, status in [({"not_entailment": .99, "entailment": .01}, "not_entailment", "signal"),
                                      ({"not_entailment": .49, "entailment": .51}, None, "abstain")]:
            with self.subTest(status=status), patch.object(nli, "_infer", return_value=scores):
                out = nli.check_pair("Книги на полке.", "Сад расцвёл.")
                self.assertEqual((out["status"], out["label"], out["authoritative"]), (status, label, False))

    def test_even_high_scores_require_quantity_and_negation_checks(self):
        examples = [("Масса 27 кг", "Масса 27 г", "numeric_check_required"),
                    ("Запись есть", "Записи нет", "negation_check_required"),
                    ("Ирина благодарит Анну", "Анна благодарит Ирину", "participant_check_required"),
                    ("Вчера выставка закрылась", "Сегодня выставка открылась", "temporal_check_required")]
        with patch.object(nli, "_infer", return_value={"not_entailment": .001, "entailment": .999}):
            for a, b, reason in examples:
                with self.subTest(reason=reason):
                    out = nli.check_pair(a, b)
                    self.assertEqual((out["status"], out["label"], out["reason"]), ("abstain", None, reason))

    def test_abstains_on_overlength_pair(self):
        with patch.object(nli, "_infer", return_value=None):
            self.assertEqual(nli.check_pair("Слова", "Ещё слова")["reason"], "pair_exceeds_token_window")

    @unittest.skipUnless(os.environ.get("NOX_TEST_MICRO_NLI_REAL") == "1", "requires explicitly installed, verified ONNX weights")
    def test_real_cpu_and_numeric_failure_case(self):
        yes = nli.check_pair("В саду растёт яблоня.", "В саду растёт дерево.")
        self.assertEqual(yes["label"], "entailment")
        no = nli.check_pair("В саду растёт яблоня.", "Вера любит музыку.")
        self.assertEqual(no["label"], "not_entailment")
        ambiguous = nli.check_pair("Вес посылки составляет 27 кг.", "Вес посылки составляет 27 г.")
        self.assertGreater(ambiguous["scores"]["entailment"], .85)
        self.assertEqual(ambiguous["status"], "abstain")
        over = nli.check_pair("Спасибо. " * 300, "Спасибо. " * 120)
        self.assertEqual(over["reason"], "pair_exceeds_token_window")


if __name__ == "__main__":
    unittest.main()
