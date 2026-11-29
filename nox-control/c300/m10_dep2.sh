echo "K1: m10_dep2"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; V=$N/venv_mem/bin/python; TS=$(date +%Y%m%d_%H%M%S)
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300
BK=$N/state/core/backup_m10b; mkdir -p $BK /tmp/m10d/lt/tests
for f in m10/nox_mem.py m10/living_patch.py s6l_files/life_time.py s6l_files/test_life_time.py; do curl -fsSL --retry 3 $R/$f -o /tmp/m10d/$(basename $f) || { echo FETCH_FAIL $f; echo END; exit 0; }; done
cd /tmp/m10d && cp life_time.py lt/ && cp test_life_time.py lt/tests/
echo "== tests life_time"; (cd lt && python3 -I tests/test_life_time.py 2>&1 | grep -E "^(Ran|OK|FAIL|ERROR)" )
python3 -I -m py_compile nox_mem.py living_patch.py || { echo COMPILE_FAIL; echo END; exit 0; }
# ---- backups
cp -a $N/mods/life_time.py $BK/life_time.py.$TS; cp -a $N/svc/living/living_svc.py $BK/living_svc.py.$TS; cp -a $N/svc/mem/nox_mem.py $BK/nox_mem.py.$TS
$V -I - <<PY
import sqlite3
s=sqlite3.connect("file:/workspace/nox/state/core/s03.db?mode=ro",uri=True); t=sqlite3.connect("$BK/s03_$TS.db"); s.backup(t); t.close(); print("db_backup_ok")
PY
cp -a $N/state/mind/threads.json $BK/threads.json.$TS 2>/dev/null
echo "== BEFORE numbers"
$V -I - <<'PY'
import sqlite3,json,time
c=sqlite3.connect("file:/workspace/nox/state/core/s03.db?mode=ro",uri=True)
print("owner_active",c.execute("select count(*) from s03_mem where user='owner' and status='active' and coalesce(archived,0)=0").fetchone()[0],
 "owner_active_from_qa_cid",c.execute("select count(*) from s03_mem where user='owner' and status='active' and coalesce(archived,0)=0 and (lower(cid) like 'qa%' or lower(cid) like 'rv%')").fetchone()[0])
th=json.load(open("/workspace/nox/state/mind/threads.json"))["threads"]; print("threads_open",sum(1 for t in th if t["status"]=="open"),"total",len(th))
PY
# ---- deploy life_time + living
start_living() { (cd $N/svc/living && setsid nohup $N/venv_living/bin/python living_svc.py </dev/null >logs/living.log 2>&1 &); for i in $(seq 1 25); do curl -s -m2 127.0.0.1:18215/health | grep -q '"ok": true' && return 0; sleep 2; done; return 1; }
rb_lt() { cp -a $BK/life_time.py.$TS $N/mods/life_time.py; cp -a $BK/living_svc.py.$TS $N/svc/living/living_svc.py; cp -a $BK/threads.json.$TS $N/state/mind/threads.json 2>/dev/null; supervisorctl restart nox_canon 2>&1 | tail -1; pkill -f living_svc.py; sleep 1; start_living; echo "ROLLED_BACK_LT: $1"; }
cp /tmp/m10d/life_time.py $N/mods/life_time.py
cp $BK/living_svc.py.$TS /tmp/m10d/living_svc.py && python3 -I /tmp/m10d/living_patch.py /tmp/m10d/living_svc.py && python3 -I -m py_compile /tmp/m10d/living_svc.py || { rb_lt patch_fail; echo END; exit 0; }
cp /tmp/m10d/living_svc.py $N/svc/living/living_svc.py
echo "== dry run on real state (no texts printed)"
cd $N/mods && python3 -I - <<'PY' || { cd /; rb_lt dryrun_fail; echo END; exit 0; }
import sys,time,json,re,glob,os; sys.path.insert(0,"/workspace/nox/mods"); import life_time as L
now=time.time(); n,c,tp=L.user_msgs_today(); m=L.evening_message()
print("creator_msgs_today",n,"convs",c,"topics",len(tp),"msg_len",len(m),"starts_Creator",m.startswith("Создатель"),"has_vy",bool(re.search(r"(?i)\bвы\b|вам|вас|ваш",m)),"has_abbr","сообщ." in m)
allc=0;crc=0
for f in glob.glob("/workspace/nox/state/web/web_conv/*.json"):
    if os.path.getmtime(f)<now-5*86400: continue
    allc+=1; crc+=L.is_creator_conv(os.path.basename(f)[:-5])
