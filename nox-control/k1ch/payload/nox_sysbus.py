#!/usr/bin/env python3
"""nox_sysbus v1.1 — замер системы и шины NOX. Только чтение, nice 19. Пишет live/sysbus.json для панели.
Нет данных -> поле null (панель покажет «Нет данных»). Ничего не выдумывает."""
import os, sys, json, time, socket, subprocess, shutil, glob, urllib.request
os.nice(19)
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); R_ = ROOT
OUT = os.environ.get("SB_OUT", ROOT + "/web/site/panel/live")
EVERY = int(os.environ.get("SB_EVERY", "10"))
PORTS = {"web_server":8091,"web_frontend":8081,"litellm":8200,"llama_swap":8290,"casc_8104":8104,"casc_8111":8111,"casc_8112":8112}
STATE = {"prev_cpu":None,"prev_net":None,"prev_files":{}}

def rd(p):
    try: return open(p).read()
    except Exception: return None

def cpu_pct():
    s = rd("/proc/stat")
    if not s: return None
    v = list(map(int, s.splitlines()[0].split()[1:8])); idle = v[3]+v[4]; tot = sum(v)
    p = STATE["prev_cpu"]; STATE["prev_cpu"] = (idle, tot)
    if not p or tot == p[1]: return None
    return round(100*(1-(idle-p[0])/(tot-p[1])), 1)

def mem():
    s = rd("/proc/meminfo")
    if not s: return None
    d = {l.split(":")[0]: int(l.split()[1]) for l in s.splitlines() if ":" in l}
    return {"total_gib": round(d["MemTotal"]/1048576,1), "avail_gib": round(d["MemAvailable"]/1048576,1)}

def psi():
    o = {}
    for k in ("cpu","memory","io"):
        s = rd("/proc/pressure/"+k)
        if s:
            try: o[k] = float(s.splitlines()[0].split("avg10=")[1].split()[0])
            except Exception: pass
    return o or None

def gpu():
    try:
        r = subprocess.run(["nvidia-smi","--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw","--format=csv,noheader,nounits"],capture_output=True,text=True,timeout=5)
        if r.returncode: return None
        a = [x.strip() for x in r.stdout.splitlines()[0].split(",")]
        return {"util":float(a[0]),"vram_used_gib":round(float(a[1])/1024,1),"vram_total_gib":round(float(a[2])/1024,1),"temp_c":float(a[3]),"power_w":float(a[4])}
    except Exception: return None

def disk():
    try:
        u = shutil.disk_usage(ROOT if os.path.exists(ROOT) else "/")
        return {"free_gib":round(u.free/2**30,1),"total_gib":round(u.total/2**30,1)}
    except Exception: return None

def load():
    try: return [round(x,2) for x in os.getloadavg()] + [os.cpu_count()]
    except Exception: return None

def port(name, p):
    t = time.time()
    try:
        s = socket.create_connection(("127.0.0.1", p), 1.0); s.close()
        return {"up":True,"ms":round((time.time()-t)*1000,1)}
    except Exception: return {"up":False,"ms":None}

def http_ms(url):
    t = time.time()
    try:
        with urllib.request.urlopen(url, timeout=2) as r: r.read(2000); return {"status":r.status,"ms":round((time.time()-t)*1000,1)}
    except Exception as e:
        return {"status":getattr(e,"code",None),"ms":None}

def scan_dir(d, win=60):
    """число файлов, новых за win сек, возраст самого свежего"""
    if not os.path.isdir(d): return None
    n = 0; new = 0; newest = 0; now = time.time()
    try:
        for e in os.scandir(d):
            if e.is_file(follow_symlinks=False):
                n += 1; m = e.stat().st_mtime
                if now-m <= win: new += 1
                if m > newest: newest = m
    except Exception: return None
    return {"files":n,"new_60s":new,"newest_age_s":round(now-newest,1) if newest else None}

