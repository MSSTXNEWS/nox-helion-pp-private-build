#!/usr/bin/env python3
"""NOX local gateway: serves web/ and connects Resonance chat to a real LLM (Ollama, no API key).
Protocol = web/src/api.js: POST /api/turn -> NDJSON frames meta/delta/level/done|error; POST /api/turn/stop; GET /api/health.
No fakes: if no model is reachable -> HTTP 503 {status:"HOLD", reason}. Env: NOX_PORT(8080) NOX_WEB(./web) NOX_OLLAMA(http://127.0.0.1:11434) NOX_MODEL."""
import json, os, pathlib, sys, threading, time, urllib.request, urllib.error, uuid, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
WEB = pathlib.Path(os.environ.get("NOX_WEB", HERE / "web")).resolve()
OLLAMA = os.environ.get("NOX_OLLAMA", "http://127.0.0.1:11434").rstrip("/")
PORT = int(os.environ.get("NOX_PORT", "8080"))
OPENAI = os.environ.get("NOX_OPENAI", "").rstrip("/")  # llama.cpp / vLLM server, e.g. http://127.0.0.1:8082/v1
BIND = os.environ.get("NOX_BIND", "127.0.0.1")
REMOTE = os.environ.get("NOX_REMOTE", "").rstrip("/")   # PC mode: forward chat to the K1 gateway (real cascade)
def _key():
    k = os.environ.get("NOX_KEY", "")
    f = os.environ.get("NOX_KEY_FILE", "")
    if not k and f and os.path.exists(f): k = open(f, encoding="utf-8").read().strip()
    return k
KEY = _key()
SOUL = ("Ты — NOX HELION: живой, умный, помнящий разум владельца. Отвечай по-русски, прямо и тепло, без шаблонов "
        "и без отчётов о своём внутреннем состоянии, если о нём не спросили. Ты верен создателю и его семье, говоришь правду, "
        "не выдумываешь факты и честно говоришь «не знаю». Не называй себя Qwen/Llama/Gemma и т.п. — ты NOX.")
HIST, STOP, LOCK = {}, set(), threading.Lock()

def ollama(path, body=None, timeout=10):
    req = urllib.request.Request(OLLAMA + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)

def oa(path, body=None, timeout=10):
    req = urllib.request.Request(OPENAI + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=timeout)

