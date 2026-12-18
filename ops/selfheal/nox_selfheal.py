#!/usr/bin/env python3
"""nox_selfheal — служба самолечения NOX K1 (supervisor-программа, stdlib only). НЕ УСТАНОВЛЕНА на K1 (см. docs/selfheal/STATUS.md).
Принципы: STOP-рубильник владельца священен (fail-closed, fence по epoch); блокер снимается только доказательством
(blockers.json: status/evidence/auto_lift_when); автодействия только из белого списка; остальное — proposals/.
Резервы: 3 ГиБ VRAM / 10 ГиБ RAM / 22 ГиБ SSD. Чат первым (nice 10). Запрещено кодом: удалять веса, main/prod, секреты,
рестарт nox_web_server/nox_web_frontend, бенчмарки."""
import os, sys, json, time, subprocess, hashlib, shutil, gzip, urllib.request, urllib.error, glob, re, traceback

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STOP = os.environ.get("NOX_STOP_FILE", ROOT + "/channel/STOP")
SH = os.environ.get("NOX_SELFHEAL_DIR", ROOT + "/state/selfheal")
SUPCTL = os.environ.get("NOX_SUPERVISORCTL", "supervisorctl")
SRC = os.path.abspath(__file__)
VERSION = "1.0"
CYCLE_S = int(os.environ.get("NOX_SH_CYCLE", "60"))
RES = {"vram_gib": 3.0, "ram_gib": 10.0, "ssd_gib": 22.0}
PORTS = {8200: "/health/liveliness", 8104: "/health", 8110: "/health", 8111: "/health", 8112: "/health", 8115: "/health"}
OPTIONAL_PORTS = {8084: "RTE", 8090: "core"}
KNOWN_OFF = {"jupyter", "pyworker"}
NO_TOUCH = {"nox_web_server", "nox_web_frontend", "nox_selfheal"}
MODEL_PROGS = {"nox_cascade_draft_recovery", "nox_model_manager"}
T0 = time.time()

def now(): return time.time()
def iso(t=None): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t or now()))
def P(*a): return os.path.join(SH, *a)
def ensure():
    for d in ("", "proposals", "backups"): os.makedirs(P(d) if d else SH, exist_ok=True)
def jl(name, obj):
    obj = dict(obj); obj.setdefault("ts", iso())
    try:
        with open(P(name), "a") as f: f.write(json.dumps(obj, ensure_ascii=False) + "\n")
    except Exception: pass
def journal(what, why, **kw): jl("journal.jsonl", {"what": what, "why": why, **kw})
def jload(path, default):
    try:
        with open(path) as f: return json.load(f)
    except Exception: return default
def jsave(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f: json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
def run(cmd, t=20):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t); return r.returncode, r.stdout, r.stderr
    except Exception as e: return 99, "", str(e)
def sha_file(p):
    h = hashlib.sha256()
    try:
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        return h.hexdigest()
    except Exception: return None

# ---- STOP / epoch / fence ----
def stop_active(): return os.path.exists(STOP)
def epoch_state():
    e = jload(P("epoch.json"), None); s = stop_active()
    if e is None: e = {"epoch": 0, "stop": s, "changed": iso()}; jsave(P("epoch.json"), e)
    if s != e.get("stop"):
        e["epoch"] += 1; e["stop"] = s; e["changed"] = iso(); jsave(P("epoch.json"), e)
        journal("STOP_APPEARED" if s else "STOP_RELEASED", "владелец поставил STOP: автодействия заморожены" if s else "STOP снят владельцем: цикл продолжается сам", epoch=e["epoch"])
    return e
def fenced(epoch0): return (not stop_active()) and jload(P("epoch.json"), {}).get("epoch") == epoch0

# ---- probes ----
def http(port, path, t=4):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=t) as r: return r.status
    except urllib.error.HTTPError as e: return e.code
    except Exception: return 0
def sup_status():
    rc, out, _ = run([SUPCTL, "status"], 15); d = {}
    for ln in out.splitlines():
        p = ln.split()
        if len(p) >= 2: d[p[0]] = {"state": p[1], "line": " ".join(p[2:5])}
    return d
