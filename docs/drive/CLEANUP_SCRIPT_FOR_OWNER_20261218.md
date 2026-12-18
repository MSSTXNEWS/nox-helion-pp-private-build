# Скрипт массовой уборки (запускает ВЛАДЕЛЕЦ; ассистент не запускал)
Только корзина (30 дней), без окончательного удаления. Требует собственной авторизации владельца (rclone config / gcloud) — токены ассистенту не передавать.
1. Сначала просмотреть DUPLICATES_BY_TITLE_SIZE_20261218.csv: совпадение «название+размер» НЕ доказывает дубль — сверить md5.
2. rclone: `rclone lsf gdrive: --format "pih" --hash md5 -R --files-only > all.txt`; `rclone dedupe --dedupe-mode newest --by-hash gdrive:NOX --dry-run` (убрать --dry-run после просмотра); `rclone config` флаг `--drive-use-trash=true` (по умолчанию) оставить.
3. Документы без права canTrash (MANUAL_DELETE_LIST): удалять вручную в интерфейсе Диска.
4. Перенос в папки 00_ЕДИНЫЙ_КАНОН…07_АРХИВ: `rclone moveto gdrive:{id}`-аналог через Drive API files.update addParents/removeParents по id (ссылки по id не ломаются); сперва `git grep` путей Диска в скриптах K1/NOX2.
