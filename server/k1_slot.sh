cd /workspace/nox
echo == SLOTS; curl -s -m 8 127.0.0.1:6020/slots | python3 -I -c "import json,sys;d=json.load(sys.stdin);print(len(d),'busy',sum(1 for x in d if x.get('is_processing')))"
for m in nox x; do printf "8104 model=$m stream: "; curl -s -N -m 40 -o /tmp/_s.txt -w '%{http_code} first=%{time_starttransfer}s total=%{time_total}s ' 127.0.0.1:8104/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"'$m'","stream":true,"max_tokens":40,"messages":[{"role":"user","content":"Сколько 17*23?"}],"chat_template_kwargs":{"enable_thinking":false}}'; head -c 200 /tmp/_s.txt; echo; done
echo == WHO; ss -tnp 2>/dev/null | grep -E ':(6020|8104) ' | grep ESTAB | grep -oE 'pid=[0-9]+' | sort | uniq -c | while read n p; do echo "$n ${p#pid=} $(tr '\0' ' ' </proc/${p#pid=}/cmdline | cut -c1-110)"; done
echo == SWARM; ps -eo pid,etime,args | grep -E "_swarm_drafts|selfloop|judge|organ" | grep -v grep | cut -c1-150
