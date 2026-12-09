"""ВНУТРЕННИЙ КАСКАД ОТВЕТА владельцу (осознанный ответ, не «сырой» единичный проход). Готовность: TL2 (K1: живые советники/замер латентности).
Проходы (минимум 3 при любых настройках): RECALL (3 ядра памяти LONG/WORKING/TASK + ретривер + суперконтекст, с происхождением) -> THINK (reasoning черновиков от
разных советников) -> CRITIQUE (проверка по контексту; quality=high — 2 раунда) -> FUSE (итог); depth>3 добавляет REFINE. Настройки: depth 3..6, reasoning 1..5, quality draft|standard|high —
зажимаются в границы (нельзя выйти за минимум каскада и максимум бюджета). Вызовы моделей — ТОЛЬКО к 3 советникам суперконтекста (nox.models.residency); пока все 3 не
НАБЛЮДАЕМО HOT — HOLD_ADVISORS_WARMING (честно, без фиктивного «мгновенно»). Каждый проход под guard.turn_check (STOP/мандат/ядро), секреты в промптах блокируются,
токены списываются из мандата, окно контекста проверяется (без молчаливого усечения). Модель инъектируется (call(model, prompt) -> str); без неё — HOLD_NATIVE_EVIDENCE."""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Callable, Optional
from ..common import Hold, sha256_text
from ..safety import guard, mandate, secrets_guard
from . import context_budget
from .step0cascade import Sources, _gather, _ID

QUALITY = {"draft": 0, "standard": 1, "high": 2}      # раундов критики
MIN_PASSES = 3


@dataclass
class AnswerSettings:
    depth: int = 3
    reasoning: int = 2
    quality: str = "standard"
    def clamped(self) -> "AnswerSettings":
        q = self.quality if self.quality in QUALITY else "standard"
        return AnswerSettings(max(3, min(int(self.depth), 6)), max(1, min(int(self.reasoning), 5)), q)


def _keys(question: str) -> list:
    ids = list(dict.fromkeys(_ID.findall(question)))
    words = [w for w in dict.fromkeys(re.findall(r"[\wЁёА-я-]{5,}", question.lower()))][:8]
    return ids + words


def respond(question: str, advisors, residency, call: Optional[Callable[[str, str], str]], src: Sources,
            settings: Optional[AnswerSettings] = None, awareness=None, tokens_per_call: int = 0) -> dict:
    s = (settings or AnswerSettings()).clamped(); advisors = tuple(advisors); trace = []
    if call is None: raise Hold("HOLD_NATIVE_EVIDENCE:no model call wired")
    secrets_guard.assert_clean(question, "answer.question")
    rd = residency.answer_ready()
    if not rd["ready"]: return {"status": "HOLD", "reason": rd["why"], "answer": None, "trace": [], "settings": s.__dict__}
    if len(advisors) != 3: raise Hold("ADVISORS_NOT_DESIGNATED")
    def gate(name):
        d = guard.turn_check()
        if not d.allow: raise Hold(f"ANSWER_GUARD:{name}:{d.reason}")
    def ask(i, prompt):
        secrets_guard.assert_clean(prompt, "answer.prompt"); context_budget.check_prompt(prompt, src.window)
        if tokens_per_call: mandate.charge(tokens=tokens_per_call)
        return str(call(advisors[i % 3], prompt))
    # 1 RECALL
    gate("RECALL"); items, gaps = _gather(_keys(question), src, max(256, src.window // 2))
    ctx = "\n".join(f"[{i['core']}:{i['key']}] {i['text'][:500]}" for i in items)
    aw = awareness.snapshot() if awareness is not None else {"fresh": False}
    trace.append({"pass": "RECALL", "items": [(i["core"], i["key"], i["sha"][:12]) for i in items], "gaps": gaps, "awareness_fresh": bool(aw.get("fresh"))})
    # 2 THINK (reasoning черновиков, по кругу по советникам — разные модели)
    drafts = []
    for k in range(s.reasoning):
        gate("THINK"); drafts.append(ask(k, f"Вопрос владельца: {question}\nКонтекст (с источниками):\n{ctx}\nЧерновик #{k + 1}: рассуждай по шагам, ссылайся на источники."))
    trace.append({"pass": "THINK", "drafts": len(drafts), "models": [advisors[k % 3] for k in range(s.reasoning)]})
    # 3 CRITIQUE (раунды по quality)
    best = drafts[0]
    for r in range(QUALITY[s.quality]):
        gate("CRITIQUE"); best = ask(r + 1, f"Проверь черновики по контексту, исправь расхождения, отметь неизвестное как UNKNOWN.\nКонтекст:\n{ctx}\nЧерновики:\n" + "\n---\n".join(drafts)); drafts = [best]
    trace.append({"pass": "CRITIQUE", "rounds": QUALITY[s.quality]})
    # depth>3: REFINE
    for r in range(s.depth - 3):
        gate("REFINE"); best = ask(r, f"Углуби и уточни ответ, не теряя источники.\nОтвет:\n{best}\nКонтекст:\n{ctx}"); trace.append({"pass": f"REFINE{r + 1}"})
    # FUSE
    gate("FUSE"); final = ask(2, f"Сведи в итоговый ответ владельцу (кратко, по существу, с пометкой источников и неизвестного):\n{best}") if (s.reasoning > 1 or QUALITY[s.quality]) else best
    trace.append({"pass": "FUSE"})
    if len(trace) < MIN_PASSES: raise Hold("ANSWER_CASCADE_TOO_SHALLOW")      # защитная проверка инварианта «не сырой проход»
    return {"status": "ANSWER", "answer": final, "trace": trace, "settings": s.__dict__, "context_sha": sha256_text(ctx), "advisors": list(advisors)}
