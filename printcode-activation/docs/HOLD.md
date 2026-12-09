# HOLD — что НЕ включено / не подтверждено

Весь пакет: reference-only, T0/HOLD_NATIVE_EVIDENCE. Не запускался на K1, не деплоится. Тесты tests/ — сборочная проверка в клоне (TL1), не нативное доказательство.

## Не включено из архива (HOLD)
- CAN-CODE-008..012, 021, 023, 024, 026 — исходники внутри ZIP: не распаковывались, нет SHA/ревью.
- CAN-CODE-016..018, 037 — многотомные/зашифрованные (нужны сборка частей + SHA).
- CAN-CODE-005/006/022 — справочные (печатные скрипты, серверные launch/teachers_warm), в runtime не берутся.
- CAN-CODE-025, 028..039 — бинарники/EXE, GitHub/GitLab ветки, Vercel, Notion — не перенесены.
- CAN-CODE-013 (K1 poller p03: nox_control_poll_source/v4_active, installer) — НЕ включён: poller исполняет control/slotN.cmd из удалённого git-репозитория (удалённое исполнение кода), установка — только владельцем после трёхстороннего diff по SHA (BLK-017). Точка стыка: nox.orch.boot / ACT-START, TODO(K1-native).
- CAN-CODE-001/002 (01_catalog, 03..06, 11..16 CLI) и CAN-CODE-004 (21_taskadmin_entry.patch, 22..26) — не вендорены (на Drive, не сверены SHA); интеграция по месту: PREFLIGHT/resource_probe/TaskAdmin-entry — HOLD до ревью и теста в клоне.
- CAN-CODE-003 nox3_owner.py — вендорен как справочный, адаптером НЕ используется (импортирует nox3_store, которого нет в выборке): HOLD_DEPENDENCY.
- CAN-CODE-007 (V25 print/runner K1, diagnostic/launch shell/cmd) — не включён (shell/cmd на K1 не запускать).

## Включено (вендорено дословно, SHA в nox/vendor_archive/SHA256SUMS.txt)
02_ledger.py, 06_journal.py, 06_next_task.py, 06_patch_gate.py, 06_ingest_native_queue.py, 06_relay_watchdog.py, nox3_gate.py, nox3_card.py (+ справочно nox3_owner.py).

## TODO нативных тестов на K1
Пороги resource_gate.STEP_REQ; схема TaskAdmin vs живой TaskAdmin; health-эндпоинты /chat,/council,/svod; AWAY_TTL; подписанные мандат/манифест ядра владельца; реальный model backend (ModelBackend); прогон sandbox (unshare -n); канарейка и rollback; WebAuthn-passkey для cool-off.

---
# Обновление 2026-12-09 (EXEC): что доведено и что остаётся честным TODO на K1

Доведено в клоне (TL1, фейковый/локальный бэкенд, тесты tests/test_k1_wiring.py): boot.main (preflight/readiness/ingest/taskadmin/loop/council/resume/status),
wiring (конфиг владельца, HttpBackend, K1Probe, Supervisorctl, слот-воркеры), PoolLoop (N<=15 потоков, ступени 1->3->6->10->15 под потолком STEP_CAP),
индекс паспорта + очередь, vibecode-путь в петле (forge -> тесты BUILD-B -> VERIFY -> sandbox), PROPOSED вместо DONE без нативной приёмки,
retention весов (ACT-MODEL-RETAIN), owner_tool/gate_report.

