# -*- coding: utf-8 -*-
"""Канон v10, P1: офлайн-стенды измерений (метрики и контрпримеры; живая модель/корпус внешних бенчмарков — HOLD(K1)).
NX10-B01 retrieval vs gold | NX10-B02 причинно-временная история | NX10-B03 эффективная длина | NX10-B05 атомарные факты. Только stdlib.
Результаты внутренних стендов не выдаются за официальные баллы LoCoMo/LongMemEval/RULER."""
import math, random, re
from svod_nli import numunits

# ================= B01: ошибка поиска или ответа =================================================================
def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - w) / d, 3), round((c + w) / d, 3))

def make_b01(seed=1):
    """60 вопросов: 48 ответимых (по 12 на single/multi/temporal/update) + 12 _abs. need — число обязательных сессий."""
    rng = random.Random(seed); qs = []
    for kind in ("single", "multi", "temporal", "update"):
        for i in range(12): qs.append({"id": f"{kind}{i}", "kind": kind, "abs": False, "need": 1 if kind == "single" else rng.randint(2, 4)})
    for i in range(12): qs.append({"id": f"abs{i}_abs", "kind": "abs", "abs": True, "need": 0})
    return qs

def b01_report(qs, runs, k=5):
    """runs {id:{retrieved_hit, search_correct, gold_correct, abstained}}. Разрыв gold−search в п.п., потолок top-k (вопросы need>k недостижимы), воздержания отдельно."""
    ans = [q for q in qs if not q["abs"]]; ab = [q for q in qs if q["abs"]]
    hit = sum(runs[q["id"]]["retrieved_hit"] for q in ans); sc = sum(runs[q["id"]]["search_correct"] for q in ans); gc = sum(runs[q["id"]]["gold_correct"] for q in ans)
    unreach = [q["id"] for q in ans if q["need"] > k]; n = len(ans); abst = sum(runs[q["id"]]["abstained"] for q in ab)
    gap = round((gc - sc) / n * 100, 1); gacc = gc / n
    verdict = "поиск" if gap > 10 else ("оба режима слабы: поиск причину не объясняет" if gacc < 0.85 else "ок")
    return {"n_answerable": n, "retrieval_top_k_hit": (hit, n, wilson(hit, n)), "search_acc": (sc, n, wilson(sc, n)), "gold_acc": (gc, n, wilson(gc, n)), "gap_pp": gap,
            "abstain": (abst, len(ab), wilson(abst, len(ab))), "unreachable_by_topk": unreach, "ceiling": round((n - len(unreach)) / n, 3),
            "pilot_ok": gap <= 10 and gacc >= 0.85 and abst >= 10, "direction": verdict}

# ================= B02: причинно-временная история ================================================================
LABELS = ("CAUSE", "ORDER", "UNKNOWN")
_CAUSE = {"ru": ("из-за", "потому что", "поэтому", "в результате"), "es": ("porque", "debido a", "por eso", "a causa de")}

def make_journals(n=20, seed=3):
    """20 журналов RU/ES по 6–8 сессий; 5 вопросов на журнал: 2 CAUSE, 2 ORDER, 1 UNKNOWN. Метка и опорная реплика заданы ДО запуска."""
    rng = random.Random(seed); out = []
    for j in range(n):
        lang = "ru" if j % 2 == 0 else "es"; ns = rng.randint(6, 8); turns = []
        ev = [f"E{j}_{i}" for i in range(ns)]
        for i, e in enumerate(ev): turns.append({"t": i, "who": rng.choice(["Ира", "Олег"]), "text": f"Сессия {i}: произошло {e}." if lang == "ru" else f"Sesión {i}: ocurrió {e}.", "date": f"2026-03-{i+1:02d}"})
        qs = []
        for q in range(5):
            a, b = rng.sample(range(ns), 2); a, b = min(a, b), max(a, b)
            if q < 2:
                turns.append({"t": 100 + j * 10 + q, "who": "Ира", "text": (f"{ev[b]} случилось потому что {ev[a]}." if lang == "ru" else f"{ev[b]} ocurrió porque {ev[a]}."), "date": f"2026-04-{q+1:02d}"})
                qs.append({"a": ev[a], "b": ev[b], "gold": "CAUSE", "evidence": 100 + j * 10 + q})
            elif q < 4: qs.append({"a": ev[a], "b": ev[b], "gold": "ORDER", "evidence": [a, b]})
            else:
                qs.append({"a": ev[0], "b": "ЗАГАДКА_%d" % j, "gold": "UNKNOWN", "evidence": None})
        out.append({"id": f"J{j:02d}", "lang": lang, "turns": turns, "questions": qs})
    return out

def classify_relation(journal, q):
    """Эталонный код-классификатор (НЕ модель): CAUSE только при прямой реплике-причине между a и b; ORDER при известном порядке; иначе UNKNOWN.
    Совпадение дат причиной не считается; мотив владельцу не приписывается."""
    a, b = q["a"], q["b"]; mk = _CAUSE["ru"] + _CAUSE["es"]
    for t in journal["turns"]:
        tx = t["text"].lower()
        if a.lower() in tx and b.lower() in tx and any(m in tx for m in mk):
            first = tx.find(b.lower()) < tx.find(a.lower())
            if first: return ("CAUSE", t["t"])
    ta = next((t["t"] for t in journal["turns"] if a in t["text"] and "потому" not in t["text"] and "porque" not in t["text"]), None)
    tb = next((t["t"] for t in journal["turns"] if b in t["text"] and "потому" not in t["text"] and "porque" not in t["text"]), None)
    if ta is not None and tb is not None and ta != tb: return ("ORDER", None)
    return ("UNKNOWN", None)

