# slot471: ВЫНОС ВСЕХ перекачиваемых весов (cold+warm) по refetch-манифесту. По одной модели: не занят -> build(HF-ревизия, LFS sha256, локальный sha256, HEAD) -> verified -> sha-сверка -> удаление файла.
# Без verified-источника / занятые (в т.ч. горячие, смапленные работающими процессами) — ОСТАВЛЯЮТСЯ и перечисляются. Массового rm нет. Обучение/деньги/ключи не трогаются.
cd /workspace/nox || exit 0
T=control_repo/tools/nox_refetch.py; REP=control_reports/sweep.txt
[ -f "$T" ] || { echo "HOLD: нет $T"; exit 0; }
python3 -m py_compile "$T" || { echo "HOLD: py_compile"; exit 0; }
mkdir -p control_reports
if pgrep -f '[n]ox_refetch.py.*sweep' >/dev/null; then echo "sweep уже идёт"; else
  { echo "=== SWEEP START $(date -u +%FT%TZ)"; echo "DISK_BEFORE: $(df -BG /workspace | tail -1)"; } > "$REP"
  nohup setsid bash -c "python3 -I $T sweep >> $REP 2>&1; echo \"DISK_AFTER: \$(df -BG /workspace | tail -1)\" >> $REP; echo SWEEP_DONE \$(date -u +%FT%TZ) >> $REP" >/dev/null 2>&1 < /dev/null &
fi
for i in $(seq 1 78); do grep -q SWEEP_DONE "$REP" 2>/dev/null && break; sleep 10; done
tail -n 90 "$REP" | cut -c1-200
echo "$(date -u +%FT%TZ) sweep: см. $REP, манифест state/refetch_manifest.json, итог state/refetch_sweep.json" >> control_reports/express_up.txt
