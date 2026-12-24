#!/usr/bin/env python3
"""Чинит битый YAML BODY :8104 из исправной резервной копии. Ничего не удаляет. Запускает владелец/лидер."""
import difflib, os, re, shutil, subprocess, sys, time, urllib.request
import yaml

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
NAME, SVC = "nox_cascade_draft_recovery", "nox_cascade_draft_recovery"
PORT = 8104

def say(*a): print(*a, flush=True)
def parse(p):
    try:
        with open(p, encoding="utf-8") as f: d = yaml.safe_load(f)
        return d if isinstance(d, dict) and d else None
    except Exception: return None

for s in ("STOP", "channel/STOP", "state/STOP"):
    if os.path.exists(os.path.join(ROOT, s)): sys.exit("СТОП-файл есть: " + s + ". Ничего не делаю.")
found = []
for d, dirs, files in os.walk(ROOT):
    dirs[:] = [x for x in dirs if x not in ("models", "warm", "secrets", ".git", "node_modules")]
    found += [os.path.join(d, f) for f in files if NAME in f and (".yaml" in f or ".yml" in f)]
live = sorted([p for p in found if os.path.basename(p) == NAME + ".yaml"], key=os.path.getmtime, reverse=True)
if not live: sys.exit("Не найден " + NAME + ".yaml под " + ROOT)
if len(live) > 1: sys.exit("Несколько файлов, не угадываю:\n" + "\n".join(live))
target = live[0]
say("Файл:", target)
if parse(target):
    say("YAML уже читается — файл не меняю.")
    changed = None
else:
    # копия с меньшим числом разных моделей (например, всё заменено на одну) не берётся
    def models(p): return len(set(re.findall(r"[^\s\"']+\.gguf", open(p, encoding="utf-8", errors="replace").read())))
    need = models(target)
    good = sorted([p for p in found if p != target and parse(p) and models(p) >= need], key=os.path.getmtime, reverse=True)
    if not good:
        say("Исправной копии нет. Строки 1-20 файла:")
        say("".join(open(target, encoding="utf-8", errors="replace").readlines()[:20]))
        sys.exit("Ничего не изменено. Пришли этот вывод.")
    say("Беру копию:", good[0])
    old = open(target, encoding="utf-8", errors="replace").readlines()
    new = open(good[0], encoding="utf-8").readlines()
    say("".join(list(difflib.unified_diff(old, new, "было", "станет", n=0))[:40]))
    changed = target + ".before_fix_" + time.strftime("%Y%m%d_%H%M%S")
    shutil.copy2(target, changed)
    shutil.copyfile(good[0], target)
    say("Прежний файл сохранён:", changed)

def up():
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/health" % PORT, timeout=3) as r: return r.status == 200
    except Exception: return False

def ctl(*a):
    r = subprocess.run(["supervisorctl", *a], capture_output=True, text=True, timeout=120)
    say((r.stdout + r.stderr).strip()[-1500:])

if up(): sys.exit(":8104 уже отвечает, перезапуск не нужен.")
ctl("restart", SVC)
for i in range(60):
    if up():
        say("ГОТОВО: :8104 отвечает. Теперь проверь чат в вебе."); sys.exit(0)
    time.sleep(3)
say("НЕ ПОДНЯЛСЯ за 180 с. Хвост лога:")
ctl("tail", "-1500", SVC, "stderr")
if changed:
    shutil.copy2(changed, target); say("Файл возвращён как был.")
sys.exit(1)
