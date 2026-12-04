"""Тонкий адаптер для razum (stdlib only). НИЧЕГО не меняет сам: импортируется из smart_chat по желанию, всё за флагами.
  rerank(q, passages, top_k)      -> POST :8861/rerank (NOX_RERANK=1), при любой ошибке возвращает вход как есть
  pmap(fn, items, workers)        -> параллельные вызовы советников (NOX_PARALLEL=1; иначе последовательно)
  stable_prefix(system, ctx)      -> детерминированный префикс (для prompt/KV cache: llama.cpp cache_prompt:true переиспользует общий префикс)
Лежит в deploy/razum (razum_up.sh синхронизирует). Хук в smart_chat (1 строка, делает владелец): from nox_boost import rerank, pmap"""
import os, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
def rerank(q, passages, top_k=5, timeout=8):
    if os.environ.get("NOX_RERANK", "0") != "1" or not passages: return list(passages)[:top_k]
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{os.environ.get('NOX_RERANK_PORT','8861')}/rerank",
                                     json.dumps({"query": q, "passages": passages, "top_k": top_k}).encode(), {"Content-Type": "application/json"})
        r = json.load(urllib.request.urlopen(req, timeout=timeout))["results"]
        return [passages[x["i"]] for x in r]
    except Exception: return list(passages)[:top_k]
def pmap(fn, items, workers=4):
    items = list(items)
    if os.environ.get("NOX_PARALLEL", "1") != "1" or len(items) < 2: return [fn(x) for x in items]
    with ThreadPoolExecutor(max_workers=min(workers, len(items))) as ex: return list(ex.map(fn, items))
def stable_prefix(system, ctx=""):
    return (system.strip() + "\n\n" + ctx.strip()).strip()
