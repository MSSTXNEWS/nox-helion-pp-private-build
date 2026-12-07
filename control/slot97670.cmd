#!/usr/bin/env bash
# NOX HELION K1 v13.8: ONE native launch-if-absent + exact readback.
# EXISTING ops-activate poller is the only executor. No second owner/queue.
# No cold weights copied, no blind replay, no STOP bypass, no fabricated PASS.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox/control_repo
S=/workspace/nox/state
REPORTS=/workspace/nox/control_reports
[[ -d "$R/.git" && -d "$S" && -d "$REPORTS" ]] || { echo HOLD_K1_NATIVE_ROOT; exit 75; }
[[ ! -L "$R" && ! -L "$S" && ! -L "$REPORTS" ]] || { echo HOLD_ROOT_SYMLINK; exit 75; }
[[ "$(git -C "$R" symbolic-ref --quiet --short HEAD)" == ops-activate ]] || { echo HOLD_CONTROL_BRANCH; exit 75; }
for mark in STOP STOP_ALL stop.active stop_global NOX_STOP owner_stop.active; do
  [[ ! -e "$S/$mark" && ! -L "$S/$mark" ]] || { echo "HOLD_STOP:$mark"; exit 75; }
done
p=deploy/nox_v138_megaprint.py
pin=0da2678e5b407357b93711967510cd4f680c1423
[[ -f "$R/$p" && ! -L "$R/$p" ]] || { echo HOLD_V138_SCRIPT; exit 75; }
[[ "$(git -C "$R" rev-parse --verify "HEAD:$p")" == "$pin" ]] || { echo HOLD_PINNED_SOURCE; exit 75; }
[[ "$(git -C "$R" hash-object --no-filters "$R/$p")" == "$pin" ]] || { echo HOLD_WORKTREE_CHANGED; exit 75; }
python3 -I -B "$R/$p" --selftest
# Explicit owner HOT/WARM protection outranks any newer COLD proposal.
# Conflict => readback only, no NEW launch. Prior v13.8 slots are not altered.
policy_ok=1
python3 -I -B - "$R/deploy/nox_v138_weight_tiers.json" <<'OWNER_POLICY' || policy_ok=0
import json,pathlib,sys
p=pathlib.Path(sys.argv[1])
if not p.is_file() or p.is_symlink():raise SystemExit("HOLD_POLICY_SOURCE")
try:
    d=json.loads(p.read_bytes())
    cold=set(d["tiers"]["cold"])
    protected={
        "bge-m3","qwen3-reranker-0.6b","qwen3-embed-0.6b",
        "draft-0.5b","qwen3guard-0.6b","bge-reranker",
        "coder-1.5b","nllb-600m","whisper-small","kokoro-tts"}
    conflict=sorted(cold & protected)
    if conflict:
        print("HOLD_POLICY_DRIFT_OLD_HOT_WARM_IN_NEW_COLD",",".join(conflict))
        raise SystemExit(75)
    print("NOX_OWNER_HOT_WARM_PROTECTED_IN_COLD_POLICY")
except (KeyError,TypeError,ValueError):
    raise SystemExit("HOLD_POLICY_SCHEMA")
OWNER_POLICY
if ((policy_ok)); then
  if [[ ! -e "$S/nox_v138_one_megaprint_intent.json" && ! -L "$S/nox_v138_one_megaprint_intent.json" ]]; then
    echo NOX_SLOT97670_FIRST_ATTEMPT_V138
    timeout -k 5s 45s python3 -I -B "$R/$p" --launch || echo HOLD_V138_LAUNCH_RACE_OR_FAILURE
  else
    echo NOX_SLOT97670_PRIOR_INTENT_NO_REPLAY
  fi
else
  echo HOLD_POLICY_DRIFT_NO_LAUNCH_READBACK_ONLY
fi
python3 -I -B "$R/$p" --status
python3 -I -B - "$REPORTS" <<'PY'
import datetime,json,os,pathlib,sys,tempfile
root=pathlib.Path(sys.argv[1])
names={
"one":"NOX_V138_ONE_MEGAPRINT.json",
"cold":"NOX_V138_COLD_WEIGHTS.json",
"fleet":"NOX_V136_AUTO15_NATIVE_24X7.json",
"physical":"NOX_V137_K1_GLOBAL_READBACK.json",
"backup":"NOX_V138_UNIQUE_PC_DISK_BACKUP.json"}
out={"schema":"nox.k1.slot97670.receipt.v1","observed_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
     "K1":"NATIVE_SLOT_EXECUTED_NOT_FULL_ACCEPTANCE","sources":{},"full_autonomy_attested":False}
for key,name in names.items():
    p=root/name
    if not p.is_file() or p.is_symlink():out["sources"][key]={"status":"NO_NATIVE_RECEIPT"};continue
    try:
        if p.stat().st_size>500000:raise ValueError("TOO_LARGE")
        obj=json.loads(p.read_bytes())
        if type(obj) is not dict:raise ValueError("NOT_DICT")
        out["sources"][key]={"status":str(obj.get("status","UNKNOWN"))[:100],
          "observed_mtime":datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.timezone.utc).isoformat()}
        if key=="one":
            out["sources"][key].update({"cold_bytes_deleted":int(obj.get("cold_bytes_deleted",0)),
               "physical_15_worker_pid_attested":obj.get("physical_15_worker_pid_attested") is True,
               "backup_pc_sha_verified":obj.get("backup_pc_sha_verified") is True,
               "backup_disk_sha_verified":obj.get("backup_disk_sha_verified") is True,
               "blockers":list(map(str,obj.get("blockers",[])))[:40]})
    except (OSError,ValueError,TypeError):
        out["sources"][key]={"status":"UNREADABLE_OR_INVALID"}
target=root/"NOX_SLOT97670_NATIVE_READBACK.json"
if target.is_symlink():raise SystemExit("HOLD_RECEIPT_SYMLINK")
fd,tmp=tempfile.mkstemp(prefix=".nox-k1-slot97670-",dir=str(root))
try:
    with os.fdopen(fd,"w") as f:
        json.dump(out,f,ensure_ascii=False,sort_keys=True)
        f.write("\n");f.flush();os.fsync(f.fileno())
    os.chmod(tmp,0o600);os.replace(tmp,target)
finally:
    if os.path.exists(tmp):os.unlink(tmp)
print(json.dumps(out,ensure_ascii=False,sort_keys=True))
PY
