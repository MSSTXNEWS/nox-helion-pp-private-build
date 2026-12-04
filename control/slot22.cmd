# slot22: КАНБАН задач NOX — КОЛОНКА НА КАЖДОГО ИСПОЛНИТЕЛЯ, в ней его задачи (своя очередь) + статус, ниже исполнительная карта слотов и службы.
# Пишет tasks.html в served-папку Резонанса -> /tasks.html. Видимая страница приложения, не туннель. Без секретов.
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
def e(s): return html.escape(str(s))[:280]
def execof(t, fb="NOX"):
    if isinstance(t, dict):
        for k in ("owner","agent","executor","lane","worker","assignee","group"):
            if t.get(k): return str(t[k])
        i=str(t.get("id","") or "")
    else:
        i=str(t or "")
    for sep in ("/","-",":","_"):
        if sep in i: return i.split(sep)[0] or fb
    return i or fb
tasks={}
def add(ex,status,tid,desc):
    tasks.setdefault(ex,[]).append((status,str(tid),str(desc)))
for t in jl(R+"/state/selfwork/queue.jsonl"):
    add(execof(t),"queued",t.get("id",""),t.get("desc",t.get("type","")))
for t in jl(R+"/deploy/canon_tasks/selfwork_night.jsonl"):
    add(execof(t,"night"),"queued",t.get("id",""),t.get("desc","")[:120])
for p in glob.glob(R+"/state/**/*queue*.jsonl", recursive=True)+glob.glob(R+"/agent/**/queue*.jsonl", recursive=True):
    for t in jl(p):
        if isinstance(t,dict): add(execof(t),"queued",t.get("id",""),t.get("desc",t.get("type","")))
for d in sorted(glob.glob(R+"/state/selfwork/out/*")):
    mid=os.path.basename(d)
    add(execof(mid),"done" if os.path.exists(d+"/MANIFEST.json") else "wip", mid, "")
# исполнители из служб (чтобы колонка была даже без задач)
try: svc=subprocess.run(["supervisorctl","status"],capture_output=True,text=True,timeout=8).stdout
except: svc=""
svc_lines=svc.splitlines()
for l in svc_lines:
    name=l.split()[0] if l.split() else ""
    if any(k in name.lower() for k in ("selfwork","worker","agent","dl_daemon","astra","auto")):
        ex=execof(name); tasks.setdefault(ex,[])
dot={"queued":"#e0b341","wip":"#f0883e","done":"#5ec26a"}
def card(s,tid,desc):
    return '<div style="background:#16161e;border:1px solid #262633;border-left:3px solid %s;border-radius:6px;padding:6px 8px;margin:6px 0;font-size:12px"><b>%s</b> %s</div>'%(dot.get(s,"#888"),e(tid),e(desc))
cols=""
for ex in sorted(tasks.keys()):
    items=tasks[ex]
    nq=sum(1 for i in items if i[0]=="queued"); nw=sum(1 for i in items if i[0]=="wip"); nd=sum(1 for i in items if i[0]=="done")
    head='<h3 style="color:#8ab4f8;border-bottom:1px solid #333;padding-bottom:4px;position:sticky;top:0;background:#0b0b10">%s <span style="font-size:11px;color:#777">🟡%d 🟠%d 🟢%d</span></h3>'%(e(ex),nq,nw,nd)
    body="".join(card(*i) for i in sorted(items, key=lambda x:{"wip":0,"queued":1,"done":2}[x[0]])[:60]) or '<div style="color:#555;font-size:12px">— нет задач —</div>'
    cols+='<div style="flex:0 0 240px;max-height:70vh;overflow:auto">%s%s</div>'%(head,body)
slots=[]
for f in sorted(glob.glob(R+"/control_reports/slot*.txt")):
    try: slots.append((os.path.basename(f)[:-4], open(f).read().strip()[-180:]))
    except: pass
agents=[l for l in svc_lines if any(k in l.lower() for k in ("selfwork","nox_","worker","agent","dl_daemon","poll","astra"))]
out=['<!doctype html><html><head><meta charset=utf-8><meta http-equiv=refresh content=30><title>NOX TASKS</title></head>',
'<body style="background:#0b0b10;color:#cfd3dc;font:13px/1.5 ui-sans-serif,system-ui;padding:16px">',
'<h2>NOX — исполнители и их очереди <span style="font-size:12px;color:#777">(%s UTC · обновление 30с)</span></h2>'%time.strftime("%Y-%m-%d %H:%M:%S"),
'<div style="display:flex;gap:14px;overflow-x:auto;padding-bottom:8px">%s</div>'%(cols or '<div style="color:#555">нет данных об исполнителях/очередях</div>'),
'<h3 style="margin-top:18px;color:#c792ea">Исполнительная карта — слоты</h3><pre style="font-size:11px;color:#9aa;white-space:pre-wrap">']
for name,tail in slots[-20:]: out.append("### %s\n%s\n"%(e(name),e(tail)))
out.append('</pre><h3 style="color:#c792ea">Службы/агенты</h3><pre style="font-size:11px;color:#9aa;white-space:pre-wrap">%s</pre></body></html>'%e("\n".join(agents)[:1600]))
tmp=WD+"/tasks.html.tmp"; open(tmp,"w").write("\n".join(out)); os.replace(tmp, WD+"/tasks.html")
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
echo "tasks.html (колонка на исполнителя) пишется в: $WD -> /tasks.html"
