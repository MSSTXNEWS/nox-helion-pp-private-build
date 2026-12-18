#!/usr/bin/env python3
"""Per-role llama-swap: тот же порт, та же команда, модель грузится по запросу и выгружается по ttl. Откат: --rollback."""
import re, os, sys, json, time, shutil, subprocess, urllib.request
SW="/workspace/nox/bin/llama-swap_284/llama-swap"; D="/workspace/nox/swap"; BK=D+"/conf_backup"
ROLES={ # prog: (port, ttl, model names)
 "nox_role_reflex":(8112,30,["bolt","reflex","nox-a2"]),
 "nox_role_translate":(8115,30,["translator","translate","nox-tr"]),
 "nox_role_analyze":(8111,30,["cascade","analyze","nox-a1"]),
 "nox_role_think":(8110,30,["tpro","think","nox-s0"]),
 "nox_cascade_draft_recovery":(8104,30,["nox","mind","body"]),
}
SP={"nox_role_reflex":5900,"nox_role_translate":5910,"nox_role_analyze":5930,"nox_role_think":6010,"nox_cascade_draft_recovery":6020}
def sh(c,t=120):
    r=subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t); return (r.stdout+r.stderr).strip()
def chat(port,model,t=240):
    s=time.time()
    try:
        rq=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",json.dumps({"model":model,"messages":[{"role":"user","content":"Скажи: ок"}],"max_tokens":300 if port in(8104,8110,8111) else 8}).encode(),{"Content-Type":"application/json"})
        o=urllib.request.urlopen(rq,timeout=t).read().decode(); return True,round(time.time()-s,1),o[:100]
    except Exception as e: return False,round(time.time()-s,1),repr(e)[:150]
def conf(p): return f"/etc/supervisor/conf.d/{p}.conf"
def restart(p):
    print(sh("supervisorctl reread >/dev/null; supervisorctl update %s 2>&1; supervisorctl start %s 2>&1"%(p,p),90))
def cut(p):
    port,ttl,names=ROLES[p]; txt=open(conf(p)).read()
    m=re.search(r"^command=(.*)$",txt,re.M); cmd=m.group(1)
    if "llama-swap" in cmd:
        y=open(f"{D}/{p}.yaml").read(); open(f"{D}/{p}.yaml","w").write(re.sub(r"ttl: \d+",f"ttl: {ttl}",y)); restart(p); print(p,"ttl",ttl); return
    os.makedirs(BK,exist_ok=True); shutil.copy(conf(p),f"{BK}/{p}.conf")
    c2=cmd.replace(f"--port {port}","--port ${PORT}")
    assert "${PORT}" in c2
    cfgp=f"{D}/{p}.yaml"
    y=f"startPort: {SP[p]}\nhealthCheckTimeout: 300\nmodels:\n  {names[0]}:\n    aliases: {json.dumps(names[1:]+['default'])}\n    ttl: {ttl}\n    cmd: |\n      {c2}\n"
    open(cfgp,"w").write(y)
    new=f"{SW} -config {cfgp} -listen 127.0.0.1:{port}"
    open(conf(p),"w").write(txt.replace(m.group(0),"command="+new))
    restart(p)
    for _ in range(60):
        try: urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=2); break
        except Exception: time.sleep(2)
    ok,dt,o=chat(port,names[0]); print(p,"smoke",ok,dt,o)
    if not ok:
        print("ROLLBACK",p); shutil.copy(f"{BK}/{p}.conf",conf(p)); restart(p)
def rollback(p):
    b=f"{BK}/{p}.conf"
    if os.path.exists(b): shutil.copy(b,conf(p)); restart(p); print("rolled back",p)
if os.path.exists("/workspace/nox/channel/STOP"): print("STOP"); sys.exit(0)
a=sys.argv[1:]
if a and a[0]=="--rollback":
    for p in (a[1:] or ROLES): rollback(p)
else:
    for p in a: cut(p)
    print(sh("supervisorctl status | grep -E 'role_|cascade_draft'"))
    print(sh("nvidia-smi --query-gpu=memory.used --format=csv,noheader"))
