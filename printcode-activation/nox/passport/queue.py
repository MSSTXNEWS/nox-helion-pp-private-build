"""Паспорт -> очередь TaskAdmin. Готовность: TL2 (K1: один проход очереди без дублей).

В очередь строителей идёт ТОЛЬКО disposition=BUILD. Остальное — в отчёт владельцу (state/owner_queue.json), не в очередь:
 OWNER (лицензии/TRAIN_OK/ожидание владельца), CLARIFY (HOLD_UNKNOWN: нет источника), MODEL (план поглощения моделей, не код),
 DEFER (веб/UI — документ 3), COVERED (уже есть модуль), PROTECTED (цель в RO-ядре).
Ревизия задачи = row_sha строки паспорта (меняется строка -> новая ревизия). value/effort — эвристика по типу/статусу (см. индекс).
"""
from __future__ import annotations
from typing import Optional, Iterable
from ..common import atomic_write_json, state_dir, now, Hold
from ..orch.taskadmin import TaskAdmin
from . import index


def ingest(admin: TaskAdmin, types: Optional[Iterable[str]] = None, limit: Optional[int] = None, path=None) -> dict:
    dec = index.decisions()
    recs = {k: index.effective(r, dec) for k, r in index.load(path).items()}    # решения владельца по группам CLARIFY (подписанные)
    want = set(types) if types else None
    build = [r for r in recs.values() if r["disposition"] == "BUILD" and (want is None or r["type"] in want)]
    build.sort(key=lambda r: (-r["value"], r["id"]))
    if limit is not None:
        build = build[:limit]
    added = admin.add_many((r["id"], r["row_sha"], r["value"], r["effort"], "") for r in build)
    rest: dict = {}
    for r in recs.values():
        if r["disposition"] != "BUILD":
            rest.setdefault(r["disposition"], []).append(r["id"])
    atomic_write_json(state_dir() / "passport_dispositions.json", {
        "ts": now(), "note": "не в очереди строителей; решения/уточнения — владельцу",
        "counts": {k: len(v) for k, v in rest.items()}, "ids": {k: sorted(v)[:500] for k, v in rest.items() if k in ("OWNER", "CLARIFY", "PROTECTED")},
        "models": sorted(r["id"] for r in recs.values() if r["disposition"] == "MODEL")})
    return {"queued_new": added, "build_total": len(build), "not_queued": {k: len(v) for k, v in rest.items()}}


def make_card_fn(path=None):
    """card_fn для NoxLoop: task_id -> карточка паспорта (или {} для не-паспортных ID)."""
    def fn(task_id: str) -> dict:
        try:
            return index.card_for(task_id, path)
        except Hold:
            return {}          # не паспортный/не BUILD ID -> общий путь A/B
    return fn
