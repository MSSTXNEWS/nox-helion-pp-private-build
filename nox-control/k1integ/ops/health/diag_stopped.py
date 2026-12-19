#!/usr/bin/env python3
"""Диагностика остановленных nox_selfheal / nox_model_manager и безопасный запуск. stdlib only.
diag  [prog..]  — только чтение: supervisor-статус, хвосты логов, пути flock в исходнике, держатели блокировок (/proc/locks + /proc/*/fd),
                  дубль-процессы по командной строке, флаги *.off, STOP. Печатает JSON с вердиктом и причиной.
start <prog> --yes [--clear-off-flag]  — запуск ТОЛЬКО если: нет STOP, нет живого держателя блокировки, нет дубль-процесса,
                  нет флага selfheal.off (его снимает лишь явный --clear-off-flag по слову владельца), программа есть в supervisor.
                  Без --yes печатает план и выходит rc=2. Секреты/STOP/каналы не трогает; stale lock-файл не удаляет (flock снимается ядром).
"""
import json, os, pathlib, re, subprocess, sys, time

ROOT = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
SUPCTL = os.environ.get("NOX_SUPERVISORCTL", "supervisorctl")
PROC = pathlib.Path(os.environ.get("NOX_PROC", "/proc"))
STOPS = ["/run/nox/STOP", str(ROOT / "STOP"), str(ROOT / "channel/STOP")]
PROGS = {
    "nox_model_manager": {"src": "ops/nox_manager/nox_manager_loop.py", "cmd_re": r"nox_manager_loop\.py", "logs": ["agent/out/nox_model_manager.log", "agent/out/nox_model_manager.err"], "off": []},
    "nox_selfheal": {"src": "ops/selfheal/nox_selfheal.py", "cmd_re": r"selfheal/nox_selfheal\.py", "logs": ["logs/nox_selfheal.log"], "off": ["state/selfheal.off"]},
}


def run(argv, t=20):
    try:
        p = subprocess.run(argv, capture_output=True, timeout=t); return p.returncode, p.stdout.decode(errors="replace")
    except Exception as e:
        return 127, str(e)


def tail(p, n=2000):
    try:
        with open(p, "rb") as f:
            f.seek(0, 2); sz = f.tell(); f.seek(max(0, sz - n)); return f.read().decode(errors="replace")
    except OSError:
        return None


