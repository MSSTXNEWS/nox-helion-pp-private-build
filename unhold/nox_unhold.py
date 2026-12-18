#!/usr/bin/env python3
"""nox_unhold — осознанное автоснятие и устранение причин HOLD (K1, 24/7).
Python 3 stdlib. Режимы: файл state/unhold/MODE = diagnose (по умолчанию) | apply.
Правила: STOP только читается; каналы связи не трогаются; веса/файлы не удаляются;
OWNER-класс не исправляется; "снято" только с квитанцией проверенного факта (PRIN-007)."""
import glob, hashlib, json, os, re, shutil, signal, subprocess, sys, time, urllib.request

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
ST = os.path.join(ROOT, "state", "unhold")
INTERVAL = int(os.environ.get("NOX_UNHOLD_INTERVAL", "600"))
SUPCTL = os.environ.get("NOX_SUPERVISORCTL", "supervisorctl")
ADVISOR_URL = os.environ.get("NOX_ADVISOR_URL", "http://127.0.0.1:8200")
RES = {"vram_gb": 3, "ram_gb": 10, "ssd_gib": 22}
PROTECTED = {"nox_drive_channel", "nox_control_poll", "supervisord", "cron", "caddy", "instance_portal",
             "web_chat_auth", "web_chat_tunnel", "syncthing", "rclone_bridge", "nox_unhold"}
PROTECTED_RE = re.compile(r"(nox_drive_channel|nox_control_poll|caddy|instance_portal|web_chat_auth|web_chat_tunnel|syncthing|rclone_bridge|supervisord|^cron)")
SERVICE_MODELS = re.compile(r"(bge-m3|rerank|Qwen3Guard|Kokoro|faster-whisper|nsfw|age|prompt-guard)", re.I)
OWNER_RE = [
    (re.compile(r"HF[- ]?токен|hf_token|Prompt-Guard", re.I), "HF-токен (вводит только владелец)",
     "владелец вручную на K1: `huggingface-cli login` (токен никому не пересылать)"),
    (re.compile(r"деплой|ops-activate|\bmain\b", re.I), "деплой/main/ops-activate", "решение владельца: разрешить деплой или отказать"),
    (re.compile(r"постоянн\w+ удален|удалени\w+ на Диске", re.I), "постоянное удаление на Диске", "владелец подтверждает удаление в Drive"),
    (re.compile(r"OD-(05|06|09|11|12|26|28|29|30)\b"), "решение владельца OD", "ответить на пункт OD в карточке решений"),
    (re.compile(r"Решение владельца|решение владельца", re.I), "нужно решение владельца", "ответить владельцу: выбрать вариант из «что_делать_v2»"),
]
BLK_SEED = {"07": "снят", "01": "условно", "03": "условно", "04": "в процессе", "05": "в процессе", "11": "в процессе",
            "13": "в процессе", "15": "в процессе", "06": "HOLD", "09": "HOLD", "10": "HOLD", "16": "HOLD", "17": "HOLD",
            "02": "owner", "08": "owner", "12": "owner", "14": "owner", "18": "owner"}
TA_HOLD = {"needs_contract", "needs_advisor", "review_failed"}


def P(*a): return os.path.join(ST, *a)
def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
def log(m):
    os.makedirs(ST, exist_ok=True)
    with open(P("nox_unhold.log"), "a") as f: f.write("%s %s\n" % (now(), m))
def jload(p, d=None):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d
def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t = p + ".tmp"
    with open(t, "w") as f: json.dump(o, f, ensure_ascii=False, indent=1)
    os.replace(t, p)
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def sh(cmd, t=20):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=t)
        return r.returncode, r.stdout.decode(errors="replace"), r.stderr.decode(errors="replace")
    except Exception as e: return 127, "", repr(e)

# ---------- STOP / режим / резервы ----------
def stop_present():
    return any(os.path.lexists(p) for p in (os.path.join(ROOT, "channel", "STOP"), os.path.join(ROOT, "STOP"), "/run/nox/STOP"))
def mode():
    try: m = open(P("MODE")).read().strip().lower()
    except Exception: m = "diagnose"
    return "apply" if m == "apply" else "diagnose"
