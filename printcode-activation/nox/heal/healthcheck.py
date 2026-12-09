"""ACT-HEAL-02 watchdog + health-checks эндпоинтов (/chat, /council, /svod); деградация -> изоляция узла. Готовность: TL2 (K1: реальные эндпоинты).

HTTP-запросы идут ТОЛЬКО на localhost (net_allow.check_url(local_only=True)) через инъектируемый fetcher; по умолчанию urllib с таймаутом.
Изоляция узла = пометка в state/isolated_nodes.json (трафик не маршрутизируется), без удаления чего-либо.
"""
from __future__ import annotations
import time
from dataclasses import dataclass
from typing import Callable
from ..common import state_dir, read_json, atomic_write_json, Hold
from ..safety import net_allow, refonly

ENDPOINTS = ("/chat", "/council", "/svod")

@dataclass
class Health:
    endpoint: str; ok: bool; latency_ms: float; detail: str = ""

def _default_fetch(url: str, timeout: float = 3.0) -> int:
    refonly.require_exec_permission("heal.healthcheck.fetch")
    import urllib.request
    net_allow.check_url(url, local_only=True)
    with urllib.request.urlopen(url, timeout=timeout) as r:     # noqa: S310 (localhost only, проверено выше)
        return r.status

def probe(base: str, fetch: Callable[[str], int] = _default_fetch) -> list:
    out = []
    for ep in ENDPOINTS:
        t = time.time()
        try:
            code = fetch(base.rstrip("/") + ep + "/health")
            out.append(Health(ep, 200 <= code < 300, (time.time() - t) * 1000, f"http {code}"))
        except Hold: raise
        except Exception as e:
            out.append(Health(ep, False, (time.time() - t) * 1000, type(e).__name__))
    return out

def isolate_degraded(results: list, max_latency_ms: float = 2000) -> list:
    bad = [r.endpoint for r in results if not r.ok or r.latency_ms > max_latency_ms]
    p = state_dir() / "isolated_nodes.json"
    cur = set(read_json(p, default=[]) or [])
    atomic_write_json(p, sorted(cur | set(bad)))
    return bad
