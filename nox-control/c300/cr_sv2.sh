echo "K1: cr_sv2 (supervisor for nox_edit/imgsvc + Caddy routes; names/codes only)"; export RUNNER_TRACKING_ID=""
# Создатель 28.11 ~23:00 МСК явно разрешил: nox_edit и imgsvc под supervisor + маршруты Caddy /api/asset/* /api/edit/* за паролем.
N=/workspace/nox; PY=$N/venv/bin/python; SCF=$(grep -lr "program:nox_sidecar" /etc/supervisor* /workspace/nox 2>/dev/null | grep -vE "bak|\.py$|\.md$|\.sh$" | head -1); SV=$(dirname "$SCF"); EXT=${SCF##*.}; echo "scf_found=$([ -f "$SCF" ] && echo 1 || echo 0) ext=$EXT lines=$(grep -c "program:" "$SCF")"; ts=$(date +%s)
echo "existing_prog: $(supervisorctl status 2>/dev/null | awk '{print $1"="$2}' | grep -iE 'edit|img|image' | tr '\n' ' ')"
mk(){ # name command dir envmode
  n=$1; cmd=$2; dir=$3; envline=$(awk '/^\[program:nox_sidecar\]/{f=1;next} /^\[/{f=0} f' "$SCF" | grep -E '^environment=' | head -1)
  [ "$4" = proc ] && { P=$(pgrep -f 'python -I .*image_service.py' | head -1); envline="environment=$(tr '\0' '\n' < /proc/$P/environ | grep -E '^NOX_[A-Za-z0-9_]*=[A-Za-z0-9_./:,-]*$' | sed 's/^\([^=]*\)=\(.*\)$/\1="\2"/' | paste -sd, -)"; }
  awk '/^\[program:nox_sidecar\]/{f=1;print;next} /^\[/{f=0} f' "$SCF" | sed -e "s#^\[program:.*\]#[program:$n]#" -e "s#^command=.*#command=$cmd#" -e "s#^directory=.*#directory=$dir#" -e "s#^stdout_logfile=.*#stdout_logfile=/var/log/$n.log#" -e "/^environment=/d" > $SV/$n.$EXT
  [ -n "$envline" ] && [ "$envline" != "environment=" ] && echo "$envline" >> $SV/$n.$EXT
}
if ! supervisorctl status nox_edit 2>/dev/null | grep -qE "RUNNING|STOPPED|FATAL|BACKOFF|STARTING|EXITED"; then mk nox_edit "$PY -I $N/mods/nox_edit.py" $N/mods sidecar; fi
if ! supervisorctl status nox_imgsvc 2>/dev/null | grep -qE "RUNNING|STOPPED|FATAL|BACKOFF|STARTING|EXITED"; then mk nox_imgsvc "$PY -I $N/imgsvc/image_service.py" $N/imgsvc proc; fi
pkill -f 'mods/nox_edit.py'; pkill -f 'python -I .*image_service.py'; sleep 3
supervisorctl reread >/dev/null 2>&1; supervisorctl update >/dev/null 2>&1; sleep 15
echo "sv: $(supervisorctl status nox_edit nox_imgsvc 2>&1 | awk '{print $1"="$2}' | tr '\n' ' ')"
echo "health imgsvc=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8500/health) edit=$(curl -s -m 5 http://127.0.0.1:18799/health | head -c 30) chat=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health)"
if [ "$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8500/health)" != 200 ]; then setsid nohup $PY -I $N/imgsvc/image_service.py >/tmp/imgsvc_fb.log 2>&1 </dev/null & echo imgsvc_manual_fallback; fi
if ! curl -s -m 5 http://127.0.0.1:18799/health >/dev/null; then (cd $N/mods && setsid nohup $PY -I $N/mods/nox_edit.py >/tmp/nedit_fb.log 2>&1 </dev/null &) ; echo edit_manual_fallback; fi
sleep 20; echo "health2 imgsvc=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8500/health) edit=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:18799/health)"
echo "orphan_manual=$(pgrep -fc 'xargs -0 -a')"
echo END
