# -*- coding: utf-8 -*-
"""nox_mem_arch: чистка RAM + размещение «диск -> CPU -> RAM(мелкое) -> GPU(по слову Создателя)». Только stdlib, запуск `python3 -I`.
Архитектура и правила: docs/NOX_COMPUTE_ARCHITECTURE.md. Отчёт: $NOX_ROOT/control_reports/mem_arch.txt. Идемпотентен, под flock state/mem_arch.lock.
Шаги: 1) снимок ДО; 2) prune кэша загрузок (hf_cache_prune.py, только /dev/shm/nox_cache); 3) выгрузка из tmpfs весов, которым место на диске:
  - есть побайтно идентичная копия на диске -> удаляем tmpfs-копию; нет копии -> копируем на диск (.part -> replace), сверяем побайтно, потом удаляем tmpfs-копию;
  - НЕ трогаем: тело :8104 и всё, что открыто/замаплено процессом не из CPU-служб ролей (порты 83xx / onnx_role), CORE-имена каскада, пути из llama-swap.yaml и supervisor-конфигов
    (кроме nox_cpu_*), мелкое резидентное (<= NOX_RAM_HOT_MAX_GB), кэш/служебное;
  4) политика: state/nox_compute.env + state/compute_policy.json (диск=мастер, mmap, потоки=все ядра, GPU-тир только на диск, headroom меньше);
  5) перезапуск загрузчика ролей с политикой (`load_all_models.sh --warm-only`: пересоздаёт ТОЛЬКО свои nox_cpu_* службы с путями на диск; тело/swap не трогает);
  6) повторная выгрузка (теперь освободились файлы, которые держали CPU-службы), prune, drop_caches (только чистый кэш, если /proc/sys/vm/drop_caches доступен на запись);
  7) снимок ПОСЛЕ + отчёт. Ничего из моделей не удаляется без побайтно проверенной копии на диске. VRAM не трогается. Обучения нет.
CLI: nox_mem_arch.py [--dry] [--no-loader] [--no-drop]. env: NOX_ROOT NOX_SHM_ROOTS(/dev/shm/nox:/dev/shm/nox_func:/dev/shm/nox_vacate) NOX_DL_FLOOR_GB(40) NOX_RAM_HOT_MAX_GB(1.0)
     NOX_MEM_ARCH_MAX_S(2400)."""
import os, sys, re, json, time, glob, shutil, subprocess, fcntl

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
R = os.environ.get("NOX_ROOT", "/workspace/nox"); ST = R + "/state"; CR = R + "/control_reports"; REP = CR + "/mem_arch.txt"
SHM_ROOTS = [x for x in os.environ.get("NOX_SHM_ROOTS", "/dev/shm/nox:/dev/shm/nox_func:/dev/shm/nox_vacate").split(":") if x]
CACHE = os.environ.get("NOX_HF_CACHE", "/dev/shm/nox_cache")
FLOOR = float(os.environ.get("NOX_DL_FLOOR_GB", "40")); HOT_MAX = float(os.environ.get("NOX_RAM_HOT_MAX_GB", "1.0"))
DEADLINE = time.time() + float(os.environ.get("NOX_MEM_ARCH_MAX_S", "2400"))
DRY = "--dry" in sys.argv; NO_LOADER = "--no-loader" in sys.argv; NO_DROP = "--no-drop" in sys.argv
GB = 1e9; CHUNK = 16 << 20
CORE_NAMES = {"body", "body-mtp", "opus-35b", "glm-47", "coder-30b", "qwen3-30b-a3b", "qwq-32b", "qwen3-32b", "gpt-oss-20b", "gpt-oss-120b", "gemma3-12b",
              "mistral-small-24b", "devstral-small-2-24b", "stewards-9b", "nemotron-nano-4b", "tlite-2.1", "nemotron-cascade-8b", "silero-vad"}
