# slot12: статус ночной цепочки (только чтение; поменять метку rev для повторного снимка): rev1
cd /workspace/nox || exit 0
echo "== overnight статус $(date -u +%FT%TZ)"; ls state/overnight/done 2>/dev/null | tr '\n' ' '; echo
echo "-- health --"; curl -s -m5 localhost:8790/health | head -c 200; echo; curl -s -o /dev/null -m5 -w "web:8080 http=%{http_code}\n" localhost:8080/
echo "-- selfwork --"; command -v supervisorctl >/dev/null && supervisorctl status nox_selfwork 2>&1 | head -1
echo "-- отчёт (последние 60 строк) --"; tail -60 control_reports/overnight.txt 2>/dev/null || echo "отчёта ещё нет"
