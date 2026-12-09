"""ACT-SAFE-11 Сеть — только разрешённый список. Готовность: TL3.

Список меняет владелец (state/net_allow.json: {"hosts":[...]}); NOX его только читает. Нет списка = сеть закрыта.
"""
from __future__ import annotations
from urllib.parse import urlparse
from ..common import state_dir, read_json, Hold

LOCAL = {"127.0.0.1", "localhost", "::1"}

def allowed_hosts() -> set:
    d = read_json(state_dir() / "net_allow.json", default={}) or {}
    return set(d.get("hosts", [])) | LOCAL

def check_url(url: str, local_only: bool = False) -> str:
    host = (urlparse(url).hostname or "").lower()
    pool = LOCAL if local_only else allowed_hosts()
    if host not in pool:
        raise Hold(f"NET_HOST_NOT_ALLOWED:{host}")
    return host
