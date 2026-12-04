# -*- coding: utf-8 -*-
"""CompassVerifier-3B как критик каскада (СТАБ, не стартует сам). POST /score {"q":..,"answers":{имя:текст}} -> {"scores":{имя:float}}
Совместим с smart_chat._verify() (NOX_CRITIC_URL). Эталона нет, поэтому кандидат оценивается как доля ДРУГИХ кандидатов,
которых верификатор признаёт эквивалентными (консенсус, судимый моделью). Промпт упрощён: сверить с model card opencompass/CompassVerifier-3B.
Запуск: python3 deploy/mx_compassverifier_critic.py --port 8765 [--model /workspace/nox/models/mx/compassverifier] [--device cuda|cpu]"""
import os, sys, json, argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--model", default=os.environ.get("NOX_CV_MODEL", "/workspace/nox/models/mx/compassverifier"))
    ap.add_argument("--device", default=os.environ.get("NOX_CV_DEVICE", "cpu")); a = ap.parse_args()
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    tok = AutoTokenizer.from_pretrained(a.model)
    m = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.bfloat16 if a.device != "cpu" else torch.float32).to(a.device).eval()

    def same(q, ref, cand):
        p = ("Judge whether the candidate answer is consistent with the reference answer for the question.\n"
             f"Question: {q[:1500]}\nReference: {ref[:1500]}\nCandidate: {cand[:1500]}\n"
             "Reply with exactly one letter: A (correct), B (incorrect), C (invalid).")
        ids = tok.apply_chat_template([{"role": "user", "content": p}], add_generation_prompt=True, return_tensors="pt").to(a.device)
        with torch.no_grad(): o = m.generate(ids, max_new_tokens=4, do_sample=False)
        return tok.decode(o[0][ids.shape[1]:], skip_special_tokens=True).strip().upper().startswith("A")

    class H(BaseHTTPRequestHandler):
        def log_message(self, *x): pass
        def _j(self, c, o): b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(c); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self): self._j(200, {"ok": True, "model": a.model})
        def do_POST(self):
            try:
                d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                q, ans = d.get("q", ""), d.get("answers") or {}
                sc = {k: float(sum(same(q, ans[j], ans[k]) for j in ans if j != k)) for k in ans}
                self._j(200, {"scores": sc})
            except Exception as e: self._j(500, {"error": str(e)[:200]})
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()

if __name__ == "__main__": main()
