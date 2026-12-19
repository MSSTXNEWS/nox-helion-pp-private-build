#!/usr/bin/env python3
"""nox_v7_readonly — серверные read-only эндпоинты /v7/*: moderation/status, scope/status, stop/status, market/catalog. stdlib only.
Только GET. Ничего не создаёт/не удаляет/не пишет. STOP: только os.lstat файлов (существование, mtime, размер) — содержимое не читается.
Нет источника — {"status":"HOLD","why":...} (никаких выдуманных данных).
  /v7/stop/status       — какие из STOP-путей существуют (+mtime/size/age_s)
  /v7/moderation/status — реальные HTTP-пробы guard (:8120 llama-guard, :8121 nox_guard_q3) GET /health, таймаут 2 с; ON только если оба 200
  /v7/scope/status      — содержимое state/scope/status.json (или config/scope.json) если файл есть (<=256 КиБ, + sha256); иначе HOLD
  /v7/market/catalog    — содержимое state/market/catalog.json (или config/market_catalog.json); иначе HOLD
Подключение: handle(method, path) -> (status, obj) | None (не наш путь); maybe_handle(path) для http.server; fastapi_router(); register_flask(app).
"""
import hashlib, json, os, pathlib, time, urllib.request

ROOT = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
STOP_PATHS = ["/run/nox/STOP", str(ROOT / "STOP"), str(ROOT / "channel/STOP")]
GUARDS = {"guard_8120": "http://127.0.0.1:8120/health", "guard_8121": "http://127.0.0.1:8121/health"}
SOURCES = {"scope": ("state/scope/status.json", "config/scope.json"), "market": ("state/market/catalog.json", "config/market_catalog.json")}
MAX_BYTES = 256 * 1024
ROUTES = ("/v7/moderation/status", "/v7/scope/status", "/v7/stop/status", "/v7/market/catalog")


def stop_status(now=None):
    now = now or time.time(); items = []
    for p in STOP_PATHS:
        try:
            st = os.lstat(p); items.append({"path": p, "exists": True, "size": st.st_size, "mtime": int(st.st_mtime), "age_s": int(now - st.st_mtime)})
        except FileNotFoundError: items.append({"path": p, "exists": False})
        except OSError as e: items.append({"path": p, "exists": None, "error": e.__class__.__name__})
    unk = any(i["exists"] is None for i in items)
    return {"status": "UNKNOWN" if unk else "STOPPED" if any(i["exists"] for i in items) else "RUNNING", "paths": items, "ts": int(now)}


def probe(url):
    try:
        with urllib.request.urlopen(url, timeout=2) as r: return r.status
    except urllib.error.HTTPError as e: return e.code
    except Exception: return None


def moderation_status(prober=probe):
    codes = {k: prober(u) for k, u in GUARDS.items()}
    on = all(c == 200 for c in codes.values())
    return {"status": "ON" if on else "DEGRADED", "guards": codes, "note": "ON = оба guard отвечают 200; решение о включении модерации здесь не принимается", "ts": int(time.time())}


def file_source(kind):
    for rel in SOURCES[kind]:
        p = ROOT / rel
        try: st = p.stat()
        except OSError: continue
        if not p.is_file(): continue
        if st.st_size > MAX_BYTES: return {"status": "HOLD", "why": "source_too_large", "source": rel, "size": st.st_size}
        raw = p.read_bytes()
        try: data = json.loads(raw)
        except ValueError: return {"status": "HOLD", "why": "source_not_json", "source": rel}
        return {"status": "OK", "source": rel, "sha256": hashlib.sha256(raw).hexdigest(), "mtime": int(st.st_mtime), "data": data}
    return {"status": "HOLD", "why": "no_source", "looked_in": list(SOURCES[kind])}


def handle(method, path):
    path = path.split("?", 1)[0].rstrip("/")
    if path not in ROUTES: return None
    if method != "GET": return 405, {"ok": False, "error": "read-only: только GET"}
    obj = {"/v7/stop/status": stop_status, "/v7/moderation/status": moderation_status,
           "/v7/scope/status": lambda: file_source("scope"), "/v7/market/catalog": lambda: file_source("market")}[path]()
    return 200, obj


def maybe_handle(path, method="GET"):
    r = handle(method, path)
    return None if r is None else (r[0], json.dumps(r[1], ensure_ascii=False).encode())


def fastapi_router():
    from fastapi import APIRouter
    from fastapi.responses import JSONResponse
    rt = APIRouter()
    for p in ROUTES:
        rt.add_api_route(p, (lambda p=p: JSONResponse(handle("GET", p)[1])), methods=["GET"])
    return rt


def register_flask(app):
    from flask import jsonify
    for p in ROUTES:
        app.add_url_rule(p, "nox_v7_ro_" + p.replace("/", "_"), (lambda p=p: jsonify(handle("GET", p)[1])), methods=["GET"])
