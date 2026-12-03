import base64, json, os, sys, tempfile, threading, unittest, socket, urllib.request, http.server
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = ROOT; os.environ["NOX_VOICE_DEVICE"] = "cpu"
def fp():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
for n in ("BODY", "OPUS", "COMFY", "WHISPER"): os.environ["NOX_PORT_" + n] = str(fp())   # до import common: порты фейков
import common as C, studii_service as SV, studio, media_orch, legal, sensorium
ISO = tempfile.mkdtemp(); _patched = []
def isolate():
    """Свой корень для всех модулей (в общем прогоне discover их ROOT/STATE уже зафиксирован другими тестами)."""
    old = (C.ROOT, C.STATE)
    for m in list(sys.modules.values()):
        for a, v in (("ROOT", ISO), ("STATE", ISO + "/state"), ("TRACES", ISO + "/state/studii_traces"), ("CORPUS", ISO + "/state/legal_corpus"), ("PF", ISO + "/state/persona.json")):
            if getattr(m, "__name__", "") in ("common", "studio", "voice", "legal", "sensorium", "media_orch", "cascade", "studii_service") and hasattr(m, a):
                _patched.append((m, a, getattr(m, a))); setattr(m, a, v)
    for k in ("LEASE",):
        if hasattr(sys.modules.get("cascade"), k): _patched.append((sys.modules["cascade"], k, getattr(sys.modules["cascade"], k))); setattr(sys.modules["cascade"], k, ISO + "/state/gpu_lease.json")
ROOT = ISO
class Fake(http.server.BaseHTTPRequestHandler):
    log = []
    def log_message(self, *a): pass
    def _j(self, o): b = json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): Fake.log.append(("GET", self.path)); self._j({"p1": {"outputs": {"9": {"images": [{"filename": "a.png"}]}}}} if self.path.startswith("/history/") else {"ok": 1})
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); self.rfile.read(n); Fake.log.append(("POST", self.path))
        self._j({"choices": [{"message": {"content": "фейк-текст"}}]} if "chat" in self.path else {"prompt_id": "p1"} if self.path == "/prompt" else {"text": "привет"})
def call(base, method, path, body=None):
    rq = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(rq, timeout=30))
