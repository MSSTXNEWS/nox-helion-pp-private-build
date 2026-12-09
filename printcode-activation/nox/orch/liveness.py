"""OwnerPort + сигналы «живости» (CAN-ALIVE-001..012, CAN-LINK-15..22; веб-ТЗ AUD2-P14/L01/L02/L03/L04/L05/L06/L07/L11). Готовность: TL1 (клон; живой канал/данные — K1).
Принципы: (1) РЕАЛЬНЫЕ сигналы или честный HOLD/«н/д» — ничего не рисуем и не имитируем (PRIN-007); (2) сигнал простоя НЕ несёт содержимого ввода (только kind/device/ts/visible; любое иное поле = Hold),
не даёт прав, не ослабляет защиты, владелец может его выключить; (3) сигнал только УЖЕСТОЧАЕТ допуск рою: effective_idle = min(серверный, клиентский); возврат владельца -> hint_activity()+yield немедленно;
(4) без сигнала поведение прежнее (CAN-ALIVE-001 Done). Модуль чистый: HTTP-обвязка — council.server (127.0.0.1), исполнение преемпции — models.residency (под EXEC_ENABLED_BY_OWNER).
"""
from __future__ import annotations
import hashlib, json, time
from dataclasses import replace
from typing import Callable, Optional
from ..common import Hold, state_dir, now, read_json, atomic_write_json
from ..safety import journal, stop
from . import context_budget

IDLE_THRESHOLD_S = 60.0            # правило владельца (совпадает с residency.IDLE_ENTER_SWARM)
YIELD_DEADLINE_S = 1.0             # CAN-ALIVE-002: yield <= 1 с (измеряется на K1; здесь — контракт)
ALLOWED_KEYS = frozenset({"kind", "device", "ts", "visible"})
KINDS = ("idle", "active", "typing")
MAX_BODY = 512
AWAY_MIN_S = 60.0                  # «пока вас не было» — только после реального простоя
_NOISE = {"OWNER_SIGNAL"}
STAGES_MAX = 64


def _hold(status: str, reason: str, source: str) -> dict:
    return {"status": status, "reason": reason, "source": source, "data": None}


def _live(data, source: str) -> dict:
    return {"status": "LIVE", "reason": "", "source": source, "data": data}


class StageTrace:
    """Серверный трейс стадий каскада (CAN-ALIVE-006): данные берутся из реальных событий; кольцо <= 64. Оборачивает итератор событий, ничего не меняя."""
    def __init__(self, clock: Callable[[], float] = now):
        self.clock, self.stages, self.run_state, self.run_ts = clock, [], "idle", None
    def wrap(self, events):
        for e in events:
            self.record(e); yield e
    def record(self, e: dict) -> None:
        t = e.get("type") or e.get("t") or ""; ts = self.clock()
        if t == "STATE_SNAPSHOT": self._add(str((e.get("snapshot") or {}).get("stage", "state")), ts)
        elif t == "RUN_STARTED": self.stages.clear(); self.run_state, self.run_ts = "think", ts; self._add("run", ts)
        elif t == "TEXT_MESSAGE_START": self.run_state = "speak"; self._add("answer", ts)
        elif t in ("RUN_FINISHED", "RUN_ERROR"): self.run_state = "idle"; self._add("done" if t == "RUN_FINISHED" else "error", ts)
        elif t.startswith("STEP_") or t == "CUSTOM": self._add(str(e.get("stepName") or e.get("name") or t), ts)
    def _add(self, name: str, ts: float) -> None:
        self.stages.append({"stage": name[:40], "ts": ts}); del self.stages[:-STAGES_MAX]


