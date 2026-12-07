# nox_lymph_daemon.py — NOX «ЛИМФА»: авто-очистка диска сервера 24/7 (supervisor-программа nox_lymph, канал №11 в nox_channels).
# Раз в period_s (по умолч. 180с) меряет диск; при start_clean_pct освобождает место по приоритету, консервативно, до target_pct:
#   Уровень 1 — сама, безопасно: недокачки/битые шарды неучтённых весов, core-dumps, pip/npm/hf/torch-кэши, __pycache__/*.pyc, /tmp-мусор,
#               ротированные и раздутые логи, старые control_reports/* и бэкапы сверх N, пустые каталоги.
#   Уровень 2 — с доказательством: немапнутые веса-сироты (нет в model_map.json / манифестах ролей) и /dev/shm-сироты, у которых есть
#               побайтная копия на диске. Удаление ТОЛЬКО после sha256 + строки в state/lymph_manifest/*.jsonl (fsync) + двойной сверки.
#   Уровень 3 — НЕ удаляет: крупное/резервное/дублирующее/«единственная копия» -> только предложение в state/lymph_proposals.json.
# ЖЁСТКО: по умолчанию DRY-RUN (state/lymph.json enabled=false): печатает план, ничего не трёт. Живое удаление — enabled:true.
# Белый список (control_repo, state, ops, venv, selfwork, память M0-M7, рисование flux/diffusion, всё из model_map/pins/manifest ролей,
# открытое процессами) не удаляется никогда. Ключи/деньги/обучение не трогает; секретные значения не читает и не пишет.
# Идемпотентен (flock), каждый проход под дедлайном, nice+ionice. Запуск: python3 -I nox_lymph_daemon.py [--once] [--dry-run]
import os, sys, re, json, time, glob, signal, fcntl, shutil, hashlib, struct, bisect, argparse, traceback, subprocess

R = os.environ.get("NOX_ROOT", "/workspace/nox")
SHM = os.environ.get("NOX_SHM", "/dev/shm")
TMP = os.environ.get("NOX_TMP", "/tmp")
HOME = os.path.expanduser("~")
CR = R + "/control_reports"; ST = R + "/state"; LG = R + "/logs"
MANDIR = ST + "/lymph_manifest"; CFG = ST + "/lymph.json"; PROP = ST + "/lymph_proposals.json"
STATEF = ST + "/lymph_state.json"; SHACACHE = ST + "/lymph_shacache.json"; HB = ST + "/lymph.hb"
REPORT = CR + "/lymph.txt"; LOGF = LG + "/nox_lymph.log"
T0 = time.time()
WEIGHT_EXT = (".gguf", ".safetensors", ".bin", ".onnx", ".onnx_data", ".pt", ".pth", ".ckpt", ".h5", ".msgpack", ".tflite", ".mlmodel")
PARTIAL_EXT = (".part", ".incomplete", ".tmp", ".partial")
SECRET_RX = re.compile(r"secret|cred|token|passw|\.key$|\.pem$|id_rsa|api[_-]?key|\.netrc|auth", re.I)
DRAW_RX = re.compile(r"flux|diffus|sdxl|stable[-_ ]?diff|comfy|controlnet|(^|[-_/])unet([-_/.]|$)", re.I)
MEM_RX = re.compile(r"(^|/)(M[0-7]|memory|memories|mem_arch)(/|$)")
DEF = {"enabled": False, "period_s": 180, "start_clean_pct": 85, "target_pct": 75, "hard_warn_pct": 95, "shm_start_pct": 85,
       "max_pass_s": 900, "min_age_s": 900, "big_mb": 500, "tmp_age_h": 24, "rotated_log_days": 7, "log_max_mb": 100, "log_keep_tail_mb": 5,
       "keep_reports": 100, "report_min_age_h": 24, "keep_backups": 3, "backup_min_age_h": 24, "backup_dirs": [],
       "tier1": True, "tier2": True, "tier3": True, "tier2_min_age_h": 6, "broken_min_age_h": 2, "partial_mapped_min_age_h": 2,
       "shm_orphan_min_age_h": 1, "sha_budget_gb": 4, "dup_min_mb": 100, "extra_protect": [], "extra_protect_files": [],
       "dryrun_rescan_s": 1800, "require_full_proc_view": True, "report_top": 15, "walk_limit_files": 400000}
for d in (CR, ST, LG, MANDIR):
    try: os.makedirs(d, exist_ok=True)
    except Exception: pass

class Deadline(Exception): pass
DL = [0.0]
LB = [0.0]
def chk():
    t = time.time()
    if DL[0] and t > DL[0]: raise Deadline()
    if t - LB[0] > 20: LB[0] = t; beat()          # heartbeat посреди длинного прохода (канал nox_channels не должен считать Лимфу мёртвой)
def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def log(m):
    try:
        open(LOGF, "a").write("%s %s\n" % (now(), m))
        if os.path.getsize(LOGF) > 2_000_000: os.replace(LOGF, LOGF + ".1")
    except Exception: pass
def atomic(p, s):
    try:
        t = p + ".tmp"; open(t, "w").write(s); os.replace(t, p); return True
    except Exception as e: log("write %s: %s" % (p, e)); return False
def jload(p, d):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
def gb(x): return x / 1e9
def rp(p):
    try: return os.path.realpath(p)
    except Exception: return p
def under(p, root): return p == root or p.startswith(root.rstrip("/") + "/")
def sec_ok(name): return not SECRET_RX.search(name)

# ---------------- конфиг ----------------
def load_cfg():
    cfg = dict(DEF); notes = []
    raw = jload(CFG, None)
    if raw is None and not os.path.exists(CFG):
        atomic(CFG, json.dumps(DEF, ensure_ascii=False, indent=1)); notes.append("создан дефолтный lymph.json (enabled=false)")
    if isinstance(raw, dict):
        for k, v in raw.items():
            if k in DEF and type(v) is not type(DEF[k]) and not (isinstance(DEF[k], (int, float)) and isinstance(v, (int, float)) and not isinstance(v, bool)):
                notes.append("lymph.json: %s неверного типа -> дефолт" % k); continue
            cfg[k] = v
    for k in ("start_clean_pct", "target_pct", "hard_warn_pct", "shm_start_pct"):
        if not (0 <= cfg[k] <= 100): notes.append("%s вне 0..100 -> дефолт" % k); cfg[k] = DEF[k]
    if cfg["target_pct"] > cfg["start_clean_pct"]: notes.append("target_pct > start_clean_pct -> target=start-10"); cfg["target_pct"] = max(0, cfg["start_clean_pct"] - 10)
    if cfg["hard_warn_pct"] < cfg["start_clean_pct"]: notes.append("hard_warn < start -> дефолт"); cfg["hard_warn_pct"] = max(DEF["hard_warn_pct"], cfg["start_clean_pct"])
    cfg["period_s"] = max(30, int(cfg["period_s"])); cfg["max_pass_s"] = max(60, int(cfg["max_pass_s"]))
    cfg["enabled"] = cfg["enabled"] is True
    return cfg, notes

def disk(path):
    s = os.statvfs(path); used = (s.f_blocks - s.f_bfree) * s.f_frsize; avail = s.f_bavail * s.f_frsize
    return {"used": used, "avail": avail, "total": s.f_blocks * s.f_frsize, "pct": 100.0 * used / max(1, used + avail)}

