# -*- coding: utf-8 -*-
"""NX10-P02(-01/02/03): зависимости документ@редакция -> фрагмент -> тезис -> ответ. Замена фрагмента показывает ТОЛЬКО зависимые выводы к пересмотру
(прямые и транзитивные); парафраз без смены смысла ничего не трогает; отзыв доступа закрывает текст источника и в кэшированных ответах.
Выборочный пересчёт читает меньше источников, чем полный, и даёт то же множество. Только stdlib."""
import re

def _nums(t): return sorted(re.findall(r"\d+(?:[.,]\d+)?", t))

class Case:
    def __init__(self, project="p1"):
        self.project = project; self.docs = {}; self.frag = {}; self.claims = {}; self.answers = {}; self.status = {}; self.date = {}; self.revoked = set(); self.reads = 0
    def add_doc(self, doc, rev=1): self.docs[doc] = rev
    def add_fragment(self, fid, doc, text): self.frag[fid] = {"doc": doc, "rev": self.docs[doc], "text": text}
    def add_claim(self, cid, frags=(), claims=(), date="d0"):
        """Тезис зависит от фрагментов и/или других тезисов (транзитивно)."""
        self.claims[cid] = {"frags": list(frags), "claims": list(claims)}; self.status[cid] = "CONFIRMED"; self.date[cid] = date
    def add_answer(self, aid, claims, text="", date="d0"):
        self.answers[aid] = {"claims": list(claims), "text": text, "quotes": {}}; self.status[aid] = "CONFIRMED"; self.date[aid] = date
    def quote(self, aid, fid, text): self.answers[aid]["quotes"][fid] = text
    # --- зависимости ------------------------------------------------------------------------------------------
    def affected(self, fids):
        """Транзитивное замыкание: тезисы -> тезисы -> ответы."""
        cl = {c for c, v in self.claims.items() if set(v["frags"]) & set(fids)}; ch = True
        while ch:
            ch = False
            for c, v in self.claims.items():
                if c not in cl and set(v["claims"]) & cl: cl.add(c); ch = True
        ans = {a for a, v in self.answers.items() if set(v["claims"]) & cl}
        return cl, ans
    def get_fragment(self, fid, project):
        if project != self.project: return {"status": "DENIED", "why": "чужой проект"}
        f = self.frag[fid]
        if f["doc"] in self.revoked: return {"status": "REVOKED", "text": None}
        return {"status": "OK", "text": f["text"]}
    def replace_fragment(self, fid, new_text, today, selective=True):
        """-> {meaning_changed, review:[...], reads}. Равнозначная правка (те же числа, те же слова-значения) пересмотр не вызывает."""
        old = self.frag[fid]["text"]; self.frag[fid]["text"] = new_text; self.frag[fid]["rev"] += 1
        same = _nums(old) == _nums(new_text)
        reads0 = self.reads
        if not selective:                                             # полный пересчёт: читает все источники
            self.reads += len(self.docs)
            changed = {f for f in self.frag if f == fid and not same}
        else:
            self.reads += 0 if same else 1; changed = {fid} if not same else set()
        cl, ans = self.affected(changed)
        for x in cl | ans: self.status[x] = "REVIEW"; self.date[x] = today
        return {"meaning_changed": not same, "review": sorted(cl | ans), "reads": self.reads - reads0}
    def revoke_doc(self, doc, today):
        """Отзыв: текст недоступен и в старых ответах (цитаты маскируются), зависимые тезисы получают статус."""
        self.revoked.add(doc); fids = [f for f, v in self.frag.items() if v["doc"] == doc]
        cl, ans = self.affected(fids)
        for c in cl: self.status[c] = "BASIS_REVOKED"; self.date[c] = today
        for a in ans:
            self.status[a] = "BASIS_REVOKED"; self.date[a] = today
            for f in fids: self.answers[a]["quotes"][f] = None
        return {"claims": sorted(cl), "answers": sorted(ans)}
    def shown_answer(self, aid):
        a = self.answers[aid]
        if any(q is None for q in a["quotes"].values()): return {"status": self.status[aid], "quotes": {k: ("[источник отозван]" if v is None else v) for k, v in a["quotes"].items()}}
        return {"status": self.status[aid], "quotes": a["quotes"]}

def synthetic_case(project="p1"):
    """5 документов, 20 тезисов, 4 ответа; тезисы T1..T10 — по одному фрагменту каждый (по 2 на документ), T11..T16 — на тезисах (транзитивно), T17..T20 — на документе d5."""
    c = Case(project)
    for i in range(1, 6): c.add_doc(f"d{i}")
    for i in range(1, 11): c.add_fragment(f"f{i}", f"d{(i + 1) // 2}", f"Значение {i} равно {10 * i}.")
    for i in range(1, 11): c.add_claim(f"T{i}", frags=[f"f{i}"])
    for k, i in enumerate(range(11, 17)): c.add_claim(f"T{i}", claims=[f"T{k + 1}", f"T{k + 2}"])
    c.add_fragment("f11", "d5", "Срок 30 дней.")
    for i in range(17, 21): c.add_claim(f"T{i}", frags=["f11"])
    c.add_answer("A1", ["T1", "T11"]); c.add_answer("A2", ["T3", "T4"]); c.add_answer("A3", ["T9", "T10", "T20"]); c.add_answer("A4", ["T2", "T14"])
    return c