## TODO только на живом K1 / у владельца (не закрываются из клона)
- Реальные модели: заполнить state/nox_config.json (model_map, models[] с SHA-пинами, порт API); HttpBackend нативно не проверен -> readiness post --smoke.
- Пороги resource_gate.STEP_REQ и gb_per_slot — кандидаты, калибровать по nvidia-smi на K1.
- Имена supervisor-программ body/brain/web/bridge и порты health — из реальных юнитов K1 (в шаблоне <<OWNER:...>>).
- Подпись мандата и манифеста ядра — ключом владельца (owner_tool); ключ создаёт и хранит владелец.
- WebAuthn-passkey для cool-off: сейчас подтверждение = HMAC владельца (owner_tool confirm); passkey-привязка — отдельная работа с владельцем.
- sandbox_tester требует unshare -n на K1 (readiness: sandbox_net_isolation).
- state/pkg_allow.json (auto_resolver) — наполняет владелец.
- 4228 BUILD-задач строятся как ПРЕДЛОЖЕНИЯ (state/proposals); применение в репозиторий и main — только владелец (patch_gate dry-run, TL4).
- 785 CLARIFY (HOLD_UNKNOWN), 5 OWNER, 122 MODEL, 865 DEFER — не в очереди строителей.
- Все 15 слотов идут одним конвейером (forge/tests/verify); маршрутизация BUILD-C/D/E по направлениям (сервер/веб/студии) не включена.
- vibecode.mandate.charge(tokens) и ModelPort.charge_tokens считают токены оба: расход учитывается с запасом (консервативно).
- Журнал: verify_chain читает файл целиком каждый оборот; на очень большом журнале — оценить задержку на K1.
- Правило весов: удаление COLD включается только apply_retention=True + флаг владельца; на K1 не проверено (models_root, пути local_dir).

---
# Обновление 2026-12-09 (WAVE-2: сверка паспорта/канона, маршрутизация, закрытие блокеров канона в клоне)

## Что добавлено (клон, TL1-2, 102 тестов; НЕ нативное доказательство)
- Маршрутизация по направлениям (nox/orch/routing.py): server -> BUILD-C (builder-c), web -> BUILD-D, studios -> BUILD-E, иначе forge; карточка паспорта несёт direction; независимость автор/проверяющий/тесты проверяется для всех пар (wiring.INDEPENDENT_PAIRS).
- Канон сверен с индексом: tools/build_canon_map.py -> записи type=CAN (103) + 37 строк паспорта PROC-CAN-{CHAT,OWN,FORG} (были в паспорте, не в PER_ID.tsv). Диспозиции: COVERED/OWNER/CLARIFY/DEFER/XREF. Карта: nox/passport/canon_map.json; отчёт: docs/COVERAGE.tsv (носитель каждого ID), docs/SYNC.json (SHA паспорта/канона/индекса на момент сверки). tools/coverage_report.py rc=0 = у каждого ID есть носитель.
- Новые модули под блокеры канона: effects.py (BLK-009/043), heal/backup.py (BLK-029), heal/storage_guard.py (BLK-044), heal/clock_guard.py (BLK-057), orch/context_budget.py (BLK-045), orch/meters.py (BLK-059/060), memory/constraints.py (BLK-022), models/eval_guard.py (BLK-031), orch/reward_guard.py (BLK-032), models/source_label.py (BLK-042), roles/persona_pause.py (BLK-046).
- readiness: storage_reserve, state_backup_restore, canon_crosswalk. owner_tool: backup / verify-backup / clarify.

## Новые TODO только на K1 / у владельца
- Модули выше проверены только в клоне: пороги storage_guard (5 ГиБ / 5% inode), окно ClockGuard (5 с), NTP-источник (ntp_offset ждёт читателя), SLO FgLatency p95 (2 с), context_tokens моделей (в конфиге владельца) — калибровать/заполнить на K1. Модули пока НЕ подключены в петлю как обязательные шаги: storage_guard/clock_guard/context_budget/meters вызываются readiness/оператором; вшивание в каждый оборот — после замеров на K1 (иначе ложные остановки).
- builder-c/d/e обязательны в model_map (CORE_MODELS) и должны быть РАЗНЫМИ серверными моделями с verifier и builder-b; эвристика direction_of() (ключевые слова) — проверить на реальных задачах: web 93 / studios 115 / server 366 / general 3654 карточек BUILD.
- CAN-BLK OWNER (K1-нативно): 001 snapshot, 002 poller pre-ACK (poller не вендорен), 006/007 READY crosswalk, 013 GPU broker, 014 PR #2284, 017 SOURCE_LIVE_DRIFT, 027 manifest Drive, 039 TRAIN_OK, 041 24h soak, 049 census Drive, 051 архив 401. Полный список: docs/COVERAGE.tsv (disposition=OWNER/CLARIFY).
- Журнал: verify_chain по-прежнему читает файл целиком каждый оборот (nox/safety — RO-ядро, не менялось); оптимизация (инкрементальная проверка + периодическая полная) — только владельцем с повторной подписью манифеста ядра.
- 821 CLARIFY (HOLD_UNKNOWN: нет источника) и 53 OWNER — не в очереди строителей; сводка: owner_tool clarify.