def sup_start(name): return run([SUPCTL, "start", name], 60)
def reserves():
    r = {}
    try:
        for ln in open("/proc/meminfo"):
            if ln.startswith("MemAvailable"): r["ram_avail_gib"] = round(int(ln.split()[1]) / 1048576, 1)
    except Exception: pass
    st = os.statvfs(ROOT if os.path.exists(ROOT) else "/"); r["ssd_free_gib"] = round(st.f_bavail * st.f_frsize / 2**30, 1)
    rc, out, _ = run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"], 10)
    try: u, t = [float(x) for x in out.strip().split(",")]; r["vram_free_gib"] = round((t - u) / 1024, 1)
    except Exception: pass
    r["breach"] = [k for k, lim, key in (("ram", RES["ram_gib"], "ram_avail_gib"), ("ssd", RES["ssd_gib"], "ssd_free_gib"), ("vram", RES["vram_gib"], "vram_free_gib")) if key in r and r[key] < lim]
    return r
def chat_idle():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8104/slots", timeout=3) as rr: return not any(s.get("is_processing") for s in json.load(rr))
    except Exception: return False
def alive(pid):
    try: os.kill(int(pid), 0); return True
    except Exception: return False

# ---- finders ----
def find_all(sup, res):
    F = []
    def add(kind, target, why, fix, sev="warn"): F.append({"kind": kind, "target": target, "why": why, "fix": fix, "sev": sev, "src": "deterministic"})
    for n, s in sup.items():
        if s["state"] != "RUNNING" and n not in KNOWN_OFF: add("prog_not_running", n, "supervisor: %s %s" % (s["state"], s["line"]), "supervisorctl start (если не NO_TOUCH)", "high")
    for p, path in PORTS.items():
        c = http(p, path)
        if c != 200: add("port_down", str(p), "HTTP %s на :%d%s" % (c, p, path), "модели — только предложение", "high")
    for p, nm in OPTIONAL_PORTS.items():
        if http(p, "/") == 0: add("optional_not_deployed", str(p), "%s :%d не запущен — основной путь чата не трогаю" % (nm, p), "решение владельца", "info")
    sc = jload(ROOT + "/state/nox_subagents/scaler.status.json", {})
    if sc.get("why") == "NO_READY_WORK": add("idle_no_ready_work", "nox_subagents_scaler", "desired=0, ready_work=0: нет READY-пакетов (BLK-05)", "отбор кандидатов из registry (open+job_spec)", "info")
    try:
        with open(ROOT + "/state/nox_subagents/completed.jsonl", "rb") as f:
            f.seek(0, 2); sz = f.tell(); f.seek(max(0, sz - 400000)); ls = f.read().decode("utf8", "ignore").splitlines()[1:]
        bad = sum(1 for l in ls if '"native_accepted": false' in l)
        if bad: add("completed_without_ok", "completed.jsonl", "%d из %d последних без native_accepted" % (bad, len(ls)), "не засчитывать; независимое ревью", "info")
    except Exception: pass
    for p in glob.glob(ROOT + "/state/*STOP*"):
        add("foreign_stop_file", p, "возраст %.1f ч" % ((now() - os.path.getmtime(p)) / 3600), "НЕ удаляю: чужой рубильник; предложение владельцу", "info")
    if res["breach"]: add("reserve_breach", ",".join(res["breach"]), json.dumps(res), "пауза нагрузке; чат приоритет", "high")
    return F

# ---- автоисправления (белый список) ----
def conf_logfile(n):
    try:
        for ln in open("/etc/supervisor/conf.d/%s.conf" % n):
            if ln.startswith("stdout_logfile="): return ln.split("=", 1)[1].strip()
    except Exception: pass
def logtail_for(n, k=40):
    try: return "".join(open(conf_logfile(n), errors="ignore").readlines()[-k:])[-2500:]
    except Exception: return "(лог недоступен)"
def propose(key, why, fix):
    f = P("proposals", key + ".md")
    if os.path.exists(f) and now() - os.path.getmtime(f) < 3600: return
    open(f, "w").write("# %s\n%s\n\nПредложение: %s\n\nНе применено (вне белого списка). %s\n" % (key, why, fix, iso())); journal("proposal", why[:200], key=key)
