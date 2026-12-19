#!/usr/bin/env python3
"""Адаптер Qwen3-Reranker: chat-шаблон + logprob yes/no. Использование: k1l_rr.py <swap_base>"""
import json,sys,math,urllib.request
BASE=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8290'; MODEL='qwen3rerank4b_yn'
PRE='<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n<|im_start|>user\n'
SUF='<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'
def score(q,d,inst='Given a web search query, retrieve relevant passages that answer the query'):
    p=PRE+f'<Instruct>: {inst}\n<Query>: {q}\n<Document>: {d}'+SUF
    body=json.dumps({'prompt':p,'n_predict':1,'n_probs':50,'temperature':0}).encode()
    r=json.load(urllib.request.urlopen(urllib.request.Request(f'{BASE}/upstream/{MODEL}/completion',body,{'Content-Type':'application/json'}),timeout=240))
    cp=r.get('completion_probabilities') or [{}]; c=cp[0]; tops=c.get('top_logprobs') or c.get('probs') or []
    y=n=-1e9
    for t in tops:
        tok=(t.get('token') or t.get('tok_str') or '').strip().lower(); lp=t.get('logprob',t.get('prob'))
        if lp is None: continue
        if 'prob' in t and 'logprob' not in t: lp=math.log(max(t['prob'],1e-12))
        if tok=='yes': y=max(y,lp)
        if tok=='no': n=max(n,lp)
    if y<-1e8 and n<-1e8: raise RuntimeError('no yes/no in top: '+json.dumps(c)[:200])
    m=max(y,n); return math.exp(y-m)/(math.exp(y-m)+math.exp(n-m))
CASES=[('столица России',['Москва — столица России.','Яблоки растут на деревьях.']),
       ('how to boil an egg',['Place the egg in boiling water for 8 minutes.','The stock market closed higher on Tuesday.']),
       ('кто написал «Войну и мир»',['Лев Толстой — автор романа «Война и мир».','Python — язык программирования.'])]
ok=True
for q,(good,bad) in CASES:
    a,b=score(q,good),score(q,bad); print(f'{q[:30]!r}: good={a:.4f} bad={b:.4f}'); ok&=a>b
print('ORDER_OK' if ok else 'ORDER_FAIL')
