set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
now=$(date -u +%s)
test "$now" -lt 1796435100 || exit 75
t=$(mktemp "$r/.workload-stop-484.XXXXXXXX")
trap 'rm -f -- "$t"' EXIT
{
  date -u +%FT%TZ
  for n in nox_self_impl_guard nox_judges nox_module_impl nox_ready_builds nox_self_impl:nox_self_impl_0 nox_self_impl:nox_self_impl_1 nox_self_impl:nox_self_impl_2 nox_self_impl:nox_self_impl_3 nox_self_impl:nox_self_impl_4 nox_self_impl:nox_self_impl_5 nox_self_impl_ext:nox_self_impl_ext_0 nox_self_impl_ext:nox_self_impl_ext_1 nox_self_impl_ext:nox_self_impl_ext_2 nox_self_impl_ext:nox_self_impl_ext_3 nox_self_impl_ext:nox_self_impl_ext_4; do
    state=$(timeout 8s supervisorctl status "$n" 2>&1 || :)
    case "$state" in
      "$n "*RUNNING*|"$n "*STARTING*|"$n "*BACKOFF*) timeout 8s supervisorctl stop "$n" || : ;;
    esac
    timeout 8s supervisorctl status "$n" || :
  done
  echo '--- Connectivity status; read only ---'
  for n in nox_api_bridge nox_control_poll nox_sftp_report_30s nox_channels nox_dot_receipts nox_web_chat_tunnel; do
    timeout 8s supervisorctl status "$n" || :
  done
  df -h /workspace/nox
} >"$t" 2>&1
mv -fT -- "$t" "$r/NOX-K1-workload-stop-484.txt"
cat "$r/NOX-K1-workload-stop-484.txt"