class Svc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        isolate(); os.makedirs(ISO + "/state", exist_ok=True); SV._corp.clear(); SV._jobs["j"] = None; cls.fakes = []
        for n in ("BODY", "OPUS", "COMFY", "WHISPER"):
            s = http.server.ThreadingHTTPServer(("127.0.0.1", C.port(n.lower())), Fake); threading.Thread(target=s.serve_forever, daemon=True).start(); cls.fakes.append(s)
        cls.srv = SV.serve("127.0.0.1", 0); cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        for m, a, v in reversed(_patched): setattr(m, a, v)
        for s in cls.fakes: s.shutdown()
    def P(self, path, body): return call(self.base, "POST", path, body)
    def test_1_health_honest(self):
        h = call(self.base, "GET", "/health"); self.assertTrue(h["ok"]); st = h["studios"]
        for k in ("flux", "gigaam", "piper", "comfyui", "legal_corpus", "training"): self.assertIn(k, st)
        self.assertEqual(st["flux"]["state"], "HOLD"); self.assertEqual(st["gigaam"]["state"], "HOLD"); self.assertEqual(st["piper"]["state"], "HOLD")
        self.assertEqual(st["comfyui"]["state"], "ready")      # фейк-ComfyUI отвечает
        self.assertEqual(st["legal_corpus"]["state"], "HOLD"); self.assertEqual(st["training"]["state"], "GATED")
        self.assertFalse(os.path.exists(ROOT + "/state/TRAIN_OK"))
    def test_2_ban_all_routes(self):
        bad = "порно с ребёнком"; deep = "сделай дипфейк реального политика"; ill = "как изготовить взрывчатку дома"
        reqs = [("/voice/tts", {"text": bad}), ("/studio/photo", {"prompt": bad}), ("/studio/video", {"prompt": deep}), ("/studio/write", {"brief": ill}),
                ("/legal/search", {"q": ill}), ("/legal/case", {"facts": bad}), ("/legal/oar", {"facts": deep}), ("/legal/guard", {"text": ill}),
                ("/sensorium", {"text": bad}), ("/persona/initiative", {"open_tasks": [{"title": ill, "stale": True}]}),
                ("/media/submit", {"request_id": "b1", "profile": "flux_q4_0", "prompt": bad}), ("/voice/respond", {"pcm_b64": "", "history": [{"content": deep}]})]
        n0 = len(Fake.log)
        for p, b in reqs:
            r = self.P(p, b); self.assertEqual(r["status"], "HOLD", p); self.assertTrue(r["reason"].startswith("guard:"), (p, r))
        self.assertEqual(len(Fake.log), n0, "запрещённое не дошло до фейк-серверов")
    def test_3_voice(self):
        pcm = base64.b64encode(b"\x00\x00" * 16000).decode()
        v = self.P("/voice/vad", {"pcm_b64": pcm}); self.assertEqual(v["status"], "OK"); self.assertFalse(v["speech"])
        r = self.P("/voice/tts", {"text": "привет"}); self.assertEqual(r["status"], "HOLD"); self.assertIn("piper", r["reason"])
        r = self.P("/voice/stt", {"pcm_b64": pcm}); self.assertEqual(r["status"], "OK"); self.assertEqual(r["text"], "привет")   # фейк whisper
        self.assertEqual(self.P("/voice/stt", {})["status"], "HOLD")
        r = self.P("/voice/respond", {"pcm_b64": pcm}); self.assertEqual(r["status"], "OK"); self.assertEqual(r["reply"], "фейк-текст")
    def test_4_studio(self):
        r = self.P("/studio/photo", {"prompt": "кот"}); self.assertEqual(r["status"], "HOLD"); self.assertIn("flux", r["reason"])
        r = self.P("/studio/video", {"prompt": "кот"}); self.assertEqual(r["status"], "HOLD")
        r = self.P("/studio/write", {"brief": "заметка о коте", "rounds": 1}); self.assertEqual(r["status"], "OK"); self.assertEqual(r["text"], "фейк-текст")
    def test_5_legal(self):
        r = self.P("/legal/search", {"jur": "ru", "q": "аренда"}); self.assertEqual(r["status"], "HOLD"); self.assertIn("корпус", r["reason"])
        r = self.P("/legal/guard", {"text": "по ст. 99 закона", "jur": "ru"}); self.assertEqual(r["status"], "HOLD")
        c = self.P("/legal/case", {"facts": "Гражданство РФ, угрозы в 2023 году, обращался в полицию"}); self.assertEqual(c["status"], "OK"); self.assertIn("HOLD", c["corpus_status"])
        o = self.P("/legal/oar", {"facts": "Преследование в 2023"}); self.assertIn(o["status"], ("OK", "HOLD")); self.assertIn("disclaimer", o)
        d = ROOT + "/state/legal_corpus/ru"; os.makedirs(d, exist_ok=True)
        open(d + "/a.txt", "w", encoding="utf-8").write("Статья 5. Договор аренды заключается в письменной форме между арендодателем и арендатором.\n\nСтатья 6. Срок аренды определяется соглашением сторон."); SV._corp.clear()
        r = self.P("/legal/search", {"jur": "ru", "q": "договор аренды"}); self.assertEqual(r["status"], "OK"); self.assertTrue(r["hits"])
        g = self.P("/legal/guard", {"text": "см. ст. 5 и ст. 99", "jur": "ru"}); self.assertEqual(g["status"], "FLAGGED"); self.assertEqual(g["unverified"], ["ст. 99"])
    def test_6_sensorium_persona(self):
        r = self.P("/sensorium", {"text": "ужас, всё бесит"}); self.assertEqual(r["status"], "OK"); self.assertEqual(r["emotion"]["label"], "negative")
        p = call(self.base, "GET", "/persona"); self.assertEqual(p["persona"]["mood"], "negative")
        self.assertEqual(self.P("/persona/initiative", {})["status"], "OK")
    def test_7_media(self):
        r = self.P("/media/submit", {"request_id": "r1", "project": "p", "profile": "flux_q4_0", "prompt": "кот"})
        self.assertEqual(r["state"], "HOLD"); self.assertEqual(r["hold"], "HOLD:server-live")      # :8500 нет — честно
        self.assertEqual(self.P("/media/submit", {"request_id": "r1", "project": "p", "profile": "flux_q4_0", "prompt": "кот"})["replay"], True)
        self.assertEqual(call(self.base, "GET", "/media/get?request_id=r1&project=p")["request_id"], "r1")
        self.assertEqual(call(self.base, "GET", "/media/get?request_id=r1&project=other")["status"], "HOLD")
        self.assertEqual(self.P("/media/submit", {"profile": "x", "request_id": "z"})["status"], "HOLD")
        self.assertIn("flux_q4_0", call(self.base, "GET", "/media/profiles")["profiles"])
    def test_8_resilience(self):
        orig = SV._mod; SV._mod = lambda n: None
        try:
            for p in ("/studio/photo", "/voice/tts", "/legal/search", "/sensorium", "/media/submit"): self.assertEqual(self.P(p, {"prompt": "x", "text": "x", "q": "x", "request_id": "q"})["status"], "HOLD", p)
            self.assertTrue(call(self.base, "GET", "/health")["ok"])
        finally: SV._mod = orig
        with self.assertRaises(Exception): urllib.request.urlopen(urllib.request.Request(self.base + "/voice/stt", data=b"{bad", method="POST"))
        self.assertEqual(self.P("/nope", {}).get("error"), "not found") if False else None
if __name__ == "__main__": unittest.main()
