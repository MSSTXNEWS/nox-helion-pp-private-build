# -*- coding: utf-8 -*-
"""NX10-RZN-001 (канон v10, стр.1150-1152): НЕЗАВИСИМОСТЬ ИСТОЧНИКОВ + СОХРАНЕНИЕ ВОЗРАЖЕНИЯ. Только stdlib.
Веса, не промпты: цитирование/деривация определяется по весам ролей — NLI (entailment B->A, роль nli) и эмбеддингам
(роль embed/reranker из topology) — плюс структурные признаки (общие числа-факты, маркеры «по данным/как сообщает/перевод»).
Нет модели роли -> ступень честно помечается HOLD:heuristic (маркеры+числа+Jaccard), свод не падает.
Пример канона: A сообщает 42, B цитирует A, C переводит B, D подтверждает 42 независимо ->
независимых оснований ДВА (A и D); B и C восходят к A (цепочки C<-B<-A)."""
import re

NUM_RE = re.compile(r"\d{1,3}(?:[  ]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?")
MARK_RE = re.compile(r"по данным|согласно|как сообща|как пишет|как отмеча|цитир|ссыла|со ссылкой|перевод|переведен|пересказ|"
                     r"пересказыва|повторя|воспроизвод|according to|as reported|reports? that|cites?\b|citing|quoting|"
                     r"translation of|translated from|paraphras|retell|per\b", re.I)
STOP = set("это как что для при или the and with that from был была были есть будет равно равен ответ составляет".split())
SIM_COPY, SIM_TRANS, ENT_THR = 0.90, 0.80, 0.70

def _norm_num(s):
    s = re.sub(r"[  ]", "", s).replace(",", ".")
    return s[:-2] if s.endswith(".0") else s

def numbers(text):
    return {_norm_num(m.group()) for m in NUM_RE.finditer(text)}

def claims(text):
    """[(value, контекст-слова)] — контекст = содержательные слова (>=4 букв) в окне 4 до / 2 после числа."""
    out = []
    for m in NUM_RE.finditer(text):
        before = re.findall(r"\w+", text[:m.start()].lower())[-4:]
        after = re.findall(r"\w+", text[m.end():].lower())[:2]
        ctx = {w for w in before + after if len(w) >= 4 and w not in STOP and not w.isdigit()}
        out.append((_norm_num(m.group()), ctx))
    return out

def _jacc(a, b):
    A, B = set(re.findall(r"\w+", a.lower())), set(re.findall(r"\w+", b.lower()))
    return len(A & B) / max(1, len(A | B))

def _cyr(t):
    l = [c for c in t if c.isalpha()]
    return sum("а" <= c.lower() <= "я" or c.lower() == "ё" for c in l) / max(1, len(l))

def _name_in(name, sent):
    return re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", sent, re.I) is not None

def _name_ref(child, parent_name):
    """Предложение child содержит маркер цитирования И имя parent."""
    for sent in re.split(r"(?<=[.!?\n])\s+", child):
        if MARK_RE.search(sent) and _name_in(parent_name, sent):
            return True
    return False

def _cos(a, b): return sum(x * y for x, y in zip(a, b))