class OwnerPort:
    def __init__(self, residency=None, long=None, working=None, task=None, awareness=None, trace: Optional[StageTrace] = None, window: Optional[int] = None,
                 yielder: Optional[Callable[[], None]] = None, sleep_status: Optional[Callable[[], dict]] = None, clock: Callable[[], float] = now):
        self.res, self.long, self.working, self.task, self.aw, self.trace, self.window = residency, long, working, task, awareness, trace or StageTrace(clock), window
        self.yielder, self.sleep_status, self.clock = yielder, sleep_status, clock
        self.last_active: Optional[float] = None; self.idle_since: Optional[float] = None; self.devices: dict = {}; self._away_from: Optional[float] = None; self._rep: tuple = (0.0, None)

    # ---- включатель владельца (CAN-ALIVE-001/012) ----
    def enabled(self) -> bool: return not (state_dir() / "idle_signal_off").exists()
    def set_enabled(self, on: bool) -> dict:
        p = state_dir() / "idle_signal_off"
        if on: p.unlink(missing_ok=True)
        else: atomic_write_json(p, {"ts": self.clock(), "by": "owner"})
        journal.append("OWNER_SIGNAL", "ownerport", "enabled" if on else "disabled_by_owner"); return {"enabled": self.enabled()}

    # ---- приём сигнала ----
    def signal(self, body) -> dict:
        if isinstance(body, (bytes, str)):
            if len(body) > MAX_BODY: raise Hold("OWNER_SIGNAL_TOO_LARGE")
            try: body = json.loads(body or b"{}")
            except ValueError: raise Hold("OWNER_SIGNAL_BAD_JSON")
        if not isinstance(body, dict): raise Hold("OWNER_SIGNAL_BAD_SHAPE")
        extra = sorted(set(body) - ALLOWED_KEYS)
        if extra: raise Hold("OWNER_SIGNAL_PAYLOAD_FORBIDDEN:" + ",".join(extra[:5]))        # содержимое ввода не принимаем (CAN-ALIVE-012)
        kind = body.get("kind")
        if kind not in KINDS: raise Hold("OWNER_SIGNAL_BAD_KIND")
        if not self.enabled(): raise Hold("OWNER_SIGNAL_DISABLED_BY_OWNER")
        dev = hashlib.sha256(str(body.get("device", "")).encode()).hexdigest()[:8]; t = self.clock()
        ts = body.get("ts"); ts = float(ts) / 1000.0 if isinstance(ts, (int, float)) and ts > 1e11 else (float(ts) if isinstance(ts, (int, float)) else t)
        ts = min(max(ts, t - 3600.0), t)                                                       # ts клиента не из будущего и не старше часа
        t0 = time.perf_counter(); out = {"kind": kind, "device": dev, "ts": t}
        if kind == "idle":
            self.idle_since = min(ts, t); self.devices[dev] = {"state": "idle", "ts": t}
            if self.last_active is None: self.last_active = self.idle_since
            self._away_from = None
        else:
            if self.idle_since is not None and self.last_active is not None and t - self.last_active >= AWAY_MIN_S: self._away_from = self.last_active
            self.last_active, self.idle_since = t, None; self.devices[dev] = {"state": kind, "ts": t}
            if self.res is not None: self.res.hint_activity()                                  # упреждающий возврат: следующий plan_step -> RETURNING (рой уступает первым)
            if self.yielder is not None:
                try: self.yielder()
                except Exception as e: out["yield_error"] = type(e).__name__
            out.update(yield_requested=True, deadline_s=YIELD_DEADLINE_S)
        out["handled_ms"] = round((time.perf_counter() - t0) * 1000, 3)                       # замер обработки; реальный yield роя измеряет K1
        journal.append("OWNER_SIGNAL", "ownerport", kind, device=dev)                         # минимальный набор полей, без payload
        return out

    # ---- наложение на метрики ресурсного гейта ----
    def server_idle(self) -> Optional[float]:
        return None if (self.last_active is None or not self.enabled()) else max(0.0, self.clock() - self.last_active)
    def overlay(self, m):
        """Метрики -> метрики с учётом сигнала простоя клиента. Только ужесточает: min(idle); typing/недавняя активность -> chat_busy. Нет сигнала -> без изменений."""
        si = self.server_idle()
        if si is None: return m
        return replace(m, idle_seconds=int(min(m.idle_seconds, si)), chat_busy=bool(m.chat_busy or si < 1.0))

    # ---- присутствие (CAN-ALIVE-003) ----
    def presence(self) -> dict:
        src = "/presence/state"
        if stop.is_stopped(): return _hold("HOLD", "STOP", src)
        if self.res is None and not self.trace.stages and self.trace.run_state == "idle": return _hold("NA", "NO_SOURCE", src)
        mode = getattr(self.res, "mode", None)
        if self.trace.run_state == "speak": s = "speak"
        elif self.trace.run_state == "think": s = "think"
        elif mode == "SWARM": s = "dream"                                                      # самодописание (сон): реальный режим residency, не анимация
        elif mode in ("DIALOG", "RETURNING"): s = "listen"
        else: return _hold("NA", "UNKNOWN_MODE", src)
        return _live({"state": s, "mode": mode}, src)

    # ---- единый пакет сигналов (CAN-ALIVE-004..010) ----
    def live_signals(self) -> dict:
        t = self.clock(); S = {"ts": t, "honesty": "только реальные сигналы; нет данных = HOLD/NA, не имитация"}
        S["presence"] = self.presence()
        S["owner"] = _live({"enabled": self.enabled(), "idle_s": self.server_idle(), "devices": len(self.devices), "idle_threshold_s": IDLE_THRESHOLD_S}, "/owner/idle") if self.enabled() \
            else _hold("HOLD", "SIGNAL_DISABLED_BY_OWNER", "/owner/idle")
        S["preemption"] = self._preemption()
        S["memory_cores"] = self._cores()
        S["supercontext"] = self._supercontext()
        S["cascade"] = _live({"run": self.trace.run_state, "stages": self.trace.stages[-16:]}, "cascade.trace") if self.trace.stages else _hold("NA", "NO_CASCADE_RUN_YET", "cascade.trace")
        S["away"] = self._away()
        S["sleep"] = self._sleep()
        S["continuity"] = self._continuity()
        return S

    def _preemption(self) -> dict:
        src = "residency"
        if self.res is None: return _hold("NA", "NO_RESIDENCY", src)
        rd = self.res.answer_ready()
        return _live({"mode": self.res.mode, "advisors_hot": bool(self.res.advisors_hot()), "answer_ready": rd, "return_deadline_s": self.res.deadline,
                      "return_deadline_note": None if self.res.deadline is not None else "HOLD_NATIVE_EVIDENCE: время возврата не измерено на K1"}, src)

    def _cores(self) -> dict:
        src = "memory.{long,working,task}"; d, missing = {}, []
        if self.long is not None:
            try: d["LONG"] = {"facts": int(self.long.db.execute("SELECT COUNT(*) FROM facts").fetchone()[0])}
            except Exception as e: missing.append("LONG:" + type(e).__name__)
        else: missing.append("LONG")
        if self.working is not None: d["WORKING"] = {"items": len(getattr(self.working, "_d", {}))}
        else: missing.append("WORKING")
        if self.task is not None: d["TASK"] = {"items": len(getattr(self.task, "items", []))}
        else: missing.append("TASK")
        if not d: return _hold("NA", "NO_CORES_ATTACHED", src)
        r = _live(d, src); r["missing"] = missing
        r["note"] = "3 отдельных хранилища; «единая S03» (MECH-121) не реализована — HOLD (сверка с Диском)"; return r

    def _supercontext(self) -> dict:
        src = "context_budget"
        if not self.window: return _hold("HOLD", "CONTEXT_WINDOW_UNKNOWN", src)
        used = 0
        if self.working is not None: used += sum(context_budget.estimate_tokens(e["value"]) for e in getattr(self.working, "_d", {}).values())
        reserve = self.window // 2                                                             # половина окна — генерации/органам (CAN-TASK-187, как в step0cascade)
        return _live({"window": self.window, "used_est": used, "reserve_generation": reserve, "free_est": max(0, self.window - used - reserve),
                      "context_holder_1m": "HOLD: MECH-027 не реализован"}, src)

    def _away(self) -> dict:
        src = "journal"
        if self._away_from is None or self.idle_since is not None: return _hold("NA", "NO_COMPLETED_AWAY", src)
        if self._rep[1] is None or self.clock() - self._rep[0] > 30:
            from . import nightly
            self._rep = (self.clock(), nightly.morning_report(self._away_from))
        ev = {k: v for k, v in self._rep[1]["events"].items() if k not in _NOISE}
        if not ev: return _hold("NA", "NO_EVENTS_WHILE_AWAY", src)                               # нет событий — молчание (CAN-ALIVE-008)
        return _live({"since": self._away_from, "events": ev, "proposals_waiting_owner": self._rep[1]["proposals_waiting_owner"], "anomalies": self._rep[1]["anomalies"][:5]}, src)

    def _sleep(self) -> dict:
        src = "/memory/sleep"
        if self.sleep_status is None: return _hold("HOLD", "NO_CONSOLIDATION_SOURCE (M0-M7 не подключены)", src)
        try: s = self.sleep_status()
        except Exception as e: return _hold("HOLD", "SLEEP_STATUS_ERROR:" + type(e).__name__, src)
        return _live(s, src) if s else _hold("NA", "EMPTY", src)

    def _continuity(self) -> dict:
        src = "state/continuity.json"; d = read_json(state_dir() / "continuity.json", default=None)
        if not isinstance(d, dict) or not d: return _hold("HOLD", "NO_CONTINUITY_FILE (MECH-MEM-CONT)", src)
        return _live({k: d[k] for k in ("goal", "unfinished", "ts", "device") if k in d}, src)


