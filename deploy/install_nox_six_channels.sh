#!/usr/bin/env bash
set -euo pipefail
umask 027
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export PATH

EXPECTED_SOURCE_COMMIT="7d182dd8fedca700ac4ef2816946baa714ff10e6"
EXPECTED_SOURCE_SHA256="21C6915B28C0F46AF8949BC334A02BCD0D8C590D8BA14FD7CE3A6DAA4B99C50E"
EXPIRES_UTC=1796774400
ROOT=/workspace/nox
DEST="$ROOT/ops/nox_six_channels.py"
OPS="$ROOT/ops"
CONF_DIR=/etc/supervisor/conf.d
CONF="$CONF_DIR/nox_six_channels.conf"

hold() { printf 'NOX_SIX_CHANNELS_INSTALL_HOLD %s\n' "$1"; exit 78; }

test "$(date -u +%s)" -lt "$EXPIRES_UTC" || hold expired
test -n "${NOX_EXPECTED_HOST:-}" || hold expected_host_required
test -n "${NOX_EXPECTED_INSTANCE_ID:-}" || hold expected_instance_id_required
[[ "$NOX_EXPECTED_HOST" =~ ^c\.[0-9]+$ ]] || hold expected_host_format
[[ "$NOX_EXPECTED_INSTANCE_ID" =~ ^[0-9]+$ ]] || hold expected_instance_id_format
test "$NOX_EXPECTED_HOST" = "c.$NOX_EXPECTED_INSTANCE_ID" || hold expected_host_instance_mismatch
actual_host="$(hostname | tr '[:upper:]' '[:lower:]')"
test "$actual_host" = "$NOX_EXPECTED_HOST" || hold wrong_host

for path in /workspace "$ROOT" "$OPS" "$ROOT/state" "$ROOT/control_reports" "$ROOT/agent" "$ROOT/agent/out" /etc/supervisor "$CONF_DIR"; do
  if [ -L "$path" ]; then hold "symlink_path_$path"; fi
  if [ -e "$path" ]; then
    [ -d "$path" ] || hold "path_not_directory_$path"
    read -r owner mode links <<< "$(stat -c '%u %a %h' "$path")"
    [ "$owner" = "0" ] || hold "directory_owner_$path"
    (( (8#$mode & 0022) == 0 )) || hold "directory_permissions_$path"
  fi
done
test -d "$ROOT" || hold workspace_missing
test -d "$CONF_DIR" || hold supervisor_conf_dir_missing
mkdir -p "$OPS" "$ROOT/state" "$ROOT/control_reports" "$ROOT/agent/out"
for path in "$ROOT/agent/out/nox_six_channels.out" "$ROOT/agent/out/nox_six_channels.err"; do
  if [ -L "$path" ]; then hold "symlink_log_$path"; fi
  if [ -e "$path" ]; then
    [ -f "$path" ] || hold "log_not_regular_$path"
    read -r owner mode links <<< "$(stat -c '%u %a %h' "$path")"
    [ "$owner" = "0" ] && [ "$links" = "1" ] || hold "log_metadata_$path"
    (( (8#$mode & 0022) == 0 )) || hold "log_permissions_$path"
  fi
done

SOURCE_URL="https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/$EXPECTED_SOURCE_COMMIT/deploy/nox_six_channels.py"
temp_source="$(mktemp "$OPS/.nox_six_channels.XXXXXX")"
trap 'rm -f -- "$temp_source" "${temp_conf:-}"' EXIT

if [ -L "$DEST" ]; then hold destination_symlink; fi
if [ -e "$DEST" ]; then
  [ -f "$DEST" ] || hold existing_source_not_regular
  actual_sha="$(sha256sum "$DEST" | awk '{print toupper($1)}')"
  [ "$actual_sha" = "$EXPECTED_SOURCE_SHA256" ] || hold existing_source_differs
  read -r owner mode links <<< "$(stat -c '%u %a %h' "$DEST")"
  [ "$owner" = "0" ] && [ "$links" = "1" ] || hold existing_source_metadata
  (( (8#$mode & 0022) == 0 )) || hold existing_source_permissions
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
environment=NOX_EXPECTED_HOST="$NOX_EXPECTED_HOST",NOX_EXPECTED_INSTANCE_ID="$NOX_EXPECTED_INSTANCE_ID",PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",LANG="C.UTF-8"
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
  [ -f "$CONF" ] || hold existing_supervisor_config_not_regular
  current_conf="$(cat "$CONF")"
  [ "$current_conf" = "$expected_conf" ] || hold existing_supervisor_config_differs
  read -r owner mode links <<< "$(stat -c '%u %a %h' "$CONF")"
  [ "$owner" = "0" ] && [ "$links" = "1" ] || hold existing_supervisor_config_metadata
  (( (8#$mode & 0022) == 0 )) || hold existing_supervisor_config_permissions
else
  temp_conf="$(mktemp "$CONF_DIR/.nox_six_channels.XXXXXX")"
  printf '%s\n' "$expected_conf" > "$temp_conf"
  chmod 0640 "$temp_conf"
  mv -- "$temp_conf" "$CONF"
  temp_conf=""
fi

supervisorctl reread
supervisorctl update nox_six_channels
if status="$(supervisorctl status nox_six_channels 2>&1)"; then status_rc=0; else status_rc=$?; fi
if [[ "$status" =~ ^nox_six_channels[[:space:]]+RUNNING[[:space:]] ]]; then
  [ "$status_rc" -eq 0 ] || hold targeted_status_nonzero
elif [[ "$status" =~ ^nox_six_channels[[:space:]]+STOPPED[[:space:]] ]]; then
  supervisorctl start nox_six_channels || hold targeted_start_failed
  for attempt in 1 2 3 4 5 6 7 8 9 10 11; do
    if status="$(supervisorctl status nox_six_channels 2>&1)"; then status_rc=0; else status_rc=$?; fi
    if [[ "$status" =~ ^nox_six_channels[[:space:]]+RUNNING[[:space:]] ]]; then
      [ "$status_rc" -eq 0 ] || hold targeted_status_nonzero
      break
    fi
    [[ "$status" =~ ^nox_six_channels[[:space:]]+STARTING[[:space:]] ]] || hold "targeted_status_${status:-empty}"
    [ "$attempt" -eq 11 ] || sleep 1
  done
  [[ "$status" =~ ^nox_six_channels[[:space:]]+RUNNING[[:space:]] ]] && [ "$status_rc" -eq 0 ] || hold "targeted_status_timeout_${status:-empty}"
else
  hold "unexpected_supervisor_status_${status:-empty}"
fi

printf 'NOX_SIX_CHANNELS_INSTALL_COMPLETE=true\n'
printf 'source_commit=%s\nsource_sha256=%s\nexpected_host=%s\n' "$EXPECTED_SOURCE_COMMIT" "$EXPECTED_SOURCE_SHA256" "$actual_host"
printf 'supervisor_status=%s\n' "$status"

