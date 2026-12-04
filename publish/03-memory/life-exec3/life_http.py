"""Opt-in, read-only LIFE projection; safe if the internal route is reached accidentally."""
import hmac
import json
import sqlite3
from pathlib import Path
from ipaddress import ip_address

from life_runtime import MODES

PATH = "/v7/self/life"
SCHEMA = "nox.life.http.v1"


def _snapshot(db):
    row = db.execute("SELECT version, config FROM life_snapshot WHERE id=1").fetchone()
    if row is None:
        raise ValueError("no lifecycle snapshot")
    version, raw = row
    if type(version) is not int or version < 0:
        raise ValueError("invalid version")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("invalid snapshot")
    mode, paused = data.get("mode"), data.get("paused")
    if mode not in MODES or type(paused) is not bool:
        raise ValueError("invalid configuration")
    reason = "owner_paused" if paused else "off" if mode == "off" else "runtime_unverified"
    return {"schema": SCHEMA, "snapshot_version": version, "configured_mode": mode,
            "status": reason, "verified_stages": [], "last_owner_chat": None}


def _load(path):
    path = Path(path)
    if not path.is_absolute() or not path.is_file() or path.is_symlink():
        raise FileNotFoundError()
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.25)
    try:
        db.execute("PRAGMA query_only=ON")
        return _snapshot(db)
    finally:
        db.close()


def _allow(peer, bearer, token):
    try:
        ip = ip_address(peer)
        if not (ip.is_loopback or (getattr(ip, "ipv4_mapped", None) and ip.ipv4_mapped.is_loopback)):
            return False
    except (ValueError, TypeError):
        return False
    return (isinstance(bearer, str) and len(bearer) <= 520 and bearer.startswith("Bearer ") and
            hmac.compare_digest(bearer[7:].encode("utf-8"), token.encode("utf-8")))


def route(path, method, peer, bearer, env, state_dir, *, read_state=_load):
    """Return (body, code), or None to preserve native route behavior."""
    if path != PATH or env.get("NOX_LIFE_STATUS_ROUTE") != "1":
        return None
    token = env.get("NOX_LIFE_STATUS_TOKEN", "")
    if not 32 <= len(token) <= 512 or not token.isascii() or not all(33 <= ord(c) <= 126 for c in token):
        return None
    if not _allow(peer, bearer or "", token):
        return {"error": "not found"}, 404
    if method != "GET":
        return {"error": "method not allowed"}, 405
    path = Path(state_dir).absolute() / "life_runtime.sqlite3"
    try:
        return read_state(path), 200
    except (sqlite3.Error, OSError, ValueError, TypeError):
        return {"schema": SCHEMA, "status": "HOLD", "reason": "snapshot_unavailable"}, 503

def respond(handler, result):
    body, status = result
    payload = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)
