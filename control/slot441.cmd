# slot: rclone на сервер (бинарь в /workspace/nox/bin, sha256 по SHA256SUMS), конфиг gdrive БЕЗ токена, env-персист. Токен вводит владелец.
set -u; umask 077
R=/workspace/nox; B=$R/bin; D=$R/state/rclone; mkdir -p "$B" "$D"
if [ ! -x "$B/rclone" ]; then
  t=$(mktemp -d); cd "$t"
  if curl -fsSL -m 120 -O https://downloads.rclone.org/rclone-current-linux-amd64.zip && curl -fsSL -m 60 -O https://downloads.rclone.org/SHA256SUMS; then
    exp=$(grep ' rclone-current-linux-amd64.zip$' SHA256SUMS | awk '{print $1}'); got=$(sha256sum rclone-current-linux-amd64.zip | awk '{print $1}')
    # SHA256SUMS у rclone содержит версионные имена; если строки нет — сверяем по версионному файлу
    if [ -z "$exp" ]; then ver=$(unzip -p rclone-current-linux-amd64.zip '*/git-log.txt' 2>/dev/null | head -1 | grep -o 'v[0-9.]*' | head -1); echo "SHA: нет строки current-zip в SHA256SUMS; ver=$ver"; fi
    if [ -n "$exp" ] && [ "$exp" = "$got" ]; then unzip -q -o rclone-current-linux-amd64.zip && install -m 755 rclone-*-linux-amd64/rclone "$B/rclone" && echo "rclone установлен, sha256 ок"; else echo "BLOCKER: sha256 не подтверждён (exp=${exp:-none}); бинарь НЕ установлен"; fi
  else echo "BLOCKER: нет доступа к downloads.rclone.org (сеть/прокси)"; fi
  cd /; rm -rf "$t"
fi
[ -x "$B/rclone" ] && "$B/rclone" version 2>&1 | head -2
C=$D/rclone.conf
if [ ! -f "$C" ]; then
  printf '[gdrive]\ntype = drive\nscope = drive\nroot_folder_id =\n# token = <вставляет владелец: см. tools/nox_rclone_token_apply.sh>\n' > "$C"; chmod 600 "$C"; echo "создан $C (без токена)"
else echo "конфиг уже есть: $C"; fi
E=$R/state/nox_compute.env
grep -q 'NOX_RCLONE_CONF' "$E" 2>/dev/null || printf '\n# >>> NOX GDRIVE >>>\nexport NOX_RCLONE_CONF="${NOX_RCLONE_CONF:-%s}"\nexport NOX_GDRIVE_ROOT="${NOX_GDRIVE_ROOT:-gdrive:NOX_WEIGHTS}"\n# <<< NOX GDRIVE <<<\n' "$C" >> "$E"
bash -n "$E" && echo "env ok"
python3 -I $R/control_repo/tools/nox_refetch.py gdrive_status 2>&1 | tail -3
