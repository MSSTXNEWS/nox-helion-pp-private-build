#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""СУПЕРСКРИПТ nox_answer_style: настраивает ОТВЕТНУЮ МАНЕРУ NOX (как у сильного ассистента) — НАСТРОЙКА ПОВЕДЕНИЯ, НЕ обучение весов.
Что ставит: манера ответа (стабильный префикс из answer_style.json), адаптивные карточки (5 шаблонов + «Исследование»), веб-поиск/новости -> источники ->
глубокий синтез каскадом, удержание контекста (диалог + M0-M7 + KV-префикс), сборка презентаций из контекста диалога.
Безопасность: staging -> py_compile -> unit-тесты -> дымовой тест на ФЕЙКОВОМ теле (без GPU) -> только потом живое с бэкапом; рестарт ТОЛЬКО службы razum (:8790);
тело :8104, каскад, llama-swap, веса, обучение не трогаются. Любой сбой после установки -> откат из бэкапа + рестарт + проверка.
Запуск: python3 -I deploy/nox_answer_style.py [--apply | --verify | --rollback | --dry]   (по умолчанию --apply). Отчёт: control_reports/answer_style.txt."""
import glob, json, os, re, shutil, signal, subprocess, sys, time, fcntl, urllib.request

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
REPO = ROOT + "/control_repo"
SRC = REPO + "/deploy/razum"
ST = ROOT + "/state"
REP = ROOT + "/control_reports/answer_style.txt"
NEW = ["answer_style.py", "answer_style.json", "dialog_ctx.py", "web_research.py", "deck_builder.py", "style_patch.py"]
PATCHED = ["common.py", "smart_chat.py", "razum_service.py", "web_bridge.py", "illustrate.py"]
PORT = int(os.environ.get("NOX_RAZUM_PORT", "8790"))
MODE = "--verify" if "--verify" in sys.argv else "--rollback" if "--rollback" in sys.argv else "--dry" if "--dry" in sys.argv else "--apply"
LOG = []
def say(s):
    s = "%s %s" % (time.strftime("%H:%M:%S"), s); LOG.append(s); print(s, flush=True)
    try:
        os.makedirs(os.path.dirname(REP), exist_ok=True); open(REP, "w", encoding="utf-8").write("# answer_style %s\n" % time.strftime("%FT%TZ", time.gmtime()) + "\n".join(LOG) + "\n")
    except Exception: pass
def run(cmd, timeout=120, cwd=None, env=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env); return r.returncode, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired: return 124, "timeout"
    except Exception as e: return 1, type(e).__name__ + ":" + str(e)
def http(path, body=None, timeout=15, port=None):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port or PORT, path), data=(json.dumps(body).encode() if body is not None else None), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read().decode("utf-8", "replace"))
def healthy(port=None):
    try: return bool(http("/health", timeout=5, port=port).get("ok"))
    except Exception: return False

def live_dir():
    """Папка живого razum_service.py: процесс -> известные места."""
    rc, out = run(["bash", "-c", "ps -eo pid,args | grep '[r]azum_service.py' | head -1"])
    m = re.search(r"(\S*razum_service\.py)", out)
    cands = []
    if m:
        pid = out.split()[0]
        try: cwd = os.readlink("/proc/%s/cwd" % pid)
        except Exception: cwd = ""
        p = m.group(1); cands.append(os.path.dirname(p if os.path.isabs(p) else os.path.join(cwd, p)))
    cands += [ROOT + "/razum", ROOT + "/deploy/razum"]
    for c in cands:
        if c and os.path.isfile(c + "/razum_service.py"): return os.path.realpath(c)
    return None

def restart_razum(ldir):
    """supervisor (если razum под ним) иначе nohup как install_razum.sh/apply_brain_fix.sh. Тело/каскад не трогаем."""
    rc, out = run(["bash", "-c", "supervisorctl status 2>/dev/null | grep -iE 'razum' | awk '{print $1}' | head -1"], 20)
    name = out.strip()
    if name:
        rc, o = run(["supervisorctl", "restart", name], 90); say("supervisorctl restart %s: %s" % (name, o.strip()[-120:])); return
    py = ROOT + "/venv/bin/python"; py = py if os.access(py, os.X_OK) else shutil.which("python3") or sys.executable
    run(["bash", "-c", "pkill -f razum_service.py; sleep 1"], 20)
    for _ in range(15):                      # дождаться, пока старый процесс отпустит порт (иначе health ответит от умирающего)
        if not healthy(): break
        time.sleep(1)
    os.makedirs(ROOT + "/logs", exist_ok=True)
    env = dict(os.environ); env.setdefault("NOX_BODY_URL", "http://127.0.0.1:8104")
    subprocess.Popen([py, "razum_service.py"], cwd=ldir, env=env, stdout=open(ROOT + "/logs/razum.log", "a"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    say("razum перезапущен вручную (nohup) из %s" % ldir)
def wait_up(sec=90):
    t = time.time() + sec
    while time.time() < t:
        if healthy(): return True
        time.sleep(3)
    return False

def restart_bridge():
    """web_bridge (если запущен) — перезапуск с теми же cwd/env/аргументами, чтобы он начал передавать session."""
    rc, out = run(["bash", "-c", "pgrep -f 'web_bridge.py' | head -3"], 10)
    for pid in out.split():
        try:
            cmd = open("/proc/%s/cmdline" % pid, "rb").read().split(b"\0")[:-1]; cwd = os.readlink("/proc/%s/cwd" % pid)
            env = dict(l.split(b"=", 1) for l in open("/proc/%s/environ" % pid, "rb").read().split(b"\0") if b"=" in l)
            if not any(b"web_bridge.py" in c for c in cmd): continue
            os.kill(int(pid), signal.SIGTERM); time.sleep(1)
            subprocess.Popen([c.decode() for c in cmd], cwd=cwd, env={k.decode(): v.decode() for k, v in env.items()}, stdout=open(ROOT + "/logs/web_bridge.log", "a"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
            port = int(env.get(b"NOX_WEB_PORT", b"8780")); time.sleep(2)
            say("web_bridge pid %s перезапущен (health=%s)" % (pid, healthy(port)))
        except FileNotFoundError: continue
        except Exception as e: say("web_bridge pid %s: не перезапущен (%s) — безопасно, он продолжит работать без передачи session" % (pid, type(e).__name__))

def verify_live():
    """Проверка живого сервиса: статус стиля, выбор шаблона, веб-бэкенды, честный HOLD; реальный /chat (если тело живо)."""
    ok = True
    try:
        st = http("/style/status", timeout=20); say("style/status: enabled=%s config=%s prefix=%s extractor=%s" % (st.get("enabled"), st.get("config"), st.get("prefix_sha"), (st.get("web") or {}).get("extractor")))
        for n, v in ((st.get("web") or {}).get("backends") or {}).items(): say("  поиск-бэкенд %-9s %s  %s" % (n, "ДОСТУПЕН" if v["ok"] else "HOLD", v["why"]))
        ok &= bool(st.get("enabled"))
    except Exception as e: say("style/status ОШИБКА %s" % type(e).__name__); ok = False
    for q in ("Сравни PostgreSQL и MySQL", "Как настроить nginx пошагово?", "Что такое энтропия?", "какие новости сегодня по ИИ", "Привет"):
        try:
            p = http("/style/preview", {"q": q}, timeout=20); say("  preview %-38s -> %s (web=%s)" % (q[:38], p["template"]["name"], p["web_intent"]))
        except Exception as e: say("  preview ОШИБКА %s" % type(e).__name__); ok = False
    try:
        r = http("/research", {"q": "новости искусственного интеллекта", "news": True}, timeout=60)
        say("research: status=%s backend=%s источников=%d %s" % (r["status"], r.get("backend"), len(r["sources"]), (r.get("note") or "")[:120]))
    except Exception as e: say("research ОШИБКА %s" % type(e).__name__)
    try:
        t0 = time.time(); r = http("/chat", {"q": "Сравни кратко SQLite и PostgreSQL для небольшого проекта", "depth": 1, "session": "style_verify"}, timeout=240)
        say("chat: %.0fс path=%s template=%s final=%s" % (time.time() - t0, r.get("path"), r.get("template"), (r.get("final") or "(нет)")[:160].replace("\n", " ")))
    except Exception as e: say("chat проба: %s (тело может быть выгружено — это не откат стиля)" % type(e).__name__)
    return ok

def main():
    os.makedirs(ST, exist_ok=True)
    lk = open(ST + "/answer_style.lock", "w")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("answer_style: уже выполняется"); return 0
    say("=== nox_answer_style %s (настройка поведения; обучение весов OFF: TRAIN_OK=%s) ===" % (MODE, os.path.exists(ST + "/TRAIN_OK")))
    ldir = live_dir()
    if not ldir: say("HOLD: живой razum_service.py не найден"); return 0
    say("живой razum: %s ; источник: %s" % (ldir, SRC))
    if MODE == "--verify": return 0 if verify_live() else 1
    bk_root = ST + "/style_backup"
    if MODE == "--rollback":
        last = sorted(glob.glob(bk_root + "/*"))[-1:] or []
        if not last: say("HOLD: бэкапов нет"); return 0
        rollback(ldir, last[0]); return 0
    miss = [f for f in NEW if not os.path.exists(SRC + "/" + f)]
    if miss: say("HOLD: в control_repo нет %s (git pull ops-activate)" % miss); return 0
    ts = time.strftime("%Y%m%d-%H%M%S"); stage = ST + "/style_stage/" + ts
    os.makedirs(stage + "/tests", exist_ok=True)
    # 1) staging: копия живого + новые модули + патч хуков
    for f in glob.glob(ldir + "/*.py") + glob.glob(ldir + "/*.json"): shutil.copy(f, stage)
    for f in NEW: shutil.copy(SRC + "/" + f, stage)
    for f in ("test_answer_style.py", "smoke_style.py"): shutil.copy(SRC + "/tests/" + f, stage + "/tests")
    rc, out = run([sys.executable, "-I", stage + "/style_patch.py", stage], 60)
    say("патч хуков (staging): rc=%d %s" % (rc, re.sub(r"\s+", " ", out)[-260:]))
    if rc != 0: say("FAIL: хуки не применились (живой код отличается от ожидаемого) — живое НЕ тронуто"); return 0
    # 2) py_compile изменённого/нового
    for f in PATCHED + NEW:
        if f.endswith(".py") and os.path.exists(stage + "/" + f):
            rc, out = run([sys.executable, "-m", "py_compile", stage + "/" + f], 30)
            if rc != 0: say("FAIL py_compile %s: %s — живое НЕ тронуто" % (f, out[-200:])); return 0
    say("py_compile: OK (%d файлов)" % (len(PATCHED) + len([f for f in NEW if f.endswith('.py')])))
    # 3) unit-тесты и дымовой тест на фейковом теле (без GPU)
    rc, out = run([sys.executable, "-I", "-W", "ignore", stage + "/tests/test_answer_style.py"], 180, cwd=stage + "/tests"); tail = out.strip().splitlines()[-3:]
    say("unit-тесты: rc=%d %s" % (rc, " | ".join(tail)))
    if rc != 0: say("FAIL unit-тесты — живое НЕ тронуто"); return 0
    rc, out = run([sys.executable, "-I", stage + "/tests/smoke_style.py", stage], 240)
    bad = [l for l in out.splitlines() if l.startswith("SMOKE_") and "=OK" not in l]
    say("дымовой тест (фейковое тело): rc=%d %s" % (rc, "; ".join(bad) or out.strip().splitlines()[-1]))
    if rc != 0: say("FAIL дымовой тест — живое НЕ тронуто"); return 0
    if MODE == "--dry": say("DRY: проверки пройдены, установка не выполнялась"); shutil.rmtree(stage, ignore_errors=True); return 0
    # 4) бэкап живого и установка
    was_up = healthy(); say("razum до установки: %s" % ("жив" if was_up else "не отвечает"))
    bk = bk_root + "/" + ts; os.makedirs(bk, exist_ok=True); added = []
    for f in PATCHED + NEW:
        if not os.path.exists(stage + "/" + f): continue
        live = ldir + "/" + f
        if os.path.exists(live):
            shutil.copy(live, bk + "/" + f)
            if open(live, "rb").read() == open(stage + "/" + f, "rb").read(): continue
        else: added.append(f)
        tmp = live + ".style_tmp"; shutil.copy(stage + "/" + f, tmp); os.replace(tmp, live)
    json.dump({"ts": ts, "dir": ldir, "added": added}, open(bk + "/manifest.json", "w"))
    say("установлено в %s; бэкап: %s ; новых файлов: %s" % (ldir, bk, added))
    # 5) рестарт razum (только он) и проверка
    restart_razum(ldir)
    up = wait_up(100)
    ok = up
    if up:
        try: st = http("/style/status", timeout=20); ok = bool(st.get("enabled"))
        except Exception: ok = False
    if not ok and (was_up or not up):
        say("FAIL после установки (health=%s) — ОТКАТ" % up); rollback(ldir, bk); return 0
    verify_live()
    restart_bridge()
    # 6) уборка staging; бэкапы: оставляем 3 последних
    shutil.rmtree(ST + "/style_stage", ignore_errors=True)
    for old in sorted(glob.glob(bk_root + "/*"))[:-3]: shutil.rmtree(old, ignore_errors=True)
    json.dump({"ts": ts, "status": "ACTIVE", "dir": ldir, "backup": bk, "weights_training": "OFF"}, open(ST + "/answer_style_status.json", "w"))
    say("answer_style: ACTIVE. Откат: python3 -I deploy/nox_answer_style.py --rollback ; выключить без отката: touch state/style_off или NOX_STYLE=0")
    say("=== answer_style конец ===")
    return 0

def rollback(ldir, bk):
    try: man = json.load(open(bk + "/manifest.json"))
    except Exception: man = {"added": []}
    for f in os.listdir(bk):
        if f != "manifest.json": shutil.copy(bk + "/" + f, ldir + "/" + f)
    for f in man.get("added", []):
        try: os.remove(ldir + "/" + f)
        except OSError: pass
    say("откат из %s выполнен; рестарт razum" % bk)
    restart_razum(ldir); say("после отката razum %s" % ("жив" if wait_up(100) else "НЕ отвечает — см. logs/razum.log (watchdog ops/wd.sh поднимет)"))
    try: json.dump({"status": "ROLLED_BACK", "backup": bk}, open(ST + "/answer_style_status.json", "w"))
    except Exception: pass

if __name__ == "__main__":
    try: sys.exit(main())
    except SystemExit: raise
    except Exception as e:
        say("ИСКЛЮЧЕНИЕ %s: %s" % (type(e).__name__, str(e)[:300])); sys.exit(0)
