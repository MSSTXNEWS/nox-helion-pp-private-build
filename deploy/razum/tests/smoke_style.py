# -*- coding: utf-8 -*-
"""Дымовой тест пропатченного razum БЕЗ GPU и без трогания живого: python3 -I smoke_style.py <razum_dir> [config.json]
Поднимает фейковое «тело» (OpenAI-совместимое), запускает в подпроцессе razum_service из <razum_dir> на свободном порту с временным NOX_ROOT и проверяет:
стабильный префикс, историю диалога, дельту, чистку/шаблон, /style/preview, /style/status, /research (HOLD без бэкенда), /deck, режим стрима.
Печатает строки SMOKE_<имя>=OK|FAIL:<причина> и итог SMOKE_OK / SMOKE_FAIL."""
import json, os, socket, subprocess, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RZ = os.path.abspath(sys.argv[1]); CFG = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(RZ, "answer_style.json")
SEEN = []
class Body(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        b = b'{"status":"ok"}'; self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); p = json.loads(self.rfile.read(n) or b"{}"); SEEN.append(p)
        msgs = p.get("messages", []); last = msgs[-1]["content"] if msgs else ""; sysm = msgs[0]["content"] if msgs else ""
        if "проектируешь презентацию" in sysm:
            txt = json.dumps({"title": "Тест", "subtitle": "s", "slides": [{"title": "Один", "kind": "bullets", "message": "m", "needs": "n"}, {"title": "Два", "kind": "bullets", "message": "m", "needs": "n"}, {"title": "Три", "kind": "bullets", "message": "m", "needs": "n"}]})
        elif "ОДНОГО слайда" in sysm: txt = json.dumps({"title": "С", "bullets": ["пункт один", "пункт два"], "notes": "n"})
        elif "Сожми диалог" in sysm: txt = "Сводка: обсуждали кошек."
        else: txt = "Конечно, вот ответ. Главное: кошки — хищники.\n\n**Вывод**: так и есть. Надеюсь, помогло!"
        if p.get("stream"):
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            for ch in (txt[:10], txt[10:]):
                self.wfile.write(("data: " + json.dumps({"choices": [{"delta": {"content": ch}}]}) + "\n\n").encode())
            self.wfile.write(b"data: [DONE]\n\n"); return
        b = json.dumps({"choices": [{"message": {"content": txt}}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
def call(port, path, body=None, timeout=60):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=(json.dumps(body).encode() if body is not None else None), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read().decode())
def stream_lines(port, body):
    req = urllib.request.Request("http://127.0.0.1:%d/chat" % port, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r: return [json.loads(l) for l in r.read().decode().splitlines() if l.strip()]

fails = []
def chk(name, cond, why=""):
    print("SMOKE_%s=%s" % (name, "OK" if cond else "FAIL:" + why)); (None if cond else fails.append(name))

srv = ThreadingHTTPServer(("127.0.0.1", 0), Body); threading.Thread(target=srv.serve_forever, daemon=True).start()
root = tempfile.mkdtemp(prefix="style_smoke_"); os.makedirs(root + "/state")
json.dump({"disabled": ["searxng", "gdelt", "wikipedia", "brave", "tavily"]}, open(root + "/state/web_search.json", "w"))
port = free_port()
env = dict(os.environ, NOX_ROOT=root, NOX_RAZUM_PORT=str(port), NOX_BODY_URL="http://127.0.0.1:%d" % srv.server_port, NOX_STYLE_CONFIG=CFG, NOX_ILLUSTRATE="0",
           NOX_REFINE="0", NOX_DECOMP="0", NOX_SELFCONSIST="0", NOX_STREAM="1", NOX_MEM_WRITE="0", NOX_LOGPROBS="0", NOX_ROUTER_TIMEOUT="1")
for k in list(env):
    if k.startswith("NOX_PORT_") or k in ("NOX_TOPOLOGY",): env.pop(k)
pr = subprocess.Popen([sys.executable, "-I", os.path.join(RZ, "razum_service.py")], cwd=RZ, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
try:
    for _ in range(40):
        try: call(port, "/health"); break
        except Exception: time.sleep(0.5)
    else: raise RuntimeError("service-not-up")
    st = call(port, "/style/status"); chk("status", st.get("enabled") is True and st.get("prefix_sha"), json.dumps(st)[:200])
    UNF = os.environ.get("NOX_STYLE_UNFOLD") or "gpt"
    chk("unfold_profile", st.get("unfold") == UNF, str(st.get("unfold")))
    pv = call(port, "/style/preview", {"q": "Сравни Python и Go"}); chk("preview", pv["template"]["name"] == "compare", json.dumps(pv)[:200])
    r1 = call(port, "/chat", {"q": "Расскажи про кошек, что такое кошка", "depth": 1, "session": "smk"})
    chk("clean", r1.get("final") and not r1["final"].startswith("Конечно") and "Надеюсь" not in r1["final"], str(r1)[:200])
    chk("template_meta", r1.get("template") == "explain" and (r1.get("meta") or {}).get("template") == "explain", str({k: r1.get(k) for k in ("template", "meta", "path")}))
    n1 = len(SEEN)
    r2 = call(port, "/chat", {"q": "а собаки?", "depth": 1, "session": "smk"})
    body_calls = [p for p in SEEN[:] if p.get("messages") and "МАНЕРА ОТВЕТА" in p["messages"][0]["content"]]
    chk("manner_in_prompt", len(body_calls) >= 2, "calls=%d" % len(body_calls))
    chk("stable_prefix", body_calls[0]["messages"][0] == body_calls[1]["messages"][0], "system differs")
    m2 = body_calls[-1]["messages"]
    chk("history", any("кошек" in m["content"] for m in m2[1:-1]) and m2[-1]["content"].startswith("а собаки?"), json.dumps([m["role"] for m in m2]))
    chk("delta_last", "НОВОЕ В ЭТОМ ХОДЕ" in m2[-1]["content"], m2[-1]["content"][:200])
    chk("form_instruction", any("ФОРМА ОТВЕТА" in m["content"] for m in m2[-1:]), m2[-1]["content"][:200])
    chk("unfold_in_prompt", (("Прямой ответ первым" in body_calls[-1]["messages"][0]["content"]) == (UNF == "gpt")) and (("развёртывание GPT" in m2[-1]["content"]) == (UNF == "gpt")), m2[-1]["content"][:160])
    d = call(port, "/dialog?session=smk"); chk("dialog_state", d.get("n") == 2 and len(d["turns"]) == 2, json.dumps(d)[:200])
    r3 = call(port, "/chat", {"q": "какие новости сегодня по космосу", "depth": 0, "session": "smk"})
    chk("web_hold_honest", (r3.get("web") or {}).get("status", "").startswith("HOLD") and not r3.get("sources"), str({k: r3.get(k) for k in ("web", "sources", "path")}))
    last = [p for p in SEEN if p.get("messages")][-1]["messages"][-1]["content"]
    chk("web_hold_note", "Не выдумывай" in last, last[-300:])
    rs = call(port, "/research", {"q": "что-нибудь"}); chk("research_hold", rs["status"].startswith("HOLD") and rs["sources"] == [], json.dumps(rs)[:200])
    ev = stream_lines(port, {"q": "Что такое энтропия? объясни подробно", "stream": True, "depth": 1, "session": "smk2"})
    done = [e for e in ev if e.get("t") == "done"]; chk("stream", bool(done) and done[-1].get("status") == "ok" and done[-1].get("template"), json.dumps(ev[-1])[:200])
    dk = call(port, "/chat", {"q": "Сделай презентацию по нашему разговору про кошек", "session": "smk", "depth": 1})
    chk("deck_chat", dk.get("path") == "deck" and "Собрал презентацию" in (dk.get("final") or "") and (dk.get("deck") or {}).get("status") == "OK", str(dk)[:300])
    if dk.get("deck"):
        chk("deck_files", all(os.path.exists(v) for v in (call(port, "/decks") and [root + "/state/decks/" + dk["deck"]["id"] + "/index.html", root + "/state/decks/" + dk["deck"]["id"] + "/deck.md"])), "files")
    web = call(port, "/chat", {"q": "привет", "source": "web", "depth": 0}); chk("web_no_session_stateless", bool(web.get("final")), str(web)[:150])
    chk("health_after", call(port, "/health").get("ok") is True)
except Exception as e:
    chk("run", False, type(e).__name__ + ":" + str(e)[:200])
    try: print(pr.stdout.read(3000).decode("utf-8", "replace") if pr.poll() is not None else "")
    except Exception: pass
finally:
    pr.terminate()
    try: pr.wait(5)
    except Exception: pr.kill()
print("SMOKE_OK" if not fails else "SMOKE_FAIL:" + ",".join(fails)); sys.exit(0 if not fails else 3)