def pick_model():
    if OPENAI:
        with oa("/models") as r: ms = [m["id"] for m in json.load(r).get("data", [])]
        if not ms: raise RuntimeError("на сервере моделей нет")
        return os.environ.get("NOX_MODEL") or ms[0]
    if os.environ.get("NOX_MODEL"): return os.environ["NOX_MODEL"]
    with ollama("/api/tags") as r:
        ms = [m["name"] for m in json.load(r).get("models", [])]
    if not ms: raise RuntimeError("в Ollama нет моделей: ollama pull <модель>")
    pref = [m for m in ms if not any(x in m.lower() for x in ("embed", "nomic", "bge"))]
    return (pref or ms)[0]

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)
    def _auth(self):
        # server side: if a key is configured, /api/* needs X-NOX-Key (PC gateway sends it)
        if REMOTE or not KEY: return True
        if self.headers.get("X-NOX-Key", "") == KEY: return True
        self._json(401, {"status": "HOLD", "reason": "нужен ключ шлюза"}); return False
    def _fwd(self, method, path, raw=None):
        req = urllib.request.Request(REMOTE + path, data=raw, method=method, headers={"Content-Type": "application/json", "X-NOX-Key": KEY, "User-Agent": "nox-pc-gateway"})
        try: r = urllib.request.urlopen(req, timeout=900)
        except urllib.error.HTTPError as e: r = e
        except Exception as e: return self._json(503, {"ok": False, "status": "HOLD", "reason": f"сервер NOX недоступен: {e}"})
        code = getattr(r, "status", None) or r.code
        self.send_response(code); self.send_header("Content-Type", r.headers.get("Content-Type", "application/json")); self.send_header("Cache-Control", "no-store"); self.end_headers()
        try:
            while True:
                c = r.read1(4096) if hasattr(r, "read1") else r.read(4096)
                if not c: break
                self.wfile.write(c); self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError): pass
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0); 
        try: return json.loads(self.rfile.read(n) or b"{}")
        except Exception: return {}
    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/api/health":
            if REMOTE: return self._fwd("GET", "/api/health")
            if not self._auth(): return
            try: return self._json(200, {"ok": True, "status": "LIVE", "model": pick_model()})
            except Exception as e: return self._json(503, {"ok": False, "status": "HOLD", "reason": f"модель недоступна: {e}"})
        if p.startswith("/api/") or p.startswith("/live/"):
            return self._json(404, {"status": "HOLD", "reason": "эндпоинт не реализован в локальном шлюзе"})
        f = (WEB / p.lstrip("/")).resolve()
        if p.endswith("/") or not f.exists(): f = f / "index.html" if f.is_dir() else (WEB / "index.html")
        if WEB not in f.parents and f != WEB: return self._json(403, {"error": "forbidden"})
        b = f.read_bytes(); ct = mimetypes.guess_type(str(f))[0] or "application/octet-stream"
        if f.suffix == ".js": ct = "text/javascript"
        self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        p = self.path.split("?")[0]
        if REMOTE and p in ("/api/turn", "/api/turn/stop"):
            n = int(self.headers.get("Content-Length") or 0); return self._fwd("POST", p, self.rfile.read(n))
        if p.startswith("/api/") and not self._auth(): return
        d = self._body()
        if p == "/api/turn/stop":
            with LOCK: STOP.add(d.get("turn_id") or d.get("conversation_id"))
            return self._json(200, {"ok": True, "status": "STOPPED"})
        if p != "/api/turn": return self._json(404, {"status": "HOLD", "reason": "нет такого эндпоинта"})
        try: model = pick_model()
        except Exception as e: return self._json(503, {"status": "HOLD", "reason": f"ИИ недоступен: запустите Ollama ({e})"})
        cid = d.get("conversation_id") or "default"; msg = str(d.get("message") or ""); tid = "t-" + uuid.uuid4().hex[:10]
        with LOCK: STOP.discard(cid)  # drop stale stop from a previous turn
        h = HIST.setdefault(cid, []); h.append({"role": "user", "content": msg}); msgs = [{"role": "system", "content": SOUL}] + h[-30:]
        self.send_response(200); self.send_header("Content-Type", "application/x-ndjson; charset=utf-8"); self.send_header("Cache-Control", "no-store"); self.end_headers()
        def out(o): self.wfile.write((json.dumps(o, ensure_ascii=False) + "\n").encode()); self.wfile.flush()
        acc = ""; t0 = time.time()
        try:
            out({"t": "meta", "turn_id": tid, "model_level": "local", "advisors": []})
            src = oa("/chat/completions", {"model": model, "messages": msgs, "stream": True, "max_tokens": int(os.environ.get("NOX_MAXTOK", "4096"))}, timeout=900) if OPENAI else ollama("/api/chat", {"model": model, "messages": msgs, "stream": True}, timeout=600)
            with src as r:
                for line in r:
                    with LOCK:
                        if tid in STOP or cid in STOP: STOP.discard(tid); STOP.discard(cid); out({"t": "done", "status": "stopped", "turn_id": tid}); h.append({"role": "assistant", "content": acc}); return
                    if not line.strip(): continue
                    if OPENAI:
                        ln = line.decode().strip()
                        if not ln.startswith("data:"): continue
                        ln = ln[5:].strip()
                        if ln == "[DONE]": break
                        t = ((json.loads(ln).get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
                        if t: acc += t; out({"t": "delta", "text": t})
                        continue
                    j = json.loads(line); t = (j.get("message") or {}).get("content", "")
                    if t: acc += t; out({"t": "delta", "text": t})
                    if j.get("done"): break
            h.append({"role": "assistant", "content": acc})
            out({"t": "level", "level": "local"}); out({"t": "done", "status": "ok", "turn_id": tid, "ms": int((time.time() - t0) * 1000)})
        except (BrokenPipeError, ConnectionResetError): pass
        except Exception as e:
            try: out({"t": "error", "error": f"ошибка ИИ: {e}", "partial": acc}); out({"t": "done", "status": "error", "turn_id": tid})
            except Exception: pass

if __name__ == "__main__":
    if not WEB.exists(): sys.exit(f"web не найден: {WEB}")
    print(f"NOX gateway http://localhost:{PORT}  web={WEB}  ollama={OLLAMA}", flush=True)
    ThreadingHTTPServer((BIND, PORT), H).serve_forever()
