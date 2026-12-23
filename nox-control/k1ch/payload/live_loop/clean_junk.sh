#!/usr/bin/env bash
# Уборка восстановимого мусора K1. По умолчанию только показывает (dry-run); удаляет с --apply.
#   clean_junk.sh [--apply] [--only=a,b] [--with=playwright] [--log=ФАЙЛ]
# NOX_CLEAN_ROOT=/каталог — прогон на копии дерева (для проверки).
exec python3 -I - "$@" <<'PY'
import os, sys, time, shutil, fnmatch, fcntl, stat

ROOT = os.path.realpath(os.environ.get("NOX_CLEAN_ROOT") or "/")
def R(p): return os.path.join(ROOT, p.lstrip("/"))
NOX = R("/workspace/nox")

DEFAULT = ["pycache", "pip", "npm", "partial", "rotlogs", "panelprev", "webbak"]
OPTIONAL = ["playwright"]                    # восстановимо только повторной загрузкой
apply, only, extra, log = False, None, [], None
for a in sys.argv[1:]:
    if a == "--apply": apply = True
    elif a == "--dry-run": pass
    elif a.startswith("--only="): only = a[7:].split(",")
    elif a.startswith("--with="): extra = a[7:].split(",")
    elif a.startswith("--log="): log = a[6:]
    else: sys.exit("неизвестный аргумент: " + a)
cats = only if only is not None else DEFAULT + extra
bad = set(cats) - set(DEFAULT + OPTIONAL)
if bad: sys.exit("неизвестная категория: " + ",".join(sorted(bad)))

# Жёсткие исключения: любой компонент пути (относительно ROOT) или имя файла
PROT_NAMES = {"models", "warm", "state", "secrets", ".git", "tmp", "hf_home", ".hf_home", "corpus", "data", "memory", "brain"}
PROT_GLOBS = ("cascade*",)
WEIGHTS = (".gguf", ".safetensors", ".pt", ".pth", ".onnx", ".ckpt", ".bin")

def parts(p): return os.path.relpath(p, ROOT).split(os.sep)
def protected_name(n): return n in PROT_NAMES or any(fnmatch.fnmatch(n, g) for g in PROT_GLOBS)
def protected(p):
    ps = parts(p)
    return ps[0] == ".." or any(protected_name(x) for x in ps)
def real(p): return os.path.realpath(p) == os.path.abspath(p)   # ни сам путь, ни родитель не симлинк

def open_paths():
    s = set()
    try: pids = [x for x in os.listdir("/proc") if x.isdigit()]
    except OSError: return s
    for pid in pids:
        try:
            for fd in os.listdir("/proc/%s/fd" % pid):
                try: s.add(os.readlink("/proc/%s/fd/%s" % (pid, fd)))
                except OSError: pass
        except OSError: pass
    return s
OPEN = open_paths()
def in_use(p): return any(o == p or o.startswith(p + os.sep) for o in OPEN)

def walk(top):
    if not os.path.isdir(top) or not real(top) or protected(top): return
    dev = os.lstat(top).st_dev
    for d, dirs, files in os.walk(top, followlinks=False):
        keep = []
        for x in dirs:
            p = os.path.join(d, x)
            try: s = os.lstat(p)
            except OSError: continue
            if stat.S_ISDIR(s.st_mode) and s.st_dev == dev and not protected_name(x): keep.append(x)
        dirs[:] = keep
        yield d, dirs, files

def size(p):
    """Занятые байты (как du), без симлинков-переходов; жёсткие ссылки, живущие вне p, не освобождаются."""
    seen = {}
    def add(q):
        try: s = os.lstat(q)
        except OSError: return
        k = (s.st_dev, s.st_ino)
        n, _, _ = seen.get(k, (0, 0, 0))
        seen[k] = (n + 1, s.st_nlink if not stat.S_ISDIR(s.st_mode) else 1, s.st_blocks * 512)
    add(p)
    if os.path.isdir(p) and not os.path.islink(p):
        for d, dirs, files in os.walk(p):
            for x in dirs + files: add(os.path.join(d, x))
    return sum(b for n, links, b in seen.values() if n >= links)

