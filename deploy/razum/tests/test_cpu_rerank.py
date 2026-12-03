"""Offline CPU ranker interface tests; the full model is an explicit local installation."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cpu_rerank


class RerankTest(unittest.TestCase):
    def test_empty_and_invalid_input_have_no_model_side_effects(self):
        with patch.object(
            cpu_rerank, "_session", side_effect=AssertionError("unnecessary load")
        ):
            self.assertEqual(cpu_rerank.rerank("вопрос", [])["ranking"], [])
            bad = [{"id": "a", "text": "a"}, {"id": "a", "text": "b"}]
            self.assertEqual(
                cpu_rerank.rerank("вопрос", bad)["status"], "invalid_input"
            )
            self.assertEqual(cpu_rerank.rerank("", bad)["status"], "invalid_input")

    def test_missing_files_return_no_partial_or_invented_results(self):
        with (
            tempfile.TemporaryDirectory() as path,
            patch.dict(os.environ, {"NOX_CPU_RERANK_DIR": path}),
        ):
            out = cpu_rerank.rerank(
                "Что случилось?", [{"id": "project:1", "text": "Подробная запись"}]
            )
            self.assertEqual(out["status"], "unavailable")
            self.assertEqual(out["ranking"], [])

    @unittest.skipUnless(
        os.getenv("NOX_CPU_RERANK_DIR"), "optional pinned CPU model not configured"
    )
    def test_real_subject_reordering_and_length_gate(self):
        try:
            import onnxruntime  # noqa: F401
            import tokenizers  # noqa: F401
        except ImportError:
            self.skipTest("optional ONNX CPU/tokenizer runtime unavailable")
        candidates = [
            {"id": "schedule", "text": "La reunión con Marina es el martes."},
            {
                "id": "cache",
                "text": "Cada archivo en caché se revisa con una suma criptográfica.",
            },
        ]
        res = cpu_rerank.rerank("¿Qué día es la reunión?", candidates)
        self.assertEqual(res["status"], "ready")
        self.assertEqual([r["id"] for r in res["ranking"]], ["schedule", "cache"])
        res = cpu_rerank.rerank(
            "¿Qué día?", [{"id": "long", "text": "uno dos tres " * 400}]
        )
        self.assertEqual(res["status"], "over_budget")
        self.assertEqual(res["ranking"], [])


if __name__ == "__main__":
    unittest.main()
