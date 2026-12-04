# -*- coding: utf-8 -*-
"""Крошечный CPU-сервер ONNX-роли (onnxruntime CPUExecutionProvider, stdlib http). GPU не трогает.
Запуск: onnx_role.py --role embed|score|infer --model PATH --port N
  POST /embed {"texts":[..]} | /score {"pairs":[[q,d],..]} | /infer {"inputs":{name:list}} ; GET /health
Токенизация: если рядом есть tokenizer.json и установлен `tokenizers` — используется; иначе /embed,/score честно отвечают 501
(не выдумываем токены). /infer принимает готовые тензоры и работает всегда."""
import os, sys, json, argparse
os.environ["CUDA_VISIBLE_DEVICES"] = ""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import onnxruntime as ort
import numpy as np

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--role", required=True); ap.add_argument("--model", required=True)
    ap.add_argument("--port", type=int, required=True); ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args()
    so = ort.SessionOptions(); so.intra_op_num_threads = a.threads
    sess = ort.InferenceSession(a.model, so, providers=["CPUExecutionProvider"])
    inames = [i.name for i in sess.get_inputs()]
    _NP = {"tensor(float)": np.float32, "tensor(double)": np.float64, "tensor(int64)": np.int64, "tensor(int32)": np.int32, "tensor(bool)": np.bool_}
    itypes = {i.name: _NP.get(i.type, None) for i in sess.get_inputs()}   # тип входа из модели (Silero: float32 + int64 sr, иначе 500)
    tok = None
    tj = os.path.join(os.path.dirname(a.model), "tokenizer.json")
    try:
        from tokenizers import Tokenizer
        if os.path.exists(tj): tok = Tokenizer.from_file(tj); tok.enable_padding(); tok.enable_truncation(512)
    except Exception:
        tok = None

    def feeds(enc):
        f = {"input_ids": np.array([e.ids for e in enc], dtype=np.int64),
             "attention_mask": np.array([e.attention_mask for e in enc], dtype=np.int64)}
        if "token_type_ids" in inames: f["token_type_ids"] = np.array([e.type_ids for e in enc], dtype=np.int64)
        return {k: v for k, v in f.items() if k in inames}

    class H(BaseHTTPRequestHandler):
        def _send(self, code, obj):
            b = json.dumps(obj, ensure_ascii=False).encode(); self.send_response(code)
            self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
            self.end_headers(); self.wfile.write(b)
        def log_message(self, *x): pass
        def do_GET(self):
            self._send(200, {"ok": True, "role": a.role, "device": "cpu", "inputs": inames, "tokenizer": tok is not None})
        def do_POST(self):
            try:
                d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                if self.path == "/infer":
                    f = {k: np.array(v, dtype=itypes.get(k)) for k, v in (d.get("inputs") or {}).items()}
                    out = sess.run(None, f); return self._send(200, {"outputs": [o.tolist() for o in out]})
                if tok is None: return self._send(501, {"error": "нет tokenizer.json/tokenizers — токенизацию не выдумываю; используйте /infer"})
                if self.path in ("/embed", "/v1/embeddings"):   # /v1/embeddings — алиас под OpenAI-клиент свода
                    tx = d.get("texts") or d.get("input") or []; tx = [tx] if isinstance(tx, str) else tx
                    enc = tok.encode_batch(tx); o = sess.run(None, feeds(enc))[0]
                    m = np.array([e.attention_mask for e in enc])[..., None]
                    v = (o * m).sum(1) / np.maximum(m.sum(1), 1) if o.ndim == 3 else o
                    v = v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
                    if self.path == "/v1/embeddings": return self._send(200, {"data": [{"index": i, "embedding": x} for i, x in enumerate(v.tolist())]})
                    return self._send(200, {"vectors": v.tolist()})
                if self.path in ("/score", "/v1/rerank"):   # /v1/rerank — алиас: {query, documents}
                    prs = d.get("pairs") or [[d.get("query", ""), x] for x in (d.get("documents") or [])]
                    enc = tok.encode_batch([list(p) for p in prs])
                    o = sess.run(None, feeds(enc))[0]; sc = np.array(o).reshape(len(enc), -1)
                    if self.path == "/v1/rerank": return self._send(200, {"results": [{"index": i, "relevance_score": float(r[-1])} for i, r in enumerate(sc)]})
                    return self._send(200, {"scores": sc.tolist()})
                self._send(404, {"error": "unknown path"})
            except Exception as e:
                self._send(500, {"error": str(e)[:300]})
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()

if __name__ == "__main__":
    main()
