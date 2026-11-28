echo "K1: o2_code2"; export RUNNER_TRACKING_ID=""
N=/workspace/nox; M=$N/mods
B=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles/organism
curl -fsS -m 30 "$B/nox_hands.py?cb=$(date +%s)" -o /tmp/nh.py && python3 -m py_compile /tmp/nh.py && cp $M/nox_hands.py $M/nox_hands.py.bak_o2d && cp /tmp/nh.py $M/nox_hands.py && supervisorctl restart nox_hands | tail -1
python3 -I - <<'PY'
import json,time,sys; sys.path.insert(0,"/workspace/nox/mods")
import nox_org_common as C
now=time.time(); N="/workspace/nox"
for k,txt in (("d1","выполни код:\n```python\nprint(2+2)\n```"),("d2","/py print(sum(range(10)))")):
    tid="task-o2d-"+k; C.atomic_json(N+"/state/tasks/%s.json"%tid,{"id":tid,"title":txt[:60],"text":txt,"status":"queued","created":now,"updated_ts":now,"user":"owner","cid":"qa-hands-"+k,"hash":k,"source":"chat","stages":[],"artifact":None})
PY
sleep 50
python3 -I - <<'PY'
import glob,sys; sys.path.insert(0,"/workspace/nox/mods")
import nox_org_common as C, nox_hands as H
for p in sorted(glob.glob("/workspace/nox/state/tasks/task-o2d-*.json")):
    t=C.load_json(p); print(t["id"],t["status"],(t.get("reason") or "")[:140],"claim",H.can_claim_done(t["id"]))
print("reminder fired", [ (r["status"]) for r in (C.load_json(p) for p in glob.glob("/workspace/nox/state/reminders/rem_*.json"))], "due", H.due_reminders())
PY
echo END
