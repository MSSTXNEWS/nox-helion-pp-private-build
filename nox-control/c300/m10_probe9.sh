echo "K1: m10_probe9"
N=/workspace/nox; V=$N/venv_mem/bin/python
echo "== registry/initiative"
timeout 60 python3 -I - <<'PY'
import sys,time,re,json,collections,glob,os; sys.path.insert(0,"/workspace/nox/mods"); import life_time as L
print("has_summarize",hasattr(L,"summarize"),"MAX_NUDGES",L.MAX_NUDGES)
reg=L.update_registry(); print("registry_updated",L.thread_stats(reg),"closed_reasons",dict(collections.Counter(t.get("why") for t in reg["threads"] if t["status"]=="closed")),"with_summary",sum(1 for t in reg["threads"] if t.get("summary")),"llm",sum(1 for t in reg["threads"] if t.get("sum_by")=="llm"))
open_=[t for t in reg["threads"] if t["status"]=="open"]; print("open_words",[len(t["summary"].split()) for t in open_],"ages_h",[round((time.time()-t["last"])/3600) for t in open_],"due_now",len(L.due_threads(reg)))
d0=L.msk().replace(hour=0,minute=0,second=0,microsecond=0).timestamp(); pc=collections.Counter()
for cid,ms in L._convs("/workspace/nox",d0): pc[re.sub(r"[0-9a-f]{4,}","H",re.sub(r"\d+","N",str(cid)))[:20]]+=sum(1 for m in ms if m.get("role")=="user" and float(m.get("ts") or 0)>=d0)
print("today_creator_conv_id_patterns",pc.most_common(8))
for k in (1,5,111): print(k,L.ago(k))
print(L._mk_text("thread",topic="X Y Z",hours=111,kind="вопрос")[:20])
PY
echo "== smoke mem (each call with timeout)"
for t in "remember|{\"text\":\"Тестовая запись которую нельзя сохранять в память Создателя\",\"user\":\"owner\",\"cid\":\"qa_m10x\",\"answer\":\"ок\"}" "add_fact|{\"fact\":\"Тестовая запись которую нельзя сохранять в память\",\"user\":\"owner\",\"cid\":\"qa-m10y\"}" "recall|{\"q\":\"что ты помнишь обо мне\",\"user\":\"owner\",\"cid\":\"qa_m10x\"}" "recall|{\"q\":\"что ты помнишь обо мне\",\"user\":\"owner\",\"cid\":\"web-real\"}"; do
  ep=${t%%|*}; body=${t#*|}; echo "$ep -> $(curl -s -m 10 -X POST 127.0.0.1:18220/$ep -d "$body" | head -c 100 | sed 's/"context": "[^"]*"/"context": "..."/')"; done
a=$(curl -s -m 10 -X POST 127.0.0.1:18220/add_fact -d '{"fact":"Пользователь qa_m10dup любит синий цвет для обоев в гостиной","user":"qa_m10bench"}'); b=$(curl -s -m 10 -X POST 127.0.0.1:18220/add_fact -d '{"fact":"Пользователь qa_m10dup любит синий цвет для обоев в гостиной!","user":"qa_m10bench"}'); echo "dup a=$a b=$b"
$V -I - <<'PY'
import sqlite3
c=sqlite3.connect("file:/workspace/nox/state/core/s03.db?mode=ro",uri=True)
print("owner_active_from_qa_cid_after",c.execute("select count(*) from s03_mem where user='owner' and status='active' and coalesce(archived,0)=0 and (lower(cid) like 'qa%' or lower(cid) like 'rv%')").fetchone()[0],"owner_active",c.execute("select count(*) from s03_mem where user='owner' and status='active' and coalesce(archived,0)=0").fetchone()[0])
PY
echo END
