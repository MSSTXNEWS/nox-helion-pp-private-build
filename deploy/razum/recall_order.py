"""Rank eligible private records within a bounded pool without changing their authority."""
import heapq
import hashlib
import os


def enabled():
    return os.environ.get("NOX_CPU_RECALL") == "1"


def sample(pool, record):
    """Deterministic small sample across storage order, including old records."""
    name, row, cost = record
    if name != "memory" or not isinstance(row.get("text"), str) or not row["text"].strip():
        return
    weight = int.from_bytes(hashlib.sha256(row["id"].encode()).digest()[:8], "big")
    entry=(-weight,row["id"],record)
    if len(pool)<48:
        heapq.heappush(pool,entry)
    elif entry[:2] > pool[0][:2]:
        heapq.heapreplace(pool,entry)


def rank(query, sample_pool, lexical):
    import cpu_recall
    records={}
    for name,row,cost in [*lexical, *(x[2] for x in sorted(sample_pool,reverse=True))]:
        if name == "memory" and len(records)<48 and row.get("text"):
            records.setdefault(row["id"], (name,row,cost))
    if not records:
        return [],{"scope":"bounded_owner_sample","candidates":0}
    pool=[{"id":key,"text":r[1]["text"][:500]} for key,r in records.items()]
    event={"scope":"bounded_owner_sample","candidates":len(pool)}
    result=cpu_recall.rank(query[:400],pool,limit=8)
    event["embedding"]=result.get("status")
    hits=[h["id"] for h in result.get("hits",[]) if h.get("id") in records]
    if hits and os.environ.get("NOX_CPU_RERANK")=="1":
        import cpu_rerank
        eligible=set(hits)
        second=cpu_rerank.rerank(query[:400],[p for p in pool if p["id"] in eligible])
        event["reranker"]=second.get("status")
        ranked=[h["id"] for h in second.get("ranking",[]) if h.get("id") in eligible]
        hits=list(dict.fromkeys(ranked+hits))
    event["selected"]=hits
    return [records[k] for k in hits],event
