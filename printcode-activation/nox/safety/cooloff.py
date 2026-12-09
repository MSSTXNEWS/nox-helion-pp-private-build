"""ACT-SAFE-10 Cool-off + passkey для чувствительных операций. Готовность: TL4.

request() создаёт заявку (state/owner_pending.json) с отсрочкой COOL_OFF; подтвердить может только владелец, записав
state/owner_confirm_<op>.json c mac (ключ из env NOX_OWNER_MAC_KEY_FILE — тот же механизм, что у мандата).
Сам NOX подтверждение не создаёт. TODO(K1): связать с настоящим WebAuthn-passkey владельца.
"""
from __future__ import annotations
import hmac, hashlib
from ..common import state_dir, read_json, atomic_write_json, now, Hold
from . import mandate

COOL_OFF_SECONDS = 15 * 60

def request(op: str, detail: str) -> dict:
    rec = {"op": op, "detail": detail[:300], "requested": now(), "not_before": now() + COOL_OFF_SECONDS}
    atomic_write_json(state_dir() / f"owner_pending_{op}.json", rec)
    return rec

def confirmed(op: str) -> bool:
    pend = read_json(state_dir() / f"owner_pending_{op}.json", default=None)
    conf = read_json(state_dir() / f"owner_confirm_{op}.json", default=None)
    if not pend or not conf or conf.get("op") != op or now() < pend["not_before"]:
        return False
    k = mandate._key()
    if k is None:
        return False
    want = hmac.new(k, f"{op}|{pend['requested']}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(want, str(conf.get("mac", "")))

def require(op: str) -> None:
    if not confirmed(op):
        raise Hold(f"OWNER_CONFIRM_REQUIRED:{op}")
