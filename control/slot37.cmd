# slot37: ПОДНЯТЬ ВСЁ — реюз slot35 (bringup_all + supervisor autostart/autorestart + up_status). Не дублируем, не обучаем.
cd /workspace/nox || exit 0
timeout 400 bash control_repo/control/slot35.cmd
