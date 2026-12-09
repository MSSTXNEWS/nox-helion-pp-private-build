"""IMP-ORCH-030/032/033/034/044 + IMP-SERV-011: автомат задачи, карантин poison-pill, backoff с jitter, circuit breaker, дедуп пакетов, стабильный префикс промпта. TL1 (клон)."""
from __future__ import annotations
import hashlib, json, random, re, time
from typing import Callable, Optional
from ..common import Hold

# --- ORCH-033 ---
def backoff(attempt: int, base: float = 1.0, cap: float = 60.0, rng: Optional[random.Random] = None) -> float:
    """Full jitter: U(0, min(cap, base*2^attempt)). Монотонная верхняя граница, нет синхронных штормов ретраев."""
    if attempt < 0: raise ValueError("attempt>=0")
    return (rng or random).uniform(0, min(cap, base * (2 ** attempt)))

# --- ORCH-034 ---
class CircuitBreaker:
    def __init__(self, threshold: int = 3, reset_after: float = 30.0, clock: Callable[[], float] = time.monotonic):
        self.threshold, self.reset_after, self.clock = threshold, reset_after, clock; self.fails, self.opened_at, self.state = 0, None, "CLOSED"
    def allow(self) -> bool:
        if self.state == "OPEN":
            if self.clock() - self.opened_at >= self.reset_after: self.state = "HALF_OPEN"; return True
            return False
        return True
    def record(self, ok: bool) -> None:
        if ok: self.fails, self.state, self.opened_at = 0, "CLOSED", None; return
        self.fails += 1
        if self.state == "HALF_OPEN" or self.fails >= self.threshold: self.state, self.opened_at = "OPEN", self.clock()
    def call(self, fn: Callable):
        if not self.allow(): raise Hold("CIRCUIT_OPEN")
        try: r = fn()
        except Exception: self.record(False); raise
        self.record(True); return r

# --- ORCH-030: DONE только после VERIFIED; из DONE выхода нет ---
TRANSITIONS = {"OPEN": {"CLAIMED"}, "CLAIMED": {"BUILT", "HOLD", "OPEN", "PARKED"}, "BUILT": {"VERIFIED", "HOLD", "PROPOSED"},
               "VERIFIED": {"DONE", "PROPOSED", "HOLD"}, "HOLD": {"OPEN", "PARKED"}, "PROPOSED": {"DONE", "OPEN", "PARKED"}, "PARKED": {"OPEN"}, "DONE": set()}

class TaskStateMachine:
    def __init__(self, state: str = "OPEN"):
        if state not in TRANSITIONS: raise Hold("UNKNOWN_STATE")
        self.state = state; self.history = [state]
    def to(self, new: str) -> None:
        if new not in TRANSITIONS.get(self.state, set()): raise Hold(f"TASK_TRANSITION_DENIED:{self.state}->{new}")
        self.state = new; self.history.append(new)

# --- ORCH-032 ---
def error_signature(exc_type: str, msg: str) -> str:
    return hashlib.sha256((exc_type + "|" + re.sub(r"\d+|0x[0-9a-f]+", "#", msg.lower())[:200]).encode()).hexdigest()[:16]

class PoisonQuarantine:
    """Один и тот же сигнатурный сбой N раз подряд на одной задаче -> карантин (в отчёт владельцу), а не вечные ретраи."""
    def __init__(self, limit: int = 3): self.limit, self.n, self.q = limit, {}, set()
    def failed(self, task_id: str, exc_type: str, msg: str) -> bool:
        k = (task_id, error_signature(exc_type, msg)); self.n[k] = self.n.get(k, 0) + 1
        if self.n[k] >= self.limit: self.q.add(task_id)
        return task_id in self.q
    def is_quarantined(self, task_id: str) -> bool: return task_id in self.q

# --- ORCH-044 ---
def package_hash(card: dict) -> str:
    keep = {k: card.get(k) for k in ("spec", "target_path", "acceptance", "row_sha")}
    return hashlib.sha256(json.dumps(keep, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

class Dedup:
    def __init__(self): self.seen: dict = {}
    def check(self, task_id: str, card: dict) -> Optional[str]:
        """Возвращает ID ранее принятой задачи с тем же пакетом (дубль) или None."""
        h = package_hash(card)
        if h in self.seen and self.seen[h] != task_id: return self.seen[h]
        self.seen.setdefault(h, task_id); return None

# --- SERV-011: стабильный префикс -> prefix-cache попадает ---
def build_prompt(stable_prefix: str, variable: str) -> tuple:
    """(prompt, prefix_sha). Всё меняющееся (время, ID оборота, вывод инструментов) — только ПОСЛЕ префикса; в префиксе запрещены метки времени/uuid."""
    if re.search(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-", stable_prefix): raise Hold("PREFIX_NOT_STABLE")
    return stable_prefix + "\n\n" + variable, hashlib.sha256(stable_prefix.encode()).hexdigest()
