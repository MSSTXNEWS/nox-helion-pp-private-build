import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import micro_neural as model
from micro_weights import verify_pinned


class SentimentTests(unittest.TestCase):
    def test_ambiguous_and_non_ru_inputs_are_rejected_before_loading(self):
        with patch.object(model, "_scores") as scores:
            for text in ("Я не рад.", "Он говорит: я очень рад!", "«Я очень рад!»", "Я рад?", "Estoy contento", None):
                with self.subTest(text=text):
                    self.assertIsNone(model.observe_sentiment(text))
            scores.assert_not_called()

    def test_signal_scope_and_no_publication_of_weak_scores(self):
        with patch.object(model, "_scores", return_value={"positive": .90, "negative": .75, "neutral": .1}):
            self.assertIsNone(model.observe_sentiment("Я рад."))
        with patch.object(model, "_scores", return_value={"positive": .94, "negative": .11, "neutral": .35}):
            signal = model.observe_sentiment("Я рад.")
            self.assertEqual((signal["target"], signal["scale"]), ("text", "uncalibrated_sigmoid"))
        with patch.object(model, "_scores", side_effect=OSError):
            self.assertIsNone(model.observe_sentiment("Я рад."))

    def test_verify_detects_same_size_change(self):
        import hashlib
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "test.bin"
            path.write_bytes(b"original")
            size_digest = (8, hashlib.sha256(b"original").hexdigest())
            verify_pinned(path, path.name, size_digest)
            path.write_bytes(b"ORIGINAL")
            with self.assertRaises(ValueError):
                verify_pinned(path, path.name, size_digest)

    @unittest.skipUnless(os.environ.get("NOX_TEST_MICRO_RU_REAL") == "1", "requires explicitly installed, verified ONNX weights")
    def test_real_pinned_session(self):
        self.assertEqual(model.observe_sentiment("Я очень рад, всё прекрасно!")["label"], "positive")
        self.assertEqual(model.observe_sentiment("Я ужасно расстроен, это кошмар.")["label"], "negative")
        self.assertIsNone(model.observe_sentiment("Мне и радостно, и грустно."))
        self.assertIsNone(model.observe_sentiment("Я не рад."))


if __name__ == "__main__":
    unittest.main()