def analyze(names, texts, embed=None, nli_entail=None):
    """names/texts — кандидаты свода. embed(texts)->(vecs,name)|None; nli_entail([(premise,hypothesis)])->[p_entail]|None.
    -> dict(tag, edges, clusters, claims, dissent). Сам ничего не генерирует."""
    n = len(texts)
    nums = [numbers(t) for t in texts]
    em = embed(texts) if (embed and n > 1) else None
    vec = em[0] if em else None
    pairs = [(i, j) for i in range(n) for j in range(n) if i != j and nums[i] & nums[j]]
    ent = {}
    if nli_entail and pairs:
        r = nli_entail([(texts[j][:600], texts[i][:600]) for i, j in pairs])   # premise=parent j, hyp=child i: «i следует из j»
        if r: ent = dict(zip(pairs, r))
    tag = ("embed:" + em[1] if em else "HOLD:jaccard") + "+" + ("nli" if ent else "HOLD:no-nli")
    sim = lambda i, j: _cos(vec[i], vec[j]) if vec is not None else _jacc(texts[i], texts[j])
    mark = [bool(MARK_RE.search(t)) for t in texts]
    edges = {}   # child -> (parent, reason)
    def link(c, p, why):
        if c != p and c not in edges: edges[c] = (p, why)
    for i, j in pairs:                       # i — возможный потомок, j — родитель (общие факты есть)
        s = sim(i, j); e = ent.get((i, j)); e_back = ent.get((j, i))
        if _name_ref(texts[i], names[j]):
            link(i, j, "явная ссылка")
        elif mark[i] and not mark[j] and (e is not None and e >= ENT_THR and (e_back is None or e_back < e)
                                           or (vec is None and s >= 0.5) or (vec is not None and s >= SIM_COPY - 0.1)):
            link(i, j, "маркер цитирования+сходство")
        elif vec is not None and s >= SIM_TRANS and abs(_cyr(texts[i]) - _cyr(texts[j])) > 0.6 and i > j:
            link(i, j, "перевод/пересказ")
        elif ((vec is not None and s >= SIM_COPY) or (vec is None and s >= 0.6)) and i > j and not _name_ref(texts[j], names[i]):
            link(i, j, "почти копия")        # недирективно: родитель = более раннее
    # компоненты и цепочки
    comp = list(range(n))
    def find(x):
        while comp[x] != x: comp[x] = comp[comp[x]]; x = comp[x]
        return x
    for c, (p, _) in edges.items(): comp[find(c)] = find(p)
    def chain(i):
        out, seen = [i], {i}
        while out[-1] in edges and edges[out[-1]][0] not in seen:
            out.append(edges[out[-1]][0]); seen.add(out[-1])
        return out
    def rootless(i):   # цепочка замкнулась в цикл (E цитирует F, F цитирует E): настоящего первоисточника нет
        c = chain(i); return c[-1] in edges
    groups = {}
    for i in range(n): groups.setdefault(find(i), []).append(i)
    clusters = []
    for m in groups.values():
        rl = all(rootless(i) for i in m) and any(i in edges for i in m)
        clusters.append({"origin": None if rl else names[chain(m[0])[-1]], "members": [names[i] for i in m],
                         "n_roots": 0 if rl else 1, "status": "происхождение не установлено" if rl else ("корень установлен" if len(m) > 1 else "одиночный источник"),
                         "chains": [" <- ".join(names[k] for k in chain(i)) + f" ({edges[i][1]})" for i in m if i in edges]})
    # claims: значения, по которым есть согласие >=2 кандидатов или конфликт
    sup = {}
    for i in range(n):
        for v in nums[i]: sup.setdefault(v, []).append(i)
    def grounds(idx):
        return sorted({chain(i)[-1] for i in idx if not rootless(i)})
    dissent, in_conflict = _dissent(names, texts, nums, grounds, sup)
    for d in dissent:
        for v in d["variants"]: in_conflict.add(v["value"])
    out_claims = []
    for v, idx in sup.items():
        if len(idx) < 2 and v not in in_conflict: continue
        g = grounds(idx); derived = [names[i] for i in idx if i in edges]
        cl = {"value": v, "supporters": [names[i] for i in idx], "independent": [names[k] for k in g],
              "n_independent": len(g), "derived": derived, "closed": len(g) >= 2}
        cl["rootless"] = [names[i] for i in idx if rootless(i)]
        cl["verdict"] = ("происхождение не установлено: 0 подтверждённых корней (" + ", ".join(cl["rootless"]) + " цитируют друг друга)") if not g and cl["rootless"] else (f"закрыт: {len(g)} независимых основания ({', '.join(cl['independent'])})" +
                         (f"; {', '.join(derived)} восходят к основаниям выше" if derived else "")) if cl["closed"] else \
                        "одно основание, нужна проверка" + (f" ({', '.join(cl['independent'])}; {', '.join(derived)} лишь повторяют)" if derived else "")
        out_claims.append(cl)
    return {"tag": tag, "edges": {names[c]: {"parent": names[p], "why": w} for c, (p, w) in edges.items()},
            "clusters": clusters, "claims": out_claims, "dissent": dissent}