# ---------------- /proc: открытое и командные строки ----------------
class Procs:
    def __init__(s):
        s.idx = {}; s.cmd = []; s.blind = 0; me = os.getpid()
        for pd in glob.glob("/proc/[0-9]*"):
            try: pid = int(pd[6:])
            except ValueError: continue
            if pid == me: continue
            try: fds = os.listdir(pd + "/fd")
            except PermissionError: s.blind += 1; continue
            except OSError: continue
            for fd in fds:
                try: t = os.readlink(pd + "/fd/" + fd)
                except OSError: continue
                if not t.startswith("/"): continue
                fl = None
                try:
                    for l in open(pd + "/fdinfo/" + fd):
                        if l.startswith("flags:"): fl = int(l.split()[1], 8)
                except Exception: pass
                s.idx.setdefault(t.replace(" (deleted)", ""), []).append((pid, fl))
            try:
                for l in open(pd + "/maps"):
                    i = l.find("/")
                    if i > 0: s.idx.setdefault(l[i:].strip().replace(" (deleted)", ""), []).append((pid, None))
            except OSError: pass
            for n in ("cwd", "exe"):
                try: s.idx.setdefault(os.readlink(pd + "/" + n), []).append((pid, None))
                except OSError: pass
            try: s.cmd.append(open(pd + "/cmdline", "rb").read().replace(b"\0", b" ").decode("utf-8", "replace"))
            except OSError: pass
        s.keys = sorted(s.idx); s.cmdtxt = "\n".join(s.cmd)
    def holders(s, p):
        r = list(s.idx.get(p, []))
        pre = p.rstrip("/") + "/"; i = bisect.bisect_left(s.keys, pre)
        while i < len(s.keys) and s.keys[i].startswith(pre): r += s.idx[s.keys[i]]; i += 1
        return r
    def is_open(s, p): return bool(s.holders(p))
    def in_cmd(s, p): return p in s.cmdtxt

