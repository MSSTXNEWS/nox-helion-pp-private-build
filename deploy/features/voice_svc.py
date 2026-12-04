#!/usr/bin/env python3
"""NOX голос на CPU (не трогает GPU), порт NOX_VOICE_PORT (8862), 127.0.0.1.
POST /stt   тело = аудио (wav/webm/ogg/mp3, <=25 МБ), ?lang=ru -> {"text":..,"lang":..}      faster-whisper int8 (CTranslate2, CPU)
POST /tts   {"text":..,"voice":"ru"|"en"} -> audio/wav                                          piper (CPU, ONNX)
GET /health -> какие движки реально доступны. Нет модели/пакета -> 503 с причиной, сервис живёт.
Модели — только данные из NOX_VOICE_DIR (скачаны fetch_verified.py с проверкой sha)."""
import os, sys, json, io, tempfile, wave, http.server, socketserver, urllib.parse
PORT = int(os.environ.get("NOX_VOICE_PORT", "8862")); VD = os.environ.get("NOX_VOICE_DIR", "/workspace/nox/models/voice")
STT_DIR = os.path.join(VD, "stt"); TTS_DIR = os.path.join(VD, "tts")
_w = None; _p = {}
def stt_model():
    global _w
    if _w is None:
        from faster_whisper import WhisperModel
        _w = WhisperModel(STT_DIR, device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("NOX_VOICE_THREADS", "6")))
    return _w
def tts_voice(v):
    if v not in _p:
        from piper import PiperVoice
        f = os.path.join(TTS_DIR, f"{v}.onnx"); _p[v] = PiperVoice.load(f)
    return _p[v]
def have():
    h = {"stt": os.path.isfile(os.path.join(STT_DIR, "model.bin")), "tts": [f[:-5] for f in os.listdir(TTS_DIR) if f.endswith(".onnx")] if os.path.isdir(TTS_DIR) else []}
    for m in ("faster_whisper", "piper"):
        try: __import__(m); h[m] = True
        except Exception: h[m] = False
    return h
class H(http.server.BaseHTTPRequestHandler):
    def _s(self, code, body, ct="application/json"):
        if not isinstance(body, bytes): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self): self._s(200, dict(have(), port=PORT)) if self.path.startswith("/health") else self._s(404, {})
    def do_POST(self):
        try:
            u = urllib.parse.urlparse(self.path); n = int(self.headers.get("Content-Length", 0))
            if n > 25_000_000: return self._s(413, {"error": "too big"})
            raw = self.rfile.read(n)
            if u.path == "/stt":
                lang = (urllib.parse.parse_qs(u.query).get("lang") or [None])[0]
                with tempfile.NamedTemporaryFile(suffix=".bin") as f:
                    f.write(raw); f.flush(); segs, info = stt_model().transcribe(f.name, language=lang, vad_filter=True, beam_size=1)
                    self._s(200, {"text": " ".join(s.text.strip() for s in segs), "lang": info.language})
            elif u.path == "/tts":
                d = json.loads(raw or b"{}"); v = tts_voice(d.get("voice", "ru")); buf = io.BytesIO()
                with wave.open(buf, "wb") as w: v.synthesize_wav(str(d.get("text", ""))[:2000], w)
                self._s(200, buf.getvalue(), "audio/wav")
            else: self._s(404, {})
        except Exception as e: self._s(503, {"error": f"{type(e).__name__}: {str(e)[:200]}"})
    def log_message(self, *a): pass
if __name__ == "__main__":
    print("voice_svc", have(), PORT, flush=True)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    socketserver.ThreadingTCPServer(("127.0.0.1", PORT), H).serve_forever()
