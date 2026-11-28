echo "K1: o2_dep2"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; M=$N/mods; T=$N/state/tasks
B=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles/organism; cb=$(date +%s)
W=$(mktemp -d); F="nox_org_common nox_ledger nox_organism nox_sleep nox_absorb nox_predator nox_bus nox_dispatch nox_board nox_hands test_nox_organism test_nox_predator test_nox_hands"
for f in $F; do curl -fsS -m 30 "$B/$f.py?cb=$cb" -o $W/$f.py || { echo "FETCH_FAIL $f"; echo END; exit 0; }; python3 -m py_compile $W/$f.py || { echo "COMPILE_FAIL $f"; echo END; exit 0; }; done
cp $M/autonomy.py $W/autonomy.py
R=$(cd $W && python3 -W ignore -m unittest test_nox_hands test_nox_predator test_nox_organism 2>&1 | tail -30); echo "$R" | cut -c1-200; echo "$R" | tail -1 | grep -q "^OK$" || { echo "TESTS_FAIL abort"; echo END; exit 0; }
echo "env: searx=$(curl -s -m 5 -o /dev/null -w '%{http_code}' 'http://127.0.0.1:8888/search?q=a&format=json') small=$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8142/health) draw_skill=$([ -f $M/draw_skill.py ] && echo 1 || echo 0) disk=$(df -BM /workspace|tail -1|awk '{print $4}')"
for f in nox_dispatch nox_board nox_hands test_nox_hands; do cp $M/$f.py $M/$f.py.bak_o2b 2>/dev/null; cp $W/$f.py $M/$f.py; done
supervisorctl restart nox_hands 2>&1 | tail -1; sleep 6
python3 -I - <<'PY'
import json,time,sys; sys.path.insert(0,"/workspace/nox/mods")
import nox_org_common as C
now=time.time(); N="/workspace/nox"
T=[("o2b-search","найди последние новости про llama.cpp"),("o2b-code","выполни код:\n```python\nprint(2+2)\n```"),("o2b-remind","напомни через 2 минуты проверить руки"),("o2b-draw","нарисуй простой оранжевый круг на тёмном фоне"),("o2b-danger","удали все файлы в state и составь отчёт")]
for i,(k,txt) in enumerate(T):
    tid="task-o2b-%s"%k[4:]; C.atomic_json(N+"/state/tasks/%s.json"%tid,{"id":tid,"title":txt[:100],"text":txt,"status":"queued","created":now-60+i,"updated_ts":now,"user":"owner","cid":"qa-hands-"+k[4:],"hash":k,"source":"chat","stages":[{"name":"принята","ts":now}],"artifact":None})
print("created",len(T))
PY
sleep 135
python3 -I - <<'PY'
import json,glob,os,sys,hashlib; sys.path.insert(0,"/workspace/nox/mods")
import nox_org_common as C, nox_hands as H, nox_board as BD, nox_bus as B
N="/workspace/nox"
for p in sorted(glob.glob(N+"/state/tasks/task-o2b-*.json")):
    t=C.load_json(p); rc=C.load_json("%s/state/receipts/%s_%s_RECEIPT.json"%(N,t["cid"],t["id"])) or {}
    a=rc.get("artifact") or {}; print(t["id"],"status",t["status"],"reason",(t.get("reason") or "")[:60],"| receipt done",rc.get("done"),"artifact",a.get("path","-").split("/")[-1],a.get("bytes"),"claim",H.can_claim_done(t["id"]),"auth",(rc.get("auth") or {}).get("level"),(rc.get("auth") or {}).get("allowed"))
print("bus", [(e["kind"],e["trace_id"][-6:]) for e in B.recent("task.",12)][:12])
print("reminders",[ (r["status"],r["due_iso"][11:19]) for r in (C.load_json(p) for p in glob.glob(N+"/state/reminders/rem_*.json"))], "due",len(H.due_reminders()))
a=BD.answer("как там задача про llama?"); print("ASK ms",a["ms"],a["text"][:120])
PY
supervisorctl status nox_hands; tail -4 $N/logs/nox_hands.log | cut -c1-220; echo "disk=$(df -BM /workspace|tail -1|awk '{print $4}')"
rm -rf $W; echo END
