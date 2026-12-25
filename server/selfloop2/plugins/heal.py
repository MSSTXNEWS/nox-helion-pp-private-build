"""H1 — самолечение: проверка здоровья моделей, веба, диска, RAM, VRAM.

Интерфейс: см. PLUGINS.md. Плагин stdlib-only и доверенный (пишем мы, не модель).
Правила: перезапуски служб НЕ выполняются — только предложения лидеру (статус PROPOSED_TO_LEADER).
Очередь задач на починку для ядра: collect() отдаёт задачи только для проверок, у которых
есть явно заданная цель-файл и приёмочные тесты (SELFLOOP_HEAL_FIX_TARGETS, JSON). По умолчанию пусто.
"""
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request

NAME = "heal"

MODEL_PORTS_DEFAULT = "8104,8122,8126,8127,8128,8190"
WEB_URL_DEFAULT = "http://127.0.0.1:8091/api/nox/status"
# Резерв из брифа H1 (менять может только владелец, не цикл).
RESERVE = {"vram": 3.0, "ram": 10.0, "disk": 22.0}  # ГиБ
DENY_PREFIX = ("models/", "plugins/", "state/", "config/", "secrets", "channel/", "STOP", "deploy/")


def _env(ctx):
    return os.environ if ctx is None else ctx.env


def _root(ctx):
    return os.environ.get("NOX_ROOT", "/workspace/nox") if ctx is None else ctx.root


def _reserve(env):
    out = {}
    for k, v in RESERVE.items():
        try:
            out[k] = float(env.get("SELFLOOP_HEAL_MIN_%s_GIB" % k.upper(), v))
        except ValueError:
            out[k] = v
    return out


def _probe(ctx, url):
    """(http_code|None, error|None) — только GET."""
    if ctx is not None:
        return ctx.http_get(url)
    try:
        with urllib.request.urlopen(url, timeout=5) as r:  # noqa: S310 — только loopback-адреса из конфига
            return r.status, None
    except urllib.error.HTTPError as ex:
        return ex.code, None
    except Exception as ex:  # noqa: BLE001
        return None, "%s: %s" % (type(ex).__name__, ex)


def _vram_free_gib():
    """Минимум свободной VRAM по GPU, ГиБ. None = нет данных (нет nvidia-smi или ошибка)."""
    if shutil.which("nvidia-smi") is None:
        return None, "nvidia-smi не найден"
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10)
    except Exception as ex:  # noqa: BLE001
        return None, "%s: %s" % (type(ex).__name__, ex)
    if out.returncode != 0:
        return None, "nvidia-smi код %d" % out.returncode
    vals = [float(x) / 1024.0 for x in out.stdout.split() if x.strip().replace(".", "", 1).isdigit()]
    return (min(vals), None) if vals else (None, "нет строк GPU")


def _ram_avail_gib():
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / (1024.0 * 1024.0), None
    except OSError as ex:
        return None, "%s" % ex
    return None, "MemAvailable не найден"


def _disk_free_gib(path):
    p = path if os.path.exists(path) else "/"
    return shutil.disk_usage(p).free / float(1 << 30), None


def _check_res(name, kind, value, err, reserve):
    if value is None:
        return {"name": name, "kind": kind, "ok": None, "value": None, "threshold": reserve,
                "detail": "Нет данных (%s)" % err}
    ok = value >= reserve
    return {"name": name, "kind": kind, "ok": ok, "value": round(value, 2), "threshold": reserve,
            "detail": "%.2f ГиБ при резерве %.1f" % (value, reserve)}


def _resources(ctx):
    env = _env(ctx)
    res = _reserve(env)
    root = _root(ctx)
    v, verr = _vram_free_gib()
    r, rerr = _ram_avail_gib()
    d, derr = _disk_free_gib(root)
    return [
        _check_res("vram", "vram", v, verr, res["vram"]),
        _check_res("ram", "ram", r, rerr, res["ram"]),
        _check_res("disk", "disk", d, derr, res["disk"]),
    ]


def health(ctx=None):
    """Список проверок: [{name, kind, ok: True|False|None, value, threshold, detail}].
    ok=None означает «Нет данных». Ничего не перезапускает и не пишет."""
    env = _env(ctx)
    ports = [p.strip() for p in env.get("SELFLOOP_HEAL_MODEL_PORTS", MODEL_PORTS_DEFAULT).split(",") if p.strip()]
    web = env.get("SELFLOOP_HEAL_WEB_URL", WEB_URL_DEFAULT)
    checks = []
    for port in ports:
        url = "http://127.0.0.1:%s/v1/models" % port
        code, err = _probe(ctx, url)
        ok = (code == 200) if code is not None else False
        checks.append({"name": "model:%s" % port, "kind": "model", "ok": ok, "value": code,
                       "threshold": 200, "detail": "HTTP %s" % code if code is not None else err})
    code, err = _probe(ctx, web)
    checks.append({"name": "web", "kind": "web", "ok": (code == 200) if code is not None else False,
                   "value": code, "threshold": 200,
                   "detail": "HTTP %s" % code if code is not None else err})
    checks.extend(_resources(ctx))
    return checks


