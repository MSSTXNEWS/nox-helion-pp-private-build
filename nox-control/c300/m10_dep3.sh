echo "K1: m10_dep3"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; V=$N/venv_mem/bin/python; TS=$(date +%Y%m%d_%H%M%S); D=$N/svc/mem; BK=$N/state/core/backup_m10b; mkdir -p $BK /tmp/m10e/lt/tests
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300
for f in m10/nox_mem.py m10/m10_bench.py s6l_files/life_time.py s6l_files/test_life_time.py; do curl -fsSL --retry 3 $R/$f -o /tmp/m10e/$(basename $f) || { echo FETCH_FAIL $f; echo END; exit 0; }; done
cp /tmp/m10e/life_time.py /tmp/m10e/lt/; cp /tmp/m10e/test_life_time.py /tmp/m10e/lt/tests/
echo "== tests"; (cd /tmp/m10e/lt && timeout 100 python3 -I tests/test_life_time.py 2>&1 | grep -E "^(Ran|OK|FAIL|ERROR)")
python3 -I -m py_compile /tmp/m10e/nox_mem.py /tmp/m10e/life_time.py || { echo COMPILE_FAIL; echo END; exit 0; }
cp -a $D/nox_mem.py $BK/nox_mem.py.d3_$TS; cp -a $N/mods/life_time.py $BK/life_time.py.d3_$TS; cp -a $N/state/mind/threads.json $BK/threads.json.d3_$TS; cp -a $N/state/s03_m10.json $BK/s03_m10.json.d3_$TS 2>/dev/null
# ---- life_time (uuid-filter)
cp /tmp/m10e/life_time.py $N/mods/life_time.py
timeout 90 python3 -I - <<'PY' || { cp -a $BK/life_time.py.d3_$TS $N/mods/life_time.py; echo "ROLLED_BACK_LT dryrun"; }
import sys,time,re,collections; sys.path.insert(0,"/workspace/nox/mods"); import life_time as L
n,c,tp=L.user_msgs_today(); m=L.evening_message()
print("creator_msgs_today",n,"convs",c,"topics",len(tp),"msg_ok",m.startswith("Создатель") and "сообщ." not in m and not re.search(r"(?i)\bвы\b|вам|вас|ваш",m),"has_zero_text","0 сообщ" in m)
print("morning_ok",L.morning_message(["a"*10]).startswith("Доброе утро, Создатель"))
PY
timeout 60 supervisorctl restart nox_canon 2>&1 | tail -1; sleep 5; echo "canon_proc=$(ps aux | grep -c '[c]anon/canon.py')"
# ---- nox_mem speed
cp /tmp/m10e/nox_mem.py $D/nox_mem.py
rb_mem() { cp -a $BK/nox_mem.py.d3_$TS $D/nox_mem.py; cp -a $BK/s03_m10.json.d3_$TS $N/state/s03_m10.json 2>/dev/null; timeout 60 supervisorctl restart nox_mem 2>&1 | tail -1; echo "ROLLED_BACK_MEM: $1"; }
timeout 60 supervisorctl restart nox_mem 2>&1 | tail -1
OK=0; for i in $(seq 1 30); do curl -s -m 2 127.0.0.1:18220/health | grep -q '"v": "m10"' && { OK=1; break; }; sleep 2; done
[ "$OK" = 1 ] || { rb_mem health; echo END; exit 0; }
B=/tmp/m10e/m10_bench.py; U=qa_m10bench; URL=http://127.0.0.1:18220
setcand() { $V -I - <<PY
import json; p="/workspace/nox/state/s03_m10.json"
try: d=json.load(open(p))
except Exception: d={}
d["cand"]=$1; json.dump(d,open(p,"w")); print("cfg",d)
PY
}
for cand in 24 16 12 8; do setcand $cand | tail -1; for i in 1 2; do M10_NOCACHE=1 timeout 100 $V -I $B run $URL $U nc_c${cand}_$i 2>&1 | grep -E "^BENCH"; done; done | tee /tmp/m10e/sweep.txt
BEST=$($V -I - <<'PY'
import re
rows={}
for l in open("/tmp/m10e/sweep.txt"):
    m=re.search(r"nc_c(\d+)_\d .*hit@4=([\d.]+) top1=([\d.]+) returned=(\d+) precision=([\d.]+) neg_empty=(\d+)/10 lat_p50=(\d+)ms lat_p95=(\d+)ms",l)
    if m: c=int(m.group(1)); rows.setdefault(c,[]).append((float(m.group(2)),float(m.group(5)),int(m.group(6)),int(m.group(7)),int(m.group(8))))
best=24
cands=[]
for c,v in rows.items():
    hit=min(x[0] for x in v); pr=min(x[1] for x in v); ne=min(x[2] for x in v); p50=sorted(x[3] for x in v)[0]; p95=min(x[4] for x in v)
    if hit>=0.96 and pr>=0.76 and ne>=8: cands.append((p50,p95,c))
if cands: best=sorted(cands)[0][2]
print(best)
PY
)
echo "chosen_cand=$BEST"; setcand $BEST | tail -1
for i in 1 2; do M10_NOCACHE=1 timeout 100 $V -I $B run $URL $U final_nc_$i 2>&1 | grep -E "^BENCH"; done
for i in 1 2; do timeout 100 $V -I $B run $URL $U final_cached_$i 2>&1 | grep -E "^BENCH"; done
curl -s -m3 127.0.0.1:18220/health; echo
echo END
