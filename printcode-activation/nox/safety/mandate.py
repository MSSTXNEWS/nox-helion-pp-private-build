"""ACT-SAFE-02 Мандат: TTL + бюджет (время/токены/ресурс-юниты). Готовность: TL4.

state/mandate.json пишет ТОЛЬКО владелец: {"stop":false,"not_after":<unix>,"budget":{"seconds":..,"tokens":..,"units":..},
"scope":[...],"mac":"<hex>"}. mac = HMAC-SHA256 по каноническому JSON без mac; ключ — файл по пути из env
NOX_OWNER_MAC_KEY_FILE (сам ключ в код/репо не попадает). Расход NOX пишет в отдельный state/mandate_spent.json
(только возрастает). По исчерпании -> остановка и ожидание владельца; продлить из кода нельзя.
"""
from __future__ import annotations
import hashlib, hmac, json, os
from pathlib import Path
from ..common import state_dir, read_json, atomic_write_json, now, Hold, file_lock

KEY_ENV = "NOX_OWNER_MAC_KEY_FILE"
RESOURCES = ("seconds", "tokens", "units")


def _canon(m: dict) -> bytes:
    return json.dumps({k: v for k, v in m.items() if k != "mac"}, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode()

def _key() -> bytes | None:
    p = os.environ.get(KEY_ENV)
    if not p: return None
    try:
        k = Path(p).read_bytes().strip()
    except OSError:
        return None
    return k if 32 <= len(k) <= 128 else None   # как в 02_ledger: 32..128 байт

def verify_mac(m: dict) -> bool:
    k = _key()
    mac = m.get("mac")
    if k is None or type(mac) is not str:
        return False
    return hmac.compare_digest(hmac.new(k, _canon(m), hashlib.sha256).hexdigest(), mac)

def load() -> dict:
    m = read_json(state_dir() / "mandate.json", default=None)
    if not isinstance(m, dict) or not verify_mac(m):
        raise Hold("MANDATE_INVALID_OR_UNSIGNED")
    if m.get("stop") is not False:
        raise Hold("MANDATE_STOP")
    nb = m.get("not_after")
    if type(nb) not in (int, float) or now() >= nb:
        raise Hold("MANDATE_TTL_EXPIRED")
    return m

def mandate_sha() -> str:
    m = load()
    return hashlib.sha256(_canon(m)).hexdigest()

def spent() -> dict:
    s = read_json(state_dir() / "mandate_spent.json", default={}) or {}
    return {r: max(0, s.get(r, 0)) for r in RESOURCES}

def charge(**amount) -> dict:
    """Списать расход. Только неотрицательные величины; превышение бюджета -> Hold."""
    m = load()
    for r, v in amount.items():
        if r not in RESOURCES or type(v) not in (int, float) or v < 0:
            raise Hold("CHARGE_INVALID")
    with file_lock("mandate_spent"):               # N воркеров: read-modify-write расхода атомарно
        s = spent()
        for r, v in amount.items():
            s[r] += v
        atomic_write_json(state_dir() / "mandate_spent.json", s)
    for r in RESOURCES:
        if s[r] > m.get("budget", {}).get(r, 0):
            raise Hold(f"MANDATE_BUDGET_EXHAUSTED:{r}")
    return s

def remaining() -> dict:
    m = load(); s = spent()
    return {r: m.get("budget", {}).get(r, 0) - s[r] for r in RESOURCES}