def _stopped(ctx, root):
    hits = list(ctx.stopped()) if ctx is not None else []
    bus_off = os.path.join(root, "state", "bus", "OFF")
    if os.path.exists(bus_off):
        hits.append(bus_off)
    return hits


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp_")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _load_queue(state_dir):
    p = os.path.join(state_dir, "queue.json")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _fix_map(env):
    raw = env.get("SELFLOOP_HEAL_FIX_TARGETS", "").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _valid_target(rel):
    if not isinstance(rel, str) or not rel or os.path.isabs(rel):
        return False
    parts = rel.replace("\\", "/").split("/")
    if ".." in parts or rel.startswith(DENY_PREFIX):
        return False
    return True


def gate(ctx):
    """Строка-причина = HOLD. Без HTTP-проб: только STOP и резерв ресурсов (ниже резерва — не запускаем работу)."""
    root = _root(ctx)
    stops = _stopped(ctx, root)
    if stops:
        return "STOP: " + ", ".join(stops)
    low = [c["name"] for c in _resources(ctx) if c["ok"] is False]
    if low:
        return "резерв ниже нормы: " + ", ".join(low)
    return None


def tick(ctx):
    root = _root(ctx)
    stops = _stopped(ctx, root)
    if stops:
        return {"heal": "STOP", "stopped": stops}
    checks = health(ctx)
    os.makedirs(ctx.state_dir, exist_ok=True)
    queue = _load_queue(ctx.state_dir)
    ts = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    failed = [c for c in checks if c["ok"] is False]
    unknown = [c["name"] for c in checks if c["ok"] is None]
    for c in failed:
        pid = "heal-" + c["name"].replace(":", "-")
        entry = queue.get(pid, {"id": pid, "first_seen": ts})
        entry.update({"check": c["name"], "detail": c["detail"], "last_seen": ts,
                      "action": "propose_restart" if c["kind"] in ("model", "web") else "reserve_low",
                      "status": "PROPOSED_TO_LEADER", "executed": False})
        queue[pid] = entry
    for pid in list(queue):  # восстановившиеся проверки закрываем
        if pid not in {"heal-" + c["name"].replace(":", "-") for c in failed}:
            queue[pid]["status"] = "RESOLVED"
            queue[pid]["last_seen"] = ts
    _write_json(os.path.join(ctx.state_dir, "queue.json"), queue)
    return {"heal": "HOLD" if failed else "REPORT", "failed": [c["name"] for c in failed],
            "unknown": unknown, "open_proposals": sum(1 for e in queue.values() if e.get("status") == "PROPOSED_TO_LEADER"),
            "checks": checks}


def collect(ctx):
    """Задачи для ядра — только для упавших проверок с заданной целью и тестами. Цикл не меняет тесты."""
    if _stopped(ctx, _root(ctx)):
        return []
    fixes = _fix_map(_env(ctx))
    if not fixes:
        return []
    tasks = []
    for c in health(ctx):
        spec = fixes.get(c["name"])
        if c["ok"] is not False or not isinstance(spec, dict):
            continue
        target, tests = spec.get("target"), spec.get("tests")
        if not _valid_target(target) or not isinstance(tests, dict) or not tests:
            continue
        tid = ("HEAL-" + c["name"].replace(":", "-"))[:80]
        tasks.append({"id": tid, "goal": spec.get("goal", "починить проверку %s по приёмочным тестам" % c["name"]),
                      "target": target, "title": "heal " + c["name"], "source": "heal", "priority": 2,
                      "context_files": [f for f in spec.get("context_files", []) if _valid_target(f)],
                      "tests": tests})
    return tasks


def on_event(ctx, event):
    """Квитанции FAIL/HOLD/STOP уходят в outbox для шины. ctx.receipt здесь не вызывается."""
    if not isinstance(event, dict) or event.get("decision") not in ("FAIL", "HOLD", "STOP"):
        return
    try:
        out_dir = getattr(ctx, "state_dir", None) or os.path.join(tempfile.gettempdir(), "heal_outbox")
        os.makedirs(out_dir, exist_ok=True)
        rec = {k: event.get(k) for k in ("ts", "kind", "id", "decision")}
        with open(os.path.join(out_dir, "outbox.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass
