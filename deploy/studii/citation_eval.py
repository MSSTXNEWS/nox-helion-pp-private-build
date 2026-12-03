# -*- coding: utf-8 -*-
"""NX10-B04 (+01/02/03): измерение поддержки ответа ссылками. Три показателя с разными знаменателями:
support = подтверждённые утверждения / все утверждения ответа; precision = уместные ссылки / все ссылки; coverage = найденные обязательные факты / все обязательные.
Пустой ответ даёт coverage=0 (рост за счёт пустых ответов невозможен). Подтверждение — лексическое (числа обязаны совпасть), без модели."""
import json, re
_n = lambda t: re.findall(r"[\wёñáéíóúü]+(?:[.,]\d+)?", (t or "").lower())
def nums(t): return set(re.findall(r"\d+(?:[.,]\d+)?", t or ""))
def supports(claim, passage, thr=0.6):
    """Фрагмент подтверждает утверждение: все числа утверждения есть во фрагменте и доля значимых слов >= thr."""
    if not nums(claim) <= nums(passage): return False
    cw = {w for w in _n(claim) if len(w) > 3 or w.isdigit()}
    return bool(cw) and len(cw & set(_n(passage))) / len(cw) >= thr
def make_fixture(n_q=40, claims_per_q=3, distractors=5):
    """Синтетический пилот: n_q вопросов (поровну ru/es), по claims_per_q фактов, по 5 правдоподобных нерелевантных фрагмента (тот же шаблон, другие числа)."""
    Q = []
    for i in range(n_q):
        lang = "ru" if i % 2 == 0 else "es"; facts = []; passages = {}
        for j in range(claims_per_q):
            v = 100 + i * 7 + j
            t = (f"Документ {i}: параметр {chr(97 + j)}{i} составляет {v} единиц в отчётном периоде." if lang == "ru"
                 else f"Documento {i}: el parámetro {chr(97 + j)}{i} asciende a {v} unidades en el periodo.")
            pid = f"S{i}-{j}"; passages[pid] = t; facts.append(dict(fact_id=f"F{i}-{j}", claim=t.split(": ", 1)[1], source=pid, required=True))
        D = {}
        for d in range(distractors):
            D[f"D{i}-{d}"] = passages[f"S{i}-0"].replace(str(100 + i * 7), str(900 + d))
        Q.append(dict(qid=f"Q{i}", lang=lang, facts=facts, passages=passages, distractors=D, disputed=[]))
    return Q
def score(question, answer):
    """answer = [{claim, cites:[passage_id]}]; ссылки разрешаются по passages+distractors вопроса."""
    P = {**question["passages"], **question["distractors"]}; req = question["facts"]
    cl = answer; sup = 0; cites = 0; good = 0; misses = []
    for a in cl:
        ok_any = False
        for c in a.get("cites", []):
            cites += 1; ok = c in P and supports(a["claim"], P[c])
            good += ok; ok_any |= ok
            if not ok: misses.append(dict(qid=question["qid"], claim=a["claim"], cite=c, fragment=P.get(c), kind="ссылка не подтверждает"))
        sup += ok_any
        if not a.get("cites"): misses.append(dict(qid=question["qid"], claim=a["claim"], cite=None, fragment=None, kind="без ссылки"))
    cov = sum(any(supports(f["claim"], a["claim"]) and f["source"] in a.get("cites", []) for a in cl) for f in req)
    return dict(support=(sup, len(cl)), precision=(good, cites), coverage=(cov, len(req)), misses=misses)
def aggregate(scores):
    r = {}
    for k in ("support", "precision", "coverage"):
        a = sum(s[k][0] for s in scores); b = sum(s[k][1] for s in scores); r[k] = dict(num=a, den=b, value=round(a / b, 4) if b else 0.0)
    r["misses"] = [m for s in scores for m in s["misses"]]
    r["pass"] = r["support"]["value"] >= .9 and r["precision"]["value"] >= .9 and r["coverage"]["value"] >= .85
    return r
def oracle_answer(q): return [dict(claim=f["claim"], cites=[f["source"]]) for f in q["facts"]]
def swap_to_similar(q, fact_idx=0):
    """NX10-B04-03: корректный фрагмент заменён тематически похожим, не подтверждающим число."""
    q2 = json.loads(json.dumps(q)); sid = q2["facts"][fact_idx]["source"]; did = sorted(q2["distractors"])[0]
    q2["passages"][sid] = q2["distractors"][did]; return q2
