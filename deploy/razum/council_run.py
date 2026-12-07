# -*- coding: utf-8 -*-
"""Ядро консилиума (C10G-6WOLC57TD47-*, C10G-R47H3AXZU3GC-*): запись run_id, положения (claims), решение о следующей волне,
панель настроек, передача старшему, итог «ответ первым», дедлайн/единый run_id. stdlib, без весов; решения детерминированы."""
import hashlib, re, time, uuid

# --- 8PFD32 панель настроек: модели 2..10, волны 1..20; ёмкость = модели*волны
def panel(models, waves):
    if not (isinstance(models, int) and 2 <= models <= 10): return {"ok": False, "why": "моделей 2..10"}
    if not (isinstance(waves, int) and 1 <= waves <= 20): return {"ok": False, "why": "волн 1..20"}
    return {"ok": True, "capacity": models * waves, "note": "возможный объём работы (верхний предел), не гарантированный расход"}

# --- 3TIIL4 верхний предел основных заключений; остановка по числу «голосов» не доказательство
def conclusions_cap(models, waves, calls_per_model_wave=1): return models * waves * calls_per_model_wave
def stop_by_majority(votes, answered_by_deadline=True):
    """Большинство само не закрывает спор: возвращаем решение остановиться только если нет открытого проверяемого пробела (см. NextWave)."""
    return {"stop": False, "why": "численное большинство не основание остановки", "votes": votes}

# --- 7 волн / ранний выход (DPVXGW, 17DFET5)
PRO7 = [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 11), (12, 12)]
def early_exit_plan(n_waves_total, used_waves, mandatory_check="проверка фактов", reserve_final=1):
    """При раннем завершении сохраняем обязательную проверку и финальный синтез в оставшемся бюджете."""
    left = n_waves_total - used_waves
    if left < 0: return {"ok": False, "why": "бюджет превышен"}
    steps = []
    if left >= 2: steps = [mandatory_check, "финальный синтез"]
    elif left == 1: steps = ["финальный синтез (с пометкой: " + mandatory_check + " сжата в синтез)"]
    return {"ok": left >= 1, "steps": steps, "left": left}

