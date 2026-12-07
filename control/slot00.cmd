#!/usr/bin/env bash
# NOX K1 early P0: 512 -> 514 -> 516 -> 517 -> 518 -> triple CPU 519 -> private receipt 513.
# Existing poller processes numerically; 154+ prior slots may delay P0.
# No report is published to the public repository. Private K1 artifacts only.
# Fail closed on modified sources; never bypass STOP/CAS/owner/S03/COMBANK.
set -Eeuo pipefail
umask 077
export GIT_TERMINAL_PROMPT=0
R=/workspace/nox
REPO="$R/control_repo"
CR="$R/control_reports"
ST="$R/state"
REPORT="$CR/nox_p0_early_slot00.json"
test -d "$CR" && test -d "$ST" && test -d "$REPO/.git" || {
 echo NOX00_HOLD=SERVER_DIRECTORIES_MISSING; exit 75;
}
for x in git python3 timeout flock bash; do
 command -v "$x" >/dev/null 2>&1 || { echo "NOX00_HOLD=MISSING_$x"; exit 75; }
done
exec 7>"$ST/nox_p0_early_slot00.lock"
flock -n 7 || { echo NOX00_HOLD=EARLY_BOOT_ALREADY_RUNNING; exit 75; }
BRANCH="$(git -C "$REPO" symbolic-ref --quiet --short HEAD 2>/dev/null || true)"
test "$BRANCH" = "ops-activate" || { echo NOX00_HOLD=CONTROL_REPO_BRANCH_UNVERIFIED; exit 75; }

run_stage() {
 name="$1"
 expected="$2"
 limit="$3"
 path="$REPO/control/$name.cmd"
 out="$CR/nox_p0_early_$name.txt"
 if test ! -f "$path" || test -L "$path"; then
  printf '%s\n' "state=HOLD_SOURCE_MISSING name=$name" >"$out"
  printf '%s' HOLD_SOURCE_MISSING
  return
 fi
 current="$(git -C "$REPO" hash-object --no-filters "$path" 2>/dev/null || true)"
 committed="$(git -C "$REPO" rev-parse --verify "HEAD:control/$name.cmd" 2>/dev/null || true)"
 if test "$current" != "$expected" || test "$committed" != "$expected"; then
  printf '%s\n' "state=HOLD_PIN_MISMATCH name=$name" >"$out"
  printf '%s' HOLD_PIN_MISMATCH
  return
 fi
 rc=0
 timeout --kill-after=5s "$limit"s bash "$path" >"$out" 2>&1 || rc=$?
 case "$rc" in
  0) printf '%s' SCRIPT_RC_0 ;;
  124|137) printf '%s' SCRIPT_TIMEOUT ;;
  *) printf 'SCRIPT_RC_%s' "$rc" ;;
 esac
}

# Purposefully serial: stage private source; run protected owner-tick;
# then publish *current* 512/514 status via existing private OAuth Drive.
S512="$(run_stage slot512 439a5e1b0d40edaffabd7d7667765fbd0b9006ab 155)"
S514="$(run_stage slot514 36a76ea3483f75a9f8940c9fcd1608e82572a9f5 105)"
S516="$(run_stage slot516 83b4a6159fa6e4a74023ad82f70b477a08412a2d 105)"
S517="$(run_stage slot517 fd509cc1792c90ea85def7f58e86918d65dd9cf4 70)"
S518="$(run_stage slot518 b2f19197dde8f993cda1ac563e6809b14b779825 175)"
S519="$(run_stage slot519 90b0b8022428e7f58079c8527be1b0cbbc8f6277 155)"
S513="$(run_stage slot513 48b046f9a1c3743af2ff34025d0f98f9f0b55b98 90)"
python3 - "$REPORT" "$S512" "$S514" "$S516" "$S517" "$S518" "$S519" "$S513" <<'PY'
import datetime,json,os,sys,tempfile
path,s512,s514,s516,s517,s518,s519,s513=sys.argv[1:]
result={"schema":"nox.k1.p0.early-boot.v1",
 "observed_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "slot512_exit":s512,"slot514_exit":s514,"slot516_exit":s516,"slot517_exit":s517,"slot518_exit":s518,"slot519_exit":s519,"slot513_exit":s513,
 "real_15_auto_verified":"UNKNOWN_WITHOUT_OWNER_LEASES",
 "queue_mutations_by_slot00":0,
 "s03_stop_owner_cas_combank_bypassed":False,
 "report_channel":"PRIVATE_K1_ONLY"}
fd,tmp=tempfile.mkstemp(prefix=".nox-p0-00-",dir=os.path.dirname(path))
try:
 with os.fdopen(fd,"w") as f:
  json.dump(result,f,ensure_ascii=False,sort_keys=True)
  f.write("\n");f.flush();os.fsync(f.fileno())
 os.chmod(tmp,0o600);os.replace(tmp,path)
finally:
 if os.path.exists(tmp):os.unlink(tmp)
print("NOX00_RECEIPT="+json.dumps(result,sort_keys=True))
PY