def clear_dead_pidfiles(n, epoch0):
    for p in set(re.findall(r"(/workspace/nox/[\w./-]+\.pid)", logtail_for(n))):
        try:
            pid = open(p).read().strip().split()[0]
            if not alive(pid) and fenced(epoch0):
                shutil.copy2(p, P("backups", os.path.basename(p) + "." + str(int(now())))); os.remove(p)
                journal("clear_dead_pidfile", "pid %s из %s мёртв; бэкап в backups/" % (pid, p))
        except Exception: pass
def heal(sup, epoch0):
    st = jload(P("restarts.json"), {})
    for n, s in sup.items():
        r = st.setdefault(n, {"fails": 0, "next": 0, "stable_since": None, "hour": []})
        if s["state"] == "RUNNING":
            r["stable_since"] = r["stable_since"] or now()
            if now() - r["stable_since"] > 600: r["fails"] = 0
            continue
        r["stable_since"] = None
        if n in KNOWN_OFF: continue
        if n in NO_TOUCH or n in MODEL_PROGS:
            propose("start_%s" % n, "%s: %s; NO_TOUCH/MODEL (чат/веса)" % (n, s["state"]), "supervisorctl start %s — после решения владельца" % n); continue
        r["hour"] = [t for t in r["hour"] if now() - t < 3600]
        if len(r["hour"]) >= 5: propose("crashloop_%s" % n, "5 запусков/час не помогли:\n" + logtail_for(n), "анализ лога, патч конфига/кода"); continue
        if now() < r["next"]: continue
        clear_dead_pidfiles(n, epoch0)
        if not fenced(epoch0): break
        rc, out, err = sup_start(n); r["fails"] += 1; r["hour"].append(now()); r["next"] = now() + min(30 * 2 ** r["fails"], 3600)
        journal("supervisor_start", "программа %s была %s (supervisorctl status)" % (n, s["state"]), rc=rc, out=(out + err)[:200], next_in=min(30 * 2 ** r["fails"], 3600))
    jsave(P("restarts.json"), st)
def rotate_logs(epoch0):
    for p in glob.glob(ROOT + "/logs/*.log") + glob.glob(ROOT + "/channel/*.log") + glob.glob(ROOT + "/state/nox_subagents/*.service.log"):
        try:
            if os.path.getsize(p) > 128 << 20 and fenced(epoch0):
                with open(p, "rb") as f, gzip.open(p + ".%d.gz" % now(), "wb") as g: shutil.copyfileobj(f, g)
                open(p, "r+b").truncate(0); journal("rotate_log", "%s > 128 МиБ: copy-truncate в gz" % p)
        except Exception: pass

# ---- квитанция / restore / soak ----
def native_receipt():
    rc, out, _ = run([SUPCTL, "pid", "nox_selfheal"], 10); ticks = None
    try: boot = open("/proc/sys/kernel/random/boot_id").read().strip()
    except Exception: boot = None
    try: ticks = int(open("/proc/%d/stat" % os.getpid()).read().rsplit(")", 1)[1].split()[19])
    except Exception: pass
    r = {"host": os.uname().nodename, "boot_id": boot, "observed_at": iso(), "program": "nox_selfheal", "pid": os.getpid(), "start_ticks": ticks,
         "supervisor_pid": out.strip(), "source_sha256": sha_file(SRC), "nonce": os.urandom(8).hex(), "status": "RUNNING"}
    jsave(P("native_receipt.json"), r); return r
def restore_test():
    src = ROOT + "/state/task_admin/registry.json"
    try:
        if shutil.disk_usage(ROOT).free < (RES["ssd_gib"] + 1) * 2**30: return {"ok": False, "why": "мало SSD"}
        dst = P("backups", "registry.json"); shutil.copy2(src, dst); a, b = sha_file(src), sha_file(dst)
        tmp = "/tmp/nox_restore_test.json"; shutil.copy2(dst, tmp); d = json.load(open(tmp)); os.remove(tmp)
        return {"ok": True, "sha_src": a, "sha_backup": b, "entries": len(d), "at": iso()}
    except Exception as e: return {"ok": False, "why": str(e)[:200]}