def route(op: OwnerPort, method: str, path: str, body: bytes = b""):
    """Чистый маршрутизатор для council.server: (code, ctype, [bytes]). Всегда JSON; Hold -> 409 с причиной (не 500, не молчаливый успех)."""
    J = lambda c, o: (c, "application/json", [json.dumps(o, ensure_ascii=False).encode()])
    try:
        if method == "POST" and path in ("/owner/idle", "/owner/active", "/owner/typing"):
            b = json.loads(body or b"{}") if len(body) <= MAX_BODY else (_ for _ in ()).throw(Hold("OWNER_SIGNAL_TOO_LARGE"))
            if not isinstance(b, dict): raise Hold("OWNER_SIGNAL_BAD_SHAPE")
            b["kind"] = path.rsplit("/", 1)[1]; return J(200, op.signal(b))
        if method == "POST" and path == "/owner/signal":
            b = json.loads(body or b"{}") if len(body) <= MAX_BODY else {}
            if not isinstance(b, dict) or set(b) - {"enabled"} or not isinstance(b.get("enabled"), bool): raise Hold("OWNER_SIGNAL_CONFIG_BAD")
            return J(200, op.set_enabled(b["enabled"]))
        if method == "GET" and path == "/presence/state": return J(200, op.presence())
        if method == "GET" and path == "/live/signals": return J(200, op.live_signals())
    except Hold as h: return J(409, {"status": "HOLD", "reason": str(h)})
    except ValueError: return J(400, {"status": "FAIL", "reason": "BAD_JSON"})
    return J(404, {"status": "HOLD", "reason": "NOT_FOUND"})