def reserves():
    r = {}
    try:
        for l in open("/proc/meminfo"):
            if l.startswith("MemAvailable"): r["ram_gb"] = round(int(l.split()[1]) / 1048576, 1)
    except Exception: r["ram_gb"] = None
    try:
        s = os.statvfs(ROOT); r["ssd_gib"] = round(s.f_bavail * s.f_frsize / 2**30, 1)
    except Exception: r["ssd_gib"] = None
    rc, out, _ = sh(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"], 8)
    try:
        free = sum(int(b.split(",")[1]) - int(b.split(",")[0]) for b in out.strip().splitlines()) / 1024
        r["vram_gb"] = round(free, 1)
    except Exception: r["vram_gb"] = None
    r["ok"] = all(r.get(k) is not None and r[k] >= RES[k] for k in RES)
    r["unmeasured"] = [k for k in RES if r.get(k) is None]
    return r
def load_ok():
    try:
        return os.getloadavg()[0] <= 0.8 * (os.cpu_count() or 1)
    except Exception: return True

# ---------- СБОР ----------
def blk_titles():
    t = {}
    for p in glob.glob(os.path.join(ROOT, "docs", "**", "*ONEMIND*"), recursive=True)[:5]:
        try:
            for m in re.finditer(r"BLK-K1-(\d\d)[^\n]{0,160}", open(p, errors="replace").read()): t.setdefault(m.group(1), m.group(0))
        except Exception: pass
    return t
def collect():
    H = []
    titles = blk_titles()
    for n, s in BLK_SEED.items():
        if s != "снят":
            H.append({"id": "BLK-K1-" + n, "src": "blk", "status": s, "text": titles.get(n, "BLK-K1-" + n), "seed": True})
    for p in (os.path.join(ROOT, "docs", "catalog", "CATALOG_V2_20261218.json"), P("cache", "catalog_v2.json")):
        c = jload(p)
        if c:
            for it in c.get("items", []):
                s = it.get("статус_v2", "")
                if s in ("ИНТЕГРИРОВАНО", "ДУБЛЬ"): continue
                H.append({"id": "CAT:" + it["id"], "src": "catalog", "status": s, "item": it,
                          "text": " ".join(str(it.get(k, "")) for k in ("название", "что_делать_v2", "доказательство_v2"))})
            break
    rp = os.path.join(ROOT, "state", "task_admin", "registry.json")
    try: big = os.path.getsize(rp) > 150 << 20
    except Exception: big = False
    if big: H.append({"id": "TASKADMIN:registry", "src": "state", "status": "не измерено", "text": "registry.json >150 МБ: не читаю целиком (не измерено)"})
    reg = None if big else jload(rp)
    tasks = reg if isinstance(reg, list) else (reg.get("tasks", reg) if isinstance(reg, dict) else [])
    if isinstance(tasks, dict): tasks = [dict(v, id=v.get("id", k)) for k, v in tasks.items() if isinstance(v, dict)]
    for t in tasks if isinstance(tasks, list) else []:
        if not isinstance(t, dict): continue
        s = str(t.get("status") or t.get("state") or "")
        u = t.get("updated_ts") or t.get("updated") or t.get("claimed_at") or t.get("created")
        try: age = time.time() - float(u)
        except Exception: age = None
        stale = s == "open" and (age is None or age > 86400)
        if s in TA_HOLD or stale:
            H.append({"id": "TASK:" + str(t.get("id")), "src": "taskadmin", "status": s, "text": str(t.get("title") or t.get("name") or t)[:200]})
    rc, out, err = sh([SUPCTL, "status"], 20)
    for l in out.splitlines():
        m = re.match(r"(\S+)\s+(FATAL|BACKOFF|EXITED|STOPPED|UNKNOWN)\b(.*)", l)
        if m and m.group(1) != "nox_unhold":
            H.append({"id": "SUP:" + m.group(1), "src": "supervisor", "status": m.group(2), "text": l.strip()[:200]})
    for d in ("rebuild_20261218", "pilot"):
        for p in glob.glob(os.path.join(ROOT, "state", d, "*.json"))[:50]:
            j = jload(p)
            if isinstance(j, dict) and re.search(r"hold|blocked|needs_", json.dumps(j.get("status", j.get("state", ""))), re.I):
                H.append({"id": "STATE:%s/%s" % (d, os.path.basename(p)), "src": "state", "status": str(j.get("status", j.get("state")))[:60], "text": str(j)[:200]})
    return H, (rc, err[:200])

# ---------- ДИАГНОЗ ----------
def diagnose(h, rebuild_done):
    t, s, src = h["text"], h["status"], h["src"]
    for rx, what, cmd in OWNER_RE:
        if rx.search(t) or rx.search(s): return dict(cls="OWNER", cause=what, need=what, cmd=cmd)
    if src == "blk":
        if s == "owner": return dict(cls="OWNER", cause="класс owner (ONEMIND 555 §II-03)", need=t, cmd="решение владельца по " + h["id"])
        return dict(cls="ADVISOR", cause="блокер %s: причина не определена кодом (%s)" % (h["id"], s))
    if src == "supervisor":
        name = h["id"][4:]
        if name in PROTECTED or PROTECTED_RE.search(name) or not name.startswith("nox_"):
            return dict(cls="OWNER", cause="защищённая/нетипичная программа — не трогаю", need=name, cmd="supervisorctl status " + name)
        if h["status"] in ("FATAL", "BACKOFF"): return dict(cls="AUTO", cause="программа упала (%s)" % s, rb="supervisor_restart", arg=name)
        if h["status"] == "STOPPED" and rebuild_done: return dict(cls="AUTO", cause="остановлена, пересборка завершена", rb="supervisor_restart", arg=name)
        return dict(cls="ADVISOR", cause="остановлена/завершена; пересборка не завершена или причина неизвестна (%s)" % s)
    if src == "catalog":
        it = h["item"]
        if s in ("СКАЧАТЬ", "СКАЧАТЬ/СОБРАТЬ"):
            d = it.get("пакет_no")
            return dict(cls="AUTO", cause="пакет не скачан/не проверен", rb="pkg_verify", arg=it) if d else dict(cls="ADVISOR", cause="нет номера пакета в каталоге")
        if s.startswith("HOLD"): return dict(cls="ADVISOR", cause="HOLD каталога: " + str(it.get("что_делать_v2", ""))[:120])
        if s == "ПОДКЛЮЧИТЬ": return dict(cls="ADVISOR", cause="установлено, не привязано к контуру (шаг интегратора)")
        return dict(cls="ADVISOR", cause="нет данных проверки (НЕ ПРОВЕРЕНО)")
    if src == "taskadmin":
        return dict(cls="ADVISOR", cause="задача TaskAdmin в состоянии %s" % s)
    return dict(cls="ADVISOR", cause="состояние " + s)

# ---------- RUNBOOK (белый список) ----------
def snapshot(tag, paths):
    d = P("rollback", time.strftime("%Y%m%dT%H%M%S") + "_" + re.sub(r"\W", "_", tag)[:40]); os.makedirs(d, exist_ok=True)
    for p in paths:
        if os.path.isfile(p): shutil.copy2(p, d)
    jsave(os.path.join(d, "meta.json"), {"tag": tag, "paths": paths, "ts": now()})
    return d
def rb_supervisor_restart(name):
    if name in PROTECTED or PROTECTED_RE.search(name) or not name.startswith("nox_"): return False, "protected", ""
    snapshot("sup_" + name, [])
    before = sh([SUPCTL, "status", name])[1].strip()
    sh([SUPCTL, "start", name], 60); time.sleep(int(os.environ.get("NOX_UNHOLD_SETTLE", "10")))
    after = sh([SUPCTL, "status", name])[1].strip()
    return bool(re.search(r"\bRUNNING\b", after)), before, after
def rb_pkg_verify(it):
    no = it.get("пакет_no"); ds = glob.glob(os.path.join(ROOT, "pkg", "%03d_*" % int(no))) if str(no).isdigit() else []
    if not ds: return False, "нет каталога пакета", ""
    meta = jload(os.path.join(ds[0], "META.json"), {})
    want = meta.get("sha256") or it.get("sha_первоисточника")
    files = [f for f in glob.glob(os.path.join(ds[0], "*")) if os.path.isfile(f) and not f.endswith("META.json")]
    if not files or not want: return False, "нет файла или эталонного sha256 (не доказано)", ""
    got = sha256(files[0])
    return got == want, "sha256 ожидался " + want[:16], "файл %s sha256 %s" % (os.path.basename(files[0]), got)
def rb_stale_lock(path):
    pid = None
    try: pid = int(open(path).read().split()[0])
    except Exception: pass
    if pid and os.path.exists("/proc/%d" % pid): return False, "PID жив", ""
    d = snapshot("lock", [path]); shutil.move(path, os.path.join(d, os.path.basename(path) + ".moved"))
    return (not os.path.exists(path)), path, "lock убран в откат-папку"
def stale_locks():
    out = []
    for p in glob.glob(os.path.join(ROOT, "state", "**", "*.lock"), recursive=True)[:300]:
        if "/unhold/" in p or time.time() - os.path.getmtime(p) < 3600: continue
        try: pid = int(open(p).read().split()[0])
        except Exception: pid = None
        if pid and not os.path.exists("/proc/%d" % pid): out.append(p)  # пустые flock-файлы не трогаем
    return out
RUNBOOKS = {"supervisor_restart": rb_supervisor_restart, "pkg_verify": rb_pkg_verify, "stale_lock": rb_stale_lock}

# ---------- Реестр / квитанции ----------
def receipt(**r):
    r["time"] = now()
    with open(P("receipts.jsonl"), "a") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
def advisor_ask(cause, hid):
    body = json.dumps({"model": "analyze", "max_tokens": 250, "messages": [{"role": "user", "content":
        "K1 HOLD %s. Причина (из файлов): %s. Дай краткую гипотезу как снять без удаления весов, 3 пункта." % (hid, cause)}]}).encode()
    try:
        rq = urllib.request.Request(ADVISOR_URL + "/v1/chat/completions", body, {"Content-Type": "application/json"})
        txt = json.loads(urllib.request.urlopen(rq, timeout=90).read())["choices"][0]["message"]["content"]
        with open(P("ADVISOR_NOTES.jsonl"), "a") as f:
            f.write(json.dumps({"id": hid, "time": now(), "fingerprint": hashlib.sha256(txt.encode()).hexdigest()[:16], "hypothesis": txt[:1200]}, ensure_ascii=False) + "\n")
        return True
    except Exception: return False
def advisor_alive():
    try: return urllib.request.urlopen(ADVISOR_URL + "/v1/models", timeout=5).status == 200
    except Exception: return False

def write_owner_queue(items):
    L = ["# OWNER_QUEUE — что нужно от владельца (%s)\n" % now()]
    seen = {}
    for h, d in items: seen.setdefault(d["need"], []).append((h["id"], d["cmd"]))
    for need, v in seen.items():
        L.append("- **%s** — %d поз.: %s\n  - команда/действие: %s" % (need, len(v), ", ".join(i for i, _ in v[:8]), v[0][1]))
    with open(P("OWNER_QUEUE.md"), "w") as f: f.write("\n".join(L) + "\n")

def wave_cap():
    w = jload(P("wave.json"), {"cap": 3, "green": 0}); return w
def wave_update(w, applied, failed):
    if failed: w.update(cap=3, green=0)
    elif applied:
        w["green"] += 1
        if w["green"] >= 2: w.update(cap={3: 10, 10: 30}.get(w["cap"], 30), green=0)
    jsave(P("wave.json"), w)

# ---------- ЦИКЛ ----------
def cycle():
    os.makedirs(ST, exist_ok=True)
    if stop_present():
        jsave(P("status.json"), {"time": now(), "state": "STOP", "note": "STOP присутствует: ничего не меняю"}); return "STOP"
    md = mode(); R = reserves()
    led = jload(P("ledger.json"), {})
    H, supinfo = collect()
    rebuild_done = os.path.exists(P("REBUILD_DONE"))
    stats = {"found": len(H), "AUTO": 0, "ADVISOR": 0, "OWNER": 0, "fixed": 0, "failed": 0, "quarantine": 0}
    owner, ids = [], set()
    w = wave_cap(); applied = failed = 0; asked = 0; alive = None
    for h in H:
        ids.add(h["id"]); d = diagnose(h, rebuild_done); stats[d["cls"]] += 1
        e = led.setdefault(h["id"], {"first": now(), "attempts": 0})
        e.update(status=h["status"], cls=d["cls"], cause=d["cause"], seen=now())
        if d["cls"] == "OWNER": owner.append((h, d)); continue
        cl = led.setdefault("_asked", {})
        if d["cls"] == "ADVISOR" and asked < 2 and d["cause"] not in cl and load_ok():
            alive = advisor_alive() if alive is None else alive
            if alive and advisor_ask(d["cause"], h["id"]): cl[d["cause"]] = now(); asked += 1
        if d["cls"] != "AUTO": continue
        if e.get("quarantine"): stats["quarantine"] += 1; continue
        if md != "apply" or not R["ok"] or applied >= w["cap"] or time.time() < e.get("next", 0) or not load_ok(): continue
        ok, before, after = RUNBOOKS[d["rb"]](d["arg"]); e["attempts"] += 1
        if d["rb"] == "pkg_verify" and not ok: e["attempts"] -= 1; e["note"] = before; continue  # проверка без изменений — не расходует попытки
        applied += 1
        if ok:
            receipt(id=h["id"], cause=d["cause"], step=d["rb"], before=before, after=after, verified=True); e["status"] = "СНЯТО"; stats["fixed"] += 1
        else:
            failed += 1; stats["failed"] += 1; e["next"] = time.time() + 600 * 4 ** (e["attempts"] - 1)
            if e["attempts"] >= 3:
                e["quarantine"] = now()
                with open(P("ADVISOR_QUEUE.jsonl"), "a") as f: f.write(json.dumps({"id": h["id"], "cause": d["cause"], "time": now()}, ensure_ascii=False) + "\n")
                with open(P("LESSONS.md"), "a") as f: f.write("- %s %s: %s не снялось за 3 попытки → карантин\n" % (now(), h["id"], d["cause"]))
    for hid, e in list(led.items()):
        if hid == "_asked": continue  # сняты со стороны: был HOLD, теперь нет — квитанция «наблюдено» только при проверяемом факте
        if hid not in ids and e.get("status") != "СНЯТО" and not e.get("closed"):
            e["closed"] = now(); e["status"] = "исчез из источников"
            receipt(id=hid, cause=e.get("cause"), step="observed-gone", before=e.get("status"), after="нет в источниках (не доказана причина)", verified=False)
    if md == "apply":
        for p in stale_locks()[:3]:
            if applied >= w["cap"]: break
            ok, b, a = rb_stale_lock(p); applied += 1
            if ok: receipt(id="LOCK:" + p, cause="протухший lock, PID мёртв", step="stale_lock", before=b, after=a, verified=True)
    if md == "apply": wave_update(w, applied, failed)
    write_owner_queue(owner); jsave(P("ledger.json"), led)
    st = dict(time=now(), state="ok", mode=md, reserves=R, stats=stats, supervisorctl=supinfo[0], wave=w, advisor_alive=alive)
    jsave(P("status.json"), st)
    last = jload(P("hourly.json"), {"t": 0})
    if time.time() - last["t"] >= 3600:
        with open(P("HOURLY.md"), "a") as f:
            f.write("- %s mode=%s найдено=%d AUTO=%d ADVISOR=%d OWNER=%d снято(с квитанцией)=%d карантин=%d\n" % (
                now(), md, stats["found"], stats["AUTO"], stats["ADVISOR"], stats["OWNER"], sum(1 for k, e in led.items() if k != "_asked" and e.get("status") == "СНЯТО"), sum(1 for k, e in led.items() if k != "_asked" and e.get("quarantine"))))
        jsave(P("hourly.json"), {"t": time.time()})
    return st

def single_instance():
    lp = P("nox_unhold.lock"); os.makedirs(ST, exist_ok=True)
    try:
        pid = int(open(lp).read().split()[0])
        if pid != os.getpid() and os.path.exists("/proc/%d" % pid) and "nox_unhold" in open("/proc/%d/cmdline" % pid).read(): return False
    except Exception: pass
    open(lp, "w").write(str(os.getpid())); return True

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "once": print(json.dumps(cycle(), ensure_ascii=False, default=str)); return
    if not single_instance(): print("already running"); return 0
    try: os.nice(15)
    except Exception: pass
    try:
        import resource; resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
    except Exception: pass
    def boom(*_): raise TimeoutError("cycle watchdog")
    signal.signal(signal.SIGALRM, boom)
    log("start pid=%d mode=%s" % (os.getpid(), mode()))
    while True:
        try:
            signal.alarm(480); cycle(); signal.alarm(0)
        except Exception as ex:
            signal.alarm(0); log("cycle error " + repr(ex)[:200])
            if isinstance(ex, TimeoutError): sys.exit(3)  # supervisor autorestart
        for _ in range(INTERVAL // 30):
            jsave(P("heartbeat.json"), {"time": now(), "pid": os.getpid(), "mode": mode()}); time.sleep(30)

if __name__ == "__main__":
    main()
