#!/bin/bash
# read-only probe
R=/workspace/nox; cd $R
h(){ echo; echo "=== $*"; }
h services; supervisorctl status 2>&1 | head -40
h ports; for p in 8104 8110 8111 8112 8290 8115 8121 8120 8082 8083 8200 18220 18221 8091 18797 8098 8097 8300; do a=$(curl -s -m4 -o /tmp/_p -w '%{http_code}' http://127.0.0.1:$p/v1/models); b=$(curl -s -m4 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/health); echo "$p models=$a health=$b $( [ $a = 200 ] && grep -o '"id":"[^"]*"' /tmp/_p | head -6 | tr '\n' ' ')"; done
h procs; ps -eo rss,etimes,args | grep -E 'llama-server|llama-swap|litellm|whisper|piper|silero|regulator|governor|nox_' | grep -v grep | cut -c1-230 | head -50
h resources; nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu --format=csv,noheader; free -g | head -2; df -BG $R | tail -1
h gpu_apps; nvidia-smi --query-compute-apps=used_memory,process_name --format=csv,noheader | head
h state_files; for f in body_state.json orch/chat_hold; do p=$R/state/$f; if [ -e $p ]; then echo "$f age=$(( $(date +%s)-$(stat -c %Y $p) ))s"; head -c 700 $p; echo; else echo "$f MISSING"; fi; done
h soul_files; find $R -maxdepth 5 \( -name core.yaml -o -name 'core.yaml.sig' -o -name life_chapters.jsonl -o -name views.sqlite -o -name '*ledger*' -o -name body_state.json -o -name '*e2e*' -o -name '*alive*' \) -not -path '*/node_modules/*' 2>/dev/null | head -30
h sqlite; python3 - <<'P'
import sqlite3,glob,os,time
R='/workspace/nox'
fs=sorted(set(glob.glob(R+'/state/*.sqlite')+glob.glob(R+'/state/*.db')+glob.glob(R+'/state/*/*.sqlite')+glob.glob(R+'/data/*.sqlite')+glob.glob(R+'/memory/*.sqlite')),key=os.path.getmtime,reverse=True)[:12]
for f in fs:
    try:
        c=sqlite3.connect('file:%s?mode=ro'%f,uri=True,timeout=2);t=[r[0] for r in c.execute("select name from sqlite_master where type='table'")]
        print(f[len(R):],int(time.time()-os.path.getmtime(f)),'s',[(x,c.execute('select count(*) from "%s"'%x).fetchone()[0]) for x in t[:10]])
    except Exception as e: print(f,e)
P
h web_banned; grep -rIilE '/api/market|USE_MOCK|mock-catalog|uncensored|shepherd|intro\.js' $R/web/site --exclude-dir=node_modules 2>/dev/null | head; echo "--end"
h old_models_in_config; grep -rIlE 'Qwen3\.6|Qwen3\.8-27B|HY-MT1\.5' $R/config $R/services $R/deploy 2>/dev/null | head; echo "--end"
h guard_in_chat; grep -nIE 'Qwen3Guard|Llama-Guard|:8121|:8120|8121|fail.?closed' $R/web/web_server.py $R/services/*chat* $R/services/*gate* 2>/dev/null | cut -c1-160 | head -15
h turn_code; f=$(grep -rIl '/api/turn' $R --include=*.py 2>/dev/null | grep -vE 'test|generated|canon_v' | head -12); echo "$f"; for k in chat_hold WorkingContext core_ok '"core"' body_state S03 nox_mem 18220 8104 8110 8111 8112 8290 turn/stop stop_epoch; do echo "$k: $(grep -l -- "$k" $f 2>/dev/null | tr '\n' ' ')"; done
h deploy_flags; grep -rInE 'ALLOW_DEPLOY|allow_deploy|sandbox_mode' $R/config $R/deploy $R/services 2>/dev/null | cut -c1-150 | head -20
h cron; crontab -l 2>/dev/null | grep -v '^#' | cut -c1-160
h quiet_budget; grep -rIlE 'quiet_hours|тихие часы|initiative_budget' $R/services $R/config 2>/dev/null | head
h aegis; curl -s -m5 -o /dev/null -w 'aegis=%{http_code}\n' http://127.0.0.1:8091/api/aegis; curl -s -m5 -o /dev/null -w 'market=%{http_code}\n' http://127.0.0.1:8091/api/market/list
h voice_ru; ls $R/services 2>/dev/null | grep -iE 'voice|tts|stt|asr|translat' | head
