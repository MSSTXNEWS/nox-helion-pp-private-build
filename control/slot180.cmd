# slot180: READ-ONLY диагностика подъёма (ничего не меняет). uid/proc, логи spawn-ошибок llama_swap/brain_*/bringup_watch, d3, consent-схема, место.
cd /workspace/nox || exit 0
echo "--- id ---"; id; echo "euid=$(id -u)"; echo "unreadable_proc=$(for p in /proc/[0-9]*; do ls $p/fd >/dev/null 2>&1 || echo x; done | wc -l)"
echo "--- df ---"; df -h /workspace/nox /dev/shm | cat
echo "--- supervisor status (проблемные) ---"
supervisorctl status 2>&1 | grep -E "llama_swap|brain_|fallback_brain|bringup_watch|nox_lymph|nox_channels|FATAL|BACKOFF" | cat
for n in nox_llama_swap nox_brain_gnn nox_brain_gnn_si nox_brain_keeper nox_fallback_brain nox_bringup_watch; do
  echo "=== conf $n ==="; cat /etc/supervisor/conf.d/$n.conf 2>/dev/null | head -25
  echo "=== log $n ==="
  for f in /var/log/supervisor/$n*.log /workspace/nox/logs/$n*.log; do [ -f "$f" ] && { echo "# $f"; tail -n 25 "$f"; }; done
done
echo "--- llama-swap config/bin ---"
ls -la /workspace/nox/llama-swap* /workspace/nox/bin 2>/dev/null | head -20
which llama-swap llama-server 2>&1
echo "--- state ---"; ls -la state | head -60
cat state/lymph.json 2>/dev/null; echo; cat state/owner_consent.json 2>/dev/null | head -c 600; echo; ls state/successor_receipts.json state/memory_consent* 2>&1 | head
echo "--- d3 каскад ---"
tail -n 25 control_reports/full_enable.txt 2>/dev/null | cut -c1-300
curl -s -m 10 localhost:8790/health | head -c 300; echo
curl -s -m 5 localhost:8080/v1/models 2>/dev/null | head -c 400; echo
ss -ltnp 2>/dev/null | grep -E ":(8082|8084|8090|8795|8793|8104|8301|8302|8303|8308|8200|8100)\b" | cut -c1-140
echo "--- слот-поллер: root? ---"; ps -o user=,pid=,cmd= -C python3 | grep -i control_poll | head -3
