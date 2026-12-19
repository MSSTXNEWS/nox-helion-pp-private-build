#!/bin/bash
N=/workspace/nox
echo "== sleep daemon"; supervisorctl status nox_sleep_daemon; grep -h -E "command|environment|directory" /etc/supervisor/conf.d/nox_sleep_daemon.conf | cut -c1-250
f=$(grep -h '^command' /etc/supervisor/conf.d/nox_sleep_daemon.conf | grep -oE '/workspace[^ ]+\.py' | head -1); echo "file $f $(wc -l < $f)"; sed -n 1,70p $f | cut -c1-170
ls $N/state/sleep* $N/organs/mind 2>/dev/null | head -20
echo "== openhands err"; tail -5 $N/state/k1l/pip_openhands.log | cut -c1-200; python3 --version; ls /usr/bin/python3.1* 2>/dev/null
echo "== swarm handlers"; sed -n 1,40p $N/organs/swarm/safe_handlers.py | cut -c1-170
