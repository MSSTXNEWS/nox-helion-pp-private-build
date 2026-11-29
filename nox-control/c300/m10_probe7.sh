echo "K1: m10_probe7"
N=/workspace/nox
md5sum $N/mods/life_time.py $N/svc/living/living_svc.py $N/svc/mem/nox_mem.py | cut -c1-60
ps aux | grep -E "m10_dep2|m10d|living_svc|bench|python3 -I -$" | grep -v grep | awk '{print $2,$10,$11,$12,$13,$14}' | head
curl -s -m3 127.0.0.1:18215/health | head -c 100; echo; curl -s -m3 127.0.0.1:18220/health | head -c 100; echo
ls -la /tmp/m10d 2>/dev/null | head -12
ls -t $N/state/core/backup_m10b | head -5
tail -3 $N/svc/living/logs/living.log | cut -c1-200
echo END
