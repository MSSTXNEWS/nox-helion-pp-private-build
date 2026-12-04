# A8 (ПРИПАРКОВАНО): ПЛАН чистки диска /workspace (dry-run, НИЧЕГО не меняет): инвентарь du, что освободят Tier A (кэши/недокачки), Tier B (веса вне hot-набора -> карантин), B2 (вне карты).
# Hot-набор защищён: тело :8104 + веса ACTIVE-ролей + всё открытое процессами. Лог: logs/disk_cleanup.txt
# Одобрить = одна строка:  git mv control/approved/A8_disk_cleanup.cmd control/slot15.cmd && git commit -m "approve A8" && git push origin ops-activate
cd /workspace/nox || exit 0
S=control_repo/deploy/disk_cleanup.sh
[ -f "$S" ] || { echo "HOLD: нет $S"; exit 0; }
timeout 600 bash "$S" --plan 2>&1 | tail -60
