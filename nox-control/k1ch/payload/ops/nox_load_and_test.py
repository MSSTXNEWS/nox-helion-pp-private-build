#!/usr/bin/env python3
"""Download the NOX core set (verified sha256), then load-test the swarm model up to 128 parallel.
Default: show the plan only. --apply: download, stop model services, test, start services again."""
import concurrent.futures as cf, hashlib, json, os, signal, subprocess, sys, time, urllib.request

R = "/workspace/nox"
M = R + "/models"
W = R + "/staging/selfwrite"
SVC = ("nox_247_watchdog nox_autopilot nox_cascade_draft_recovery nox_runtime_optimizer "
       "nox_gpu_yield_arbiter nox_immune_guardian nox_llama_swap nox_bge_m3_embed nox_rerank "
       "nox_comfy nox_guard_q3 nox_live_body nox_model_proxy").split()
C = "cascade17/"
# (target path, exact size in bytes or None, candidate repos)
FILES = [
 (C+"BODY/Inkling-2-Mini-Prime-v1.1-Q4_K_M.gguf", 17782517280, ["nokeepai/Inkling-2-Mini-Prime-GGUF"]),
 (C+"BODY/mmproj-Inkling-2-Mini-Q8_0.gguf", None, ["nokeepai/Inkling-2-Mini-Prime-GGUF"]),
 (C+"S0_S1_S2/T-pro-it-2.1-Q5_K_M.gguf", 23214290208, ["t-tech/T-pro-it-2.1-GGUF"]),
 (C+"A1/nvidia_Nemotron-Cascade-2-30B-A3B-Q4_K_M.gguf", 24725740992, ["bartowski/nvidia_Nemotron-Cascade-2-30B-A3B-GGUF"]),
 (C+"A1/Nemotron-Labs-Cascade-3-30B-A3B-Q4_1.gguf", None, ["Xylolabs/Nemotron-Labs-Cascade-3-30B-A3B-GGUF"]),
 (C+"A2/NVIDIA-Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf", 5162292576, ["bartowski/NVIDIA-Nemotron-3.5-Bolt-E4B-GGUF"]),
 (C+"SEARCH/T-Search-Q5_K_M.gguf", 25346484064, ["t-tech/T-Search-GGUF", "bartowski/t-tech_T-Search-GGUF"]),
 (C+"EXTRA/Flint-v1.1-Q4_K_M.gguf", 23387911136, ["ggml-org/Flint-v1.1-GGUF", "AtomicChat/Flint-v1.1-GGUF"]),
 (C+"TRANSLATOR/Hy-MT3-7B-Q8_0.gguf", 8725748608, ["mradermacher/Hy-MT3-7B-GGUF", "Xylolabs/Hy-MT3-7B-GGUF", "paincupid/Hy-MT3-7B-GGUF"]),
 ("spec/llama-guard-3-1b/Llama-Guard-3-1B.Q4_K_M.gguf", 955443712, ["QuantFactory/Llama-Guard-3-1B-GGUF", "mradermacher/Llama-Guard-3-1B-GGUF"]),
]
SWARM = C+"A1/Nemotron-Labs-Cascade-3-30B-A3B-Q4_1.gguf"
BODY = C+"BODY/Inkling-2-Mini-Prime-v1.1-Q4_K_M.gguf"

def api(url):
    return json.load(urllib.request.urlopen(url, timeout=30))

def resolve():
    plan, missing, cache = [], [], {}
    for path, size, repos in FILES:
        hit = None
        for repo in repos:
            if repo not in cache:
                try: cache[repo] = api(f"https://huggingface.co/api/models/{repo}/tree/main?recursive=true")
                except Exception as e: cache[repo] = []; print(f"  нет доступа {repo}: {type(e).__name__}")
            name = os.path.basename(path)
            for f in cache[repo]:
                if (size and f.get("size") == size and f["path"].endswith(".gguf")) or (not size and os.path.basename(f["path"]) == name):
                    hit = (path, f["size"], f"https://huggingface.co/{repo}/resolve/main/{f['path']}", (f.get("lfs") or {}).get("oid"), repo)
                    break
            if hit: break
        plan.append(hit) if hit else missing.append(path)
    return plan, missing

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 23), b""): h.update(b)
    return h.hexdigest()

def download(plan):
    lst = W + "/dl.txt"
    with open(lst, "w") as f:
        for path, size, url, _, _ in plan:
            d = f"{M}/{path}"
            if os.path.exists(d) and os.path.getsize(d) == size and not os.path.exists(d + ".aria2"): continue
            f.write(f"{url}\n  dir={os.path.dirname(d)}\n  out={os.path.basename(d)}\n")
    subprocess.run(["aria2c", "-i", lst, "-j6", "-x16", "-s16", "-c", "--file-allocation=none",
                    "--console-log-level=warn", "--summary-interval=30"], check=True)
    bad = []
    for path, size, _, oid, _ in plan:
        d = f"{M}/{path}"
        ok = os.path.exists(d) and os.path.getsize(d) == size and (not oid or sha(d) == oid)
        print(("ГОДЕН  " if ok else "БРАК   ") + path, flush=True)
        if not ok: bad.append(path)
    return bad

def gpu():
    return subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.free", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()

