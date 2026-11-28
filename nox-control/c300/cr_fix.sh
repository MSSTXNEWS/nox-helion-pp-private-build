echo "K1: cr_fix"
# Восстановление после cr_sv: nox_edit/imgsvc в ERROR. Чиним, при неудаче — ручной запуск как раньше.
export RUNNER_TRACKING_ID=""; N=/workspace/nox; SV=/etc/supervisor/conf.d
for n in nox_edit nox_imgsvc; do
  echo "$n reread: $(supervisorctl reread 2>&1 | grep -c ERROR) err; conf_lines=$(wc -l < $SV/$n.conf)"
  grep -E '^(\[program|command|directory|user|autostart|autorestart)' $SV/$n.conf | sed 's#/workspace/nox#N#g' | cut -c1-90
  tail -c 600 /var/log/$n.log 2>/dev/null | grep -oE "(Error|Errno|No such|Permission|Traceback|ModuleNotFound|Address already)[^\n]{0,60}" | head -3
done
echo "chat=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health) br=$(pgrep -fc body_restart) q32=$(pgrep -fc q32_dep)"
echo END
