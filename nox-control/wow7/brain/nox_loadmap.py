"""Process-local view of ten logical work streams; child stages share the turn's admission."""
import asyncio
import threading
import time
import weakref
from contextlib import asynccontextmanager
from contextvars import ContextVar

LANES = {"answer": "Ответ и синтез", "tasks": "Задачи и действия", "vision": "OCR и восприятие",
         "health": "Телеметрия и STOP", "memory": "Память и контекст", "search": "Поиск источников",
         "transfer": "Перенос весов", "council": "Советники", "verify": "Независимая проверка",
         "upkeep": "Очистка и восстановление"}


class LoadMap:
    def __init__(self, capacity=10):
        self.capacity = capacity
        self._lock = threading.Lock()
        self._loop_gates = weakref.WeakKeyDictionary()
        self._parent = ContextVar("nox_admitted_turn", default=None)
        self._lanes = {lane: {"active": 0, "waiting": 0, "done": 0, "failed": 0,
                              "cancelled": 0, "last_ms": None} for lane in LANES}

    @asynccontextmanager
    async def activity(self, lane, owner):
        if lane not in LANES:
            raise ValueError("unknown NOX work stream")
        # Nested stages of one admitted turn share a permit. No circular wait
        # when all ten turns ask for a council or a verification at once.
        parent = self._parent.get()
        gate = None
        acquired = False
        entered = False
        key = None
        started = time.monotonic()
        with self._lock:
            row = self._lanes[lane]
            row["waiting"] += 1
        try:
            if lane != "health" and (parent is None or not parent["live"]):
                loop = asyncio.get_running_loop()
                with self._lock:
                    gate = self._loop_gates.setdefault(loop, asyncio.Semaphore(self.capacity))
                await gate.acquire()
                acquired = True
                parent = {"live": True}
                key = self._parent.set(parent)
            with self._lock:
                row["waiting"] -= 1
                row["active"] += 1
            entered = True
            started = time.monotonic()
            yield
        except asyncio.CancelledError:
            with self._lock:
                row["cancelled"] += 1
            raise
        except BaseException:
            with self._lock:
                row["failed"] += 1
            raise
        else:
            with self._lock:
                row["done"] += 1
        finally:
            with self._lock:
                if entered:
                    row["active"] -= 1
                    row["last_ms"] = round(1000 * (time.monotonic() - started), 2)
                else:
                    row["waiting"] -= 1
            if key is not None:
                parent["live"] = False
                self._parent.reset(key)
            if acquired:
                gate.release()

    def snapshot(self):
        with self._lock:
            rows = [dict(id=key, name=LANES[key], **value) for key, value in self._lanes.items()]
        for row in rows:
            row["state"] = "active" if row["active"] else "waiting" if row["waiting"] else "idle"
            row["wait_reason"] = "turn_limit" if row["waiting"] else None
        return {"scope": "current_chat_process", "turn_capacity": self.capacity, "lanes": rows,
                "sampled_at_unix": time.time()}


LOADMAP = LoadMap()
