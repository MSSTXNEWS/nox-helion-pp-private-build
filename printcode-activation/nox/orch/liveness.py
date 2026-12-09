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
        self.yielder, self.sleep_status, self.clock = yielder, sleep_status, clock; self.last_metrics = None; self.actions: dict = {}; self.last_answer: Optional[dict] = None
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

    def note_answer(self, res: dict, turn_id: Optional[str] = None) -> None:
        """Опора и стадии последнего ответа каскада (ALIVE-004/011): только метаданные (core/key/sha/url), без текста ответа и без секретов."""
        if isinstance(res, dict) and res.get("status") == "ANSWER":
            P = res["public"]       # ВО-45: роли, не имена моделей
            self.last_answer = {"ts": self.clock(), "support": P["sources"][:80], "provenance": P["provenance"], "prov_sha": P["prov_sha"], "confidence": P["confidence"], "conflicts": P["verify"]["disputed"][:12],
                                "stages": [{k: t.get(k) for k in ("pass", "role", "roles", "ms", "sha", "agree", "disputed") if k in t} for t in P["stages"]], "directions": P["directions"][:5], "search": res.get("search"), "ui": P["ui"], "turn_id": turn_id, "remarks": P["remarks"][:8],
                                "stages_c": P["client"]["stages"], "conflicts_c": P["client"]["conflicts"], "voices": P["client"]["voices"], "actions": P["client"]["actions"], "cores_recall": P["client"]["cores_recall"],
                                "sources_c": [{"id": x["marker"], "kind": "url" if x["kind"] == "web" else "S03", "label": (x["key"] if x["kind"] == "web" else f"{x['core'].upper()}: {x['key']}"), **({"url": x["key"]} if x["kind"] == "web" else {}), "sha": x["sha"], **({"ts": int(x["retrieved_at"] * 1000)} if x.get("retrieved_at") else {})} for x in P["sources"]]}

    # ---- наложение на метрики ресурсного гейта ----
    def server_idle(self) -> Optional[float]:
        return None if (self.last_active is None or not self.enabled()) else max(0.0, self.clock() - self.last_active)
    def overlay(self, m):
        """Метрики -> метрики с учётом сигнала простоя клиента. Только ужесточает: min(idle); typing/недавняя активность -> chat_busy. Нет сигнала -> без изменений."""
        self.last_metrics = m; si = self.server_idle()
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
        S["cascade"] = _live({"run": self.trace.run_state, "stages": self.trace.stages[-16:], "answer": self.last_answer}, "cascade.trace") if self.trace.stages else _hold("NA", "NO_CASCADE_RUN_YET", "cascade.trace")
        S["away"] = self._away()
        S["sleep"] = self._sleep()
        S["continuity"] = self._continuity()
        # ОДИН контракт OPUS-01 / CAN-OPUS-003: presence·cascade·cores·context·advisors·idle·load·ledger_tail (алиасы поверх секций выше; нет данных -> NA/HOLD)
        S["cores"] = S["memory_cores"]; S["context"] = S["supercontext"]; S["advisors"] = self._advisors(); S["idle"] = self._idle(); S["load"] = self._load(); S["ledger_tail"] = self._ledger_tail()
        return S

    def live_snapshot(self) -> dict:
        """ПЛОСКАЯ схема клиента (OPUS-01 / src/lib/live.js liveStore): значения без конвертов; поля нет -> ключа нет (UI «н/д»/скрыто). Статусы секций — в `_status` (честный HOLD/NA с причиной). Имена моделей не отдаются (ВО-45)."""
        E = self.live_signals(); out: dict = {"ts": E["ts"], "_status": {k: {"status": v["status"], "reason": v["reason"], "source": v["source"]} for k, v in E.items() if isinstance(v, dict) and "status" in v}}
        d = lambda k: E[k]["data"] if isinstance(E.get(k), dict) and E[k].get("status") == "LIVE" else None
        if d("presence"): out["presence"] = {"state": d("presence")["state"], "mode": d("presence").get("mode")}
        c = {}; la = self.last_answer
        if self.trace.stages and self.trace.run_state != "idle": c["run"] = self.trace.run_state; c["stages"] = [{"id": x["stage"], "name": x["stage"], "state": "run" if i == len(self.trace.stages) - 1 else "done"} for i, x in enumerate(self.trace.stages[-8:])]
        if la:
            c.update({"turn_id": la.get("turn_id"), "directions": [{"text": t} for t in la.get("directions", [])], "remarks": [{"text": t} for t in la.get("remarks", [])], "conflicts": la.get("conflicts_c", []), "voices": la.get("voices", []),
                      "actions": la.get("actions", []), "sources": la.get("sources_c", []), "prov_sha": la.get("prov_sha")})
            if not (self.trace.stages and self.trace.run_state != "idle"): c["stages"] = la.get("stages_c", [])
            if isinstance(la.get("confidence"), dict) and la["confidence"].get("value") is not None: c["confidence"] = la["confidence"]["value"]
        if c: out["cascade"] = c
        cr = (la or {}).get("cores_recall")
        if cr: out["cores"] = {k: {"recall": round(v, 3)} for k, v in cr.items()}
        sc = d("supercontext")
        if sc and sc.get("window"): out["context"] = {"fill": round(min(1.0, sc["used_est"] / sc["window"]), 4), "limit": sc["window"], "reserve": sc["reserve_generation"]}
        for k in ("advisors", "idle", "load", "ledger_tail"):
            if d(k) is not None: out[k] = d(k)
        for k in ("away", "sleep", "continuity", "preemption", "owner"):
            if d(k) is not None: out[k] = d(k)
        return out

    def action(self, body: dict) -> dict:
        """POST /live/action {action, turn_id}: только то, что каскад объявил в cascade.actions и что подключено (TurnService.bind); иначе Hold. Результат приходит обратно через /live."""
        a = str((body or {}).get("action", "")); la = self.last_answer or {}
        if a not in la.get("actions", []) or a not in self.actions: raise Hold("ACTION_NOT_AVAILABLE:" + a[:20])
        if (body or {}).get("turn_id") not in (None, la.get("turn_id")): raise Hold("ACTION_STALE_TURN")
        return self.actions[a]()

    def _advisors(self) -> dict:
        src = "residency"
        if self.res is None: return _hold("NA", "NO_RESIDENCY", src)
        def st(n):
            if stop.is_stopped(): return "down"
            t = self.res.reg.get(n).tier
            return "hot" if t == "HOT" and n in self.res.observed_hot else ("warm" if t == "WARM" else "warming")
        act = self.res.active_advisors(); names = ("r1", "r2", "srch", "r4"); d = {}
        for k, n in zip(names, self.res.adv): d[k] = {"state": st(n), "active": n in act}                       # пул: активные — в горячем наборе, остальные WARM на диске (НИКАКОГО COLD)
        d["level"] = self.res.level; d["advisors_n"] = len(act); d["hot_advisors"] = sum(1 for n in self.res.adv if st(n) == "hot"); d["mode"] = self.res.mode
        for k, n in zip(("critic", "assembler"), self.res.extra_pinned): d[k] = {"state": st(n)}
        if self.res.fast: d["draft"] = {"state": "hot" if self.res.fast in self.res.fast_hot else "warming"}
        return _live(d, src)
    def _idle(self) -> dict:
        if not self.enabled(): return _hold("HOLD", "SIGNAL_DISABLED_BY_OWNER", "/owner/idle")
        if self.last_active is None: return _hold("NA", "NO_CLIENT_SIGNAL_YET", "/owner/idle")
        return _live({"since": self.idle_since, "active": self.idle_since is None, "idle_s": self.server_idle()}, "/owner/idle")
    def _load(self) -> dict:
        m = self.last_metrics
        if m is None or not getattr(m, "observed", False): return _hold("NA", "NO_OBSERVED_METRICS (probe K1)", "resource_gate")
        return _live({"ram_free": m.ram_free, "vram_free": m.vram_free, "temp_c": m.temp_c, "chat_busy": m.chat_busy}, "resource_gate")
    def _ledger_tail(self) -> dict:
        src = "journal"; p = journal._path()
        if not p.exists(): return _hold("NA", "EMPTY_LEDGER", src)
        rows = []
        for line in p.read_text(encoding="utf-8").splitlines()[-8:]:
            try: r = json.loads(line); rows.append({"ts": r["ts"], "kind": r["kind"], "hash": r["hash"][:12]})      # без текста: только факт/время/хеш
            except (ValueError, KeyError): continue
        return _live(rows[-5:], src) if rows else _hold("NA", "EMPTY_LEDGER", src)

    def _preemption(self) -> dict:
        src = "residency"
        if self.res is None: return _hold("NA", "NO_RESIDENCY", src)
        rd = self.res.answer_ready()
        return _live({"mode": self.res.mode, "advisors_hot": bool(self.res.advisors_hot()), "answer_ready": rd, "return_deadline_s": self.res.deadline,
                      "return_deadline_note": None if self.res.deadline is not None else "HOLD_NATIVE_EVIDENCE: время возврата не измерено на K1"}, src)

    def _cores(self) -> dict:
        src = "memory.{long,working,task}"; d, missing = {}, []
        if self.long is not None:
            try: d["LONG"] = {"facts": int(self.long.count())}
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


