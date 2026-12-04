set -eu
umask 077
r=/workspace/nox
src=$r/control_repo/publish/09-ops/exec3-intake
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cd "$t"
for f in queue_import.py worker_activity.py approved_ids.json; do
  test -f "$src/$f" && test ! -L "$src/$f" || exit 78
  cp -- "$src/$f" .
done
sha256sum --strict --check --quiet <<'NOX_INTAKE_CODE'
ebc3633c8af360383bcff6ddf6a90eaad6096fd9dff5a4ba0fecda07893b67bc  queue_import.py
81608274510f628ecfd67bba453ff581c96d27eb286dfd2a178a14e07f483f35  worker_activity.py
c09484be0eb02da85416ad02d07d27a75d9c25cf34792d5025afc4c3b0af1975  approved_ids.json
NOX_INTAKE_CODE
py=$(command -v python3)
"$py" -B worker_activity.py --root "$r" > activity.json
cat activity.json
if ! command -v rclone >/dev/null 2>&1; then
  printf '%s\n' 'NOX_QUEUE_INTAKE HOLD no_existing_private_drive_client'
  exit 75
fi
drive_root=1A8z443yyIVPebUT4xyDCyYwsvPp4mldc
candidate=${GDRIVE_REMOTE:-}
if ! timeout 10s rclone listremotes --long > remotes.txt 2>/dev/null; then
  printf '%s\n' 'NOX_QUEUE_INTAKE HOLD private_drive_remote_unavailable'
  exit 75
fi
remote=$(awk -v wanted="$candidate" '$1 ~ /^[A-Za-z0-9_][A-Za-z0-9_-]*:$/ && $2=="drive" && (wanted=="" || wanted==$1 || wanted ":"==$1) { count++; name=$1 } END { if (count==1) print name }' remotes.txt)
if [ -z "$remote" ]; then
  printf '%s\n' 'NOX_QUEUE_INTAKE HOLD approved_drive_remote_not_unambiguous'
  exit 75
fi
if ! timeout 40s rclone copyto --retries 1 --low-level-retries 1 --contimeout 5s --timeout 12s --drive-root-folder-id "$drive_root" "${remote}NOX-queue-input-d988307c29da.json" input.json >/dev/null 2>&1; then
  printf '%s\n' 'NOX_QUEUE_INTAKE HOLD private_roster_not_downloaded'
  exit 75
fi
sha256sum --strict --check --quiet <<'NOX_INTAKE_DATA'
d988307c29da9f374618b03c3f44a4d0f84ce59d9464cede8cc584b9f47fbd53  input.json
NOX_INTAKE_DATA
qrc=0
"$py" -B queue_import.py --root "$r" --manifest input.json --ids approved_ids.json > intake.json || qrc=$?
cat intake.json
"$py" -B - <<'PY'
import json
with open("intake.json") as a, open("activity.json") as b, open("receipt.json","w") as out:
    json.dump({"slot":"slot428","intake":json.load(a),"activity":json.load(b)},out,sort_keys=True)
PY
if timeout 25s rclone copyto --immutable --retries 1 --low-level-retries 1 --contimeout 5s --timeout 10s --drive-root-folder-id "$drive_root" receipt.json "${remote}NOX-intake-receipt-d988307c29da.json" >/dev/null 2>&1; then
  printf '%s\n' 'NOX_QUEUE_INTAKE private_receipt_uploaded'
else
  printf '%s\n' 'NOX_QUEUE_INTAKE private_receipt_not_uploaded'
fi
exit "$qrc"
