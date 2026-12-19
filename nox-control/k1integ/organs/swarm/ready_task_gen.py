#!/usr/bin/env python3
"""ready_task_gen — генератор РЕАЛЬНЫХ ready-задач для nox_swarm_100ch/ready_safe_batch.jsonl (загрузка 90–95 % только настоящей работой).
Формат строки — как на K1 (lane-bpeek1): {"task_id","title","carrier","handler","apply_allowed":true,"status":"READY_SAFE"} (+src, ts).
Только safe-handler `code_check` (organs/swarm/safe_handlers.py: читает файл carrier, считает строки и sha256[:12]; без записи/сети/исполнения).
ВАЖНО: carrier = реальный проверяемый файл (не safe_handlers.py для всех карточек — тогда проверялся бы один и тот же файл, это не работа).
Источники: (1) файлы под ROOT (organs, ops, features, services, subagents, proxy, config, swap, scripts, agent); task_id =
codecheck:<relpath>@<sha8(размер+mtime)> — изменённый файл даёт новую реальную проверку, неизменённый — дубликатов нет;
(2) карточки state/proposals/canon_gap/cards.jsonl: если в title/текстах карточки назван существующий путь — задача canon_gap:<card_id>:codecheck на этот файл;
карточки без существующего пути НЕ превращаются в задачи (нет работы — нет задачи).
Подача только при нехватке работы: ready_work (state/nox_subagents/scaler.status.json -> utilization_control.ready_work) < --min-ready; источника нет — HOLD.
STOP не обходит. Запись — fcntl.flock + fsync, только append. Исчерпали реальные файлы — честно EXHAUSTED.
Запуск: ready_task_gen.py once [--n 300] [--min-ready 50] [--dry] [--force] | loop [--every 60] | status
"""
import fcntl, hashlib, json, os, pathlib, re, sys, time

ROOT = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
BATCH = pathlib.Path(os.environ.get("NOX_READY_BATCH", str(ROOT / "state/proposals/contracts/ready_safe_batch.jsonl")))
CARDS = pathlib.Path(os.environ.get("NOX_CARDS", str(ROOT / "state/proposals/canon_gap/cards.jsonl")))
SCALER = pathlib.Path(os.environ.get("NOX_SCALER_STATUS", str(ROOT / "state/nox_subagents/scaler.status.json")))
STOPS = ["/run/nox/STOP", str(ROOT / "STOP"), str(ROOT / "channel/STOP")]
TOPS = ("organs", "ops", "features", "services", "subagents", "proxy", "config", "swap", "scripts", "agent")
EXT = {".py", ".sh", ".json", ".yaml", ".yml", ".md", ".conf", ".toml"}
SKIP = {"node_modules", ".git", "__pycache__", "venv", "models", "_to_delete_20261219", "out", "conf_backup", "cache", "logs", "state"}
MAX_FILE = 4 * 1024 * 1024
MAX_BATCH_LINES = 300_000
PATH_RE = re.compile(r"\b((?:%s)/[\w./+-]+\.(?:py|sh|json|yaml|yml|md|conf|toml))\b" % "|".join(TOPS))
SRC = "k1d_ready_task_gen"


def stopped(): return any(os.path.lexists(p) for p in STOPS)


def ready_work():
    try:
        d = json.loads(SCALER.read_text()); v = (d.get("utilization_control") or {}).get("ready_work", d.get("ready_work"))
        return int(v) if v is not None else None
    except Exception:
        return None


def existing_ids():
    have = set(); lines = 0
    try:
        for ln in open(BATCH, encoding="utf-8", errors="replace"):
            lines += 1
            try: have.add(json.loads(ln)["task_id"])
            except Exception: pass
    except FileNotFoundError: pass
    return have, lines


def sig_of(p):
    st = p.stat(); return hashlib.sha256(("%d:%d" % (st.st_size, int(st.st_mtime))).encode()).hexdigest()[:8]


def ok_file(p):
    try: return p.is_file() and 0 < p.stat().st_size <= MAX_FILE
    except OSError: return False


def task(tid, rel, title):
    return {"task_id": tid, "title": title[:140], "carrier": rel, "handler": "code_check", "apply_allowed": True, "status": "READY_SAFE", "src": SRC, "ts": int(time.time())}


def card_tasks():
    try: f = open(CARDS, encoding="utf-8", errors="replace")
    except FileNotFoundError: return
    with f:
        for ln in f:
            try: d = json.loads(ln)
            except ValueError: continue
            cid = d.get("card_id")
            if not cid: continue
            for m in PATH_RE.findall(json.dumps(d, ensure_ascii=False)):
                p = ROOT / m
                if ok_file(p): yield task("canon_gap:%s:codecheck@%s" % (cid, sig_of(p)), m, "%s code_check %s" % (cid, m)); break


def file_tasks():
    for top in TOPS:
        base = ROOT / top
        if not base.is_dir(): continue
        for dp, dns, fns in os.walk(base):
            dns[:] = sorted(d for d in dns if d not in SKIP)
            for f in sorted(fns):
                p = pathlib.Path(dp) / f
                if p.suffix.lower() not in EXT or ".bak" in f or not ok_file(p): continue
                rel = str(p.relative_to(ROOT)); yield task("codecheck:%s@%s" % (rel, sig_of(p)), rel, "code_check " + rel)


def generate(n):
    have, lines = existing_ids(); out = []
    if lines >= MAX_BATCH_LINES: return out, "BATCH_FULL"
    seen = set()
    for t in (x for g in (card_tasks(), file_tasks()) for x in g):
        if t["task_id"] in have or t["task_id"] in seen: continue
        seen.add(t["task_id"]); out.append(t)
        if len(out) >= n: break
    return out, ("OK" if out else "EXHAUSTED")


def append(tasks):
    BATCH.parent.mkdir(parents=True, exist_ok=True)
    with open(BATCH, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try: f.write("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks)); f.flush(); os.fsync(f.fileno())
        finally: fcntl.flock(f, fcntl.LOCK_UN)


def once(n=300, min_ready=50, dry=False, force=False):
    r = {"ts": int(time.time())}
    if stopped(): r["status"] = "STOP"; return r
    rw = ready_work(); r["ready_work"] = rw
    if rw is None and not force: r["status"] = "HOLD"; r["why"] = "scaler.status.json недоступен (--force подаёт без проверки)"; return r
    if rw is not None and rw >= min_ready and not force: r["status"] = "SKIP_ENOUGH_WORK"; return r
    tasks, st = generate(n); r["status"] = st; r["generated"] = len(tasks)
    if tasks and not dry: append(tasks); r["appended"] = len(tasks)
    if tasks: r["sample"] = [t["task_id"] for t in tasks[:3]]
    return r


if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    def opt(k, d): return type(d)(a[a.index(k) + 1]) if k in a else d
    if a[0] == "once": print(json.dumps(once(opt("--n", 300), opt("--min-ready", 50), "--dry" in a, "--force" in a), ensure_ascii=False))
    elif a[0] == "loop":
        while True:
            print(json.dumps(once(opt("--n", 300), opt("--min-ready", 50)), ensure_ascii=False), flush=True); time.sleep(opt("--every", 60))
    elif a[0] == "status":
        have, lines = existing_ids(); print(json.dumps({"batch": str(BATCH), "lines": lines, "ready_work": ready_work(), "stop": stopped(),
                                                        "k1d_generated": sum(1 for x in have if x.startswith(("codecheck:", "canon_gap:")) and ":codecheck" in x)}))
    else: sys.exit("usage: once|loop|status")