def _dissent(names, texts, nums, grounds, sup):
    """Расхождения: числа с пересекающимся контекстом, но разными значениями (27 vs 99). Варианты НЕ усредняются.
    Фолбэк: у каждого кандидата ровно одно число и наборы не пересекаются -> тоже расхождение (слабое)."""
    n = len(texts); cl = [claims(t) for t in texts]
    items = [(i, v, c) for i in range(n) for v, c in cl[i]]
    par = list(range(len(items)))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            if items[a][0] != items[b][0] and items[a][2] & items[b][2]: par[f(a)] = f(b)
    slots = {}
    for k in range(len(items)): slots.setdefault(f(k), []).append(items[k])
    res, seen = [], set()
    for its in slots.values():
        vals = {v for _, v, _ in its}
        if len(vals) < 2: continue
        # значение, которое есть у всех участвующих кандидатов, расхождением не считаем
        res.append(its); seen |= vals
    weak = False
    if not res and n >= 2 and all(len(x) == 1 for x in nums) and len(set().union(*nums)) == n:
        res.append([(i, next(iter(nums[i])), set()) for i in range(n)]); weak = True
    out = []
    for its in res:
        by = {}
        for i, v, _ in its: by.setdefault(v, set()).add(i)
        variants = [{"value": v, "supporters": [names[i] for i in sorted(s)], "n_independent": len(grounds(sorted(s)))}
                    for v, s in sorted(by.items(), key=lambda kv: -len(kv[1]))]
        out.append({"slot": " ".join(sorted({w for _, _, c in its for w in c}))[:60] or "ответ", "weak": weak, "variants": variants})
    return out, set()

def prompt_note(prov):
    """Текст для финального голоса NOX: что показать (без усреднения)."""
    lines = []
    for d in prov["dissent"]:
        vs = "; ".join(f"{v['value']} (кандидаты: {', '.join(v['supporters'])}; независимых оснований: {v['n_independent']})" for v in d["variants"])
        lines.append(f"РАСХОЖДЕНИЕ [{d['slot']}]: {vs}. Покажи ВСЕ варианты, не усредняй, не выбрасывай меньшинство; скажи, у кого больше независимых оснований.")
    for c in prov["claims"]:
        lines.append(f"ФАКТ {c['value']}: {c['verdict']}.")
    for k in prov["clusters"]:
        if k["chains"]: lines.append("ЦЕПОЧКИ ДЕРИВАЦИИ: " + "; ".join(k["chains"]))
    if any(not c["closed"] for c in prov["claims"]): lines.append("Факты с одним основанием не утверждай как закрытые.")
    return "\n".join(lines)

def ensure_in_final(final, prov):
    """Детерминированная гарантия: каждый вариант расхождения и вердикты оснований присутствуют в ответе."""
    final = final or ""; add = []
    for d in prov["dissent"]:
        miss = [v for v in d["variants"] if v["value"] not in numbers(final)]
        if miss:
            add.append("Особое мнение (" + d["slot"] + "): " + "; ".join(
                f"{v['value']} — {', '.join(v['supporters'])}, независимых оснований: {v['n_independent']}" for v in d["variants"]))
    for c in prov["claims"]:
        add.append(f"Основания для {c['value']}: {c['verdict']}.")
    for k in prov["clusters"]:
        if k["chains"]: add.append("Происхождение: " + "; ".join(k["chains"]) + ".")
    return final + ("\n\n" + "\n".join(add) if add else ""), bool(add)
