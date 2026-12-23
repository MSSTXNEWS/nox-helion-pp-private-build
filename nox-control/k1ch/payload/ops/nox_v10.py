#!/usr/bin/env python3
"""NOX v10: download new (NOX keeps working) -> stop -> connect -> start -> check -> delete old only if the body answers.
  --sources  only check that every file exists on Hugging Face
  (no args)  plan: what will be downloaded and deleted
  --apply    do it (asks once for confirmation)
  --apply --delete-first   only if the disk cannot hold old and new at the same time
Run with /workspace/nox/proxy/venv/bin/python3 (needs PyYAML)."""
import glob, hashlib, json, os, re, shutil, signal, subprocess, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

R = "/workspace/nox"
NEW = R + "/models/v10"
W = R + "/staging/selfwrite"
BIN = R + "/bin/llama-server"
SWAP = R + "/bin/llama-swap_284/llama-swap"
SVC = ("nox_247_watchdog nox_autopilot nox_cascade_draft_recovery nox_runtime_optimizer "
       "nox_gpu_yield_arbiter nox_immune_guardian nox_llama_swap nox_rerank nox_comfy nox_guard_q3 "
       "nox_live_body nox_model_proxy").split()

# key: (required, file regex, candidate repos)
SET = {
 "body":   (1, r"(^|/)Caveling-2-Mini-Q4_K_M\.gguf$", ["caveman-so/caveling-2-mini-GGUF"]),
 "draft":  (0, r"dspark-Caveling-2-Mini-Q8_0\.gguf$", ["caveman-so/caveling-2-mini-GGUF"]),
 "mmproj": (0, r"mmproj.*Q8_0\.gguf$", ["caveman-so/caveling-2-mini-GGUF"]),
 "a1":     (1, r"IQ4_XS-\d{5}-of-\d{5}\.gguf$", ["bottlecapai/ThinkingCap-Qwen4-35B-A3B-GGUF"]),
 "tpro":   (1, r"Q4_K_M\.gguf$", ["t-tech/T-pro-it-2.1-GGUF"]),
 "code":   (0, r"Q4_1\.gguf$", ["Xylolabs/Nemotron-Labs-Cascade-3-30B-A3B-GGUF"]),
 "flint":  (0, r"Q4_K_M\.gguf$", ["unsloth/flint-v1.1-GGUF", "ggml-org/Flint-v1.1-GGUF"]),
 "critic": (0, r"Qwen3\.8-27B-(UD-)?Q4_K_M\.gguf$", ["unsloth/Qwen3.8-27B-GGUF"]),
 "translate": (0, r"Q6_K\.gguf$", ["mradermacher/Hy-MT3-7B-GGUF", "paincupid/Hy-MT3-7B-GGUF", "Xylolabs/Hy-MT3-7B-GGUF"]),
 "reflex": (0, r"Q4_K_M\.gguf$", ["bartowski/NVIDIA-Nemotron-3.5-Bolt-E4B-GGUF"]),
 "decision": (0, r"Q4_K_M\.gguf$", ["t-tech/T-Decision-1-4B-GGUF", "bartowski/t-tech_T-Decision-1-4B-GGUF", "mradermacher/T-Decision-1-4B-GGUF"]),
 "guard":  (0, r"Q8_0\.gguf$", ["QuantFactory/Qwen3Guard-Gen-0.6B-GGUF", "mradermacher/Qwen3Guard-Gen-0.6B-GGUF"]),
}

def api(url, data=None, t=30):
    req = urllib.request.Request(url, data and json.dumps(data).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=t))

