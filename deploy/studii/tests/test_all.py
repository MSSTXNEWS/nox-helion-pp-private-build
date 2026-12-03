import os, sys, tempfile, unittest, struct, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import common, voice, legal, sensorium, train_infra, models53, studio
def fr(a): return struct.pack("<%dh" % voice.FRAME, *([a, -a] * (voice.FRAME // 2)))
class T(unittest.TestCase):
    def test_duplex_bargein(self):
        d = voice.Duplex(voice.EnergyVAD(floor=100)); ev = []
        for _ in range(10): ev += d.feed(fr(30))
        for _ in range(8): ev += d.feed(fr(5000))
        for _ in range(16): ev += d.feed(fr(30))
        self.assertIn("utterance", [e[0] for e in ev]); self.assertEqual(d.state, "thinking")
        d.thinking_done(); ev = []
        for _ in range(5): ev += d.feed(fr(5000))
        self.assertEqual([e[0] for e in ev], ["barge_in"]); self.assertEqual(d.state, "listening")
    def test_hold(self):
        self.assertEqual(voice.respond(b"\0" * 3200)["status"], "HOLD")
        self.assertEqual(studio.photo("x")["status"], "HOLD"); self.assertEqual(studio.write("x")["status"], "HOLD")
    def test_legal_guard(self):
        d = common.STATE + "/legal_corpus/es"; os.makedirs(d)
        open(d + "/a.txt", "w").write("Artículo 18. Derecho de asilo para quienes sufran persecución por motivos políticos en su país.\n\nOtro párrafo largo sobre procedimiento administrativo y plazos de resolución.")
        c = legal.Corpus("es"); g = legal.guard("Согласно art. 18 и art. 99 заявитель", c)
        self.assertEqual(g["unverified"], ["art. 99"]); self.assertIn("НЕ ПОДТВЕРЖДЕНО", g["text"])
        self.assertTrue(c.search("asilo persecución")); self.assertEqual(legal.guard("ст. 5", legal.Corpus("ru"))["status"], "HOLD")
        r = legal.asylum_check("Родился в X, въехал в 2024. Преследовали за политические взгляды, угрозы. Документы и справки есть.", c)
        self.assertTrue(r["gaps"]); self.assertIn("адвокат", r["disclaimer"])
    def test_sensorium(self):
        p = sensorium.update(dict(sensorium.DEF), sensorium.emotion("мне плохо, всё бесит"), now=1000)
        self.assertEqual(p["mood"], "negative"); self.assertEqual(sensorium.initiative(p, now=1000 + 7200 + 0) is not None, True)
    def test_train_gate(self):
        self.assertEqual(train_infra.run_night()["status"], "GATED"); self.assertFalse(os.path.exists(common.STATE + "/TRAIN_OK"))
        common.trace("t", {"a": 1}); self.assertGreaterEqual(train_infra.collect()["files"], 1)
    def test_models(self): self.assertIsInstance(models53.status(), list)
if __name__ == "__main__": unittest.main()
