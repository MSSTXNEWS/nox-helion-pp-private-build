# Исполнительный лист: комплектация — статус 17.12.2026 22:30 UTC (факт с K1)

Источник факта: логи и ответы канала K1 (res_s004/s005/s006), не оценка.

| Шаг | Статус | Доказательство |
|---|---|---|
| Остановка программ nox_* кроме связи | ВЫПОЛНЕНО 21:45 | recomplect_20261217T214501.log; BODY :8104 не трогали |
| Удаление старого (15 папок, ≈46,5 ГиБ: warm, spec, stewards, big, gpu, staging, mx, draft, agents, body, body_ab, context, g5, subcores, body_inkling2_iq4) | ВЫПОЛНЕНО 21:45 | лог «УДАЛЕНО окончательно»; карантина нет; уникальных данных в списке не было |
| Загрузка S0/S1/S2 T-pro-it-2.1 Q5_K_M (21.62 ГиБ) | ВЫПОЛНЕНО, sha256 5c93325a18de… | receipts + размер файла |
| Загрузка A1 Nemotron-Cascade-2-30B-A3B Q4_K_M (23.03 ГиБ) | ВЫПОЛНЕНО, sha256 916a371ed63e… | receipts |
| Загрузка A2 Nemotron-3.5-Bolt-E4B Q4_K_M (4.81 ГиБ) | ВЫПОЛНЕНО, sha256 5f0f982d11bc… | receipts |
| T-Search Q5_K_M (≈23.6 ГиБ) | НЕ ЗАГРУЖЕНО: нет места при резерве 22 ГиБ | лог «СТОП» |
| Flint v1.1 Q4_K_M (≈21.8 ГиБ) | НЕ ЗАГРУЖЕНО: нет места | лог «СТОП» |
| Hy-MT3-7B Q8_0 (≈8.0 ГиБ) | НЕ ЗАГРУЖЕНО: нет места | свободно 22.7 при резерве 22 |
| Связи: ROLES.json, model_map_cascade_v17.json | ЗАПИСАНО 21:53 (SEARCH/EXTRA/TRANSLATOR в ROLES.json пока без файлов) | s006 |
| Запуск программ, optimize-конфиг | start 21:54, recomplect_optimize.json записан | supervisorctl status |
| Загрузка весов T-pro/Cascade/Bolt в серверы llama (:81xx) | НЕ ПОДТВЕРЖДЕНО: работает только BODY :8104 | ps llama-server |

Блокер: нужно ≈53.4 ГиБ + резерв 22 ГиБ, свободно 22.7 ГиБ. Крупное, что осталось: synergy37 = 156 ГиБ
(49 папок, обучен/собран 10–12.12: code_quality 22, improver_quality 22, deep_advisor_quality 23, retrieval_quality 24,
deep_advisor_dense 16 и др.) — вероятно уникальные данные, без слова владельца не трогать (MASTER BODY §17).

Резервы сохранены: 3 ГБ VRAM / 10 ГБ RAM / 22 ГиБ SSD. Новых тестов и бенчмарков нет.
