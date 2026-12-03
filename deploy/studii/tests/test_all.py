import os, sys, tempfile, unittest, struct, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import cascade, legal_ingest, studio_photo_test, common, voice, legal, sensorium, train_infra, models53, studio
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
    def test_models_priority(self):
        pr = models53.priority(only_missing=False); self.assertEqual(len(pr), len(models53.load()))
        self.assertLess(pr.index("qwen3-embed-0.6b"), pr.index("body")); self.assertLess(pr.index("draft-0.5b"), pr.index("qwq-32b"))
        self.assertIsInstance(models53.missing(), list)
    def test_ingest_and_checklist(self):
        r = legal_ingest.ingest(corpus=common.STATE + "/lc2")
        self.assertEqual(r["status"], "HOLD"); self.assertIn("hold", r["ru"])   # сид пуст: честный HOLD
        import tempfile; sd = tempfile.mkdtemp(); os.makedirs(sd + "/es")
        open(sd + "/es/x.txt", "w").write("# source: тест BOE\n\nArtículo 7. Texto largo de prueba sobre el derecho de asilo y su procedimiento.")
        old = legal.CORPUS; legal.CORPUS = common.STATE + "/lc3"
        try:
            self.assertEqual(legal_ingest.ingest(sd, corpus=legal.CORPUS)["status"], "OK")
            h = legal.Corpus("es").search("asilo procedimiento")[0]; self.assertEqual(h["source"], "тест BOE")
        finally: legal.CORPUS = old
        sd2 = common.STATE + "/seed_stub"; os.makedirs(sd2 + "/ru"); os.makedirs(sd2 + "/es")
        open(sd2 + "/ru/x.md", "w", encoding="utf-8").write("# source: t\n\n[НУЖЕН ОФИЦИАЛЬНЫЙ ТЕКСТ] норма про постройку, текст не получен, вставить дословно.\n")
        old = legal.CORPUS; legal.CORPUS = common.STATE + "/lc4"
        try:
            r = legal_ingest.ingest(sd2, corpus=legal.CORPUS); self.assertEqual(r["stubs"], ["ru/x.md"]); self.assertEqual(legal.Corpus("ru").N, 0)
            self.assertEqual(legal.guard("ст. 222", legal.Corpus("ru"))["status"], "HOLD")
        finally: legal.CORPUS = old
        md = open(os.path.join(os.path.dirname(__file__), "..", "legal_corpus_seed", "asylum_checklist.md"), encoding="utf-8").read()
        self.assertEqual(len([l for l in md.splitlines() if l[:2] in ("1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.")]), len(legal.ASYLUM_CHECKLIST))
    def test_pad_persona(self):
        pad = dict(p=0.0, a=0.0, d=0.0)
        for _ in range(50): pad = sensorium.pad_step(pad, "anger")
        self.assertLessEqual(pad["a"], sensorium.PAD_CEIL["a"][1]); self.assertEqual(sensorium.pad_mood(dict(p=-.6, a=.5, d=0)), "tense")
        ex = json.load(open(os.path.join(os.path.dirname(__file__), "..", "persona.json.example"), encoding="utf-8"))
        self.assertEqual(set(sensorium.hexaco(ex)), set(sensorium.HEXACO_KEYS))
    def test_cascade(self):
        self.assertEqual(cascade.check("draw")["status"], "HOLD"); self.assertEqual(cascade.check("zzz")["status"], "HOLD")
        r = cascade.registry(); self.assertEqual(len(r["models"]), len(models53.load())); self.assertTrue(os.path.exists(cascade.REG))
        cascade.GEN["t"] = ("t", None, ["*.nonexistent"]); self.assertEqual(cascade.acquire("t")["status"], "HOLD")
        os.makedirs(common.STATE, exist_ok=True); open(common.ROOT + "/models_x.onnx", "w").close(); cascade.GEN["t"] = ("t", None, ["models_x.onnx"])
        with cascade.gpu("t") as g: self.assertEqual(g["status"], "OK"); self.assertEqual(g["evict"], "lease_only"); self.assertTrue(cascade.gpu_busy())
        self.assertFalse(cascade.gpu_busy())
    def test_dl_daemon_order(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
        os.environ["NOX_ROOT"] = common.ROOT
        import importlib.util; sp = importlib.util.spec_from_file_location("dl", os.path.join(os.path.dirname(__file__), "..", "..", "dl_daemon.py"))
        src = open(sp.origin, encoding="utf-8").read(); self.assertIn("def plan", src)
        ns = {}; exec(compile(src.split("def free()")[0].replace("os.chdir(R);", ""), "dl", "exec"), ns)
        m = models53.load(); got = [e["name"] for e in ns["plan"](m)]; self.assertEqual(got, models53.priority(only_missing=True))
        self.assertLess(got.index("draft-0.5b"), got.index("qwq-32b"))
    def test_photo_hold(self):
        os.environ["NOX_PORT_COMFY"] = "1"; self.assertEqual(studio_photo_test.main()["status"], "HOLD")
    def test_photo_template(self):
        s = open(os.path.join(os.path.dirname(__file__), "..", "comfy_workflows", "photo.json"), encoding="utf-8").read()
        for k, v in dict(PROMPT="x", SEED=1, W=512, H=512).items(): s = s.replace("{{%s}}" % k, str(v))
        wf = json.loads(s); self.assertEqual(wf["5"]["inputs"]["batch_size"], 3); self.assertIn("ImageScaleBy", [n["class_type"] for n in wf.values()])
if __name__ == "__main__": unittest.main()