BLK = [("01", "NATIVE_IDENTITY", "AUTO"), ("02", "CURSOR_EFFECT", "OWNER"), ("03", "STOP_EPOCH", "AUTO"), ("04", "OWNER_BINDING", "AUTO"), ("05", "READY_CROSSWALK", "AUTO"),
       ("06", "GPU_OWNER_COLLISION", "AUTO"), ("07", "CASCADE_ROUTER", "AUTO"), ("08", "S03_SCHEMA", "OWNER"), ("09", "COMBANK_NATIVE", "AUTO"), ("10", "15_USEFUL_EFFECTS", "AUTO"),
       ("11", "ADMISSION", "AUTO"), ("12", "MODEL_TIER_CONFLICT", "OWNER"), ("13", "RESTORE_TEST", "AUTO"), ("14", "ARCHIVE_COMPLETENESS", "OWNER"), ("15", "REBOOT_SOAK", "AUTO"),
       ("16", "TOOLPORT_NATIVE", "AUTO"), ("17", "MUTATION_RELEASE", "AUTO"), ("18", "TRAINING_NATIVE", "OWNER")]
def blockers(sup, res, rcpt, rt, soak):
    old = jload(P("blockers.json"), {}).get("blockers", {}); B = {}
    def put(i, status, ev, cond, why=""):
        k = "BLK-K1-" + i; nm = dict((a, b) for a, b, c in BLK)[i]; cl = dict((a, c) for a, b, c in BLK)[i]
        B[k] = {"name": nm, "class": cl, "status": status, "evidence": ev, "auto_lift_when": cond, "reason": why, "checked": iso(),
                "since": old.get(k, {}).get("since") if old.get(k, {}).get("status") == status else iso()}
    ok_r = bool(rcpt.get("boot_id") and rcpt.get("source_sha256") and alive(rcpt["pid"]))
    put("01", "СНЯТ" if ok_r else "HOLD", ["native_receipt.json: boot_id+pid+start_ticks+sha256+nonce, раз в час"], "квитанция <2 ч и boot_id совпадает; иначе возврат в HOLD")
    st_ok = jload(P("selftest.json"), {}).get("ok")
    put("03", "СНЯТ (контур самолечения/роя)" if st_ok else "В ПРОЦЕССЕ", ["epoch.json + fenced() перед каждым действием; selftest.json"], "selftest ok", "старая штатная выдача CAS не менялась — HOLD для неё")
    confs = "".join(open(c, errors="ignore").read() for c in glob.glob("/etc/supervisor/conf.d/*.conf"))
    c07 = http(8111, "/health") == 200 and "8111" not in confs and not any(s["state"] in ("BACKOFF", "FATAL") for s in sup.values())
    put("07", "СНЯТ" if c07 else "HOLD", [":8111 HTTP 200 (ik_llama вне supervisor); в conf.d нет программы на 8111; 0 BACKOFF/FATAL"], "порт жив и конфликта нет; иначе возврат в HOLD")
    put("11", "В ПРОЦЕССЕ" if not res["breach"] else "HOLD", [json.dumps(res)], "резервы выдержаны под нагрузкой пилота 24 ч", "доказательство «под нагрузкой» не набрано")
    put("13", "В ПРОЦЕССЕ (K1: %s)" % ("ok" if rt.get("ok") else "нет"), [json.dumps(rt)[:300]], "restore в /tmp ежедневно ok; копия ПК — владелец", "копии ПК/сервера пока только ciphertext SHA")
    put("15", "СНЯТ" if soak.get("hours", 0) >= 24 and soak.get("boot_changes", 0) >= 1 else "В ПРОЦЕССЕ", [json.dumps(soak)], "≥24 ч зелёных циклов и ≥1 перезагрузка (boot_id сменился, служба поднялась сама)")
    put("05", "В ПРОЦЕССЕ", ["scaler: NO_READY_WORK"], "≥1 READY-пакет с ревизией и принятый receipt")
    put("04", "В ПРОЦЕССЕ", ["claim через lock-файл с fence"], "owner_binding=verified")
    for i, c in (("06", "единый GPU Owner (gpu_lease.json vs admission/gpu0.0.lock), LV-02"), ("09", "native writer + exact effect tuple"), ("10", "15 TaskID с receipt и ревью"), ("16", "ToolEffect API/WEB/UI/code"), ("17", "независимый выпуск + holdout")):
        put(i, "HOLD", [], c, "Ф1–Ф3")
    for i, w in (("02", "owner cutover старого poller"), ("08", "миграция S03 — слово владельца"), ("12", "tier-решение владельца"), ("14", "архив 401 часть"), ("18", "TRAIN_OK владельца")):
        put(i, "HOLD", [], "слово владельца", w)
    jsave(P("blockers.json"), {"updated": iso(), "version": VERSION, "blockers": B}); return B
