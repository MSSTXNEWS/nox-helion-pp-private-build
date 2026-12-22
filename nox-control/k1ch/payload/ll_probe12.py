import json,time,urllib.request
for port in (8290,8111,8104,8110,8115):
    t=time.time()
    try:
        m=json.load(urllib.request.urlopen("http://127.0.0.1:%d/v1/models"%port,timeout=5))["data"][0]["id"]
        q=urllib.request.Request("http://127.0.0.1:%d/v1/chat/completions"%port,json.dumps({"model":m,"messages":[{"role":"user","content":"Напиши только функцию Python add(a,b)."}],"max_tokens":64,"temperature":0,"chat_template_kwargs":{"enable_thinking":False}}).encode(),{"Content-Type":"application/json"})
        d=json.load(urllib.request.urlopen(q,timeout=90))
        print(port,m,round(time.time()-t,1),"s",d.get("usage",{}).get("completion_tokens"),(d["choices"][0]["message"].get("content") or "")[:60].replace("\n"," "),d.get("timings",{}).get("predicted_per_second"),flush=True)
    except Exception as e: print(port,type(e).__name__,str(e)[:80],round(time.time()-t,1),flush=True)