class Run:
    """Одна запись на запуск: run_id, исходный и рабочий вопрос, закреплённая версия и разрешённые источники, волны, положения."""
    def __init__(self, original_q, working_q=None, sources=(), qver=1, deadline=None, clock=time.monotonic, owner_reqs=None):
        self.original_q = original_q; self.working_q = working_q or original_q
        self.task_key = "task-" + hashlib.sha256((original_q + str(sources) + str(qver)).encode()).hexdigest()[:16]
        self.run_id = "run-" + uuid.uuid4().hex  # unique attempt; stable task_key is separate
        self.pin = {"qver": qver, "sources": tuple(sorted(sources))}; self.clock = clock; self.t0 = clock(); self.deadline = deadline
        self.waves = []; self.claims = {}; self.owner_reqs = owner_reqs or {}; self.closed_q = set(); self.analysed_sums = {}; self.legend = []
    # --- 13QJQ3R/C1QGAQ/1W3PEKH: первая волна — одна версия, одни ограничения
    def first_wave(self, advisers):
        for a in advisers:
            if a.get("qver") != self.pin["qver"] or tuple(sorted(a.get("sources", ()))) != self.pin["sources"]:
                return {"ok": False, "why": "советник %s получил иную версию вопроса/источников" % a.get("name")}
        return {"ok": True, "original": self.original_q, "working": self.working_q}
    @staticmethod
    def missing_input(advisor, needed):
        """Нет материала — конкретный недостающий вход и что решится после него."""
        return {"advisor": advisor, "missing": needed["what"], "then_solves": needed["unlocks"]}
    # --- ZAHGTS: положения
    def add_claim(self, cid, text, ctype, source, version, numbers=None, unit=None, applies=None, req=None, pointer=None):
        self.claims[cid] = dict(id=cid, text=text, pointer=pointer, type=ctype, source=source, version=version, numbers=numbers, unit=unit,
                                applies=applies, req=req, hypothesis=text, evidence=[], counter=[], state="open", depends=[])
        return cid
    def claim_missing_fields(self, cid):
        c = self.claims[cid]; return [k for k in ("type", "source", "version", "applies", "req") if c.get(k) in (None, "")]
    # --- 1EBFPGJ: доказательство/контраргумент/состояние
    def evidence(self, cid, src, supports=True):
        (self.claims[cid]["evidence"] if supports else self.claims[cid]["counter"]).append(src)
    def mark(self, cid, state):
        assert state in ("confirmed", "refuted", "disputed", "open"); self.claims[cid]["state"] = state
    # --- 16C1NGA: после волны — что изменилось, основание, зависимая часть ответа
    def record_wave(self, n, changes):
        """changes: [{claim, to, basis, answer_part}] — без основания/части ответа запись отвергается."""
        for ch in changes:
            if not ch.get("basis") or not ch.get("answer_part"): raise ValueError("нужны основание и зависимая часть ответа")
            self.mark(ch["claim"], ch["to"]); self.claims[ch["claim"]]["depends"].append(ch["answer_part"])
        self.waves.append(dict(n=n, changes=changes)); return len(self.waves)
    # --- 1EBFPGJ: закрытый вопрос не перепроверяется переформулировкой
    def close_question(self, q): self.closed_q.add(_norm(q))
    def recheck_needed(self, q, new_evidence=False): return (_norm(q) not in self.closed_q) or new_evidence
    # --- 1HO04O9/183XO15: следующая волна
    def next_wave(self, gaps, budget_left, rights=()):
        """gaps: [{q, checkable:bool, can_change_answer:bool, impact:0..1, cost, needs_right, sum_key}]. Открывает только проверяемый пробел, способный изменить ответ,
        в пределах срока/расхода/прав; повтор уже разобранной суммы -> ссылка на прежний разбор."""
        cand, refs, skipped = [], [], []
        for g in gaps:
            if g.get("sum_key") in self.analysed_sums: refs.append((g["q"], self.analysed_sums[g["sum_key"]])); continue
            if not g["checkable"] or not g["can_change_answer"]: skipped.append((g["q"], "не проверяем или не меняет ответ")); continue
            if g.get("needs_right") and g["needs_right"] not in rights: skipped.append((g["q"], "нет права " + g["needs_right"])); continue
            if g["cost"] > budget_left: skipped.append((g["q"], "не хватает бюджета/срока")); continue
            if not self.recheck_needed(g["q"]): skipped.append((g["q"], "закрыт; смена формулировки не основание")); continue
            cand.append(g)
        cand.sort(key=lambda g: (-g["impact"], g["cost"]))
        return {"open": bool(cand), "question": cand[0]["q"] if cand else None, "refs": refs, "skipped": skipped,
                "stop_reason": None if cand else "нет проверяемого пробела, способного изменить ответ"}
    def remember_sum(self, key, ref): self.analysed_sums[key] = ref
    # --- 1FUW3M1: старшему советнику — минимальный фрагмент
    def senior_packet(self, dispute, question, evidence):
        keep = [e for e in evidence if e.get("relevant")]
        return {"fragment": dispute, "question": question, "evidence": [e["ref"] for e in keep], "excluded": len(evidence) - len(keep)}
    # --- 1FUW3M1: оспаривание владельцем
    @staticmethod
    def dispute_kind(change):
        k = change.get("kind")
        return {"fact": "добавился факт -> пересмотр", "requirement": "изменилось требование -> пересчёт", "preference": "изменилось предпочтение -> переоформить",
                "estimate": "исправлена смета -> новый расчёт"}.get(k, "причина не названа -> спросить: факт, требование или предпочтение?")
    # --- 1C3IPCJ: малый суммаризатор сохраняет связь с оригиналом
    @staticmethod
    def summarize(conclusions, summarizer):
        out = []
        for c in conclusions:
            s = summarizer(c["text"]); out.append(dict(summary=s, source_id=c["id"], original=c["text"], caveat=c.get("caveat")))   # единственная оговорка не теряется
        return out
    # --- 16TN8MZ: общий срок, резерв на объединение/проверку/доставку
    def time_left(self): return None if self.deadline is None else self.deadline - (self.clock() - self.t0)
    def wave_budget(self, merge=0.1, check=0.1, deliver=0.05):
        left = self.time_left()
        return None if left is None else max(0.0, left - (merge + check + deliver) * self.deadline)
    def final_status(self, delivered_by_deadline):
        return "в срок" if delivered_by_deadline else "после срока: итог прямо указывает неопределённость"

def _norm(q): return " ".join(sorted(set(re.findall(r"\w+", q.lower()))))

# --- NA97F8/YYL915: итог — ответ первым, затем решающее основание и открытое
def summary(answer, decisive_basis, changed, open_condition=None, dependent_on_missing=None):
    parts = [answer, "Решающее основание: " + decisive_basis, "Что изменило решение: " + changed]
    if open_condition: parts.append("Открыто: " + open_condition)
    if dependent_on_missing: parts.append("Вывод зависит от недостающего приложения «%s»: %s" % dependent_on_missing)
    return " ".join(parts)

def reconcile_units(values):
    """Один советник в другой единице: приводим к базовой; расхождение исчезает или остаётся реальным."""
    T = {"мм": 0.001, "см": 0.01, "м": 1.0, "км": 1000.0, "г": 0.001, "кг": 1.0, "т": 1000.0}
    base = {k: v * T[u] for k, (v, u) in values.items()}; vals = list(base.values())
    ok = max(vals) - min(vals) <= 1e-9 * max(1, max(abs(v) for v in vals))
    return {"base": base, "agree": ok}
