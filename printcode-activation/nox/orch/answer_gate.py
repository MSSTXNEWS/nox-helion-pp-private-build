"""Шлюз качества ответа сборщика (CAN-CASC-016): структура «Ответ / Что ещё стоит запросить / Следующий шаг»,
покрытие утверждений опорой, >=2 документов при >=2 релевантных, наличие уверенности. Детерминированно; один ремонт."""
from __future__ import annotations
import re

SECTIONS = ("Ответ", "Что ещё стоит запросить", "Следующий шаг")
_MARK = re.compile(r"\[([A-Z]\d+)\]")


def check(answer: str, support: list, confidence: dict | None, n_relevant_docs: int = 0) -> dict:
    a = answer or ""; miss = [x for x in SECTIONS if x.lower() not in a.lower()]
    used = set(_MARK.findall(a)); known = {x["marker"] for x in support}; docs_cited = {m for m in used if any(x["marker"] == m and x["kind"] == "doc" for x in support)}
    sents = [x for x in re.split(r"(?<=[.!?])\s+", a) if len(x) > 40]; grounded = sum(1 for x in sents if _MARK.search(x)); cov = (grounded / len(sents)) if sents else 0.0
    issues = [f"НЕТ_РАЗДЕЛА:{m}" for m in miss]
    if n_relevant_docs >= 2 and len(docs_cited) < 2: issues.append("МАЛО_ДОКУМЕНТОВ:нужно>=2")
    if sents and cov < 0.5: issues.append(f"ПОКРЫТИЕ_ОПОРОЙ:{round(cov, 2)}<0.5")
    if not confidence or confidence.get("label") is None: issues.append("НЕТ_УВЕРЕННОСТИ")
    return {"ok": not issues, "issues": issues, "coverage": round(cov, 2), "docs_cited": len(docs_cited), "sections_missing": miss}


def repair_prompt(res: dict) -> str:
    return "Исправь ответ: " + "; ".join(res["issues"]) + ". Формат: «Ответ», «Что ещё стоит запросить», «Следующий шаг»; каждое утверждение с маркером [S#]/[W#]/[D#]; неизвестное — UNKNOWN; указать уверенность."
