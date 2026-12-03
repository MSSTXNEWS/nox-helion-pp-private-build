# -*- coding: utf-8 -*-
"""Канон v10, P1: V10E-07-01 таблица профилей и физических волн, V10E-07-02 журнал событий /council с курсором SSE и каталог 27 испытаний.
Живой /council, реальная модель и состояние очереди — HOLD(K1). Только stdlib."""
import hashlib, json, threading, time

LOGICAL = 12
# профиль: (советников, физических волн). Логические этапы 1..12; раскладка на волны — кодом, без промптов.
PROFILES = {"fast": (3, 1), "deep": (3, 5), "pro": (5, 7), "mega": (5, 12), "max": (5, 20)}
PRO_GROUPS = [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 11), (12, 12)]      # из канона

def wave_plan(profile, extra_reasons=()):
    """-> волны [{wave, logical:[...], kind}]. PRO — по канону; MEGA — 1:1; Быстрый — одна волна; Глубокий — равномерная раскладка (ВЫВЕДЕНО, не из канона);
    MAX — 12 + дополнительные волны после этапа 10 перед независимой проверкой; каждая доп. волна обязана назвать незакрытый вопрос (иначе не ставится)."""
    n_exp, n_w = PROFILES[profile]
    if profile == "pro": groups = PRO_GROUPS
    elif profile == "mega" or profile == "max": groups = [(i, i) for i in range(1, LOGICAL + 1)]
    else:
        q, r = divmod(LOGICAL, n_w); groups = []; s0 = 1
        for i in range(n_w):
            sz = q + (1 if i < r else 0); groups.append((s0, s0 + sz - 1)); s0 += sz
    waves = [{"logical": list(range(a, b + 1)), "kind": "base"} for a, b in groups]
    why = []
    if profile == "max":
        extra = min(n_w - LOGICAL, len(extra_reasons))
        ins = [{"logical": [10], "kind": "extra", "open_question": q} for q in extra_reasons[:extra]]
        i10 = next(i for i, w in enumerate(waves) if w["logical"] == [10]) + 1
        waves[i10:i10] = ins
        if len(extra_reasons) < n_w - LOGICAL: why.append(f"доп. волн {extra} из {n_w - LOGICAL}: остальные без названного незакрытого вопроса не ставятся")
    for i, w in enumerate(waves, 1): w["wave"] = i
    note = "один физический раунд советников; независимая проверка именуется в отчёте (источник либо независимый участник внутри бюджета)" if profile == "fast" else ""
    return {"profile": profile, "experts": n_exp, "waves": waves, "n_waves": len(waves), "budgets": {"cheap_checks": "all", "senior": 0, "reserve": 0, "tools": 0},
            "author_final": True, "note": note, "why": why}

class Budget:
    """Старшие, резерв и инструменты — отдельные счётчики; превышение отказывает и не списывается из соседнего счёта."""
    def __init__(self, **caps): self.caps = caps; self.used = {k: 0 for k in caps}
    def take(self, kind, n=1):
        if self.used[kind] + n > self.caps[kind]: return False
        self.used[kind] += n; return True

class EventLog:
    """Журнал событий запуска. sequence возрастает; event_id идемпотентен (повтор не создаёт второй ответ и не увеличивает число экспертиз);
    stream(after) отдаёт только недостающее; stop() прекращает новые вызовы."""
    def __init__(self, run_id, profile): self.run_id, self.profile = run_id, profile; self.ev = []; self.ids = {}; self.stopped = False; self.lock = threading.Lock(); self.answers = {}; self.expertises = 0
    def emit(self, wave_id, claim_id, model_id, state, event_id=None, text=None):
        with self.lock:
            if self.stopped and state in ("call", "start"): return None                      # STOP: новых вызовов нет
            eid = event_id or hashlib.sha1(f"{self.run_id}|{wave_id}|{claim_id}|{model_id}|{state}".encode()).hexdigest()[:12]
            if eid in self.ids: return self.ids[eid]                                      # повтор
            e = {"sequence": len(self.ev) + 1, "run_id": self.run_id, "profile": self.profile, "wave_id": wave_id, "claim_id": claim_id,
                 "model_id": model_id, "event_id": eid, "ts": time.time(), "state": state}
            self.ev.append(e); self.ids[eid] = e
            if state == "answer": self.answers[(wave_id, model_id)] = text
            if state == "done": self.expertises += 1
            return e
    def stop(self): self.stopped = True
    def stream(self, last_event_id=None):
        """SSE-строки с id:=event_id. Last-Event-ID -> только события после него."""
        start = 0
        if last_event_id:
            e = self.ids.get(last_event_id)
            start = e["sequence"] if e else 0
        for e in self.ev[start:]: yield f"id: {e['event_id']}\ndata: {json.dumps(e, ensure_ascii=False)}\n\n"

class TestCatalog:
    """27 испытаний вечернего отчёта: для каждого ID вход, ожидаемое, версия, команда, фактический исход. Имена берутся из отчёта владельца
    (в репозитории его нет -> HOLD: список ID не выдумывается); без исхода запись = «пропуск», не «успех». Отдельно от 12 CPU-тестов каскада."""
    def __init__(self, entries, expected_n=27): self.e = {x["id"]: dict(x, outcome=x.get("outcome")) for x in entries}; self.n = expected_n
    def record(self, tid, outcome, exit_status=None): self.e[tid]["outcome"] = outcome; self.e[tid]["exit"] = exit_status
    def report(self):
        rows = [{"id": i, "input": e.get("input"), "expected": e.get("expected"), "version": e.get("version"), "command": e.get("command"),
                 "outcome": e.get("outcome") or "SKIPPED", "exit": e.get("exit")} for i, e in sorted(self.e.items())]
        bad = [r["id"] for r in rows if r["outcome"] not in ("PASS", "SKIPPED")]; skip = [r["id"] for r in rows if r["outcome"] == "SKIPPED"]
        return {"n_expected": self.n, "n_listed": len(rows), "catalog_complete": len(rows) == self.n, "errors": bad, "skipped": skip, "rows": rows,
                "ok": len(rows) == self.n and not bad and not skip}
