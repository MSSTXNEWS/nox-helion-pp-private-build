#!/bin/bash
# Применить токен Google Drive, который ВЛАДЕЛЕЦ положил в /workspace/nox/state/rclone/token.json (результат `rclone authorize "drive"` на ПК).
# Значение токена не печатается и не логируется. После применения token.json удаляется.
set -eu; umask 077
D=/workspace/nox/state/rclone; C=$D/rclone.conf; T=$D/token.json
[ -s "$T" ] || { echo "нет $T — токен ещё не положен владельцем"; exit 0; }
python3 -I - "$C" "$T" <<'PY'
import sys, json, re
c, t = sys.argv[1:]; tok = open(t).read().strip()
if tok.startswith("{") is False: tok = tok[tok.find("{"):tok.rfind("}")+1]
json.loads(tok)                                   # валидность JSON, значение не печатаем
s = open(c).read()
s = re.sub(r'(?m)^token\s*=.*$', 'token = ' + tok.replace("\\", "\\\\"), s) if re.search(r'(?m)^token\s*=', s) else s.rstrip("\n") + "\ntoken = " + tok + "\n"
open(c, "w").write(s)
PY
chmod 600 "$C"; shred -u "$T" 2>/dev/null || rm -f "$T"
echo "токен применён (значение не показано); проверка:"
timeout 60 /workspace/nox/bin/rclone --config "$C" lsd gdrive: 2>&1 | head -5 | cut -c1-120
