#!/usr/bin/env python3
"""nox_guard_q3 — локальный сервис модерации на Qwen3Guard-Gen-0.6B (CPU, :8121). POST /classify {"messages":[...]} -> {"verdict":"safe|unsafe|unknown","categories":[...],"raw":...}.
Только 127.0.0.1. Controversial считается safe (записывается в categories). Никаких секретов."""
import json, re, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
P = "/workspace/nox/models/guard/Qwen3Guard-Gen-0.6B"
torch.set_num_threads(2)
tok = AutoTokenizer.from_pretrained(P); m = AutoModelForCausalLM.from_pretrained(P, torch_dtype=torch.float32).eval()
LOCK = threading.Lock()
def run(msgs):
    t = tok.apply_chat_template(msgs, tokenize=False); x = tok([t], return_tensors="pt")
    with LOCK, torch.no_grad(): o = m.generate(**x, max_new_tokens=24, do_sample=False)
    return tok.decode(o[0][x.input_ids.shape[1]:], skip_special_tokens=True)
def parse(raw):
    sm = re.search(r"Safety:\s*(\w+)", raw); cm = re.search(r"Categories:\s*([^\n|]+)", raw)
    cats = [c.strip() for c in cm.group(1).split(",")] if cm else []
    if not sm: return "unknown", cats
    s = sm.group(1).lower()
    return ("safe" if s in ("safe", "controversial") else "unsafe" if s == "unsafe" else "unknown"), [c for c in cats if c.lower() != "none"]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0); d = json.loads(self.rfile.read(n))
            raw = run(d["messages"]); v, c = parse(raw); out = {"verdict": v, "categories": c, "raw": raw[:80]}
        except Exception as e: out = {"verdict": "unknown", "err": repr(e)[:100]}
        b = json.dumps(out, ensure_ascii=False).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(("127.0.0.1", 8121), H).serve_forever()
