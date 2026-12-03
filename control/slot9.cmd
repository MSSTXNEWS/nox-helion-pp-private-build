# slot9 (Кодер B): статус докачки (изменить строку-метку для повторного запуска): rev 1
cd /workspace/nox; echo "== slot9 ДОКАЧКА $(date +%F_%T)"; df -h /workspace|tail -1; pgrep -fc dl_daemon.py; python3 control_repo/deploy/studii/models53.py status | head -60; echo "--лог--"; tail -15 agent/out/dl_daemon.log 2>&1
