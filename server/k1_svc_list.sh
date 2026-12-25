supervisorctl status 2>&1 | awk '{print $1, $2}' | head -150
echo ---CONF; ls /etc/supervisor/conf.d | head -150
echo ---FREE; df -h /workspace /dev/shm | tail -2; nproc; free -g | head -2
