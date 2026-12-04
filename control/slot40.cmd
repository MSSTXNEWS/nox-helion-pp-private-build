# slot40: КАНАЛЫ НАВСЕГДА — ставит демон nox_channels (supervisor autostart/autorestart) + цикл сводки; запуск мегаподъёма и Листа 2 в фоне. Обучение OFF.
# Конфиг самого поллера из слота не трогаем (--from-slot) — его обновляет бутстрап-команда владельца. Установщик отвязан (setsid), слот короткий.
cd /workspace/nox || exit 0
mkdir -p ops control_reports state
cp -f control_repo/deploy/nox_channels_install.py ops/nox_channels_install.py
rm -f control_reports/channels_install.txt
nohup setsid python3 -I ops/nox_channels_install.py --from-slot > control_reports/channels_install.txt 2>&1 < /dev/null &
for i in $(seq 1 30); do grep -q 'NOX CHANNELS' control_reports/channels_install.txt 2>/dev/null && break; sleep 5; done
cat control_reports/channels_install.txt | tail -n 40
