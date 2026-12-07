# NOX HELION v13.3 — ФИЗИЧЕСКИЙ МЕГАПАТЧ И ПОЛНЫЙ ПЛАН ИСПОЛНЕНИЯ

**Дата:** 07.12.2026  
**Статус:** SOURCE-CANDIDATE. Нативный выпуск K1 считается выполненным только после проверенного readback квитанций на том же артефакте.  
**Главный результат:** 15 отдельных native-gated AUTO-процессов + работающий OwnerPort с оригинальными TaskID, подтверждённая полезная обработка и защищённый перезапуск ядра NOX.

## 0. Не переизобретаем систему

Приоритет первичных источников: действующий [канон v12 (32 вкладки)](https://docs.google.com/document/d/1uBKzyoTalzK4ugQhsbZNRy-C44-YlqbS6ALj_sTD3oc/edit), [мастер-паспорт v12.10 (4 524 ID / 74 категории)](https://docs.google.com/document/d/1mPvQXfNp7Wvq8orXH8HD4hcpWLZZ62LKiUfdIdX6ByI/edit), [NOX SUPERMIND v13.0 + приложение v13.1 (75 предложений)](https://docs.google.com/document/d/12F5o5U0DJD_cR1_y-Otvg14Nhq6co7cInRssz8DmBAY/edit), [каталог 91 модели](https://docs.google.com/document/d/19jpOnLL0pMkyz2ppyssgrTKDhDUZiIhD9DG8ZMkiPBY/edit), [v12.11 fabric](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/blob/ops-activate/deploy/nox_v4/autonomy_fabric_v12_11.py), [native AUTO15 v12.8](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/blob/ops-activate/deploy/nox_auto15_native_megafleet_v12_8.py).

Исторические счётчики **4 305 / 4 524 / 1 838 / 9 883 / 9 941 / 22 620** относятся к различным реестрам/редакциям и не являются 15 реально выполненными заданиями. В каноне сохраняются 8 ядер `C01–C08`, 32 кластера, 71 S-функция, 202 способности разума, 530 требований, 89 идей, 60 фантастических идей, SRV-BACKEND-011, I49, NOX200 и неупрощённые отрицательные критерии. Проект не создаёт вторую очередь, вторую память, второго OwnerPort или нового владельца GPU.

**Реальный исполнительный статус определяется отдельно:** `SOURCE_PUBLISHED → SOURCE_TESTED → K1_APPLIED → PID_OBSERVED → OWNER_LEASED → TOOL_EFFECT_VERIFIED → REVIEWED → COMBANK_ACCEPTED`. Передача команды в GitHub не является K1_APPLIED. PID не является OWNER_LEASED. Состояние `READY_FOR_REVIEW` не является DONE.

## 1. Мегапатч: точные файлы

| Исходник | Действие | Требование сохранности |
|---|---|---|
| `deploy/nox_k1_megapatch_auto15_v13_3.py` | Новый аддитивный K1-координатор | Не переписывает production worker, S03, owner, COMBANK |
| `deploy/tests/test_nox_k1_megapatch_auto15_v13_3.py` | Набор offline unit проверок | Результат вне K1 всегда явно offline |
| `control/slot97656.cmd` | Адресный одноразовый запуск штатным GitHub poller | Перед запуском проверяет Git blob SHA и `--selftest` |
| `deploy/NOX_V13_3_FULL_EXECUTION_PLAN.md` | Документ + регламент | Привязка к источникам и критериям приёмки |

Текущий K1-исполнитель **переиспользует** `nox_auto15_native_megafleet_v12_8.py` (15 настоящих Supervisor child processes с отдельным PID/boot ID/heartbeat). После установки каждый Worker вызывает только существующий OwnerPort `select_ready_task_exact`/`claim_and_start_exact` с CAS+lease+fence, не выдумывает TaskID. Если доверенный OwnerPort не подтверждён, физический Worker остаётся HOLD, не имитирует полезную работу.

**Важное ограничение:** GitHub poller на K1 принимает изменённые `control/slot*.cmd`. Он предварительно сохраняет курсор, поэтому новый слот выполняется максимум один раз на точный SHA команды. Перед публикацией в рабочую ветку надо учитывать риск исторических старых слотов при утере курсора: ни одна новая команда не должна запускать произвольные shell-операции; существующую службу poller нельзя перезапускать в этой транзакции.

## 2. Пошаговая программа — от исходников до 15 полезных AUTO

### G0 — Точный «слепок» K1 (только чтение)

1. Сверить `control_repo` SHA, Git blob всех источников, `state/STOP*`, cgroup RAM, свободный диск, Supervisor и heartbeat poller.
2. Сверить реальный `ops/nox_native_owner_port_v12.py`, `state/nox_owner_auto15_binding.json` (signed/approved), фактический snapshot от единственного owner.
3. Проверить S03/КОМБАНК, аренды, lease/fence/STOP-epoch, источники текущей очереди и текущую загруженную MAIN. Снимки без времени или непроверенной схемы — HOLD.
4. Вывод: `NOX_K1_NATIVE_INVENTORY.json` с версией, точными PID, правами, проблемами. Не повышать статус из-за публикации.

### G1 — Зафиксировать исходники и QA мегапатча

1. Сохранить канон и паспорт как источники; исходные ID не переименовывать.
2. Проверить `git hash-object`, синтаксис Python, `bash -n`, тесты на STOP, OwnerPort, устаревшие квитанции, 14/15 PID, дубли PID, срыв перезапуска, запрет false PASS.
3. Завести единый `source_sha` и зафиксировать проверенные Git tree/commit; предоставить откат именно на новый код, не «откатить» S03.
4. Публикация новых файлов — **SOURCE_PUBLISHED**; запуск процессов не следует автоматически.

### G2 — Физически поднять пятнадцать Worker

1. Проверить текущее состояние K1 и свободные ресурсы (минимум 5 GiB disk и 1.5 GiB memory headroom), все запреты STOP.
2. Пропустить установки только если имеется точно идентичный готовый `megafleet.py` и 15 Supervisor-конфигов. Отличающийся файл не перетирать.
3. Создать только недостающие `nox_auto15_exec_01` … `nox_auto15_exec_15` и `nox_auto15_exec_monitor` штатным `v12.8 --install`.
4. Каждый процесс: уникальный PID, `boot_id`, FLOCK, heartbeat, изоляция попыток, допустимый ресурсный класс. При 14 PID = HOLD; 15 псевдозаписей = HOLD.
5. Внешне проверить реальный `supervisorctl status`, `/proc/<PID>/cmdline`, 15 heartbeat и `nox_auto15_native_fleet_v12_8.json`.
6. Если OwnerPort недоступен, процессы могут быть физически RUNNING, но **задачи остаются заблокированными**, это отдельный показатель.

### G3 — Дать Worker настоящие задания через одного владельца

1. Не генерировать ни одного нового READY для достижения красивой цифры 15. Выбирать только существующие оригинальные `TaskID+revision`.
2. OwnerPort обязан подтверждать `native_attested/queue_is_incumbent/owner_cas_healthy/stop_healthy/s03_healthy/combank_healthy` и реальный `STOP=clear`.
3. Каждый Worker запрашивает атомарную аренду `slot_id`, `TaskID`, `revision`, `packet_sha`, `owner_epoch`, `stop_epoch`, `fence`, `resource_permit`.
4. Все задачи исполняются через существующие CODE/WEB/RESEARCH/TEST ToolPort; 15 Worker могут одновременно ждать GPU-модель, но нельзя запускать 15 копий весов.
5. Для 15 реально **работающих задач** требуются 15 разных, одновременных native `TaskID/run_id` или истинный журнал 15 завершённых оригинальных TaskID; без этого — статус PROCESS_READY, а не PRODUCTIVE_15.
6. При ошибке/timeout поискать `attempt_id/effect_id` в owner, а не повторять внешнее действие вслепую.

### G4 — Перезапуск ядра NOX, не всего сервера

1. Перезапуск адресный, а не `reboot`, `pkill -9` или `supervisorctl restart all`.
2. Сверить отсутствие активных аренд, три последовательных idle-pulse чата, актуальный STOP epoch и OwnerPort; на нативном слое есть право на перезапуск только 5 перечисленных служб.
3. Последовательно `supervisorctl restart` для `nox_autonomic_a_v12`, `nox_autonomic_b_v12`, `nox_autonomic_c_v12`, `nox_selfmodel_v1`, `nox_metacognition_v12`. После каждой — RUNNING + новая проверка OwnerPort/STOP.
4. Poller, главный LLM, GPU owner, S03 и КОМБАНК не прерываются. При активной задаче, неясном состоянии OwnerPort или отказе — HOLD с точной причиной и без возобновления опасного действия.
5. Перепроверить 15 процессов и сохранённость их журналов, не выдавать предыдущие PID за новые подтверждения выполнения задач.

### G5 — Первый действительный оригинальный CODE TaskID

1. Исходный TaskPacket (цель, запрещённые изменения, критерии) → STEP0 L0–L4 → SCOUT root-cause с доказательствами.
2. Два независимых советника A/B предлагают конкурирующие diff, третий JUDGE ищет фальсификатор и выбирает основу, без голосования.
3. FORGE из pinned `base_sha` создаёт worktree, patch и реальные тесты; sandbox выполняет их, оценивает безопасность.
4. Нативный owner применяет разрешённое изменение, делает readback installed SHA, без остановки пользовательского чата.
5. Независимый ревизор сверяет дифф и отрицательные критерии; КОМБАНК принимает ровно тот же `TaskID+revision+fence+effect`.
6. S03 получает подтверждённый опыт только после COMBANK_ACCEPTED.

### G6 — Масштабирование до 15 полезных исполнителей

1. Отдельно измерить профили 1→3→6→10→15 native TaskID и ресурсных permits (все оригинальные).
2. Графический/диалоговый MAIN имеет приоритет; фоновые инференсы уступают при p95-регрессии >35% к закреплённому baseline.
3. 15 настоящих процессов не равны 15 одновременным GPU генерациям; слотность вычисляется из живого resource broker.
4. Распределение начальной специализации: AUTO-01..04 CODE, 05..07 DESIGN, 08..11 UI, 12..15 WEB; idle Worker получает другой тип работ по разрешённому ToolGrant. `CODER-01/02/03` — общие службы SCOUT/FORGE/JUDGE.
5. Запускать дифференциальные тесты CPU/VRAM, удерживать запас RAM, не свапать активную модель через SIGKILL.
6. Считать производительность по оригинальным подтверждённым TaskID, а не по длительности Supervisor RUNNING.

### G7 — Мегапатчи по всему списку канона

Паспорт содержит **4 524 идентификатора**; они НЕ все являются непосредственно исполнимыми корневыми задачами. После crosswalk и фильтрации ссылочных/модельных записей назначить работу каноническим заданиям в исходной очереди. Условное разбиение полного паспортного охвата (НЕ claim о 4 524 READY): MP-01..MP-15 по 300 ID, MP-16 — 24 ID.

| Пакет | Диапазон покрытия | Действие | Приёмка |
|---|---|---|---|
| MP-01 | 0001–0300 | Owner/CAS/STOP; реальные исполнители; доказательства | Один CODE Accepted + 15 worker PID |
| MP-02 | 0301–0600 | Очередь, ревизор, КОМБАНК, обратные квитанции | Без ложного DONE и дублей |
| MP-03 | 0601–0900 | S03 LONG/WORKING/TASK, рестарты | После reboot программы опыт без потери |
| MP-04 | 0901–1200 | Модели и микросервисы | Файлы SHA + реальные POST |
| MP-05 | 1201–1500 | Вайб-кодинг, AST, worktree | Реальный diff+effect |
| MP-06 | 1501–1800 | WEB и UI, preview, Playwright | Сквозная браузерная проверка |
| MP-07 | 1801–2100 | Консилиум, обратная связь | Контрпример не теряется |
| MP-08 | 2101–2400 | Глубокие ответы, поиск скрытого | Evidence completeness + quality |
| MP-09 | 2401–2700 | Суперконтекст, retrieval | No-loss отрицательных критериев |
| MP-10 | 2701–3000 | Планирование, Temporal/Goal | Сохранение после restart |
| MP-11 | 3001–3300 | Тело/медиа/голос | Проверенный источник и отклик |
| MP-12 | 3301–3600 | Обучение и дистилляция | Holdout качество и rollback |
| MP-13 | 3601–3900 | Исследования и студии | Реальные результаты и ссылки |
| MP-14 | 3901–4200 | Контракты, экономия ресурсов | Улучшение p95 и cost/quality |
| MP-15 | 4201–4500 | Границы, безопасность и тесты | Независимая приёмка |
| MP-16 | 4501–4524 | Crosswalk, архив и финальная сводка | 100% traceability без потерь |

**Предупреждение:** последовательное распределение ID — лишь форма покрытия; конкретные направления каждой задачи определяются её настоящими исходными ID и зависимостями, а не диапазоном номера.

### G8 — Режим 24/7 без бесконечной генерации токенов

Лёгкий CPU Supervisor периодически проверяет инциденты/очередь/таймеры, а GPU-модели включаются только при задаче. Инциденты сводятся по fingerprint и первопричине. Обычные блокеры (исчерпан retry, сбой сети, нехватка ресурса, CI) автоматически переходят в безопасные диагностические сценарии; защищённые STOP, owner, отсутствующие права, неизвестный эффект, S03 и COMBANK НЕ обходятся. Ночная оптимизация работает только над принятым опытом и проходит тот же CODE-контур.

## 3. Метрики и критерии итоговой приёмки

| Метрика | Доказательство | Статус до K1 readback |
|---|---|---|
| `AUTO_PHYSICAL` | 15 разных PID+boot ID, supervisor RUNNING, свежие heartbeat | UNKNOWN |
| `AUTO_OWNER_READY` | approved native owner+exact lease/stop/fence | UNKNOWN |
| `AUTO_PRODUCTIVE_15` | 15 реальных оригинальных TaskID с native start/effect доказательствами | UNKNOWN |
| `CORE_RESTART` | Все пять адресных Supervisor service restart+post health | UNKNOWN |
| `REAL_CHAT` | Модель вернула содержательный ответ после restart | UNKNOWN |
| `CODE_ACCEPTED` | Изменённый код, тесты, независимый эффект, КОМБАНК | UNKNOWN |
| `S03_CONTINUITY` | Проверенная память+replay после рестарта | UNKNOWN |
| `NO_FALSE_PASS` | Все HOLD/UNKNOWN не являются ACCEPTED | Требуется нативный экзамен |

Истинная квитанция: `task_id, task_revision, base_sha, worker_id, run_id, attempt_id, owner_epoch, stop_epoch, fence, effect_id, applied_sha, negative_tests, review_receipt, combank_receipt, observed_at` и отдельный `source_audit` с независимым readback. `OWNER_STARTED` и `COMBANK_ACCEPTED` — разные статусы.

## 4. Команды для служебной проверки на K1

```bash
# Не изменяет систему: живое состояние Supervisor
supervisorctl status | grep '^nox_auto15_exec_'

# Инструмент чтения без записи в очередь
python3 -I -B /workspace/nox/control_repo/deploy/nox_k1_megapatch_auto15_v13_3.py --status

# Нативные квитанции (только на доверенном сервере)
cat /workspace/nox/control_reports/NOX_AUTO15_MEGA_V13_3.json
cat /workspace/nox/control_reports/nox_auto15_native_fleet_v12_8.json

# Если запущено поллером: отчёт по активирующему слоту
cat /workspace/nox/control_reports/slot97656.txt
```

Запуск внутри K1 запланирован через `control/slot97656.cmd`: на сервере проверяются точные SHA исходников, затем выполняется `--selftest` и `--apply`. Нельзя считать слот доставленным по одному Git commit: надо получить K1 `control_reports/slot97656.txt`, SHA и время создания, а также нативный report. При HOLD нельзя включать обход через неограниченный shell или сбросить STOP.

## 5. Откуда взяты улучшения скорости

- [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md): `--parallel`, continuous batching, слотность, KV cache; нужно измерение на фактической модельной конфигурации K1.
- [Supervisor running](https://docs.supervisord.org/running.html): `restart <name>` адресно рестартует конкретный процесс; `restart all` не нужен и может оборвать живые работы.
- [NOX v12.11 autonomy fabric](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/blob/ops-activate/deploy/nox_v4/autonomy_fabric_v12_11.py): evidence wave gate, ограниченный recovery, общий model pool.

## 6. Честная граница релиза

Сохранённые в GitHub исходники и успешно завершённые локальные тесты **не удостоверяют** производство на K1. Если poller не получил команду или OwnerPort не подтверждён, статус — `K1_UNKNOWN` или `HOLD_OWNER`; никакой `15/15 production`, полного restart или COMBANK_PASS не декларируется. Не переименовывать старые 4 524 канонических ID. Не запускать повторно внешний эффект только из-за пропавшей квитанции.