def bus():
    """шина: каталоги обмена между моделями/ролями. Ищем по именам, глубина ≤3. Что не нашли — null."""
    found = {}
    cands = ["state/bus","state/busfix","state/codec","state/nox_codec","staging/needs","staging/receipts","staging/proposals","state/orch","state/swarm","state/bus/lib"]
    for c in cands:
        r = scan_dir(os.path.join(ROOT, c))
        if r is not None: found[c] = r
    try:
        for dp, dn, fn in os.walk(ROOT):
            if dp[len(ROOT):].count("/") >= 3: dn[:] = []; continue
            dn[:] = [x for x in dn if x not in ("models","cascade17","warm","secrets",".git","node_modules","vendor")]
            for x in dn:
                if "codec" in x.lower() or x.lower() in ("bus","busses","bus6"):
                    rel = os.path.relpath(os.path.join(dp,x), ROOT)
                    if rel not in found:
                        r = scan_dir(os.path.join(dp,x))
                        if r is not None: found[rel] = r
            if len(found) >= 16: break
    except Exception: pass
    return found or None

def swarm():
    try:
        r = subprocess.run(["bash","-c","ps -eo args | grep -E 'selfloop|fetch_integrate|nox_tuner|nox_sysbus|gpu_governor' | grep -v grep | awk '{print $2,$3}' | cut -c1-80"],capture_output=True,text=True,timeout=5)
        return [l for l in r.stdout.splitlines() if l.strip()][:12]
    except Exception: return None

def swarm_status():
    """сводка роя из status-файлов лидера (только чтение); отсутствует -> null"""
    o = {}
    for k, p in (("s247", R_ + "/state/swarm/swarm_247_status.json"), ("ch100", R_ + "/state/swarm/channels_100_status.json")):
        try: j = json.load(open(p))
        except Exception: continue
        if k == "s247":
            o[k] = {"state": j.get("state"), "wave": j.get("wave"), "reserves_ok": (j.get("reserves") or {}).get("ok"), "age_s": round(time.time()-j.get("ts", 0)) if j.get("ts") else None}
        else:
            o[k] = {x: j.get(x) for x in ("channels_total","active_channels","workers_cap","queue_total","done_total","rate_tasks_per_min","real_done_ok","stop")}
            o[k]["age_s"] = round(time.time()-j.get("ts", 0)) if j.get("ts") else None
    o["bus_off_flag"] = os.path.exists(R_ + "/state/bus/OFF")
    return o or None

def governor():
    s = rd(ROOT+"/state/body_state.json") or rd(ROOT+"/staging/state/body_state.json")
    if not s: return None
    try:
        j = json.loads(s); return {k:j.get(k) for k in ("mode","reason","gpu_util","chat","ts") if k in j}
    except Exception: return None

def tick():
    t = time.time()
    d = {"nox_sysbus":"1","ts":round(t,1),"every_s":EVERY,
         "system":{"cpu_pct":cpu_pct(),"load":load(),"mem":mem(),"psi_avg10":psi(),"gpu":gpu(),"disk":disk()},
         "services":{n:port(n,p) for n,p in PORTS.items()},
         "http":{"health":http_ms("http://127.0.0.1:8091/api/health")},
         "bus":bus(),"swarm":swarm_status(),"processes":swarm(),"governor":governor()}
    os.makedirs(OUT, exist_ok=True)
    tmp = OUT+"/.sysbus.tmp"; open(tmp,"w").write(json.dumps(d,ensure_ascii=False)); os.replace(tmp, OUT+"/sysbus.json")
    return d

if __name__ == "__main__":
    if "--once" in sys.argv:
        tick(); time.sleep(1); print(json.dumps(tick(),ensure_ascii=False,indent=1)); sys.exit(0)
    me = os.path.abspath(__file__); m0 = os.path.getmtime(me)
    while True:
        try: tick()
        except Exception as e: sys.stderr.write("tick err %r\n"%e)
        time.sleep(EVERY)
        if os.path.getmtime(me) != m0: os.execv(sys.executable,[sys.executable,me]+sys.argv[1:])
