#!/usr/bin/env python3
"""Самопочинка веб-части: держит запущенными сбор метрик и советника, проверяет чат и пишет web/site/rz/health.json.
Службы моделей и веб-сервер НЕ перезапускает (это делает владелец/лидер). Остановить: touch /workspace/nox/web/site/rz/heal.stop"""
import fcntl, json, os, subprocess, sys, time, urllib.request
R = "/workspace/nox"; W = R + "/web/site/rz"
lk = open("/tmp/nox_heal.lock", "w")
try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError: sys.exit(0)
os.nice(10); n = 0; chat = {}; fixed = []
def alive(lock):
    f = open(lock, "a")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); fcntl.flock(f, fcntl.LOCK_UN); return False
    except OSError: return True
    finally: f.close()
def get(url, body=None, t=60):
    return urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Content-Type": "application/json"}), timeout=t).read()
while not os.path.exists(W + "/heal.stop"):
    for name, stop in (("rz_metrics", "metrics.stop"), ("nox_advisor", "advisor.stop")):
        if not alive(f"/tmp/{name}.lock") and not os.path.exists(f"{W}/{stop}"):
            subprocess.Popen(["python3", "-I", f"{R}/state/{name}.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            fixed = (fixed + [f"{time.strftime('%H:%M')} перезапущен {name}"])[-5:]
    bad = []
    try: get("http://127.0.0.1:8091/web/rz/index.html", t=10)
    except Exception: bad.append("веб-сервер не отвечает")
    if n % 5 == 0:
        t0 = time.time()
        try: get("http://127.0.0.1:8104/v1/chat/completions", {"model": "nox", "max_tokens": 1, "messages": [{"role": "user", "content": "1"}]}, 90); chat = {"s": round(time.time() - t0, 1)}
        except Exception as e: chat = {"err": str(e)[:80]}
    if "err" in chat: bad.append("модель чата не отвечает")
    elif chat.get("s", 0) > 8: bad.append(f"чат в очереди: {chat['s']} с")
    with open(W + "/health.tmp", "w") as f: json.dump({"ts": int(time.time()), "bad": bad, "chat_s": chat.get("s"), "fixed": fixed}, f, ensure_ascii=False)
    os.replace(W + "/health.tmp", W + "/health.json"); n += 1; time.sleep(60)
