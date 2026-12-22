#!/usr/bin/env python3
"""Срез сервера K1: только чтение, nice 19. Печатает компактный JSON, полный пишет в staging/reports/SNAP-<ts>.json."""
import os, sys, json, time, subprocess, glob, collections, urllib.request
os.nice(19)
R = "/workspace/nox"; ST = R + "/staging"
def sh(c, t=20):
    try:
        r = subprocess.run(["bash","-c",c],capture_output=True,text=True,timeout=t); return (r.stdout or "").strip()
    except Exception as e: return "ERR %r" % e
def post(url, body, t=40):
    t0 = time.time()
    try:
        rq = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type":"application/json"})
        with urllib.request.urlopen(rq, timeout=t) as r: d = r.read(600).decode("utf8","replace"); return {"code":r.status,"s":round(time.time()-t0,2),"body":d[:200]}
    except Exception as e: return {"code":getattr(e,"code",None),"s":round(time.time()-t0,2),"err":repr(e)[:100]}
S = {"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
S["host"] = {"uptime":sh("uptime -p"),"kernel":sh("uname -r"),"cpu":sh("lscpu | grep -E 'Model name|^CPU\\(s\\)' | tr -s ' ' | tr '\\n' ';'"),"mem":sh("free -g | head -2 | tr -s ' ' | tr '\\n' '|'"),"load":sh("cat /proc/loadavg")}
S["gpu"] = sh("nvidia-smi --query-gpu=name,driver_version,utilization.gpu,utilization.memory,memory.used,memory.total,temperature.gpu,power.draw,clocks.sm,clocks_throttle_reasons.active --format=csv,noheader")
S["gpu_procs"] = sh("nvidia-smi --query-compute-apps=pid,used_memory,name --format=csv,noheader | head -12")
S["disk"] = sh("df -h /workspace / | tr -s ' '")
S["du_top"] = sh("timeout 45 du -xsh /workspace/nox/* 2>/dev/null | sort -rh | head -10", 50)
S["panel_prev"] = sh("du -sh /workspace/nox/web/site/panel.prev.* 2>/dev/null")
S["ports"] = sh("ss -ltn | awk 'NR>1{print $4}' | sed 's/.*://' | sort -n | uniq | tr '\\n' ' '")
S["turn"] = None
c = {}
for p in (8104, 8111, 8112):
    c[p] = post("http://127.0.0.1:%d/v1/chat/completions"%p, {"model":"x","messages":[{"role":"user","content":"1"}],"max_tokens":1,"chat_template_kwargs":{"enable_thinking":False}})
S["cascade_ports_1tok"] = c
S["litellm_nox_1tok"] = post("http://127.0.0.1:8200/v1/chat/completions", {"model":"nox","messages":[{"role":"user","content":"1"}],"max_tokens":1})
t0 = time.time(); ev = collections.Counter(); txt = ""
try:
    rq = urllib.request.Request("http://127.0.0.1:8091/api/turn", json.dumps({"conversation_id":"snap_%d"%int(t0),"text":"Скажи: готов"}).encode(), {"Content-Type":"application/json"})
    with urllib.request.urlopen(rq, timeout=90) as r:
        for l in r:
            try: j = json.loads(l)
            except Exception: continue
            ev[j.get("t")] += 1
            if j.get("t") == "delta": txt += j.get("text","")
            if j.get("t") == "done": S["turn"] = {k:j.get(k) for k in ("backend","level","status","decode_tok_s","mode")}
except Exception as e: S["turn"] = {"err":repr(e)[:100]}
S["turn_events"] = dict(ev); S["turn_text"] = txt[:80]; S["turn_s"] = round(time.time()-t0,2)
rc = glob.glob(ST+"/receipts/*.json"); now = time.time()
rec = collections.Counter(); rec1h = collections.Counter()
for f in rc:
    n = os.path.basename(f).split("-")[1] if "-" in os.path.basename(f) else "?"
    rec[n] += 1
    try:
        if now - os.path.getmtime(f) < 3600: rec1h[n] += 1
    except OSError: pass
S["receipts"] = {"total":len(rc),"by_kind":dict(rec.most_common(8)),"last_hour":dict(rec1h.most_common(8))}
dec = collections.Counter()
for f in sorted(glob.glob(ST+"/receipts/*propose*.json"), key=os.path.getmtime)[-200:]:
    try: dec[json.load(open(f)).get("decision") or json.load(open(f)).get("status")] += 1
    except Exception: dec["bad"] += 1
S["propose_last200"] = dict(dec)
S["needs"] = len(glob.glob(ST+"/needs/*")); S["proposals"] = len(glob.glob(ST+"/proposals/*"))
fi = {}
for f in glob.glob(ST+"/receipts/FI-*.json"):
    try:
        j = json.load(open(f)); k = j.get("component") or j.get("name") or os.path.basename(f)
        fi[k] = (j.get("status") or j.get("decision"), j.get("reason") or j.get("license"))
    except Exception: pass
S["fi"] = fi
S["vendor"] = sh("du -sh %s/vendor/* 2>/dev/null | head -30" % ST)
for k,pth in (("body_state",R+"/state/body_state.json"),("route",ST+"/state/route.json"),("cache_stats",ST+"/state/cache_stats.json")):
    try: S[k] = json.load(open(pth))
    except Exception as e: S[k] = None
if isinstance(S.get("route"), dict): S["route"] = {k:S["route"].get(k) for k in ("model","by_kind","eco")}
S["procs"] = sh("ps -eo pid,etimes,pcpu,pmem,args --sort=-pcpu | head -9 | cut -c1-120")
S["swarm_procs"] = sh("ps -eo pid,etimes,args | grep -E 'selfloop|swarm_|fetch_integrate|nox_tuner|nox_sysbus|gpu_governor|gov_live' | grep -v grep | cut -c1-110")
os.makedirs(ST+"/reports", exist_ok=True)
json.dump(S, open(ST+"/reports/SNAP-%s.json"%time.strftime("%Y%m%dT%H%M%S",time.gmtime()),"w"), ensure_ascii=False, indent=1)
print(json.dumps(S, ensure_ascii=False)[:9000])
