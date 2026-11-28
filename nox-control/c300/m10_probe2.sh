echo "K1: m10_probe2"
N=/workspace/nox
md5sum $N/svc/living/living_svc.py $N/mods/life_time.py $N/svc/mem/*.py 2>/dev/null | cut -c1-80
ps aux | grep -E "living_svc|nox_mem|s03|canon|m10" | grep -v grep | awk '{print $11,$12,$13,$14}' | head
echo --- webconv
python3 - <<'PY'
import json,glob,os,time,collections
N="/workspace/nox"
for d in ("state/web_conv","state/web/web_conv"):
    fs=glob.glob(N+"/"+d+"/*.json"); print(d,len(fs), "qa=",sum(1 for f in fs if "qa" in os.path.basename(f)))
fs=sorted(glob.glob(N+"/state/web/web_conv/*.json"),key=os.path.getmtime)[-3:]
for f in fs:
    d=json.load(open(f)); ms=d.get("messages",[]); print(os.path.basename(f)[:14],list(d)[:8],len(ms),[ (m.get("role"),round(time.time()-float(m.get("ts") or 0))//3600) for m in ms[-3:]])
d0=time.mktime(time.strptime(time.strftime("%F"),"%Y-%m-%d"))
n=0
for f in glob.glob(N+"/state/web/web_conv/*.json"):
    if os.path.basename(f).startswith("qa") : continue
    try:
        for m in json.load(open(f)).get("messages",[]):
            if m.get("role")=="user" and float(m.get("ts") or 0)>=d0: n+=1
    except Exception: pass
print("user msgs today (non-qa, local midnight)",n)
th=json.load(open(N+"/state/mind/threads.json"))["threads"]
for t in th[:12]: print(t["id"],t["topic"],t["kind"],t["status"],t.get("nudges"),round((time.time()-t["last"])/3600))
ob=[json.loads(l) for l in open(N+"/state/core/outbox_owner.jsonl") if l.strip().startswith("{")][-12:]
for o in ob: print(o.get("day"),o.get("kind"),o.get("ritual"),len(o.get("text","")),o["text"][:34] if o.get("kind") in("living","initiative") else "")
print(open(N+"/state/mind/initiative_ledger.json").read()[-600:])
PY
echo --- crontab/sched
crontab -l 2>/dev/null | grep -i -E "living|ritual|life" | head
echo --- s03
curl -s -m3 127.0.0.1:18220/health | head -c 500; echo
ls $N/state/core | grep -i -E "s03|mem" | head; ls $N/svc/mem | head -20
echo END