CORE_PAT = re.compile(r"student|/core|guard|shieldgemma|helsinki|opus-mt|(^|/)mt-|flux|comfy|draw|ace-step|llama-swap|vacate_keep", re.I)
POLICY = {   # значения по умолчанию; env вызывающего перебивает (${VAR:=...})
    "NOX_PLACEMENT": "disk", "NOX_CPU_THREADS": "auto", "NOX_LOAD_GPU_TIER": "1", "NOX_LOAD_HEAVY": "0", "NOX_LOAD_SKIP": "gpt-oss-120b",
    "NOX_RAM_HEADROOM_GB": "16", "NOX_RAM_HOT_MAX_GB": "1.0", "NOX_DL_FLOOR_GB": "60", "NOX_LOAD_SERVE": "1", "LLAMA_ARG_MMAP": "1", "NOX_DL_WORKERS": "10"}
OUT = []

def log(*a):
    s = time.strftime("%F %T ") + " ".join(str(x) for x in a); OUT.append(s); print(s, flush=True)
    try:
        os.makedirs(CR, exist_ok=True); open(REP, "a", encoding="utf-8").write(s + "\n")
    except Exception: pass
def sh(c, t=60):
    try: return subprocess.run(["bash", "-c", c], capture_output=True, text=True, timeout=t).stdout.strip()
    except Exception as ex: return "ERR " + str(ex)[:80]

# ---------------- измерения ----------------
def snap(label):
    d = {"label": label}
    try:
        import ram_budget as RB
        d["budget_default_headroom"] = RB.compute(SHM_ROOTS[0])
        os.environ["NOX_RAM_HEADROOM_GB"] = os.environ.get("NOX_RAM_HEADROOM_GB", POLICY["NOX_RAM_HEADROOM_GB"])
        d["budget_policy_headroom"] = RB.compute(SHM_ROOTS[0])
    except Exception as ex: d["budget_err"] = str(ex)[:100]
    d["shm"] = sh("df -BG /dev/shm | tail -1"); d["disk"] = sh("df -BG %s | tail -1" % R)
    d["gpu_mb"] = sh("nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null | head -1")
    d["body_8104"] = sh("ss -lptnH 'sport = :8104' 2>/dev/null | grep -oE 'pid=[0-9]+' | head -1")
    d["body_rss_gb"] = None
    try:
        pid = d["body_8104"].split("=")[1]
        d["body_rss_gb"] = round(int([l for l in open("/proc/%s/status" % pid) if l.startswith("VmRSS")][0].split()[1]) / 1048576, 1)
    except Exception: pass
    b = d.get("budget_default_headroom", {}); b2 = d.get("budget_policy_headroom", {})
    log("[%s] cgroup %s/%s ГБ | ram_budget(headroom по умолч.)=%s ГБ | ram_budget(headroom политики %s)=%s ГБ | тело :8104 pid=%s RSS=%s ГБ" % (
        label, b.get("cgroup_usage_gb"), b.get("cgroup_limit_gb"), b.get("budget_gb"), os.environ.get("NOX_RAM_HEADROOM_GB"), b2.get("budget_gb"), d["body_8104"] or "-", d["body_rss_gb"]))
    log("[%s] /dev/shm: %s | диск: %s | GPU used,total МБ: %s" % (label, d["shm"], d["disk"], d["gpu_mb"] or "n/a"))
    return d

def top_shm():
    rows = []
    for root in SHM_ROOTS:
        if not os.path.isdir(root): continue
        for e in sorted(os.listdir(root)):
            p = os.path.join(root, e); rows.append((tree_bytes(p), p))
    rows.sort(reverse=True); return rows
def tree_bytes(p):
    if os.path.isfile(p): return os.path.getsize(p)
    t = 0
    for dp, dn, fn in os.walk(p):
        for f in fn:
            try: t += os.path.getsize(os.path.join(dp, f))
            except OSError: pass
    return t