def resolve():
    plan, miss = {}, []
    for key, (need, rx, repos) in SET.items():
        for repo in repos:
            try: tree = api(f"https://huggingface.co/api/models/{repo}/tree/main?recursive=true")
            except Exception: continue
            hit = sorted((f for f in tree if re.search(rx, f["path"], re.I) and (key == "mmproj" or "mmproj" not in f["path"])), key=lambda f: f["path"])
            if hit:
                if key != "a1": hit = hit[:1]
                plan[key] = [(f"{NEW}/{key}/{os.path.basename(f['path'])}", f["size"], (f.get("lfs") or {}).get("oid"),
                              f"https://huggingface.co/{repo}/resolve/main/{f['path']}") for f in hit]
                break
        if key not in plan: miss.append(key + (" (обязательная)" if need else ""))
    for key, files in plan.items():
        print(f"{sum(f[1] for f in files)/1e9:6.2f} ГБ  {key:10} {os.path.basename(files[0][0])}")
    print("Не найдено:", ", ".join(miss) or "нет")
    return plan, miss

def procs(*words):
    for p in os.listdir("/proc"):
        if not p.isdigit() or int(p) == os.getpid(): continue
        try: a = open(f"/proc/{p}/cmdline", "rb").read().decode(errors="ignore").rstrip("\0").split("\0")
        except OSError: continue
        if a and any(w in os.path.basename(x) for x in a[:3] for w in words): yield int(p), a

def have(f):
    return os.path.exists(f[0]) and os.path.getsize(f[0]) == f[1] and not os.path.exists(f[0] + ".aria2")

def old_files(plan):
    keep = {f[0] for files in plan.values() for f in files}
    out = []
    for p in glob.glob(R + "/models/**/*.gguf", recursive=True):
        low = p.lower()
        if p in keep or any(x in low for x in ("t-search", "/voice", "/memory", "embed", "rerank", "/flux", "/vision")): continue
        out.append(p)
    return sorted(out)

def ctl(action):
    for s in SVC:
        subprocess.run(["supervisorctl", action, s], capture_output=True)

def stop(*words):
    ids = [p for p, _ in procs(*words)]
    for p in ids:
        try: os.kill(p, signal.SIGTERM)
        except OSError: pass
    time.sleep(10)

def download(files):
    lst = W + "/dl_v10.txt"
    with open(lst, "w") as fh:
        for d, size, _, url in files:
            if not have((d, size)): fh.write(f"{url}\n  dir={os.path.dirname(d)}\n  out={os.path.basename(d)}\n")
    subprocess.run(["aria2c", "-i", lst, "-j4", "-x16", "-s16", "-c", "--file-allocation=none",
                    "--console-log-level=warn", "--summary-interval=30"], check=True)
    bad = []
    for d, size, oid, _ in files:
        h = hashlib.sha256()
        if have((d, size)) and oid:
            with open(d, "rb") as f:
                for b in iter(lambda: f.read(1 << 23), b""): h.update(b)
        ok = have((d, size)) and (not oid or h.hexdigest() == oid)
        print(("ГОДЕН " if ok else "БРАК  ") + os.path.basename(d), flush=True)
        if not ok: bad.append(d)
    return bad

def cmd(path, ctx, slots, gpu=99, extra=""):
    return (f"{BIN} --host 127.0.0.1 --port ${{PORT}} -m {path} -ngl {gpu} -c {ctx} --parallel {slots} "
            f"-fa on -ctk q8_0 -ctv q8_0 --jinja --cache-reuse 256 {extra}").strip()

