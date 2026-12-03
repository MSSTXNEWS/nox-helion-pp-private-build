import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import svod


class ClaimTests(unittest.TestCase):
    def test_material_differences_survive_both_similarity_modes(self):
        cases = [
            ("По сверке в системе обнаружено всего 27 записей.", "По сверке в системе обнаружено всего 99 записей."),
            ("Температура в конце замера составила −27 градусов.", "Температура в конце замера составила 27 градусов."),
            ("Измеренная масса этого груза составляет 27 кг.", "Измеренная масса этого груза составляет 27 г."),
            ("Эти данные прошли проверку в системе.", "Эти данные не прошли проверку в системе."),
            ("El informe aparece aprobado en el sistema.", "El informe no aparece aprobado en el sistema."),
            ("The updated report was verified by the service.", "The updated report wasn't verified by the service."),
        ]
        for left, right in cases:
            for embedding in (None, ([[1.0], [1.0]], "fixture")):
                with self.subTest(left=left, embedding=bool(embedding)), patch.object(svod, "_embed", return_value=embedding):
                    self.assertEqual(svod.stage_dedup([left, right])[0], [0, 1])

    def test_ordinary_duplicates_still_collapse(self):
        with patch.object(svod, "_embed", return_value=None):
            self.assertEqual(svod.stage_dedup(["The report is ready", "The report is ready!"])[0], [0])
            self.assertEqual(svod.stage_dedup(["Нет 27 заявок.", "Нет 27 заявок."])[0], [0])

    def test_source_aliases_are_ranked_once_and_all_reported(self):
        a = "По сверке в системе обнаружено всего 27 записей."
        b = "По сверке в системе обнаружено всего 99 записей."
        with patch.object(svod, "stage_rank", return_value=([1, 1], "fixture")) as rank, \
             patch.object(svod, "stage_nli", return_value=([1, 1], "fixture")) as nli, \
             patch.object(svod, "_embed", return_value=None), \
             patch.object(svod, "stage_fuse", return_value=(None, "fixture")) as fuse, \
             patch.object(svod, "ask", return_value="fixture"), patch.object(svod, "trace"):
            result = svod.svod("Сколько?", {"original": a, "copy": a, "alternative": b})
        rank.assert_called_once_with("Сколько?", [a, b])
        nli.assert_called_once_with([a, b])
        fuse.assert_called_once_with("Сколько?", [a, b])
        self.assertEqual([r["src"] for r in result["ranking"]], ["original", "copy", "alternative"])
        self.assertEqual([r["contra"] for r in result["ranking"]], [1, 1, 1])

    def test_nli_flag_keeps_conflict_even_if_embeddings_match(self):
        claims = ["Краны в корпусе открыты.", "Краны в корпусе закрыты."]
        with patch.object(svod, "stage_rank", return_value=([1, 1], "fixture")), \
             patch.object(svod, "stage_nli", return_value=([1, 0], "fixture")), \
             patch.object(svod, "_embed", return_value=([[1.0], [1.0]], "fixture")), \
             patch.object(svod, "stage_fuse", return_value=(None, "fixture")) as fuse, \
             patch.object(svod, "ask", return_value="fixture"), patch.object(svod, "trace"):
            svod.svod("Состояние?", dict(zip(["a", "b"], claims)))
        self.assertCountEqual(fuse.call_args.args[1], claims)

    def test_fifth_opinion_reaches_body_and_degraded_result(self):
        texts = [f"Вариант {name}: проверка дала значение 27." for name in "ABCD"]
        texts.append("Проверка дала значение 99.")
        with patch.object(svod, "stage_rank", return_value=([5, 4, 3, 2, 1], "fixture")), \
             patch.object(svod, "stage_nli", return_value=([0] * 5, "HOLD:no-nli-role")), \
             patch.object(svod, "_embed", return_value=([[1.0]] * 5, "fixture")), \
             patch.object(svod, "stage_fuse", return_value=(None, "fixture")) as fuse, \
             patch.object(svod, "ask", return_value=None) as body, patch.object(svod, "trace"):
            result = svod.svod("Сколько?", dict(enumerate(texts)))
        self.assertEqual(len(fuse.call_args.args[1]), 4)
        for text in texts:
            self.assertIn(text, body.call_args.args[1][-1]["content"])
            self.assertNotIn(text, result["final"])
        self.assertIn("подтвердить", result["final"])
        self.assertEqual(result["stages"]["final"], "HOLD:body-down->unresolved")
