"""ОБЩИЙ ХАБ-ШИНА СООБЩЕНИЙ РОЯ AUTO (паттерн Anthropic «async multi-agent orchestration»: фиксированная команда + динамически порождаемые async-субагенты через общий хаб; CAN-OPUS/CONS; решение координатора §6).
Один Hub на процесс контура: темы (topic), публикация/подписка, монотонные seq, реплей с seq (поздний подписчик не теряет историю), ограниченные очереди (drop-oldest со счётчиком), приоритет темы "owner" (возврат владельца -> yield всем).
Предохранители НЕ ослаблены: publish/spawn требуют EXEC_ENABLED_BY_OWNER (refonly) и guard.turn_check (STOP/мандат); STOP закрывает хаб (fail-closed); порождение ограничено min(STEP_CAP владельца, 15) и общим числом живых агентов;
тело сообщения <=4 КБ, секреты не принимаются (secrets_guard); каждое сообщение kind in {task,result,note,yield,stop} пишет компактную запись в журнал (kind HUB: topic/sender/seq/sha — без тела). Потоки, не процессы; сеть/диск не трогает.
Субагент = функция fn(hub, ctx) в потоке; сам не может превысить потолок, не может снять STOP. Фикс-команда регистрируется register(name); спаун — spawn(name, fn)."""
from __future__ import annotations
import threading, time, itertools, queue, json
from typing import Callable, Optional
from ..common import Hold, sha256_text
from ..safety import guard, journal, refonly, secrets_guard, stop

KINDS = ("task", "result", "note", "yield", "stop"); MAX_BODY = 4096; MAX_AGENTS = 15; HISTORY = 500; QUEUE = 200


class Hub:
    def __init__(self, step_cap_fn: Optional[Callable[[], int]] = None, clock: Callable[[], float] = time.time):
        from .loop import owner_step_cap
        self.cap_fn = step_cap_fn or owner_step_cap; self.clock = clock; self._seq = itertools.count(1); self._lock = threading.RLock()
        self.history: list = []; self.subs: dict = {}; self.team: set = set(); self.threads: dict = {}; self.dropped = 0; self.closed = False

    def _gate(self, what: str) -> None:
        refonly.require_exec_permission("hub." + what)
        if stop.is_stopped(): self.close("STOP"); raise Hold("HUB_STOPPED")
        d = guard.turn_check()
        if not d.allow: raise Hold("HUB_GUARD:" + str(d.reason))
        if self.closed: raise Hold("HUB_CLOSED")

    def close(self, why: str = "") -> None:
        with self._lock:
            if self.closed: return
            self.closed = True
        for q in list(self.subs.values()): q["q"].put({"seq": 0, "kind": "stop", "topic": "*", "sender": "hub", "body": why})

    def register(self, name: str) -> None:
        """Фиксированная команда (напр. консилиум: r1,r2,srch,r4,critic,assembler; лид роя)."""
        self._gate("register"); self.team.add(name)

    def subscribe(self, name: str, topics, since_seq: int = 0) -> "queue.Queue":
        with self._lock:
            q = queue.Queue(QUEUE); self.subs[name] = {"q": q, "topics": set(topics)}
            for m in self.history:
                if m["seq"] > since_seq and (m["topic"] in self.subs[name]["topics"] or m["topic"] == "owner"): self._put(q, m)
        return q

    def _put(self, q, m) -> None:
        try: q.put_nowait(m)
        except queue.Full:
            try: q.get_nowait(); self.dropped += 1; q.put_nowait(m)
            except queue.Empty: pass

    def publish(self, topic: str, sender: str, kind: str, body="", reply_to: Optional[int] = None) -> dict:
        self._gate("publish")
        if kind not in KINDS: raise Hold("HUB_BAD_KIND")
        txt = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False, default=str)
        if len(txt.encode()) > MAX_BODY: raise Hold("HUB_BODY_TOO_LARGE")
        secrets_guard.assert_clean(txt, "hub.publish")
        if sender not in self.team and sender not in self.threads and sender != "owner": raise Hold("HUB_UNKNOWN_SENDER")
        m = {"seq": next(self._seq), "ts": self.clock(), "topic": topic, "sender": sender, "kind": kind, "body": txt, "reply_to": reply_to}
        with self._lock:
            self.history.append(m); del self.history[:-HISTORY]
            for s in self.subs.values():
                if topic in s["topics"] or topic == "owner" or kind in ("stop", "yield"): self._put(s["q"], m)
        journal.append("HUB", "hub", kind, topic=topic[:40], sender=sender[:40], seq=m["seq"], sha=sha256_text(txt)[:12])
        return m

    def yield_all(self, why: str = "owner_returned") -> dict:
        """Возврат владельца: приоритетное 'yield' всем (воркеры сворачиваются; swarm_pause делает residency)."""
        return self.publish("owner", "owner", "yield", why)

    def capacity(self) -> int: return max(0, min(int(self.cap_fn()), MAX_AGENTS))
    def alive(self) -> list: return [n for n, t in self.threads.items() if t.is_alive()]

    def spawn(self, name: str, fn: Callable[["Hub", dict], object], ctx: Optional[dict] = None) -> str:
        """Динамический async-субагент: только в пределах STEP_CAP владельца и общего числа живых; результат — сообщением kind=result в тему name."""
        self._gate("spawn")
        if name in self.threads and self.threads[name].is_alive(): raise Hold("HUB_AGENT_EXISTS")
        if len(self.alive()) >= self.capacity(): raise Hold("HUB_SPAWN_OVER_STEP_CAP")
        def run():
            try:
                out = fn(self, dict(ctx or {}, name=name)); self.publish("results", name, "result", out if out is not None else "")
            except Hold as h: self._safe("results", name, "note", "HOLD:" + str(h)[:200])
            except BaseException as e: self._safe("results", name, "note", "ERROR:" + type(e).__name__)
        t = threading.Thread(target=run, name="nox-hub-" + name, daemon=True); self.threads[name] = t; t.start(); return name

    def _safe(self, *a) -> None:
        try: self.publish(*a)
        except Hold: pass

    def join(self, timeout: float = 30.0) -> None:
        for t in list(self.threads.values()): t.join(timeout)
