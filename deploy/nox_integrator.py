#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NOX INTEGRATOR — мегаскрипт интеграции: 10 потоков [t01..t10], идемпотентный, stdlib, самодостаточный (-I).
Запуск: nohup setsid python3 -I ops/nox_integrator.py --apply >> control_reports/integrator.txt 2>&1 &   (без --apply = только инвентарь/проверки)
Оркестрирует ГОТОВОЕ (download_all.py [10 воркеров], hydrate_ram.py, ram_budget.py, supervisor, fix_cascade_reliable.sh, serve_web_8080.sh), своё не пишет.
Потоки: t01 модели-инвентарь | t02 код-модули-инвентарь | t03 сбор self-кода нокса | t04 скачивание (download_all) | t05 RAM-гидрация (по бюджету, сериализовано)
        t06 supervisor (autostart, старт не-RUNNING, БЕЗ train/distill/finetune/lora/sft/dpo) | t07 порты :8790/:8793/:8080/:8104 | t08..t10 проверка+smoke self-кода (3 шарда)
КАНОН: обучение OFF; AI-код нокса = недоверенный: только py_compile/AST/песочный import; промоут ТОЛЬКО прошедшего и ТОЛЬКО не-живого в state/selfwork/promoted/ (не в живое);
всё, что трогает web-live/службы/обучение -> «НУЖНО СОГЛАСИЕ ВЛАДЕЛЬЦА», не применяется. Ничего не удаляет. memory_consent не создаёт."""
import os, sys, re, json, time, glob, ast, shutil, subprocess, signal, fcntl, threading, py_compile, tempfile, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

R = os.environ.get("NOX_ROOT", "/workspace/nox"); os.environ["NOX_ROOT"] = R
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.environ.get("NOX_DEPLOY_DIR") or (R + "/control_repo/deploy" if os.path.isfile(R + "/control_repo/deploy/download_all.py") else HERE)
CR = R + "/control_reports"; ST = R + "/state"; LG = R + "/logs"; SW = ST + "/selfwork"
REP = CR + "/integrator.txt"; INV = CR + "/integrator_inventory.txt"; SELF = CR + "/integrator_selfcode.txt"
PY = R + "/venv/bin/python" if os.access(R + "/venv/bin/python", os.X_OK) else "python3"
APPLY = "--apply" in sys.argv
TRAIN = re.compile(r"train|distill|finetune|fine_tune|lora|sft|dpo|gpu", re.I)
KEY = re.compile(r"razum|brain|gateway|web|body|llama|swap|nox_control_poll|nox_channels|selfwork|nox_bringup_watch|nox_model_manager", re.I)
for d in (CR, ST, LG, SW): os.makedirs(d, exist_ok=True)

_lk = threading.Lock(); CHECKS = {}; CHECKS_DATA = {}
RAM_SEM = threading.Semaphore(1)          # тяжёлые загрузки в RAM — строго по одной

def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def _same(a, b):
    try: return os.path.samestat(os.fstat(a), os.stat(b))
    except Exception: return False
def L(t, *a):
    m = "%s [%s] %s" % (now(), t, " ".join(str(x) for x in a))
    with _lk:
        print(m, flush=True)
        if not _same(1, REP):
            try: open(REP, "a", encoding="utf-8").write(m + "\n")
            except Exception: pass
def chk(name, ok):
    with _lk: CHECKS[name] = bool(ok)
def rd(p, n=None):
    try:
        s = open(p, encoding="utf-8", errors="replace").read(); return s if n is None else s[-n:]
    except Exception: return ""
def jl(p, dflt=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return {} if dflt is None else dflt
def sh(cmd, t=60, env=None):
    try:
        p = subprocess.Popen(["bash", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True, env=dict(os.environ, **(env or {})), cwd=R)
        try: o, _ = p.communicate(timeout=t); return p.returncode, o
        except subprocess.TimeoutExpired:
            try: os.killpg(p.pid, signal.SIGKILL)
            except Exception: pass
            o, _ = p.communicate(); return 124, (o or "") + "\n(таймаут %ss)" % t
    except Exception as e: return 1, "(ошибка: %s)" % e
def bg(cmd, log, env=None):
    subprocess.Popen(["bash", "-c", cmd], stdout=open(log, "a"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True, env=dict(os.environ, **(env or {})), cwd=R, close_fds=True)
def http(url, t=6):
    try:
        with urllib.request.urlopen(url, timeout=t) as r: return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, ""
    except Exception as e: return 0, str(e)
def gbs(n): return round(n / 1e9, 1)
def pg(rx): return sh("pgrep -f '%s' | head -1" % rx, 10)[1].strip() != ""
def lock(name):
    f = open(ST + "/" + name, "w")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); return f
    except Exception: return None

PORTS = {"body": 8104, "brain": 8790, "gateway": 8793, "web": 8080}
def port_up(n):
    p = PORTS[n]
    c, o = http("http://127.0.0.1:%d/%s" % (p, "" if n == "web" else "health"))
    return (200 <= c < 400) or (n in ("gateway", "body") and c in (401, 404, 405))
def ram_budget():
    rc, o = sh("python3 -I %s/ram_budget.py --json" % D, 30)
    try: return float(json.loads(o.strip().splitlines()[-1]).get("budget_gb", 0))
    except Exception:
        rc, o = sh("python3 -I %s/ram_budget.py" % D, 30)
        try: return float(re.findall(r"[\d.]+", o)[-1])
        except Exception: return 0.0

# ------------------------------------------------------------ t01 модели
def t01_models():
    T = "t01"; L(T, "инвентарь моделей")
    mp = jl(D + "/model_map.json", []); lm = jl(ST + "/load_map.json").get("models", [])
    cfg = "".join(rd(c).lower() for c in [D + "/model_map.json", D + "/model_pins.json", ST + "/nox_env.json", ST + "/seniors_map.json"] + glob.glob(R + "/*/*swap*.y*ml")[:5])
    tgt = {m["name"]: m.get("target") for m in lm}
    out = ["## МОДЕЛИ из model_map (%d): имя | роль | цель | где | вес ГБ | замаплена" % len(mp)]
    inram = ondisk = missing = 0; seen_dirs = set()
    for e in mp:
        name = e["name"]; p = e["path"] if e["path"].startswith("/") else R + "/" + e["path"]
        rp = "/dev/shm/nox/" + name; where = "MISSING"; sz = 0
        for tag, d in (("RAM", rp), ("DISK", p)):
            if os.path.isdir(d) or os.path.islink(d):
                s = 0
                for dp, _, fn in os.walk(os.path.realpath(d)):
                    for f in fn:
                        if re.search(r"\.(gguf|safetensors|bin|pt|onnx)$", f):
                            try: s += os.path.getsize(os.path.join(dp, f))
                            except Exception: pass
                if s > 1e6: where, sz = tag, s; seen_dirs.add(os.path.realpath(d)); break
        inram += where == "RAM"; ondisk += where == "DISK"; missing += where == "MISSING"
        mapped = "да" if (name.lower() in cfg or e.get("role") or e.get("fn_role")) else "НЕТ"
        out.append("%s | %s | %s | %s | %s | %s" % (name, e.get("role") or e.get("fn_role") or "-", tgt.get(name, "-"), where, gbs(sz), mapped))
    extra = []
    for root in (R + "/models", "/dev/shm/nox"):
        for dp, _, fn in os.walk(root):
            if any(re.search(r"\.(gguf|safetensors)$", f) for f in fn) and os.path.realpath(dp) not in seen_dirs: extra.append(dp)
            if len(extra) > 60: break
    out.append("\n## Не в model_map (%d, первые 60): %s" % (len(extra), "; ".join(extra[:60])))
    out.append("\nИТОГО: in_ram=%d on_disk=%d missing=%d" % (inram, ondisk, missing))
    CHECKS_DATA["models"] = dict(inram=inram, disk=ondisk, missing=missing, total=len(mp))
    L(T, "модели: in_ram=%d on_disk=%d missing=%d из %d" % (inram, ondisk, missing, len(mp)))
    chk("модели присутствуют (нет MISSING)", missing == 0)
    return "\n".join(out)

# ------------------------------------------------------------ t02 код-модули
def t02_code():
    T = "t02"; L(T, "инвентарь кода сервиса")
    out = ["## КОД-МОДУЛИ (py/sh/js) по корню %s" % R]; n = 0; allbad = 0
    for sub in ("razum", "ops", "control_repo/deploy", "web", "agent", "router", "gateway"):
        base = R + "/" + sub
        if not os.path.isdir(base): continue
        fs = [f for f in glob.glob(base + "/**/*", recursive=True) if re.search(r"\.(py|sh|js|mjs)$", f) and not re.search(r"/(node_modules|venv|vendor|\.git)/", f)]
        bad = 0
        for f in fs:
            if f.endswith(".py"):
                try: compile(open(f, "rb").read(), f, "exec")
                except Exception: bad += 1; out.append("  СИНТАКС-ОШИБКА: " + f)
        n += len(fs); allbad += bad; out.append("%s: %d файлов, py-ошибок %d" % (sub, len(fs), bad))
    L(T, "код: %d файлов, py-ошибок %d" % (n, allbad)); chk("код сервиса компилируется", allbad == 0)
    return "\n".join(out)

# ------------------------------------------------------------ t03 сбор self-кода
LIVE_RX = re.compile(r"web-live|/web/|web_live|:8080|supervisorctl|supervisor|systemctl|razum_service|/razum/|nox_control_poll|nox_channels|enable_training|memory_consent|\.conf\b|llama-swap|launch_all|serve_web", re.I)
RISK_RX = re.compile(r"\beval\(|\bexec\(|os\.system|subprocess|socket\.|requests\.|urllib|shutil\.rmtree|os\.remove|os\.unlink|rm\s+-rf|curl[^\n]*\|\s*(ba)?sh|__import__|ctypes|pickle\.load|open\([^)]*[\"']w", re.I)
TRAIN_RX = re.compile(r"\b(train|finetune|fine_tune|lora|sft|dpo|distill)\w*", re.I)
SELF_ITEMS = []
def t03_collect():
    T = "t03"; L(T, "сбор self-кода нокса")
    items = {}
    for d in sorted(glob.glob(SW + "/out/*")):
        if not os.path.isdir(d): continue
        fs = [f for f in glob.glob(d + "/**/*", recursive=True) if os.path.isfile(f) and os.path.getsize(f) < 2000000]
        items[os.path.basename(d)] = dict(id=os.path.basename(d), src=d, files=[f for f in fs if not f.endswith("MANIFEST.json")], manifest=jl(d + "/MANIFEST.json"))
    for pat in ("/**/*.patch", "/**/*.diff", "/**/*selfpatch*", "/**/*proposal*"):
        for base in (R + "/razum", ST, R + "/agent"):
            for f in glob.glob(base + pat, recursive=True)[:200]:
                if os.path.isfile(f) and "/out/" not in f and "/promoted/" not in f and os.path.getsize(f) < 2000000:
                    items.setdefault("loose:" + os.path.relpath(f, R), dict(id="loose:" + os.path.relpath(f, R), src=f, files=[f], manifest={}))
    SELF_ITEMS[:] = list(items.values())
    q = [l for l in rd(SW + "/queue.jsonl").splitlines() if l.strip()]; done = jl(SW + "/done.json"); holds = jl(SW + "/holds.json")
    flags = glob.glob(ST + "/**/*applied*", recursive=True)[:100]
    out = ["## SELF-КОД НОКСА: out/* = %d; loose-патчей = %d; queue=%d строк; done=%d; holds=%d" % (len([i for i in items if not i.startswith("loose:")]), len([i for i in items if i.startswith("loose:")]), len(q), len(done), len(holds))]
    out.append("applied-флаги: %s" % (", ".join("%s=%s" % (os.path.relpath(f, R), rd(f, 40).strip().replace("\n", " ")) for f in flags if os.path.isfile(f)) or "—"))
    for i in SELF_ITEMS:
        m = i["manifest"]; out.append("%s | status=%s applied=%s | файлов %d" % (i["id"], m.get("status", "-"), m.get("applied", "-"), len(i["files"])))
    L(T, "self-код: %d единиц, queue=%d" % (len(SELF_ITEMS), len(q)))
    return "\n".join(out)

# ------------------------------------------------------------ t04 скачивание
def t04_download():
    T = "t04"
    if not os.path.isfile(D + "/download_all.py"): L(T, "нет download_all.py — пропуск"); chk("скачивание запущено/идёт", False); return
    if pg("[d]ownload_all.py"): L(T, "download_all уже идёт — не дублирую"); chk("скачивание запущено/идёт", True); return
    bud = ram_budget(); env = dict(NOX_DL_WORKERS="10", HF_ENDPOINT="https://hf-mirror.com", NOX_ROOT=R)
    if bud < 1: env["NOX_RAM_HEADROOM_GB"] = "100000"; L(T, "RAM-бюджет=%s ГБ -> в RAM ничего не качаем, всё на диск" % bud)
    bg("cd %s && exec %s -I %s/download_all.py" % (R, PY, D), LG + "/integrator_download.log", env)
    L(T, "download_all запущен в фоне (10 воркеров, прямой+hf-mirror, resume, диск-флор); лог logs/integrator_download.log"); chk("скачивание запущено/идёт", True)

# ------------------------------------------------------------ t05 RAM
def t05_ram():
    T = "t05"; bud = ram_budget(); L(T, "RAM-бюджет: %s ГБ" % bud); chk("RAM-бюджет учтён", True)
    if bud < 1: L(T, "бюджет 0 — гидрацию в RAM пропускаю, модели остаются на диске (не падаю)"); return
    if not APPLY or not os.path.isfile(D + "/hydrate_ram.py"): return
    if pg("[h]ydrate_ram.py"): L(T, "hydrate_ram уже идёт"); return
    with RAM_SEM:
        bg("cd %s && exec %s -I %s/hydrate_ram.py" % (R, PY, D), LG + "/integrator_hydrate.log", dict(HF_ENDPOINT="https://hf-mirror.com"))
        L(T, "hydrate_ram запущен в фоне (сериализовано по бюджету, tmpfs /dev/shm/nox)")

# ------------------------------------------------------------ t06 supervisor
def sup():
    rc, o = sh("supervisorctl status", 20); d = {}
    for l in o.splitlines():
        m = re.match(r"(\S+)\s+(RUNNING|STOPPED|STARTING|BACKOFF|FATAL|EXITED|UNKNOWN)", l)
        if m: d[m.group(1)] = m.group(2)
    return d
def t06_services():
    T = "t06"; before = sup(); L(T, "supervisor до: %d программ, RUNNING=%d" % (len(before), sum(v == "RUNNING" for v in before.values())))
    fixed = []
    if APPLY:
        for c in glob.glob("/etc/supervisor*/**/*.conf", recursive=True):
            t = rd(c); n = t
            for m in re.finditer(r"\[program:([^\]]+)\]", t):
                name = m.group(1)
                if TRAIN.search(name) or not KEY.search(name): continue
                sec = re.search(r"(\[program:%s\][^\[]*)" % re.escape(name), n)
                if not sec: continue
                s0 = sec.group(1); s1 = s0
                for k in ("autostart", "autorestart"):
                    if re.search(r"(?m)^%s\s*=" % k, s1): s1 = re.sub(r"(?m)^%s\s*=.*$" % k, "%s=true" % k, s1)
                    else: s1 = s1.rstrip("\n") + "\n%s=true\n" % k
                if s1 != s0: n = n.replace(s0, s1, 1); fixed.append(name)
            if n != t:
                try: shutil.copy2(c, c + ".bak_integrator"); open(c, "w").write(n)
                except Exception as e: L(T, "не записал", c, e)
        L(T, "autostart/autorestart=true выставлено:", fixed or "— (уже везде)")
        sh("supervisorctl reread; supervisorctl update", 90)
        for name, st in sup().items():
            if st != "RUNNING" and KEY.search(name) and not TRAIN.search(name):
                rc, o = sh("supervisorctl start %s" % name, 60); L(T, "start %s: %s" % (name, o.strip()[-100:]))
    after = sup(); key = {k: v for k, v in after.items() if KEY.search(k) and not TRAIN.search(k)}
    bad = {k: v for k, v in key.items() if v != "RUNNING"}
    L(T, "ключевые службы RUNNING %d/%d; не RUNNING: %s" % (len(key) - len(bad), len(key), bad or "—"))
    tr = [k for k, v in after.items() if re.search(r"train|distill|finetune|lora|sft|dpo", k, re.I) and v == "RUNNING"]
    if tr: L(T, "ВНИМАНИЕ: обучающие службы RUNNING (не трогаю, канон=OFF до согласия владельца):", tr)
    chk("ключевые службы supervisor RUNNING", bool(key) and not bad)

# ------------------------------------------------------------ t07 порты
def t07_ports():
    T = "t07"; st = {n: port_up(n) for n in PORTS}; L(T, "порты до:", st)
    if APPLY and not all(st.values()):
        if not st["brain"] and os.path.isfile(D + "/fix_cascade_reliable.sh") and not pg("[f]ix_cascade"):
            bg("cd %s && bash %s/fix_cascade_reliable.sh" % (R, D), LG + "/integrator_cascade.log"); L(T, "каскад :8790 не отвечал — запущен fix_cascade_reliable.sh (фон)")
        if not st["web"] and os.path.isfile(D + "/serve_web_8080.sh") and not pg("[s]erve_web_8080"):
            bg("bash %s/serve_web_8080.sh" % D, LG + "/integrator_web.log"); L(T, "веб :8080 не отвечал — serve_web_8080.sh (фон)")
        for _ in range(12):
            time.sleep(10); st = {n: port_up(n) for n in PORTS}
            if all(st.values()): break
    L(T, "порты после:", st)
    for n, p in PORTS.items(): chk("порт %s :%d" % (n, p), st[n])

# ------------------------------------------------------------ t08..t10 self-код: проверка + smoke
def static_ok(f):
    try:
        if f.endswith(".py"): compile(open(f, "rb").read(), f, "exec")
        elif f.endswith(".sh"):
            rc, o = sh("bash -n '%s'" % f, 15)
            if rc: return False, "bash -n: " + o.strip()[:100]
        elif f.endswith(".json"): json.load(open(f, encoding="utf-8"))
        elif f.endswith((".js", ".mjs")) and shutil.which("node"):
            rc, o = sh("node --check '%s'" % f, 20)
            if rc: return False, "node --check: " + o.strip()[:100]
    except Exception as e: return False, str(e)[:120]
    return True, ""
def toplevel_clean(f):
    try: tree = ast.parse(open(f, encoding="utf-8", errors="replace").read())
    except Exception: return False
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom, ast.Pass)): continue
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant): continue
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and not any(isinstance(x, ast.Call) for x in ast.walk(n)): continue
        if isinstance(n, ast.If) and "__name__" in ast.dump(n.test): continue
        return False
    return True
def sandbox_import(f):
    sd = tempfile.mkdtemp(prefix="intg_sb_", dir=ST)
    try:
        code = ("import resource,sys,importlib.util as u\n"
                "resource.setrlimit(resource.RLIMIT_AS,(1<<30,1<<30));resource.setrlimit(resource.RLIMIT_CPU,(15,15));resource.setrlimit(resource.RLIMIT_FSIZE,(1<<20,1<<20))\n"
                "s=u.spec_from_file_location('selfmod',sys.argv[1]);m=u.module_from_spec(s);s.loader.exec_module(m);print('IMPORT_OK')")
        p = subprocess.run([PY, "-I", "-c", code, f], cwd=sd, env={"PATH": "/usr/bin:/bin", "HOME": sd, "NOX_STAGING": "1"}, capture_output=True, text=True, timeout=25)
        return "IMPORT_OK" in p.stdout, (p.stderr or p.stdout)[-120:]
    except Exception as e: return False, str(e)[:100]
    finally: shutil.rmtree(sd, ignore_errors=True)
def judge(it):
    """-> (PROMOTED|STAGING|CONSENT, причины)"""
    txt = ""
    for f in it["files"]: txt += "\n" + rd(f, 400000)
    m = it["manifest"]; mt = json.dumps(m, ensure_ascii=False)
    if LIVE_RX.search(txt) or LIVE_RX.search(mt) or TRAIN_RX.search(mt) or re.search(r"\b(enable_training|start_training)\b", txt):
        return "CONSENT", ["затрагивает живое/службы/обучение (web-live, supervisor, razum, :8080, .conf, training)"]
    if not it["files"]: return "STAGING", ["нет файлов"]
    for f in it["files"]:
        ok, r = static_ok(f)
        if not ok: return "STAGING", ["%s: %s" % (os.path.basename(f), r)]
    why = []
    if m.get("status") not in (None, "ready_for_review"): why.append("MANIFEST status=%s" % m.get("status"))
    if RISK_RX.search(txt): why.append("рискованные конструкции (exec/eval/subprocess/сеть/запись/удаление) — нужна ручная ревизия")
    pyf = [f for f in it["files"] if f.endswith(".py")]
    for f in pyf:
        if not toplevel_clean(f): why.append("%s: побочные вызовы на верхнем уровне — import не запускал" % os.path.basename(f))
    if why: return "STAGING", why
    for f in pyf:
        ok, r = sandbox_import(f)
        if not ok: return "STAGING", ["smoke import %s: %s" % (os.path.basename(f), r.strip())]
    return "PROMOTED", ["compile+AST+песочный import OK, не-живое"]
VERD = {}
def selfshard(k, n, T):
    mine = SELF_ITEMS[k::n]; L(T, "self-код шард %d/%d: %d единиц" % (k + 1, n, len(mine)))
    for it in mine:
        v, why = judge(it); VERD[it["id"]] = (v, why, it)
        if v == "PROMOTED" and APPLY:
            dst = SW + "/promoted/" + re.sub(r"[^\w.-]", "_", it["id"])
            try:
                os.makedirs(dst, exist_ok=True)
                for f in it["files"]: shutil.copy2(f, dst + "/" + os.path.basename(f))
                open(dst + "/PROMOTED.json", "w").write(json.dumps(dict(ts=now(), src=it["src"], live=False, note="staging-integrated; в живое не применено"), ensure_ascii=False))
            except Exception as e: VERD[it["id"]] = ("STAGING", ["промоут не удался: %s" % e], it)
        L(T, "%s -> %s %s" % (it["id"], VERD[it["id"]][0], "; ".join(VERD[it["id"]][1])[:140]))

def main():
    lk = lock("integrator.lock")
    if not lk: print("integrator уже запущен (flock state/integrator.lock) — выход"); return 0
    L("main", "=== NOX INTEGRATOR %s старт; D=%s; 10 потоков ===" % ("APPLY" if APPLY else "PLAN", D))
    res = {}
    def run(name, fn, *a):
        try: res[name] = fn(*a)
        except Exception as e: L("main", "СБОЙ %s: %r" % (name, e)); res[name] = "СБОЙ: %r" % e
    with ThreadPoolExecutor(max_workers=10) as ex:
        f1 = ex.submit(run, "models", t01_models); f2 = ex.submit(run, "code", t02_code); f3 = ex.submit(run, "collect", t03_collect)
        f4 = ex.submit(run, "dl", t04_download) if APPLY else None
        f5 = ex.submit(run, "ram", t05_ram); f6 = ex.submit(run, "sup", t06_services)
        f3.result()
        fs = [ex.submit(run, "self%d" % k, selfshard, k, 3, "t%02d" % (8 + k)) for k in range(3)]
        f6.result(); f7 = ex.submit(run, "ports", t07_ports)
        for f in fs + [f1, f2, f5, f7] + ([f4] if f4 else []): f.result()
    open(INV, "w", encoding="utf-8").write("# NOX INTEGRATOR INVENTORY %s\n\n%s\n\n%s\n\n%s\n" % (now(), res.get("models", ""), res.get("code", ""), res.get("collect", "")))
    b = {"PROMOTED": [], "STAGING": [], "CONSENT": []}
    for k, (v, why, it) in sorted(VERD.items()): b[v].append((k, why))
    s = ["# NOX INTEGRATOR SELF-CODE %s" % now(), "Правило: AI-код недоверенный; живое не применялось; промоут = копия в state/selfwork/promoted/ (не live).",
         "ИТОГО: интегрировано(promoted)=%d | стейджинг(applied=false)=%d | НУЖНО СОГЛАСИЕ ВЛАДЕЛЬЦА=%d (из %d)" % (len(b["PROMOTED"]), len(b["STAGING"]), len(b["CONSENT"]), len(VERD))]
    for title, key in (("ИНТЕГРИРОВАНО (smoke OK, не-живое)", "PROMOTED"), ("СТЕЙДЖИНГ (applied=false: не прошло/нужна ревизия)", "STAGING"), ("НУЖНО СОГЛАСИЕ ВЛАДЕЛЬЦА (трогает живое; только web_smoke.py+автооткат после ОК)", "CONSENT")):
        s.append("\n## %s: %d" % (title, len(b[key]))); s += ["- %s :: %s" % (k, "; ".join(w)) for k, w in b[key]]
    open(SELF, "w", encoding="utf-8").write("\n".join(s) + "\n"); chk("self-код разобран (promoted/staging/consent)", True)
    md = CHECKS_DATA.get("models", {}); ok = sum(CHECKS.values()); tot = len(CHECKS)
    L("main", "--- СВОДКА ---")
    L("main", "модели: всего %s, in_ram=%s, on_disk=%s, missing=%s (докачка/гидрация в фоне: logs/integrator_download.log, integrator_hydrate.log)" % (md.get("total"), md.get("inram"), md.get("disk"), md.get("missing")))
    L("main", "self-код: интегрировано=%d, стейджинг=%d, ждёт согласия=%d" % (len(b["PROMOTED"]), len(b["STAGING"]), len(b["CONSENT"])))
    for k, v in sorted(CHECKS.items()): L("main", "  [%s] %s" % ("OK" if v else "--", k))
    L("main", "ИНТЕГРАЦИЯ: %d/%d готово" % (ok, tot))
    return 0
if __name__ == "__main__": sys.exit(main())
