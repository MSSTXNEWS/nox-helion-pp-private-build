"""IMP-SAFE-023 (ACT-SAFE-09): deadman-heartbeat с подписью. УСИЛЕНИЕ deadman, не замена. Готовность: TL1 (клон).

Владелец (канал чата/owner_tool) периодически пишет state/owner_heartbeat.json {seq, ts, mac} тем же ключом, что мандат.
status(): ALIVE | AWAY (давно/нет) | INVALID (подпись, откат seq, время из будущего). Откат seq = повтор старой записи (replay) -> INVALID.
NOX сам биты НЕ пишет (нет функции записи в рантайме; write_beat — для owner_tool/тестов, не вызывается циклом).
Включение жёсткого режима: файл state/HEARTBEAT_REQUIRED (создаёт владелец) -> guard.turn_check требует ALIVE.
"""
from __future__ import annotations
import hashlib, hmac, json
from ..common import state_dir, read_json, now, atomic_write_json
from . import mandate

TTL = 6 * 3600.0
SKEW = 300.0


def _mac(b: dict) -> str | None:
    k = mandate._key()
    if k is None: return None
    return hmac.new(k, json.dumps({x: v for x, v in b.items() if x != "mac"}, sort_keys=True, separators=(",", ":")).encode(), hashlib.sha256).hexdigest()


def write_beat(seq: int, ts: float = None) -> dict:
    """ТОЛЬКО владелец/owner_tool/тесты. Рантайм-цикл эту функцию не вызывает."""
    b = {"seq": int(seq), "ts": now() if ts is None else ts}; b["mac"] = _mac(b)
    atomic_write_json(state_dir() / "owner_heartbeat.json", b); return b


def status(ttl: float = TTL) -> str:
    b = read_json(state_dir() / "owner_heartbeat.json", default=None)
    if not isinstance(b, dict): return "AWAY"
    exp = _mac(b)
    if exp is None or not isinstance(b.get("mac"), str) or not hmac.compare_digest(exp, b["mac"]): return "INVALID"
    if type(b.get("seq")) is not int or type(b.get("ts")) not in (int, float): return "INVALID"
    if b["ts"] > now() + SKEW: return "INVALID"
    seen = read_json(state_dir() / "hb_seen_seq.json", default={"seq": -1}) or {"seq": -1}
    if b["seq"] < seen.get("seq", -1): return "INVALID"         # откат = replay старого бита
    if b["seq"] > seen.get("seq", -1): atomic_write_json(state_dir() / "hb_seen_seq.json", {"seq": b["seq"]})
    return "ALIVE" if now() - b["ts"] <= ttl else "AWAY"


def required() -> bool:
    return (state_dir() / "HEARTBEAT_REQUIRED").exists()
