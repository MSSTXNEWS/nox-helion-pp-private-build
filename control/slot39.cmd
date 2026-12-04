# slot39: ИТОГ — control_reports/all_up.txt («ВСЁ ПОДНЯТО: да/нет/частично»).
cd /workspace/nox || exit 0
for i in $(seq 1 20); do [ -s control_reports/up_status.txt ] && break; sleep 5; done
timeout 100 bash ops/nox_all_up.sh inventory >/dev/null 2>&1
timeout 100 bash ops/nox_all_up.sh report
