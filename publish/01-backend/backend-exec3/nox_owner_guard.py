"""Staging candidate: protect Razum routes with scoped opaque owner tokens."""
import hashlib
import hmac
import json
import os
import re
import threading
import time

_TOKEN = re.compile(r"[A-Za-z0-9._~-]{32,128}")
_PRINCIPAL = re.compile(r"[A-Za-z0-9_.-]{1,48}")
_DIGEST = re.compile(r"[0-9a-f]{64}")
_SCOPE = {"read": 1, "write": 2, "admin": 3}
_ADMIN = {"/memory/sleep", "/canon/ledger", "/canon/guard", "/absorb", "/v7/act/move"}
_READ_POST = {"/svod", "/canon/panel", "/canon/next_wave"}

def required_scope(method, path):
    if path in _ADMIN or path.startswith("/canon/ability/"):
        return "admin"
    return "read" if method == "GET" or path in _READ_POST else "write"

class OwnerGuard:
    def __init__(self, credentials, limit=60, clock=time.monotonic):
        if not isinstance(credentials, list) or not 1 <= len(credentials) <= 64:
            raise ValueError("credential configuration must contain 1–64 keys")
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise ValueError("invalid rate limit")
        self._keys = {}
        for record in credentials:
            if not isinstance(record, dict) or set(record) != {"sha256", "principal", "scope"}:
                raise ValueError("invalid credential record")
            digest, principal, scope = (record[k] for k in ("sha256", "principal", "scope"))
            if not isinstance(digest, str) or not _DIGEST.fullmatch(digest):
                raise ValueError("invalid digest")
            if not isinstance(principal, str) or not _PRINCIPAL.fullmatch(principal):
                raise ValueError("invalid principal")
            if not isinstance(scope, str) or scope not in _SCOPE or digest in self._keys:
                raise ValueError("invalid or duplicate key")
            self._keys[digest] = (principal, scope)
        self._clock = clock
        self._limit = limit
        self._hits = {}
        self._lock = threading.Lock()

    @classmethod
    def from_env(cls):
        raw = os.environ.get("NOX_OWNER_KEYRING", "")
        if len(raw) > 16000:
            raise ValueError("invalid owner authentication configuration")
        return cls(json.loads(raw), int(os.environ.get("NOX_OWNER_PER_MINUTE", "60")))

    def verify(self, headers, scope):
        values = headers.get_all("Authorization", [])
        if len(values) != 1:
            return 401
        kind, sep, token = values[0].partition(" ")
        if not sep or kind.lower() != "bearer" or not _TOKEN.fullmatch(token):
            return 401
        candidate = hashlib.sha256(token.encode("ascii")).hexdigest()
        match = None
        for digest, credential in self._keys.items():
            if hmac.compare_digest(digest, candidate):
                match = credential
        if match is None:
            return 401
        principal, granted = match
        if _SCOPE[granted] < _SCOPE[scope]:
            return 403
        with self._lock:
            now = self._clock()
            start, count = self._hits.get(principal, (now, 0))
            if now - start >= 60:
                start, count = now, 0
            if count >= self._limit:
                return 429
            self._hits[principal] = (start, count + 1)
        return 200
