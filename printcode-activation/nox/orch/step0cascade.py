"""ШАГ 0 — осознанный каскад перед ЛЮБОЙ задачей (CAN-LOOP-002 / CAN-LINK-02 / ROL-002..005 STEP0_GOAL/ASSUMPTIONS/BRANCHES/ACCEPTANCE). Готовность: TL2 (K1: живые источники).
Проходы (>=3, глубина строго растёт; каждый видит выводы предыдущего):
  1 PARSE    разбор: цель, ссылки на ID (паспорт/канон), неоднозначности;
  2 AUGMENT  дополнение контекстом: паспорт/карточка, канон, 3 ядра памяти (LONG/WORKING/TASK), ретривер; с происхождением и бюджетом (context_budget);
  3 CLARIFY  цель + проверяемые критерии + границы + допущения; пробелы -> вопросы (НЕ выдумываем критерии); без цели/критерия пакет не выдаётся;
  4+ DEEPEN  (глубина>3) повторное дополнение по сущностям, найденным на прошлом проходе; затем
  PLAN       шаги плана, каждый привязан к критерию; независимая проверка плана — ревьюер != автор плана.
Результат — запечатанный пакет: step0.seal(...) + cascade-доказательство (цепочка sha проходов). require() проверяет доказательство; без него исполнение НЕ начинается
(loop._turn вызывает require до сборки; подмена/пропуск прохода/неубывающая глубина = Hold STEP0_CASCADE_*). Никаких эффектов: чтение источников, чистая логика.
"""
from __future__ import annotations
import json, re
from dataclasses import dataclass, field
from typing import Callable, Optional
from ..common import Hold, sha256_text
from . import step0, context_budget, complexity

PASS_NAMES = ("PARSE", "AUGMENT", "CLARIFY")
MIN_PASSES, MAX_PASSES = 3, 6
_ID = re.compile(r"\b(?:CAN|IMP|MECH|GOV|ACT|ROLE|MOD|NX\d*|SRV|NOX)[-A-Z0-9]*-\d{1,4}[A-Z]?\b|\b[A-Z]{2,6}-[A-Z0-9]+-\d{1,4}\b")
_AMBIG = re.compile(r"\b(как-нибудь|что-нибудь|etc|и т\.?\s?д|и так далее|по возможности|примерно|где-то|some|whatever|maybe)\b", re.I)


@dataclass
class Sources:
    """Инъектируемые источники. Любой может быть None = недоступен (фиксируется в пакете как gap, не подменяется выдумкой)."""
    passport: Optional[Callable[[str], dict]] = None            # id -> карточка паспорта
    canon: Optional[Callable[[str], Optional[str]]] = None      # id -> текст канона
    long: object = None                                          # memory.long.LongMemory (get(key))
    working: object = None                                       # memory.working.WorkingMemory (get(key))
    task: object = None                                          # memory.task.TaskMemory (items)
    retriever: Optional[Callable[[str], list]] = None           # запрос -> [(id, text)] (hybrid)
    window: int = 8192                                           # окно контекста слота


def _gather(entities: list, src: Sources, budget_tokens: int) -> tuple:
    items, gaps, used = [], [], 0
    def add(core, key, text):
        nonlocal used
        t = str(text)[:2000]; cost = context_budget.estimate_tokens(t)
        if used + cost > budget_tokens: gaps.append(f"BUDGET_SKIP:{core}:{key}"); return
        used += cost; items.append({"core": core, "key": key, "sha": sha256_text(t), "text": t})
    for e in entities:
        if src.passport:
            try: c = src.passport(e)
            except Hold: c = None
            if c: add("PASSPORT", e, json.dumps(c, ensure_ascii=False, sort_keys=True, default=str))
        if src.canon:
            c = src.canon(e)
            if c: add("CANON", e, c)
        if src.long is not None:
            r = src.long.get(e)
            if r: add("LONG", e, r["value"])
        if src.working is not None:
            v = src.working.get(e)
            if v: add("WORKING", e, v)
        if src.retriever:
            for i, t in src.retriever(e)[:3]: add("RETRIEVED", str(i), t)
    if src.task is not None:
        for it in getattr(src.task, "items", [])[-5:]: add("TASK", it.get("kind", ""), it.get("text", ""))
    for nm, v in (("passport", src.passport), ("canon", src.canon), ("long", src.long), ("working", src.working), ("task", src.task)):
        if v is None: gaps.append("SOURCE_UNAVAILABLE:" + nm)
    return items, gaps


