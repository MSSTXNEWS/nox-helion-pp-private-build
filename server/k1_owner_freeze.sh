# owner-run. Останавливает все службы supervisor, кроме связи (каналы Git/Диск/хаб/сторож). Ничего не удаляет.
KEEP='lanes|channel|rclone|drive_|hub|2way|link|watchdog|k1ch|git_|inbox|supervisor|control_poll|caddy|instance_portal|tunnel|cron|syncthing|sshd|jupyter'
supervisorctl status | awk '$2=="RUNNING"{print $1}' | grep -vE "$KEEP" > /tmp/nox_frozen.list
echo "останавливаю $(wc -l </tmp/nox_frozen.list) служб, остаются:"; supervisorctl status | awk '{print $1}' | grep -E "$KEEP"
xargs -r supervisorctl stop < /tmp/nox_frozen.list | tail -3
pkill -f llama-server 2>/dev/null; pkill -f llama-swap 2>/dev/null
echo "список остановленных: /tmp/nox_frozen.list (вернуть: xargs supervisorctl start < /tmp/nox_frozen.list)"
