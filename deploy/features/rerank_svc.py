#!/usr/bin/env python3
"""NOX rerank/RAG сервис, ТОЛЬКО CPU, порт NOX_RERANK_PORT (8861), 127.0.0.1. Без GPU -> не конфликтует с телом/советом.
POST /rerank {"query":str,"passages":[str|{"text":..}],"top_k":int} -> {"results":[{"i":idx,"score":f,"text":..}],"engine":..}
GET /health. Движки по убыванию: flashrank (ONNX, модель из NOX_RERANK_DIR) -> bm25s -> встроенный BM25 (stdlib).
Любая ошибка движка -> следующий; сервис не падает. Скачанная модель — только данные (ONNX), код не исполняется."""
import os, sys, json, math, re, http.server, socketserver
PORT = int(os.environ.get("NOX_RERANK_PORT", "8861")); MDIR = os.environ.get("NOX_RERANK_DIR", "/workspace/nox/models/rerank")
MODEL = os.environ.get("NOX_RERANK_MODEL", "ms-marco-MultiBERT-L-12")
_ranker = None; ENGINE = "bm25-builtin"
def _init():
    global _ranker, ENGINE
    try:
        from flashrank import Ranker
        if os.path.isdir(os.path.join(MDIR, MODEL)):
            _ranker = Ranker(model_name=MODEL, cache_dir=MDIR); ENGINE = "flashrank:" + MODEL; return
    except Exception as e: print("flashrank off:", e, file=sys.stderr)
    try:
        import bm25s; ENGINE = "bm25s"
    except Exception: ENGINE = "bm25-builtin"
tok = lambda s: re.findall(r"\w+", (s or "").lower())
def bm25(q, docs, k1=1.5, b=0.75):
    D = [tok(d) for d in docs]; N = len(D) or 1; avg = sum(map(len, D)) / N or 1; qt = tok(q)
    df = {t: sum(1 for d in D if t in d) for t in set(qt)}; out = []
    for d in D:
        s = 0.0
        for t in qt:
            f = d.count(t)
            if f: s += math.log(1 + (N - df[t] + .5) / (df[t] + .5)) * f * (k1 + 1) / (f + k1 * (1 - b + b * len(d) / avg))
        out.append(s)
    return out
def rerank(q, passages, top_k):
    texts = [p if isinstance(p, str) else str(p.get("text", "")) for p in passages]
    if _ranker is not None:
        try:
            from flashrank import RerankRequest
            r = _ranker.rerank(RerankRequest(query=q, passages=[{"id": i, "text": t} for i, t in enumerate(texts)]))
            return [{"i": int(x["id"]), "score": float(x["score"]), "text": x["text"]} for x in r[:top_k]], ENGINE
        except Exception as e: print("flashrank err:", e, file=sys.stderr)
    sc = bm25(q, texts)
    order = sorted(range(len(texts)), key=lambda i: -sc[i])[:top_k]
    return [{"i": i, "score": sc[i], "text": texts[i]} for i in order], "bm25-builtin"
class H(http.server.BaseHTTPRequestHandler):
    def _j(self, code, o):
        b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._j(200, {"ok": True, "engine": ENGINE, "port": PORT}) if self.path.startswith("/health") else self._j(404, {})
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0)); d = json.loads(self.rfile.read(min(n, 4_000_000)) or b"{}")
            r, e = rerank(d.get("query", ""), d.get("passages", [])[:200], int(d.get("top_k", 5))); self._j(200, {"results": r, "engine": e})
        except Exception as e: self._j(400, {"error": str(e)[:200]})
    def log_message(self, *a): pass
if __name__ == "__main__":
    _init(); print("rerank_svc", ENGINE, PORT, flush=True)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    socketserver.ThreadingTCPServer(("127.0.0.1", PORT), H).serve_forever()