def ctl(action, names):
    for s in names:
        r = subprocess.run(["supervisorctl", action, s], capture_output=True, text=True)
        print(f"  {action} {s}: {r.stdout.strip()[-60:]}", flush=True)

def stop_old_servers():
    for p in os.listdir("/proc"):
        if not p.isdigit(): continue
        try: a = open(f"/proc/{p}/cmdline", "rb").read().decode(errors="ignore").split("\0")
        except OSError: continue
        if "llama-server" in a[0] and "--port" in a and a[a.index("--port") + 1] in ("6010", "6020", "8111", "5900", "8120"):
            os.kill(int(p), signal.SIGTERM)

def one(_):
    body = {"messages": [{"role": "user", "content": "Предложи три идеи ускорить этот сервер."}], "max_tokens": 96,
            "ignore_eos": True, "chat_template_kwargs": {"enable_thinking": False}}
    t = time.time()
    try:
        req = urllib.request.Request("http://127.0.0.1:5901/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
        n = json.load(urllib.request.urlopen(req, timeout=300))["usage"]["completion_tokens"]
        return time.time() - t, n
    except Exception:
        return time.time() - t, 0

def serve(model, port, slots, ctx, log):
    srv = subprocess.Popen([R + "/bin/llama-server", "-m", f"{M}/{model}", "--host", "127.0.0.1", "--port", str(port),
          "-ngl", "99", "-fa", "on", "--jinja", "--parallel", str(slots), "-c", str(ctx),
          "-ctk", "q8_0", "-ctv", "q8_0"], stdout=log, stderr=log)
    for _ in range(300):
        if srv.poll() is not None: return None
        try: api(f"http://127.0.0.1:{port}/health"); return srv
        except Exception: time.sleep(2)
    srv.kill(); return None

def swarm_test():
    body = serve(BODY, 5902, 2, 32768, open(W + "/body_test.log", "w"))
    print("Тело в карте: " + ("да" if body else "НЕТ, смотри body_test.log") + f" ({gpu()})")
    try: sweep()
    finally:
        if body: body.terminate(); body.wait(60)

def sweep():
    for slots in range(100, 0, -10):
        srv = serve(SWARM, 5901, slots, slots * 4096, open(W + "/swarm_server.log", "w"))
        if srv: break
        print(f"  {slots} слотов не поднялись, пробую меньше")
    else:
        print("Тестовый сервер не запустился, смотри swarm_server.log"); return
    rows = []
    try:
        one(0)
        print(f"Слотов {slots}. Карта: {gpu()}")
        for n in range(slots, 0, -10):
            t = time.time()
            with cf.ThreadPoolExecutor(n) as ex: res = list(ex.map(one, range(n)))
            wall = time.time() - t
            rate = sum(c for _, c in res) / wall
            fail = sum(1 for _, c in res if not c)
            wait = sorted(d for d, _ in res)[int(0.95 * (n - 1))]
            rows.append((n, rate, wait, fail))
            print(f"  одновременно {n:3d}: всего {rate:7.1f} ток/с, на каждого {rate/n:6.1f}, ждать {wait:6.1f} с, отказов {fail}", flush=True)
    finally:
        srv.terminate(); srv.wait(60)
    good = [r for r in rows if not r[3]]
    if good:
        top = max(r[1] for r in good)
        best = min((r for r in good if r[1] >= 0.9 * top), key=lambda r: r[0])
        print(f"ВЫГОДНО: {best[0]} одновременно ({best[1]:.0f} ток/с из максимума {top:.0f})")

def test_stage():
    open(W + "/parallel.stop", "w").close()
    try:
        ctl("stop", SVC); stop_old_servers(); time.sleep(20)
        swarm_test()
    finally:
        ctl("start", SVC)
        os.remove(W + "/parallel.stop")
        subprocess.Popen("nohup nice -n 19 python3 swarm_parallel.py --par 200 --max 100000 --budget 259200 >> " + W + "/parallel_body.log 2>&1 &",
                         shell=True, cwd=R + "/staging/live_loop_par", start_new_session=True)
    time.sleep(60)
    for port in (6020, 6010, 8111, 5900, 8120):
        try: api(f"http://127.0.0.1:{port}/health"); print(f"порт {port}: отвечает")
        except Exception: print(f"порт {port}: молчит")

def main():
    if "--test" in sys.argv: return test_stage()
    plan, missing = resolve()
    for path, size, _, oid, repo in plan:
        print(f"{size/1e9:6.2f} ГБ  {path}  <- {repo}{'' if oid else '  (без sha)'}")
    total = sum(p[1] for p in plan)
    st = os.statvfs(R); free = st.f_bavail * st.f_frsize
    print(f"Всего {total/1e9:.1f} ГБ, свободно {free/1e9:.0f} ГБ. Не найдено: {missing or 'нет'}")
    if "--apply" not in sys.argv:
        print("Это план. Загрузить и замерить: добавь --apply"); return
    if missing: sys.exit("Не все источники найдены, ничего не меняю.")
    if free < total + 25e9: sys.exit("Мало места, ничего не меняю.")
    bad = download(plan)
    if bad: sys.exit(f"Брак: {bad}. Службы не останавливал.")
    test_stage()

main()
