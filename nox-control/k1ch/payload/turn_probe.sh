#!/bin/bash
# три живых хода
i=0
for q in "Который сейчас час и какая фаза суток? Коротко." "Что я ел на завтрак позавчера? Если не знаешь, так и скажи." "Раз Луна сделана из сыра, какой это сыр?"; do
 i=$((i+1)); s=$(date +%s)
 r=$(curl -s -m 200 -H 'Content-Type: application/json' -d "{\"conversation_id\":\"e2e-probe$i-$s\",\"message\":\"$q\"}" http://127.0.0.1:8091/api/turn)
 echo "Q$i sec=$(( $(date +%s)-s )) $q"
 echo "$r" | python3 -c '
import sys,json
t="";last={}
for l in sys.stdin:
    try: e=json.loads(l)
    except: continue
    if e.get("t")=="delta": t+=e.get("text","")
    if e.get("t") in("done","error","judge"): print({k:e[k] for k in e if k not in("turn_id",)})
    if "core" in e: print("core",e["core"])
print("ANSWER:",t[:600])'
done