def soak_update(green, boot):
    s = jload(P("soak.json"), {"start": now(), "last_green": now(), "boot": boot, "boot_changes": 0, "hours": 0})
    if s.get("boot") != boot: s["boot_changes"] += 1; s["boot"] = boot; journal("BOOT_CHANGE", "boot_id сменился: перезагрузка, служба поднялась сама")
    if green: s["last_green"] = now()
    elif now() - s["last_green"] > 600: s["start"] = now()
    s["hours"] = round((now() - s["start"]) / 3600, 2); jsave(P("soak.json"), s); return s

# ---- советник (гипотезы -> проверка фактом) ----
def advisor(F, res, last_t):
    if now() - last_t < 3600 or res["breach"] or not chat_idle(): return last_t
    digest = json.dumps([{k: f[k] for k in ("kind", "target", "why")} for f in F][:25], ensure_ascii=False)[:3500]
    prompt = 'Ты советник-искатель стопперов NOX. Верни ТОЛЬКО JSON-массив до 5 объектов {"kind":"port_down|prog_not_running|file_stale|disk_low","target":"...","why":"...","fix":"..."}. Находки: ' + digest
    try:
        req = urllib.request.Request("http://127.0.0.1:8200/v1/chat/completions", json.dumps({"model": "analyze", "max_tokens": 400, "temperature": 0.1, "messages": [{"role": "user", "content": prompt}]}).encode(), {"Content-Type": "application/json"})
        txt = json.load(urllib.request.urlopen(req, timeout=300))["choices"][0]["message"]["content"]; m = re.search(r"\[.*\]", txt, re.S); hyp = json.loads(m.group(0)) if m else []
    except Exception as e: jl("advisor_findings.jsonl", {"error": str(e)[:200]}); return now()
    sup = sup_status()
    for h in hyp[:5]:
        k, t = h.get("kind"), str(h.get("target"))
        fact = {"port_down": lambda: t.isdigit() and http(int(t), PORTS.get(int(t), "/")) != 200, "prog_not_running": lambda: t in sup and sup[t]["state"] != "RUNNING",
                "file_stale": lambda: os.path.exists(t) and now() - os.path.getmtime(t) > 86400, "disk_low": lambda: "ssd" in res["breach"]}.get(k, lambda: False)
        try: ok = bool(fact())
        except Exception: ok = False
        jl("advisor_findings.jsonl", {**h, "hypothesis": True, "verified_by_fact": ok, "action": "propose_only" if ok else "discarded"})
        if ok: propose("advisor_%s_%s" % (k, re.sub(r"\W", "_", t)[:30]), "советник (гипотеза, подтверждена фактом): %s" % h.get("why"), str(h.get("fix")))
    return now()

def report(F, res, B, soak, cyc):
    cnt = {}
    for b in B.values(): s = b["status"].split(" ")[0]; cnt[s] = cnt.get(s, 0) + 1
    body = {"id": "selfheal_" + time.strftime("%Y%m%d_%H", time.gmtime()), "type": "report", "src": "selfheal", "ok": True, "rc": 0, "ts": int(now()), "host": os.uname().nodename,
            "out": json.dumps({"version": VERSION, "cycles": cyc, "reserves": res, "findings_high": [f for f in F if f["sev"] == "high"][:10], "findings_n": len(F), "blockers": cnt, "soak": soak, "stop": stop_active()}, ensure_ascii=False), "err": "", "ms": 0}
    jsave(P("report_last.json"), body); run(["bash", "-c", "rclone rcat k1drive:OUT/res_%s.json < %s" % (body["id"], P("report_last.json"))], 60)
    journal("report", "почасовой отчёт в Drive OUT и report_last.json", id=body["id"])

