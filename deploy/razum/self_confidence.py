# -*- coding: utf-8 -*-
"""Лёгкий прокси семантической энтропии: «насколько устойчив мой вывод?». stdlib, без доступа к скрытым слоям.
Берём k вариантов ответа (сэмплы модели), кластеризуем по смыслу (лексическое согласие + учёт отрицаний/чисел),
считаем энтропию по массам кластеров. Полный Semantic Entropy Probe (скрытые состояния + обучение RU/ES) — HOLD."""
import re, math
_NEG = {"не", "нет", "ни", "no", "not", "never", "без", "cannot", "нельзя", "nt", "невозможно", "никогда", "никак", "нигде",
        "неверно", "неправда", "ложь", "false", "incorrect", "wrong", "impossible", "нету", "отсутствует", "запрещено"}
_STOP = {"и", "в", "на", "с", "по", "а", "но", "что", "это", "the", "a", "an", "is", "of", "to", "and", "or", "it", "к", "я", "да", "yes"}
_NUMW = {"ноль": "0", "один": "1", "одна": "1", "два": "2", "две": "2", "три": "3", "четыре": "4", "пять": "5", "шесть": "6", "семь": "7",
         "восемь": "8", "девять": "9", "десять": "10", "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
         "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10"}

def _feat(s):
    s = re.sub(r"(?<=\d)[,.](?=\d)", ".", (s or "").lower().replace("n't", " nt").replace("’t", " nt"))   # 3,5 -> 3.5; don't -> do nt
    toks = re.findall(r"\d+(?:\.\d+)?|\w+", s)
    # полярность: ЕСТЬ ли отрицание (не чётность: «не нужно» != «нужно», а «нельзя не» редкость)
    neg = 1 if any(t in _NEG for t in toks) else 0
    nums = frozenset(_NUMW.get(t, t) for t in toks if t in _NUMW or re.fullmatch(r"\d+(?:\.\d+)?", t))
    words = frozenset(t for t in toks if t not in _STOP and t not in _NEG and t not in nums and t not in _NUMW)
    return words, neg, nums

def _overlap(wa, wb):
    return len(wa & wb) / max(1, len(wa | wb)) if (wa or wb) else 1.0

def agree(a, b, thr=0.5):
    """Эквивалентны ли по смыслу: достаточное пересечение слов, одинаковая полярность и ТЕ ЖЕ числа (если они есть у обоих или у одного)."""
    wa, na, ma = _feat(a); wb, nb, mb = _feat(b)
    if na != nb or ma != mb: return False
    return _overlap(wa, wb) >= thr

def contradicts(a, b, thr=0.3):
    """Про то же (слова пересекаются), но полярность или числа разные -> противоречие."""
    wa, na, ma = _feat(a); wb, nb, mb = _feat(b)
    return _overlap(wa, wb) >= thr and (na != nb or ma != mb)

def cluster(answers, thr=0.5):
    cl = []
    for a in answers:
        for c in cl:
            if agree(c[0], a, thr): c.append(a); break
        else: cl.append([a])
    return cl

def semantic_entropy(answers, thr=0.5):
    """{entropy, normalized(0..1), confidence(=1-normalized), clusters, label}. <2 вариантов — честно 'unknown'."""
    answers = [a for a in (answers or []) if a and a.strip()]
    if len(answers) < 2:
        return {"entropy": None, "normalized": None, "confidence": None, "clusters": len(answers), "label": "unknown"}
    cl = cluster(answers, thr); n = len(answers)
    h = -sum(len(c) / n * math.log(len(c) / n) for c in cl)
    norm = h / math.log(n)
    conf = round(1 - norm, 3)
    return {"entropy": round(h, 3), "normalized": round(norm, 3), "confidence": conf, "clusters": len(cl),
            "label": "robust" if conf >= 0.8 else "shaky" if conf >= 0.4 else "unreliable"}

def sample_answers(ask_fn, messages, k=4, temp=0.8, max_tokens=300):
    """Собрать k вариантов через ask_fn(who, messages, max_tokens=, temp=) (как common.ask). Только по запросу вызывающего."""
    out = []
    for _ in range(k):
        try:
            r = ask_fn("ctx", messages, max_tokens=max_tokens, temp=temp)
            if r: out.append(r)
        except Exception: pass
    return out