---
# Обновление WAVE-3 (проходы 2-3: интеграция стражей, решения по CLARIFY, Step0, утренний отчёт) — 102 теста в клоне
- Стражи оборота (nox/orch/opguards.py) встроены в NoxLoop/слот-фабрику ПОД ФЛАГАМИ: без подписанного state/owner_opguards.json все выключены (ложных остановок нет); включение: `owner_tool opguards --storage PATH --clock --fg-slo S`. Включённый страж даёт HOLD/YIELD оборота, не обход. Метры backfill пишутся всегда (наблюдение). Пороги калибровать на K1 перед включением.
- Решения владельца по группам CLARIFY: `owner_tool decide SPACE BUILD|CLOSE|KEEP` (подписано; неподписанное игнорируется). BUILD -> задачи строителям с производной целью nox/spec/<space>/<id>.py (value 0.5); CLOSE -> ARCHIVED. Сводка вопросов: docs/OWNER_QUESTIONS.md (tools/owner_questions.py).
- Забытые связи: 56 записей CLARIFY переведены в COVERED (tools/build_clarify_map.py: шаги цикла CAN-LOOP, связи CAN-LINK, принципы, слои, роли, BLK-057/059/060 и т.д.) с носителем в пакете; HOLD_UNKNOWN в status_raw сохранён (нативно не подтверждено).
- Новое: nox/orch/step0.py (CAN-LOOP-002, неизменяемый sealed-пакет; sha в журнале), nox/orch/nightly.py (CAN-LOOP-014 утренний отчёт state/morning_report.json).
- Остаётся TODO K1/владелец: калибровка и включение стражей; ответы владельца по docs/OWNER_QUESTIONS.md (CLARIFY 765, OWNER 53); ночной планировщик вызова morning_report (cron/supervisor) — юнит владельца; nox/safety/* не менялся.

---
# Обновление 2026-12-09 (WAVE-4: осознанное самодописание по NOX_DECISIONS + IMP): что сделано в клоне и что остаётся честным TODO

Сделано в клоне (TL1, тесты tests/test_wave4_*.py; на K1 не запускалось): durable-чекпоинт/drain/идемпотентность/таймауты/Saga/атомарный claim_next,
bi-temporal память + мягкое забывание + markdown-vault + интерфейс гибридного поиска, self-consistency + панель судей (PoLL) + верификация судьи + анти-смещение,
test-first/diff-правки/структурные хуки/гейты ruff+pyright, иерархия изоляции, lethal-trifecta, taint, подписанный токен мандата, signed-heartbeat,
чекеры само-распространения/обхода оверсайта, OpenTelemetry-совместимые трассы с ID паспорта, сторожа правил/принципов/слоёв/ролей/связей канона, ночные проверки, forgotten (FORG).
Решения NOX_DECISIONS применены к индексу: 765 CLARIFY -> BUILD/ARCHIVED/KEEP/DEFER/COVERED (НЕ подпись владельца; owner_tool decide перекрывает), 357 IMP-записей в индексе.

## TODO только на K1 / у владельца (не закрываются из клона)
- Ядро защиты: добавлены файлы nox/safety/{isolation,trifecta,taint,mandate_token,heartbeat,checkers}.py и правка guard.py (флаг HEARTBEAT_REQUIRED) и staticcheck.py -> владелец ПЕРЕПОДПИСЫВАЕТ state/core_manifest.json (иначе manifest_verify = STOP). tools/* тоже в ядре.
- Реальные эмбеддинги/векторный индекс/реранкер (BGE-M3, bge-reranker, FastEmbed) и миграция embedding 1024/2560 (RULE-033): в клоне только интерфейс + BM25; режим помечается bm25_only/degraded.
- Реальные модели-судьи для PoLL (разные семейства) и золотой набор для calibrate: нужен backend K1; в клоне судьи — инъектируемые функции.
- Запуск ruff/pyright/ast-grep/tree-sitter: бинарей на K1 не проверено; запуск только через sandbox.run_isolated под refonly; установка — владелец.
- Изоляция gVisor/microVM: наличие runsc/KVM на K1 NOT_MEASURED; probe() читает, не запускает; Level выше NAMESPACE без рантайма = Hold.
- Токены мандата и heartbeat: выпуск/запись — только владелец (owner_tool/канал чата); канал записи heartbeat и токенов в owner_tool НЕ добавлен (tools/ в ядре) — TODO владельцу/ревью.
- OTLP/Langfuse-экспорт трасс, DCGM/node_exporter/Prometheus (OBS-004/005/012/013): после K1; в клоне JSONL-регистратор.
- Подпись матрицы HOT/WARM/COLD (BLK-018, ВО-42): в пакете только черновик с None-лимитами; активной считается подписанная владельцем.
- CAN-TASK: разбор «устаревших T0» -> CLOSE не выполнен поштучно (нет критерия устарелости в источнике): все 93 остаются BUILD в очереди; 22 веб-пункта = DEFER.
- Не построено (очередь BUILD в индексе): 150 IMP-пунктов СЕЙЧАС (ещё не реализованы), 105 CAN-RULE, 100 CAN-MECH, остальные CAN-TASK/NIGHT/ROLE/LAYER без носителя.
- KEEP до K1/TRAIN_OK/замеров: CAN-FGT (124), CAN-REQ (87), CAN-GAP (18), CAN-BLK (8), CODE (6), FORG-007 (удалённое исполнение control-слотов, BLK-017), BLK-040.

---
# WAVE-5 (2026-12-09): добивание очереди BUILD, усиление цикла, мутационная проверка
Реализовано в клоне (TL1): nox/rules/governance.py (GOV/RECALL/Genesis-правила как проверки), nox/rules/mechanisms.py (MECH: soft-delete+sha-манифест, holdout, semantic diff, content store, реестр блокеров с DAG, лестницы, дедуп по происхождению, факт/гипотеза, кэш с отзывом, карта неуспехов извлечения, метаморфные тесты, 2 независимых контраргумента, Brier, SOURCE/NATIVE, ToolRegistry), layers.logical_roles_check;
vibecode усилен (тесты как ТЗ: пустые/тавтологичные тесты блокируют, DIFF_TOO_LARGE, гейты ruff+pyright в предложении); сквозные тесты цикла tests/test_wave5_e2e.py.
Честный итог цикла на фейковом бэкенде: без нативного прогона тестов TL0 -> задача возвращается в очередь с cooldown, предложение лежит файлом; с фейковым tester=True (НЕ нативным) максимум PROPOSED (TL3); DONE невозможен без native_receipt владельца.
## Остаётся в очереди BUILD / TODO
- Нужны K1/владелец/внешняя система (в очереди с явным носителем-целью nox/spec/...): Windows E2E-правила (GOV-108/109/110 — только структура e07_ten_of_ten), GitHub/Vercel-разделение (GOV-086), UI-кнопки (проверка структуры есть, факт в UI — веб), RECALL-ядра C01-C08/111 критериев/1000 профилей (нужен источник данных), SuperCode ABI/веб/студии/COG-слои (LAYER-005/013/016/017), ночные NIGHT-03/05..10 (K1/веб), ROLE-028/029 (нет перечня Release 1), реальные эмбеддинги/судьи/ruff/pyright на K1.
- Реестры GOV_CARRIERS/MECH_CARRIERS проверяют СТРУКТУРУ записей и решения; живое исполнение правил на хосте — HOLD_NATIVE_EVIDENCE.

---
# WAVE-6 (2026-12-09): ревизия + доделка (v0.5.0)
Добавлено в клоне (TL1): nox/vibe/miniagent.py (IMP-VIBE-002, ограниченный агентный цикл: белый список команд, runner только инъекцией, STOP на каждом шаге, «DONE» без зелёного прогона = HOLD_NATIVE_EVIDENCE), nox/orch/scheduling.py (ORCH-022/024/026/028/029/031/035/045/046), nox/council/protocol.py (CONS-011/013/014/031/033/035/037), nox/memory/policy.py (MEM-021/024/026/029/030/031/049), nox/safety/proofs.py (SAFE-024/025/049, VIBE-026, OBS-017/019/022/024/035/039).
Тесты: +ветки отказа для retention (HOLD_NO_SOURCE/OVERLAPS/UNSAFE, apply только с флагом владельца + guard + перепроверка источника), staticcheck, hold_unknown, resource_gate, mandate, cascade/bringup-rollback, meta, роли 001/013/029. Мутационный прогон расширен (STOP, guard, mandate, hold_unknown, refonly, retention и все новые модули); выжившие убиты тестами.
## Честные ограничения WAVE-6 (HOLD, не PASS)
- MEM-028 (подписанные записи памяти): в клоне только hash-цепочка (RecordChain, tamper-evident); подпись ключом владельца — вне рантайма (рантайм подписывать не должен) -> остаётся BUILD/OWNER.
- OBS-027 (backfill): детерминированный id CloudEvent есть, сам backfill по Parquet/DuckDB (MEM-040/041) — после K1/данных.
- miniagent/cascade bringup/supervisor/sandbox: нативный прогон (реальный runner/unshare/службы) — только на K1 по флагу EXEC_ENABLED_BY_OWNER; здесь проверены гейты и логика на фейках.
- Модули boot/wiring/readiness/server/backend_http (живой K1/HTTP): покрытие клоном 56–77%, оценка потолком TL2 до нативных доказательств (HOLD_NATIVE_EVIDENCE).
- Остаток IMP «СЕЙЧАС» в BUILD (116): модельные/внешние (BGE-M3, reranker, sqlite-vec, XGrammar, GPUStack, DCGM, LongMemEval/LoCoMo/SWE-bench — нужны веса/данные/K1), решения владельца (CONS-004/021, SAFE-044/045/046 — рамки governance), инструменты вне клона (semgrep/gitleaks/pip-audit/uv/import-linter/vulture, MCP allowlist). Носитель/цель каждого в docs/IMP_INDEX.jsonl (crosswalk).

## WAVE-6b (2026-12-09): осознанный разум, Шаг 0, преемпция диалог<->рой, процедура обновления
Реализовано (TL1): orch/step0cascade.py (Шаг 0: PARSE->AUGMENT->CLARIFY->[DEEPEN]->PLAN, >=3 прохода, доказательство-цепочка, loop требует его до сборки), orch/answer_cascade.py (внутренний каскад ответа: RECALL 3 ядра + суперконтекст -> THINK -> CRITIQUE -> [REFINE] -> FUSE, depth/reasoning/quality), models/residency.py (3 советника: ДИАЛОГ HOT <-> САМОДОПИСАНИЕ WARM на диск, простой 60 с, гистерезис 30 с, возврат без задержки), orch/awareness.py (постоянная осознанность, run_forever под флагом владельца), orch/update_procedure.py + docs/UPDATE_PROCEDURE.md (A STOP, B удаление по retention, C загрузка, D bringup + verify_complete). retention: pinned и PROTECTED_NO_PURGE (паспорт R-03) не удаляются; evict_plan не трогает pinned.
HOLD / за владельцем / Диском: (1) имена 3 советников и подпись матрицы HOT/WARM/COLD (BLK-018, RULE-410); (2) return_deadline_s — замер K1, до него answer_ready() честно False в RETURNING; (3) расхождение канона: CAN-LOOP-015 трактует «3 ядра» как LONG/WORKING/TASK (единая S03), а «3 советника» — решение владельца; канон G4 «2 советника+1 судья» и Genesis «одна active модель» (HOLD) — свериться с Диском; (4) единая S03 с тремя представлениями (MECH-121) и context holder 1M (MECH-027) в клоне — три отдельных хранилища, не 1M; (5) STEP0_BRANCHES (ROL-004) — альтернативные ветки плана не реализованы; (6) нативные замеры: латентность возврата, VRAM-ёмкость пула (канон 03.12: body + 2–3 советника + генераторы), реальный bringup.
