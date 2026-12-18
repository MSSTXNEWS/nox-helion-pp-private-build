# NOX — ТЗ: Слой 2. Модели и каскад (комплектация 17.12) · 18.12.2026

BODY Inkling-2-Mini-Prime v1.1 Q4_K_M + mmproj Q8; S0/S1/S2 T-pro-it-2.1 Q5_K_M; A1 Nemotron-Cascade-2-30B-A3B Q4_K_M; A2 Nemotron-3.5-Bolt-E4B Q4_K_M; T-Search Q5_K_M; Flint v1.1 Q4_K_M; Hy-MT3-7B Q8. Не считать модель установленной без evidence.

Все команды K1 исполняются штатным каналом основным агентом (очередь K1 этим ТЗ не трогается). «Smoke» = один функциональный запрос, не бенчмарк; пока нет слова владельца (OD-16) приёмка идёт по /health, журналам и py_compile.

| ID | Цель | Вход → выход | Пути и команды (Диск / интернет / репо / K1) | Приёмка (evidence) | Кто · порядок · зависит |
|---|---|---|---|---|---|
| MOD-01 | Манифест комплектации с SHA256 | файлы весов → models/MANIFEST_20261218.json (роль, путь, размер, sha256, источник HF) | K1: models/; Интернет: страницы моделей на HF | все 9 позиций присутствуют или помечены MISSING | K1-агент · 1 · M-01 |
| MOD-02 | BODY :8104 Inkling + mmproj | запуск llama-server --mmproj <Q8>, ctx по M-09 | K1: pid 464318 (факт 17.12); cmd в channel/ | /health :8104 200; в /props виден mmproj | K1-агент · 2 · MOD-01 |
| MOD-03 | S0/S1/S2 = T-pro на :8110 | один процесс, --parallel 3, три системных промпта ролей | K1: ops/nox_manager/role_aliases.json | /slots показывает 3 слота; alias think/mind → :8110 | K1-агент · 2 · MOD-01 |
| MOD-04 | A1 Cascade-2 на :8111 | ik_llama (CPU, -rtr) — уже поднят | K1: features/cascade_ik_cmd.txt | /health 200 (факт 18.12: 19.96 t/s генерации по 1 запросу) | готово; страховка M-04 |
| MOD-05 | A2 Bolt-E4B на :8112 | запуск, роль reflex | K1: role_aliases.json | /health :8112 200 | K1-агент · 3 · MOD-01 |
| MOD-06 | T-Search и порт поиска | карта порт↔роль; запуск; связка с features/ingest | K1: role_aliases.json; порт :8115 — сверить, чьё | роль search в алиасах, /health 200 | K1-агент · 3 · MOD-01 |
| MOD-07 | Flint v1.1 как дополнительный контур | назначение роли (reflect/extra) — уточнить по MASTER BODY SPEC 1PWjclBz | Диск: 1PWjclBz…; K1: алиас | роль и порт записаны в паспорт; /health 200 | Sonnet-A читает спек, K1-агент запускает · 4 |
| MOD-08 | Hy-MT3-7B Q8: роль translate | запуск, алиас translate; RU↔EN для поиска/ответа | K1: role_aliases.json | /health 200; alias translate разрешается | K1-агент · 4 · MOD-01 |
| MOD-09 | Синхронизация паспорта с комплектацией | deploy/model_map.json и HOT_SET (92 против 91) → патч под 17.12; Qwen3.6/Qwen4 строки → ARCHIVE | Репо: ops-activate:deploy/model_map.json (только патч-файл в docs/tz/patches/, без пуша в чужую ветку) | патч применяется git apply --check; число HOT совпадает | Sonnet-A патч, Sonnet-B проверка · 3 · MOD-01 |
| MOD-10 | Реестр ролей 91 → действующие/архив | таблица ролей: ACTIVE/WARM/ARCHIVE по слову владельца 17.12 | Диск: 19jpOnLL (каталог 91), 1X5JnXss (ONEMIND) | csv docs/tz/roles_active.csv; ни одна роль без модели-носителя или статуса HOLD | Sonnet-B · 5 · MOD-09 |
| MOD-11 | Раскладка слоёв и контекстов по железу | ngl/ctx/parallel на роль в пределах резервов | K1: cmd-файлы; результат M-09 | суммарно VRAM ≤ доступно −3 GB, RAM ≤ −10 GB | Sonnet-A · 3 · M-09 |
| MOD-12 | Охранные модели (HOLD сейчас) | Qwen3Guard-Gen веса (нет в каталоге), Prompt-Guard (нужен HF-токен владельца OD-09) | Интернет: HF; Apache/Meta условия; K1: models/spec/ | файлы + sha256 в манифесте; иначе явный HOLD | владелец токен · 6 · SAF-01 |
| MOD-13 | Эмбеддинги и rerank | bge-m3 :8082 и flashrank (скачивается при 1-м вызове) | K1: nox_bge_m3_embed; features/rag/config.json | /health :8082 200; flashrank кеш на SSD | K1-агент · 3 · MOD-01 |
| MOD-14 | Спекулятивное декодирование | проверить совпадение токенайзера Bolt-E4B с T-pro/BODY как draft; если нет — не включать | Интернет: llama.cpp speculative docs; HF tokenizer.json (сравнение файлов) | решение да/нет с причиной в docs/tz/spec_decode.md | Sonnet-B · 7 · MOD-11 |
| MOD-15 | Тёплые/холодные веса и склад | холодные удалены владельцем 17.12 (~69 GiB): хранить манифест для докачки; склад на ПК/Диске | Диск/ПК владельца; K1: models/warm не трогать | манифест содержит URL+SHA для каждого удалённого | Sonnet-B · 6 · MOD-01 |
| MOD-16 | Запись provenance лицензий (не запрет) | лицензия каждой модели → поле в манифесте (решение 02.12: лицензии не ограничены) | HF model cards | поле license заполнено, гейтов нет | Sonnet-B · 6 · MOD-01 |
