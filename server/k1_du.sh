cd /workspace
du -xh -d2 /workspace 2>/dev/null | sort -rh | head -45
echo ---NOX3; du -xh -d3 /workspace/nox 2>/dev/null | sort -rh | head -45
echo ---OTHER; du -xsh /root/.cache /tmp /var/log /var/tmp /dev/shm/* 2>/dev/null | sort -rh | head -15
df -h /workspace /dev/shm | tail -2
