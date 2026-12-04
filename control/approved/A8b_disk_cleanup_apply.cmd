# A8b (ПРИПАРКОВАНО; ТОЛЬКО ПОСЛЕ ПРОСМОТРА ПЛАНА A8 и «ок» Создателя): РЕАЛЬНАЯ чистка. Tier A удаляется (кэши/недокачки); Tier B-веса -> sha256 + state/disk_cleanup_manifest.tsv -> _to_delete/ (обратимо, НЕ hard-delete).
# Освобождение места из _to_delete/ — отдельный шаг владельца. Процессы/hot-набор не трогаются. Без --include-unmapped модели вне карты не двигаются.
# Одобрить = одна строка:  git mv control/approved/A8b_disk_cleanup_apply.cmd control/slot16.cmd && git commit -m "approve A8b" && git push origin ops-activate
cd /workspace/nox || exit 0
S=control_repo/deploy/disk_cleanup.sh
[ -f "$S" ] || { echo "HOLD: нет $S"; exit 0; }
mkdir -p state/disk_cleanup; RUN=state/disk_cleanup/runner_$(date +%s).sh; cp -f "$S" "$RUN"
NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy nohup setsid bash "$RUN" --apply >> logs/disk_cleanup.run.log 2>&1 < /dev/null &
sleep 5; echo "disk_cleanup --apply запущен (фон). Итог: tail -20 logs/disk_cleanup.txt; манифест: state/disk_cleanup_manifest.tsv"
