#!/usr/bin/env python3
"""Кандидат веб-сервера в этом процессе на свободном порту, 3 хода. Запись вне staging/live_loop и /tmp запрещена аудит-хуком."""
import http.client, json, os, sys, threading, time, types
R = "/workspace/nox"; H = R + "/staging/live_loop"; SRV = R + "/web/pkg/server"; C = H + "/candidate"
NOHOOK = "--nohook" in sys.argv
FLAGS = H + ("/testflags_off" if NOHOOK else "/testflags")
os.makedirs(FLAGS, exist_ok=True)
for f in (() if NOHOOK else ("chat_wcp.on", "chat_skills.on")): open(FLAGS + "/" + f, "a").close()
os.environ["NOX_LL_FLAGS"] = FLAGS; sys.dont_write_bytecode = True
BLOCKED = {}; PORT = [0]

def ok_path(p):
    if isinstance(p, int): return True
    p = os.path.abspath(os.fsdecode(p))
    return p.startswith((H + "/", "/tmp/", "/dev/"))

def deny(kind, what):
    k = "%s %s" % (kind, str(what)[:90]); BLOCKED[k] = BLOCKED.get(k, 0) + 1
    raise PermissionError("harness: " + k)

def audit(ev, a):
    if ev == "open":
        p, mode, flags = a
        w = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
        if w and p is not None and not ok_path(p): deny("write", p)
    elif ev in ("os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.truncate"):
        if not ok_path(a[0]): deny(ev, a[0])
    elif ev == "sqlite3.connect":
        d = os.fsdecode(a[0])
        if "mode=ro" not in d and d != ":memory:" and not ok_path(d): deny("sqlite-rw", d)
    elif ev == "subprocess.Popen":
        if os.path.basename(str(a[0])) != "nvidia-smi": deny("exec", a[0])
    elif ev in ("os.system", "os.exec", "os.posix_spawn", "os.kill"):
        deny(ev, a[0])
    elif ev == "socket.connect":
        ad = a[1]
        if not (isinstance(ad, tuple) and ad[0] in ("127.0.0.1", "::1", "localhost") and ad[1] in (8104, 6020, PORT[0])): deny("net", ad)

def load(name, path, live):
    m = types.ModuleType(name); m.__file__ = live; sys.modules[name] = m
    exec(compile(open(path, encoding="utf-8").read(), live, "exec"), m.__dict__)
    return m

def main():
    if any(os.path.lexists(p) for p in ("/run/nox/STOP", R + "/STOP", R + "/channel/STOP", R + "/state/STOP")):
        print(json.dumps({"skipped": "STOP"})); return
    sys.path[:0] = [C, H, SRV, R + "/agent"]; os.chdir(SRV)
    sys.addaudithook(audit)
    real_start = threading.Thread.start; skipped = []
    threading.Thread.start = lambda self: skipped.append(getattr(self, "_target", None).__name__ if getattr(self, "_target", None) else "?")
    try:
        CC = load("chat_core", C + "/chat_core.py", SRV + "/chat_core.py")
        WS = load("web_server", C + "/web_server.py", SRV + "/web_server.py")
    finally:
        threading.Thread.start = real_start
    CC.save_conv = lambda c: None
    CC._learn_after = lambda *a, **k: None
    import ll_hook
    from http.server import ThreadingHTTPServer
    srv = ThreadingHTTPServer(("127.0.0.1", 0), WS.H); PORT[0] = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    res = {"port": PORT[0], "background_threads_not_started": len(skipped), "turns": []}
    try:
        c = http.client.HTTPConnection("127.0.0.1", PORT[0], timeout=10); c.request("GET", "/api/nox/status"); j = json.loads(c.getresponse().read()); c.close()
        res["core_ok"] = (j.get("core") or {}).get("ok")
    except Exception as e: res["core_ok"] = repr(e)[:100]
    for n, q in enumerate(("Ответь одним словом: столица Франции?", "Что канон требует, прежде чем сказать «готово»? Кратко.", "Как составить план маркетинговой кампании? Три пункта.")):
        del ll_hook.STATS[:]
        t = {"q": n + 1, "backend": None, "ttft_s": None, "status": None}; text = ""; t0 = time.time()
        try:
            c = http.client.HTTPConnection("127.0.0.1", PORT[0], timeout=60)
            c.request("POST", "/api/turn", json.dumps({"conversation_id": "qa-cand-%d-%d" % (int(t0), n), "message": q}).encode(), {"Content-Type": "application/json"})
            r = c.getresponse()
            while time.time() - t0 < 65:
                line = r.readline()
                if not line: break
                j = json.loads(line)
                if j.get("t") == "meta" and j.get("backend"): t["backend"] = j["backend"]
                elif j.get("t") == "delta":
                    if t["ttft_s"] is None: t["ttft_s"] = round(time.time() - t0, 1)
                    text += j.get("text", "")
                elif j.get("t") == "error": t["error"] = str(j.get("error"))[:120]
                elif j.get("t") == "done": t["status"] = j.get("status"); break
            c.close()
        except Exception as e: t["error"] = repr(e)[:120]
        t.update(total_s=round(time.time() - t0, 1), answer_len=len(text), answer_head=text[:70], hook=list(ll_hook.STATS))
        res["turns"].append(t); print(json.dumps(t, ensure_ascii=False), flush=True)
    res["blocked_writes"] = dict(sorted(BLOCKED.items(), key=lambda x: -x[1])[:25])
    print(json.dumps({k: v for k, v in res.items() if k != "turns"}, ensure_ascii=False), flush=True)
    with open(H + ("/harness_nohook.json" if NOHOOK else "/harness_last.json"), "w") as f: json.dump(res, f, ensure_ascii=False, indent=1)

main()
sys.stdout.flush(); os._exit(0)
