#!/bin/bash
set -eu
umask 077
case "$(hostname | tr '[:upper:]' '[:lower:]')" in c.62038702) ;; *) exit 64;; esac
test "$(date -u +%s)" -lt 1796439980 || exit 75
r=/workspace/nox
d="$r/state/nox-status-site"
ar="$r/control_reports"
test -d "$d" && test "$(realpath "$d")" = "$d" && test -O "$d" || exit 78
test -d "$ar" && test ! -L "$ar" || exit 78
status=$(timeout 5s supervisorctl status nox_status_site 2>/dev/null || :)
printf '%s\n' "$status" | grep -Eq '^nox_status_site +RUNNING ' || { echo NOX_STATUS_SITE_NOT_RUNNING; exit 69; }
test -f "$d/status.py" && test ! -L "$d/status.py" || exit 78
curl --noproxy '*' -fsS --max-time 4 http://127.0.0.1:8793/latest.json | python3 -I -B -c 'import json,sys; p=json.load(sys.stdin); assert set(p)=={"status","reason","observed_at","stale","workers","remaining"}'
cf=$(command -v cloudflared) || { echo NOX_CLOUDFLARED_NOT_INSTALLED; exit 69; }
case "$cf" in /*) ;; *) exit 69;; esac
t=$(mktemp -d "$d/.tunnel-499.XXXXXXXX")
trap 'rm -rf -- "$t"' EXIT
(
  flock -n 9 || exit 75
  exec timeout -k 5s 1200s "$cf" --no-autoupdate tunnel --url http://127.0.0.1:8793
) 9>"$d/public-preview.lock" </dev/null >"$t/tunnel.log" 2>&1 &
for delay in $(seq 1 12); do
  url=$(grep -Eo 'https://[a-z0-9][a-z0-9-]{0,62}\.trycloudflare\.com' "$t/tunnel.log" | head -n 1 || :)
  if test -n "$url" && curl -fsS --max-time 3 "$url/healthz" | grep -qx ok; then
    printf '%s\n' "$url" > "$t/url"
    mv -T -- "$t/url" "$ar/NOX-K1-status-preview-499.txt"
    printf 'NOX_STATUS_PREVIEW %s\n' "$url"
    exit 0
  fi
  sleep 1
done
echo NOX_STATUS_PREVIEW_NOT_CONFIRMED
exit 69