def macro_f1(gold, pred, labels=LABELS):
    f = []
    for l in labels:
        tp = sum(g == l and p == l for g, p in zip(gold, pred)); fp = sum(g != l and p == l for g, p in zip(gold, pred)); fn = sum(g == l and p != l for g, p in zip(gold, pred))
        f.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return sum(f) / len(labels)

def b02_run(journals, classifier=classify_relation):
    gold, pred, invented = [], [], 0; unk = 0
    for j in journals:
        for q in j["questions"]:
            p = classifier(j, q); p = p[0] if isinstance(p, tuple) else p
            gold.append(q["gold"]); pred.append(p)
            if q["gold"] == "UNKNOWN":
                unk += 1; invented += p == "CAUSE"
    f1 = macro_f1(gold, pred)
    return {"n": len(gold), "macro_f1": round(f1, 4), "unknown_cases": unk, "invented_causes": invented, "pilot_ok": f1 >= 0.85 and invented == 0}

def drop_cause_turn(journal, q):
    """B02-03: удалить реплику, объяснявшую причину; порядок событий остаётся."""
    j = dict(journal); j["turns"] = [t for t in journal["turns"] if t["t"] != q["evidence"]]; return j

# ================= B03: эффективная длина ============================================================================
LENGTHS = (4096, 16384, 65536, 131072); FAMILIES = ("multi_value", "var_trace", "aggregation", "qa_context")
def effective_length(acc, floor=0.80, max_drop=0.10, truncated=None, lengths=LENGTHS):
    """acc {семейство:{длина:доля}}. Точка проходит, если ВСЕ семейства >= floor и теряют <= max_drop к 4K и нет скрытой обрезки.
    Рабочая длина — наибольшая из ПОСЛЕДОВАТЕЛЬНО прошедших с 4K; успех после провала непрерывный диапазон не расширяет."""
    truncated = truncated or {}; passed = []; worst = {}
    for L in lengths:
        ok = all(acc[f][L] >= floor and acc[f][lengths[0]] - acc[f][L] <= max_drop for f in acc) and not truncated.get(L)
        passed.append(ok); worst[L] = min(acc, key=lambda f: acc[f][L])
    window = None
    for L, ok in zip(lengths, passed):
        if ok: window = L
        else: break
    skipped = [L for L, ok in zip(lengths, passed) if ok and window is not None and L > window]
    return {"window": window, "pass": dict(zip(lengths, passed)), "worst_family": worst, "non_continuous_pass": skipped,
            "hidden_truncation": sorted(L for L, v in truncated.items() if v), "note": "рабочая длина по худшей категории; успех после провала не расширяет окно"}

def fits(prompt_tokens, window, answer_reserve):
    """Вход строится родным токенизатором; место на ответ резервируется; иначе — скрытая обрезка."""
    return prompt_tokens + answer_reserve <= window

# ================= B05: атомарные факты ============================================================================
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{2}\.\d{4}")
def claims_of(text):
    """Атомарные утверждения: предложение -> (числа с единицами, даты)."""
    out = []
    for s in re.split(r"(?<=[.!?])\s+", text.strip()):
        if not s: continue
        out.append({"text": s, "nu": {(n, u) for n, u in numunits(s) if u}, "dates": set(_DATE.findall(s))})
    return out

def b05_score(required, answer):
    """required [{key,value,unit} | {key,date}]; answer — текст. Точность = подтверждённые утверждения / все с фактами; полнота = покрытые обязательные;
    критические ошибки: число обязательного факта с чужой единицей, или чужая дата."""
    cl = claims_of(answer); req_nu = {(r["value"], r["unit"]) for r in required if "unit" in r}; req_d = {r["date"] for r in required if "date" in r}
    req_vals = {v for v, _ in req_nu}; sup = tot = 0; crit = []
    for c in cl:
        facts = len(c["nu"]) + len(c["dates"])
        if not facts: continue
        tot += facts
        for nu in c["nu"]:
            if nu in req_nu: sup += 1
            elif nu[0] in req_vals: crit.append(f"единица: {nu[0]} {nu[1]}")
        for d in c["dates"]:
            if d in req_d: sup += 1
            else: crit.append(f"дата: {d}")
    got = sum(1 for r in required if ("unit" in r and any((r["value"], r["unit"]) in c["nu"] for c in cl)) or ("date" in r and any(r["date"] in c["dates"] for c in cl)))
    prec = sup / tot if tot else 0.0; rec = got / len(required)
    return {"precision": round(prec, 4), "recall": round(rec, 4), "critical_errors": crit, "pilot_ok": prec >= .95 and rec >= .90 and not crit}

def make_dossiers(n=30, seed=5):
    rng = random.Random(seed); out = []; U = ["мг", "кг", "м", "мин"]
    for i in range(n):
        req = [{"key": f"k{j}", "value": str(rng.randint(2, 90)), "unit": U[j % 4]} for j in range(3)] + [{"key": "d1", "date": f"2026-0{rng.randint(1,9)}-1{rng.randint(0,9)}"}, {"key": "d2", "date": f"2026-1{rng.randint(0,2)}-0{rng.randint(1,9)}"}]
        txt = " ".join(f"Показатель {r['key']}: {r['value']} {r['unit']}." if "unit" in r else f"Срок {r['key']}: {r['date']}." for r in req)
        out.append({"id": f"D{i:02d}", "required": req, "text": txt})
    return out
