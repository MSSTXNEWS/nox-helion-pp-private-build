"""Серверная проводка клиент-видимого разума чата (reference-only; TL1 клон, живые модели — K1): POST /api/draft (призрачная подсказка, Tab-accept), POST /api/turn (NDJSON кадры meta/level/wave/delta/done|error с advisors).
Контракт клиента (src/components/nox-chat.js): draft -> {suggestion} (начинается с введённого текста); turn: meta{turn_id,mode,advisors[]}, level{level}, delta{text}, done{status,advisors,provenance}, error{error}.
Всё из ТЕХ ЖЕ источников, что /live (OPUS-01): StageTrace/OwnerPort, residency (5 ролей HOT_PINNED), провенанс формируется ОДИН раз в respond() (prov_sha) и в кадре done, и в /live cascade.answer, и в S03.
DRAFT: лёгкая быстрая модель из ГОРЯЧЕГО пула (имя назначает владелец; не HOT/не наблюдаема = HOLD, без подъёма весов); не мешает ответу (каскад занят = HOLD); секреты/короткий ввод/слэш-команды отсекаются; нет модели/данных = HOLD, не фейк;
подсказка — только продолжение текста владельца, ≤200 симв., без исполнения; всегда с провенансом (модель, tier, ms, sha, опора из памяти). Вызов модели под guard.turn_check (STOP/мандат)."""
from __future__ import annotations
import json, queue, threading, time, uuid
from collections import OrderedDict
from typing import Callable, Optional
from ..common import Hold, sha256_text
from ..safety import guard, secrets_guard
from . import answer_cascade as AC, complexity
from .step0cascade import Sources, _gather

MIN_DRAFT, MAX_DRAFT_IN, MAX_SUGGEST = 8, 2000, 200


