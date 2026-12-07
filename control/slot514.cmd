#!/usr/bin/env bash
# NOX K1 MEGAPATCH-514 — safe queue preservation + real owner-gated AUTO15.
# NEVER creates a second queue/TaskID, disables STOP, fakes COMBANK, deletes
# weights, restarts unrelated services or fabricates worker activity.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox
REPO="$R/control_repo"
STATE="$R/state"
OPS="$R/ops"
REPORT="$R/control_reports/nox_v12_megapatch_514.json"
SOURCE="$REPO/deploy/nox_manager_loop.py"
SAFE_BLOB=97f9e3b015c1a3b0796ba4a03f911c026e476d78
OLD_BLOB=9b82234733a33f858719bf1ea670f9634b481e4f
echo NOX514_BEGIN
test -d "$REPO/.git" && test -d "$STATE" && test -d "$OPS" || {
 echo NOX514_HOLD=ROOT_OR_CONTROL_CHECKOUT_MISSING; exit 75;
}
for tool in git python3 timeout flock; do command -v "$tool" >/dev/null 2>&1 || {
 echo "NOX514_HOLD=MISSING_$tool"; exit 75;
}; done
exec 9>"$STATE/nox_megapatch_514.lock"
flock -n 9 || { echo NOX514_HOLD=CONCURRENT_MEGAPATCH; exit 75; }
test -f "$SOURCE" && test ! -L "$SOURCE" || {
 echo NOX514_HOLD=SOURCE_NOT_REGULAR; exit 75;
}
ACTUAL="$(git -C "$REPO" hash-object --no-filters "$SOURCE" 2>/dev/null || true)"
test "$ACTUAL" = "$SAFE_BLOB" || {
 echo "NOX514_HOLD=SOURCE_CHANGED_EXPECTED_$SAFE_BLOB"; exit 75;
}
# The manager selftest runs on a private temporary queue, not the live one.
python3 -B "$SOURCE" --selftest | python3 -c 'import json,sys; v=json.load(sys.stdin); assert v.get("offline_selftest")=="PASS"' || {
 echo NOX514_HOLD=MANAGER_SELFTEST_FAIL; exit 75;
}
# This is a safe one-shot. It cannot change task state and never cleans caches.
if timeout 30 python3 -B "$SOURCE" --root "$R" \
 > "$R/control_reports/nox_manager_inventory_514.txt" 2>&1; then
  echo NOX514_MANAGER_READONLY=PASS
else
  echo NOX514_MANAGER_READONLY=HOLD
fi
# Runtime scripts are updated ONLY when the installed bytes equal a reviewed
# historical preimage. Any unknown local modifications are preserved.
MANAGER_ACTION="NOT_FOUND"
for LIVE in "$OPS/nox_manager_loop.py" "$OPS/nox_manager/nox_manager_loop.py" "$OPS/nox_manager/manager_loop.py"; do
 if test -L "$LIVE"; then MANAGER_ACTION=HOLD_SYMLINK; continue; fi
 if ! test -f "$LIVE"; then continue; fi
 CURRENT="$(git hash-object --no-filters "$LIVE" 2>/dev/null || true)"
 if test "$CURRENT" = "$SAFE_BLOB"; then
   MANAGER_ACTION="ALREADY_SAFE"
   continue
 fi
 if test "$CURRENT" != "$OLD_BLOB"; then
   MANAGER_ACTION="HOLD_UNRECOGNIZED_INSTALLED_MANAGER"
   continue
 fi
 mkdir -p "$STATE/manager_backup_v12"
 BACKUP="$STATE/manager_backup_v12/$(basename "$LIVE").before_v12_514"
 if test -e "$BACKUP"; then
   if ! cmp -s "$LIVE" "$BACKUP"; then
    MANAGER_ACTION="HOLD_CONFLICTING_BACKUP"
    continue
   fi
 else
   cp -p -- "$LIVE" "$BACKUP" || { MANAGER_ACTION=HOLD_BACKUP_FAILED; continue; }
   chmod 600 "$BACKUP"
 fi
 TEMP="$(mktemp "$(dirname "$LIVE")/.nox-manager-514.XXXXXXXX")" || {
   MANAGER_ACTION=HOLD_TEMP_FAILED; continue;
 }
 if install -m 600 "$SOURCE" "$TEMP" &&
    python3 - "$TEMP" <<'PY'