# ---------------- защита ----------------
def harvest(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and k in ("path", "local_path", "dir", "model_path", "file", "gguf", "weights"): out.add(v)
            harvest(v, out)
    elif isinstance(o, list):
        for v in o: harvest(v, out)
    elif isinstance(o, str):
        if " " not in o and len(o) < 400 and ("/" in o) and (o.startswith(("/", "models/")) or o.lower().endswith(WEIGHT_EXT)): out.add(o)
def env_values(txt, out):
    for l in txt.splitlines():
        if "=" not in l or l.lstrip().startswith("#"): continue
        k, v = l.split("=", 1)
        if not sec_ok(k): continue                      # секретные ЗНАЧЕНИЯ не читаем
        for x in v.strip().strip("'\"").split(":"):
            if x.startswith(("/", "models/")) and " " not in x: out.add(x)

class Guard:
    def __init__(s, cfg):
        s.cfg = cfg; s.src = []; s.map_ok = False; s.names = set(); s.map_live = 0; s.mapped = set(); s.corpus = ""; s.mapped_n = 0
        strs = set()
        for c in (R + "/control_repo/deploy/model_map.json", R + "/model_map.json", ST + "/model_map.json"):
            j = jload(c, None)
            if isinstance(j, list) and len(j) >= 3:
                harvest(j, strs); s.map_ok = True; s.mapped_n = len(j); s.src.append(c.replace(R + "/", ""))
                for e in j:
                    if isinstance(e, dict):
                        for k in ("name", "fn_role"):
                            if isinstance(e.get(k), str) and len(e[k]) >= 3: s.names.add(e[k])
                break
        for c in (R + "/control_repo/deploy/model_pins.json", ST + "/cpu_roles.json", ST + "/consolidated_roles.json", ST + "/integration_report.json",
                  ST + "/gpu_ondemand.json", ST + "/nox_compute.env", ST + "/nox_gpu_ondemand.env") + tuple(glob.glob(ST + "/*roles*.json")) + tuple(glob.glob(ST + "/hot*.json")) + tuple(cfg["extra_protect_files"]):
            if not os.path.isfile(c) or not sec_ok(os.path.basename(c)): continue
            try:
                t = open(c, encoding="utf-8", errors="replace").read(8_000_000)
                if c.endswith(".json"): harvest(json.loads(t), strs)
                else: env_values(t, strs)
                s.src.append(c.replace(R + "/", ""))
            except Exception: pass
        for x in strs:
            p = x if x.startswith("/") else R + "/" + x
            q = rp(p); s.mapped.add(q)
            if q.lower().endswith(WEIGHT_EXT):
                par = os.path.dirname(q); rel = os.path.relpath(par, R + "/models") if under(par, R + "/models") else ".."
                if not rel.startswith("..") and rel != "." and rel.count("/") >= 1: s.mapped.add(par)       # защита каталога файла-веса (шарды), но не самого models/ и не его детей 1-го уровня
        s.map_live = sum(1 for m in s.mapped if os.path.lexists(m))
        base = ["control_repo", "state", "ops", "venv", "agent", "webserve", "pub", "memory", "mem", "selfwork", "control_reports"] + ["M%d" % i for i in range(8)]
        s.roots = {rp(R + "/" + b) for b in base} | {rp(x) for x in cfg["extra_protect"]}
        s.fixed = {rp(x) for x in (R, R + "/models", HOME, TMP, SHM, "/", "/tmp", "/dev/shm", "/workspace", R + "/logs", R + "/control_reports")}
        s.allowed = [rp(x) for x in (R, TMP, SHM, HOME + "/.cache", HOME + "/.npm", HOME + "/.triton", "/var/crash", "/var/lib/systemd/coredump")]
        txt = []
        cf = glob.glob("/etc/supervisor/**/*.conf", recursive=True) + glob.glob("/etc/supervisord.d/*") + glob.glob(R + "/ops/*.conf") + glob.glob(R + "/ops/*.env") + glob.glob(R + "/ops/*.sh")
        for c in cf:
            if not sec_ok(os.path.basename(c)): continue
            try: txt.append(open(c, encoding="utf-8", errors="replace").read(1_000_000))
            except Exception: pass
        s.corpus = "\n".join(txt)
    def allowed_base(s, q): return any(under(q, a) for a in s.allowed)
    def is_mapped(s, q):
        if any(under(q, m) or under(m, q) for m in s.mapped): return True
        parts = set(q.split("/")); return bool(s.names & parts)
    def protected(s, p, kind="x", exempt=False):
        """-> причина защиты или None. kind: x (по умолч.), regen (__pycache__), partial (недокачка внутри мапнутого каталога)"""
        q = rp(p)
        if q in s.fixed: return "корень/служебный каталог"
        if not s.allowed_base(q): return "вне разрешённых баз"
        if DRAW_RX.search(q[len(R):] if under(q, R) else q): return "рисование (flux/diffusion)"
        if MEM_RX.search(q): return "память M0-M7"
        for r in s.roots:
            if exempt: break
            if under(q, r):
                if kind == "regen" and not under(q, rp(R + "/state")): continue
                return "код/состояние НОКС (%s)" % os.path.relpath(r, R)
            if under(r, q): return "содержит защищённое (%s)" % os.path.relpath(r, R)
        if kind == "partial":
            if q in s.mapped: return "в model_map/манифесте ролей"
        elif s.is_mapped(q): return "в model_map/манифесте ролей"
        return None
    def referenced(s, q, pr):
        b = os.path.basename(q)
        if q in s.corpus or (len(b) >= 8 and b in s.corpus): return "упомянут в supervisor/ops конфигах"
        if pr.in_cmd(q) or (len(b) >= 8 and pr.in_cmd(b)): return "упомянут в командной строке процесса"
        return None

# ---------------- файловые утилиты ----------------
def sz(p):
    try:
        if os.path.islink(p) or os.path.isfile(p): return os.lstat(p).st_size
        t = 0
        for dp, dn, fn in os.walk(p):
            chk()
            for f in fn:
                try: t += os.lstat(os.path.join(dp, f)).st_size
                except OSError: pass
        return t
    except OSError: return 0
def nfiles(p):
    if os.path.islink(p) or os.path.isfile(p): return 1
    return sum(len(fn) for _, _, fn in os.walk(p))
def newest(p, cap=20000):
    try: m = os.lstat(p).st_mtime
    except OSError: return time.time()
    if os.path.isdir(p) and not os.path.islink(p):
        n = 0
        for dp, dn, fn in os.walk(p):
            for f in fn + dn:
                n += 1
                if n > cap: return time.time()
                try: m = max(m, os.lstat(os.path.join(dp, f)).st_mtime)
                except OSError: pass
    return m
def sha256(p):
    h = hashlib.sha256()
    try:
        with open(p, "rb") as f:
            for c in iter(lambda: f.read(8 << 20), b""): chk(); h.update(c)
    except OSError: return None
    return h.hexdigest()
def is_core(p):
    try:
        with open(p, "rb") as f: h = f.read(18)
        return h[:4] == b"\x7fELF" and struct.unpack("<H", h[16:18])[0] == 4
    except Exception: return False
def broken_weight(p):
    """-> причина или None. Только то, в чём уверены (safetensors-заголовок, GGUF-магия, нулевой размер)."""
    try:
        s = os.lstat(p).st_size
        if s == 0: return "нулевой размер"
        low = p.lower()
        if low.endswith(".safetensors"):
            with open(p, "rb") as f:
                h = f.read(8)
                if len(h) < 8: return "safetensors короче заголовка"
                n = struct.unpack("<Q", h)[0]
                if n > 100_000_000 or 8 + n > s: return "safetensors: заголовок вне файла (обрезан)"
                hd = json.loads(f.read(n).decode("utf-8"))
            end = max([v["data_offsets"][1] for k, v in hd.items() if k != "__metadata__"] or [0])
            if 8 + n + end != s: return "safetensors: размер %d != ожидаемому %d (недокачан)" % (s, 8 + n + end)
        elif low.endswith(".gguf"):
            with open(p, "rb") as f:
                if f.read(4) != b"GGUF": return "gguf: нет магии GGUF"
    except Exception as e: return "нечитаем (%s)" % type(e).__name__
    return None
def walk(top, prune=(), cnt=None):
    for dp, dn, fn in os.walk(top):
        chk()
        dn[:] = [d for d in dn if d not in prune and not os.path.islink(os.path.join(dp, d))]
        if cnt is not None:
            cnt[0] += len(fn) + len(dn)
            if cnt[0] > cnt[1]: raise Deadline()
        yield dp, dn, fn

# ---------------- манифест ----------------
class Manifest:
    def __init__(s): s.p = MANDIR + "/%s.jsonl" % time.strftime("%Y%m%d", time.gmtime()); s.ok = True
    def commit(s, rows):
        """записать строки + fsync. False => НИЧЕГО не удалять."""
        try:
            with open(s.p, "a", encoding="utf-8") as f:
                for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush(); os.fsync(f.fileno())
            return True
        except Exception as e: log("манифест не записан: %s" % e); s.ok = False; return False

# ---------------- кандидаты ----------------
class C:
    def __init__(s, tier, cls, path, nbytes, why, op="rm", **kw):
        s.tier = tier; s.cls = cls; s.path = path; s.bytes = nbytes; s.why = why; s.op = op; s.kw = kw
        s.status = "plan"; s.note = ""; s.sha = None; s.freed = 0

class Scan:
    """один проход инвентаризации; единый обход models/"""
    def __init__(s, cfg, guard, pr):
        s.cfg = cfg; s.g = guard; s.pr = pr; s.cnt = [0, cfg["walk_limit_files"]]
        s.partials = []; s.weights = []; s.hubs = []; s.shm_off = []; s.quar = []; s.notes = []
    def scan_models(s):
        M = R + "/models"
        if not os.path.isdir(M): return
        for dp, dn, fn in walk(M, prune=(".git",), cnt=s.cnt):
            for f in fn:
                p = os.path.join(dp, f); low = f.lower()
                try: st = os.lstat(p)
                except OSError: continue
                if os.path.islink(p): continue
                if low.endswith(PARTIAL_EXT) or (low.endswith(".lock") and "/.cache/" in p): s.partials.append((p, st.st_size, st.st_mtime))
                elif low.endswith(WEIGHT_EXT) and "/.cache/huggingface/" not in p: s.weights.append((p, st.st_size, st.st_mtime, st.st_nlink))
        for q in glob.glob(M + "/_to_delete") + glob.glob(M + "/*/_to_delete"): s.quar.append(q)
        for q in glob.glob(M + "/shm_offload/orphans/*"): s.shm_off.append(q)
        for hub in (R + "/.cache/huggingface/hub", HOME + "/.cache/huggingface/hub"):
            for m in glob.glob(hub + "/models--*"): s.hubs.append(m)

def classes_tier1(cfg, g, pr, scan, st):
    """-> список (имя_класса, [C...]) в порядке приоритета (безопаснее/дешевле раньше)"""
    out = []; mn = cfg["min_age_s"]; t = time.time()
    # 1 недокачки + битые шарды неучтённых весов
    L = []
    for p, s_, mt in scan.partials:
        mapped_inside = g.is_mapped(rp(p))
        age_need = cfg["partial_mapped_min_age_h"] * 3600 if mapped_inside else mn
        if t - mt < age_need: continue
        L.append(C(1, "partial", p, s_, "недокачка/tmp загрузки", kind="partial", weight=True))
    for p, s_, mt, nl in scan.weights:
        if t - mt < cfg["broken_min_age_h"] * 3600: continue
        why = broken_weight(p)
        if not why: continue
        if g.is_mapped(rp(p)):
            st.proposals.append({"kind": "broken_mapped", "path": p, "bytes": s_, "reason": "битый шард МАПНУТОЙ модели (%s): не удаляю, нужна перекачка" % why}); continue
        if nl > 1: continue
        L.append(C(1, "broken", p, s_, "битый шард неучтённого веса: " + why, weight=True))
    # SHM-недокачки
    for pat in (SHM + "/*.part", SHM + "/*.incomplete", SHM + "/*.tmp", SHM + "/nox_cache/**/*.incomplete", SHM + "/nox_cache/**/*.part", SHM + "/nox_cache/**/*.tmp"):
        for p in glob.glob(pat, recursive=True):
            try: mt = os.lstat(p).st_mtime; s_ = os.lstat(p).st_size
            except OSError: continue
            if os.path.isfile(p) and not os.path.islink(p) and t - mt >= mn: L.append(C(1, "partial", p, s_, "недокачка/tmp в /dev/shm", kind="partial", weight=True, ram=True))
    out.append(("недокачки и битые шарды", L))
    # 2 core-dumps
    L = []
    cand = []
    for base, depth in ((R, 2), (TMP, 2), ("/var/crash", 1), ("/var/lib/systemd/coredump", 1), (R + "/logs", 1)):
        if not os.path.isdir(base): continue
        b0 = base.rstrip("/").count("/")
        for dp, dn, fn in walk(base, prune=(".git", "models", "venv", "control_repo", "node_modules", "state"), cnt=scan.cnt):
            if dp.rstrip("/").count("/") - b0 >= depth: dn[:] = []
            for f in fn:
                if re.fullmatch(r"core(\.\d+)?|vgcore\.\d+|core\.[A-Za-z0-9_-]+\.\d+", f): cand.append(os.path.join(dp, f))
    for p in set(cand):
        try: s_ = os.lstat(p).st_size
        except OSError: continue
        if is_core(p) and not os.path.islink(p) and t - os.lstat(p).st_mtime >= mn: L.append(C(1, "core", p, s_, "core-dump (ELF ET_CORE)"))
    out.append(("core-dumps", L))
    # 3 кэши pip/npm/hf/torch
    L = []
    def children(d, why, skip=()):
        if not os.path.isdir(d) or os.path.islink(d): return
        for c in sorted(glob.glob(d + "/*") + glob.glob(d + "/.[!.]*")):
            if os.path.basename(c) in skip: continue
            L.append(C(1, "cache", c, -1, why, lazy=True))
    for h in {HOME, R}:
        children(h + "/.cache/pip", "pip-кэш"); children(h + "/.npm/_cacache", "npm-кэш"); children(h + "/.triton/cache", "triton-кэш")
        children(h + "/.cache/huggingface/xet", "hf xet-кэш"); children(h + "/.cache/huggingface/downloads", "hf downloads tmp"); children(h + "/.cache/huggingface/datasets", "hf datasets-кэш")
    for pat in ("torchinductor_*", "triton*", "pip-*", "npm-*"):
        for p in glob.glob(TMP + "/" + pat):
            if os.path.isdir(p) and not os.path.islink(p) and os.lstat(p).st_uid == os.getuid(): L.append(C(1, "cache", p, -1, "torch/pip/npm tmp-кэш", lazy=True))
    for p in glob.glob(SHM + "/torchinductor_*") + glob.glob(SHM + "/triton*"):
        if os.path.isdir(p) and not os.path.islink(p): L.append(C(1, "cache", p, -1, "compile-кэш в /dev/shm", lazy=True, ram=True))
    for hub in (R + "/.cache/huggingface/hub", HOME + "/.cache/huggingface/hub"):                    # сироты-blobs без ссылок из snapshots
        for m in glob.glob(hub + "/models--*"):
            ref = set()
            for dp, _, fn in os.walk(m + "/snapshots"):
                for f in fn:
                    try: ref.add(rp(os.path.join(dp, f)))
                    except Exception: pass
            for b in glob.glob(m + "/blobs/*"):
                if rp(b) not in ref and os.path.isfile(b) and not b.endswith(".incomplete"): L.append(C(1, "cache", b, -1, "HF blob-сирота (нет ссылок из snapshots)", lazy=True, weight=True))
    out.append(("кэши pip/npm/hf/torch", L))
    # 4 __pycache__ / *.pyc
    L = []
    for dp, dn, fn in walk(R, prune=(".git", "models", "node_modules", "_to_delete", "state"), cnt=scan.cnt):
        if os.path.basename(dp) == "__pycache__":
            L.append(C(1, "pycache", dp, -1, "__pycache__", lazy=True, regen=True)); dn[:] = []; continue
        for f in fn:
            if f.endswith(".pyc") and os.path.basename(dp) != "__pycache__": L.append(C(1, "pycache", os.path.join(dp, f), -1, "*.pyc", lazy=True, regen=True))
    out.append(("__pycache__/*.pyc", L))
    # 5 /tmp мусор
    L = []; cut = t - cfg["tmp_age_h"] * 3600
    for p in glob.glob(TMP + "/*"):
        try:
            if os.path.islink(p) or not (os.path.isfile(p) or os.path.isdir(p)) or os.lstat(p).st_uid != os.getuid(): continue
            b = os.path.basename(p)
            if b.startswith(".") or re.search(r"nxt|control_repo|nox|sock|\.lock$|ssh|tmux|playwright|pytest|\.X11|systemd|supervisor|claude|ccr|lymph|pip-|npm-|node-compile|torchinductor|triton", b, re.I): continue
            if newest(p) < cut: L.append(C(1, "tmp", p, -1, "/tmp мусор > %dч (по самому свежему файлу дерева)" % cfg["tmp_age_h"], lazy=True))
        except OSError: pass
    out.append(("/tmp-мусор", L))
    # 6 ротированные логи + 7 раздутые активные
    L = []; L2 = []; cutl = t - cfg["rotated_log_days"] * 86400
    for d in (LG, R + "/agent/out"):
        if not os.path.isdir(d): continue
        for f in os.listdir(d):
            p = d + "/" + f
            if not os.path.isfile(p) or os.path.islink(p): continue
            s_ = os.lstat(p).st_size; mt = os.lstat(p).st_mtime
            if f.startswith("nox_lymph"): continue
            if re.search(r"\.(gz|old|bz2|xz)$|\.(log|err|out|txt)\.\d+$|\.\d+$", f) and mt < cutl: L.append(C(1, "logrot", p, s_, "ротированный лог > %d сут" % cfg["rotated_log_days"]))
            elif re.search(r"\.(log|err|out)$", f) and s_ > cfg["log_max_mb"] * 1e6:
                keep = int(cfg["log_keep_tail_mb"] * 1e6); L2.append(C(1, "logtrunc", p, max(0, s_ - keep), "раздутый лог %.0f МБ -> хвост %.1f МБ" % (s_ / 1e6, cfg["log_keep_tail_mb"]), op="truncate", keep=keep, size=s_))
    out.append(("ротированные логи", L)); out.append(("усечение раздутых логов", L2))
    # 8 control_reports сверх N
    L = []; KEEP = re.compile(r"^(lymph|channels|bridge_|mem_arch|chain_up)|\.hb$|heartbeat|manifest|receipt|proof|evidence|accepted|acceptance|combank|rollback|source_sha|verification", re.I)
    if os.path.isdir(CR):
        fs = [CR + "/" + f for f in os.listdir(CR) if os.path.isfile(CR + "/" + f) and not os.path.islink(CR + "/" + f)]
        fs.sort(key=lambda x: os.lstat(x).st_mtime, reverse=True)
        for p in fs[cfg["keep_reports"]:]:
            b = os.path.basename(p)
            if KEEP.search(b) or t - os.lstat(p).st_mtime < cfg["report_min_age_h"] * 3600: continue
            L.append(C(1, "reports", p, os.lstat(p).st_size, "control_reports старше последних %d" % cfg["keep_reports"]))
    out.append(("старые control_reports", L))
    # 9 Снимки и бэкапы: ТОЛЬКО ПРЕДЛОЖЕНИЯ, а не возрастное удаление.
    # Возраст и количество копий не доказывают их воспроизводимость.
    # S03, исходные проекты, чекпойнты обучения и состояния владельца
    # нельзя удалять без подтверждённого источника восстановления.
    L = []; fam = {}
    for d in [R + "/backups", R + "/backup", R + "/_backup", R + "/ops/backup"] + list(cfg["backup_dirs"]):
        if not os.path.isdir(d): continue
        for f in os.listdir(d):
            p = d + "/" + f
            if os.path.islink(p): continue
            key = (d, re.sub(r"\d{4}[-_]?\d{2}[-_]?\d{2}([-_T ]?\d{2}[:_-]?\d{2}([:_-]?\d{2})?)?|\d{8,}", "*", f))
            fam.setdefault(key, []).append(p)
    for key, ps in fam.items():
        ps.sort(key=lambda x: os.lstat(x).st_mtime, reverse=True)
        for p in ps[cfg["keep_backups"]:]:
            if t - os.lstat(p).st_mtime < cfg["backup_min_age_h"] * 3600: continue
            st.proposals.append({
                "kind": "old_backup_requires_recovery_proof",
                "path": p, "bytes": sz(p),
                "reason": "лишняя копия по количеству/возрасту; удаление только после внешней независимой проверки восстановимости или точного воспроизводимого источника",
            })
    out.append(("старые бэкапы (только список кандидатов)", L))
    # 10 пустые каталоги
    L = []; planned = set()
    for base in (R + "/models", R + "/tmp", R + "/downloads", R + "/.cache", HOME + "/.cache"):
        if not os.path.isdir(base): continue
        for dp, dn, fn in os.walk(base, topdown=False):
            chk()
            if dp == base or os.path.islink(dp): continue
            try:
                ch = os.listdir(dp)       # «пуст», если все дети — тоже пустые каталоги, уже внесённые в план (идут снизу вверх)
                if all(os.path.join(dp, x) in planned for x in ch) and t - os.lstat(dp).st_mtime >= mn and os.path.basename(dp) not in ("shm_offload", "orphans", "_to_delete", "models"):
                    planned.add(dp); L.append(C(1, "emptydir", dp, 0, "пустой каталог", op="rmdir"))
            except OSError: pass
    out.append(("пустые каталоги", L))
    return out

def tier2_and_3(cfg, g, pr, scan, st):
    """-> (T2 список C, предложения дописываются в st.proposals)"""
    T2 = []; big = cfg["big_mb"] * 1e6; t = time.time()
    if not g.map_ok:
        st.warn.append("model_map.json не найден/слишком мал (<3 записей) -> «неучтённость» недоказуема: Уровни 2/3 по весам ОТКЛЮЧЕНЫ"); return T2
    if g.map_live == 0:
        st.warn.append("ни один путь из model_map не существует на этом сервере (иной layout?) -> Уровни 2/3 по весам ОТКЛЮЧЕНЫ"); return T2
    groups = {}
    for p, s_, mt, nl in scan.weights: groups.setdefault(os.path.dirname(p), []).append((p, s_, mt, nl))
    for d, ws in groups.items():
        un = []
        for w in ws:
            q = rp(w[0])
            if g.is_mapped(q) or g.protected(w[0]): continue
            if "/shm_offload/orphans/" in q or "/_to_delete" in q: continue
            un.append(w)
        if not un: continue
        tot = sum(w[1] for w in un)
        if tot > big or any(w[1] > big for w in un):
            for w in un: st.proposals.append({"kind": "unmapped_big", "path": w[0], "bytes": w[1], "mtime": w[2], "reason": "немапнутый вес, группа каталога %.0f МБ > порога %d МБ: решение владельца" % (tot / 1e6, cfg["big_mb"])})
            continue
        for p, s_, mt, nl in un:
            if nl > 1: continue
            if t - mt < cfg["tier2_min_age_h"] * 3600: continue
            T2.append(C(2, "orphan_weight", p, s_, "немапнутый вес-сирота (нет в model_map/манифесте ролей)", mtime=mt, size=s_))
    # /dev/shm сироты: вес вне корней моделей (/dev/shm/nox, /dev/shm/nox_cache)
    twins = {}
    shw = []
    if os.path.isdir(SHM):
        for dp, dn, fn in walk(SHM, prune=("nox", "nox_cache"), cnt=scan.cnt):
            for f in fn:
                if f.lower().endswith(WEIGHT_EXT):
                    p = os.path.join(dp, f)
                    try: stt = os.lstat(p)
                    except OSError: continue
                    if not os.path.islink(p) and t - stt.st_mtime >= cfg["shm_orphan_min_age_h"] * 3600: shw.append((p, stt.st_size, stt.st_mtime))
    if shw:
        bysz = {}
        for p, s_, mt, nl in scan.weights: bysz.setdefault(s_, []).append(p)
        for p, s_, mt in shw:
            cands = bysz.get(s_, [])
            if cands: T2.append(C(2, "shm_orphan", p, s_, "веса-сирота в /dev/shm; побайтный двойник на диске проверяется перед удалением", mtime=mt, size=s_, twins=cands, ram=True))
            else: st.proposals.append({"kind": "shm_only_copy", "path": p, "bytes": s_, "reason": "вес в /dev/shm без копии на диске (ЕДИНСТВЕННАЯ копия): сначала на диск (mem_arch), потом решать"})
    # Уровень 3: прочее крупное
    for q in scan.shm_off:
        s_ = sz(q); st.proposals.append({"kind": "shm_offload_orphan", "path": q, "bytes": s_, "reason": "DISK-ORPHANS (переехал из /dev/shm): нужен ли по карте ролей решает владелец"})
    for q in scan.quar:
        st.proposals.append({"kind": "old_quarantine", "path": q, "bytes": sz(q), "reason": "карантин прежней чистки (disk_cleanup): подтверждённое освобождение — шаг владельца по state/disk_cleanup_manifest.tsv"})
    for m in scan.hubs:
        s_ = sz(m)
        if s_ > big and not pr.is_open(rp(m)): st.proposals.append({"kind": "hf_hub_model", "path": m, "bytes": s_, "reason": "модель в HF-хабе (перекачиваема); не в model_map"})
    return T2

# ---------------- состояние прохода ----------------
class State:
    def __init__(s): s.proposals = []; s.warn = []; s.err = []; s.skipped = {}; s.rows = []; s.ram_freed = 0
    def skip(s, why): s.skipped[why] = s.skipped.get(why, 0) + 1

def dedupe_proposals(cfg, g, pr, scan, st):
    """дубли весов (одинаковые размер+sha, не хардлинки) — только предложение; sha кэшируется между проходами, бюджет sha_budget_gb"""
    cache = jload(SHACACHE, {}); budget = [cfg["sha_budget_gb"] * 1e9]; dmin = cfg["dup_min_mb"] * 1e6; by = {}
    for p, s_, mt, nl in scan.weights:
        if s_ >= dmin and nl == 1: by.setdefault(s_, []).append((p, mt))
    def get_sha(p, size, mt):
        c = cache.get(p)
        if c and c.get("size") == size and c.get("mtime") == mt: return c["sha"]
        if budget[0] < size: return None
        h = sha256(p)
        if h: cache[p] = {"size": size, "mtime": mt, "sha": h}; budget[0] -= size
        return h
    try:
        for size, ps in by.items():
            if len(ps) < 2: continue
            shs = {}
            for p, mt in ps:
                h = get_sha(p, size, mt)
                if h: shs.setdefault(h, []).append(p)
            for h, same in shs.items():
                if len(same) < 2: continue
                same.sort(key=lambda x: (0 if g.is_mapped(rp(x)) else 1, len(x)))
                for extra in same[1:]:
                    st.proposals.append({"kind": "duplicate", "path": extra, "bytes": size, "sha256": h, "reason": "дубль %s (sha совпал); %s" % (same[0], "МАПНУТ" if g.is_mapped(rp(extra)) else "не в карте")})
    except Deadline: st.warn.append("поиск дублей прерван дедлайном (кэш sha сохранён, продолжу в след. проходе)")
    finally: atomic(SHACACHE, json.dumps({k: v for k, v in cache.items() if os.path.exists(k)}))

def finalize_proposals(cfg, st):
    """собрать, досчитать sha (бюджет, кэш по size+mtime), записать state/lymph_proposals.json; -> items"""
    old = jload(PROP, {}); oi = {i["path"] + "|" + i["kind"]: i for i in old.get("items", [])}; cache = jload(SHACACHE, {}); items = []; seen = set()
    budget = cfg["sha_budget_gb"] * 1e9
    for pr_ in st.proposals:
        k = pr_["path"] + "|" + pr_["kind"]
        if k in seen: continue
        seen.add(k); o = oi.get(k, {}); it = dict(pr_); it["first_seen"] = o.get("first_seen", now()); it["last_seen"] = now(); it["status"] = "proposed"
        if not it.get("sha256"):
            c = cache.get(it["path"]); it["sha256"] = c["sha"] if c and c.get("size") == it.get("bytes") else (o.get("sha256") if o.get("bytes") == it.get("bytes") else None)
        items.append(it)
    items.sort(key=lambda x: -x.get("bytes", 0)); ch = False
    for it in items:                                            # sha для крупных предложений — постепенно
        if it.get("sha256") or not os.path.isfile(it["path"]) or os.path.islink(it["path"]): continue
        try: s_ = os.lstat(it["path"])
        except OSError: continue
        if s_.st_size > budget: continue
        h = sha256(it["path"])
        if h: it["sha256"] = h; cache[it["path"]] = {"size": s_.st_size, "mtime": s_.st_mtime, "sha": h}; budget -= s_.st_size; ch = True
    if ch: atomic(SHACACHE, json.dumps({k: v for k, v in cache.items() if os.path.exists(k)}))
    atomic(PROP, json.dumps({"ts": now(), "note": "ПРЕДЛОЖЕНИЯ владельцу (Уровень 3). Лимфа НИЧЕГО из этого не удаляет. sha256=null — ещё не посчитан (досчитывается постепенно, бюджет sha_budget_gb за проход).",
                             "count": len(items), "bytes_total": sum(i.get("bytes", 0) for i in items), "items": items}, ensure_ascii=False, indent=1))
    return items

def recheck_tier2(c, cfg, st):
    """ВТОРАЯ независимая сверка прямо перед rm: свежие карта/конфиги/сканирование /proc, тот же размер/mtime."""
    g2 = Guard(cfg); pr2 = Procs(); q = rp(c.path)
    if not g2.map_ok: return "карта пропала"
    if cfg["require_full_proc_view"] and pr2.blind: return "слепой /proc (%d процессов недоступны)" % pr2.blind
    if not g2.allowed_base(q): return "вне разрешённых баз"
    if c.cls == "orphan_weight":
        r = g2.protected(c.path)
        if r: return "защищён: " + r
    if pr2.is_open(q): return "открыт процессом"
    r = g2.referenced(q, pr2)
    if r: return r
    try:
        s = os.lstat(c.path)
        if s.st_size != c.kw["size"] or s.st_mtime != c.kw["mtime"] or s.st_nlink > 1 or os.path.islink(c.path): return "файл изменился"
    except OSError: return "файл исчез"
    return None

def do_remove(c):
    if c.op == "rmdir": os.rmdir(c.path)
    elif c.op == "rmtree": shutil.rmtree(c.path)
    elif c.op == "truncate":
        with open(c.path, "r+b") as f:
            f.seek(0, 2); size = f.tell(); keep = min(c.kw["keep"], size); f.seek(size - keep); tail = f.read(keep)
            f.seek(0); f.write(tail); f.truncate(keep); f.flush(); os.fsync(f.fileno())
    else:
        if os.path.isdir(c.path) and not os.path.islink(c.path): shutil.rmtree(c.path)
        else: os.remove(c.path)

def gate_tier1(c, cfg, g, pr, st):
    q = rp(c.path)
    if not os.path.lexists(c.path): return "исчез"
    kind = "regen" if c.kw.get("regen") else ("partial" if c.kw.get("kind") == "partial" else "x")
    r = g.protected(c.path, kind, exempt=c.cls in ("logrot", "logtrunc", "reports"))
    if r: return "защищён: " + r
    if c.op == "truncate":
        for pid, fl in pr.holders(q):
            if fl is None or not (fl & 0o2000): return "писатель pid %d без O_APPEND (риск дыр)" % pid
    elif pr.is_open(q): return "открыт процессом"
    if c.cls == "broken":
        r = g.referenced(q, pr)
        if r: return r
    return None

class Run:
    def __init__(s, cfg, live, g, pr0):
        s.cfg = cfg; s.live = live; s.g = g; s.pr = pr0; s.man = Manifest(); s.st = State(); s.res = []; s.tier_bytes = {1: 0, 2: 0, 3: 0}; s.ram = 0
        s.d0 = disk(R); s.sim_need = None; s.sim_cum = 0
    def need(s):
        d = disk(R); return d["used"] - s.cfg["target_pct"] / 100.0 * (d["used"] + d["avail"])
    def tier1_class(s, name, cands, planned_total):
        rows = []; done = 0; fb = 0; pn = 0; pb = 0; items = []
        try:
            for c in sorted(cands, key=lambda x: -(x.bytes if x.bytes >= 0 else 0)):
                chk()
                if c.bytes < 0: c.bytes = sz(c.path) if os.path.lexists(c.path) else 0
                why = gate_tier1(c, s.cfg, s.g, s.pr, s.st)
                if why: c.status = "skip"; c.note = why; s.st.skip(c.cls + ": " + why.split(":")[0].split("(")[0].strip()); continue
                nd = c.kw.get("ram") or c.cls == "emptydir"
                if not nd and ((s.live and s.need() <= 0) or (not s.live and s.sim_need is not None and s.sim_cum >= s.sim_need)):
                    c.status = "not_needed"; c.note = "цель %d%% достигнута" % s.cfg["target_pct"]; continue
                pn += 1; pb += c.bytes; items.append(c)
                if not s.live:
                    c.status = "would"; s.sim_cum += 0 if c.kw.get("ram") else c.bytes; continue
                row = {"ts": now(), "tier": 1, "op": c.op, "path": c.path, "realpath": rp(c.path), "bytes": c.bytes, "files": nfiles(c.path) if c.op != "truncate" else 1, "class": c.cls,
                       "reason": c.why, "sha256": None, "mode": "LIVE", "pid": os.getpid()}
                if c.kw.get("weight") or c.cls == "broken":
                    if c.cls in ("broken",) or (os.path.isfile(c.path) and c.bytes <= 256 << 20):
                        row["sha256"] = sha256(c.path) if os.path.isfile(c.path) else None
                        if row["sha256"] is None and os.path.isfile(c.path): c.status = "skip"; c.note = "sha не посчитан -> не удаляю"; s.st.skip("sha не посчитан"); continue
                    else: row["sha256"] = "-"; row["sha_note"] = "файл > 256 МБ недокачка/blob: sha не считается, размер и путь записаны"
                c.sha = row["sha256"]
                if not s.man.commit([row]): c.status = "skip"; c.note = "манифест не записан"; s.st.skip("манифест не записан"); continue
                try:
                    do_remove(c); c.status = "done"; done += 1
                    gain = c.bytes if not c.kw.get("ram") else 0
                    c.freed = gain
                    if c.kw.get("ram"): s.ram += c.bytes
                    else: fb += c.bytes
                except Exception as e: c.status = "err"; c.note = str(e)[:80]; s.st.err.append("%s: %s" % (c.path, c.note))
        finally:
            s.res.append({"tier": 1, "name": name, "plan_n": pn, "plan_b": pb, "done_n": done, "done_b": fb, "items": items, "cands": cands})
    def tier2(s, T2):
        pn = 0; pb = 0; done = 0; fb = 0; items = []
        blind = s.pr.blind and s.cfg["require_full_proc_view"]
        try:
            for c in sorted(T2, key=lambda x: (x.cls != "shm_orphan", -x.bytes)):          # RAM-копии первыми (двойник на диске ещё на месте)
                chk(); q = rp(c.path)
                if not os.path.lexists(c.path): continue
                if blind: c.status = "skip"; c.note = "слепой /proc"; s.st.skip("T2: слепой /proc (%d)" % s.pr.blind); continue
                ram = c.cls == "shm_orphan"
                if c.cls == "orphan_weight":
                    r = s.g.protected(c.path) or s.g.referenced(q, s.pr)
                    if r: c.status = "skip"; c.note = r; s.st.skip("T2: " + str(r).split("(")[0]); continue
                if s.pr.is_open(q): c.status = "skip"; c.note = "открыт процессом"; s.st.skip("T2: открыт"); continue
                if not ram and ((s.live and s.need() <= 0) or (not s.live and s.sim_need is not None and s.sim_cum >= s.sim_need)): c.status = "not_needed"; c.note = "цель достигнута"; continue
                pn += 1; pb += c.bytes; items.append(c)
                if not s.live: c.status = "would"; s.sim_cum += 0 if ram else c.bytes; continue
                sha_ = sha256(c.path)                                               # 1) sha256
                if not sha_: c.status = "skip"; c.note = "sha не посчитан"; s.st.skip("T2: sha не посчитан"); continue
                twin = None
                if ram:                                                              # двойник на диске: размер уже совпал; нужен совпавший sha
                    for tp in c.kw["twins"]:
                        if sha256(tp) == sha_: twin = tp; break
                    if not twin: c.status = "skip"; c.note = "побайтного двойника на диске нет -> единственная копия"; s.st.skip("T2: нет двойника"); s.st.proposals.append({"kind": "shm_only_copy", "path": c.path, "bytes": c.bytes, "sha256": sha_, "reason": "в /dev/shm, на диске побайтной копии нет (единственная копия)"}); continue
                row = {"ts": now(), "tier": 2, "op": "rm", "path": c.path, "realpath": q, "bytes": c.bytes, "files": 1, "class": c.cls, "reason": c.why, "sha256": sha_,
                       "mtime": c.kw["mtime"], "disk_twin": twin, "checks": ["не в model_map/pins/manifest ролей", "не открыт (/proc fd+maps)", "не в cmdline/supervisor-конфигах", "sha256", "вторая сверка перед rm"],
                       "mode": "LIVE", "pid": os.getpid(), "state": "PRE-DELETE"}
                if not s.man.commit([row]): c.status = "skip"; c.note = "манифест не записан"; s.st.skip("манифест не записан"); continue   # 2) манифест fsync
                r2 = recheck_tier2(c, s.cfg, s.st)                                                                                      # 3) двойная сверка
                if r2:
                    c.status = "skip"; c.note = "вторая сверка: " + r2; s.st.skip("T2: 2-я сверка " + r2.split("(")[0]); s.man.commit([{"ts": now(), "tier": 2, "path": c.path, "sha256": sha_, "state": "ABORTED", "why": r2}]); continue
                if twin and sha256(twin) != sha_: c.status = "skip"; c.note = "двойник изменился"; s.st.skip("T2: двойник изменился"); continue
                try:
                    os.remove(c.path); c.status = "done"; done += 1; c.sha = sha_
                    if ram: s.ram += c.bytes
                    else: fb += c.bytes
                    c.freed = 0 if ram else c.bytes
                    s.man.commit([{"ts": now(), "tier": 2, "path": c.path, "sha256": sha_, "bytes": c.bytes, "state": "DELETED"}])
                except Exception as e: c.status = "err"; c.note = str(e)[:80]; s.st.err.append("%s: %s" % (c.path, c.note))
        finally:
            s.res.append({"tier": 2, "name": "немапнутые веса-сироты и /dev/shm-сироты", "plan_n": pn, "plan_b": pb, "done_n": done, "done_b": fb, "items": items, "cands": T2})

# ---------------- отчёт ----------------
def build_report(cfg, notes, run, d0, d1, mode, reason, active, elapsed, timeout, props, shm, proc_blind, g):
    top = cfg["report_top"]; L = []
    L.append("=== NOX LYMPH (ЛИМФА) %s ===" % now())
    L.append("РЕЖИМ: %s  | причина: %s" % (mode, reason))
    L.append("диск %s: занято %.1f%% (%.1f ГБ своб. из %.0f) -> после: %.1f%% (%.1f ГБ своб.)  | пороги: старт %s%%, цель %s%%, тревога %s%%" % (
        R, d0["pct"], gb(d0["avail"]), gb(d0["total"]), d1["pct"], gb(d1["avail"]), cfg["start_clean_pct"], cfg["target_pct"], cfg["hard_warn_pct"]))
    if shm: L.append("/dev/shm: занято %.1f%% (%.1f из %.0f ГБ)" % (shm["pct"], gb(shm["used"]), gb(shm["total"])))
    if d1["pct"] >= cfg["hard_warn_pct"]: L.append("!!! HARD-WARN: диск %.1f%% >= %s%% — автоочистка недостаточна, нужен владелец (см. предложения Ур.3)" % (d1["pct"], cfg["hard_warn_pct"]))
    L.append("защита: map=%s (%d записей) источники защиты: %s; proc_blind=%d" % ("OK" if g.map_ok else "НЕТ", g.mapped_n, ", ".join(g.src) or "—", proc_blind))
    for n in notes + run.st.warn: L.append("ВНИМАНИЕ: " + n)
    if timeout: L.append("ВНИМАНИЕ: проход прерван дедлайном %dс — продолжу в следующем" % cfg["max_pass_s"])
    L.append("")
    tot = {1: [0, 0, 0, 0], 2: [0, 0, 0, 0]}
    for r in run.res: t_ = tot[r["tier"]]; t_[0] += r["plan_n"]; t_[1] += r["plan_b"]; t_[2] += r["done_n"]; t_[3] += r["done_b"]
    verb = "ОСВОБОЖДЕНО" if run.live else "ПЛАН (не выполнено)"
    L.append("ИТОГО  Ур.1: план %d объектов / %.2f ГБ; %s: %d / %.2f ГБ" % (tot[1][0], gb(tot[1][1]), "выполнено" if run.live else "—", tot[1][2], gb(tot[1][3])))
    L.append("       Ур.2: план %d / %.2f ГБ; %s: %d / %.2f ГБ   (RAM /dev/shm освобождено отдельно: %.2f ГБ)" % (tot[2][0], gb(tot[2][1]), "выполнено" if run.live else "—", tot[2][2], gb(tot[2][3]), gb(run.ram)))
    pb = sum(i.get("bytes", 0) for i in props)
    L.append("       Ур.3: ПРЕДЛОЖЕНО владельцу %d позиций / %.2f ГБ (state/lymph_proposals.json), авто-удаление запрещено" % (len(props), gb(pb)))
    L.append("%s на диске: %.2f ГБ (проход %.0fс)" % (verb, gb(sum(tot[k][3] for k in tot)) if run.live else gb(tot[1][1] + tot[2][1]), elapsed))
    if not run.live and active == "info": L.append("(диск ниже порога старта: план показан ИНФОРМАТИВНО — при превышении порога и enabled:true Лимфа исполнит его)")
    L.append("")
    for r in run.res:
        if not r["plan_n"] and not r["done_n"] and not any(c.status == "skip" for c in r["cands"]): continue
        L.append("--- Ур.%d  %s: план %d / %.2f ГБ, выполнено %d / %.2f ГБ ---" % (r["tier"], r["name"], r["plan_n"], gb(r["plan_b"]), r["done_n"], gb(r["done_b"])))
        for c in sorted(r["items"], key=lambda x: -x.bytes)[:top]:
            L.append("   %-8s %8.3f ГБ  %s  [%s]%s" % (c.status, gb(c.bytes), c.path, c.why, (" sha=" + str(c.sha)[:16]) if c.sha else ""))
        if len(r["items"]) > top: L.append("   … ещё %d" % (len(r["items"]) - top))
    L.append("")
    if run.st.skipped:
        L.append("ПРОПУЩЕНО (защита/открыто/не доказано): " + "; ".join("%s x%d" % (k, v) for k, v in sorted(run.st.skipped.items(), key=lambda x: -x[1])[:15]))
    del2 = [c for r in run.res if r["tier"] == 2 for c in r["cands"] if c.status == "done"]
    if del2:
        L.append("УРОВЕНЬ 2 — УДАЛЕНО С ДОКАЗАТЕЛЬСТВОМ (манифест state/lymph_manifest/%s):" % os.path.basename(run.man.p))
        for c in del2: L.append("   %s  %.3f ГБ  sha256=%s  причина: %s" % (c.path, gb(c.bytes), c.sha, c.why))
    L.append("")
    L.append("ПРЕДЛОЖЕНИЯ ВЛАДЕЛЬЦУ (Ур.3, топ-%d из %d):" % (min(top, len(props)), len(props)))
    for it in props[:top]: L.append("   %-18s %8.2f ГБ  %s  sha=%s  — %s" % (it["kind"], gb(it.get("bytes", 0)), it["path"], (it.get("sha256") or "pending")[:16], it["reason"][:110]))
    if run.st.err: L.append("ОШИБКИ: " + " | ".join(run.st.err[:8]))
    L.append("")
    L.append("Включить живое удаление: state/lymph.json -> \"enabled\": true (по умолчанию false = DRY-RUN). Откат: \"enabled\": false; Уровень 1 восстановим (кэши/недокачки), Уровень 2 — только перекачкой по манифесту.")
    L.append("=== конец прохода Лимфы ===")
    return "\n".join(L) + "\n"

# ---------------- проход ----------------
def run_pass(cfg, notes, force_dry, once):
    live = cfg["enabled"] and not force_dry
    mode = "LIVE" if live else "DRY-RUN"
    d0 = disk(R); shm = disk(SHM) if os.path.isdir(SHM) else None
    over = d0["pct"] >= cfg["start_clean_pct"]; shm_over = bool(shm and shm["pct"] >= cfg["shm_start_pct"])
    lst = jload(STATEF, {}); last_full = lst.get("last_full_ts", 0)
    if live:
        active = "yes" if (over or shm_over) else None
        reason = "диск %.1f%% >= старт %s%%" % (d0["pct"], cfg["start_clean_pct"]) if over else ("/dev/shm %.1f%% >= %s%%" % (shm["pct"], cfg["shm_start_pct"]) if shm_over else "")
    else:
        due = once or over or (time.time() - last_full > cfg["dryrun_rescan_s"])
        active = ("yes" if over else "info") if due else None
        reason = "dry-run (enabled=%s%s)" % (str(cfg["enabled"]).lower(), ", --dry-run" if force_dry else "")
    if not active:   # лёгкий проход: только замер
        prev = lst.get("last_report_body", "")
        d1 = d0
        t = "=== NOX LYMPH (ЛИМФА) %s ===\nРЕЖИМ: %s | ниже порога: диск %.1f%% < старт %s%% (%.1f ГБ своб.) — чистить не нужно\n%s" % (now(), mode, d0["pct"], cfg["start_clean_pct"], gb(d0["avail"]), ("--- последний полный проход (%s) ---\n%s" % (lst.get("last_full_at", "—"), prev)) if prev else "")
        atomic(REPORT, t); lst["last_light"] = now(); atomic(STATEF, json.dumps(lst)); return
    t_start = time.time(); DL[0] = t_start + cfg["max_pass_s"]; timeout = False
    g = Guard(cfg); pr = Procs()
    run = Run(cfg, live, g, pr)
    scan = Scan(cfg, g, pr)
    props_all = []; complete = False
    if not live and active == "yes": run.sim_need = max(0.0, run.need())
    try:
        scan.scan_models()
        if cfg["tier1"]:
            for name, cands in classes_tier1(cfg, g, pr, scan, run.st): run.tier1_class(name, cands, 0)
        if pr.blind and cfg["require_full_proc_view"]: run.st.warn.append("/proc: %d процессов недоступны для чтения (не root?) -> Уровень 2 отключён" % pr.blind)
        if cfg["tier2"] or cfg["tier3"]:
            T2 = tier2_and_3(cfg, g, pr, scan, run.st)
            if cfg["tier2"]: run.tier2(T2)
        if cfg["tier3"]: dedupe_proposals(cfg, g, pr, scan, run.st)
        complete = True
    except Deadline: timeout = True
    except Exception: run.st.err.append("проход: " + traceback.format_exc()[-300:].replace("\n", " ")); log("pass err " + traceback.format_exc()[-400:])
    DL[0] = time.time() + 180      # время на sha предложений и запись отчёта
    try:
        if cfg["tier3"] and complete: props_all = finalize_proposals(cfg, run.st)
        elif cfg["tier3"]: props_all = jload(PROP, {}).get("items", []); run.st.warn.append("предложения не обновлены (проход неполный) — показан прошлый список")
    except Deadline: props_all = props_all or jload(PROP, {}).get("items", [])
    d1 = disk(R)
    rep = build_report(cfg, notes, run, d0, d1, mode, reason, active, time.time() - t_start, timeout, props_all, shm, pr.blind, g)
    atomic(REPORT, rep)
    lst.update({"last_full_ts": time.time(), "last_full_at": now(), "last_report_body": "\n".join(rep.splitlines()[1:60]) + "\n", "mode": mode, "pct": d1["pct"]}); atomic(STATEF, json.dumps(lst, ensure_ascii=False))
    log("pass %s %s before=%.1f%% after=%.1f%% props=%d err=%d" % (mode, reason, d0["pct"], d1["pct"], len(props_all), len(run.st.err)))

def beat(): 
    try: atomic(HB, "alive %s pid=%d\n" % (now(), os.getpid()))
    except Exception: pass

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--once", action="store_true"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    try: os.nice(10)
    except Exception: pass
    try: subprocess.run(["ionice", "-c3", "-p", str(os.getpid())], capture_output=True, timeout=5)
    except Exception: pass
    dlock = None
    if not a.once:
        dlock = open(ST + "/lymph.lock", "w")
        try: fcntl.flock(dlock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except Exception: print("nox_lymph уже запущен — выхожу"); return
    def _alarm(*x): raise Deadline()
    signal.signal(signal.SIGTERM, lambda *x: sys.exit(0)); signal.signal(signal.SIGALRM, _alarm)
    log("nox_lymph старт pid=%d once=%s dry=%s" % (os.getpid(), a.once, a.dry_run))
    while True:
        cfg, notes = load_cfg(); beat()
        pl = open(ST + "/lymph.pass.lock", "w"); got = True
        try: fcntl.flock(pl, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except Exception: got = False
        if got:
            signal.alarm(cfg["max_pass_s"] + 240)
            try: run_pass(cfg, notes, a.dry_run, a.once)
            except Deadline: log("pass: жёсткий таймаут")
            except Exception: log("pass: " + traceback.format_exc()[-400:])
            finally: signal.alarm(0)
        pl.close(); beat()
        if a.once:
            if not got: print("проход уже идёт (lymph.pass.lock) — выхожу")
            return
        end = time.time() + cfg["period_s"]
        while time.time() < end: time.sleep(min(30, max(1, end - time.time()))); beat()
if __name__ == "__main__": main()