class DraftService:
    def __init__(self, residency, call: Optional[Callable[[str, str], str]], fast_model: Optional[str], src: Sources, port=None, budget_ms: float = 1500.0, clock=time.monotonic):
        self.res, self.call, self.fast, self.src, self.port, self.budget, self.clock = residency, call, fast_model, src, port, budget_ms, clock; self._cache: "OrderedDict[str, dict]" = OrderedDict()
    def _hold(self, why: str) -> dict: return {"status": "HOLD", "reason": why, "suggestion": "", "source": "/api/draft"}
    def draft(self, conversation_id: str, text: str) -> dict:
        t = str(text or "")
        if len(t.strip()) < MIN_DRAFT or t.lstrip().startswith("/"): return self._hold("DRAFT_INPUT_TOO_SHORT_OR_COMMAND")
        if len(t) > MAX_DRAFT_IN: return self._hold("DRAFT_INPUT_TOO_LONG")
        if secrets_guard.scan(t): return self._hold("DRAFT_INPUT_HAS_SECRET")                               # секреты в модель не отправляем
        if self.call is None or not self.fast: return self._hold("HOLD_DRAFT_MODEL_NOT_DESIGNATED")
        try: m = self.res.reg.get(self.fast)
        except Hold: return self._hold("HOLD_DRAFT_MODEL_UNKNOWN")
        if m.tier != "HOT" or self.fast not in self.res.fast_hot: return self._hold("HOLD_DRAFT_MODEL_NOT_HOT")          # только горячий пул (наблюдаемо), без загрузки весов
        if self.port is not None and self.port.trace.run_state != "idle": return self._hold("HOLD_CASCADE_BUSY")      # подсказка не конкурирует с ответом
        d = guard.turn_check()
        if not d.allow: return self._hold("DRAFT_GUARD:" + d.reason)
        key = sha256_text(t)
        if key in self._cache: self._cache.move_to_end(key); return {**self._cache[key], "cached": True}
        items, _ = _gather(AC._keys(t), self.src, max(128, self.src.window // 8)); ctx = "\n".join(f"[{i['core']}:{i['key']}] {i['text'][:200]}" for i in items[:4])
        prompt = f"Продолжи текст владельца ОДНОЙ короткой фразой (до {MAX_SUGGEST} символов), только продолжение, без кавычек и пояснений.\nКонтекст:\n{ctx or '(нет)'}\nТекст: {t}"
        t0 = self.clock()
        try: out = str(self.call(self.fast, prompt))
        except Hold as h: return self._hold(str(h)[:160])
        ms = round((self.clock() - t0) * 1000, 2); cont = " ".join(out.strip().split())[:MAX_SUGGEST]
        if not cont or secrets_guard.scan(cont): return self._hold("HOLD_DRAFT_EMPTY_OR_UNSAFE")
        sep = "" if t.endswith((" ", "\n")) or cont.startswith((" ", ",", ".", ";", ":", "!", "?")) else " "
        r = {"status": "LIVE", "reason": "", "suggestion": t + sep + cont, "source": "/api/draft", "provenance": {"role": "draft", "tier": m.tier, "ms": ms, "slow": ms > self.budget, "sha": sha256_text(cont)[:12],
             "support": [{"core": i["core"].lower(), "key": i["key"], "sha": i["sha"][:12]} for i in items[:4]], "conversation": str(conversation_id)[:40]}}
        self._cache[key] = r; [self._cache.popitem(last=False) for _ in range(max(0, len(self._cache) - 64))]; return r


class TurnService:
    def __init__(self, residency, call, src: Sources, roles: AC.Roles, port=None, search=None, s03=None, tokens_per_call: int = 0, fast_model: Optional[str] = None, executor: Optional[Callable] = None, docs=None, complexity_override: Optional[str] = None, best_of_default: Optional[int] = None):
        self.executor, self.docs, self.cx_override, self.bo_default = executor, docs, complexity_override, best_of_default
        self.res, self.call, self.src, self.roles, self.port, self.search, self.s03, self.tpc = residency, call, src, roles, port, search, s03, tokens_per_call
        self.last: dict = {}; self.last_thread: Optional[threading.Thread] = None
        if port is not None: port.actions.update({"deeper": lambda: self._act("deeper"), "rebuild": lambda: self._act("rebuild"), "recheck": lambda: self._act("recheck")})
    def _act(self, a: str) -> dict:
        """Действия OPUS-BTN: повторный ход с изменёнными параметрами (глубже: depth+1; пересобрать: best_of+2; проверить ещё раз: quality high). Идёт в фоне; результат — через /live (cascade)."""
        l = dict(self.last or {})
        if not l: raise Hold("ACTION_NO_TURN")
        if self.last_thread is not None and self.last_thread.is_alive(): raise Hold("ACTION_BUSY")
        if a == "deeper": l["depth"] = min(6, (l.get("depth") or 3) + 1)
        elif a == "rebuild": l["best_of"] = min(5, (l.get("best_of") or 3) + 2)
        else: l["mode"] = "council"
        self.last_thread = threading.Thread(target=lambda: [None for _ in self.turn(l["conv"], l["q"], l["mode"], l["length"], l.get("best_of"), l.get("depth"))], daemon=True); self.last_thread.start()
        return {"status": "LIVE", "accepted": a}
    def advisors_meta(self, level: Optional[str] = None) -> list:
        """ВО-45: имена моделей наружу не отдаём — только роль/номер, tier, активность в горячем наборе. Пул 2..4; активные = по сложности."""
        act = set(self.res.active_advisors(level)); out = []
        for i, n in enumerate(self.res.adv):
            role = "search" if i == 2 else "reasoning"; out.append({"id": ("r1", "r2", "srch", "r4")[i], "name": "поиск" if i == 2 else f"советник {1 if i == 0 else 2 if i == 1 else 3}", "role": role, "tier": self.res.reg.get(n).tier, "active": n in act, "pinned": n in act})
        return out
    def turn(self, conversation_id: str, message: str, mode: str = "auto", length: str = "normal", best_of: Optional[int] = None, depth: Optional[int] = None):
        """Генератор NDJSON-кадров (dict). Стадии идут кадрами level по мере выполнения (из on_stage), ответ — delta после ASSEMBLE (честно: не стримится токенами, пока нет потоковой модели)."""
        tid = "t-" + uuid.uuid4().hex[:10]; q: queue.Queue = queue.Queue(); box: dict = {}; self.last = {"conv": conversation_id, "q": message, "mode": mode, "length": length, "best_of": best_of, "depth": depth}
        cx = complexity.classify(message, None, len(self.res.adv), self.cx_override); self.res.set_level(cx["level"]); pl = self.res.plan_active(cx["level"]); promoted = None; n_prom = sum(1 for o in pl.ops if o["op"] == "promote")       # Шаг 0: сложность -> число советников
        if pl.ops and self.executor is not None:
            try: promoted = self.res.apply(pl, self.executor)["done"]                                      # подъём нужных из WARM (под флагом владельца и guard); без executor — честно ждём наблюдаемого HOT
            except Hold as h: promoted = [{"hold": str(h)[:120]}]
        yield {"t": "meta", "turn_id": tid, "mode": mode, "advisors": self.advisors_meta(cx["level"]), "roles": ["critic", "assembler"], "pinned_count": len(self.res.target_hot(cx["level"])), "complexity": {k: cx[k] for k in ("level", "advisors", "score", "needs_search", "capped_by_pool")},
               "instant": self.res.instant_ready(), "warming": n_prom}
        if self.res.instant_ready() and self.call is not None and self.res.fast:                           # мгновенный подсказчик (fast, всегда HOT): короткое подтверждение, пока основной набор поднимается
            try:
                ack = " ".join(str(self.call(self.res.fast, "Ответь ОДНОЙ короткой фразой-подтверждением, что вопрос принят и разбирается (без фактов): " + message[:300])).split())[:160]
                if ack and not secrets_guard.scan(ack): yield {"t": "ack", "text": ack, "role": "draft"}
            except Hold: pass
        def on_stage(ev):
            if self.port is not None: self.port.trace.record(ev)
            q.put({"t": "level", "level": (ev.get("snapshot") or {}).get("stage"), **{k: v for k, v in (ev.get("snapshot") or {}).items() if k in ("role", "roles", "ms")}})
        s = AC.AnswerSettings(int(depth) if depth else {"fast": 3, "normal": 3, "long": 5}.get(length, 3), 2, "high" if mode == "council" else "standard")
        def work():
            try: box["res"] = AC.respond(message, self.res.adv, self.res, self.call, self.src, s, complexity_info=cx, docs=self.docs, roles=self.roles, search=self.search, on_stage=on_stage, tokens_per_call=self.tpc, s03=self.s03, conversation_id=conversation_id, best_of=best_of if best_of else self.bo_default)
            except Hold as h: box["err"] = str(h)
            except Exception as e: box["err"] = "TURN_FAILED:" + type(e).__name__
            finally: q.put(None)
        if self.port is not None: self.port.trace.record({"type": "RUN_STARTED"})
        th = threading.Thread(target=work, daemon=True); th.start()
        while True:
            f = q.get()
            if f is None: break
            yield f
        th.join(); r = box.get("res")
        if self.port is not None: self.port.trace.record({"type": "RUN_FINISHED" if r and r.get("status") == "ANSWER" else "RUN_ERROR"})
        if r is None: yield {"t": "error", "error": box.get("err", "TURN_FAILED")}; return
        if r["status"] != "ANSWER": yield {"t": "error", "error": r.get("reason", "HOLD")}; return
        if self.port is not None: self.port.note_answer(r, tid)
        P = r["public"]
        if mode == "council":
            for w in P["waves"]: yield {"t": "wave", **w}                                        # волнами — в раздел «Консилиум» (роли, не имена)
        txt = r["answer"]
        for i in range(0, len(txt), 400): yield {"t": "delta", "text": txt[i:i + 400]}
        yield {"t": "done", "status": "ok", "turn_id": tid, "advisors": [{**a, **P["contrib"].get(a["id"], {})} for a in self.advisors_meta(cx["level"]) if a["active"]], "complexity": P["complexity"], "advisors_n": cx["advisors"], "quality_gate": P["quality_gate"], "documents": P["documents"], "critic": P["contrib"].get("critic"), "assembler": P["contrib"].get("assembler"),
               "provenance": P["provenance"], "prov_sha": P["prov_sha"], "confidence": P["confidence"], "conflicts": P["verify"]["disputed"], "sources": P["sources"], "stages": P["stages"], "ui": P["ui"],
               "search": r["search"], "directions": P["directions"], "total_ms": r["total_ms"]}


def ndjson(frames):
    for f in frames: yield (json.dumps(f, ensure_ascii=False) + "\n").encode()


def route(chat: dict, method: str, path: str, body: bytes = b""):
    """chat = {"draft": DraftService, "turn": TurnService}. -> (code, ctype, iterable[bytes])."""
    J = lambda c, o: (c, "application/json", [json.dumps(o, ensure_ascii=False).encode()])
    if method != "POST" or path not in ("/api/draft", "/api/turn"): return J(404, {"status": "HOLD", "reason": "NOT_FOUND"})
    try:
        b = json.loads(body or b"{}") if len(body) <= 16384 else None
        if not isinstance(b, dict): return J(400, {"status": "FAIL", "reason": "BAD_BODY"})
        if path == "/api/draft":
            svc = chat.get("draft")
            return J(200, svc.draft(b.get("conversation_id", ""), b.get("text", "")) if svc else {"status": "HOLD", "reason": "DRAFT_NOT_WIRED", "suggestion": ""})
        svc = chat.get("turn"); msg = str(b.get("message") or "").strip()
        if svc is None: return J(503, {"status": "HOLD", "reason": "TURN_NOT_WIRED"})
        if not msg or len(msg) > 20000: return J(400, {"status": "FAIL", "reason": "BAD_MESSAGE"})
        secrets_guard.assert_clean(msg, "api.turn")
        return 200, "application/x-ndjson", ndjson(svc.turn(str(b.get("conversation_id", ""))[:64], msg, str(b.get("mode", "auto")), str(b.get("length", "normal")), b.get("best_of") if isinstance(b.get("best_of"), int) else None, b.get("depth") if isinstance(b.get("depth"), int) and 3 <= b.get("depth") <= 6 else None))
    except Hold as h: return J(409, {"status": "HOLD", "reason": str(h)})
    except ValueError: return J(400, {"status": "FAIL", "reason": "BAD_JSON"})