def run(task_id: str, revision: str, card: dict, src: Sources, depth: int = 3, reviewer: Optional[Callable[[dict], bool]] = None) -> dict:
    """Возвращает запечатанный пакет step0.seal + 'cascade'. Hold, если цель/критерий не определены или ревью плана отказало."""
    depth = max(MIN_PASSES, min(int(depth), MAX_PASSES)); passes = []; prev = "0" * 64
    def rec(name, level, out):
        nonlocal prev
        h = sha256_text(prev + "|" + name + "|" + str(level) + "|" + json.dumps(out, sort_keys=True, ensure_ascii=False, default=str))
        passes.append({"name": name, "depth": level, "sha": h, "prev": prev, "n": len(out.get("items", out.get("entities", [])) if isinstance(out, dict) else [])}); prev = h
    # 1 PARSE
    need = str(card.get("spec") or card.get("need") or "").strip(); text = " ".join([task_id, need, json.dumps(card.get("acceptance", ""), ensure_ascii=False)])
    entities = [task_id] + [e for e in dict.fromkeys(_ID.findall(text)) if e != task_id]
    ambiguities = sorted(set(m.group(0).lower() for m in _AMBIG.finditer(text)))
    cx = complexity.classify(need or text, card.get("acceptance", card.get("criterion", "")), int(card.get("advisor_pool", 4)), card.get("complexity_override"))     # детерминированно, в Шаге 0
    rec("PARSE", 1, {"goal": need, "entities": entities, "ambiguities": ambiguities, "complexity": cx})
    # 2 AUGMENT
    budget = max(256, src.window // 2)                          # половина окна — контексту; вторая — генерации/органам (CAN-TASK-187)
    items, gaps = _gather(entities, src, budget); rec("AUGMENT", 2, {"items": [i["sha"] for i in items], "gaps": gaps})
    # 3 CLARIFY
    acc = card.get("acceptance", card.get("criterion", "")); acc = [a for a in (acc if isinstance(acc, list) else [acc]) if str(a).strip()]
    questions = []
    if not need: questions.append("GOAL_MISSING")
    if not acc: questions.append("ACCEPTANCE_MISSING")
    questions += [f"AMBIGUOUS:{a}" for a in ambiguities]
    if not need or not acc: raise Hold("STEP0_NEEDS_CLARIFICATION:" + ",".join(q for q in questions if not q.startswith("AMBIG")))
    limits = {"target_path": str(card.get("target_path", "")), "autonomous_tl_max": 3, "side_effects": "owner_only"}
    assumptions = [f"gap:{g}" for g in gaps]
    rec("CLARIFY", 3, {"goal": need, "acceptance": acc, "limits": limits, "assumptions": assumptions, "questions": questions})
    # 4+ DEEPEN: новые сущности из найденного контекста -> повторное дополнение
    level = 3; known = set(entities)
    while level < depth:
        level += 1; found = [e for i in items for e in _ID.findall(i["text"]) if e not in known][:20]; known |= set(found)
        more, g2 = _gather(found, src, max(0, budget - sum(context_budget.estimate_tokens(i["text"]) for i in items))); items += more; gaps += [g for g in g2 if g not in gaps]
        rec(f"DEEPEN{level - 3}", level, {"items": [i["sha"] for i in more], "entities": found})
    if not [i for i in items if i["core"] in ("PASSPORT", "CANON")] and not card.get("spec") and not card.get("need"): raise Hold("STEP0_NO_CONTEXT")
    # PLAN (+ привязка шагов к критериям)
    plan = [{"n": i + 1, "step": f"подтвердить критерий: {a}", "criterion": str(a)} for i, a in enumerate(acc)]
    plan = [{"n": 0, "step": "реализовать: " + need[:200], "criterion": None}] + [{**p, "n": p["n"]} for p in plan]
    review = {"reviewer_ok": True if reviewer is None else bool(reviewer({"goal": need, "acceptance": acc, "plan": plan}))}
    if not review["reviewer_ok"]: raise Hold("STEP0_PLAN_REJECTED_BY_REVIEWER")
    rec("PLAN", level + 1, {"plan": plan, **review})
    base = step0.seal(task_id, revision, card)
    cascade = {"passes": passes, "context": [{k: i[k] for k in ("core", "key", "sha")} for i in items], "gaps": gaps, "plan": plan, "limits": limits,
               "questions": questions, "reviewer_ok": review["reviewer_ok"], "tip": prev, "complexity": cx}
    cascade["sha"] = _seal(base["sha"], cascade)
    return {**base, "cascade": cascade}


def _seal(base_sha: str, c: dict) -> str:
    body = json.dumps({"ctx": c["context"], "plan": c["plan"], "gaps": c["gaps"], "tip": c["tip"], "limits": c["limits"], "cx": c.get("complexity")}, sort_keys=True, ensure_ascii=False, default=str)
    return sha256_text(base_sha + "|" + body)


def require(packet) -> dict:
    """Шаг 0 нельзя пропустить: пакет обязан содержать неподменённое каскад-доказательство (>=3 прохода, глубина строго растёт, цепочка sha, PLAN в конце)."""
    if not isinstance(packet, dict) or "cascade" not in packet: raise Hold("STEP0_CASCADE_MISSING")
    step0.verify({k: v for k, v in packet.items() if k != "cascade"})
    c = packet["cascade"]; ps = c.get("passes") or []
    if [p["name"] for p in ps[:3]] != list(PASS_NAMES) or ps[-1]["name"] != "PLAN": raise Hold("STEP0_CASCADE_INCOMPLETE")
    depths = [p["depth"] for p in ps]
    if any(b <= a for a, b in zip(depths, depths[1:])): raise Hold("STEP0_CASCADE_DEPTH_NOT_GROWING")
    prev = "0" * 64
    for p in ps:
        if p["prev"] != prev: raise Hold("STEP0_CASCADE_CHAIN_BROKEN")
        prev = p["sha"]
    if prev != c.get("tip") or c.get("sha") != _seal(packet["sha"], c): raise Hold("STEP0_CASCADE_MUTATED")
    if not c.get("reviewer_ok") or not c.get("plan"): raise Hold("STEP0_CASCADE_NO_PLAN")
    return packet