import pathlib,sys
compile(pathlib.Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
PY
 then
   mv -f "$TEMP" "$LIVE"
   MANAGER_ACTION="SAFE_MANAGER_HOTFILE_INSTALLED"
 else
   rm -f "$TEMP"
   MANAGER_ACTION=HOLD_MANAGER_INSTALL
 fi
done
echo "NOX514_MANAGER_FILE_ACTION=$MANAGER_ACTION"

# Call the verified PRIVATE owner bridge only through a dedicated owner-native
# adapter with an explicit, locally owner-managed binding.
# If unknown, STOP=unknown, chat busy, resource reserve low, etc: HOLD.
cat >"$OPS/nox_v12_megapatch_native514.py" <<'PY'
#!/usr/bin/env python3
"""NOX v12 15 AUTO real owner tick, no model request without native CAS."""
import datetime,hashlib,importlib.util,json,os,stat,subprocess,tempfile
from pathlib import Path
R=Path("/workspace/nox")
BRIDGE=R/"ops/nox_v12_15_owner_bridge.py"
CHECKOUT=R/"state/nox_auto15_gitlab_512"
SOURCE=CHECKOUT/"proprietary/nox_v12_15_owner_bridge.py"
PORT=R/"ops/nox_native_owner_port_v12.py"
BINDING=R/"state/nox_owner_auto15_binding.json"
PIN="2eeba8d5dc823a3c75f70b8b6eb4417b2e314779"
MAX_LOOPS=15

def sha(path):
 return hashlib.sha256(path.read_bytes()).hexdigest()

def verified_private(path):
 st=path.lstat()
 return (stat.S_ISREG(st.st_mode) and not st.st_mode & 0o077
         and st.st_uid==os.geteuid())

def hold(reason):
 return dict(schema="nox.k1.15auto.megapatch.v1",state="HOLD",reason=reason,
             native_accepted=0,authoritative_COMBANK_accepted="UNVERIFIED",
             existing_queue_unchanged=True,source="K1_NATIVE_IF_EXECUTED")

def run():
 if not BRIDGE.is_file() or not SOURCE.is_file():
  return hold("SOURCE_512_NOT_INSTALLED")
 if not verified_private(BRIDGE):
  return hold("PRIVATE_BRIDGE_PERMISSIONS")
 git=subprocess.run(["git","-C",str(CHECKOUT),"rev-parse","HEAD"],
                    text=True,capture_output=True,timeout=4)
 if git.returncode or git.stdout.strip()!=PIN or sha(BRIDGE)!=sha(SOURCE):
  return hold("PRIVATE_BRIDGE_SHA_MISMATCH")
 if not (PORT.is_file() and BINDING.is_file()):
  return hold("OWNER_NATIVE_BINDING_ABSENT")
 if not verified_private(PORT) or not verified_private(BINDING):
  return hold("OWNER_BINDING_NOT_PRIVATE")
 try:
  cfg=json.loads(BINDING.read_bytes())
 except (ValueError,OSError):
  return hold("OWNER_BINDING_INVALID")
 if (type(cfg) is not dict or cfg.get("schema")!="nox.owner-auto15-binding.v12"
     or cfg.get("approved") is not True or cfg.get("owner_port_sha256")!=sha(PORT)
     or cfg.get("source_commit")!=PIN):
  return hold("OWNER_BINDING_NOT_APPROVED")
 def load(label,path):
  spec=importlib.util.spec_from_file_location(label,str(path))
  if not spec or not spec.loader:raise ValueError("MODULE_SPEC")
  mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  return mod
 try:
  native=load("nox_native_owner_port_v12",PORT)
  bridge=load("nox_owner_auto15_bridge",BRIDGE)
  if not callable(getattr(native,"create_owner_port",None)):
   return hold("OWNER_PORT_FACTORY_UNAVAILABLE")
  port=native.create_owner_port()
  results=[]
  for _ in range(MAX_LOOPS):
   # Real owner snapshot is checked again inside each bridge tick.
   item=bridge.tick(port)
   results.append({"state":item.get("state"),
       "owner_ack_count":item.get("owner_ack_count"),
       "reason":item.get("reason"),
       "actions":item.get("actions",[])[:1]})
   if item.get("state")!="NATIVE_START_ACK":break
  # The owner, not this script, is the source of actual active leases.
  snap=port.read_attested_snapshot()
  active=snap.get("active_leases",[]) if isinstance(snap,dict) else []
  validated=[]
  for l in active if isinstance(active,list) else []:
   if (isinstance(l,dict) and
       isinstance(l.get("task_id"),str) and
       isinstance(l.get("slot_id"),str) and
       l.get("slot_id") in bridge.SLOTS and
       all(type(l.get(k)) is int and l[k]>0 for k in
           ("revision","fence","stop_epoch"))):
    validated.append({"slot_id":l["slot_id"],"task_id":l["task_id"],
                      "revision":l["revision"],"fence":l["fence"],
                      "stop_epoch":l["stop_epoch"],"phase":l.get("phase")})
  names=[x["slot_id"] for x in validated]
  tids=[x["task_id"] for x in validated]
  distinct=(len(names)==len(set(names))==len(set(tids)))
  state="OWNER_LEASES_OBSERVED" if distinct and validated else "HOLD_NO_DISTINCT_OWNER_LEASES"
  return {"schema":"nox.k1.15auto.megapatch.v1",
   "observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
   "state":state,"native_owner_lease_count":len(validated) if distinct else 0,
   "owner_lease_snapshots":validated[:15] if distinct else [],
   "ticks":results[:15],"authoritative_COMBANK_accepted":"NOT_MEASURED",
   "physical_concurrency_independently_verified":False,
   "existing_queue_unchanged":True}
 except Exception as exc:
  return hold("OWNER_BOUNDARY_RUNTIME_"+type(exc).__name__)

if __name__=="__main__":
 r=run()
 target=R/"control_reports/nox_v12_auto15_native_514.json"
 fd,tmp=tempfile.mkstemp(prefix=".nox-native514-",dir=target.parent)
 try:
  with os.fdopen(fd,"w") as file:
   json.dump(r,file,ensure_ascii=False,sort_keys=True)
   file.write("\n");file.flush();os.fsync(file.fileno())
  os.chmod(tmp,0o600);os.replace(tmp,target)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
 print(json.dumps({k:r.get(k) for k in ("state","reason","native_owner_lease_count",
                      "authoritative_COMBANK_accepted")},ensure_ascii=False))
PY
chmod 600 "$OPS/nox_v12_megapatch_native514.py"
python3 - "$OPS/nox_v12_megapatch_native514.py" <<'PY'
import pathlib,sys
compile(pathlib.Path(sys.argv[1]).read_bytes(),sys.argv[1],"exec")
PY
timeout 35 python3 -B "$OPS/nox_v12_megapatch_native514.py" \
  >"$R/control_reports/nox_v12_auto15_native_514.stdout" 2>&1 || true
# Existing reporter may sync a private receipt. No new public logs or tokens.
if test -f "$OPS/nox_v12_auto15_receipt_513.py"; then
  timeout 55 python3 -B "$OPS/nox_v12_auto15_receipt_513.py" \
    >"$R/control_reports/nox_v12_auto15_514_private_sync.stdout" 2>&1 || true
fi
python3 - "$REPORT" "$MANAGER_ACTION" "$STATE/manager_inventory_v12.json" \
 "$R/control_reports/nox_v12_auto15_native_514.json" <<'PY'
import datetime,json,os,sys,tempfile
from pathlib import Path
target=Path(sys.argv[1])
manager_action=sys.argv[2]
def read(path):
 try:return json.loads(Path(path).read_text())
 except (OSError,ValueError):return {}
manager=read(sys.argv[3])
owner=read(sys.argv[4])
report={"schema":"nox.v12.k1.megapatch.receipt.514",
 "observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "manager_action":manager_action,
 "manager_queue_mutations":manager.get("queue_mutations","UNKNOWN"),
 "manager_holds":manager.get("holds",["NOT_OBSERVED"]),
 "owner_state":owner.get("state","NOT_OBSERVED"),
 "owner_reason":owner.get("reason"),
 "owner_lease_count":owner.get("native_owner_lease_count",0),
 "compute_targets":{"cpu_pct":90.0,"gpu_pct":90.0},
 "hardware_utilization_enforced":"NOT_ATTESTED",
 "real_15_parallel":"UNVERIFIED",
 "combank_accepted":"UNVERIFIED",
 "stop_and_permissions_bypassed":False}
fd,tmp=tempfile.mkstemp(prefix=".nox-mega514-",dir=target.parent)
try:
 with os.fdopen(fd,"w") as file:
  json.dump(report,file,ensure_ascii=False,sort_keys=True)
  file.write("\n");file.flush();os.fsync(file.fileno())
 os.chmod(tmp,0o600);os.replace(tmp,target)
finally:
 if os.path.exists(tmp):os.unlink(tmp)
print("NOX514_RECEIPT="+json.dumps(report,ensure_ascii=False))
PY
echo NOX514_COMPLETE_SOURCE_SAFE_NO_FAKE_15
