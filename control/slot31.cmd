# slot31: ПОЛНАЯ ЧИСТКА ДИСКА (владелец одобрил: удалить все 123 ГБ unmapped-моделей). Карантин с sha+манифестом -> затем реальное освобождение _to_delete.
# Защита: hot-набор (body + модели совета), ACTIVE-роли и файлы, открытые процессами, НЕ трогаются (сторож внутри disk_cleanup.sh). Манифест пишется ДО удаления (канон).
cd /workspace/nox || exit 0
D=/workspace/nox/control_repo/deploy; R2=control_reports/full_enable.txt
mkdir -p logs control_reports
echo "===== ЧИСТКА ДИСКА (владелец: удалить все 123ГБ unmapped) $(date -u +%FT%TZ) =====" >> "$R2"
echo -n "диск ДО: " >> "$R2"; df -h /workspace | tail -1 >> "$R2"
if [ ! -f "$D/disk_cleanup.sh" ]; then echo "HOLD: нет disk_cleanup.sh" >> "$R2"; exit 0; fi
# карантин: Tier A (мусор, удаляется сразу) + Tier B (mapped не-hot) + Tier B2 (unmapped) -> _to_delete, с манифестом
NOX_DEPLOY_DIR="$D" timeout 2400 bash "$D/disk_cleanup.sh" --apply --include-unmapped >> logs/disk_cleanup.txt 2>&1
echo "карантин завершён; манифест: state/disk_cleanup_manifest.tsv ($(wc -l < state/disk_cleanup_manifest.tsv 2>/dev/null) строк)" >> "$R2"
# реальное освобождение: только если манифест непустой (ничего без манифеста)
if [ -s state/disk_cleanup_manifest.tsv ] && [ -d _to_delete ]; then
  DU=$(du -sh _to_delete 2>/dev/null | cut -f1)
  find _to_delete -mindepth 1 -delete 2>/dev/null
  echo "освобождено из _to_delete (было ~$DU)" >> "$R2"
else
  echo "манифест пуст или нет _to_delete — ничего не удалено" >> "$R2"
fi
echo -n "диск ПОСЛЕ: " >> "$R2"; df -h /workspace | tail -1 >> "$R2"
echo "===== ЧИСТКА ЗАВЕРШЕНА $(date -u +%FT%TZ) =====" >> "$R2"
