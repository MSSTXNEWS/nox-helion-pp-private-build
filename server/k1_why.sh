cd /workspace/nox/web/pkg/server
s(){ cut -c1-170; }
echo "== BACKEND"; grep -n -E "backend.{0,6}[=:] *['\"](fast|full|cascade)|full_cascade_bound|native_token_budget|cascade_config *=|def _k1_fast_ok|_k1_fast_ok\(" chat_core.py web_server.py | head -14 | s
L=$(grep -n "native_token_budget_not_bound" chat_core.py | head -1 | cut -d: -f1); [ -n "$L" ] && sed -n "$((L-8)),$((L+1))p" chat_core.py | s
echo "== TIME"; grep -rn -E "МСК|московск|utcnow|gmtime" --include=*.py . | grep -v "\.bak" | head -10 | s; date +%Z; date -u +%H:%M; TZ=Europe/Moscow date +%H:%M
echo "== STEP0"; grep -rl "ШАГ 0" --include=*.py --include=*.txt --include=*.md --include=*.json . /workspace/nox/config /workspace/nox/prompts 2>/dev/null | grep -v -E "web_conv|\.bak" | head -6; grep -rn "ШАГ 0" --include=*.py . 2>/dev/null | grep -v bak | head -4 | s
echo "== CONTEXT"; grep -rn -i -E "WorkingContext|supercontext|суперконтекст|ядро созна|conscious" --include=*.py . | grep -v bak | head -8 | s
echo "== 8200"; ss -ltnp 2>/dev/null | grep -E ":8200 |:8190 |:8104 " | s; grep -rn "8200" /etc/supervisor* /workspace/nox/*.yaml /workspace/nox/config 2>/dev/null | head -5 | s; grep -rl -E "8200" /workspace/nox/scripts /workspace/nox/cascade* 2>/dev/null | head -6
echo "== SLOTS"; for p in 6020; do curl -s -m 4 http://127.0.0.1:$p/slots | python3 -c 'import sys,json;d=json.load(sys.stdin);print("slots",len(d),"busy",sum(bool(x.get("is_processing")) for x in d))' 2>/dev/null; done; ps -eo pid,pcpu,etime,args | grep -E "swarm|draft" | grep -v grep | head -4 | s
echo "== TURN"; for q in "что такое атом"; do curl -s -N -m 80 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8091' -d "{\"conversation_id\":\"qa-why\",\"message\":\"$q\",\"mode\":\"instant\",\"length\":\"normal\"}" | python3 -c 'import sys,time
t0=time.time()
for i,l in enumerate(sys.stdin):
    if i<6 or "delta" not in l[:40]: print(round(time.time()-t0,1), l.strip()[:200])
    if i>400: break' | head -12; done
