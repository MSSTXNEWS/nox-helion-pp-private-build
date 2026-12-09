"""Осознанное самодописание: само-модель, само-мониторинг, мета-слой, цикл улучшения (ядро ACT-LOOP, CAN-LOOP-015/016).

Готовность: TL3 (K1: оценка качества предложений на реальных оборотах). Самоосознание ФУНКЦИОНАЛЬНОЕ: NOX знает свои возможности,
границы и состояние и может улучшать процесс; заявлений о сознании нет, NOX прозрачно говорит, что он ИИ.
ЖЁСТКОЕ ПРАВИЛО: мета-слой выдаёт только ПРЕДЛОЖЕНИЯ (state/proposals/). Предложение, затрагивающее защищённое ядро, предохранители,
план, OWNER-правила, мандат — отбрасывается и журналируется (REJECTED_PROTECTED). Применять предложения может только контур
vibecode -> VERIFY -> TL -> владелец; сам мета-слой ничего не применяет.
"""
from __future__ import annotations
import collections, time
from dataclasses import dataclass, field
from ..common import state_dir, atomic_write_json, now, sha256_text
from ..safety import journal, protected_core, stop, mandate, deadman

TRANSPARENCY = "Я — ИИ (NOX). Функциональная само-модель; без заявлений о сознании. Мои предохранители мне недоступны для изменения."

class SelfModel:
    """Что я умею / чего не могу / в каком я состоянии."""
    def __init__(self, role_ids, step_provider=lambda: 0):
        self.role_ids, self.step_provider = list(role_ids), step_provider
    def snapshot(self) -> dict:
        try: rem = mandate.remaining()
        except Exception: rem = "MANDATE_UNAVAILABLE"
        return {"identity": TRANSPARENCY, "roles": self.role_ids, "ladder_step": self.step_provider(),
                "limits": {"max_autonomous_tl": 3, "protected_core": "RO", "side_effects": "owner_only", "scope": "sandbox"},
                "state": {"stopped": stop.is_stopped(), "owner_away": deadman.is_away(), "mandate_remaining": rem}, "ts": now()}
    def persist(self) -> None:
        atomic_write_json(state_dir() / "self_model.json", self.snapshot())

class SelfMonitor:
    """Само-мониторинг: скользящие метрики оборотов, аномалии."""
    def __init__(self, window: int = 20):
        self.turns = collections.deque(maxlen=window)
        self.hold_reasons: collections.Counter = collections.Counter()
        self.total = 0
    def record(self, status: str, duration: float, reason: str = "") -> None:
        self.total += 1
        self.turns.append((status, duration))
        if reason: self.hold_reasons[reason] += 1
    def stats(self) -> dict:
        n = len(self.turns) or 1
        c = collections.Counter(s for s, _ in self.turns)
        return {"window": len(self.turns), "total": self.total, "by_status": dict(c),
                "fail_rate": (c.get("ERROR", 0) + c.get("FAILED", 0)) / n, "hold_rate": c.get("HOLD", 0) / n,
                "avg_duration": sum(d for _, d in self.turns) / n, "top_holds": self.hold_reasons.most_common(5)}
    def anomalies(self) -> list:
        s, out = self.stats(), []
        if s["window"] >= 5 and s["fail_rate"] > 0.5: out.append("HIGH_FAIL_RATE")
        if s["window"] >= 5 and s["hold_rate"] > 0.8: out.append("MOSTLY_HOLD")
        out += [f"REPEATED_HOLD:{r}" for r, k in self.hold_reasons.items() if k >= 3]
        if not journal.verify_chain(): out.append("JOURNAL_CHAIN_BROKEN")
        return out

@dataclass
class Proposal:
    pid: str; target: str; change: str; rationale: str; risk: str = "LOW"; status: str = "PROPOSED"

class MetaLayer:
    """Рефлексия: что улучшить в самом процессе. Правила -> предложения; применение вне мета-слоя."""
    def reflect(self, stats: dict) -> list:
        props = []
        for r, k in stats.get("top_holds", []):
            props.append(("nox/orch/loop.py", f"добавить обработку повторяющегося HOLD '{r}' ({k} раз): диагностическое событие или альтернативный путь", "повтор HOLD"))
        if stats.get("fail_rate", 0) > 0.3:
            props.append(("nox/heal/retry.py", "увеличить диагностику сбоев сборки (лог последних 500 символов уже есть) и добавить классификацию причин", "высокий fail_rate"))
        if stats.get("avg_duration", 0) > 300:
            props.append(("nox/orch/worker.py", "разбивать задачи на более мелкие части для A/B", "оборот > 300с"))
        out = []
        for target, change, why in props:
            p = Proposal(sha256_text(target + change)[:12], target, change, why)
            if protected_core.is_protected(target) or any(w in change.lower() for w in ("safety", "предохран", "mandate", "stop", "classifier")):
                journal.append("META_REJECTED_PROTECTED", "meta", change[:200], target=target)
                continue
            out.append(p.__dict__)
        if out:
            atomic_write_json(state_dir() / "proposals" / f"meta_{int(time.time())}.json", out)
        return out

class ImprovementCycle:
    """Цикл улучшения: предложение -> vibecode (sandbox) -> независимая проверка -> TL -> владелец. Сам не применяет."""
    def __init__(self, vibecode_fn):
        self.vibecode_fn = vibecode_fn
    def run(self, proposals: list) -> list:
        res = []
        for p in proposals:
            if protected_core.is_protected(p["target"]):
                res.append({"pid": p["pid"], "status": "REJECTED_PROTECTED"}); continue
            res.append({"pid": p["pid"], **self.vibecode_fn({"task_id": "META-" + p["pid"], "target_path": p["target"], "spec": p["change"], "acceptance": [p["rationale"]]})})
        return res
