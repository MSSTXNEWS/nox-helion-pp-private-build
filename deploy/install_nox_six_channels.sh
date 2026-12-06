#!/usr/bin/env bash
set -euo pipefail
umask 027
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export PATH

EXPECTED_SOURCE_COMMIT="892d60896a69088400a5f001e50f1dd8f8901c67"
EXPECTED_SOURCE_SHA256="D6570D806A415DD5462895CB176D994E23FFDC56EFE37E9D7F070E2BA9C312BD"
EXPIRES_UTC=1796774400
ROOT=/workspace/nox
DEST="$ROOT/ops/nox_six_channels.py"
OPS="$ROOT/ops"
CONF_DIR=/etc/supervisor/conf.d
CONF="$CONF_DIR/nox_six_channels.conf"

hold() { printf 'NOX_SIX_CHANNELS_INSTALL_HOLD %s\n' "$1"; exit 78; }

test "$(date -u +%s)" -lt "$EXPIRES_UTC" || hold expired
test -n "${NOX_EXPECTED_HOST:-}" || hold expected_host_required
[[ "$NOX_EXPECTED_HOST" =~ ^c\.[0-9]+$ ]] || hold expected_host_format
actual_host="$(hostname | tr '[:upper:]' '[:lower:]')"
test "$actual_host" = "$NOX_EXPECTED_HOST" || hold wrong_host

for path in /workspace "$ROOT" "$OPS" "$ROOT/state" "$ROOT/control_reports" "$ROOT/agent" "$ROOT/agent/out" /etc/supervisor "$CONF_DIR"; do
  if [ -L "$path" ]; then hold "symlink_path_$path"; fi
done
test -d "$ROOT" || hold workspace_missing
test -d "$CONF_DIR" || hold supervisor_conf_dir_missing
mkdir -p "$OPS" "$ROOT/state" "$ROOT/control_reports" "$ROOT/agent/out"

SOURCE_URL="https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/$EXPECTED_SOURCE_COMMIT/deploy/nox_six_channels.py"
temp_source="$(mktemp "$OPS/.nox_six_channels.XXXXXX")"
trap 'rm -f -- "$temp_source" "${temp_conf:-}"' EXIT

if [ -L "$DEST" ]; then hold destination_symlink; fi
if [ -e "$DEST" ]; then
  actual_sha="$(sha256sum "$DEST" | awk '{print toupper($1)}')"
  [ "$actual_sha" = "$EXPECTED_SOURCE_SHA256" ] || hold existing_source_differs
else
  curl -fsSL --retry 2 --connect-timeout 10 --max-time 60 "$SOURCE_URL" -o "$temp_source"
  actual_sha="$(sha256sum "$temp_source" | awk '{print toupper($1)}')"
  [ "$actual_sha" = "$EXPECTED_SOURCE_SHA256" ] || hold source_hash_mismatch
  chmod 0750 "$temp_source"
  mv -- "$temp_source" "$DEST"
fi

expected_conf="$(cat <<EOF
[program:nox_six_channels]
command=/usr/bin/python3 -I /workspace/nox/ops/nox_six_channels.py
directory=/workspace/nox
autostart=true
autorestart=true
startsecs=3
startretries=10
stopsignal=TERM
stopwaitsecs=20
stopasgroup=true
killasgroup=true
user=root
environment=NOX_EXPECTED_HOST="$NOX_EXPECTED_HOST",PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",LANG="C.UTF-8"
stdout_logfile=/workspace/nox/agent/out/nox_six_channels.out
stdout_logfile_maxbytes=5MB
stdout_logfile_backups=3
stderr_logfile=/workspace/nox/agent/out/nox_six_channels.err
stderr_logfile_maxbytes=5MB
stderr_logfile_backups=3
EOF
)"

if [ -L "$CONF" ]; then hold supervisor_config_symlink; fi
if [ -e "$CONF" ]; then
  current_conf="$(cat "$CONF")"
  [ "$current_conf" = "$expected_conf" ] || hold existing_supervisor_config_differs
else
  temp_conf="$(mktemp "$CONF_DIR/.nox_six_channels.XXXXXX")"
  printf '%s\n' "$expected_conf" > "$temp_conf"
  chmod 0640 "$temp_conf"
  mv -- "$temp_conf" "$CONF"
  temp_conf=""
fi

supervisorctl reread
supervisorctl update nox_six_channels
status="$(supervisorctl status nox_six_channels)"
case "$status" in
  *RUNNING*) ;;
  *) supervisorctl start nox_six_channels; status="$(supervisorctl status nox_six_channels)" ;;
esac
case "$status" in *RUNNING*) ;; *) hold service_not_running ;; esac

printf 'NOX_SIX_CHANNELS_INSTALL_COMPLETE=true\n'
printf 'source_commit=%s\nsource_sha256=%s\nexpected_host=%s\n' "$EXPECTED_SOURCE_COMMIT" "$EXPECTED_SOURCE_SHA256" "$actual_host"
printf 'supervisor_status=%s\n' "$status"

