echo "K1: cr_sv (supervisor for nox_edit/imgsvc + Caddy routes; names/codes only)"; export RUNNER_TRACKING_ID=""
# Создатель 28.11 ~23:00 МСК явно разрешил: nox_edit и imgsvc под supervisor + маршруты Caddy /api/asset/* /api/edit/* за паролем.
N=/workspace/nox; PY=$N/venv/bin/python; SV=/etc/supervisor/conf.d; ts=$(date +%s)
echo "existing_prog: $(supervisorctl status 2>/dev/null | awk '{print $1"="$2}' | grep -iE 'edit|img|image' | tr '\n' ' ')"
mk(){ # name command dir envmode
  n=$1; cmd=$2; dir=$3; envline=$(grep -E '^environment=' $SV/nox_sidecar.conf | head -1)
  [ "$4" = proc ] && { P=$(pgrep -f 'python -I .*image_service.py' | head -1); envline="environment=$(tr '\0' '\n' < /proc/$P/environ | grep -E '^NOX_[A-Za-z0-9_]*=[A-Za-z0-9_./:,-]*$' | sed 's/^\([^=]*\)=\(.*\)$/\1="\2"/' | paste -sd, -)"; }
  sed -e "s#^\[program:.*\]#[program:$n]#" -e "s#^command=.*#command=$cmd#" -e "s#^directory=.*#directory=$dir#" -e "s#^stdout_logfile=.*#stdout_logfile=/var/log/$n.log#" -e "/^environment=/d" $SV/nox_sidecar.conf > $SV/$n.conf
  [ -n "$envline" ] && [ "$envline" != "environment=" ] && echo "$envline" >> $SV/$n.conf
}
if ! supervisorctl status nox_edit 2>/dev/null | grep -q .; then mk nox_edit "$PY -I $N/mods/nox_edit.py" $N/mods sidecar; fi
if ! supervisorctl status nox_imgsvc 2>/dev/null | grep -q .; then mk nox_imgsvc "$PY -I $N/imgsvc/image_service.py" $N/imgsvc proc; fi
pkill -f 'mods/nox_edit.py'; pkill -f 'python -I .*image_service.py'; sleep 3
supervisorctl reread >/dev/null 2>&1; supervisorctl update >/dev/null 2>&1; sleep 15
echo "sv: $(supervisorctl status nox_edit nox_imgsvc 2>&1 | awk '{print $1"="$2}' | tr '\n' ' ')"
echo "health imgsvc=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8500/health) edit=$(curl -s -m 5 http://127.0.0.1:18799/health | head -c 30) chat=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health)"
echo "orphan_manual=$(pgrep -fc 'xargs -0 -a')"
# --- Caddy: маршруты редактора рядом с блоком NOX_SIDECAR
CF=$N/ops/web_chat_auth/Caddyfile; CADDY=/opt/instance-tools/bin/caddy
exec 8>/tmp/caddyfile.lock; flock -w 20 8 || { echo "caddy_lock_busy"; exit 0; }
cp -a $CF $CF.bak_nedit_$ts
$PY -I - $CF <<'PY'
import sys, re
f = sys.argv[1]; s = open(f, encoding="utf-8").read()
if "NOX_EDIT_ROUTES" in s: print("caddy already has NOX_EDIT_ROUTES"); sys.exit(0)
i = s.find("handle @nox_sidecar {")
if i < 0: print("caddy: no @nox_sidecar handle found"); sys.exit(0)
j = s.index("{", i); d = 0
for k in range(j, len(s)):
    d += (s[k] == "{") - (s[k] == "}")
    if d == 0: end = k + 1; break
ls = s.rfind("\n", 0, i) + 1; ind = s[ls:i]
blk = ("\n\n%s# NOX_EDIT_ROUTES (28.11, поток 1): редактор изображений -> nox_edit :18799\n%s@nox_edit {\n%s\tpath /api/asset /api/asset/* /api/edit /api/edit/*\n%s}\n%shandle @nox_edit {\n%s\trequest_header -X-NOX-User\n%s\treverse_proxy 127.0.0.1:18799 {\n%s\t\ttransport http {\n%s\t\t\tdial_timeout 2s\n%s\t\t\tresponse_header_timeout 400s\n%s\t\t}\n%s\t}\n%s}" % ((ind,) * 13))
open(f, "w", encoding="utf-8").write(s[:end] + blk + s[end:]); print("caddy block inserted after sidecar handle")
PY
V=$($CADDY validate --config $CF --adapter caddyfile 2>&1 | tail -1 | cut -c1-120); echo "caddy_validate: $V"
if echo "$V" | grep -qi "valid"; then
  R=$($CADDY reload --config $CF --adapter caddyfile 2>&1 | tail -1 | cut -c1-120); echo "caddy_reload: $R"
else cp -a $CF.bak_nedit_$ts $CF; echo "caddy: validate failed -> restored backup"; fi
echo "web_chat_auth=$(supervisorctl status nox_web_chat_auth 2>/dev/null | awk '{print $2}') gate=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:18091/ )"
echo END
