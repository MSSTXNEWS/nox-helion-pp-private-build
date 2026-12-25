cd /workspace/nox
for q in "почему небо голубое" "кто ты" "сколько времени сейчас" "что такое квантовый компьютер" "придумай три названия для кофейни"; do
 echo "== $q"
 curl -s -N -m 60 -X POST http://127.0.0.1:8091/api/turn -H 'Content-Type: application/json' -H 'Origin: http://127.0.0.1:8091' -d "{\"conversation_id\":\"qa-q$RANDOM\",\"message\":\"$q\",\"mode\":\"instant\",\"length\":\"normal\"}" -w '\n[%{http_code} %{time_total}s]\n' | python3 -c 'import sys,json
t="";e=""
for l in sys.stdin:
    l=l.strip()
    if l.startswith("["): print(l); continue
    try: j=json.loads(l)
    except Exception: continue
    t+=j.get("delta") or j.get("text","") if j.get("type")=="delta" else ""
    if j.get("type") in("error","done"): e+=json.dumps(j,ensure_ascii=False)[:300]
print(t[:200]); print(e[:300])'
done
