#!/usr/bin/env python3
"""Health Contract v1 (nox.health.v1) для служб NOX K1 (life, advisor_scan, остальные nox_*), stdlib only.

Контракт: каждая служба имеет файл $ROOT/state/health/<service>.json (запись атомарная: tmp+rename):
  {schema:"nox.health.v1", service, ts, status: OK|DEGRADED|HOLD|FAIL|UNKNOWN, pid, uptime_s,
   checks:[{name, ok:bool|null, detail}], metrics:{}, source: "self"|"probe"}
Правила: UNKNOWN — нет данных (никогда не OK «по умолчанию»); устаревший файл (> max_age_s) = STALE -> FAIL при сводке;
HOLD — служба сознательно остановлена/ждёт решения. Сводка: $ROOT/state/health/_summary.json.
Два режима: (1) библиотека для самой службы: HealthReporter(service).beat(...); (2) внешний probe supervisor-программ
(их код не меняем): статус supervisorctl + свежесть stdout-лога + (опц.) HTTP /health, настраивается config/health_contract.json:
  {"services": {"nox_svc_life": {"max_log_age_s": 900, "http": "http://127.0.0.1:PORT/health"}}}
Запуск: health_contract.py probe [svc ...] | summary | selftest
STOP не читает и не меняет; supervisor только `status`.
"""
import glob, json, os, pathlib, re, subprocess, sys, tempfile, time, urllib.request

ROOT = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
HDIR = pathlib.Path(os.environ.get("NOX_HEALTH_DIR", str(ROOT / "state/health")))
CFG = pathlib.Path(os.environ.get("NOX_HEALTH_CFG", str(ROOT / "config/health_contract.json")))
CONF_D = pathlib.Path(os.environ.get("NOX_SUPERVISOR_CONF_D", "/etc/supervisor/conf.d"))
SUPCTL = os.environ.get("NOX_SUPERVISORCTL", "supervisorctl")
SCHEMA = "nox.health.v1"
STATUSES = ("OK", "DEGRADED", "HOLD", "FAIL", "UNKNOWN")
DEFAULT_SERVICES = ("nox_svc_life", "nox_svc_advisor_scan", "nox_svc_bus", "nox_svc_swap", "nox_svc_hourly", "nox_svc_selfheal",
                    "nox_svc_selfimprove", "nox_svc_absorb", "nox_svc_autorules", "nox_subagents_scaler", "nox_swarm_100ch",
                    "nox_swarm_247", "nox_task_admin", "nox_llama_swap", "nox_guard_q3", "nox_governor_live")
# служба, которая по контракту должна быть остановлена (не FAIL): имя -> причина
EXPECTED_STOPPED = {}


def _atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="." + path.name + ".")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=1)); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def make_record(service, status, checks=None, metrics=None, pid=None, uptime_s=None, source="self", now=None):
    if status not in STATUSES: raise ValueError("bad status %r" % status)
    checks = list(checks or [])
    for c in checks:
        if not isinstance(c, dict) or "name" not in c or "ok" not in c: raise ValueError("check needs name/ok")
        if c["ok"] not in (True, False, None): raise ValueError("check ok must be bool|None")
    if status == "OK" and any(c["ok"] is not True for c in checks): raise ValueError("OK несовместим с непройденной/неизвестной проверкой")
    return {"schema": SCHEMA, "service": service, "ts": int(now or time.time()), "status": status, "pid": pid, "uptime_s": uptime_s,
            "checks": checks, "metrics": dict(metrics or {}), "source": source}


class HealthReporter:
    """Для кода службы: rep = HealthReporter('nox_svc_life'); в цикле rep.beat('OK', checks=[...], metrics={...})."""
    def __init__(self, service, health_dir=None):
        self.service = service; self.dir = pathlib.Path(health_dir) if health_dir else HDIR; self.t0 = time.time()

    def beat(self, status="OK", checks=None, metrics=None):
        rec = make_record(self.service, status, checks, metrics, pid=os.getpid(), uptime_s=int(time.time() - self.t0))
        _atomic_write(self.dir / (self.service + ".json"), rec); return rec


def load_cfg():
    try:
        return json.loads(CFG.read_text()).get("services", {})
    except FileNotFoundError:
        return {}


def supervisor_status():
    """{name: {state, pid, uptime_s, raw}} из `supervisorctl status`; None если supervisorctl недоступен."""
    try:
        p = subprocess.run([SUPCTL, "status"], capture_output=True, timeout=20)
    except Exception:
        return None
    out = {}
    for ln in p.stdout.decode(errors="replace").splitlines():
        m = re.match(r"^(\S+)\s+([A-Z]+)\s*(.*)$", ln)
        if not m: continue
        name, state, rest = m.groups(); pid = re.search(r"pid (\d+)", rest); up = re.search(r"uptime (?:(\d+) days?, )?(\d+):(\d+):(\d+)", rest)
        u = None
        if up: d, h, mi, s = (int(x or 0) for x in up.groups()); u = d * 86400 + h * 3600 + mi * 60 + s
        out[name] = {"state": state, "pid": int(pid.group(1)) if pid else None, "uptime_s": u, "raw": rest.strip()[:120]}
    return out


