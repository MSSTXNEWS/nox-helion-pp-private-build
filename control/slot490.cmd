set -eu
umask 077
r=/workspace/nox
test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
cd "$r/control_repo"
test ! -L "$r/control_repo" || exit 78
t=$(mktemp -d /tmp/nox-pc490.XXXXXXXX)
trap 'rm -rf -- "$t"' EXIT
for x in '477:c909a36c401473b403b6e3ee8cbe2a880ee7cb99' '479:230cdf439f64cc4b1b88c83a5afc143071b641b2'; do
  n=${x%%:*}; h=${x#*:}
  f=control/slot$n.cmd
  test -f "$f" && test ! -L "$f" || exit 78
  cp -- "$f" "$t/$n.cmd"
  test "$(git hash-object "$t/$n.cmd")" = "$h" || exit 78
  bash -n "$t/$n.cmd"
done
for n in nox_pc_weight_vault nox_pc_weight_rolling nox_pc_weight_extended nox_sftp_report_30s; do
  st=$(timeout 8s supervisorctl status "$n" 2>&1 || :)
  case "$st" in
    "$n "*STOPPED*|"$n "*EXITED*|"$n "*FATAL*) timeout 12s supervisorctl start "$n" || : ;;
  esac
  timeout 8s supervisorctl status "$n" || :
done
cat > "$t/wait.sh" <<'WORK'
set -eu
umask 077
t=$1
trap 'rm -rf -- "$t"' EXIT
cd /workspace/nox
test -d control_reports && test ! -L control_reports || exit 78
exec 8>control_reports/.pc-weight-archive-watch-490.lock
flock -n 8 || exit 75
for i in $(seq 1 120); do
  if python3 -I -B - <<'PY'
import datetime as d,json,sys
from pathlib import Path
p=Path('/workspace/nox/control_reports/NOX-PC-VAULT-RECEIPT.json')
try:
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576:raise ValueError()
    v=json.loads(p.read_bytes())
    age=(d.datetime.now(d.timezone.utc)-d.datetime.fromisoformat(v['checked_at'].replace('Z','+00:00'))).total_seconds()
    sys.exit(0 if v.get('kind')=='backup_verified' and isinstance(v.get('sha256'),list) and v['sha256'] and 0<=age<=86400 else 1)
except (OSError,ValueError,TypeError,KeyError):sys.exit(1)
PY
  then
    for n in 477 479; do
      rc=0; timeout 560s bash "$t/$n.cmd" || rc=$?
      echo "cleanup_slot_$n exit=$rc"
    done
    df -h /workspace/nox
    exit 0
  fi
  sleep 30
done
echo 'HOLD: no fresh verified Windows receipt within the wait window'
df -h /workspace/nox
WORK
nohup bash "$t/wait.sh" "$t" </dev/null >>"$r/NOX-K1-pc-archive-490.log" 2>&1 &
trap - EXIT
printf 'PC_ARCHIVE_WATCH_DISPATCHED pid=%s\n' "$!"
