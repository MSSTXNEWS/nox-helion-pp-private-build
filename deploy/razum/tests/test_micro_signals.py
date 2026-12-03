"""Routing boundaries and reproducible offline installation of the optional micro resources."""

import hashlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import install_micro_models
import micro_signals


class TestSignals(unittest.TestCase):
    def test_quotes_mixed_language_conditionals_and_denials(self):
        for phrase in (
            "Он сказал: «Я счастлив»",
            "Я счастлив, pero estoy triste",
            "No estoy feliz",
            "Я не зол",
            "Estoy feliz?",
            "Я бы рад",
            "Она счастлива",
            "Это герой рад, а я раздражён",
            "Если я счастлив",
            "Estoy muy bien, dijo María",
        ):
            with self.subTest(phrase=phrase):
                result = micro_signals.observe_text(phrase)
                self.assertEqual(
                    (result["status"], result["valence"]), ("abstain", None)
                )
                self.assertFalse(result["authoritative"])

    def test_other_latin_script_message_does_not_become_spanish(self):
        result = micro_signals.observe_text("I am happy.")
        self.assertEqual((result["status"], result["language"]), ("abstain", None))

    def test_offline_absent_resource_returns_no_signal(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.dict(os.environ, {"NOX_MICRO_DIR": directory}),
        ):
            result = micro_signals.observe_text("Estoy feliz.")
            self.assertEqual(result["reason"], "resource_unavailable_or_unverified")
            self.assertEqual(result["coverage"], {"self_reports": 1, "scored": 0})

    def test_corrupt_resource_never_reaches_scoring(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.dict(os.environ, {"NOX_MICRO_DIR": directory}),
        ):
            target = Path(directory) / "senticon.es.xml"
            target.write_bytes(
                b"a" * micro_signals.manifest()["es"]["files"][0]["bytes"]
            )
            self.assertEqual(
                micro_signals.observe_text("Estoy feliz.")["reason"],
                "resource_unavailable_or_unverified",
            )

    def test_failed_install_preserves_old_file_successful_replay_is_offline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            item = {
                "name": "weights",
                "bytes": 3,
                "sha256": hashlib.sha256(b"abc").hexdigest(),
                "url": "https://example.invalid/model",
            }
            (root / "weights").write_bytes(b"old")
            with patch.object(
                install_micro_models.urllib.request,
                "urlopen",
                return_value=io.BytesIO(b"abcx"),
            ):
                with self.assertRaises(ValueError):
                    install_micro_models.install_file(item, root)
            self.assertEqual((root / "weights").read_bytes(), b"old")
            self.assertEqual(list(root.iterdir()), [root / "weights"])
            with patch.object(
                install_micro_models.urllib.request,
                "urlopen",
                return_value=io.BytesIO(b"abc"),
            ):
                install_micro_models.install_file(item, root)
            with patch.object(
                install_micro_models.urllib.request,
                "urlopen",
                side_effect=AssertionError("unexpected network"),
            ):
                install_micro_models.install_file(item, root)
            self.assertEqual((root / "weights").read_bytes(), b"abc")

    @unittest.skipUnless(
        os.environ.get("NOX_MICRO_DIR"),
        "install pinned RU/ES resources to exercise real data",
    )
    def test_real_lexicons_and_independent_first_person_clause(self):
        for phrase, lang, valence in [
            ("Я счастлив", "ru", "positive"),
            ("Мне грустно", "ru", "negative"),
            ("Estoy feliz.", "es", "positive"),
            ("Estoy triste.", "es", "negative"),
            ("Я счастлив, что сборка заработала", "ru", "positive"),
            ("Estoy triste, porque llueve", "es", "negative"),
        ]:
            with self.subTest(phrase=phrase):
                result = micro_signals.observe_text(phrase)
                self.assertEqual(
                    (result["status"], result["language"], result["valence"]),
                    ("signal", lang, valence),
                )
                self.assertEqual(
                    result["source"]["sha256"],
                    micro_signals.manifest()[lang]["files"][0]["sha256"],
                )
                self.assertEqual(result["subject"], "self_report")
                self.assertFalse(result["authoritative"])


if __name__ == "__main__":
    unittest.main()
