# slot3: КОНСИЛИУМ СО СТАРШИМИ (локальная база :8104 + внешние старшие через шлюз :8793, только глубокое/сложное). rev4
setsid nohup bash control_repo/deploy/activate_seniors.sh >/dev/null 2>&1 < /dev/null &
echo "activate_seniors запущен -> logs/activate_seniors.txt"