def configs(plan):
    """One llama-swap per role; all heavy models share one, so only one is on the card at a time."""
    import yaml
    P = {k: v[0][0] for k, v in plan.items()}
    def write(path, port, models):
        if os.path.exists(path): shutil.copy2(path, f"{path}.before_v10_{int(time.time())}")
        with open(path, "w") as f:
            yaml.safe_dump({"startPort": port, "healthCheckTimeout": 600, "models": models}, f, sort_keys=False)
    def entry(c, aliases, ttl): return {"aliases": aliases, "ttl": ttl, "cmd": c}
    body_extra = ""
    if "mmproj" in P: body_extra += f"--mmproj {P['mmproj']} "
    if "draft" in P: body_extra += f"-md {P['draft']} --spec-type draft-dspark --spec-draft-n-max 2"
    out = {}
    def role(file, port, start, models):
        write(f"{R}/swap/{file}", start, models)
        out[port] = f"{R}/swap/{file}"
    role("nox_cascade_draft_recovery.yaml", 8104, 6020,
         {"nox": entry(cmd(P["body"], 32768, 4, extra=body_extra), ["mind", "body", "default", "x"], 0)})
    heavy = {"think": entry(cmd(P["tpro"], 16384, 1), ["nox-s0"], 120),
             "a1": entry(cmd(P["a1"], 16384, 1), ["nox-a1"], 120)}
    for key, names in (("code", ["nox-code"]), ("flint", ["nox-flint"]), ("critic", ["nox-critic"]), ("translate", ["nox-tr"])):
        if key in P: heavy[key] = entry(cmd(P[key], 16384, 1), names, 60)
    role("nox_v10_heavy.yaml", 8190, 6100, heavy)
    if "reflex" in P:
        role("nox_role_reflex.yaml", 8112, 5900, {"bolt": entry(cmd(P["reflex"], 8192, 1, 0, "-t 4"), ["reflex", "nox-a2", "default"], 30)})
    if "guard" in P:
        role("nox_v10_guard.yaml", 8120, 5920, {"guard": entry(cmd(P["guard"], 4096, 2), ["default"], 0)})
    if "decision" in P:
        role("nox_v10_decision.yaml", 8122, 5930, {"decision": entry(cmd(P["decision"], 4096, 2), ["router", "default"], 0)})
    return out

def spawn(argv, log):
    subprocess.Popen(argv, stdout=open(f"{W}/{log}", "a"), stderr=subprocess.STDOUT, start_new_session=True)

def listening(port):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=3); return True
    except Exception: return False

# Old ports 8110/8111/8115 -> the one heavy router; the port decides which model is asked for.
PORTS = {8110: "think", 8111: "a1", 8115: "translate"}

class Forward(BaseHTTPRequestHandler):
    def go(self):
        data = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        model = PORTS[self.server.server_port]
        if data:
            try: data = json.dumps({**json.loads(data), "model": model}).encode()
            except ValueError: pass
        path = f"/upstream/{model}/health" if self.path == "/health" else self.path
        req = urllib.request.Request("http://127.0.0.1:8190" + path, data or None, {"Content-Type": "application/json"}, method=self.command)
        if self.path == "/health":  # must not load a model just to say "alive"
            req = urllib.request.Request("http://127.0.0.1:8190/v1/models")
        try: res = urllib.request.urlopen(req, timeout=900)
        except urllib.error.HTTPError as e: res = e
        except Exception: self.send_error(502); return
        self.send_response(res.status)
        self.send_header("Content-Type", res.headers.get("Content-Type", "application/json"))
        self.end_headers()
        for chunk in iter(lambda: res.read1(65536), b""):
            self.wfile.write(chunk); self.wfile.flush()
    do_GET = do_POST = go
    def log_message(self, *a): pass

def serve_ports():
    servers = [ThreadingHTTPServer(("127.0.0.1", p), Forward) for p in PORTS]
    for s in servers: threading.Thread(target=s.serve_forever, daemon=True).start()
    while True: time.sleep(3600)

def check(port, model="default"):
    body = {"model": model, "messages": [{"role": "user", "content": "Ответь одним предложением: ты готов?"}], "max_tokens": 64}
    t = time.time()
    try:
        r = api(f"http://127.0.0.1:{port}/v1/chat/completions", body, 900)
        n = r.get("usage", {}).get("completion_tokens", 0)
        print(f"  порт {port} {model:9} РАБОТАЕТ: {n} ток за {time.time()-t:.1f} с (с загрузкой)")
        return True
    except Exception as e:
        print(f"  порт {port} {model:9} НЕ РАБОТАЕТ: {type(e).__name__} {e}")
        return False

