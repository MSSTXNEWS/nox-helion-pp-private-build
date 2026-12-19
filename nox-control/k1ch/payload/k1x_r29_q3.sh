N=/workspace/nox
echo "guard_q3: $(supervisorctl status nox_guard_q3 | awk '{print $2,$3,$4}')"; grep -E '^(command|directory)=' $(grep -l 'program:nox_guard_q3' /etc/supervisor/conf.d/*.conf) | cut -c1-180
ss -ltnp | grep -i -E 'guard' | awk '{print $4,$6}' | head
for p in 8120 8121; do echo "$p health=$(curl -s -m4 -o /dev/null -w %{http_code} http://127.0.0.1:$p/health)"; done
grep -n -E "8120|8121|guard" $N/web/pkg/server/chat_core.py | head -25 | cut -c1-170
ls $N/state/health/nox_guard_q3.json && python3 -c "import json;d=json.load(open('$N/state/health/nox_guard_q3.json'));print(d.get('status'),list(d.get('checks',[]))[:2])"
