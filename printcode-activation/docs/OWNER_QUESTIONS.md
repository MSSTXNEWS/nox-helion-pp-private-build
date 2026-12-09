# Вопросы владельцу (генерируется tools/owner_questions.py; не править руками)

CLARIFY: 765 в 17 группах · OWNER: 53. Ответ на группу CLARIFY: `owner_tool decide <SPACE> BUILD|CLOSE|KEEP` (подписывается ключом владельца).

## A. Решения по группам CLARIFY (HOLD_UNKNOWN: нет источника исполнения)

### CAN-RULE — 139 шт.
Вопрос: Эти 'правила' канона без источника исполнения: считать ли их требованиями к коду (BUILD) или справочными (CLOSE)? Эффект: BUILD: строители пишут проверки/модули под каждое правило; CLOSE: убираются из вопросов.
Примеры: MECH-CAN-RULE-005 Нет synthetic READY; MECH-CAN-RULE-006 Единая очередь, один scheduler; MECH-CAN-RULE-007 Пороги нагрузки

### CAN-FGT — 124 шт.
Вопрос: Ускорения обучения (fused CE, склейка примеров и т.п.): это работа обучения на K1 — разрешить как BUILD (код в песочнице, без запуска обучения) или отложить до TRAIN_OK (KEEP)? Эффект: обучение сам запускает только владелец (TRAIN_OK).
Примеры: PROC-CAN-FGT-001 Ускорить путь до готовой модели **в 2 раза**; PROC-CAN-FGT-002 Склейка примеров без пустых токенов (главный приро; PROC-CAN-FGT-003 Объединённое вычисление функции потерь / fused CE

### CAN-TASK — 120 шт.
Вопрос: Задачи ночных/процессных циклов с отметками T0: актуальны ли? (BUILD = в очередь, CLOSE = устарели) Эффект: освобождает очередь от заведомо старых пунктов.
Примеры: PROC-CAN-TASK-128 Рабочая очередь с атомарным захватом задач и восст; PROC-CAN-TASK-129 night-03 illustrate\_selfcheck; PROC-CAN-TASK-141 Самоулучшение под контролем: агент -> PR -> CI -> 

### CAN-MECH — 109 шт.
Вопрос: Механики 'как кнопки' без носителя: строить как модули (BUILD) или оставить как описание (KEEP)? Эффект: BUILD даёт модули под каждый пункт.
Примеры: MECH-CAN-MECH-004 Checkpoint/resume того же TaskID; MECH-CAN-MECH-005 Hybrid retrieval с ACL revoke; MECH-CAN-MECH-007 No-loss compaction

### CAN-REQ — 87 шт.
Вопрос: Требования по ускорению ядер/обучения (Unsloth, fla и т.п.): подключать только после замера прироста на K1 — оставить KEEP или BUILD под флагом? Эффект: решение по зависимостям — только владелец.
Примеры: PROC-CAN-REQ-001 Unsloth training kernels подключить к тренеру и ос; PROC-CAN-REQ-002 cut-cross-entropy / fused loss; PROC-CAN-REQ-003 fla и causal-conv1d (быстрые ядра внимания/свёртки

### CAN-PROM — 62 шт.
Вопрос: Обещания с датами 11.11 и ранее: закрыть как устаревшие (CLOSE) или возобновить (BUILD)? Эффект: почти наверняка CLOSE.
Примеры: PROC-CAN-PROM-01 Финальный merge + GGUF Q4/Q5 + гейт + SHA на Диск ; PROC-CAN-PROM-02 Результаты дистилляции до 07:45; в BUILDER дистилл; PROC-CAN-PROM-03 Сдвинутый дедлайн 11.11 05:23: финал GGUF 11:30, д

### CAN-GAP — 20 шт.
Вопрос: Пробелы реестра (GAP-25/26/27...): GAP-25/26 закрыты приборами meters.py; остальные — K1/владелец. CLOSE для закрытых? Эффект: уменьшает список.
Примеры: MECH-CAN-GAP-25 [GAP-25] нет инструмента TRUE auto-backfill 90%; MECH-CAN-GAP-26 [GAP-26] возможная регрессия foreground latency; MECH-CAN-GAP-27 [GAP-27] неизвестно соответствие 11 channel/18 SVC

### CAN-CHAT — 20 шт.
Вопрос: Требования чата (веб/UI — документ 3): оставить в документе 3 (KEEP) или принять в контур (BUILD)? Эффект: чат на 1 слоте вместо 6 меняется только по слову владельца.
Примеры: PROC-CAN-CHAT-001 Присяжный переводчик: 3 колонки (оригинал / дослов; PROC-CAN-CHAT-002 Ответ как статья: веб-поиск + свежие новости + глу; PROC-CAN-CHAT-003 Режимы: быстрый / обдуманно (deep) / Консилиум

### CAN-LAYER — 15 шт.
Вопрос: Слои канона без носителя: строить как спецификации (BUILD) или KEEP?
Примеры: MECH-CAN-LAYER-001 Слой хоста/источника (K1 snapshot); MECH-CAN-LAYER-002 Слой управления (OwnerPort, TaskAdmin, poller); MECH-CAN-LAYER-003 Слой ресурсов (GPU broker, cgroup, PSI)

### CAN-PRIN — 14 шт.
Вопрос: Принципы канона без исполнительного носителя: достаточно ли их как правил (CLOSE) или нужны проверки (BUILD)?
Примеры: MECH-CAN-PRIN-001 Один экземпляр системы; MECH-CAN-PRIN-003 Различать конструкцию, исполнение и журнал приёмки; MECH-CAN-PRIN-005 Исполнение только через ToolGrant под оригинальным

### CAN-ROLE — 11 шт.
Вопрос: Роли G0..G5, Genesis Lab и др. без носителя: строить (BUILD) или KEEP до K1?
Примеры: ROLE-CAN-ROLE-009 G0 Независимые наблюдатели A/B/C; ROLE-CAN-ROLE-010 G1 Poller+каналы+queue-watch; ROLE-CAN-ROLE-011 G2 Metacognition + self-governance C05

### CAN-NIGHT — 11 шт.
Вопрос: Ночные проверки (консилиум, illustrate, кэш, стриминг): строить (BUILD)?
Примеры: PROC-CAN-NIGHT-01 Надёжность консилиума; PROC-CAN-NIGHT-02 Инварианты каскада; PROC-CAN-NIGHT-03 Самопроверка illustrate (mermaid/ECharts + Wikiped

### CAN-LINK — 9 шт.
Вопрос: Связи слоёв, не покрытые кодом (восприятие, S03<->Ledger и т.д.): строить (BUILD) или после K1 (KEEP)?
Примеры: PROC-CAN-LINK-01 Восприятие (C04) -> приём задачи; PROC-CAN-LINK-02 Приём -> Step0 -> OwnerPort/очередь (C06); PROC-CAN-LINK-06 COMBANK -> S03 -> Genesis Ledger

### CAN-BLK — 8 шт.
Вопрос: Блокеры K1 без кода (AUTH_BUS, REBOOT_PERSIST, ToolEffect и др.): нативно на K1 — KEEP?
Примеры: MECH-CAN-BLK-050 [K1-BLK-07] CASCADE_PORT_BACKOFF: конфликт порта к; MECH-CAN-BLK-052 [K1-BLK-16] TOOLEFFECT_FULL: нет полного ToolEffec; MECH-CAN-BLK-053 AUTH_BUS: аутентифицированная шина (trusted peer, 

### CAN-FORG — 8 шт.
Вопрос: Забытые пункты из удаляемых документов: нужны ли (BUILD) или CLOSE?
Примеры: PROC-CAN-FORG-001 GET /v7/advisors/status: живой монитор советников ; PROC-CAN-FORG-002 NOX_USE_MODELSCOPE=1: ModelScope в цикле загрузки ; PROC-CAN-FORG-003 Реестр state/cpu_roles.json и резидентные CPU-служ

### CODE — 6 шт.
Вопрос: Принять группу в работу (BUILD), закрыть (CLOSE) или оставить (KEEP)?
Примеры: CAN-CODE-014 GitHub ops-activate lineage (3 файла): control_pol; CAN-CODE-019 V295 server/voice/firstboot/apply/diagnostic/accep; CAN-CODE-020 V27 build/verify + v13.3 source snapshot: 03_build

### BLK — 2 шт.
Вопрос: Принять группу в работу (BUILD), закрыть (CLOSE) или оставить (KEEP)?
Примеры: CAN-BLK-018 TIER_POLICY_DRIFT: Утвердить HOT/WARM/COLD матрицу; CAN-BLK-040 CAUSAL_BENCH: Same-budget self-state ablations на 

## B. Только владелец (OWNER)
- CAN/BLK (12): CAN-BLK-001 — K1_SNAPSHOT: Свежие boot_id/start_ticks, исходный K1 host, точный SHA ; CAN-BLK-002 — POLLER_PREACK: ACK только после эффекта; восстановление crash-window; ; CAN-BLK-006 — READY_CROSSWALK: Сопоставить source ID/revision с нативной очередью; н; CAN-BLK-007 — HANDLER_UNPROVEN: Подтвердить настоящий READY TaskPacket и независимо ; CAN-BLK-013 — GPU_OWNER_COLLISION: Один GPU broker, occupancy и доказательство preem; CAN-BLK-014 — AUTO_FAIRNESS: Исправить fairness PR \#2284 и согласовать все SHA pins; CAN-BLK-017 — SOURCE_LIVE_DRIFT: Сверить SHA установленного дерева с источниками; тр; CAN-BLK-027 — DATA_PROVENANCE: До удаления зафиксировать manifest Drive/native asset; CAN-BLK-039 — DISTILL_TRAINER: Teacher-off cold-start и сохранение unseen abilities.; CAN-BLK-041 — SUPERVISOR_24H: 24h accepted progress, crash recovery и отсутствие дуб; CAN-BLK-049 — ALL_SOURCES_CENSUS: Индексировать Drive файлы/tabs/assets/references п; CAN-BLK-051 — ARCHIVE_401: 401-частный архив 42 011 313 884 байт не восстановлен [P1
- CAN/CODE (27): CAN-CODE-001 — V1: шесть Python CLI 01-06 (catalog/ledger/owner/receipt/capacity/rele; CAN-CODE-002 — V2: шесть offline CLI collectors/snapshot validators 11-16: Offline co; CAN-CODE-004 — V4: patch 21_taskadmin_entry.patch + observer/integration scripts 22-2; CAN-CODE-007 — V25: print/runner K1, тест, diagnostic/launch/accelerate, slot cmd: NO; CAN-CODE-008 — V27 unified program + real patches (zip): Программа и реальные патчи V; CAN-CODE-009 — V28 baseline memory source (zip): Baseline source V28 (stage 00/01, me; CAN-CODE-010 — V28 future cognition patch/tests (zip): 140 WOW program, патч и тесты; CAN-CODE-011 — V28 Genesis Future WOW150 (zip): Source/program Genesis V28 WOW150 + в; CAN-CODE-012 — V29 onepass MAX (zip): V29 onepass source archive (real code native + ; CAN-CODE-013 — K1 candidate poller + test + installer: Кандидатный poller v4 (active-; CAN-CODE-016 — ALL_TASKS_PARETO split (5 частей + join + manifest): Пакет всех задач ; CAN-CODE-017 — NOX_ONE_FINAL source (9 частей + join): Исходный архив в 9 бинарных ча; CAN-CODE-018 — V29 WEB WOW (5 частей + README/MANIFEST/JOIN): Веб-архив V29 WOW, spli; CAN-CODE-021 — local-first patch ZIPs 1/2: 03_NOX_local_first_patch_1/2.zip; CAN-CODE-023 — Express source/build archives + Setup.iss: 90_NOX_HELION_EXPRESS_SOURC; CAN-CODE-024 — Patch A / Patch B sealed / R8 WIN64 / WOW_CANON / wine-cross: Пакеты п; CAN-CODE-025 — Исторические EXE/Setup (Express v2/v3, WOW): 90_NOX_HELION_EXPRESS.exe; CAN-CODE-026 — V32-V47, V132 и ONEPASS V2/V3 исходники: V32 trainer, V33 complete S03; CAN-CODE-028 — GitHub release: prerelease smoke asset NOX_HELION_WOW.exe: MSSTXNEWS/n; CAN-CODE-029 — GitHub release1-windows: нет опубликованного release; README: RELEASE ; CAN-CODE-030 — GitLab s-grouptwet/nox-helion-pp-private-build: Windows source ZIP (3 ; CAN-CODE-031 — GitLab: main e3012a21… pre-pre build input, 471 ветка, пайплайны: нет ; CAN-CODE-032 — GitHub: ещё 2 545 экспериментальных/agent/task веток: в nox-helion-pp-; CAN-CODE-033 — GitHub: прочие репозитории: 6 доступных: 1 пустой; nox и nox-helion-re; CAN-CODE-034 — Живой исходник Supervisor poller (K1): действующий runtime-исходник вн; CAN-CODE-035 — Vercel: 5 NOX-проектов: production-control (READY, live=false), r60-on; CAN-CODE-037 — V32-V70 legacy многотомники, V29 WEB WOW UI 01-40, V61/V70 ciphertext,
- PROC/CAN-OWN (9): PROC-CAN-OWN-001 — Подпись политики червей NOX-NATIVE-WORMS-POLICY-v1; PROC-CAN-OWN-002 — Бесплатный аккаунт Hugging Face и акцепт лицензии FLUX.1-dev / uncenso; PROC-CAN-OWN-003 — Облачные API-ключи (OpenRouter, Groq, AI Studio, Cerebras, HF и т.п.) ; PROC-CAN-OWN-004 — SSH нового сервера вместо прежнего; аренду заказывает только владелец;; PROC-CAN-OWN-005 — Установка новой модели в Ollama как `nox` только после проверки качест; PROC-CAN-OWN-006 — Прямое копирование A40 -> ПК по уже стоящему SSH (без слова владельца ; PROC-CAN-OWN-007 — Что делать со старым деревом A40 / уборка после сверки SHA; PROC-CAN-OWN-008 — Выключение ПК только после финала и успешного чата; PROC-CAN-OWN-009 — ЗАКРЫТО (не долг, не удалять): склад C:\NOX_STORE и склейка nox-latest
- PROC/DRV (3): PROC-DRV-04 — Спецификация чата: 20 непостроенных требований (присяжный переводчик 3; PROC-DRV-09 — Дистилляция: BUILDER обучается на смеси учителей; фильтр Guard→Skywork; PROC-DRV-15 — Решения, ждущие ТОЛЬКО владельца (8): подпись NOX-NATIVE-WORMS-POLICY-
- SVC/DRV (2): SVC-DRV-06 — Чат на 1 слоте вместо 6 (менять только по слову владельца); SVC-DRV-09 — Ollama-модель `nox` (установка) и облачные API-ключи (роутер)