def apply(plan, miss):
    if any("обязательная" in m for m in miss): sys.exit("Нет обязательной модели. Ничего не менял.")
    busy = [a for _, a in procs("aria2c", "nox_load_and_test")]
    if busy: sys.exit("Уже идёт другая загрузка. Дождись её или останови сам. Ничего не менял.")
    files = [f for v in plan.values() for f in v]
    old = old_files(plan)
    need = sum(f[1] for f in files if not have(f))
    first = "--delete-first" in sys.argv
    st = os.statvfs(R); free = st.f_bavail * st.f_frsize + (sum(os.path.getsize(p) for p in old) if first else 0)
    print("\nБудут УДАЛЕНЫ навсегда" + (" СРАЗУ:" if first else " (только если новое тело ответит):"))
    for p in old: print(f"  {os.path.getsize(p)/1e9:6.2f} ГБ  {p}")
    print(f"Скачать {need/1e9:.0f} ГБ, доступно {free/1e9:.0f} ГБ, запас на диске 23 ГБ")
    if free < need + 23e9:
        sys.exit("Мало места. Ничего не менял." + ("" if first else " Можно: --apply --delete-first (старое удалится до скачивания)."))
    if input("Напиши УДАЛИТЬ, чтобы продолжить: ").strip() != "УДАЛИТЬ": sys.exit("Отмена. Ничего не менял.")

    def halt():
        print("останавливаю модельные службы (связь не трогаю)", flush=True)
        open(W + "/parallel.stop", "w").close()
        ctl("stop"); stop("llama-swap"); stop("llama-server")
        for p, a in list(procs("nox_v10.py")):
            if "--serve" in a: os.kill(p, signal.SIGTERM)

    def remove_old():
        print("удаляю старое", flush=True)
        for p in old: os.remove(p)

    if first: halt(); remove_old()
    print("скачиваю и проверяю" + ("" if first else " (NOX пока работает)"), flush=True)
    for f in files: os.makedirs(os.path.dirname(f[0]), exist_ok=True)
    bad = download(files)
    if bad: sys.exit(f"Брак: {bad}. Запусти ту же команду ещё раз, докачает.")
    if not first: halt()
    print("4/5 подключаю и запускаю", flush=True)
    swap = configs(plan)
    ctl("start"); time.sleep(30)
    stop("llama-swap")  # restart so that every router reads the new config
    for port, cfg in swap.items():
        if not listening(port): spawn([SWAP, "-config", cfg, "-listen", f"127.0.0.1:{port}"], f"swap_{port}.log")
    for p, a in list(procs("llama-swap")):  # free the old ports for the forwarder
        if any(x.endswith(f":{n}") for x in a for n in PORTS): os.kill(p, signal.SIGTERM)
    time.sleep(5)
    spawn([sys.executable, os.path.abspath(__file__), "--serve"], "v10_ports.log")
    time.sleep(15)
    print("5/5 проверяю каждую модель", flush=True)
    body_ok = check(8104)
    for port, name in PORTS.items():
        if name in plan or name == "think": check(port, name)
    for name in ("code", "flint", "critic"):
        if name in plan: check(8190, name)
    for name, port in (("reflex", 8112), ("guard", 8120), ("decision", 8122)):
        if name in plan: check(port)
    if "caveling" not in open(f"{R}/swap/nox_cascade_draft_recovery.yaml").read().lower():
        print("ВНИМАНИЕ: служба переписала конфиг тела обратно")
    if not first:
        if body_ok: remove_old()
        else: print("Новое тело не ответило: старые веса НЕ удалены, старые конфиги лежат в swap/*.before_v10_*")
    os.remove(W + "/parallel.stop")
    subprocess.Popen(["nice", "-n", "19", "python3", "swarm_parallel.py", "--par", "100", "--max", "100000", "--budget", "259200"],
                     cwd=R + "/staging/live_loop_par", stdout=open(W + "/parallel_body.log", "a"), stderr=subprocess.STDOUT, start_new_session=True)
    print("Готово. Смотри строки НЕ РАБОТАЕТ выше.")

if __name__ == "__main__":
    if "--serve" in sys.argv: serve_ports()
    elif "--sources" in sys.argv: resolve()
    else:
        plan, miss = resolve()
        if "--apply" in sys.argv: apply(plan, miss)
        else:
            old = old_files(plan)
            print("\nУдалит:", *old, sep="\n  ")
            print("\nЭто план. Выполнить: добавь --apply")
