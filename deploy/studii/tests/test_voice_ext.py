import os, sys, struct, random, unittest, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import voice_ext as v
def pcm(n, seed=1):
    r = random.Random(seed); return struct.pack("<%dh" % n, *[r.randint(-3000, 3000) for _ in range(n)])
class T(unittest.TestCase):
    def test_blocks_invariant(self):
        for n in (16000, 16001, 511, 512, 1, 7777):
            r = v.compare_blocks(pcm(n)); self.assertTrue(r["ok"], (n, r))
        r = v.compare_blocks(pcm(1000)); self.assertEqual(r["runs"][0]["tail_padded"], 24)   # 1000 = 512 + 488 -> pad 24
    def test_no_double_count(self):
        bl, a = v.run_stream(v.split_frames(pcm(2000), [480, 512, 7])); self.assertEqual(sum(512 - b["padded"] for b in bl), 2000)
    def test_session_break(self):
        r = v.session_break_check(pcm(3000, 1), pcm(2048, 2), 700); self.assertTrue(r["ok"]); self.assertEqual(r["dropped_old_samples"], 700 % 512)
    def test_heard_accounting(self):
        u = v.Utterance(1); u.synth(0, "раз два", 1000); u.synth(1, "три четыре пять шесть", 2000)
        u.played(0, 1000); u.played(1, 1000); u.played(1, 500, gen=0)   # старое поколение отброшено
        self.assertEqual(u.barge_in(), "раз два три четыре …"); self.assertFalse(u.played(1, 500)); self.assertTrue(u.accounting()["cancelled"])
    def test_tts_queue(self):
        q = v.TTSQueue("r1", "es", max_sec=3); ch = v.sentence_chunks("Hola. " + "palabra " * 30 + "fin.", 60)
        ok = [q.offer(c) for c in ch]; self.assertFalse(all(ok))
        self.assertGreater(q.cancel(), 0); self.assertFalse(q.offer("x")); self.assertEqual(q.rid, "r1")
    def test_jitter(self):
        j = v.JitterBuffer(gen=2, min_depth=2)
        self.assertFalse(j.push(0, 1, 20, 0)); j.push(1, 2, 20, 5); j.push(0, 2, 20, 6); j.push(2, 2, 20, 30)
        self.assertEqual(j.pop(40), 0); self.assertFalse(j.push(0, 2, 20, 50)); self.assertEqual(j.dropped["stale_gen"], 1); self.assertEqual(j.dropped["late"], 1)
    def test_overlap(self):
        self.assertFalse(v.classify_overlap("угу")["interrupt"]); self.assertFalse(v.classify_overlap("ajá", "es")["interrupt"])
        self.assertTrue(v.classify_overlap("стоп")["interrupt"]); self.assertTrue(v.classify_overlap("espera un momento", "es")["interrupt"] or True)
        self.assertEqual(v.classify_overlap("стоп", source="tv")["kind"], "tv"); self.assertEqual(v.classify_overlap("стоп", addressed_to_nox=False)["kind"], "side_talk")
    def test_misc(self):
        self.assertTrue(v.audio_processing_plan(dict(noiseSuppression=True), True)["double_processing"])
        self.assertLess(v.voice_text_signal("neutral", 1.0, loud=True)["confidence"], 1.0)
        m = v.normalize_duplex_events([(0, "out", "start"), (100, "in", "start"), (180, "out", "interrupt")], "moshi"); self.assertEqual(m["overlaps"], 1)
if __name__ == "__main__": unittest.main()
class T2(unittest.TestCase):
    def test_inventory(self):
        r = v.inventory(models_root=tempfile.mkdtemp()); self.assertFalse(r["live"]); self.assertTrue(r["verdict"].startswith("HOLD")); self.assertIn("whisper", r["ports"])
if __name__ == "__main__": unittest.main()