def procs():
    out = []
    for d in PROC.iterdir():
        if d.name.isdigit():
            try: out.append((int(d.name), (d / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()))
            except OSError: pass
    return out


def lock_paths_from_source(src):
    """Находит в исходнике open(...)/Path(...) непосредственно перед fcntl.flock — путь(и) lock-файла (эвристика по тексту)."""
    try: lines = (ROOT / src).read_text(errors="replace").splitlines()
    except OSError: return []
    res = []
    for i, ln in enumerate(lines):
        if "fcntl.flock" in ln and "LOCK_NB" in ln:
            ctx = "\n".join(lines[max(0, i - 8):i + 1])
            res.append({"line": i + 1, "context": ctx[-500:], "literals": re.findall(r"[\"']([^\"']*(?:lock|\.pid)[^\"']*)[\"']", ctx)})
    return res


def holders(path):
    """pid'ы, у которых открыт файл path (сканирование /proc/*/fd) и ядерные записи /proc/locks по inode."""
    pids = []; ino = None
    try: ino = os.stat(path).st_ino
    except OSError: return {"exists": False, "pids": [], "locks": []}
    for pid, _ in procs():
        fd = PROC / str(pid) / "fd"
        try:
            for f in fd.iterdir():
                try:
                    if os.path.realpath(os.readlink(f)) == os.path.realpath(path): pids.append(pid); break
                except OSError: pass
        except OSError: pass
    locks = []
    try:
        for ln in (PROC / "locks").read_text().splitlines():
            if re.search(r":%d\b" % ino, ln): locks.append(ln.strip())
    except OSError: pass
    return {"exists": True, "inode": ino, "pids": pids, "locks": locks}


def diag_one(name):
    c = PROGS[name]; r = {"program": name}
    rc, out = run([SUPCTL, "status", name]); r["supervisor"] = out.strip()[:200]
    r["logs"] = {l: tail(ROOT / l) for l in c["logs"]}
    r["lock_sites"] = lock_paths_from_source(c["src"])
    cand = set()
    for s in r["lock_sites"]:
        for x in s["literals"]:
            opts = [x, str(ROOT) + x if x.startswith("/") else str(ROOT / x), str(ROOT / "state" / x.lstrip("/"))]
            cand |= {o for o in opts if os.path.exists(o)}
    cand |= {str(ROOT / "state/gpu.flock")} if name == "nox_model_manager" else set()
    r["locks"] = {p: holders(p) for p in sorted(cand) if os.path.exists(p)}
    me = os.getpid()
    r["duplicate_procs"] = [{"pid": p, "cmd": cmd[:200]} for p, cmd in procs() if re.search(c["cmd_re"], cmd) and p != me and "diag_stopped" not in cmd]
    r["off_flags"] = {f: os.path.exists(ROOT / f) for f in c["off"]}
    r["stop"] = [p for p in STOPS if os.path.lexists(p)]
    txt = " ".join(v or "" for v in r["logs"].values())
    why = []
    if "BlockingIOError" in txt: why.append("flock LOCK_NB: BlockingIOError — блокировку держит другой экземпляр (или fd, унаследованный потомком)")
    if "MODEL_SERVER_UNAVAILABLE" in txt: why.append("hold MODEL_SERVER_UNAVAILABLE — менеджер не нашёл модельный сервер")
    if any(r["off_flags"].values()): why.append("флаг *.off присутствует — служба отключена намеренно")
    if r["stop"]: why.append("STOP активен")
    if not why and "STOPPED" in r["supervisor"]: why.append("причина остановки в логах не найдена (лог пуст/ротирован) — UNKNOWN")
    r["causes"] = why
    live_holder = any(v["pids"] for v in r["locks"].values()) or bool(r["duplicate_procs"])
    r["safe_to_start"] = (not r["stop"]) and (not live_holder) and not any(r["off_flags"].values()) and "STOPPED" in r["supervisor"]
    r["blockers"] = [b for b, on in (("STOP", r["stop"]), ("live_holder_or_duplicate", live_holder), ("off_flag", any(r["off_flags"].values())),
                                      ("not_STOPPED_in_supervisor", "STOPPED" not in r["supervisor"])) if on]
    return r


def start(name, yes, clear_off):
    d = diag_one(name)
    if clear_off and d["off_flags"]:
        for f, on in d["off_flags"].items():
            if on and yes: os.rename(ROOT / f, str(ROOT / f) + ".cleared_%d" % time.time())
        d = diag_one(name)
    if not d["safe_to_start"]:
        return 3, {"result": "REFUSED", "blockers": d["blockers"], "diag": d}
    if not yes: return 2, {"result": "PLAN", "would_run": [SUPCTL, "start", name], "diag_blockers": d["blockers"]}
    rc, out = run([SUPCTL, "start", name], 60); time.sleep(8)
    rc2, st = run([SUPCTL, "status", name])
    return (0 if "RUNNING" in st else 1), {"result": "STARTED" if "RUNNING" in st else "START_FAILED", "start_out": out.strip()[:200], "status": st.strip()}


if __name__ == "__main__":
    a = sys.argv[1:] or ["diag"]
    if a[0] == "diag":
        names = a[1:] or list(PROGS); print(json.dumps({n: diag_one(n) for n in names if n in PROGS}, ensure_ascii=False, indent=1))
    elif a[0] == "start" and len(a) > 1 and a[1] in PROGS:
        rc, o = start(a[1], "--yes" in a, "--clear-off-flag" in a); print(json.dumps(o, ensure_ascii=False, indent=1)); sys.exit(rc)
    else: sys.exit("usage: diag [prog..] | start <prog> --yes [--clear-off-flag]")
