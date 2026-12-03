import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import legal
import models53


class LegalStatusTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        (base / "es").mkdir()
        (base / "es" / "fixture.txt").write_text(
            "Artículo 18. This synthetic fixture also cites artículo 99.1 for exact matching.",
            encoding="utf-8",
        )
        with patch.object(legal, "CORPUS", str(base)):
            self.corpus = legal.Corpus("es")
            self.empty = legal.Corpus("ru")

    def test_unknown_number_is_flagged(self):
        result = legal.guard("art.18 и art.99", self.corpus)
        self.assertEqual(result["status"], "FLAGGED")
        self.assertEqual(result["unverified"], ["art.99"])
        self.assertIn("art.99 [НЕ ПОДТВЕРЖДЕНО КОРПУСОМ]", result["text"])

    def test_exact_number_and_empty_corpus(self):
        text = "art.18 и art.99.1"
        self.assertEqual(legal.guard(text, self.corpus), dict(status="OK", text=text, unverified=[]))
        self.assertEqual(legal.guard(text, self.empty)["status"], "HOLD")


class WeightsStatusTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.entry = dict(name="fixture", path=str(self.path), stream_ok=True, role="test")

    def check_state(self, expected):
        detected = expected == "DETECTED_UNVERIFIED"
        with patch.object(models53, "load", return_value=[self.entry]):
            row, = models53.status()
            self.assertEqual(row["name"], "fixture")
            self.assertTrue(row["stream_ok"])
            self.assertEqual(row["role"], "test")
            self.assertEqual(row["weight_state"], expected)
            self.assertIs(row["on_disk"], detected)
            self.assertIs(models53.present(self.entry), detected)
            self.assertEqual(models53.missing(True), [] if detected else ["fixture"])
            self.assertFalse(row["verified"])
            self.assertFalse(row["ready"])

    def test_empty_and_unverified_single_file(self):
        self.check_state("MISSING")
        weight = self.path / "fixture.gguf"
        weight.touch()
        self.check_state("INCOMPLETE")
        weight.write_bytes(b"stub")
        self.check_state("DETECTED_UNVERIFIED")

    def test_incomplete_and_unverified_shard_sets(self):
        first = self.path / "model-00001-of-00002.safetensors"
        second = self.path / "model-00002-of-00002.safetensors"
        first.write_bytes(b"stub")
        self.check_state("INCOMPLETE")
        second.touch()
        self.check_state("INCOMPLETE")
        second.write_bytes(b"stub")
        self.check_state("DETECTED_UNVERIFIED")

    def test_manifest_required_files(self):
        index = self.path / "model.safetensors.index.json"
        index.write_text(json.dumps({"weight_map": {"tensor.a": "a.safetensors", "tensor.b": "b.safetensors"}}))
        self.check_state("INCOMPLETE")
        (self.path / "a.safetensors").write_bytes(b"a")
        self.check_state("INCOMPLETE")
        (self.path / "b.safetensors").write_bytes(b"b")
        self.check_state("DETECTED_UNVERIFIED")
        index.write_text("bad index")
        self.check_state("INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
