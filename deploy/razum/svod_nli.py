# -*- coding: utf-8 -*-
"""NX10-SVD-01/02/03 (канон v10): чистая логика свода вокруг NLI-роли (классификатор весов подставляется снаружи: scorer).
Только stdlib; torch/transformers тут не нужны -> всё проверяется синтетикой. Нет роли/метки неоднозначны -> HOLD, не выдумка."""
import math, re

# ---- SVD-01: метки классификатора -------------------------------------------------------------------------------
def normalize_id2label(id2label):
    """id2label: {0|'0': 'contradiction', ...}. -> ({int_idx: 'contradiction'|'neutral'|'entailment'}, None) либо (None, причина HOLD).
    Ключи приводятся к int ДО сравнения; LABEL_0..2 и любые неузнанные/дублирующиеся метки -> HOLD (смысл не угадываем)."""
    try: m = {int(k): str(v).strip().lower() for k, v in dict(id2label).items()}
    except Exception: return None, "HOLD:nli-id2label-unreadable"
    canon = {}
    for k, v in m.items():
        if v.startswith("contra"): canon[k] = "contradiction"
        elif v.startswith("entail"): canon[k] = "entailment"
        elif v.startswith("neutral"): canon[k] = "neutral"
        else: return None, "HOLD:nli-labels-unknown(" + ",".join(m.values()) + ")"
    vals = list(canon.values())
    if vals.count("contradiction") != 1 or vals.count("entailment") != 1: return None, "HOLD:nli-labels-ambiguous"
    return canon, None

def _finite(x): return isinstance(x, (int, float)) and math.isfinite(x)

def group_verbatim(names, texts):
    """SVD-02: дословно повторённые ответы (после схлопывания пробелов) -> одна группа с сохранением ВСЕХ имён.
    -> [{'text','names':[...],'idx':[...]}] в порядке первого появления."""
    key = lambda t: re.sub(r"\s+", " ", t.strip())
    g, order = {}, []
    for i, (n, t) in enumerate(zip(names, texts)):
        k = key(t)
        if k not in g: g[k] = {"text": t, "names": [], "idx": []}; order.append(k)
        g[k]["names"].append(n); g[k]["idx"].append(i)
    return [g[k] for k in order]

def nli_penalties(names, texts, scorer, id2label, thr=0.7):
    """scorer(premise, hypothesis) -> [p_label_0..]. Штраф i = число ДРУГИХ уникальных ответов j с P(contradiction)(i->j) > thr.
    Оба направления проверяются. Копии получают штраф группы и не меняют штраф других. Атомарно: любая ошибка/NaN/не-конечное
    значение -> все штрафы 0 и тег HOLD (частично принятого штрафа не остаётся). -> (penalties[len(texts)], tag, n_calls)."""
    n = len(texts); zero = [0] * n
    canon, why = normalize_id2label(id2label)
    if canon is None: return zero, why, 0
    ci = next(k for k, v in canon.items() if v == "contradiction")
    groups = group_verbatim(names, texts)
    pen_g = [0] * len(groups); calls = 0
    try:
        for a, ga in enumerate(groups):
            for b, gb in enumerate(groups):
                if a == b: continue
                p = scorer(ga["text"][:600], gb["text"][:600]); calls += 1
                v = p[ci]
                if not _finite(v): raise ValueError("nonfinite")
                if v > thr: pen_g[a] += 1
    except Exception as e:
        return zero, "HOLD:nli-error:" + type(e).__name__, calls     # аварийный выход: ни следа частичного штрафа
    out = [0] * n
    for g, pv in zip(groups, pen_g):
        for i in g["idx"]: out[i] = pv
    return out, "nli", calls

# ---- SVD-02: существенные различия (числа+единицы, отрицания) не схлопываются по близости слов -------------------
_NUM = r"\d+(?:[.,]\d+)?"
_UNIT = r"[a-zа-яёñáéíóú%°/²³]+"
NUMUNIT_RE = re.compile(rf"({_NUM})\s*({_UNIT})?", re.I)
NEG_RE = re.compile(r"(?<!\w)(не|нет|ни|никогда|без|не\s+будет|no|not|never|without|cannot|nunca|tampoco|sin|ni)(?!\w)|n't\b", re.I)

def numunits(text):
    out = set()
    for m in NUMUNIT_RE.finditer(text):
        num = m.group(1).replace(",", "."); num = num[:-2] if num.endswith(".0") else num
        u = (m.group(2) or "").lower()
        if u in ("и", "в", "на", "of", "and", "the", "a", "de", "y", "to", "is", "are"): u = ""   # служебное слово не единица
        out.add((num, u))
    return out

def neg_count(text): return len(NEG_RE.findall(text))

def materially_different(a, b):
    """True: тексты нельзя считать дублями даже при высокой близости слов (разные числа/единицы или разная полярность)."""
    if numunits(a) != numunits(b): return True
    return (neg_count(a) % 2) != (neg_count(b) % 2)

# ---- SVD-03: бюджет контекста тела не съедает возражение; отказ тела не выдаёт спорное за установленное ----------
def build_materials(names, texts, order_idx, prov, budget=6000, per=1800):
    """Материалы для тела: сначала по одному носителю КАЖДОГО варианта расхождения (меньшинство, пятое возражение), затем остальные
    по рангу, пока не кончился бюджет символов. -> (текст, [включённые индексы])."""
    must = []
    for d in prov.get("dissent", []):
        for v in d["variants"]:
            car = [i for i in order_idx if names[i] in v["supporters"]]
            if car and car[0] not in must: must.append(car[0])
    seq = must + [i for i in order_idx if i not in must]
    chosen, used = [], 0
    nmust = len(must) or 1
    share = max(300, min(per, budget // max(len(seq), 1)))
    for i in seq:
        cut = per if used + per <= budget else max(share, 300)
        piece = texts[i][:cut]
        if used + len(piece) > budget and i not in must: continue
        chosen.append(i); used += len(piece)
    mat = "\n\n".join(f"[Материал {k+1}: {names[i]}]\n{texts[i][:(per if used <= budget else share)]}" for k, i in enumerate(chosen))
    return mat, chosen

def unresolved_answer(prov, best_text):
    """Тело недоступно и есть расхождение: ничего из спорного не объявляется установленным. -> (text, tag)."""
    if not prov.get("dissent"): return best_text, "HOLD:body-down->best-of"
    lines = ["Тело (финальный голос) недоступно, поэтому спор не разрешён. Показываю все позиции без выбора:"]
    for d in prov["dissent"]:
        for v in d["variants"]:
            lines.append(f"— {v['value']}: {', '.join(v['supporters'])} (независимых оснований: {v['n_independent']})")
    lines.append("Итоговое значение НЕ установлено: HOLD:body-down->unresolved.")
    return "\n".join(lines), "HOLD:body-down->unresolved"
