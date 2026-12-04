# slot21: СТРАНИЦА ОТЧЁТОВ как раздел веба — NOX пишет авто-обновляемый status.html прямо в served-папку Резонанса.
# Открывается как /status.html на том же адресе, где ты смотришь Резонанс. Не туннель, не скрытый канал — видимая страница твоего приложения. Секретов в ней нет (диск/GPU/службы/роли/лог загрузки/план чистки).
cd /workspace/nox || exit 0
WD=$(ls -d /workspace/nox/webserve 2>/dev/null | head -1)
[ -d "$WD" ] || WD=$(dirname "$(find /workspace/nox -maxdepth 3 -name index.html 2>/dev/null | grep -iE 'webserve|web-live|rezonans|serve' | head -1)" 2>/dev/null)
[ -d "$WD" ] || WD=/workspace/nox/pub
mkdir -p "$WD" ops
cat > ops/status_page.sh <<'SH'
#!/bin/bash
R=/workspace/nox; WD="__WD__"
while true; do
 {
   echo '<!doctype html><html><head><meta charset=utf-8><meta http-equiv=refresh content=30><title>NOX STATUS</title></head><body style="background:#0b0b10;color:#cfd3dc;font:13px/1.55 ui-monospace,monospace;padding:16px"><pre>'
   echo "NOX STATUS  $(date -u +%FT%TZ)  (авто-обновление 30с)"
   echo "===== DISK ====="; df -h /workspace | tail -1
   echo "===== RAM /dev/shm ====="; df -h /dev/shm 2>/dev/null | tail -1
   echo "===== GPU ====="; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader 2>/dev/null
   echo "===== SERVICES (не RUNNING) ====="; supervisorctl status 2>/dev/null | grep -v RUNNING
   echo "running total: $(supervisorctl status 2>/dev/null | grep -c RUNNING)"
   echo "===== РОЛИ (health) ====="; curl -s -m8 http://127.0.0.1:8790/health 2>/dev/null | python3 -m json.tool 2>/dev/null | grep -iE '"active"|"hold"|advice' | head
   echo "===== ЗАГРУЗКА МОДЕЛЕЙ (хвост) ====="; grep -E 'PROBE|RAM budget|СТОРОЖ|OK |FAIL|too big|end' "$R/logs/load_all_models.txt" 2>/dev/null | tail -30
   echo "===== ПЛАН ЧИСТКИ ДИСКА (хвост) ====="; tail -35 "$R/logs/disk_cleanup.txt" 2>/dev/null
   echo "===== FULL_ENABLE / КАСКАД (хвост) ====="; tail -22 "$R/control_reports/full_enable.txt" 2>/dev/null
   echo '</pre></body></html>'
 } > "$WD/status.html.tmp" 2>/dev/null && mv -f "$WD/status.html.tmp" "$WD/status.html" 2>/dev/null
 sleep 30
done
SH
sed -i "s#__WD__#${WD//#/\\#}#g" ops/status_page.sh
chmod +x ops/status_page.sh
pkill -f status_page.sh 2>/dev/null; sleep 1
nohup bash ops/status_page.sh >/dev/null 2>&1 &
sleep 3
echo "status.html пишется в: $WD  (открывай /status.html на адресе Резонанса)"
