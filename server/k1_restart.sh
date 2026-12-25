#!/bin/bash
# Запускает владелец на K1: перезапуск каскада (8126) и веб-чата (8091), свежий веб, тест + рой, счётчик роя в веб.
# Перезапускаются только nox_micro_cortex_8126 и nox_web_server. Страница пропадёт на несколько секунд.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP state/bus/OFF /run/nox/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
R=$ROOT/state/lanes_repo; REF=refs/remotes/cl/apk
for n in nox_micro_cortex_8126 nox_web_server; do supervisorctl restart $n; done
for p in 8126 8091; do
  ok=нет; for i in $(seq 1 40); do c=$(curl -s -m 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health); [ "$c" != 000 ] && { ok="отвечает ($c)"; break; }; sleep 1; done; echo "порт $p: $ok"
done
for s in k1_web k1_heal; do git -C $R show $REF:server/$s.sh | bash; done
cat > /tmp/nox_swarm_stat.py <<'PY'
import json,os,time
root='/workspace/nox/staging'; out='/workspace/nox/web/site/citadel-test/swarm.json'
def n(p):
    try: return sum(1 for _ in open(p,encoding='utf-8'))
    except OSError: return 0
while not any(os.path.exists('/workspace/nox/'+s) for s in ('STOP','state/STOP','channel/STOP','state/bus/OFF')):
    try: led=json.load(open(root+'/state/ledger.json',encoding='utf-8')).get('tasks',{})
    except (OSError,ValueError): led={}
    j={'at':time.strftime('%H:%M UTC',time.gmtime()),'tasks':n(root+'/swarm/all_tasks.jsonl'),
       'queued':len(os.listdir(root+'/queue')) if os.path.isdir(root+'/queue') else 0,
       'done':sum(1 for t in led.values() if t.get('status') in ('STAGED','PROMOTED'))}
    try: json.dump(j,open(out,'w',encoding='utf-8'),ensure_ascii=False)
    except OSError: pass
    time.sleep(30)
PY
pkill -f nox_swarm_stat.py; nohup nice -n 19 python3 /tmp/nox_swarm_stat.py >/dev/null 2>&1 &
sleep 3; echo "счётчик роя: $(cat $ROOT/web/site/citadel-test/swarm.json 2>/dev/null || echo нет)"
echo "== ГОТОВО. В браузере Ctrl+F5"