def conf_logfile(name):
    for f in glob.glob(str(CONF_D / "*.conf")):
        try: txt = open(f, errors="replace").read()
        except OSError: continue
        m = re.search(r"\[program:%s\](.*?)(?=\n\[|\Z)" % re.escape(name), txt, re.S)
        if m:
            lf = re.search(r"^stdout_logfile\s*=\s*(\S+)", m.group(1), re.M)
            return lf.group(1) if lf else None
    return None


def probe_service(name, sup, cfg, now=None):
    now = now or time.time(); sc = cfg.get(name, {}); checks = []; metrics = {}
    st = (sup or {}).get(name)
    if sup is None:
        return make_record(name, "UNKNOWN", [{"name": "supervisor", "ok": None, "detail": "supervisorctl недоступен"}], source="probe", now=now)
    if st is None:
        return make_record(name, "UNKNOWN", [{"name": "supervisor_program", "ok": None, "detail": "программа не найдена"}], source="probe", now=now)
    metrics["supervisor_state"] = st["state"]
    if st["state"] in ("STOPPED", "EXITED") and name in EXPECTED_STOPPED:
        return make_record(name, "HOLD", [{"name": "expected_stopped", "ok": None, "detail": EXPECTED_STOPPED[name]}], metrics, source="probe", now=now)
    run = st["state"] == "RUNNING"; checks.append({"name": "process_running", "ok": run, "detail": st["raw"]})
    if not run:
        return make_record(name, "FAIL", checks, metrics, st["pid"], st["uptime_s"], "probe", now)
    lf = sc.get("log") or conf_logfile(name); max_age = sc.get("max_log_age_s")
    if lf and max_age:
        try:
            age = now - os.stat(lf).st_mtime; metrics["log_age_s"] = int(age)
            checks.append({"name": "log_fresh", "ok": age <= max_age, "detail": "%s age=%ds max=%ds" % (lf, age, max_age)})
        except OSError as e:
            checks.append({"name": "log_fresh", "ok": None, "detail": "нет лога: %s" % e})
    if sc.get("http"):
        try:
            with urllib.request.urlopen(sc["http"], timeout=5) as r: ok = 200 <= r.status < 300; det = "HTTP %d" % r.status
        except Exception as e: ok, det = False, str(e)[:100]
        checks.append({"name": "http_health", "ok": ok, "detail": det})
    if st["uptime_s"] is not None and st["uptime_s"] < 20:
        checks.append({"name": "not_flapping", "ok": False, "detail": "uptime %ds" % st["uptime_s"]})
    bad = [c for c in checks if c["ok"] is False]; unk = [c for c in checks if c["ok"] is None]
    status = "FAIL" if bad and bad[0]["name"] in ("process_running", "http_health") else "DEGRADED" if bad else "UNKNOWN" if unk else "OK"
    return make_record(name, status, checks, metrics, st["pid"], st["uptime_s"], "probe", now)


def evaluate(path, now=None, max_age_s=300):
    """Читает файл здоровья службы -> {status, stale}. Битый/отсутствующий -> UNKNOWN; старше max_age_s -> FAIL(stale)."""
    now = now or time.time()
    try:
        d = json.loads(pathlib.Path(path).read_text())
        assert d.get("schema") == SCHEMA and d.get("status") in STATUSES
    except FileNotFoundError:
        return {"status": "UNKNOWN", "stale": None, "why": "no_file"}
    except Exception:
        return {"status": "UNKNOWN", "stale": None, "why": "bad_file"}
    age = now - d.get("ts", 0)
    if age > max_age_s: return {"status": "FAIL", "stale": True, "why": "stale %ds" % age, "rec": d}
    return {"status": d["status"], "stale": False, "rec": d}


def probe_all(names=None, write=True):
    cfg = load_cfg(); sup = supervisor_status(); names = list(names or cfg.keys() or DEFAULT_SERVICES)
    recs = {}
    for n in names:
        r = probe_service(n, sup, cfg); recs[n] = r
        if write: _atomic_write(HDIR / (n + ".json"), r)
    return summarize(recs, write)


def summarize(recs, write=True):
    cnt = {}
    for r in recs.values(): cnt[r["status"]] = cnt.get(r["status"], 0) + 1
    worst = next((s for s in ("FAIL", "DEGRADED", "UNKNOWN", "HOLD", "OK") if cnt.get(s)), "UNKNOWN")
    s = {"schema": SCHEMA + ".summary", "ts": int(time.time()), "overall": worst, "counts": cnt,
         "services": {n: {"status": r["status"], "failed": [c["name"] for c in r["checks"] if c["ok"] is False]} for n, r in recs.items()}}
    if write: _atomic_write(HDIR / "_summary.json", s)
    return s


def selftest():
    r = make_record("x", "OK", [{"name": "a", "ok": True}]); assert r["schema"] == SCHEMA
    try: make_record("x", "OK", [{"name": "a", "ok": None}]); raise AssertionError
    except ValueError: pass
    return {"selftest": "ok"}


if __name__ == "__main__":
    a = sys.argv[1:] or ["summary"]
    if a[0] == "probe": print(json.dumps(probe_all(a[1:] or None), ensure_ascii=False, indent=1))
    elif a[0] == "summary":
        print(json.dumps({n.stem: evaluate(n) for n in sorted(HDIR.glob("*.json")) if not n.name.startswith("_")}, ensure_ascii=False, indent=1, default=str))
    elif a[0] == "selftest": print(json.dumps(selftest()))
    else: sys.exit("usage: probe [svc..] | summary | selftest")
