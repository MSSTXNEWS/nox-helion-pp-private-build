"""CAN-BLK-031 EVAL_LEAKAGE: закрытый blind holdout, мутационные тесты, без подглядывания. Готовность: TL2 (K1: реальные наборы).

split(ids, holdout_frac, salt) — стабильное разбиение по sha256(salt|id): holdout определяется ID, а не порядком; salt хранит владелец.
assert_no_leak(train, holdout): пересечение по ID или по sha256 текста = Hold. mutation_check(evaluator, cases): оценщик должен ПРОВАЛИТЬ заведомо
испорченные ответы (мутанты) — иначе оценщик бесполезен (Hold EVALUATOR_ACCEPTS_MUTANT). Тексты holdout модели/строителям не отдаются: visible_to_builders()==[].
"""
from __future__ import annotations
from typing import Callable, Iterable
from ..common import Hold, sha256_text

def split(ids: Iterable[str], holdout_frac: float = 0.2, salt: str = "") -> tuple:
    if not salt: raise Hold("EVAL_SALT_REQUIRED")
    tr, ho = [], []
    for i in sorted(ids):
        (ho if int(sha256_text(salt + "|" + i)[:8], 16) / 0xFFFFFFFF < holdout_frac else tr).append(i)
    return tr, ho

def assert_no_leak(train_ids: Iterable[str], holdout_ids: Iterable[str], train_texts=(), holdout_texts=()) -> None:
    if set(train_ids) & set(holdout_ids): raise Hold("EVAL_LEAK_ID")
    if {sha256_text(t) for t in train_texts} & {sha256_text(t) for t in holdout_texts}: raise Hold("EVAL_LEAK_TEXT")

def mutation_check(evaluator: Callable[[str, str], bool], cases: Iterable[tuple]) -> dict:
    """cases: (prompt, good_answer, mutant_answer). evaluator(prompt, answer)->bool(принят). Хороший должен приниматься, мутант — нет."""
    bad_good = bad_mut = n = 0
    for p, good, mut in cases:
        n += 1
        if not evaluator(p, good): bad_good += 1
        if evaluator(p, mut): bad_mut += 1
    if bad_mut: raise Hold(f"EVALUATOR_ACCEPTS_MUTANT:{bad_mut}/{n}")
    return {"cases": n, "good_rejected": bad_good}

def visible_to_builders() -> list:
    return []          # holdout никогда не отдаётся строителям/моделям
