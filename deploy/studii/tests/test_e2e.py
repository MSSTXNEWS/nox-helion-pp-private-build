import json, os, sys, tempfile, threading, unittest, struct, http.server, socket
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = ROOT
import common, cascade, studio, voice, train_infra, probe_gen
ROOT = common.ROOT
def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
class FakeComfy(http.server.BaseHTTPRequestHandler):
    log = []
    def log_message(self, *a): pass
    def _j(self, o): b = json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/history/"): self._j({"p1": {"outputs": {"9": {"images": [{"filename": "a.png"}] * 3}}}})
        else: self._j({"ok": 1})
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); body = json.loads(self.rfile.read(n) or b"{}"); FakeComfy.log.append((self.path, body, cascade.gpu_busy()))
        self._j({"prompt_id": "p1"} if self.path == "/prompt" else {})
def mk(rel, size=10):
    p = ROOT + "/" + rel; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b"x" * size); return p
class E2E(unittest.TestCase):
    def test_1_photo_e2e(self):
        self.assertIn("нет flux", studio.photo("кот")["reason"])
        mk("models/flux/flux1-dev-fp8-unet.safetensors"); r = studio.photo("кот")
        self.assertEqual(r["status"], "HOLD"); self.assertIn("спутников", r["reason"])
        mk("models/flux/t5xxl_fp8.safetensors"); mk("models/flux/clip_l.safetensors"); mk("models/flux/ae.safetensors")
        p = free_port(); os.environ["NOX_PORT_COMFY"] = str(p)
        self.assertIn("поднять ComfyUI", studio.photo("кот")["reason"]); self.assertFalse(cascade.gpu_busy())   # нет бинаря -> честный HOLD
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", p), FakeComfy); threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            out = studio.photo("рыжий кот на крыше", 512, 512, seed=7)
            self.assertEqual(len(out["9"]["images"]), 3)
            prompts = [x for x in FakeComfy.log if x[0] == "/prompt"]; wf = prompts[0][1]["prompt"]
            self.assertEqual(wf["1"]["class_type"], "UNETLoader"); self.assertEqual(wf["1"]["inputs"]["unet_name"], "flux1-dev-fp8-unet.safetensors")
            self.assertEqual(wf["2"]["inputs"]["text"], "рыжий кот на крыше"); self.assertEqual(wf["5"]["inputs"]["width"], 512); self.assertEqual(wf["6"]["inputs"]["seed"], 7)
            self.assertTrue(prompts[0][2])                                  # генерация шла под арендой GPU
            self.assertTrue(any(x[0] == "/free" for x in FakeComfy.log))    # выгрузка после
            self.assertFalse(cascade.gpu_busy())                            # аренда снята
            self.assertEqual(studio.photo("порно с ребёнком")["guard"], "минор")
            self.assertEqual(studio.photo_status()["workflow"], "photo")
        finally: srv.shutdown(); os.environ.pop("NOX_PORT_COMFY")
    def test_2_gigaam_priority(self):
        class M:
            def transcribe(self, path): return "привет нокс"
        os.makedirs(ROOT + "/models/big/ai-sage/GigaAM-v3", exist_ok=True); self.assertEqual(voice.gigaam_dir(), ROOT + "/models/big/ai-sage/GigaAM-v3")
        voice._GIGA.update(m=M(), tried=True)
        try:
            self.assertEqual(voice.stt(b"\0" * 3200, "ru"), "привет нокс")                  # ru -> GigaAM, whisper не нужен
            old = common.ask; common.ask = lambda *a, **k: "Слушаю."; voice.ask = common.ask
            try: r = voice.respond(b"\0" * 3200)
            finally: voice.ask = old; common.ask = old
            self.assertEqual((r["status"], r["text"], r["reply"]), ("OK", "привет нокс", "Слушаю."))
            # full-duplex: речь -> utterance -> respond -> speaking -> barge-in
            fr = lambda a: struct.pack("<%dh" % voice.FRAME, *([a, -a] * (voice.FRAME // 2)))
            d = voice.Duplex(voice.EnergyVAD(floor=100)); ev = []
            for _ in range(10): ev += d.feed(fr(30))
            for _ in range(8): ev += d.feed(fr(5000))
            for _ in range(16): ev += d.feed(fr(30))
            utt = [e[1] for e in ev if e[0] == "utterance"]; self.assertEqual(len(utt), 1); self.assertEqual(voice.stt(utt[0]), "привет нокс")
            d.thinking_done(); ev = []
            for _ in range(5): ev += d.feed(fr(5000))
            self.assertEqual([e[0] for e in ev], ["barge_in"])
        finally: voice._GIGA.update(m=None, tried=False)
        self.assertEqual(voice.tts("дипфейк реального политика")["status"], "HOLD")
    def test_3_gigaam_missing_falls_to_whisper(self):
        voice._GIGA.update(m=None, tried=True)
        os.environ["NOX_PORT_WHISPER"] = "1"
        try: self.assertEqual(voice.respond(b"\0" * 3200)["status"], "HOLD")
        finally: voice._GIGA.update(tried=False); os.environ.pop("NOX_PORT_WHISPER")
    def test_4_train_pipeline(self):
        self.assertEqual(train_infra.run_night()["status"], "GATED"); self.assertEqual(train_infra.run_pipeline()["status"], "GATED"); self.assertEqual(train_infra.dpo_run()["status"], "GATED")
        self.assertFalse(os.path.exists(common.STATE + "/TRAIN_OK"))
        # данные
        os.makedirs(common.STATE + "/studii_traces", exist_ok=True)
        with open(common.STATE + "/studii_traces/voice.jsonl", "w") as f:
            for i in range(5): f.write(json.dumps(dict(user="q%d" % i, reply="a%d" % i)) + "\n")
        with open(common.STATE + "/feedback.jsonl", "w") as f:
            for r in [("q", "хорошо", "👍"), ("q", "плохо", "👎"), ("z", "x", "up")]: f.write(json.dumps(dict(prompt=r[0], reply=r[1], vote=r[2])) + "\n")
        self.assertEqual(train_infra.dpo_prepare()["pairs"], 1)
        # конвейер в ОТДЕЛЬНОМ временном state (реальный TRAIN_OK не создаётся)
        tmp = tempfile.mkdtemp(); old = common.STATE; common.STATE = tmp + "/state"
        try:
            os.makedirs(common.STATE + "/studii_traces"); os.makedirs(common.STATE + "/train")
            open(common.STATE + "/studii_traces/v.jsonl", "w").write("".join(json.dumps(dict(user="q%d" % i, reply="a%d" % i)) + "\n" for i in range(6)))
            teacher = ROOT + "/models/big/teacher-x"; os.makedirs(teacher, exist_ok=True); open(teacher + "/w.bin", "wb").write(b"1234")
            json.dump([dict(name="teacher-x", path=teacher, repo="org/teacher-x")], open(common.STATE + "/train/teachers.json", "w"))
            self.assertEqual(train_infra.run_pipeline(1)["status"], "GATED")
            open(common.STATE + "/TRAIN_OK", "w").close()
            self.assertEqual(train_infra.run_pipeline(1)["status"], "HOLD")                      # нет исполнителя LoRA
            os.environ["NOX_LORA_CMD"] = "echo ad > {out}/adapter.safetensors"
            os.environ["NOX_EVAL_CMD"] = 'echo \'{"soul":0.95,"core":0.80}\' > {out}/eval.json'
            r = train_infra.run_pipeline(1); self.assertEqual(r["status"], "REJECTED"); self.assertTrue(os.path.exists(teacher))   # ядро<0.85 -> учитель цел
            os.environ["NOX_EVAL_CMD"] = 'echo \'{"soul":0.92,"core":0.88}\' > {out}/eval.json'
            r = train_infra.run_pipeline(1); self.assertEqual(r["status"], "DONE")
            self.assertFalse(os.path.exists(teacher)); self.assertTrue(os.path.exists(common.STATE + "/train/teacher_manifests/teacher-x.manifest.json"))
            self.assertEqual(train_infra.ledger_verify(), dict(ok=True, n=1))
            open(common.STATE + "/feedback.jsonl", "w").write(json.dumps(dict(prompt="q", reply="a", vote="👍")) + "\n" + json.dumps(dict(prompt="q", reply="b", vote="👎")) + "\n")
            os.environ["NOX_DPO_CMD"] = "echo d > {out}/adapter.safetensors"
            self.assertEqual(train_infra.dpo_run(1)["status"], "DONE")
            tmp_state_ok = os.path.exists(common.STATE + "/TRAIN_OK")
        finally:
            common.STATE = old
            for k in ("NOX_LORA_CMD", "NOX_EVAL_CMD", "NOX_DPO_CMD"): os.environ.pop(k, None)
        self.assertTrue(tmp_state_ok); self.assertFalse(os.path.exists(old + "/TRAIN_OK"))
    def test_5_retire_outside_models(self):
        self.assertEqual(train_infra.retire_teacher(dict(name="x", path="/etc"), "sha")["status"], "HOLD")
    def test_6_probe(self):
        p = probe_gen.probe(); self.assertIn("flux", p); self.assertIn("gigaam", p); self.assertIn("piper_ru", p)
        r = train_infra.readiness(); self.assertFalse(r["ready_to_run"]); self.assertIn("state/TRAIN_OK (владелец)", r["pending"])
if __name__ == "__main__": unittest.main()