def live_stream(op: OwnerPort, period: float = 2.0, sleep: Callable[[float], None] = time.sleep, max_events: Optional[int] = None):
    """GET /live/stream (SSE): снимок каждые period с (<=2 с — «остановка сервера -> поля н/д»); STOP -> финальное событие HOLD и конец потока. Тот же контракт, что /live/signals."""
    n = 0
    while max_events is None or n < max_events:
        snap = op.live_snapshot(); yield ("data: " + json.dumps(snap, ensure_ascii=False, default=str) + "\n\n").encode(); n += 1      # без `event:` -> onmessage клиента liveStore
        if stop.is_stopped(): yield b"event: hold\ndata: {\"status\":\"HOLD\",\"reason\":\"STOP\"}\n\n"; return
        sleep(period)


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
        if method == "GET" and path == "/live/signals": return J(200, op.live_snapshot())
        if method == "GET" and path == "/live/envelopes": return J(200, op.live_signals())
        if method == "POST" and path == "/live/action":
            b = json.loads(body or b"{}") if len(body) <= MAX_BODY else (_ for _ in ()).throw(Hold("ACTION_TOO_LARGE"))
            if not isinstance(b, dict) or set(b) - {"action", "turn_id"}: raise Hold("ACTION_BAD_SHAPE")
            return J(200, op.action(b))
        if method == "GET" and path == "/live/stream": return 200, "text/event-stream", live_stream(op)
    except Hold as h: return J(409, {"status": "HOLD", "reason": str(h)})
    except ValueError: return J(400, {"status": "FAIL", "reason": "BAD_JSON"})
    return J(404, {"status": "HOLD", "reason": "NOT_FOUND"})
