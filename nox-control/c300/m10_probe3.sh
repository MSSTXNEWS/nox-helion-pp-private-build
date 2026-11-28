echo "K1: m10_probe3"
N=/workspace/nox
cp $N/state/core/s03.db /tmp/s03_probe.db 2>/dev/null
$N/venv_mem/bin/python - <<'PY'
import sqlite3,collections,re,time,json,urllib.request as ur
c=sqlite3.connect("/tmp/s03_probe.db")
print("tables",[r[0] for r in c.execute("select name from sqlite_master where type='table' and name not like 's03_vec%' and name not like 's03_fts%'")][:30])
print("by user",c.execute("select user,count(*),sum(status='active') from s03_mem group by user").fetchall())
print("cid qa-ish",c.execute("select user,count(*) from s03_mem where cid like 'qa%' or cid like 'rv%' or cid like 'qa-%' group by user").fetchall())
print("src prefixes",collections.Counter((r[0] or '')[:12] for r in c.execute("select source from s03 s join s03_mem m on m.id=s.id where m.user='owner'")).most_common(8))
rows=c.execute("select m.id,s.text from s03_mem m join s03 s on s.id=m.id where m.user='owner' and m.status='active'").fetchall()
norm=lambda t:re.sub(r"\W+"," ",(t or "").lower()).strip()
cn=collections.Counter(norm(t) for _,t in rows); print("owner active",len(rows),"exact-dup groups",sum(1 for v in cn.values() if v>1),"dup rows",sum(v-1 for v in cn.values() if v>1))
def toks(t): return set(w[:5] for w in re.findall(r"\w{3,}",norm(t)))
T=[(i,toks(t)) for i,t in rows]; nd=0
for a in range(len(T)):
    for b in range(a+1,len(T)):
        u=len(T[a][1]|T[b][1]); 
        if u and len(T[a][1]&T[b][1])/u>=0.8: nd+=1
print("near-dup pairs(jaccard>=.8)",nd)
print("qa-text in owner (text starts 'qa'/ contains 'qa_')",sum(1 for _,t in rows if re.search(r"\bqa[_-]",t or "")))
print("archived",c.execute("select count(*) from s03_mem where coalesce(archived,0)=1").fetchone())
PY
echo --- chat_core user mapping
grep -n "_s03_user" $N/svc/chat/chat_core.py $N/chat_core.py 2>/dev/null | head -5
CC=$(ls $N/svc/*/chat_core.py $N/*/chat_core.py $N/chat_core.py 2>/dev/null | head -1); echo CC=$CC
grep -n "def _s03_user" -A12 $CC | head -30
grep -n "/remember" $CC | head
echo --- latency owner real recall
$N/venv_mem/bin/python - <<'PY'
import json,time,urllib.request as ur
qs=["Что ты помнишь обо мне?","Над чем мы работали вчера?","Какая у меня семья?","Расскажи про проект NOX","Что я просил запомнить?","Какой у меня дом в Севастополе?","Привет","Как меня зовут?","Что мы решили про сервер?","Что я обещал сделать?"]*3
L=[];H=0
for q in qs:
    t=time.time(); r=json.loads(ur.urlopen(ur.Request("http://127.0.0.1:18220/recall",json.dumps({"q":q,"user":"qa_m10lat","k":4}).encode(),{"Content-Type":"application/json"}),timeout=10).read()); L.append((time.time()-t)*1000)
print("empty-user lat ms p50/p95",sorted(L)[len(L)//2],sorted(L)[int(len(L)*.95)-1])
PY
echo END
