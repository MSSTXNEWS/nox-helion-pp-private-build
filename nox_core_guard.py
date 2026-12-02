#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NOX core-guard: сторож ядра — проверяет ВСЁ и поднимает ВСЁ.
Три слоя:
  1) КОМПИЛЯЦИЯ-ПРОВЕРКА всех ядровых .py (subagents/* + ключевые ops). Пока файл компилируется —
     снимается «последний рабочий» снимок. Если файл перестал компилироваться (битая правка) —
     откат на последний рабочий снимок + алерт.
  2) КРАШ-ЦИКЛ self_impl: даже если файл компилируется, но при импорте падает (NameError и т.п.) —
     ловим по свежему Traceback в сервис-логе + отсутствию свежести jsonl, и откатываем.
  3) СЛУЖБЫ: обход `supervisorctl status`, поднятие всех упавших (FATAL/BACKOFF/EXITED) с логом, что поднято.
Закрывает bootstrap-дыру: чинитель кода не мог починить сам себя, если не загружается.
Выключатель: state/nox_core_guard.off. НЕ трогает логику ядра — только загружаемость и живость служб.
"""
import os, sys, time, shutil, subprocess, hashlib, json, glob, py_compile, re

N = "/workspace/nox"; ST = N + "/state"; P = ST + "/progress"
GUARD = P + "/core_guard"
OFF = ST + "/nox_core_guard.off"
try: os.makedirs(GUARD, exist_ok=True)
except Exception: pass

# Каталоги/файлы ядра под компиляция-охраной (глоб на старте и периодически).
CORE_GLOBS = [
    N + "/agent/nox_ops/subagents/*.py",
    N + "/ops/self_impl*.py",
    N + "/ops/module_*.py",
]
# Спец-цель с детектором краш-цикла по логу (файл, jsonl-живость, сервис-лог, группа рестарта).
CRASH_TARGETS = [
    ("self_impl",
     N + "/agent/nox_ops/subagents/self_impl.py",
     P + "/self_impl.jsonl",
     P + "/self_impl.service.log",
     "nox_self_impl:* nox_module_impl"),
]

GOOD_FRESH = 180
LOG_RECENT = 240
ERR_SIG = ("NameError", "SyntaxError", "ImportError", "IndentationError",
           "ModuleNotFoundError", "TabError")
STREAK_REVERT = 3
INTERVAL = 20
SVC_BAD = ("FATAL", "BACKOFF", "EXITED")   # поднимать; STOPPED не трогаем (может быть выключено намеренно)
SVC_COOLDOWN = 120                         # не дёргать одну службу чаще, чем раз в N сек

def sha(p):
    try:
        with open(p, "rb") as f: return hashlib.sha1(f.read()).hexdigest()
    except Exception: return None

def mtime(p):
    try: return os.path.getmtime(p)
    except OSError: return 0.0

def tail(p, n=4000):
    try:
        with open(p, "rb") as f:
            f.seek(0, 2); sz = f.tell(); f.seek(max(0, sz - n))
            return f.read().decode("utf-8", "replace")
    except Exception:
        return ""

def compiles(p):
    try:
        py_compile.compile(p, doraise=True); return True
    except Exception:
        return False

def gname(path):
    return "f_" + re.sub(r"[^A-Za-z0-9_]", "_", path)

def alert(obj):
    obj["ts"] = time.time(); obj["msk"] = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(GUARD + "/alerts.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    except Exception: pass
    print("[core_guard]", json.dumps(obj, ensure_ascii=False), flush=True)

def heartbeat(info):
    try:
        info["ts"] = time.time(); info["msk"] = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(GUARD + "/guard_status.json", "w", encoding="utf-8") as f:
            json.dump(info, f, ensure_ascii=False)
    except Exception: pass

def core_files():
    seen = set(); out = []
    for g in CORE_GLOBS:
        for p in glob.glob(g):
            rp = os.path.realpath(p)
            if rp in seen: continue
            if rp.endswith(".py") and ".bak" not in os.path.basename(rp) and ".broken" not in rp:
                seen.add(rp); out.append(rp)
    return out

def revert(name, src, good, reason, group=None):
    now = time.time()
    broken = src + ".broken_%d" % int(now)
    try: shutil.copyfile(src, broken)
    except Exception: broken = None
    tmp = src + ".guardrestore.%d" % os.getpid()
    shutil.copyfile(good, tmp); os.replace(tmp, src)
    if group:
        try: subprocess.run("supervisorctl restart " + group, shell=True, timeout=90, capture_output=True)
        except Exception as e: alert({"ev": "restart_error", "target": name, "err": str(e)[:200]})
    alert({"ev": "CORE_REVERT", "target": name, "file": src, "reason": reason,
           "broken_saved": broken, "restored_from": good,
           "note": "откатил на последний рабочий снимок; битая версия сохранена"})

compile_streak = {}     # path -> подряд не-компилируется
crash_streak = {t[0]: 0 for t in CRASH_TARGETS}
svc_last = {}           # service -> ts последнего поднятия

alert({"ev": "core_guard_start", "crash_targets": [t[0] for t in CRASH_TARGETS]})

while True:
    try:
        if os.path.exists(OFF):
            heartbeat({"state": "off"}); time.sleep(INTERVAL); continue
        now = time.time()
        reverts = 0; raised = []

        # --- Слой 1: компиляция-охрана всех ядровых файлов ---
        for src in core_files():
            good = GUARD + "/" + gname(src) + ".good.py"
            if compiles(src):
                if sha(src) != sha(good):
                    tmp = good + ".tmp.%d" % os.getpid()
                    try: shutil.copyfile(src, tmp); os.replace(tmp, good)
                    except Exception: pass
                compile_streak[src] = 0
            else:
                compile_streak[src] = compile_streak.get(src, 0) + 1
                if compile_streak[src] >= STREAK_REVERT and os.path.exists(good) and sha(src) != sha(good):
                    # для self_impl укажем группу рестарта
                    grp = None
                    for nm, csrc, _j, _l, g in CRASH_TARGETS:
                        if os.path.realpath(csrc) == src: grp = g
                    revert(os.path.basename(src), src, good, "compile_fail", grp); reverts += 1
                    compile_streak[src] = 0

        # --- Слой 2: краш-цикл self_impl по логу (компилируется, но не импортируется) ---
        for name, src, jsonl, slog, group in CRASH_TARGETS:
            good = GUARD + "/" + gname(os.path.realpath(src)) + ".good.py"
            healthy = (now - mtime(jsonl) < GOOD_FRESH)
            if healthy:
                crash_streak[name] = 0; continue
            lg = tail(slog); log_recent = (now - mtime(slog) < LOG_RECENT)
            crashloop = log_recent and ("Traceback" in lg) and any(e in lg for e in ERR_SIG)
            if crashloop:
                crash_streak[name] += 1
                if crash_streak[name] >= STREAK_REVERT and os.path.exists(good) and sha(src) != sha(good):
                    revert(name, src, good, "crashloop", group); reverts += 1
                    crash_streak[name] = 0
            else:
                crash_streak[name] = 0

        # --- Слой 3: поднять все упавшие службы ---
        try:
            r = subprocess.run("supervisorctl status", shell=True, timeout=30, capture_output=True, text=True)
            for line in (r.stdout or "").splitlines():
                parts = line.split()
                if len(parts) < 2: continue
                svc, state = parts[0], parts[1]
                if state in SVC_BAD and (now - svc_last.get(svc, 0) > SVC_COOLDOWN):
                    subprocess.run("supervisorctl start " + svc, shell=True, timeout=60, capture_output=True)
                    svc_last[svc] = now; raised.append(svc + "[" + state + "]")
        except Exception as e:
            alert({"ev": "svc_sweep_error", "err": str(e)[:200]})

        if raised:
            alert({"ev": "services_raised", "raised": raised})
        heartbeat({"state": "ok", "reverts_this_tick": reverts, "raised_this_tick": raised,
                   "guarded_files": len(core_files())})
    except Exception as e:
        try: alert({"ev": "guard_loop_error", "err": str(e)[:200]})
        except Exception: pass
    time.sleep(INTERVAL)
