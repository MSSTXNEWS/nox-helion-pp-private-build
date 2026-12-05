set -eu
umask 077
r=/workspace/nox
test -d "$r/control_repo/control" && test ! -L "$r/control_repo/control" || exit 78
now=$(date -u +%s)
test "$now" -lt 1796475529 || exit 75
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cd "$r/control_repo"
for entry in '477:c909a36c401473b403b6e3ee8cbe2a880ee7cb99' '479:230cdf439f64cc4b1b88c83a5afc143071b641b2'; do
  n=${entry%%:*}; h=${entry#*:}; f=control/slot$n.cmd
  test -f "$f" && test ! -L "$f" || exit 78
  cp -- "$f" "$t/$n.cmd"
  test "$(git hash-object "$t/$n.cmd")" = "$h" || exit 78
  sed 's/time.monotonic()+80/time.monotonic()+180/g' "$t/$n.cmd" >"$t/$n.retry"
  bash -n "$t/$n.retry"
done
service=nox_sftp_report_30s
st=$(timeout 8s supervisorctl status "$service" 2>&1 || :)
case "$st" in
  "$service "*STOPPED*|"$service "*FATAL*|"$service "*EXITED*) timeout 15s supervisorctl start "$service" || : ;;
esac
timeout 8s supervisorctl status "$service" || :
if pgrep -f '[n]ox_refetch[.]py.*sweep' >/dev/null; then
  echo 'HOLD: other cleanup active'; df -h /workspace/nox; exit 75
fi
cd "$r"
for n in 477 479; do
  verdict=$(python3 -I -B - "$n" <<'PY'
import json,sys
from pathlib import Path
i=sys.argv[1]
p=Path('/workspace/nox/control_reports')/('NOX-K1-'+('warm' if i=='477' else 'cold')+'-cleanup-'+i+'.json')
try:
    d=json.loads(p.read_bytes()) if p.is_file() and p.resolve()==p and p.stat().st_size<=1048576 else {}
except (OSError,ValueError): d={}
print('retry' if not d or d.get('reason') in ('BlockingIOError','shared_cleanup_lock_still_busy') else 'already_checked')
PY
)
  if [ "$verdict" = retry ]; then timeout 450s bash "$t/$n.retry" || :; fi
done
df -h /workspace/nox
