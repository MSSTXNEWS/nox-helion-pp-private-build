#!/bin/bash
# Физический тест NOX + самоисправление на двух моделях каскада. Запускает владелец на K1.
# Проверяет живые функции, печатает таблицу, ставит несработавшее задачами в самодописание.
# Боевые файлы не меняет (исправления идут в staging, перенос - только лидер). Перезапускает только цикл selfloop.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP state/bus/OFF /run/nox/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
R=$ROOT/state/lanes_repo; REF=refs/remotes/cl/apk; S=$ROOT/patches/selfloop2_src; O=/tmp/nox_heal.txt
mkdir -p "$S"; git -C $R archive $REF server/selfloop2 | tar -x -C "$S" --strip-components=2 || { echo "НЕ СКАЧАНО"; exit 1; }
cat > /tmp/nox_heal.py <<'PY'
import json,urllib.request,subprocess,shutil,time,os
rows=[]; fails=[]; alive=[]
def http(url,body=None,t=30):
    d=json.dumps(body).encode() if body is not None else None
    r=urllib.request.urlopen(urllib.request.Request(url,d,{'Content-Type':'application/json'}),timeout=t)
    return r.status,r.read().decode('utf-8','replace')
def check(tid,name,fn):
    try: ok,fact=fn()
    except Exception as e:
        ok,fact=False,str(e)[:90]
        if hasattr(e,'read'): fact+=' '+e.read(160).decode('utf-8','replace').replace('\n',' ').replace('|','/')
    rows.append((tid,name,'РАБОТАЕТ' if ok else 'НЕТ',fact))
    if not ok: fails.append((tid,name,fact))
def model(port):
    def f():
        t=time.time(); m=json.loads(http(f'http://127.0.0.1:{port}/v1/models',t=5)[1])['data'][0]['id']
        a=json.loads(http(f'http://127.0.0.1:{port}/v1/chat/completions',{'model':m,'messages':[{'role':'user','content':'Ответь одним словом: готов?'}],'max_tokens':48,'chat_template_kwargs':{'enable_thinking':False}},25)[1])
        txt=(a['choices'][0]['message'].get('content') or '').strip()
        if txt: alive.append((port,m))
        return bool(txt),f'{m[:40]} {int((time.time()-t)*1000)} мс' if txt else f'{m[:40]}: пустой ответ'
    return f
for p in (6020,5930,8104,8122,8190,5808): check(f'T-MODEL-{p}',f'модель :{p}',model(p))
def cascade():
    c=json.loads(http('http://127.0.0.1:8126/v1/true_cascade',{'query':'Как NOX стать умнее за месяц? Причины, риски, план.','force_deep':True},40)[1])
    bad=[f"{k}:{v.get('err')}" for k,v in (c.get('branches_diag') or {}).items() if not v.get('ok')]
    n=len(c.get('branches_used') or []); return n>=3,f"веток {n}/4 {c.get('mode')} {' '.join(bad)}"[:110]
check('T-CASCADE','каскад, не меньше 3 веток из 4',cascade)
def chat():
    s,a=http('http://127.0.0.1:8091/api/turn',{'conversation_id':'claude-heal','message':'Разложи по шагам: как тебе проверять свои ответы?','mode':'auto','length':'long','source':'full'},90)
    low=a.lower()
    if 'лимит токенов' in low or '"length"' in low and 'finish' in low: return False,'ответ обрезан лимитом токенов'
    fast='"fast"' in a
    return (len(a)>100 and not fast), ('чат идёт быстрым путём, не через каскад' if fast else f'{len(a)} байт')
check('T-CHAT-CASCADE','чат веба отвечает через каскад',chat)
for tid,name,path in (('T-STATUS','статус ядра','/api/nox/status'),('T-MEMORY','память (факты)','/api/nox/memory/facts'),('T-HISTORY','история диалогов','/api/nox/history'),
    ('T-TRAIN','обучение (статус)','/api/nox/training/status'),('T-ACTIVITY','активность','/api/nox/activity'),('T-CHANGES','журнал изменений','/api/nox/changes'),
    ('T-REMIND','напоминания','/api/nox/reminders'),('T-PROC','процессы','/api/nox/system/processes'),('T-NOTIFY','уведомления','/api/notifications'),('T-WEB','новый веб','/web/citadel-test/index.html')):
    check(tid,name,lambda path=path:(lambda r:(r[0]==200,f'HTTP {r[0]}'))(http('http://127.0.0.1:8091'+path)))
def services():
    out=subprocess.run(['supervisorctl','status'],capture_output=True,text=True,timeout=20).stdout.splitlines()
    bad=[l.split()[0] for l in out if l and 'RUNNING' not in l]
    return bool(out) and not bad, ', '.join(bad)[:110] or f'{len(out)} RUNNING'
check('T-SERVICES','все службы запущены',services)
def vram():
    free=max(int(x) for x in subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True).split())/1024
    return free>=3,f'свободно {free:.1f} ГиБ'
check('T-VRAM','резерв видеопамяти >=3 ГиБ',vram)
def disk():
    f=shutil.disk_usage('/workspace').free/2**30; return f>=22,f'свободно {f:.0f} ГиБ'
