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

# Qwen3-Embedding query-инструкция (официальный шаблон: инструкция ТОЛЬКО к запросу, не к документу).
_Q3_EMB_INSTR = "Given a web search query, retrieve relevant passages that answer the query"
def _q3_query(instr, q): return "Instruct: %s\nQuery: %s" % (instr, q)
# Qwen3-Reranker спец-prompt (официальный): оценка идёт по логиту токена yes/no на последней позиции.
_Q3_RR_PRE = ("<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. "
              "Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n")
_Q3_RR_INSTR = "Given a web search query, retrieve relevant passages that answer the query"
def _q3_rr_prompt(instr, q, doc):
    return "%s<Instruct>: %s\n<Query>: %s\n<Document>: %s<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n" % (_Q3_RR_PRE, instr, q, doc)

def _detect(model_path, role):
    """Автоопределение семейства из имени модели -> режим пулинга/реранка/длины. Перебивается CLI/env/запросом."""
    n = os.path.basename(os.path.dirname(model_path.rstrip("/"))).lower() + " " + model_path.lower()
    is_q3 = "qwen3" in n or "qwen-3" in n or "qwen_3" in n
    if is_q3 and ("rerank" in n or "reranker" in n): return dict(pool="last", maxlen=2048, rerank="yesno", qinstr=_Q3_RR_INSTR, family="qwen3-reranker")
    if is_q3 and ("embed" in n or "embedding" in n): return dict(pool="last", maxlen=2048, rerank="logit", qinstr=_Q3_EMB_INSTR, family="qwen3-embedding")
    return dict(pool="mean", maxlen=512, rerank="logit", qinstr="", family="generic")   # bge/e5/gte и пр. cross-encoder: прежнее поведение

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--role", required=True); ap.add_argument("--model", required=True)
    ap.add_argument("--port", type=int, required=True); ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--pool", choices=["auto", "mean", "last", "cls"], default=os.environ.get("NOX_ONNX_POOL", "auto"))
    ap.add_argument("--rerank", choices=["auto", "logit", "yesno"], default=os.environ.get("NOX_ONNX_RERANK", "auto"))
    ap.add_argument("--max-len", type=int, default=int(os.environ.get("NOX_ONNX_MAXLEN", "0")))   # 0 = авто по семейству
    ap.add_argument("--query-instruct", default=os.environ.get("NOX_ONNX_QINSTR", ""))
    a = ap.parse_args()
    det = _detect(a.model, a.role)
    POOL = det["pool"] if a.pool == "auto" else a.pool
    RR = det["rerank"] if a.rerank == "auto" else a.rerank
    MAXLEN = a.max_len if a.max_len > 0 else det["maxlen"]
    QINSTR = a.query_instruct or det["qinstr"]
    FAMILY = det["family"]
    so = ort.SessionOptions(); so.intra_op_num_threads = a.threads
    sess = ort.InferenceSession(a.model, so, providers=["CPUExecutionProvider"])
    inames = [i.name for i in sess.get_inputs()]
    _NP = {"tensor(float)": np.float32, "tensor(double)": np.float64, "tensor(int64)": np.int64, "tensor(int32)": np.int32, "tensor(bool)": np.bool_}
    itypes = {i.name: _NP.get(i.type, None) for i in sess.get_inputs()}   # тип входа из модели (Silero: float32 + int64 sr, иначе 500)
    tok = None; YES = NO = None
    tj = os.path.join(os.path.dirname(a.model), "tokenizer.json")
    try:
        from tokenizers import Tokenizer
        if os.path.exists(tj):
            tok = Tokenizer.from_file(tj); tok.enable_padding(); tok.enable_truncation(MAXLEN)
            if RR == "yesno":   # id токенов yes/no для Qwen3-Reranker; если не нашлись — откат на logit ниже
                try: YES = tok.token_to_id("yes"); NO = tok.token_to_id("no")
                except Exception: YES = NO = None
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
                    # запрос Qwen3-Embedding готовится с инструкцией (ТОЛЬКО запрос, не документ): is_query/query=true или своя instruction
                    instr = d.get("instruction", QINSTR)
                    if (d.get("is_query") or d.get("query")) and instr: tx = [_q3_query(instr, t) for t in tx]
                    enc = tok.encode_batch(tx); o = sess.run(None, feeds(enc))[0]
                    if o.ndim == 3:
                        m2 = np.array([e.attention_mask for e in enc], dtype=np.float32)   # [B,S]
                        if POOL == "last":                 # last-token pooling (Qwen3-Embedding — decoder, вектор = последний не-pad токен)
                            B, S = m2.shape; pos = (m2 * np.arange(S)).argmax(1).astype(int); v = o[np.arange(B), pos]
                        elif POOL == "cls": v = o[:, 0]
                        else: m = m2[..., None]; v = (o * m).sum(1) / np.maximum(m.sum(1), 1)   # mean (bge/e5/gte)
                    else: v = o
                    v = v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
                    if self.path == "/v1/embeddings": return self._send(200, {"data": [{"index": i, "embedding": x} for i, x in enumerate(v.tolist())]})
                    return self._send(200, {"vectors": v.tolist()})
                if self.path in ("/score", "/v1/rerank"):   # /v1/rerank — алиас: {query, documents}
                    instr = d.get("instruction", QINSTR)
                    prs = d.get("pairs") or [[d.get("query", ""), x] for x in (d.get("documents") or [])]
                    if RR == "yesno" and YES is not None and NO is not None:
                        # Qwen3-Reranker: спец-prompt + оценка P(yes) по логитам последней позиции (yes vs no). Откат на logit при неожиданной форме выхода.
                        txts = [_q3_rr_prompt(instr, p[0], p[1]) for p in prs]
                        enc = tok.encode_batch(txts); o = np.array(sess.run(None, feeds(enc))[0])
                        try:
                            if o.ndim == 3:
                                m2 = np.array([e.attention_mask for e in enc], dtype=np.float32); S = m2.shape[1]
                                pos = (m2 * np.arange(S)).argmax(1).astype(int); logits = o[np.arange(o.shape[0]), pos]   # [B,V]
                            else: logits = o                                                                            # [B,V]
                            ly, ln = logits[:, YES], logits[:, NO]; mx = np.maximum(ly, ln)
                            sc01 = (np.exp(ly - mx) / (np.exp(ly - mx) + np.exp(ln - mx)))                                # softmax(yes,no) -> P(yes)
                            if self.path == "/v1/rerank": return self._send(200, {"results": [{"index": i, "relevance_score": float(s)} for i, s in enumerate(sc01)]})
                            return self._send(200, {"scores": [[float(s)] for s in sc01]})
                        except Exception: pass   # неожиданная форма выхода -> общий путь logit ниже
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
