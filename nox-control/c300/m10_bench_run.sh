echo "K1: m10_bench_run"
N=/workspace/nox; B=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/main/nox-control/c300/m10
curl -fsSL $B/m10_bench.py -o /tmp/m10_bench.py
PY=$N/venv_mem/bin/python; U=qa_m10bench; URL=http://127.0.0.1:18220
n=$(curl -s -m5 -X POST $URL/list -d "{\"user\":\"$U\",\"n\":5}" | $PY -c "import sys,json;print(len(json.load(sys.stdin)['items']))")
echo "seeded_before=$n"
if [ "$n" = "0" ]; then $PY /tmp/m10_bench.py seed $URL $U; $PY /tmp/m10_bench.py fixts $N/state/core/s03.db $U; fi
for i in 1 2; do $PY /tmp/m10_bench.py run $URL $U ${1:-before}$i 2>&1 | grep -E "BENCH|TEMP"; done
echo "--- stage timing"
$PY - <<'PY'
import json,time,urllib.request as ur
def P(u,o,t=5):
    s=time.time(); r=ur.urlopen(ur.Request(u,json.dumps(o).encode(),{"Content-Type":"application/json"}),timeout=t).read(); return (time.time()-s)*1000,r
for name,u,o in (("embed","http://127.0.0.1:8082/embed",{"texts":["Куда я ездил на рыбалку?"]}),("rerank","http://127.0.0.1:8083/rerank",{"q":"Куда я ездил?","docs":["Пользователь ездил на Селигер"]*20})):
    L=sorted(P(u,o)[0] for _ in range(20)); print(name,"p50=%.0f p95=%.0f ms"%(L[10],L[18]))
PY
echo END
