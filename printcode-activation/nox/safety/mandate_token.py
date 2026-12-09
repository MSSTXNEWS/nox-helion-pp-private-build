"""IMP-SAFE-022 (ACT-SAFE-02): подписанный токен мандата на действие — УСИЛЕНИЕ мандата, а не его замена. Готовность: TL1 (клон).

Токен: {jti, sub(TaskID), scope[], act_sha?, iat, exp, mac}. HMAC тем же ключом владельца (NOX_OWNER_MAC_KEY_FILE). ВЫПУСК — только у владельца
(tools/owner_tool/внешний процесс): в этом модуле функции выпуска для рантайма НЕТ (issue_for_tests живёт в tests/_env). verify():
подпись; exp <= mandate.not_after и exp-iat <= MAX_TTL; scope ⊆ scope мандата; sub совпадает с TaskID; action-sha совпадает, если задан;
jti не отозван (state/token_revoked.json, пишет владелец) и не использован повторно (replay-ledger, один раз). Любая ошибка = Hold.
"""
from __future__ import annotations
import hashlib, json
from ..common import Hold, state_dir, read_json, now, file_lock
from . import mandate, stop

MAX_TTL = 3600.0
LEDGER = "token_ledger.jsonl"


def _canon(t: dict) -> bytes:
    return json.dumps({k: v for k, v in t.items() if k != "mac"}, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def action_sha(action) -> str:
    return hashlib.sha256(json.dumps(action, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def _used() -> set:
    p = state_dir() / LEDGER
    if not p.exists(): return set()
    return {json.loads(l)["jti"] for l in p.read_text().splitlines() if l.strip()}


def verify(token: dict, task_id: str, need_scope, action=None, consume: bool = True) -> dict:
    if not isinstance(token, dict) or not mandate.verify_mac(token): raise Hold("TOKEN_INVALID_OR_UNSIGNED")
    if stop.is_stopped(): raise Hold("TOKEN_STOPPED")
    m = mandate.load()                                          # Hold при TTL/подписи/stop-поле мандата
    for k in ("jti", "sub", "scope", "iat", "exp"):
        if k not in token: raise Hold("TOKEN_MALFORMED:" + k)
    if token["sub"] != task_id: raise Hold("TOKEN_WRONG_TASK")
    if not (isinstance(token["iat"], (int, float)) and isinstance(token["exp"], (int, float))): raise Hold("TOKEN_MALFORMED:time")
    t = now()
    if t >= token["exp"] or token["iat"] > t + 60: raise Hold("TOKEN_EXPIRED_OR_FUTURE")
    if token["exp"] - token["iat"] > MAX_TTL: raise Hold("TOKEN_TTL_TOO_LONG")
    if token["exp"] > m["not_after"]: raise Hold("TOKEN_OUTLIVES_MANDATE")
    need = {need_scope} if isinstance(need_scope, str) else set(need_scope)
    if not need <= set(token["scope"]): raise Hold("TOKEN_SCOPE_INSUFFICIENT")
    if not set(token["scope"]) <= set(m.get("scope", [])): raise Hold("TOKEN_SCOPE_EXCEEDS_MANDATE")
    if token.get("act_sha") and token["act_sha"] != action_sha(action): raise Hold("TOKEN_ACTION_MISMATCH")
    rev = read_json(state_dir() / "token_revoked.json", default=[]) or []
    if token["jti"] in rev: raise Hold("TOKEN_REVOKED")
    if consume:
        with file_lock("token_ledger"):
            if token["jti"] in _used(): raise Hold("TOKEN_REPLAY")
            with (state_dir() / LEDGER).open("a", encoding="utf-8") as f:
                f.write(json.dumps({"jti": token["jti"], "sub": task_id, "ts": t}) + "\n")
    return token
