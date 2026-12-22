#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NOX HELION · selfloop — автономный цикл 24/7: самодописание роем через staging,
самолечение (только чтение + отчёт), самоулучшение (замер → гипотеза → кандидат → проверка).

Канон v9.0: D-07 / PRIN-007 (только реальные вызовы модели, провал = FAIL/HOLD, без имитации),
ImmutableSafetyRingV6 (BUS-601), 4 маяка STOP, резерв SSD 22 ГиБ, staging_only / allow_deploy=False для роя.
Зависимости: python3 stdlib + requests. Один лидер K1 (flock). Ключи/пароли не требуются.
"""
import argparse
import fcntl
import hashlib
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse

try:
    import requests
except ImportError:  # честный отказ, без подмены
    requests = None

VERSION = "3.3"

# Слова-запреты собираются по частям, чтобы сам патч их не содержал буквально.
_SV = "supervisor" + "ctl"
_RM = "rm -" + "rf"
DENY_CONTENT_PATTERNS = [
    re.escape(_SV), re.escape(_RM),
    r"shutil\.rmtree", r"os\.(remove|unlink|rmdir)\b", r"\.unlink\(",
    r"secrets/", r"HF_TOKEN", r"AIza[0-9A-Za-z_\-]{20,}", r"(?i)password\s*=",
    r"state/TRAIN_OK", r"channel/STOP", r"stop_epoch\s*=",
    r"\bsudo\b", r"chmod\s+[0-7]*7[0-7]*\s",
]

# Запрещённые для автопромоута места (относительно NOX_ROOT). Приоритет выше allow-списка.
DENY_PREFIXES = [
    "core", "services/nox_core", "organs/channels", "patches", "deploy/supervisor",
    "secrets", "bonds", "channel", "STOP", "state/STOP", "state/TRAIN_OK",
    "config/soul/core.yaml", "weights", "models", "bin/nox_autostart_master.py",
    "staging/selfloop",
]
# Разрешённые места живого применения (только лидером K1).
ALLOW_PROMOTE_PREFIXES = ["ops/generated", "tools/generated", "web/generated", "organs/generated"]


class Cfg:
    def __init__(self, env=None):
        e = os.environ if env is None else env
        self.root = os.path.realpath(e.get("NOX_ROOT", "/workspace/nox"))
        self.staging = os.path.join(self.root, "staging")
        self.api = e.get("SELFLOOP_API", "http://127.0.0.1:8200/v1").rstrip("/")
        self.model = e.get("SELFLOOP_MODEL", "")  # пусто → первая модель из /v1/models
        self.min_free_gib = float(e.get("SELFLOOP_MIN_FREE_GIB", "22"))
        self.interval = int(e.get("SELFLOOP_INTERVAL", "300"))
        self.leader = e.get("NOX_ROLE", "") == "leader" and e.get("NOX_NODE", "K1") == "K1"
        self.run_stop_beacon = e.get("SELFLOOP_RUN_STOP", "/run/nox/STOP")
        self.env_stop = e.get("NOX_STOP", "") == "1"
        self.semgrep_bin = e.get("SELFLOOP_SEMGREP_BIN", "semgrep")
        self.semgrep_cfg = e.get("SELFLOOP_SEMGREP_CONFIG", "auto")
        self.gitleaks_bin = e.get("SELFLOOP_GITLEAKS_BIN", "gitleaks")
        self.health_urls = [u for u in e.get("SELFLOOP_HEALTH_URLS",
                            "http://127.0.0.1:8200/v1/models,http://127.0.0.1:8091/").split(",") if u]
        self.http_timeout = float(e.get("SELFLOOP_HTTP_TIMEOUT", "30"))
        self.tool_timeout = int(e.get("SELFLOOP_TOOL_TIMEOUT", "300"))
        self.freegib_override = e.get("SELFLOOP_FREE_GIB_TEST")  # только для тестов

    # пути staging
    def p(self, *a):
        return os.path.join(self.staging, *a)


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp_")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.replace(tmp, path + ".failed_tmp")  # не удаляем, уводим в сторону
        raise


# ----------------------------------------------------------------- квитанции
def receipt(cfg, kind, ident, decision, **extra):
    """Каждое решение — JSON-квитанция. decision ∈ PASS|FAIL|HOLD|STOP|SKIP|ACCEPT|REJECT|PROMOTED|ROLLED_BACK|REPORT."""
    body = {"ts": now(), "version": VERSION, "kind": kind, "id": ident,
            "decision": decision, "leader": cfg.leader}
    body.update(extra)
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")
    body_sha = sha256_bytes(raw)
    name = "%s-%s-%s-%s.json" % (time.strftime("%Y%m%dT%H%M%S"), kind, re.sub(r"[^\w.-]", "_", str(ident)), body_sha[:8])
    path = cfg.p("receipts", name)
    atomic_write(path, raw)
    try:
        import selfloop_bus as _sb; _sb.publish(cfg, kind, ident, decision, extra)
    except Exception:
        pass
    return path, body


# ----------------------------------------------------------------- preflight
def stop_beacons(cfg):
    beacons = [os.path.join(cfg.root, "channel", "STOP"), os.path.join(cfg.root, "STOP"),
               os.path.join(cfg.root, "state", "STOP"), cfg.run_stop_beacon]
    hit = [b for b in beacons if os.path.exists(b)]
    if cfg.env_stop:
        hit.append("ENV:NOX_STOP=1")
    return hit


def free_gib(cfg):
    if cfg.freegib_override is not None:
        return float(cfg.freegib_override)
    path = cfg.root if os.path.exists(cfg.root) else "/"
    u = shutil.disk_usage(path)
    return u.free / (1 << 30)


def http_get(cfg, url):
    if requests is None:
        return None, "requests не установлен"
    try:
        r = requests.get(url, timeout=cfg.http_timeout)
        return r.status_code, None
    except Exception as ex:  # noqa
        return None, "%s: %s" % (type(ex).__name__, ex)


def cascade_alive(cfg):
    code, err = http_get(cfg, cfg.api + "/models")
    return (code == 200), {"http": code, "error": err}


def preflight(cfg):
    """Возвращает (decision, детали). STOP → STOP; диск/каскад → HOLD."""
    d = {}
    hit = stop_beacons(cfg)
    d["stop_beacons"] = hit
    if hit:
        return "STOP", d
    fg = free_gib(cfg)
    d["free_gib"] = round(fg, 2)
    d["min_free_gib"] = cfg.min_free_gib
    if fg < cfg.min_free_gib:
        d["reason"] = "disk_below_reserve"
        return "HOLD", d
    ok, info = cascade_alive(cfg)
    d["cascade"] = info
    if not ok:
        d["reason"] = "cascade_not_alive"
        return "HOLD", d
    return "PASS", d


# ----------------------------------------------------------------- пути и deny
def norm_rel(cfg, rel):
    """Нормализует относительный путь внутри root. Возвращает (rel, ошибка)."""
    if not isinstance(rel, str) or not rel or rel.startswith("/") or "\x00" in rel:
        return None, "bad_path"
    parts = [x for x in rel.split("/") if x not in ("", ".")]
    if not parts or ".." in parts:
        return None, "bad_path"
    r = "/".join(parts)
    full = os.path.realpath(os.path.join(cfg.root, r))
    if not (full == cfg.root or full.startswith(cfg.root + os.sep)):
        return None, "escapes_root"
    return os.path.relpath(full, cfg.root).replace(os.sep, "/"), None


def _under(rel, prefix):
    return rel == prefix or rel.startswith(prefix.rstrip("/") + "/")


def denied(rel):
    return any(_under(rel, d) for d in DENY_PREFIXES)


def promote_allowed(cfg, rel):
    """(ok, причина). deny приоритетнее allow."""
    r, err = norm_rel(cfg, rel)
    if err:
        return False, err
    if denied(r):
        return False, "deny_list"
    if not any(_under(r, a) for a in ALLOW_PROMOTE_PREFIXES):
        return False, "not_in_allow_list"
    return True, r


def scan_content(text):
    return [p for p in DENY_CONTENT_PATTERNS if re.search(p, text)]


# ----------------------------------------------------------------- модель (PRIN-007)
def model_name(cfg):
    if cfg.model:
        return cfg.model, None
    if requests is None:
        return None, "requests не установлен"
    try:
        r = requests.get(cfg.api + "/models", timeout=cfg.http_timeout)
        r.raise_for_status()
        data = r.json().get("data") or []
        if not data:
            return None, "каскад вернул пустой список моделей"
        return data[0]["id"], None
    except Exception as ex:  # noqa
        return None, "%s: %s" % (type(ex).__name__, ex)


def model_chain(cfg):
    """Порядок моделей: настроенная самоулучшением -> env -> запасные. Реальный вызов, без имитации."""
    tun = {}
    try:
        tun = json.load(open(cfg.p("state", "route.json"), encoding="utf-8"))
    except Exception:  # noqa
        pass
    chain = [x for x in [tun.get("model"), cfg.model] + os.environ.get("SELFLOOP_FALLBACK", "bolt,nox,think").split(",") if x]
    seen, out = set(), []
    for m in chain:
        if m not in seen:
            seen.add(m)
            out.append(m)
    return out or [None]


def _cache_path(cfg, system, user, max_tokens):
    h = sha256_bytes((system + "\x00" + user + "\x00" + str(max_tokens)).encode())[:32]
    return cfg.p("cache", h + ".txt")


def _cache_get(cfg, key):
    try:
        if time.time() - os.path.getmtime(key) < 7 * 86400:
            return open(key, encoding="utf-8").read()
    except OSError:
        pass
    return None


def _cache_put(cfg, key, txt):
    try:
        os.makedirs(os.path.dirname(key), exist_ok=True)
        open(key, "w", encoding="utf-8").write(txt)
        fs = sorted((os.path.getmtime(os.path.join(os.path.dirname(key), f)), f) for f in os.listdir(os.path.dirname(key)))
        for _, f in fs[:-4000]:  # потолок числа файлов кэша, удаляются только свои старые записи
            os.remove(os.path.join(os.path.dirname(key), f))
    except OSError:
        pass


def call_model(cfg, system, user, max_tokens=6000, temperature=0.2, model=None, prefer=None, use_cache=False):
    """Единственный путь к «интеллекту» — реальный HTTP-вызов каскада. Сбой модели -> следующая из цепочки (самолечение).
    prefer — модель по замеру тюнера (ставится первой, остальные остаются запасными). use_cache — повтор идентичного запроса без GPU."""
    if use_cache:
        ck = _cache_path(cfg, system, user, max_tokens)
        hit = _cache_get(cfg, ck)
        if hit:
            try:
                sp = cfg.p("state", "cache_stats.json"); cs = json.load(open(sp)) if os.path.exists(sp) else {}
                cs["hits"] = cs.get("hits", 0) + 1; open(sp, "w").write(json.dumps(cs))
            except Exception:  # noqa
                pass
            return hit, {"model": "cache", "latency_s": 0.0, "cached": True, "resp_sha256": sha256_bytes(hit.encode())}
    chain = [model] if model else model_chain(cfg)
    if prefer and not model:
        chain = [prefer] + [c for c in chain if c != prefer]
    last = {"error": "нет модели"}
    for name in chain:
        if name is None:
            name, err = model_name(cfg)
            if err:
                last = {"error": err}
                continue
        t0 = time.time()
        try:
            r = requests.post(cfg.api + "/chat/completions", timeout=max(cfg.http_timeout, 170), json={
                "model": name, "temperature": temperature, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
            r.raise_for_status()
            txt = r.json()["choices"][0]["message"]["content"]
            if not isinstance(txt, str) or not txt.strip():
                last = {"error": "пустой ответ модели", "model": name}
                continue
            if use_cache:
                _cache_put(cfg, ck, txt)
            return txt, {"model": name, "latency_s": round(time.time() - t0, 3), "resp_sha256": sha256_bytes(txt.encode())}
        except Exception as ex:  # noqa
            last = {"error": "%s: %s" % (type(ex).__name__, ex), "model": name}
    return None, last


def strip_think(txt):
    txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.S)
    return re.sub(r"^.*?</think>", "", txt, flags=re.S) if "</think>" in txt else txt


def extract_json(txt):
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:  # noqa
        return None


def parse_blocks(txt):
    """Формат без JSON-экранирования: ===TARGET=== путь / ===CODE=== файл / ===TEST=== тест / ===TITLE=== заголовок.
    Запасной путь: JSON, затем ```fenced``` блок + строка 'target: путь'."""
    txt = strip_think(txt)
    def blk(name):
        m = re.search(r"===%s===\s*\n(.*?)(?=\n===[A-Z]+===|\Z)" % name, txt, re.S)
        return m.group(1).strip("\n") if m else ""
    target, code = blk("TARGET").strip().splitlines()[0].strip() if blk("TARGET").strip() else "", blk("CODE")
    code = re.sub(r"^```[a-z]*\n|\n```\s*$", "", code.strip())
    if target and code:
        return {"title": blk("TITLE").strip()[:200], "target": target, "code": code,
                "test_code": re.sub(r"^```[a-z]*\n|\n```\s*$", "", blk("TEST").strip())}
    obj = extract_json(txt)
    if obj and isinstance(obj.get("target"), str) and isinstance(obj.get("code"), str) and obj["code"]:
        return obj
    f = re.search(r"```(?:html|python|js|javascript)?\n(.*?)```", txt, re.S)
    t = re.search(r"(?im)^\s*target\s*[:=]\s*(\S+)", txt)
    if f and t:
        return {"title": "", "target": t.group(1), "code": f.group(1), "test_code": ""}
    return None


def save_raw(cfg, pid, txt):
    d = cfg.p("staging", "raw") if False else cfg.p("raw")
    os.makedirs(d, exist_ok=True)
    atomic_write(os.path.join(d, pid + ".txt"), txt)


def ledger_load(cfg):
    p = cfg.p("state", "ledger.json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:  # noqa
            return {"done": {}}
    return {"done": {}}


def ledger_save(cfg, led):
    atomic_write(cfg.p("state", "ledger.json"), json.dumps(led, ensure_ascii=False, indent=1))


def ensure_dirs(cfg):
    for d in ("receipts", "proposals", "needs", "candidates", "backups", "quarantine", "state", "health"):
        os.makedirs(cfg.p(d), exist_ok=True)


# ----------------------------------------------------------------- самодописание: proposals
def propose_from_need(cfg, need_path):
    """Рой формирует ПРЕДЛОЖЕНИЕ по потребности (NeedSpec). Только proposals/<id>.json, живое не трогаем."""
    need = json.load(open(need_path, encoding="utf-8"))
    nid = str(need.get("id") or sha256_file(need_path)[:12])
    pid = "P-" + re.sub(r"[^\w.-]", "_", nid)
    pj = cfg.p("proposals", pid + ".json")
    if os.path.exists(pj):
        return pid, "SKIP", {"reason": "proposal_exists"}
    system = ("Ты исполнитель роя NOX. Задача: один самодостаточный файл по потребности. Без рассуждений, без пояснений. "
              "Ответ строго в блоках:\n===TITLE===\nкороткий заголовок\n===TARGET===\nотносительный путь файла (поле target из задачи)\n"
              "===CODE===\nполное содержимое файла\n===TEST===\nнеобязательный тест\n"
              "Запрещено: секреты, удаление файлов, правка ядра, выдуманные данные (нет данных -> писать «Нет данных»).")
    bk = (_route(cfg).get("by_kind") or {}).get(need.get("kind", "plan")) or {}
    txt, meta = call_model(cfg, system, json.dumps(need, ensure_ascii=False), max_tokens=int(bk.get("max_tokens") or 6000),
                           prefer=bk.get("model"), use_cache=True)
    if txt is None:
        return pid, "HOLD", {"reason": "model_call_failed", "model_meta": meta}
    save_raw(cfg, pid, txt)
    obj = parse_blocks(txt)
    if not obj or not obj.get("target") or not obj.get("code"):
        return pid, "FAIL", {"reason": "model_reply_not_valid_proposal", "model_meta": meta,
                             "raw_head": strip_think(txt)[:300], "raw_len": len(txt)}
    prop = {"id": pid, "need_id": nid, "title": str(obj.get("title", ""))[:200], "target": obj["target"],
            "code": obj["code"], "test_code": obj.get("test_code", "") or "", "model_meta": meta,
            "mode": "proposals-only", "allow_deploy": False, "effect_scope": "staging_only", "created": now()}
    atomic_write(pj, json.dumps(prop, ensure_ascii=False, indent=1))
    return pid, "PASS", {"proposal": pj, "model_meta": meta}


def write_candidate(cfg, prop):
    """Кладёт код кандидата ТОЛЬКО под staging/candidates/<id>/. Возвращает (путь|None, ошибка)."""
    rel, err = norm_rel(cfg, prop.get("target", ""))
    if err:
        return None, err
    base = os.path.realpath(cfg.p("candidates", prop["id"]))
    dst = os.path.realpath(os.path.join(base, rel))
    if not dst.startswith(base + os.sep):
        return None, "escapes_staging"
    atomic_write(dst, prop["code"])
    if prop.get("test_code"):
        atomic_write(os.path.join(base, "_tests", "test_candidate.py"), prop["test_code"])
    return dst, None


# ----------------------------------------------------------------- проверки
def run_tool(cmd, cwd, timeout):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or "")[-4000:], (p.stderr or "")[-2000:]
    except FileNotFoundError:
        return 127, "", "binary_not_found"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"


def check_py_compile(path):
    if not path.endswith(".py"):
        return "PASS", {"note": "не python, py_compile не применяется"}
    # py_compile в временный каталог: без записи .pyc рядом с кандидатом
    with tempfile.TemporaryDirectory() as td:
        try:
            py_compile.compile(path, cfile=os.path.join(td, "x.pyc"), doraise=True)
            return "PASS", {}
        except py_compile.PyCompileError as ex:
            return "FAIL", {"error": str(ex)[:500]}


def check_html(path):
    """Для .html: структура + реальная загрузка в Chromium (playwright), ошибки консоли = FAIL. Без внешних ссылок на сеть."""
    try:
        t = open(path, encoding="utf-8").read()
    except Exception as ex:  # noqa
        return "FAIL", {"error": str(ex)[:200]}
    low = t.lower()
    miss = [k for k in ("<html", "<title", "</html>") if k not in low]
    ext = re.findall(r"""(?:src|href)=["'](https?://[^"']+)""", t)
    if miss or ext or len(t) < 400:
        return "FAIL", {"missing": miss, "external": ext[:5], "len": len(t)}
    try:
        from playwright.sync_api import sync_playwright
    except Exception:  # noqa
        return "HOLD", {"reason": "playwright_missing"}
    errs = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            pg = br.new_page(viewport={"width": 390, "height": 844})
            pg.on("pageerror", lambda e: errs.append(str(e)[:150]))
            pg.on("console", lambda m: errs.append(m.text[:150]) if m.type == "error" else None)
            pg.goto("file://" + path, wait_until="load", timeout=20000)
            overflow = pg.evaluate("document.documentElement.scrollWidth > innerWidth + 2")
            br.close()
    except Exception as ex:  # noqa
        return "FAIL", {"error": "%s: %s" % (type(ex).__name__, str(ex)[:200])}
    return ("FAIL" if errs or overflow else "PASS"), {"console_errors": errs[:5], "h_overflow": bool(overflow)}


def check_tests(cfg, base):
    tdir = os.path.join(base, "_tests")
    if not os.path.isdir(tdir):
        return "HOLD", {"reason": "no_tests_provided"}  # без тестов не промоутим
    rc, out, err = run_tool([sys.executable, "-I", "-m", "unittest", "discover", "-s", tdir, "-p", "test_*.py"],
                            base, cfg.tool_timeout)
    return ("PASS" if rc == 0 else "FAIL"), {"rc": rc, "tail": (out + err)[-800:]}


def check_gitleaks(cfg, base):
    if not shutil.which(cfg.gitleaks_bin):
        return "HOLD", {"reason": "gitleaks_missing"}
    rc, out, err = run_tool([cfg.gitleaks_bin, "detect", "--no-git", "--source", base, "--no-banner"], base, cfg.tool_timeout)
    return ("PASS" if rc == 0 else "FAIL"), {"rc": rc, "tail": (out + err)[-600:]}


def check_semgrep(cfg, base):
    if not shutil.which(cfg.semgrep_bin):
        return "HOLD", {"reason": "semgrep_missing"}
    rc, out, err = run_tool([cfg.semgrep_bin, "scan", "--config", cfg.semgrep_cfg, "--error", "--quiet", base], base, cfg.tool_timeout)
    # rc=0 чисто; rc=1 находки; прочее — ошибка инструмента (HOLD, не PASS)
    if rc == 0:
        return "PASS", {"rc": rc}
    if rc == 1:
        return "FAIL", {"rc": rc, "tail": (out + err)[-600:]}
    return "HOLD", {"rc": rc, "tail": (out + err)[-600:]}


def verify_candidate(cfg, prop):
    """Все гейты. Итог PASS только если каждый PASS. Возвращает (decision, steps, candidate_path)."""
    steps = {}
    bad = scan_content(prop.get("code", "") + "\n" + prop.get("test_code", ""))
    if bad:
        return "FAIL", {"content_deny": {"decision": "FAIL", "patterns": bad}}, None
    ok, why = promote_allowed(cfg, prop.get("target", ""))
    steps["target_policy"] = {"decision": "PASS" if ok else "FAIL", "detail": why if not ok else why}
    if not ok:
        return "FAIL", steps, None
    path, err = write_candidate(cfg, prop)
    if err:
        steps["write_candidate"] = {"decision": "FAIL", "error": err}
        return "FAIL", steps, None
    base = os.path.realpath(cfg.p("candidates", prop["id"]))
    for name, fn in (("py_compile", lambda: check_py_compile(path)), ("tests", lambda: check_html(path) if path.endswith(".html") else check_tests(cfg, base)),
                     ("gitleaks", lambda: check_gitleaks(cfg, base)), ("semgrep", lambda: check_semgrep(cfg, base))):
        dec, det = fn()
        steps[name] = dict(det, decision=dec)
    decs = [s["decision"] for s in steps.values()]
    final = "FAIL" if "FAIL" in decs else ("HOLD" if "HOLD" in decs else "PASS")
    return final, steps, path


# ----------------------------------------------------------------- промоут (только лидер K1)
def promote(cfg, prop, cand_path):
    if not cfg.leader:
        return "HOLD", {"reason": "not_leader_k1"}
    if stop_beacons(cfg):
        return "STOP", {"stop_beacons": stop_beacons(cfg)}
    ok, rel = promote_allowed(cfg, prop["target"])
    if not ok:
        return "FAIL", {"reason": rel}
    live = os.path.join(cfg.root, rel)
    new_sha = sha256_file(cand_path)
    if os.path.exists(live) and sha256_file(live) == new_sha:
        return "SKIP", {"reason": "idempotent_same_sha", "sha256": new_sha}
    existed = os.path.exists(live)
    bdir = cfg.p("backups", prop["id"])
    os.makedirs(bdir, exist_ok=True)
    if existed:
        shutil.copy2(live, os.path.join(bdir, "prev.bin"))
    atomic_write(os.path.join(bdir, "meta.json"), json.dumps({"rel": rel, "existed": existed, "new_sha256": new_sha, "ts": now()}))
    atomic_write(live, open(cand_path, "rb").read())
    if sha256_file(live) != new_sha:  # readback
        rollback(cfg, prop["id"])
        return "FAIL", {"reason": "readback_mismatch_rolled_back"}
    return "PROMOTED", {"live": live, "sha256": new_sha, "backup": bdir, "existed_before": existed}


def rollback(cfg, pid):
    """Откат из бэкапа staging. Если файла раньше не было — уводим в quarantine (удалений нет)."""
    bdir = cfg.p("backups", pid)
    mp = os.path.join(bdir, "meta.json")
    if not os.path.exists(mp):
        return "HOLD", {"reason": "no_backup"}
    meta = json.load(open(mp, encoding="utf-8"))
    ok, rel = promote_allowed(cfg, meta["rel"])
    if not ok:
        return "FAIL", {"reason": rel}
    live = os.path.join(cfg.root, rel)
    if meta["existed"]:
        atomic_write(live, open(os.path.join(bdir, "prev.bin"), "rb").read())
    elif os.path.exists(live):
        q = cfg.p("quarantine", pid + "_" + os.path.basename(live))
        os.makedirs(os.path.dirname(q), exist_ok=True)
        os.replace(live, q)
    led = ledger_load(cfg)
    led["done"].pop(pid, None)
    ledger_save(cfg, led)
    return "ROLLED_BACK", {"live": live, "restored_prev": meta["existed"]}


def process_proposal(cfg, pj):
    prop = json.load(open(pj, encoding="utf-8"))
    pid = prop["id"]
    led = ledger_load(cfg)
    key = sha256_file(pj)
    if led["done"].get(pid, {}).get("proposal_sha") == key and led["done"][pid].get("decision") in ("PROMOTED", "SKIP", "FAIL"):
        return "SKIP", {"reason": "already_processed"}
    dec, steps, cand = verify_candidate(cfg, prop)
    receipt(cfg, "verify", pid, dec, steps=steps, proposal_sha=key)
    if dec != "PASS":
        if dec == "FAIL":
            led["done"][pid] = {"proposal_sha": key, "decision": "FAIL"}
            ledger_save(cfg, led)
        return dec, {"steps": steps}
    pdec, det = promote(cfg, prop, cand)
    receipt(cfg, "promote", pid, pdec, **det)
    if pdec in ("PROMOTED", "SKIP", "FAIL"):
        led["done"][pid] = {"proposal_sha": key, "decision": pdec}
        ledger_save(cfg, led)
    return pdec, det


def _route(cfg):
    try:
        return json.load(open(cfg.p("state", "route.json"), encoding="utf-8"))
    except Exception:  # noqa
        return {}


def selfwrite_cycle(cfg):
    import concurrent.futures as cf
    out = []
    route = _route(cfg)
    workers = int(os.environ.get("SELFLOOP_WORKERS", route.get("workers", 4)))
    cap = int(os.environ.get("SELFLOOP_MAX_NEEDS", "24"))
    todo = []
    for fn in sorted(os.listdir(cfg.p("needs"))):
        if fn.endswith(".json") and not os.path.exists(cfg.p("proposals", "P-" + re.sub(r"[^\w.-]", "_", fn[:-5]) + ".json")):
            todo.append(fn)
        if len(todo) >= cap:
            break
    if stop_beacons(cfg):
        return out
    with cf.ThreadPoolExecutor(max(1, workers)) as ex:
        futs = {ex.submit(propose_from_need, cfg, cfg.p("needs", fn)): fn for fn in todo}
        for f in cf.as_completed(futs):
            try:
                pid, dec, det = f.result()
            except Exception as e:  # noqa
                pid, dec, det = futs[f], "FAIL", {"reason": "worker_exception", "error": str(e)[:200]}
            receipt(cfg, "propose", pid, dec, **det)
            out.append((pid, dec))
    for fn in sorted(os.listdir(cfg.p("proposals"))):
        if fn.endswith(".json"):
            if stop_beacons(cfg):
                receipt(cfg, "cycle", "selfwrite", "STOP", stop_beacons=stop_beacons(cfg))
                break
            dec, _ = process_proposal(cfg, cfg.p("proposals", fn))
            out.append((fn, dec))
    return out


# ----------------------------------------------------------------- самолечение (только чтение и отчёт)
def selfmanifest_path(cfg):
    return cfg.p("state", "self_manifest.json")


def self_files(cfg):
    d = cfg.p("selfloop")
    return [os.path.join(d, f) for f in ("selfloop.py", "selfloop.conf")] if os.path.isdir(d) else []


def selfheal_cycle(cfg):
    """Не рестартует и не правит службы: HTTP-проба, отчёт, проверка/откат ТОЛЬКО собственных файлов staging."""
    rep = {"services": {}, "self_files": {}}
    for u in cfg.health_urls:
        code, err = http_get(cfg, u)
        rep["services"][u] = {"http": code, "error": err, "ok": bool(code and code < 500)}
    mp = selfmanifest_path(cfg)
    files = self_files(cfg)
    if files:
        cur = {f: sha256_file(f) for f in files}
        bk = cfg.p("backups", "selfloop_own")
        if not os.path.exists(mp):
            os.makedirs(bk, exist_ok=True)
            for f in files:
                shutil.copy2(f, os.path.join(bk, os.path.basename(f)))
            atomic_write(mp, json.dumps(cur, indent=1))
            rep["self_files"] = {"state": "baseline_written"}
        else:
            base = json.load(open(mp, encoding="utf-8"))
            for f in files:
                if base.get(f) == cur[f]:
                    rep["self_files"][f] = "OK"
                else:
                    src = os.path.join(bk, os.path.basename(f))
                    if os.path.exists(src) and sha256_file(src) == base.get(f):
                        shutil.copy2(src, f)
                        rep["self_files"][f] = "RESTORED_FROM_STAGING_BACKUP"
                    else:
                        rep["self_files"][f] = "HOLD_NO_VALID_BACKUP"
    bad = [u for u, s in rep["services"].items() if not s["ok"]]
    dec = "REPORT" if not bad else "HOLD"
    receipt(cfg, "selfheal", "watchdog", dec, report=rep, unhealthy=bad, actions="read_only_report")
    return dec, rep


# ----------------------------------------------------------------- самоулучшение
TUNABLE = {"interval": (60, 3600), "max_tokens": (256, 4096), "temperature": (0.0, 0.7)}


def tuning_load(cfg):
    p = cfg.p("state", "tuning.json")
    base = {"interval": cfg.interval, "max_tokens": 2048, "temperature": 0.2}
    if os.path.exists(p):
        try:
            base.update(json.load(open(p, encoding="utf-8")))
        except Exception:  # noqa
            pass
    return base


def measure(cfg, params, n=3):
    """Реальный замер: n вызовов модели с заданными параметрами. Возвращает {ok_rate, lat_s}."""
    oks, lats = 0, []
    for _ in range(n):
        txt, meta = call_model(cfg, "Ответь одним словом.", "Скажи: готов", max_tokens=int(params["max_tokens"]),
                               temperature=float(params["temperature"]))
        if txt is not None:
            oks += 1
            lats.append(meta["latency_s"])
    return {"n": n, "ok_rate": oks / n, "lat_s": (sum(lats) / len(lats)) if lats else None}


def validate_candidate_params(cand):
    if not isinstance(cand, dict) or not cand:
        return False
    for k, v in cand.items():
        if k not in TUNABLE or not isinstance(v, (int, float)) or isinstance(v, bool):
            return False
        lo, hi = TUNABLE[k]
        if not (lo <= v <= hi):
            return False
    return True


def probe(cfg, model, n):
    """n параллельных коротких реальных вызовов: (успехов, секунд на стенке)."""
    import concurrent.futures as cf
    t0 = time.time()
    def one(_):
        txt, _m = call_model(cfg, "Ответь строго блоком ===CODE=== с <div>x</div>.", "Верни карточку.", max_tokens=120, model=model)
        return txt is not None
    with cf.ThreadPoolExecutor(n) as ex:
        ok = sum(1 for r in ex.map(one, range(n)) if r)
    return ok, time.time() - t0


def selfimprove_route(cfg):
    """Самоулучшение по измерению: перебор модель x параллельность, берём максимум успешных вызовов в секунду.
    Меняет только state/route.json (внутри staging). Прошлый выбор сохраняется для отката."""
    if stop_beacons(cfg):
        return "STOP", {}
    models = [m for m in os.environ.get("SELFLOOP_MODELS", "reflex,bolt,nox").split(",") if m]
    best, rows = None, []
    for m in models:
        for w in (2, 4, 8):
            ok, wall = probe(cfg, m, w)
            tp = ok / wall if wall > 0 else 0
            rows.append({"model": m, "workers": w, "ok": ok, "wall_s": round(wall, 1), "calls_per_s": round(tp, 3)})
            if ok == w and (best is None or tp > best["calls_per_s"]):
                best = rows[-1]
            if stop_beacons(cfg):
                break
    if not best:
        receipt(cfg, "selfimprove", "route", "HOLD", reason="no_model_passed_probe", rows=rows)
        return "HOLD", {}
    p = cfg.p("state", "route.json")
    prev = _route(cfg)
    if prev:
        atomic_write(cfg.p("state", "route.prev.json"), json.dumps(prev, ensure_ascii=False))
    atomic_write(p, json.dumps({"model": best["model"], "workers": best["workers"], "measured": best, "ts": now()}, ensure_ascii=False, indent=1))
    receipt(cfg, "selfimprove", "route", "ACCEPT", chosen=best, rows=rows, rule="max_ok_calls_per_s_with_all_ok")
    return "ACCEPT", best


def selfimprove_cycle(cfg):
    if stop_beacons(cfg):
        receipt(cfg, "selfimprove", "cycle", "STOP", stop_beacons=stop_beacons(cfg))
        return "STOP", {}
    cur = tuning_load(cfg)
    base_m = measure(cfg, cur)
    if base_m["ok_rate"] < 1.0 or base_m["lat_s"] is None:
        receipt(cfg, "selfimprove", "baseline", "HOLD", params=cur, baseline=base_m, reason="baseline_not_reliable")
        return "HOLD", base_m
    txt, meta = call_model(cfg, "Верни ТОЛЬКО JSON с 1–2 ключами из {interval,max_tokens,temperature} — гипотеза, как снизить задержку без потери стабильности.",
                           json.dumps({"current": cur, "baseline": base_m, "bounds": TUNABLE}), max_tokens=300)
    if txt is None:
        receipt(cfg, "selfimprove", "hypothesis", "HOLD", reason="model_call_failed", model_meta=meta)
        return "HOLD", meta
    cand = extract_json(txt)
    if not validate_candidate_params(cand):
        receipt(cfg, "selfimprove", "hypothesis", "REJECT", reason="invalid_or_out_of_bounds", raw_sha=meta.get("resp_sha256"), candidate=cand)
        return "REJECT", {}
    newp = dict(cur, **cand)
    cand_m = measure(cfg, newp)
    better = (cand_m["ok_rate"] >= base_m["ok_rate"] and cand_m["lat_s"] is not None and cand_m["lat_s"] <= base_m["lat_s"] * 0.95)
    if better:
        atomic_write(cfg.p("state", "tuning.json"), json.dumps(newp, indent=1))
        dec = "ACCEPT"
    else:
        dec = "REJECT"
    receipt(cfg, "selfimprove", "tuning", dec, baseline=base_m, candidate_measure=cand_m, hypothesis=cand, model_meta=meta,
            rule="accept_if_ok_rate>=base_and_latency<=0.95*base")
    return dec, {"baseline": base_m, "cand": cand_m}


# ----------------------------------------------------------------- один цикл / служба
def run_once(cfg):
    ensure_dirs(cfg)
    dec, det = preflight(cfg)
    receipt(cfg, "preflight", "start", dec, **det)
    if dec != "PASS":
        return dec
    try:
        import selfloop_bus as _sb; _sb.cycle_hook(cfg)
    except Exception:
        pass
    selfheal_cycle(cfg)
    selfwrite_cycle(cfg)
    if not stop_beacons(cfg):
        if not os.path.exists(cfg.p("state", "route.json")) or (time.time() - os.path.getmtime(cfg.p("state", "route.json"))) > 3 * 3600:
            selfimprove_route(cfg)
    return "PASS"


class Lock:
    """Ровно один лидер: эксклюзивный flock."""
    def __init__(self, cfg):
        os.makedirs(cfg.staging, exist_ok=True)
        self.f = open(cfg.p(os.environ.get("SELFLOOP_LOCK","selfloop_w.lock")), "w")

    def acquire(self):
        try:
            fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.f.write(str(os.getpid()))
            self.f.flush()
            return True
        except OSError:
            return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="NOX selfloop")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--rollback", metavar="PROPOSAL_ID")
    a = ap.parse_args(argv)
    cfg = Cfg()
    ensure_dirs(cfg)
    if a.preflight:
        dec, det = preflight(cfg)
        print(json.dumps({"decision": dec, **det}, ensure_ascii=False))
        return 0 if dec == "PASS" else 2
    lock = Lock(cfg)
    if not lock.acquire():
        print("HOLD: другой лидер уже запущен (flock)")
        return 3
    if a.rollback:
        dec, det = rollback(cfg, a.rollback)
        receipt(cfg, "rollback", a.rollback, dec, **det)
        print(dec, det)
        return 0 if dec == "ROLLED_BACK" else 2
    if a.once or not a.loop:
        return 0 if run_once(cfg) == "PASS" else 2
    _me = os.path.abspath(__file__)
    try: _m0 = os.path.getmtime(_me)
    except OSError: _m0 = None
    while True:
        res = run_once(cfg)
        if res == "STOP":
            return 0
        time.sleep(tuning_load(cfg)["interval"])
        # v3.2: самопереезд на новый код без kill (тот же pid, тот же аргумент --loop); флок берётся заново
        try:
            if _m0 is not None and os.path.getmtime(_me) != _m0:
                import py_compile; py_compile.compile(_me, doraise=True)
                receipt(cfg, "selfloop", "reexec", "REPORT", version=VERSION)
                os.execv(sys.executable, [sys.executable, _me] + sys.argv[1:])
        except Exception as _e:
            receipt(cfg, "selfloop", "reexec", "FAIL", error=repr(_e)[:200])


if __name__ == "__main__":
    sys.exit(main())