# ---------------- кто что держит ----------------
def holders():
    """{путь под /dev/shm: {pid}} по открытым fd и маппингам; + {pid: cmdline}."""
    h = {}; cmd = {}
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try: cmd[pid] = open("/proc/%s/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        except OSError: continue
        try:
            for fd in os.listdir("/proc/%s/fd" % pid):
                try:
                    t = os.readlink("/proc/%s/fd/%s" % (pid, fd))
                    if t.startswith("/dev/shm/"): h.setdefault(t.replace(" (deleted)", ""), set()).add(pid)
                except OSError: pass
            for l in open("/proc/%s/maps" % pid):
                i = l.find("/dev/shm/")
                if i >= 0: h.setdefault(l[i:].strip().replace(" (deleted)", ""), set()).add(pid)
        except OSError: pass
    return h, cmd
CPU_SVC = re.compile(r"--port\s+83\d\d\b|onnx_role\.py")
def owner_ok(pids, cmd):
    """все держатели — CPU-службы ролей (их пересоздаёт загрузчик на диск-путях)."""
    return bool(pids) and all(CPU_SVC.search(cmd.get(p, "")) for p in pids)
def protected_paths():
    """пути под /dev/shm, на которые ссылаются конфиги swap/каскада и supervisor (кроме своих nox_cpu_*)."""
    out = set()
    fs = glob.glob(R + "/serve/*.yaml") + glob.glob(R + "/serve/*.yml") + [f for f in glob.glob("/etc/supervisor*/**/*.conf", recursive=True) if "nox_cpu_" not in os.path.basename(f)]
    for f in fs:
        try:
            for m in re.finditer(r"(/dev/shm/[^\s\"'\\;]+)", open(f, errors="replace").read()): out.add(m.group(1))
        except OSError: pass
    return out

def load_map():
    try: return {e["name"]: e for e in json.load(open(HERE + "/model_map.json", encoding="utf-8"))}
    except Exception: return {}
def disk_target(root, name, rel, mp):
    """куда класть файл tmpfs-модели на диске: по карте (path записи), иначе models/shm_offload/<root>/<name>/<rel>."""
    e = mp.get(name)
    if e and root.rstrip("/").endswith("/nox"):
        base = e["path"] if e["path"].startswith("/") else R + "/" + e["path"]
        return os.path.join(base, rel)
    return os.path.join(R, "models", "shm_offload", os.path.basename(root.rstrip("/")), name, rel)

def same_bytes(a, b):
    try:
        if os.path.getsize(a) != os.path.getsize(b): return False
        with open(a, "rb") as x, open(b, "rb") as y:
            while True:
                p = x.read(CHUNK); q = y.read(CHUNK)
                if p != q: return False
                if not p: break
            try: os.posix_fadvise(y.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
            except Exception: pass
        return True
    except OSError: return False
def copy_to_disk(src, dst):
    """копия по кускам с fsync+fadvise (не раздуваем page cache cgroup), .part -> replace. True/False."""
    os.makedirs(os.path.dirname(dst), exist_ok=True); tmp = dst + ".part"; n = 0
    with open(src, "rb") as x, open(tmp, "wb") as y:
        while True:
            b = x.read(CHUNK)
            if not b: break
            y.write(b); n += len(b)
            if n % (512 << 20) < CHUNK:
                y.flush(); os.fsync(y.fileno())
                try: os.posix_fadvise(y.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
                except Exception: pass
            if time.time() > DEADLINE: raise TimeoutError("deadline")
        y.flush(); os.fsync(y.fileno())
        try: os.posix_fadvise(y.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
        except Exception: pass
    os.replace(tmp, dst)
    return same_bytes(src, dst)

MAN = ST + "/mem_arch_manifest.tsv"
def man(act, src, dst, b):
    try:
        os.makedirs(ST, exist_ok=True); new = not os.path.exists(MAN)
        with open(MAN, "a", encoding="utf-8") as f:
            if new: f.write("ts\taction\ttmpfs_path\tdisk_path\tbytes\n")
            f.write("%s\t%s\t%s\t%s\t%d\n" % (time.strftime("%F %T"), act, src, dst, b))
    except OSError: pass

def offload_pass(tag, stat):
    """один проход выгрузки. stat: накопитель {freed, copied, kept_busy, kept_core, kept_hot, deleted_redundant, failed}."""
    mp = load_map(); prot = protected_paths(); h, cmd = holders()
    items = []
    for root in SHM_ROOTS:
        if not os.path.isdir(root): continue
        for name in sorted(os.listdir(root)):
            p = os.path.join(root, name)
            if name in ("_to_delete",) or name.startswith("."): continue
            items.append((tree_bytes(p), root, name, p))
    items.sort(reverse=True)
    for sz, root, name, p in items:
        if time.time() > DEADLINE: log("  дедлайн — остальное в следующий запуск"); break
        if name in CORE_NAMES or CORE_PAT.search(p):
            stat["kept_core"].append(name); log("  [%s] KEEP core/каскад: %s (%.2f ГБ)" % (tag, p, sz / GB)); continue
        if sz / GB <= HOT_MAX:
            stat["kept_hot"].append(name); continue
        files = [os.path.join(dp, f) for dp, dn, fn in os.walk(p) for f in fn] if os.path.isdir(p) else [p]
        base = p if os.path.isdir(p) else os.path.dirname(p)
        for f in sorted(files, key=lambda x: -os.path.getsize(x) if os.path.exists(x) else 0):
            try: fb = os.path.getsize(f)
            except OSError: continue
            if f.endswith((".part", ".incomplete")): continue                      # идёт загрузка — не трогаем
            rel = os.path.relpath(f, base); dst = disk_target(root, name, rel, mp) if os.path.isdir(p) else disk_target(root, os.path.splitext(name)[0], name, mp)
            hp = h.get(f, set()); is_prot = any(f.startswith(x) or x.startswith(f) for x in prot)
            if is_prot: stat["kept_busy"].append("%s (в конфиге swap/supervisor)" % f); continue
            if hp and not owner_ok(hp, cmd):
                stat["kept_busy"].append("%s (держит %s)" % (f, ",".join(sorted(hp)))); log("  [%s] KEEP busy: %s pid=%s" % (tag, f, ",".join(sorted(hp)))); continue
            on_disk = os.path.isfile(dst) and same_bytes(f, dst)
            if not on_disk:
                free = shutil.disk_usage(R).free / GB
                if free - fb / GB < FLOOR: stat["failed"].append("%s: нет места (своб %.0f ГБ, пол %.0f)" % (f, free, FLOOR)); log("  [%s] нет места на диске для %s" % (tag, f)); continue
                if DRY: log("  [dry] copy %s -> %s (%.2f ГБ)" % (f, dst, fb / GB)); continue
                try:
                    if not copy_to_disk(f, dst): raise RuntimeError("сверка после копии не совпала")
                except Exception as ex:
                    stat["failed"].append("%s: %s" % (f, str(ex)[:80])); log("  [%s] FAIL copy %s: %s" % (tag, f, ex))
                    try: os.unlink(dst + ".part")
                    except OSError: pass
                    continue
                stat["copied"] += fb; man("copied", f, dst, fb)
            if hp:                                                                  # держит CPU-служба: пока не удаляем, второй проход после перезапуска на диск-пути
                stat["kept_busy"].append("%s (CPU-служба, на диске есть; удалим после рестарта)" % f); continue
            if DRY: log("  [dry] rm tmpfs %s (%.2f ГБ, на диске: %s)" % (f, fb / GB, dst)); continue
            try: os.unlink(f); stat["freed"] += fb; man("tmpfs_removed", f, dst, fb)
            except OSError as ex: stat["failed"].append("%s: unlink %s" % (f, ex)); continue
            if on_disk: stat["deleted_redundant"] += 1
        if os.path.isdir(p) and not DRY:                                             # пустые каталоги
            for dp, dn, fn in os.walk(p, topdown=False):
                try:
                    if not os.listdir(dp): os.rmdir(dp)
                except OSError: pass

def prune_cache():
    pr = HERE + "/hf_cache_prune.py"
    if os.path.isfile(pr) and os.path.isdir(CACHE):
        log("prune кэша загрузок:", sh("%s -I %s %s 2>&1 | tail -3" % (sys.executable or "python3", pr, CACHE), 300))
    else: log("prune кэша: нечего (нет", CACHE, "или hf_cache_prune.py)")

CACHE_PAT = re.compile(r"cache|torch|inductor|triton|compile|numba|\.tmp|^tmp|psm_|sem\.|__KMP|\.part$|\.incomplete$|huggingface|xet", re.I)
WEIGHT_EXT = (".gguf", ".safetensors", ".bin", ".onnx", ".pt", ".pth", ".ckpt")
MIN_AGE_S = 3600
def prune_extra_caches(stat):
    """агрессивно, но безопасно: (а) пересоздаваемые кэши под /dev/shm и torch/compile-кэши, (б) осиротевшие файлы в /dev/shm вне корней моделей, которые никто не держит:
    кэш-мусор удаляем; веса — сначала копия на диск (models/shm_offload/orphans) с побайтной сверкой. Возраст > 1 ч, держатели через /proc, защищённые пути не трогаем."""
    h, cmd = holders(); prot = protected_paths(); now = time.time(); known = tuple(r.rstrip("/") + "/" for r in SHM_ROOTS)
    cands = []
    try:
        for e in os.listdir("/dev/shm"):
            p = os.path.join("/dev/shm", e)
            if p.rstrip("/") + "/" in known or any(p.rstrip("/") == r.rstrip("/") for r in SHM_ROOTS) or p.rstrip("/") == CACHE.rstrip("/"): continue
            cands.append(p)
    except OSError: pass
    for g in glob.glob("/tmp/torchinductor_*") + glob.glob("/tmp/triton*") + glob.glob("/root/.cache/torch/inductor*") + glob.glob("/root/.triton/cache"):
        cands.append(g)
    freed = 0
    for p in cands:
        if time.time() > DEADLINE: break
        files = [os.path.join(dp, f) for dp, dn, fn in os.walk(p) for f in fn] if os.path.isdir(p) else [p]
        for f in files:
            try: st = os.lstat(f)
            except OSError: continue
            if not os.path.isfile(f) or os.path.islink(f): continue
            if f in h or any(f.startswith(x) or x.startswith(f) for x in prot): continue
            if now - st.st_mtime < MIN_AGE_S: continue
            if os.path.basename(f).startswith("nox_") and f.endswith((".lock", ".pid")): continue
            is_cache = bool(CACHE_PAT.search(f)) and not f.lower().endswith(WEIGHT_EXT)
            if is_cache:
                if DRY: log("  [dry] rm кэш", f, "%.2f ГБ" % (st.st_size / GB)); continue
                try: os.unlink(f); freed += st.st_size; man("cache_removed", f, "", st.st_size)
                except OSError: pass
            elif f.lower().endswith(WEIGHT_EXT):
                dst = os.path.join(R, "models", "shm_offload", "orphans", os.path.relpath(f, "/dev/shm") if f.startswith("/dev/shm/") else os.path.basename(f))
                if shutil.disk_usage(R).free / GB - st.st_size / GB < FLOOR: stat["failed"].append("%s: нет места для копии сироты" % f); continue
                if DRY: log("  [dry] сирота-вес -> диск", f, "%.2f ГБ" % (st.st_size / GB)); continue
                try:
                    if not (os.path.isfile(dst) and same_bytes(f, dst)) and not copy_to_disk(f, dst): raise RuntimeError("сверка не совпала")
                    os.unlink(f); freed += st.st_size; stat["copied"] += st.st_size; man("orphan_moved", f, dst, st.st_size)
                except Exception as ex: stat["failed"].append("%s: %s" % (f, str(ex)[:80]))
    if not DRY:
        for p in cands:
            if os.path.isdir(p):
                for dp, dn, fn in os.walk(p, topdown=False):
                    try:
                        if not os.listdir(dp): os.rmdir(dp)
                    except OSError: pass
    stat["freed"] += freed; log("доп. кэши/сироты: освобождено %.2f ГБ (кэши torch/compile, не-модельные файлы /dev/shm старше 1 ч; сироты-веса сохранены на диске)" % (freed / GB))

def write_policy():
    pol = {k: os.environ.get(k, v) for k, v in POLICY.items()}
    pol["_ts"] = time.strftime("%F %T"); pol["_doc"] = "docs/NOX_COMPUTE_ARCHITECTURE.md"
    os.makedirs(ST, exist_ok=True)
    if DRY: log("[dry] политика:", json.dumps(pol)); return pol
    open(ST + "/compute_policy.json", "w", encoding="utf-8").write(json.dumps(pol, ensure_ascii=False, indent=1))
    L = ["# NOX compute policy (пишет deploy/nox_mem_arch.py). Значения не перебивают env вызывающего. Подключается load_all_models.sh."]
    for k, v in POLICY.items(): L.append('export %s="${%s:-%s}"' % (k, k, v))
    L.append('[ -f "${NOX_ROOT:-%s}/state/nox_gpu_ondemand.env" ] && . "${NOX_ROOT:-%s}/state/nox_gpu_ondemand.env"   # GPU-тир on-demand (пишет nox_sequence.py)' % (R, R))
    open(ST + "/nox_compute.env", "w", encoding="utf-8").write("\n".join(L) + "\n")
    log("политика записана: state/nox_compute.env, state/compute_policy.json")
    return pol

def run_loader():
    sh_ = HERE + "/load_all_models.sh"
    if NO_LOADER or DRY or not os.path.isfile(sh_): log("загрузчик ролей: пропуск (%s)" % ("--no-loader/--dry" if (NO_LOADER or DRY) else "нет скрипта")); return
    env = dict(os.environ); env.update({k: env.get(k, v) for k, v in POLICY.items()}); env["NOX_ROOT"] = R; env["NOX_DEPLOY_DIR"] = HERE; env["NOX_LOAD_UPDATE_DOC"] = "0"
    log("перезапуск загрузчика ролей (--warm-only, NOX_PLACEMENT=disk; пересоздаёт только nox_cpu_*; тело :8104 и swap не трогает)")
    try:
        r = subprocess.run(["bash", sh_, "--warm-only"], env=env, capture_output=True, text=True, timeout=900)
        log("загрузчик rc=%s хвост: %s" % (r.returncode, " | ".join((r.stdout or "").strip().splitlines()[-3:])[:300]))
    except subprocess.TimeoutExpired: log("загрузчик > 900с — оставлен работать/прерван по таймауту (проверить logs/load_all_models.txt)")
    except Exception as ex: log("загрузчик не запустился:", ex)

def drop_caches():
    p = "/proc/sys/vm/drop_caches"
    if NO_DROP or DRY: log("drop_caches: пропуск (--no-drop/--dry)"); return
    if not os.access(p, os.W_OK): log("drop_caches: недоступно на запись в этом контейнере — пропущено (безопасно: давление снимает выгрузка tmpfs)"); return
    sh("sync", 120)
    try: open(p, "w").write("1\n"); log("drop_caches=1 выполнен (только чистый незамапленный page cache; mmap-страницы тела/служб остаются)")
    except OSError as ex: log("drop_caches: отказ ядра:", ex)

def read_json(p):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return None

def main():
    os.makedirs(ST, exist_ok=True); os.makedirs(CR, exist_ok=True)
    lk = open(ST + "/mem_arch.lock", "w")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("mem_arch уже выполняется (flock) — выхожу"); return 0
    try: open(REP, "w").close()
    except OSError: pass
    log("=== NOX MEM ARCH %s%s === root=%s deploy=%s" % (time.strftime("%FT%T"), " (DRY)" if DRY else "", R, HERE))
    before = snap("ДО")
    for sz, p in top_shm()[:12]: log("  tmpfs: %8.2f ГБ  %s" % (sz / GB, p))
    st = {"freed": 0, "copied": 0, "kept_busy": [], "kept_core": [], "kept_hot": [], "deleted_redundant": 0, "failed": []}
    prune_cache(); prune_extra_caches(st)
    log("--- выгрузка tmpfs -> диск (проход 1)"); offload_pass("1", st)
    pol = write_policy()
    run_loader()
    log("--- выгрузка tmpfs -> диск (проход 2, после перевода CPU-служб на диск-пути)"); st["kept_busy"] = []; offload_pass("2", st)
    prune_cache(); prune_extra_caches(st); drop_caches()
    after = snap("ПОСЛЕ")
    roles = read_json(ST + "/cpu_roles.json") or {}; rep = read_json(ST + "/load_all_models_report.json") or {}
    log("--- ИТОГ")
    log("освобождено из tmpfs: %.2f ГБ | скопировано на диск: %.2f ГБ | удалено избыточных (уже на диске): %d | оставлено (core): %d, (мелкое горячее): %d, (занято/в конфигах): %d | ошибок: %d" % (
        st["freed"] / GB, st["copied"] / GB, st["deleted_redundant"], len(st["kept_core"]), len(st["kept_hot"]), len(st["kept_busy"]), len(st["failed"])))
    for x in st["kept_busy"][:15]: log("  занято:", x)
    for x in st["failed"][:15]: log("  ошибка:", x)
    rr = (roles.get("roles") or {})
    log("CPU-роли (state/cpu_roles.json): " + (", ".join("%s:%s:%s" % (k, v.get("model"), v.get("status")) for k, v in rr.items()) or "нет данных (служб не запускалось)"))
    if rep: log("роли ACTIVE: %s -> %s | стали ACTIVE: %s" % (len(rep.get("active_before") or []), len(rep.get("active_after") or []), ", ".join(rep.get("newly_active") or []) or "нет"))
    log("GPU свободно для решений Создателя: см. total-used; до=%s после=%s (МБ used,total) — VRAM этим скриптом не трогался; GPU-тир (flux/ace-step/gpt-oss-120b) без слова Создателя не включать" % (before.get("gpu_mb"), after.get("gpu_mb")))
    b0 = (before.get("budget_default_headroom") or {}).get("budget_gb"); b1 = (after.get("budget_default_headroom") or {}).get("budget_gb"); b2 = (after.get("budget_policy_headroom") or {}).get("budget_gb")
    log("ram_budget: ДО=%s ГБ -> ПОСЛЕ=%s ГБ (headroom по умолчанию) / %s ГБ (headroom политики %s)" % (b0, b1, b2, os.environ.get("NOX_RAM_HEADROOM_GB")))
    if (b1 or 0) < 1 and (b2 or 0) < 1: log("ВНИМАНИЕ: бюджет всё ещё <1 ГБ — остаток держат процессы (см. 'занято'), тело :8104 не тронуто. Нужно решение Создателя: перевести эти службы на диск/остановить.")
    json.dump({"ts": time.strftime("%F %T"), "before": before, "after": after, "stat": st, "policy": pol}, open(ST + "/mem_arch.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str) if not DRY else None
    log("=== NOX MEM ARCH конец ===")
    return 0
if __name__ == "__main__": sys.exit(main())