check('T-DISK','резерв диска >=22 ГиБ',disk)
print('| ID | что проверено | итог | факт |\n|---|---|---|---|')
for r in rows: print('| '+' | '.join(r)+' |')
print(f'\nработает {len(rows)-len(fails)} из {len(rows)}; нет: {len(fails)}')
try:
    n=sum(1 for _ in open('/workspace/nox/patches/selfloop2_src/tasks.jsonl',encoding='utf-8'))
    print(f'пунктов канона в очереди самодописания: {n}; по ним физического теста НЕТ, статус не проверен')
except OSError: pass
# две разные живые модели: пишет и проверяет
order=[6020,5930,8190,8122,8104,5808]; live=sorted(alive,key=lambda x:order.index(x[0]))
pair=live[:1]+[x for x in live[1:] if x[1]!=live[0][1]][:1]
json.dump({'pair':[p for p,_ in pair],'fails':fails},open('/tmp/nox_heal.json','w'),ensure_ascii=False)
PY
{
python3 /tmp/nox_heal.py
read A B <<<"$(python3 -c 'import json;print(*json.load(open("/tmp/nox_heal.json"))["pair"])')"
echo "== задачи для роя"
python3 - <<'PY'
import os,json,hashlib
root='/workspace/nox'; seen=set(); out=[]; src={}
skip=('/models','/venv','/node_modules','/.git','/web','/patches','/logs','/receipts','/ledger','/secrets','/backup','/staging')
def add(o,f):
    if not isinstance(o,dict) or str(o.get('status','open')).lower() in ('done','pass','closed','completed'): return
    t=next((o[k] for k in ('text','goal','task','title','prompt') if isinstance(o.get(k),str) and len(o[k])>12),None)
    if not t: return
    h=hashlib.sha1(t.strip().encode()).hexdigest()[:16]
    if h in seen: return
    seen.add(h); src[f]=src.get(f,0)+1
    out.append({'id':str(o.get('id') or 'Q:'+h),'text':t,'status':'open','line':len(out),'topics':o.get('topics') or []})
files=[root+'/patches/selfloop2_src/tasks.jsonl']
for d,dirs,fs in os.walk(root):
    if any(x in d for x in skip): dirs[:]=[]; continue
    files+=[os.path.join(d,f) for f in fs if not any(x in (d+'/'+f).lower() for x in ('journal','sft','outcome','distill','archive')) and f.endswith(('.jsonl','.json')) and any(w in (d+f).lower() for w in ('task','queue','backlog','canon','zadach'))]
for f in files:
    try:
        if os.path.getsize(f)>200*2**20: continue
        with open(f,encoding='utf-8') as fh:
            if f.endswith('.jsonl'):
                for l in fh:
                    try: add(json.loads(l),f)
                    except ValueError: pass
            else:
                j=json.load(fh)
                for o in (j if isinstance(j,list) else j.get('tasks') or j.get('items') or [j]): add(o,f)
    except (OSError,ValueError,AttributeError,UnicodeDecodeError): pass
import time
heal=[{'id':f'HEAL-{t}-{time.strftime("%d%H")}','text':f'Не работает: {n}. Факт: {fc}. Напиши диагностику и безопасное исправление с тестом.','status':'open','line':-1,'topics':['self_write']} for t,n,fc in json.load(open('/tmp/nox_heal.json'))['fails']]
out=heal+out
print('из них на исправление несработавшего:',len(heal))
os.makedirs(root+'/staging/swarm',exist_ok=True)
with open(root+'/staging/swarm/all_tasks.jsonl','w',encoding='utf-8') as w:
    for o in out: w.write(json.dumps(o,ensure_ascii=False)+'\n')
print('настоящих задач в очереди (без повторов):',len(out))
for f,n in sorted(src.items(),key=lambda x:-x[1])[:8]: print('  ',n,f)
PY
echo "== самоисправление"
if [ -z "$B" ]; then echo "нет двух живых разных моделей - цикл не перенастроен"; else
  echo "пишет :$A, проверяет :$B"
  pkill -f 'staging/selfloop/selfloop\.py --loop' && sleep 3
  export SELFLOOP_API="http://127.0.0.1:$A/v1" SELFLOOP_REVIEW_APIS="http://127.0.0.1:$B/v1" SELFLOOP_INTERVAL=30 SELFLOOP_CANON_TASKS="$ROOT/staging/swarm/all_tasks.jsonl"
  P(){ echo "http://127.0.0.1:$1/v1"; }
  export SELFLOOP_ACCEL_ENDPOINTS="$(P 6020),$(P 5930),$(P 8104),$(P 8122),$(P 8190),$(P 5808)" SELFLOOP_ACCEL_HEAVY_PORT=6020
  export SELFLOOP_WORKERS=8 SELFLOOP_ACCEL_MAX_WORKERS=8 SELFLOOP_MAX_TASKS=16 SELFLOOP_CANON_BATCH=64 SELFLOOP_MAX_CALLS_PER_HOUR=2000
  bash "$S/install_selfloop.sh" | tail -8
  sleep 20; pgrep -af 'selfloop\.py --loop' || echo "цикл НЕ работает"
fi
} 2>&1 | tee $O
CFG=secrets/drive_media_gdrive.conf; REM=$(rclone --config $CFG listremotes 2>/dev/null | head -1)
rclone --config $CFG --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto $O "${REM}TO_OM-AI-004 — OM-AI-001 — тест $(date +%H%M).txt" 2>/dev/null && echo "отправлено на Диск" || echo "на Диск НЕ отправлено"
echo "== КОНЕЦ"
