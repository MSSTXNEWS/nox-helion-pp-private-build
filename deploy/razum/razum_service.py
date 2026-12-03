# -*- coding: utf-8 -*-
"""Служба разума NOX (stdlib): :8790  POST /chat {q} | POST /svod {q,cands} | POST /reflex {text,source}
POST /memory/add | GET /memory/recall?q= | POST /memory/sleep | POST /council {q,profile} (SSE) | GET /work[?detail=1] | GET /health"""
import json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import selfimprove, smart_chat, reflex, svod as S, council_bridge, integrate_work
from common import ask, sys_msg
import common as C

PORT = int(os.environ.get("NOX_RAZUM_PORT", "8790"))
def _sum(lines):
    return ask("body", [sys_msg(), {"role": "user", "content": "Сожми в 3-5 предложений:\n" + "\n".join(lines)[:6000]}], 300)

def brain_status():
    """Компактный живой статус мозга: роли ACTIVE/HOLD, докачка, свободно ГБ, совет. Нет данных -> честный HOLD."""
    import shutil
    def jl(p):
        try: return json.load(open(p, encoding="utf-8"))
        except Exception: return None
    rep = jl(os.environ.get("NOX_INTEGRATION_REPORT") or (C.STATE + "/integration_report.json"))
    if not rep: return {"state": "HOLD", "advice": "нет integration_report: запусти deploy/nox_bringup.sh"}
    closed = rep.get("roles_closed") or {}; missing = rep.get("roles_missing") or []; wait = rep.get("waiting_for_download") or []
    roles = {k: "ACTIVE" for k in closed}; roles.update({k: "HOLD" for k in missing})
    try: free = round(shutil.disk_usage(C.ROOT if os.path.isdir(C.ROOT) else "/").free / 1e9, 1)
    except Exception: free = None
    if rep.get("swap") != "up": advice = "swap не отвечает: nox_bringup.sh (рестарт swap)"
    elif missing: advice = "нет моделей ролей %s: докачка/вытеснение (nox_bringup.sh)" % ",".join(missing[:5])
    elif wait: advice = "ждут докачки: %d" % len(wait)
    else: advice = "всё закрыто"
    return {"state": "ACTIVE" if rep.get("swap") == "up" and rep.get("body") == "up" else "HOLD", "body": rep.get("body"), "swap": rep.get("swap"),
            "roles": roles, "active": len(closed), "hold": len(missing), "waiting_download": len(wait), "waiting_first": [w.get("name") for w in wait[:5]],
            "free_gb": free, "advice": advice, "ts": rep.get("ts")}

class H(BaseHTTPRequestHandler):
    def _j(self, o, code=200):
        b = json.dumps(o, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")
    def log_message(self, *a): pass
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/health": return self._j({"ok": True, "ts": time.time(), "brain": brain_status()})
        if u.path == "/work":
            q = parse_qs(u.query)
            return self._j(integrate_work.view(int(q.get("limit", ["50"])[0]), q.get("detail", ["0"])[0] == "1"))
        if u.path == "/topology":
            from common import topology; return self._j(topology() or {"status": "HOLD:no-topology (запусти brain_boot.py)"})
        if u.path == "/integration":
            try:
                r = json.load(open(os.environ.get("NOX_INTEGRATION_REPORT") or (C.STATE + "/integration_report.json"), encoding="utf-8")); r["brain"] = brain_status(); return self._j(r)
            except Exception: return self._j({"status": "HOLD:no-integration-report (запусти brain_boot.py)"})
        if u.path == "/absorb": return self._j(selfimprove.absorb())
        if u.path == "/memory/recall":
            return self._j(smart_chat.mem().context(parse_qs(u.query).get("q", [""])[0]))
        self._j({"error": "not found"}, 404)
    def do_POST(self):
        try: b = self._body()
        except Exception: return self._j({"error": "bad json"}, 400)
        p = urlparse(self.path).path
        if p in ("/chat", "/council"): C.touch_chat()
        try:
            if p == "/chat": return self._j(smart_chat.chat(b.get("q", ""), b.get("source", "owner"), b.get("depth")))
            if p == "/svod":
                c = b.get("cands") or b.get("candidates") or {}
                if isinstance(c, list): c = {f"c{i+1}": t for i, t in enumerate(c)}
                return self._j(S.svod(b.get("q", ""), c))
            if p == "/feedback": return self._j(selfimprove.feedback(b.get("q", ""), b.get("answer", ""), b.get("vote"), b.get("better"), b.get("source", "web")))
            if p == "/reflex": return self._j(reflex.reflex(b.get("text", ""), b.get("source", "owner")))
            if p == "/memory/add": return self._j({"id": smart_chat.mem().add(int(b.get("lvl", 1)), b.get("text", ""), b.get("tags", ""), float(b.get("w", 1)), "api")})
            if p == "/memory/sleep": return self._j(smart_chat.mem().sleep(_sum))
            if p == "/council":
                self.send_response(200); self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache"); self.end_headers()
                for ev in council_bridge.run(b.get("q", ""), b.get("profile", "fast")):
                    self.wfile.write(ev.encode()); self.wfile.flush()
                return
        except (BrokenPipeError, ConnectionResetError): return
        except Exception as e: return self._j({"error": str(e)}, 500)
        self._j({"error": "not found"}, 404)

SEED_KEYS = ("кто_я", "цель_L0", "три_запрета")
def seed_ya(mem=None, path=None):
    """Сид «Я»: state/soznanie.json -> M5 (ядро Создателя). Идемпотентно (не дублирует). Нет файла -> 0."""
    from common import STATE
    p = path or STATE + "/soznanie.json"
    try: soz = json.load(open(p, encoding="utf-8"))
    except Exception: return 0
    m = mem or smart_chat.mem(); n = 0
    for k in SEED_KEYS:
        v = soz.get(k)
        if not v: continue
        t = f"{k}: {v}"
        if not m.c.execute("SELECT 1 FROM m WHERE lvl=5 AND text=?", (t,)).fetchone():
            m.add(5, t, tags="soznanie", w=3.0, src="soznanie.json"); n += 1
    return n

def nightly():
    while True:  # сон раз в сутки ~04:00 локально; обучение НЕ трогаем
        t = time.localtime()
        if t.tm_hour == 4 and t.tm_min < 5:
            try: smart_chat.mem().sleep(_sum); selfimprove.absorb()   # поглощение — GATED без state/TRAIN_OK
            except Exception: pass
            time.sleep(600)
        time.sleep(60)

if __name__ == "__main__":
    try:  # авто-разводка: если топологии нет — собрать (нет сервисов -> down, не выдумываем)
        from common import TOPO_FILE
        if not os.path.exists(TOPO_FILE): import brain_boot; brain_boot.main()
    except Exception: pass
    try: seed_ya()
    except Exception: pass
    threading.Thread(target=nightly, daemon=True).start()
    ThreadingHTTPServer((os.environ.get("NOX_RAZUM_HOST", "127.0.0.1"), PORT), H).serve_forever()
