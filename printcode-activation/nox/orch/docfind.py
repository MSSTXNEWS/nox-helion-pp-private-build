"""Точный поиск документа с провенансом (бенчмарк качества ответа, CAN-CASC-015).
Источники ВНЕДРЯЮТСЯ (почта/клиника/диск/S03) — модуль сам ничего не читает из сети. Нет данных -> честный HOLD.
Метаданные кандидата: source, doc_date, received_date, version (original|corrected|copy). Скоринг детерминированный.
Чувствительное содержимое не сохраняется: наружу — только метаданные + короткий фрагмент (<=160 симв.), в память не пишется."""
from __future__ import annotations
import re
from typing import Callable, Iterable, Optional
from ..common import sha256_text

VERSION_RANK = {"corrected": 3, "original": 2, "copy": 1}
_W = re.compile(r"\w{3,}", re.U)


def _tok(t: str) -> set: return {w.lower() for w in _W.findall(t or "")}


def find(query: str, sources: Optional[Iterable[Callable[[str], list]]], want: Optional[dict] = None, limit: int = 5) -> dict:
    """sources: вызываемые (query)->[{id,source,title,text,doc_date,received_date,version}]. want: {source,doc_date,version}."""
    srcs = list(sources or [])
    if not srcs: return {"status": "HOLD", "reason": "HOLD_NO_DOCUMENT_SOURCES", "candidates": [], "chosen": None, "ambiguous": False}
    q = _tok(query); want = want or {}; cands = []
    for fn in srcs:
        for d in (fn(query) or []):
            t = _tok(str(d.get("title", "")) + " " + str(d.get("text", ""))); ov = len(q & t) / max(1, len(q))
            feats = {"overlap": round(ov, 3), "version": d.get("version") or "unknown", "source_match": bool(want.get("source")) and d.get("source") == want.get("source"),
                     "date_match": bool(want.get("doc_date")) and d.get("doc_date") == want.get("doc_date")}
            score = ov + 0.15 * VERSION_RANK.get(feats["version"], 0) / 3 + (0.2 if feats["source_match"] else 0) + (0.2 if feats["date_match"] else 0)
            cands.append({"id": str(d.get("id", "")), "source": d.get("source"), "doc_date": d.get("doc_date"), "received_date": d.get("received_date"), "version": feats["version"],
                          "title": str(d.get("title", ""))[:120], "snippet": str(d.get("text", ""))[:160], "sha": sha256_text(str(d.get("text", "")))[:16], "features": feats, "score": round(score, 3)})
    if not cands: return {"status": "HOLD", "reason": "HOLD_NO_MATCHING_DOCUMENT", "candidates": [], "chosen": None, "ambiguous": False}
    cands.sort(key=lambda c: (-c["score"], c["id"])); top = cands[:limit]
    amb = len(top) > 1 and (top[0]["score"] - top[1]["score"]) < 0.1
    why = [k for k in ("source_match", "date_match") if top[0]["features"][k]] + ([f"version:{top[0]['version']}"] if top[0]["version"] != "unknown" else []) + [f"overlap:{top[0]['features']['overlap']}"]
    return {"status": "FOUND", "reason": None, "candidates": top, "chosen": top[0]["id"], "chosen_because": why, "ambiguous": amb,
            "note": "несколько близких кандидатов — показаны все, выбран по признакам (версия/источник/дата); проверьте владельцем" if amb else None}


def as_support(res: dict, start: int = 1) -> list:
    """Кандидаты -> опоры для провенанса (kind=doc, маркер D#)."""
    return [{"marker": f"D{start + i}", "kind": "doc", "core": "docs", "key": c["id"], "sha": c["sha"], "retrieved_at": c.get("received_date"), "title": c["title"],
             "source": c["source"], "doc_date": c["doc_date"], "received_date": c["received_date"], "version": c["version"]} for i, c in enumerate(res.get("candidates") or [])]
