# slot22: КАНБАН задач NOX по субагентам/самоработе — очередь у каждого, исполнительная карта слотов, статус готово/в работе.
# Пишет tasks.html в served-папку Резонанса -> открывается как /tasks.html. Видимая страница приложения, не туннель. Без секретов.
cd /workspace/nox || exit 0
WD=$(ls -d /workspace/nox/webserve 2>/dev/null | head -1)
[ -d "$WD" ] || WD=$(dirname "$(find /workspace/nox -maxdepth 3 -name index.html 2>/dev/null | grep -iE 'webserve|web-live|rezonans|serve' | head -1)" 2>/dev/null)
[ -d "$WD" ] || WD=/workspace/nox/pub
mkdir -p "$WD" ops
cat > ops/tasks_page.py <<'PY'
import json, os, glob, html, sys, subprocess, time
R="/workspace/nox"; WD=sys.argv[1] if len(sys.argv)>1 else R+"/pub"
def jl(p):
    o=[]
    try:
        for ln in open(p):
            ln=ln.strip()
            if ln:
                try: o.append(json.loads(ln))
                except: pass
    except: pass
    return o
def e(s): return html.escape(str(s))[:300]
queue=jl(R+"/state/selfwork/queue.jsonl")
night=jl(R+"/deploy/canon_tasks/selfwork_night.jsonl")
inprog=[]; done=[]
for d in sorted(glob.glob(R+"/state/selfwork/out/*")):
    mid=os.path.basename(d)
    (done if os.path.exists(d+"/MANIFEST.json") else inprog).append(mid)
backlog={}
try: backlog=json.load(open(R+"/state/nox_night_backlog.json"))
except: pass
probes={}
for p in glob.glob(R+"/state/night/probe_*.json"):
    try: probes[os.path.basename(p)[6:-5]]=json.load(open(p))
    except: pass
slots=[]
for f in sorted(glob.glob(R+"/control_reports/slot*.txt")):
    try: slots.append((os.path.basename(f)[:-4], open(f).read().strip()[-200:]))
    except: pass
try: svc=subprocess.run(["supervisorctl","status"],capture_output=True,text=True,timeout=8).stdout
except: svc=""
agents=[l for l in svc.splitlines() if any(k in l.lower() for k in ("selfwork","nox_","worker","agent","dl_daemon","poll"))]
def col(title,items,color):
    h='<div style="flex:1;min-width:220px"><h3 style="color:%s;border-bottom:1px solid #333;padding-bottom:4px">%s (%d)</h3>'%(color,title,len(items))
    for it in items[:40]: h+='<div style="background:#16161e;border:1px solid #262633;border-radius:6px;padding:6px 8px;margin:6px 0;font-size:12px">%s</div>'%it
    return h+'</div>'
q=[ '<b>%s</b> %s'%(e(t.get("id","")),e(t.get("desc",t.get("type","")))) for t in queue ]
nb=[ '<b>%s</b> %s'%(e(t.get("id","")),e(t.get("desc","")[:120])) for t in night if t.get("id","") not in done ]
out=[]
out.append('<!doctype html><html><head><meta charset=utf-8><meta http-equiv=refresh content=30><title>NOX TASKS</title></head>')
out.append('<body style="background:#0b0b10;color:#cfd3dc;font:13px/1.5 ui-sans-serif,system-ui;padding:16px">')
out.append('<h2>NOX — канбан задач / исполнительная карта <span style="font-size:12px;color:#777">(%s UTC, обновление 30с)</span></h2>'%time.strftime("%Y-%m-%d %H:%M:%S"))
out.append('<div style="display:flex;gap:14px;flex-wrap:wrap">')
out.append(col("Очередь selfwork", q, "#e0b341"))
out.append(col("Ночные задачи", nb, "#8ab4f8"))
out.append(col("В работе", [e(x) for x in inprog], "#f0883e"))
out.append(col("Готово (staged)", [e(x) for x in done], "#5ec26a"))
out.append('</div>')
out.append('<h3 style="margin-top:18px;color:#c792ea">Исполнительная карта — слоты</h3><pre style="font-size:11px;color:#9aa">')
for name,tail in slots[-20:]: out.append("### %s\n%s\n"%(e(name),e(tail)[:220]))
out.append('</pre>')
out.append('<h3 style="color:#c792ea">Агенты / службы</h3><pre style="font-size:11px;color:#9aa">%s</pre>'%e("\n".join(agents)[:1500]))
out.append('</body></html>')
tmp=WD+"/tasks.html.tmp"
open(tmp,"w").write("\n".join(out)); os.replace(tmp, WD+"/tasks.html")
PY
cat > ops/tasks_page.sh <<'SH'
#!/bin/bash
while true; do python3 /workspace/nox/ops/tasks_page.py "__WD__" 2>/dev/null; sleep 30; done
SH
sed -i "s#__WD__#${WD//#/\\#}#g" ops/tasks_page.sh
chmod +x ops/tasks_page.sh
pkill -f tasks_page.sh 2>/dev/null; sleep 1
nohup bash ops/tasks_page.sh >/dev/null 2>&1 &
sleep 3
echo "tasks.html (канбан) пишется в: $WD  (открывай /tasks.html на адресе Резонанса)"
