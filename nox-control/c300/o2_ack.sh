echo "K1: o2_ack"; export RUNNER_TRACKING_ID=""
python3 -I /workspace/nox/mods/nox_hands.py --ack rem_b86f18ce
python3 -I -c "
import sys;sys.path.insert(0,'/workspace/nox/mods');import nox_hands as H,json,glob;print('due',H.due_reminders()); import nox_org_common as C
print({s:sum(1 for p in glob.glob('/workspace/nox/state/tasks/task-*.json') if C.load_json(p).get('status')==s) for s in ('done','needs_mind','refused','queued','running','failed')})"
echo END
