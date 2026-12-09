"""IMP-MEM-015 + CAN-MECH hybrid retrieval with ACL revoke: интерфейс гибридного поиска BM25 + вектор + rerank. Готовность: TL1.

BM25 — своя компактная реализация (без зависимостей). Векторный поиск и reranker — ИНТЕРФЕЙСЫ (Protocol): реальные модели/эмбеддинги — K1/владелец
(миграция embedding 1024/2560 = CAN-RULE-033, TODO K1). Без вектора/реранкера поиск работает в честном degraded-режиме и ЯВНО сообщает об этом.
ACL: отозванный документ исключается ДО слияния (revoke действует сразу). Слияние: Reciprocal Rank Fusion.
"""
from __future__ import annotations
import math, re
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Optional, Protocol

_TOK = re.compile(r"\w+", re.U)

def tokenize(s: str) -> list:
    return [t.lower() for t in _TOK.findall(s or "")]


class VectorIndex(Protocol):
    def search(self, query: str, k: int) -> list: ...      # [(doc_id, score)]

class Reranker(Protocol):
    def rerank(self, query: str, docs: list) -> list: ...  # [(doc_id, score)] по убыванию


class BM25:
    def __init__(self, docs: dict, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = {i: Counter(tokenize(t)) for i, t in docs.items()}
        self.len = {i: sum(c.values()) for i, c in self.tf.items()}
        self.avg = (sum(self.len.values()) / len(self.len)) if self.len else 0.0
        self.df = Counter(t for c in self.tf.values() for t in c)
        self.n = len(docs)
    def search(self, query: str, k: int = 10) -> list:
        qs = tokenize(query); out = []
        for i, c in self.tf.items():
            s = 0.0
            for t in qs:
                if t not in c: continue
                idf = math.log(1 + (self.n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                s += idf * c[t] * (self.k1 + 1) / (c[t] + self.k1 * (1 - self.b + self.b * self.len[i] / (self.avg or 1)))
            if s > 0: out.append((i, s))
        return sorted(out, key=lambda x: (-x[1], x[0]))[:k]


def rrf(rankings: list, k: int = 60) -> list:
    sc: dict = {}
    for r in rankings:
        for rank, (i, _) in enumerate(r):
            sc[i] = sc.get(i, 0.0) + 1.0 / (k + rank + 1)
    return sorted(sc.items(), key=lambda x: (-x[1], x[0]))


@dataclass
class SearchResult:
    hits: list
    mode: str                                   # hybrid | bm25_only | bm25+rerank
    degraded: list = field(default_factory=list)  # что недоступно (честно)


class HybridSearch:
    def __init__(self, docs: dict, vector: Optional[VectorIndex] = None, reranker: Optional[Reranker] = None,
                 acl: Optional[Callable[[str], bool]] = None):
        self.docs, self.vector, self.reranker, self.acl = docs, vector, reranker, acl or (lambda doc_id: True)
        self.bm25 = BM25(docs)
    def search(self, query: str, k: int = 5, pool: int = 30) -> SearchResult:
        deg = []
        lists = [self.bm25.search(query, pool)]
        if self.vector is not None:
            try: lists.append(self.vector.search(query, pool))
            except Exception as e: deg.append("vector_error:" + type(e).__name__)
        else: deg.append("vector_unavailable")
        lists = [[(i, s) for i, s in l if self.acl(i)] for l in lists]       # ACL до слияния
        fused = rrf(lists)[:pool]
        mode = "hybrid" if len(lists) > 1 else "bm25_only"
        if self.reranker is not None and fused:
            try:
                rr = [(i, s) for i, s in self.reranker.rerank(query, [i for i, _ in fused]) if self.acl(i)]      # ACL и после реранка
                fused = rr; mode += "+rerank"
            except Exception as e: deg.append("rerank_error:" + type(e).__name__)
        else: deg.append("rerank_unavailable")
        return SearchResult([{"id": i, "score": round(s, 6)} for i, s in fused[:k]], mode, deg)
