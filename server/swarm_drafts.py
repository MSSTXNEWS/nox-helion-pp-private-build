#!/usr/bin/env python3
"""Черновики роя: модели параллельно пишут код по задачам очереди. Код НЕ исполняется и никуда не вливается:
только разбор синтаксиса и запись в staging/drafts. Маяк STOP останавливает."""
import ast, concurrent.futures as cf, itertools, json, os, re, threading, time, urllib.request
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); OUT = ROOT + "/staging/drafts"
PORTS = dict((int(p), int(n)) for p, n in (x.split(":") for x in os.environ.get("DRAFT_PORTS", "6020:6,5930:2,8104:4,8122:3,8190:3").split(",")))
STOPS = [ROOT + p for p in ("/STOP", "/channel/STOP", "/state/STOP")] + ["/run/nox/STOP"]
OWN_STOP = OUT + "/_swarm.stop"
def chat_busy():  # рой уступает чату
    if os.path.exists(ROOT + "/state/chat_active.lock"): return True
    try: return time.time() - os.path.getmtime(ROOT + "/state/chat_hold") < 30
    except OSError: return False
LOCK = threading.Lock(); ERRS = []; STAT = {"ok": 0, "bad_syntax": 0, "empty": 0, "error": 0}

def http(url, body=None, timeout=170):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.load(r)

def extract(text):
    text = re.sub(r"(?s)<think>.*?</think>", "", text or "")
    m = re.search(r"(?s)```(?:python|py)?\s*\n(.*?)```", text)
    return (m.group(1) if m else text).strip()

def draft(task, base, model):
    tid = re.sub(r"[^\w-]", "_", str(task["id"]))[:80]
    if any(os.path.exists(s) for s in STOPS + [OWN_STOP]) or os.path.exists(f"{OUT}/{tid}.py"): return
    try:
        for attempt in range(6):
          try:
            r = http(base + "/v1/chat/completions", {"model": model, "max_tokens": int(os.environ.get("DRAFT_TOKENS", "2800")), "temperature": 0.3,
            "chat_template_kwargs": {"enable_thinking": False},
            "messages": [{"role": "system", "content": "Напиши один файл Python (только stdlib) по задаче. Только код в блоке ```python. Без сети, удаления файлов, секретов и выдуманных данных."},
                         {"role": "user", "content": str(task.get("goal") or task.get("text"))[:6000]}]})
            break
          except Exception as e:
            body = e.read()[:300].decode(errors="replace") if hasattr(e, "read") else ""
            with LOCK:
                if len(ERRS) < 8: ERRS.append(f"{base[-4:]} {e!r} {body}"[:260]); print("ошибка:", ERRS[-1], flush=True)
            if attempt == 5: raise
            time.sleep(5 * (attempt + 1))
        code = extract(r["choices"][0]["message"].get("content"))
        if len(code) < 80: kind = "empty"
        else:
            try: ast.parse(code); kind = "ok"
            except SyntaxError: kind = "bad_syntax"
            with open(f"{OUT}/{tid}.py" if kind == "ok" else f"{OUT}/{tid}.bad", "w", encoding="utf-8") as f: f.write(code + "\n")
    except Exception:
        kind = "error"
    with LOCK:
        STAT[kind] += 1
        with open(OUT + "/_status.json.tmp", "w", encoding="utf-8") as f: json.dump(dict(STAT, at=time.strftime("%H:%M:%S"), model_last=model), f, ensure_ascii=False)
        os.replace(OUT + "/_status.json.tmp", OUT + "/_status.json")

def tasks():
    q = ROOT + "/staging/queue"; rows = []
    for fn in os.listdir(q):
        if fn.endswith(".json"):
            try:
                t = json.load(open(os.path.join(q, fn), encoding="utf-8"))
                rows.append((int((re.search(r"\d+", str(t.get("priority", 2))) or [2])[0]), str(t["id"]), t))
            except (ValueError, KeyError, TypeError): pass
    return [t for *_, t in sorted(rows, key=lambda x: x[:2])]

def main():
    os.makedirs(OUT, exist_ok=True)
    lock = open(OUT + "/_lock", "w")
    import fcntl; fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    live = []
    for port, n in PORTS.items():
        base = f"http://127.0.0.1:{port}"
        try: live += [(base, http(base + "/v1/models", timeout=5)["data"][0]["id"])] * n
        except Exception as e: print("нет модели", port, repr(e)[:80], flush=True)
    if not live: return print("моделей нет")
    jobs = tasks(); print("задач:", len(jobs), "параллельно:", len(live), flush=True)
    slots = iter(jobs); guard = threading.Lock()
    def worker(w):
        while not any(os.path.exists(s) for s in STOPS + [OWN_STOP]):
            while chat_busy(): time.sleep(2)
            with guard: t = next(slots, None)
            if t is None: return
            draft(t, *w)
    with cf.ThreadPoolExecutor(len(live)) as ex: list(ex.map(worker, live))

if __name__ == "__main__":
    main()
