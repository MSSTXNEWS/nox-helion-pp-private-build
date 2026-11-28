echo "K1: cr_disc (read-only; names/counts)"; N=/workspace/nox
for f in /etc/caddy/Caddyfile $N/ops/Caddyfile $N/web/Caddyfile $N/caddy/Caddyfile; do [ -f $f ] && echo "caddyfile $f lines=$(wc -l < $f) sidecar_refs=$(grep -c '18798' $f) nox_sidecar=$(grep -c 'nox_sidecar' $f)"; done
CF=$(grep -rl '18798' /etc/caddy $N/ops $N/web $N/caddy 2>/dev/null | grep -iE 'caddy' | head -3 | tr '\n' ' '); echo "files_with_18798: $CF"
echo "caddy_proc: $(pgrep -a caddy | awk '{print $2,$3,$4,$5}' | cut -c1-120 | head -2) validate=$(which caddy)"
CD=$(grep -lr "program:nox_sidecar" /etc/supervisor /etc/supervisord* $N/ops 2>/dev/null | head -1); echo "sidecar_conf=${CD##*/} dir=$(dirname $CD | sed 's#/workspace/nox/#nox/#')"
echo "supervisor programs: $(supervisorctl status 2>/dev/null | awk '{print $1}' | tr '\n' ' ' | cut -c1-400)"
echo "image_service starters:"; grep -rlE "image_service" /etc/supervisor* $N/operators $N/ops $N/orchestrator* /etc/cron* 2>/dev/null | grep -vE "\.bak|\.log|\.pyc" | head -6 | sed 's#/workspace/nox/#nox/#'
(crontab -l 2>/dev/null | grep -c image_service | sed 's/^/cron_refs=/')
echo "sidecar conf keys: $(grep -E '^[a-z_]+=' $CD | cut -d= -f1 | tr '\n' ' ')"
echo END
