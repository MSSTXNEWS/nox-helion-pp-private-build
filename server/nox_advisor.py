#!/usr/bin/env python3
"""Советник колонки 4: отдельная модель (gemma-3-12b, CPU :8128) читает последний диалог и пишет 4 подсказки по теме
в web/site/rz/advice.json. Только чтение диалога. Остановить: touch /workspace/nox/web/site/rz/advisor.stop"""
import fcntl, glob, json, os, re, sys, time, urllib.request
R = "/workspace/nox"; CONV = R + "/state/web/web_conv"; OUT = R + "/web/site/rz/advice.json"
lk = open("/tmp/nox_advisor.lock", "w")
try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError: sys.exit(0)
os.nice(19); seen = {}
def msgs(d):
    a = d.get("messages") or d.get("turns") or [] if isinstance(d, dict) else d
    return [(m.get("role"), str(m.get("content") or m.get("text") or "")) for m in a if isinstance(m, dict)]
SYS = ("Ты советник чата. По переписке предложи ровно 4 следующих сообщения, которые пользователь мог бы отправить по этой же теме. "
       "Каждое с новой строки, от лица пользователя, по-русски, до 70 знаков, без нумерации и пояснений.")
while not os.path.exists(R + "/web/site/rz/advisor.stop"):
    try:
        files = [f for f in glob.glob(CONV + "/*.json") if not os.path.basename(f).startswith(("qa-", "rv-", "v1"))]
        for f in sorted(files, key=os.path.getmtime, reverse=True)[:1]:
            m = msgs(json.load(open(f))); q = [t for r, t in m if r == "user" and t.strip()]
            if not q or seen.get(f) == (len(m), q[-1]): continue
            talk = "\n".join(f"{'Пользователь' if r == 'user' else 'Ответ'}: {t[:400]}" for r, t in m[-4:] if t.strip())
            body = {"messages": [{"role": "user", "content": SYS + "\n\nПереписка:\n" + talk}], "max_tokens": 160, "temperature": 0.4}
            req = urllib.request.Request("http://127.0.0.1:8128/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
            text = json.load(urllib.request.urlopen(req, timeout=180))["choices"][0]["message"]["content"]
            tips = [re.sub(r"^\s*(?:\d+[.)]|[-*•])\s*", "", x).strip(" \"«»*") for x in text.splitlines()]
            tips = [x for x in tips if 3 < len(x) <= 110][:4]
            if tips:
                with open(OUT + ".tmp", "w") as w: json.dump({"ts": int(time.time()), "cid": os.path.basename(f)[:-5], "tips": tips, "model": "gemma-3-12b"}, w, ensure_ascii=False)
                os.replace(OUT + ".tmp", OUT); seen[f] = (len(m), q[-1])
    except Exception as e:
        print("advisor:", str(e)[:120], file=sys.stderr, flush=True)
    time.sleep(4)