print("convs_5d_all",allc,"creator_like",crc)
th=L.extract_threads(L._convs("/workspace/nox",now-5*86400),now); print("threads_found_now",len(th),"kinds",sorted(t["kind"] for t in th),"summary_words",[len(t["summary"].split()) for t in th])
PY
cd /
supervisorctl restart nox_canon 2>&1 | tail -1; pkill -f living_svc.py; sleep 2; start_living; echo "living_health=$(curl -s -m4 127.0.0.1:18215/health | head -c 80)"; echo "canon_proc=$(ps aux | grep -c '[c]anon/canon.py')"
python3 -I - <<'PY2'
import sys,time,re; sys.path.insert(0,"/workspace/nox/mods"); import life_time as L,glob,os,collections
reg=L.update_registry(); print("registry_updated",L.thread_stats(reg))
d0=L.msk().replace(hour=0,minute=0,second=0,microsecond=0).timestamp(); pc=collections.Counter()
for cid,ms in L._convs("/workspace/nox",d0): pc[re.sub(r"[0-9a-f]{4,}","H",re.sub(r"\d+","N",str(cid)))[:20]]+=sum(1 for m in ms if m.get("role")=="user" and float(m.get("ts") or 0)>=d0)
print("today_creator_conv_id_patterns",pc.most_common(8))
PY2
sleep 5
$V -I - <<'PY'
import json
st=json.load(open("/workspace/nox/state/mind/initiative_v2.json")); print("initiative_v2",st.get("msk"),st.get("threads"),"sent_today",st.get("sent_today"),"last_reason",st.get("last_reason"))
th=json.load(open("/workspace/nox/state/mind/threads.json"))["threads"]; import collections
print("AFTER threads_open",sum(1 for t in th if t["status"]=="open"),"closed_reasons",dict(collections.Counter(t.get("why") for t in th if t["status"]=="closed")),"with_summary",sum(1 for t in th if t.get("summary")),"llm_summ",sum(1 for t in th if t.get("sum_by")=="llm"))
PY
[ "$(ps aux | grep -c '[c]anon/canon.py')" -ge 1 ] && curl -s -m4 127.0.0.1:18215/health | grep -q '"ok": true' || { rb_lt health; echo END; exit 0; }
# ---- nox_mem
D=$N/svc/mem
$V -I - <<'PY'
import sqlite3,time
c=sqlite3.connect("/workspace/nox/state/core/s03.db",timeout=10)
n=c.execute("update s03_mem set archived=1 where user='owner' and status='active' and coalesce(archived,0)=0 and (lower(cid) like 'qa%' or lower(cid) like 'rv%')").rowcount
c.execute("insert into s03_journal values(?,?,?,?)",(time.time(),"qa_quarantine",0,n)); c.commit(); print("qa_quarantined",n)
PY
cp /tmp/m10d/nox_mem.py $D/nox_mem.py
rb_mem() { cp -a $BK/nox_mem.py.$TS $D/nox_mem.py; supervisorctl restart nox_mem 2>&1 | tail -1; echo "ROLLED_BACK_MEM: $1"; }
supervisorctl restart nox_mem 2>&1 | tail -1
OK=0; for i in $(seq 1 30); do curl -s -m 2 127.0.0.1:18220/health | grep -q '"v": "m10"' && { OK=1; break; }; sleep 2; done
[ "$OK" = 1 ] || { rb_mem health; echo END; exit 0; }
curl -fsSL $R/m10/m10_bench.py -o /tmp/m10d/m10_bench.py
for i in 1 2 3; do $V -I /tmp/m10d/m10_bench.py run http://127.0.0.1:18220 qa_m10bench after$i 2>&1 | grep -E "BENCH|TEMP|Traceback"; done | tee /tmp/m10d/after.txt
HA=$(grep "^BENCH after1" /tmp/m10d/after.txt | sed 's/.*hit@4=\([0-9.]*\).*/\1/')
python3 -c "import sys;sys.exit(0 if float('${HA:-0}')>=0.96 else 1)" || { rb_mem bench_regress; echo END; exit 0; }
echo "== qa guard + dedup smoke"
$V -I - <<'PY'
import json,urllib.request as ur
def P(p,o): return json.loads(ur.urlopen(ur.Request("http://127.0.0.1:18220"+p,json.dumps(o).encode(),{"Content-Type":"application/json"}),timeout=10).read())
print("remember_qa",P("/remember",{"text":"Тестовая запись которую нельзя сохранять в память Создателя","user":"owner","cid":"qa_m10x","answer":"ок"}))
print("add_fact_qa",P("/add_fact",{"fact":"Тестовая запись которую нельзя сохранять в память","user":"owner","cid":"qa-m10y"}))
print("recall_qa_hits",P("/recall",{"q":"что ты помнишь обо мне","user":"owner","cid":"qa_m10x"}).get("hits"))
r=P("/recall",{"q":"что ты помнишь обо мне","user":"owner","cid":"web-real"}); print("recall_real_hits",r.get("hits"),"ms",r.get("ms"))
a=P("/add_fact",{"fact":"Пользователь qa_m10dup любит синий цвет для обоев в гостиной","user":"qa_m10bench"}); b=P("/add_fact",{"fact":"Пользователь qa_m10dup любит синий цвет для обоев в гостиной!","user":"qa_m10bench"}); print("dup_ids",a["id"],b["id"],"dup_detected",b["id"] is not None and b["id"]<0 or b["id"]==-abs(a["id"] or 0))
PY
echo "health=$(curl -s -m3 127.0.0.1:18220/health)"
echo END