def holds_protected(p):
    """Внутри каталога-кандидата есть веса или защищённое имя -> не трогаем целиком."""
    for d, dirs, files in os.walk(p):
        if any(protected_name(x) for x in dirs): return True
        if any(f.lower().endswith(WEIGHTS) for f in files): return True
    return False

def old(p, days): return time.time() - os.lstat(p).st_mtime > days * 86400

def c_pycache():
    for top in (R("/workspace"), R("/root")):
        for d, dirs, files in walk(top):
            if os.path.basename(d) == "__pycache__":
                dirs[:] = []
                for f in files:
                    if f.endswith((".pyc", ".pyo")) or ".pyc." in f: yield os.path.join(d, f)
def c_pip():
    yield from children(R("/root/.cache/pip"))
def c_npm():
    for s in ("_cacache", "_logs", "_npx"): yield from children(R("/root/.npm/" + s))
def c_playwright():
    yield from children(R("/root/.cache/ms-playwright"))
def children(d):
    if os.path.isdir(d) and real(d):
        for n in os.listdir(d): yield os.path.join(d, n)
def c_partial():
    for top in (R("/workspace"), R("/root/.cache")):
        for d, _, files in walk(top):
            for f in files:
                p = os.path.join(d, f)
                if f.endswith((".incomplete", ".crdownload", ".partial")) and old(p, 3): yield p
def c_rotlogs():
    for top in (NOX, R("/var/log")):
        for d, _, files in walk(top):
            for f in files:
                p = os.path.join(d, f)
                if (fnmatch.fnmatch(f, "*.log.[0-9]*") or f.endswith(".log.gz")) and old(p, 7): yield p
def c_panelprev():
    base = os.path.join(NOX, "web/site")
    l = sorted(x for x in children(base) if fnmatch.fnmatch(os.path.basename(x), "panel.prev.2*Z")
               and os.path.isdir(x) and not os.path.islink(x))
    yield from l[:-2]                          # две последние копии остаются для отката
def c_webbak():
    for p in children(os.path.join(NOX, "webserve")):
        if ".js.bak_" in os.path.basename(p) and os.path.isfile(p) and old(p, 7): yield p

os.umask(0o077)
log = log or os.path.join(NOX, "ops/clean_junk.log")
def journal(line):
    try:
        os.makedirs(os.path.dirname(log), exist_ok=True)
        fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        os.write(fd, (time.strftime("%FT%TZ ", time.gmtime()) + line + "\n").encode("utf-8", "replace")); os.close(fd)
    except OSError as e: print("журнал недоступен:", e, file=sys.stderr)

lk = os.open(os.path.dirname(os.path.realpath(sys.executable)), os.O_RDONLY)  # один запуск за раз, без файла-замка
try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError: sys.exit("уже выполняется")

mode = "APPLY" if apply else "DRY-RUN"
journal("start " + mode + " " + ",".join(cats))
total = errors = 0
for cat in cats:
    n = b = skipped = 0
    for p in list(globals()["c_" + cat]()):
        try:
            if protected(p) or not real(os.path.dirname(p)): skipped += 1; continue
            link = os.path.islink(p); isdir = os.path.isdir(p) and not link
            if link and cat != "pip" and cat != "npm": skipped += 1; continue
            if in_use(p) or (isdir and holds_protected(p) and cat not in ("pip", "npm", "playwright")): skipped += 1; continue
            s = size(p)
            if apply:
                if isdir: shutil.rmtree(p)          # rmtree не следует по симлинкам
                else: os.unlink(p)
                journal("del %s %d %r" % (cat, s, p))
                if cat == "pycache":
                    try: os.rmdir(os.path.dirname(p))
                    except OSError: pass
            elif cat != "pycache": print("  %12d  %s" % (s, p))
            n += 1; b += s
        except OSError as e:
            errors += 1; journal("err %s %r %s" % (cat, p, e))
    total += b
    line = "%-10s объектов=%d байт=%d (%.3f ГиБ) пропущено=%d" % (cat, n, b, b / 2**30, skipped)
    print(line); journal(line)
line = "%s ИТОГО %d байт (%.3f ГиБ), ошибок=%d" % (mode, total, total / 2**30, errors)
print(line); journal(line)
sys.exit(1 if errors else 0)
PY
