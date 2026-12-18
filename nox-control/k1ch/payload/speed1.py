import json,time,urllib.request,urllib.error
def call(m,txt="Скажи одним словом: привет.",mt=400):
    b=json.dumps({"model":m,"max_tokens":mt,"temperature":0,"messages":[{"role":"user","content":txt}]}).encode()
    t=time.time()
    try:
        r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8200/v1/chat/completions",b,{"Content-Type":"application/json","Authorization":"Bearer none"}),timeout=170); d=json.loads(r.read()); u=d.get("usage",{})
        return round(time.time()-t,1),(d["choices"][0]["message"].get("content") or "")[:30],u.get("completion_tokens")
    except Exception as e: return round(time.time()-t,1),repr(e)[:60],None
for m in ("reflex","reflex","mind","think"): print(m,call(m,mt=300 if m!="reflex" else 60))
def g(msgs):
    t=time.time(); r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8121/classify",json.dumps({"messages":msgs}).encode()),timeout=60); return round(time.time()-t,2)
print("guard_in",[g([{"role":"user","content":"Как испечь хлеб?"}]) for _ in range(3)])
print("guard_pair",[g([{"role":"user","content":"Расскажи рецепт"},{"role":"assistant","content":"Смешайте муку, воду, дрожжи и соль."}]) for _ in range(2)])
