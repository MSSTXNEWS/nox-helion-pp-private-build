#!/bin/bash
# Рой на 100 одновременных запросов: замер каждой модели, перезапуск только цикла selfloop, отчёт в 03_BUS.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP state/bus/OFF /run/nox/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
R=$ROOT/state/lanes_repo; REF=refs/remotes/cl/apk; S=$ROOT/patches/selfloop2_src; O=/tmp/nox_swarm.txt
mkdir -p "$S"; git -C $R archive $REF server/selfloop2 | tar -x -C "$S" --strip-components=2 || { echo "НЕ СКАЧАНО"; exit 1; }
{
echo "== замер: запросов сразу -> успешно, секунд, токенов/с"
python3 - <<'PY'
import json,time,urllib.request,concurrent.futures as cf
def http(u,b=None,t=90):
    return json.load(urllib.request.urlopen(urllib.request.Request(u,json.dumps(b).encode() if b else None,{'Content-Type':'application/json'}),timeout=t))
for p in (6020,5930,8104,8122,8190):
    base=f'http://127.0.0.1:{p}'
    try: m=http(base+'/v1/models',t=5)['data'][0]['id']
    except Exception as e: print(f':{p} нет ({str(e)[:50]})'); continue
    try: slots=http(base+'/props',t=5).get('total_slots')
    except Exception: slots='не сообщает'
    print(f':{p} слотов на сервере: {slots}')
    def one(i):
        try:
            r=http(base+'/v1/chat/completions',{'model':m,'messages':[{'role':'user','content':f'Назови {i%9+2} шагов проверки кода.'}],'max_tokens':64,'chat_template_kwargs':{'enable_thinking':False}},60)
            return r.get('usage',{}).get('completion_tokens',0)
        except Exception: return None
    for n in (1,16,100):
        t=time.time()
        with cf.ThreadPoolExecutor(n) as ex: res=list(ex.map(one,range(n)))
        dt=time.time()-t; ok=[x for x in res if x is not None]
        print(f'   {n:>3} -> {len(ok)} за {dt:.1f} с, {sum(ok)/dt:.0f} ток/с')
PY
echo "== задачи GENESIS XI в начало очереди"
mkdir -p "$ROOT/staging/swarm" "$ROOT/staging/genesis"
git -C $R show $REF:server/genesis/psyche.py > "$ROOT/staging/genesis/psyche.py"
git -C $R show $REF:server/genesis/genesis_tasks.jsonl > "$ROOT/staging/genesis/genesis_tasks.jsonl"
python3 - "$ROOT" <<'PY'
import json,os,sys
r=sys.argv[1]; f=r+'/staging/swarm/all_tasks.jsonl'
new=[dict(json.loads(l),status='open',line=i) for i,l in enumerate(open(r+'/staging/genesis/genesis_tasks.jsonl',encoding='utf-8'))]
ids={t['id'] for t in new}
old=[]
if os.path.exists(f):
    for l in open(f,encoding='utf-8'):
        try:
            if json.loads(l).get('id') not in ids: old.append(l)
        except ValueError: pass
with open(f+'.tmp','w',encoding='utf-8') as w:
    w.writelines(json.dumps(t,ensure_ascii=False)+'\n' for t in new); w.writelines(old)
os.replace(f+'.tmp',f)
q=r+'/staging/queue'; os.makedirs(q,exist_ok=True); n=0
for t in new:
    p=q+'/'+t['id']+'.json'
    if os.path.exists(p): continue
    d={'id':t['id'],'goal':t['text'],'canon_ids':[t['id']],'priority':0,'source':'genesis','target':'tools/generated/'+t['id'].lower().replace('-','_')+'.py'}
    with open(p+'.tmp','w',encoding='utf-8') as w: json.dump(d,w,ensure_ascii=False)
    os.replace(p+'.tmp',p); n+=1
print('в очередь с приоритетом 0:',n)
print('GENESIS:',len(new),'| всего задач:',len(new)+len(old))
PY
echo "== рой на 100"
pkill -f 'staging/selfloop/selfloop\.py --loop' && sleep 3
P(){ echo "http://127.0.0.1:$1/v1"; }
export SELFLOOP_API="$(P 6020)" SELFLOOP_REVIEW_APIS="$(P 5930)" SELFLOOP_INTERVAL=15 SELFLOOP_CANON_TASKS="$ROOT/staging/swarm/all_tasks.jsonl"
export SELFLOOP_ACCEL_ENDPOINTS="$(P 6020),$(P 5930),$(P 8104),$(P 8122),$(P 8190)" SELFLOOP_ACCEL_HEAVY_PORT=6020
export SELFLOOP_WORKERS=100 SELFLOOP_ACCEL_MAX_WORKERS=100 SELFLOOP_ACCEL_PER_ENDPOINT=100 SELFLOOP_ACCEL_NOSLOT=10 SELFLOOP_MAX_TASKS=100 SELFLOOP_CANON_BATCH=200 SELFLOOP_MAX_CALLS_PER_HOUR=100000
: > "$ROOT/staging/selfloop/selfloop.err.log" 2>/dev/null
bash "$S/install_selfloop.sh" | tail -14
sleep 90
python3 -c "
import json,collections,os
r='$ROOT/staging'
t=json.load(open(r+'/state/ledger.json')).get('tasks',{})
print('по статусам:',dict(collections.Counter(x.get('status') for x in t.values())))
print('в очереди файлов:',len(os.listdir(r+'/queue')))"
echo "соединений к моделям сейчас: $(ss -tn state established 2>/dev/null | grep -cE ':(6020|5930|8104|8122|8190) *$')"
pgrep -af 'selfloop\.py --loop' || echo "цикл НЕ работает"
echo "-- журнал ошибок"; tail -6 "$ROOT/staging/selfloop/selfloop.err.log" 2>/dev/null
grep -hE "Error|FAIL" "$S"/logs/test_*.log 2>/dev/null | head -5
echo "-- журнал цикла"; tail -6 "$ROOT/staging/selfloop/selfloop.out.log" 2>/dev/null | cut -c1-300
ls -t "$ROOT"/staging/receipts/* 2>/dev/null | head -4 | while read -r f; do echo "$(basename "$f"): $(tail -c 250 "$f")"; done
free -g | head -2; nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader
} 2>&1 | tee $O
CFG=secrets/drive_media_gdrive.conf; REM=$(rclone --config $CFG listremotes 2>/dev/null | head -1)
rclone --config $CFG --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto $O "${REM}TO_OM-AI-004 — OM-AI-001 — рой $(date +%H%M).txt" 2>/dev/null && echo "отправлено на Диск" || echo "на Диск НЕ отправлено"
echo "== КОНЕЦ"
