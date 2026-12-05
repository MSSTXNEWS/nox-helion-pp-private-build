#!/bin/bash
set -eu
umask 077
r=/workspace/nox
case "$(hostname | tr '[:upper:]' '[:lower:]')" in c.62038702) ;; *) exit 64;; esac
now=$(date -u +%s)
test "$now" -lt 1796439850 || exit 75
test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
d="$r/control_reports"
tmp=$(mktemp "$d/.restart-reports-497.XXXXXX")
trap 'rm -f -- "$tmp"' EXIT
service_status() {
  timeout 4s supervisorctl status "$1" 2>/dev/null | awk -v n="$1" '$1==n && $2 ~ /^(RUNNING|STARTING|STOPPED|STOPPING|BACKOFF|FATAL|EXITED|UNKNOWN)$/ {print $2; exit}'
}
restart_reporting() {
  name=$1
  before=$(service_status "$name")
  if [ -z "$before" ]; then
    printf '%s before=NOT_REGISTERED after=NOT_REGISTERED\n' "$name"
    return
  fi
  case "$before" in
    RUNNING|STARTING) if timeout 20s supervisorctl restart "$name" >/dev/null 2>&1; then a=restarted; else a=restart_not_confirmed; fi ;;
    STOPPED|BACKOFF|FATAL|EXITED) if timeout 20s supervisorctl start "$name" >/dev/null 2>&1; then a=started; else a=start_not_confirmed; fi ;;
    *) a=not_touched ;;
  esac
  after=$(service_status "$name")
  printf '%s action=%s before=%s after=%s\n' "$name" "$a" "$before" "$after"
}
{
  printf 'checked_utc=%s\n' "$(date -u +%FT%TZ)"
  restart_reporting nox_sftp_report_30s
  name=nox_github_report_public_30s
  if [ -n "$(service_status "$name")" ]; then
    restart_reporting "$name"
  else
    f="$r/control_repo/control/slot496.cmd"
    if [ -f "$f" ] && [ ! -L "$f" ] && [ "$(git hash-object "$f")" = 99a81d56d750e9be1aee1b2000fa8ba132e3551d ]; then
      if timeout 100s bash "$f" </dev/null >/dev/null 2>&1; then a=install_returned_success; else a=install_not_confirmed; fi
    else
      a=installer_not_available_or_hash_mismatch
    fi
    printf '%s action=%s after=%s\n' "$name" "$a" "$(service_status "$name")"
  fi
  printf 'control_poll=%s (not restarted)\n' "$(service_status nox_control_poll)"
} >"$tmp"
mv -T -- "$tmp" "$d/NOX-K1-restart-reports-497.txt"
cat "$d/NOX-K1-restart-reports-497.txt"
