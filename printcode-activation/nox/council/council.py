"""Консилиум (ROLE-010 «Дирижёр консилиума»): параллельный опрос советников -> критик -> fuser -> события AG-UI. Готовность: TL2.

deliberate(q) — генератор AG-UI событий; в STATE_SNAPSHOT/DELTA идёт «колонка советников» (columns): по колонке на советника
со статусом pending|done|error и сводкой. Консорциум (Consortium) — несколько советов (разные наборы моделей) -> второй уровень fuse.
Параллельность: ThreadPoolExecutor (модели — внешние эндпоинты); перед опросом — guard и мандат (charge tokens по оценке).
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Iterator, Sequence
from ..common import Hold
from ..models.absorb import ModelPort
from ..safety import guard, mandate, secrets_guard, journal
from . import events as E
from .advisors import Advisor, DEFAULT_ADVISORS, Opinion
from .aggregate import fuse, Fused

MAX_Q = 4000

class Council:
    def __init__(self, port: ModelPort, advisors: Sequence[Advisor] = DEFAULT_ADVISORS, name: str = "council", guarded: bool = True):
        self.port, self.advisors, self.name, self.guarded = port, tuple(advisors), name, guarded

    def columns(self, state: dict) -> list:
        return [{"advisor": a.name, "role": a.role_id, "stance": a.stance, **state.get(a.name, {"status": "pending", "summary": ""})} for a in self.advisors]

    def deliberate(self, q: str) -> Iterator[dict]:
        rid = E.run_id()
        yield E.ev("RUN_STARTED", runId=rid, threadId=self.name)
        try:
            if len(q) > MAX_Q: raise Hold("QUESTION_TOO_LONG")
            secrets_guard.assert_clean(q, "council.q")
            if self.guarded:
                d = guard.turn_check(check_core=False)
                if not d.allow: raise Hold("GUARD:" + d.reason)
                mandate.charge(tokens=len(q) // 3 * (len(self.advisors) + 1) + 500)
            st: dict = {}
            yield E.ev("STATE_SNAPSHOT", snapshot={"columns": self.columns(st)})
            ops: list[Opinion] = []
            with ThreadPoolExecutor(max_workers=max(1, len(self.advisors))) as ex:
                futs = {ex.submit(a.opine, q, self.port): a for a in self.advisors}
                for fu in as_completed(futs):
                    a = futs[fu]; o = fu.result(); ops.append(o)
                    st[a.name] = {"status": "error" if o.error else "done", "summary": o.error or o.summary}
                    yield E.ev("STATE_DELTA", delta=[{"op": "replace", "path": f"/columns/{[x.name for x in self.advisors].index(a.name)}", "value": self.columns(st)[[x.name for x in self.advisors].index(a.name)]}])
            weights = {a.name: a.weight for a in self.advisors}
            f = fuse(ops, weights)
            journal.append("COUNCIL", self.name, f.status, advisors=",".join(f.advisors))
            mid = E.run_id()
            yield E.ev("TEXT_MESSAGE_START", messageId=mid, role="assistant")
            yield E.ev("TEXT_MESSAGE_CONTENT", messageId=mid, delta=_render(f))
            yield E.ev("TEXT_MESSAGE_END", messageId=mid)
            yield E.ev("STATE_SNAPSHOT", snapshot={"columns": self.columns(st), "result": _asdict(f)})
            yield E.ev("RUN_FINISHED", runId=rid, result={"status": f.status})
        except Hold as h:
            yield E.ev("RUN_ERROR", message=str(h), code="HOLD")

class Consortium:
    """Несколько советов -> итоговое слияние их выводов (второй уровень fuse)."""
    def __init__(self, councils: Sequence[Council]):
        self.councils = tuple(councils)
    def deliberate(self, q: str) -> Iterator[dict]:
        merged: list = []
        for c in self.councils:
            for e in c.deliberate(q):
                yield e
                if e["type"] == "STATE_SNAPSHOT" and "result" in e.get("snapshot", {}):
                    merged.append(e["snapshot"]["result"])
        yield E.ev("STATE_SNAPSHOT", snapshot={"consortium": {"councils": [c.name for c in self.councils],
                   "agree": len({r["status"] for r in merged}) == 1, "statuses": [r["status"] for r in merged]}})

def _asdict(f: Fused) -> dict:
    return {"status": f.status, "answer": f.answer, "dissent": f.dissent, "unverified": f.unverified, "errors": f.errors}

def _render(f: Fused) -> str:
    if f.status != "ANSWER":
        return "HOLD_UNKNOWN: консилиум не набрал подтверждённых утверждений (нет кворума или источников)."
    lines = [f"- {i['claim']} [{', '.join(i['support'])}; источники: {', '.join(i['sources'])}]" for i in f.answer[:8]]
    if f.dissent: lines.append("Инакомыслие: " + "; ".join(d["claim"][:80] + " <- " + ",".join(d["by"]) for d in f.dissent[:3]))
    if f.unverified: lines.append(f"Непроверенных утверждений: {len(f.unverified)} (без источника).")
    return "\n".join(lines)
