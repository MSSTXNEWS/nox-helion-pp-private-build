import os, sys, unittest, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import voice_eval as v
class T(unittest.TestCase):
    def test_wer(self):
        self.assertEqual(v.wer("раз два три", "раз два три"), 0); self.assertAlmostEqual(v.wer("раз два три", "раз три"), 1 / 3); self.assertEqual(v.wer("", ""), 0); self.assertGreater(v.cer("привет", "привем"), 0)
    def test_separate(self):
        r = v.voice_compare([("a b", "a b"), ("a b", "a")], [dict(text="x" * 20, dur_s=2, nonzero=True), dict(text="y", dur_s=0, nonzero=False)])
        self.assertEqual(r["asr"]["wer_mean"], .25); self.assertEqual(r["tts"]["silent"], [1]); self.assertIsNone(r["merged_score"]); self.assertEqual(r["tts"]["quality"]["status"], "HOLD")
    def test_role(self):
        self.assertTrue(v.role_contract("r", ["q"], ["a"], "rules", "rules")["ok"]); m = v.role_contract("r", ["q"], ["a"], "weights", "prompt"); self.assertFalse(m["ok"]); self.assertIn("фактически prompt", m["mislabel"]); self.assertEqual(v.role_contract("r", [], ["a"], "rules", "rules")["missing"], ["inputs"])
    def test_barge(self):
        play = "Сейчас я расскажу про погоду на завтра и вообще"; self.assertTrue(v.barge_in("Стоп, исправь число", "ru", play)["interrupt"]); self.assertTrue(v.barge_in("Espera, cambia la fecha", "es", play)["interrupt"])
        self.assertEqual(v.barge_in("расскажу про погоду на завтра", "ru", play)["kind"], "echo"); self.assertFalse(v.barge_in("расскажу про погоду на завтра", "ru", play)["interrupt"]); self.assertFalse(v.barge_in("угу", "ru", play)["interrupt"])
if __name__ == "__main__": unittest.main()