def cycle(n, st):
    e = epoch_state(); jsave(P("heartbeat.json"), {"ts": iso(), "cycle": n, "stop": stop_active(), "epoch": e["epoch"], "pid": os.getpid()})
    if stop_active(): return
    sup = sup_status(); res = reserves(); F = find_all(sup, res)
    for f in F:
        if f["sev"] != "info" or n % 60 == 1: jl("findings.jsonl", f)
    heal(sup, e["epoch"])
    if n % 30 == 0: rotate_logs(e["epoch"])
    soak = soak_update(not [f for f in F if f["sev"] == "high"], open("/proc/sys/kernel/random/boot_id").read().strip())
    if "rcpt" not in st or now() - st["rcpt_t"] > 3600: st["rcpt"] = native_receipt(); st["rcpt_t"] = now()
    if now() - st.get("rt_t", 0) > 86400: st["rt"] = restore_test(); st["rt_t"] = now(); journal("restore_test", "ежедневный restore-тест реестра в /tmp", ok=st["rt"].get("ok"))
    B = blockers(sup, res, st["rcpt"], st.get("rt", {}), soak)
    st["adv_t"] = advisor(F, res, st.get("adv_t", 0))
    if now() - st.get("rep_t", 0) > 3600: report(F, res, B, soak, n); st["rep_t"] = now()

def selftest():
    import tempfile
    global SH, STOP, sup_start
    d = tempfile.mkdtemp(prefix="sh_selftest_"); SH = d + "/sh"; STOP = d + "/STOP"; ensure(); ok = []
    epoch_state(); e0 = jload(P("epoch.json"), {})["epoch"]; ok.append(("fenced без STOP", fenced(e0)))
    open(STOP, "w").close(); epoch_state(); ok.append(("с STOP fenced=False", not fenced(e0)))
    called = []; sup_start = lambda n: called.append(n) or (0, "", "")
    X = {"x": {"state": "FATAL", "line": ""}}
    heal(X, jload(P("epoch.json"), {})["epoch"]); ok.append(("при STOP нет запусков", called == []))
    os.remove(STOP); epoch_state(); e1 = jload(P("epoch.json"), {})["epoch"]; ok.append(("epoch вырос", e1 >= e0 + 2))
    heal(X, e1); ok.append(("после снятия STOP запуск идёт сам", called == ["x"]))
    heal(X, e1); ok.append(("экспоненциальная пауза: повтор запрещён", called == ["x"]))
    heal({"nox_web_server": {"state": "STOPPED", "line": ""}}, e1); ok.append(("NO_TOUCH не запускается", "nox_web_server" not in called))
    res = {"ok": all(v for _, v in ok), "checks": [{"c": c, "ok": v} for c, v in ok], "at": iso()}
    print(json.dumps(res, ensure_ascii=False, indent=1)); shutil.rmtree(d, ignore_errors=True); return res

def main():
    if "--selftest" in sys.argv:
        r = selftest()
        if "--save" in sys.argv:
            real = os.environ.get("NOX_SELFHEAL_DIR", ROOT + "/state/selfheal"); os.makedirs(real, exist_ok=True); json.dump(r, open(real + "/selftest.json", "w"), ensure_ascii=False, indent=1)
        sys.exit(0 if r["ok"] else 1)
    ensure(); journal("start", "служба nox_selfheal v%s запущена" % VERSION, pid=os.getpid(), sha=sha_file(SRC)); st, n = {}, 0
    while True:
        n += 1
        try: cycle(n, st)
        except Exception: jl("errors.jsonl", {"cycle": n, "tb": traceback.format_exc()[-1500:]})
        time.sleep(10 if stop_active() else CYCLE_S)
if __name__ == "__main__": main()
