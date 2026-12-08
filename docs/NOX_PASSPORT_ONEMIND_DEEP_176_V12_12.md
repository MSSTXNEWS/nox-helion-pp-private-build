# NOX HELION — Passport v12.12 OneMind Deep 176

Revision 2026-12-08. SOURCE ONLY / native K1 not attested. Machine-readable canonical file: deploy/nox_passport_integrated_v12_12.json.
Master passport on Google Drive: https://docs.google.com/document/d/1mPvQXfNp7Wvq8orXH8HD4hcpWLZZ62LKiUfdIdX6ByI/edit
MegaCanon: https://docs.google.com/document/d/1X5JnXssGZxFscYlewDsbVYYZoCZwnjUYvEBzWhy5_W0/edit
Primary user-supplied chat: https://chatgpt.com/share/6b176026-da54-83ed-936f-bd878f09c0a4

Identity: preserve 4524 original TaskIDs, 74 namespaces, 91 canonical models (39 HOT, 17 WARM, 35 COLD), 18 SVC, 15 native AUTO, 30 roles, 555 proposed research mechanisms. 176 new NX26-UP improvement identifiers are NOT original TaskIDs or installed handlers.

Delivery: control/slot97682.cmd via existing K1 poller; stages a sha-pinned candidate at state/nox_passports/candidate_v12_12.json; native report control_reports/NOX_PASSPORT_V12_12_DELIVERY.json. Does not restart guardian, change TaskAdmin/OwnerPort, download/delete weights or claim 15 PID. Supervisor cutover requires separate approved release and native reconciliation.

Four acceptance gates: L1 15 distinct source-matched PIDs and heartbeats; L2 original TaskID effect + independent JUDGE + COMBANK_ACCEPTED + S03; L3 1→3→6→10→15 accepted tasks without chat latency regression; L4 24h soak, provider reboot, K1+PC encrypted unique-state restore, negative tests. The catalog+CI alone is L0.

## Critical executable K1 map (native effect still UNKNOWN)
K1-01 | P0 | Безопасная доставка команд Poller | depends_on=none | source=deploy/nox_control_poll.py | native acceptance=Native v4 poller, no reset, ACK after effect, cursor migration | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-02 | P0 | Согласовать неизвестные старые операции | depends_on=K1-01 | source=state/*intent.json | native acceptance=Unknown effect reconciled by native readback before replay | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-03 | P0 | Поднять G0-G2 10 служб | depends_on=K1-01 | source=deploy/nox_k1_native_boot_v12.py | native acceptance=10 pinned service PID/boot_id/supervisor | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-04 | P0 | Подтвердить один OwnerPort и STOP epoch | depends_on=K1-03 | source=ops/nox_native_owner_port_v12.py | native acceptance=Trusted owner snapshot with CAS lease fence | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-05 | P0 | Старт 15 физических AUTO | depends_on=K1-03 | source=deploy/nox_v136_auto15_native_24x7.py | native acceptance=15 distinct PID + heartbeat exact configs | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-06 | P0 | G3/G4 Cascade кодер судьи | depends_on=K1-04,K1-05 | source=nox_native_full_boot_guard_v1.py | native acceptance=Owner-approved stopped-only start, no second GPU owner | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-07 | P0 | Наблюдатель Passport Guardian 24/7 | depends_on=K1-03 | source=deploy/nox_passport_guardian_v5.py | native acceptance=Supervisor running + cycle receipts, no duplicate | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-08 | P0 | Исходный READY TaskPacket и ToolGrant | depends_on=K1-04,K1-05 | source=state/tasks/UNIFIED_TASKS.json | native acceptance=One native claimed original TaskID exact revision | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-09 | P0 | Первый реальный эффект COMBANK/S03 | depends_on=K1-06,K1-08 | source=ops/nox_native_owner_port_v12.py | native acceptance=Effect SHA + independent reviewer + authoritative COMBANK + S03 | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-10 | P0 | Продуктивный ramp 1→3→6→10→15 | depends_on=K1-09 | source=deploy/nox_v136_auto15_native_24x7.py | native acceptance=Distinct accepted TaskIDs matched compute and chat p95 | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-11 | P1 | Подключить 30 ролей к маршрутам | depends_on=K1-09 | source=nox_role30_router_v2.py | native acceptance=Real role ToolPort/model handler E2E | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-12 | P1 | Vibe Coding и волновой консилиум | depends_on=K1-06,K1-09 | source=deploy/nox_v4/worktrees.py | native acceptance=Reproducible sandbox patch+judge+release readback | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-13 | P1 | MicroMind и семантическая суперпамять | depends_on=K1-05,K1-09 | source=deploy/nox_micromind_optional_v1.json | native acceptance=A/B actual RU/ES retrieval + RAM and p95 | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-14 | P1 | Дистилляция студентов | depends_on=K1-09,K1-13 | source=deploy/nox_supercode_autonomy_v5.json | native acceptance=Approved data + frozen holdout + model candidate canary | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-15 | P1 | Самодописание и MutationGarden | depends_on=K1-12 | source=deploy/nox_supercode_engine_v5.py | native acceptance=Isolated patch benchmark + independent judge + rollback | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-16 | P1 | HOT/WARM/COLD автожизненный цикл | depends_on=K1-05 | source=deploy/nox_v138_cold_weight_lifecycle.py | native acceptance=SHA/FD checked bytes reclaimed, 12GiB floor | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-17 | P1 | Зашифрованные копии уникального состояния | depends_on=K1-09 | source=deploy/nox_v138_unique_backup_pc_disk.py | native acceptance=K1+PC encrypted SHA and sandbox restore | status=UNKNOWN_NO_FRESH_K1_RECEIPT
K1-18 | P2 | 24h soak, reboot, самовосстановление | depends_on=K1-10,K1-17 | source=deploy/nox_v137_global_readback.py | native acceptance=Fresh provider boot/PIDs + no duplicate ToolEffect + 24h trace | status=UNKNOWN_NO_FRESH_K1_RECEIPT

## 22 blocks × 8 improvements each (176 unique source-only IDs)

### B01 | Доставка команд K1 и Poller | P0 | owner=SVC-004
Goal: Exactly-once effects through one trusted inbound channel | Existing code: deploy/nox_control_poll.py, control/slot97681.cmd
NX26-UP-B01-01 | P0 | Отказ от reset --hard | Действие: Вынести рабочий checkout из разрушающей синхронизации, использовать pinned git tree и сохранённый dirty-state | НАТИВНАЯ ПРИЁМКА: Ни один оригинальный файл K1 не изменён при fetch | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B01-02 | P0 | Cursor после эффекта | Действие: Разделить RECEIVED/STARTED/POSSIBLE_EFFECT/ACKED в fsync журнале | НАТИВНАЯ ПРИЁМКА: Crash между этапами не вызывает повторный эффект | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B01-03 | P0 | Согласование старых intent | Действие: Сканировать v13.8/v2/v3/v4/v5 перед новой командой | НАТИВНАЯ ПРИЁМКА: UNKNOWN получает HOLD, подтверждённый FINAL пропускается | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B01-04 | P0 | Root approval manifest | Действие: Проверять разрешённые slot SHA256, scope, branch HEAD и срок одобрения | НАТИВНАЯ ПРИЁМКА: Незапинованный слот отклонён | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B01-05 | P0 | Единый poller.lock | Действие: Использовать существующий lock/Supervisor; второй poller запрещён | НАТИВНАЯ ПРИЁМКА: Две параллельные команды не захватывают канал | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B01-06 | P0 | Доставка с readback | Действие: Отдельная native-квитанция HEAD/PID/boot_id/хэш отчёта в приватный GitLab | НАТИВНАЯ ПРИЁМКА: Публикация source CI не считается K1 ACK | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B01-07 | P0 | Отмена и SIGTERM | Действие: TERM→killpg и STOP без разрешения новых эффектов после отзыва | НАТИВНАЯ ПРИЁМКА: Таймаут дочернего процесса не оставляет orphan | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B01-08 | P0 | Безопасное переключение | Действие: Выводить v2 из Supervisor лишь после миграции курсора и root-approved v4 | НАТИВНАЯ ПРИЁМКА: Один active service, отсутствие потерь команд | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B02 | TaskAdmin, OwnerPort и исходные TaskID | P0 | owner=ROL-002/OwnerPort
Goal: One writer authority with exact original task identity | Existing code: ops/nox_native_owner_port_v12.py, state/nox_owner_auto15_binding.json
NX26-UP-B02-01 | P0 | Канонический TaskID | Действие: Свести 4524 паспортных ID с UNIFIED по alias+revision+source_sha без замены referent | НАТИВНАЯ ПРИЁМКА: Два алиаса ссылаются только на один оригинал | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B02-02 | P0 | READY admission | Действие: Атомарный select_ready_task_exact с проверкой handler+source digest | НАТИВНАЯ ПРИЁМКА: Никаких synthetic TaskID/слепого принятия | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B02-03 | P0 | CAS + epoch | Действие: Claim сравнивает revision, lease, stop_epoch, owner_epoch и fence | НАТИВНАЯ ПРИЁМКА: Одна задача не получает два действующих владельца | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B02-04 | P0 | Lease lifetime | Действие: Перезапуск разрешает истёкший lease лишь после reconcile предыдущего ToolEffect | НАТИВНАЯ ПРИЁМКА: Нет повторной внешней операции | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B02-05 | P0 | ToolGrant capabilities | Действие: Привязать цель, ресурс, каталог и допустимые side effects к scoped capability | НАТИВНАЯ ПРИЁМКА: Unauthorized tool-call отклонён | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B02-06 | P0 | Единый GPU permit | Действие: Связать существующие gpu_lease/gpu0.0.lock с одним авторитетом | НАТИВНАЯ ПРИЁМКА: Никакой double GPU admission | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B02-07 | P0 | Read-only owner snapshot | Действие: Проверять native_attested, queue_revision, stop_healthy, s03_healthy, combank_healthy | НАТИВНАЯ ПРИЁМКА: Heartbeat без здоровья зависимостей не PASS | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B02-08 | P0 | COMBANK finalization | Действие: Единственный writer принимает task_id/revision/run_id/fence/effect_sha/reviewer_id | НАТИВНАЯ ПРИЁМКА: Повторный finalize того же attempt — идемпотентен | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B03 | K1 G0–G5 и физические AUTO15 | P0 | owner=SVC-001…018/AUTO-01…15
Goal: 15 physical gated workers without 15 copies of the model | Existing code: deploy/nox_k1_native_boot_v12.py, deploy/nox_v136_auto15_native_24x7.py, deploy/nox_auto15_native_megafleet_v12_8.py
NX26-UP-B03-01 | P0 | G0–G2 foundation | Действие: Поднимать 10 существующих служб только если STOPPED/EXITED с exact SHA | НАТИВНАЯ ПРИЁМКА: Live supervisor PID и корректный boot_id | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B03-02 | P0 | 15 точных конфигураций | Действие: Supervisor auto15_exec_01…15 + monitor из одной pinned v12.8 fleet | НАТИВНАЯ ПРИЁМКА: 15 конфигураций совпали byte-for-byte | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B03-03 | P0 | Отдельный PID/heartbeat | Действие: У каждого worker свой lock, /proc cmdline и heartbeat <=70 c | НАТИВНАЯ ПРИЁМКА: 15 уникальных живых PID, не 15 задач | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B03-04 | P0 | Рабочее разделение | Действие: Роли CODE4/DESIGN3/UI4/WEB4 динамические, без новых процессов | НАТИВНАЯ ПРИЁМКА: Маршрут меняется по TaskID capability | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B03-05 | P0 | Уступчивость чату | Действие: Yield/resume по chat_state без потери original attempt/checkpoint | НАТИВНАЯ ПРИЁМКА: p95 TTFT не превышает release budget | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B03-06 | P0 | RAM+SSD gate | Действие: Не требовать HOT/WARM56 для 15 PID; проверять доступные 1.5GiB RAM/5GiB disk отдельно от download 12GiB | НАТИВНАЯ ПРИЁМКА: 15 PID способны стартовать без model fetch | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B03-07 | P0 | Наращивание 1→3→6→10→15 | Действие: Проверять только реальную полезную нагрузку с GPU admission | НАТИВНАЯ ПРИЁМКА: Все принятые TaskID различны | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B03-08 | P0 | Watchdog без перезапуска RUNNING | Действие: Recover останавливающихся процессов через один supervisor owner | НАТИВНАЯ ПРИЁМКА: Нет duplicated PIDs и FATAL loops | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B04 | 91 модель, HOT/WARM/COLD, производительность | P0 | owner=SVC-011/ROL-028
Goal: Just-in-time model residency and verified disk hygiene | Existing code: deploy/model_map.json, deploy/nox_v138_weight_tiers.json, deploy/load_all_models.py, deploy/nox_v138_cold_weight_lifecycle.py
NX26-UP-B04-01 | P0 | Стабильный MOD-ID | Действие: Сохранять MOD-001…091 с canonical path/repo/tier | НАТИВНАЯ ПРИЁМКА: Каждый ID указывает на ровно одну модель | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B04-02 | P0 | HOT по активности | Действие: Держать только малые актуально используемые веса в RAM, main body по существующему backend | НАТИВНАЯ ПРИЁМКА: Нет обязательной RAM загрузки всех HOT39 | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B04-03 | P0 | WARM lazy-load | Действие: SSD weight по TaskID/ModelRouter, unloading по LRU | НАТИВНАЯ ПРИЁМКА: Повторная задача поднимает модель без дубликата | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B04-04 | P0 | COLD удаление без копий | Действие: v13.8 SHA/open-FD/config/lease проверки, никаких удалений работающих путей | НАТИВНАЯ ПРИЁМКА: Квитанции byte-reclaimed и invalid-path HOLD | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B04-05 | P0 | Источник весов | Действие: Pin commit revision и независимые HF LFS sha256, не зеркало само на себя | НАТИВНАЯ ПРИЁМКА: Hash mismatch не считается скачиванием | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B04-06 | P0 | Диск-резерв | Действие: Минимум 12GiB свободно для модельных операций + требуемый размер файла | НАТИВНАЯ ПРИЁМКА: Ни один download не исчерпывает SSD | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B04-07 | P0 | Одна загрузка за цикл | Действие: Очередь background downloads shared with MicroMind, no parallel heavy files | НАТИВНАЯ ПРИЁМКА: Одновременно <=1 mutating downloader | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B04-08 | P0 | KV и speculative A/B | Действие: Измерить prefix/KV cache hit, token acceptance у совместимого драфтера | НАТИВНАЯ ПРИЁМКА: При ухудшении TTFT/VRAM feature выключается | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B05 | MicroMind — функциональные микро-модели | P1 | owner=ROL-028/NX26-ROLE
Goal: Useful small specialists, not an always-loaded model zoo | Existing code: deploy/nox_micromind_optional_v1.json, deploy/model_pins.json
NX26-UP-B05-01 | P1 | 26 исследований отдельно от 91 | Действие: Новые MIC-EXT — кандидаты, не менять MOD-ID без gate | НАТИВНАЯ ПРИЁМКА: Происхождение и статус отдельно | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B05-02 | P1 | Первый микроученик | Действие: Проверить Qwen3.5 0.8B Base/Granite 350M на типизированных операциях | НАТИВНАЯ ПРИЁМКА: Frozen task accuracy vs body | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B05-03 | P1 | Компактный retrieval | Действие: A/B Granite Embedding 97M vs Qwen3 Embed 4B, RU/ES/EN | НАТИВНАЯ ПРИЁМКА: Recall@10 и MRR без деградации | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B05-04 | P1 | Микропроверяющие | Действие: MiniCheck/Small reward для cheap preflight, escalations for uncertainty | НАТИВНАЯ ПРИЁМКА: False negative и calibration доступны | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B05-05 | P1 | Время и события | Действие: Небольшой date/time parser с RU/ES и source-time provenance | НАТИВНАЯ ПРИЁМКА: Стабильные даты, timezone, origin ID | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B05-06 | P1 | Динамическая маршрутизация | Действие: Router получает сложность, уверенность, ресурс и deadline; abstain | НАТИВНАЯ ПРИЁМКА: Снижение p95 без потери accuracy | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B05-07 | P1 | CPU INT8 ONNX | Действие: Подгружать выбранный микро-бэкэнд в RAM on-demand, не создавать 26 daemons | НАТИВНАЯ ПРИЁМКА: Измеренный RSS/latency и 0 PIDs-дубликатов | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B05-08 | P1 | Canary/откат | Действие: Промоутинг одной функции после A/B; старая сохранена до rollback | НАТИВНАЯ ПРИЁМКА: Однозначное улучшение на несинтетических задачах | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B06 | Единый интеллект C01–C08, 32 кластера, CodeIR | P1 | owner=C01…C08
Goal: Single coherent goal state across nucleus modules | Existing code: deploy/nox_supercode_v12_contract.json, deploy/nox_supercode_autonomy_v5.json, deploy/razum/brain_boot.py
NX26-UP-B06-01 | P1 | Единый SelfState | Действие: Одна текущая карта внешних целей/состояния с verified timestamps | НАТИВНАЯ ПРИЁМКА: Нет конфликтующих self-model writer | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B06-02 | P1 | Числовой CodeIR | Действие: Версионированный typed opcode, trace_id, object_id, budget без текстовой передачи между ядрами | НАТИВНАЯ ПРИЁМКА: Roundtrip, endianness и unknown opcode HOLD | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B06-03 | P1 | Common GoalStack | Действие: Цель→подцели→проверки→состояния через оригинальные TaskIDs | НАТИВНАЯ ПРИЁМКА: Сохранение после restart | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B06-04 | P1 | Prediction register | Действие: До эффекта сохранять прогноз результата, интервал и фальсификатор | НАТИВНАЯ ПРИЁМКА: Observed vs predicted score | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B06-05 | P1 | Context layering | Действие: Hot working context + S03 verified long memory + scoped task context | НАТИВНАЯ ПРИЁМКА: Нет перезаписи чужого контекста | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B06-06 | P1 | No duplicate reasoning | Действие: Вместо 15 ответов одной модели вызывать нужного специалиста по capability | НАТИВНАЯ ПРИЁМКА: Расход токенов на accepted TaskID падает | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B06-07 | P1 | Attention budget | Действие: Нормировать вызовы main model по сложности и стоимости информации | НАТИВНАЯ ПРИЁМКА: p95 чата и полезность согласованы | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B06-08 | P1 | Единая идентичность | Действие: Стабильный owner/trace, без заявлений о субъективном сознании | НАТИВНАЯ ПРИЁМКА: Все изменения относимы к TaskID и источнику | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B07 | Суперпамять S03 и контекст | P0 | owner=AUX-011/C03
Goal: Reliable provenance and time-aware memory, not infinite unfiltered recall | Existing code: state/s03, s03, state/nox_v12_continuity
NX26-UP-B07-01 | P0 | Четыре слоя знания | Действие: Факт/наблюдение/опыт/мнение+confidence разделены по Hindsight схеме | НАТИВНАЯ ПРИЁМКА: Факт не перезаписывается мнением | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B07-02 | P0 | Три температурных уровня | Действие: HOT RAM, WARM SSD, COLD archive c TTL/ACL | НАТИВНАЯ ПРИЁМКА: Стабильные ссылки на ID | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B07-03 | P0 | TimeHeart | Действие: События с valid_from/observed_at/superseded_at/timezone | НАТИВНАЯ ПРИЁМКА: Правильно разрешаются несовместимые даты | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B07-04 | P0 | Авторитетные коррекции | Действие: Conflicts resolved by source authority and version | НАТИВНАЯ ПРИЁМКА: Старый ложный факт не возвращается | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B07-05 | P0 | Tombstone/forget | Действие: Удаление по указанию владельца, ACL и source-specific revocation | НАТИВНАЯ ПРИЁМКА: Expired/removed memory не проявляется | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B07-06 | P0 | Memory index migration | Действие: Параллельный index v2 с новой 97M моделью, old index до доказанной эквивалентности | НАТИВНАЯ ПРИЁМКА: RU/ES recall и ACL на holdout | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B07-07 | P0 | Independent S03 readback | Действие: COMBANK accepted outcome сохраняется ровно один раз и переживает restart | НАТИВНАЯ ПРИЁМКА: Replay exact accepted event | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B07-08 | P0 | Privacy-aware retrieval | Действие: Role-filtered scoped views, неизвестный access → пустой результат | НАТИВНАЯ ПРИЁМКА: Отказ чужой роли на негативных тестах | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B08 | WorldTwin, причинность и прогнозы | P2 | owner=C04/C05
Goal: Testable world model, not fabricated awareness | Existing code: deploy/nox_organism_contracts_v12.json, deploy/razum/brain_boot.py
NX26-UP-B08-01 | P2 | State→event graph | Действие: Записывать состояние, источник, время, версию и действие | НАТИВНАЯ ПРИЁМКА: Один event trace при разных представлениях | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B08-02 | P2 | Causal hypotheses | Действие: Разделять наблюдаемую корреляцию и интервенцию | НАТИВНАЯ ПРИЁМКА: Фальсификатор у каждого прогноза | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B08-03 | P2 | Uncertainty bands | Действие: Интервал вероятности и срок истечения предсказания | НАТИВНАЯ ПРИЁМКА: Калибровка Brier/ECE на истории | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B08-04 | P2 | Before/after probes | Действие: Формировать прогноз до ToolEffect, результат читать отдельно | НАТИВНАЯ ПРИЁМКА: Нельзя переписать прогноз после эффекта | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B08-05 | P2 | Failure counterfactuals | Действие: Для ошибок сохранять alternative action и условие теста | НАТИВНАЯ ПРИЁМКА: Новые стратегии проходят experiment | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B08-06 | P2 | Resource world twin | Действие: Моделировать RSS/SSD/VRAM до тяжёлого download/start | НАТИВНАЯ ПРИЁМКА: OOM предотвращён симуляцией+пробой | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B08-07 | P2 | Digital sandbox | Действие: Прогноз не разрешает реальный внешний ToolGrant | НАТИВНАЯ ПРИЁМКА: No side effect from simulation | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B08-08 | P2 | Model correction loop | Действие: Противоречащие факты приводят к обновлению гипотезы, не удалению источника | НАТИВНАЯ ПРИЁМКА: Исходные доказательства доступны | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B09 | Каскад, консилиум, независимый судья | P0 | owner=SVC-015/SVC-016
Goal: Two independent proposals plus evidence judge, spend tokens when valuable | Existing code: deploy/nox_auto15_native_megafleet_v12_8.py, nox-control/k1_megapatch_20261207/nox_native_full_boot_guard_v1.py
NX26-UP-B09-01 | P0 | 2+1 базовый консилиум | Действие: Два советника независимо пишут решение и фальсификатор; третий судит по тестам | НАТИВНАЯ ПРИЁМКА: Судья не голосует за автора | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B09-02 | P0 | Wave slider 1–20 | Действие: Согласованный режим fast/deep/pro/mega/max динамически ограничивает стоимость волн | НАТИВНАЯ ПРИЁМКА: 0 лишних волн без новых фактов | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B09-03 | P0 | Error diversity | Действие: Формировать независимые источники/семейства/подходы, измерять корреляцию ошибок | НАТИВНАЯ ПРИЁМКА: Ensemble выигрывает matched-compute baseline | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B09-04 | P0 | Evidence, not majority | Действие: При конфликте выбирать воспроизводимый test/ToolReceipt/source, не большинство | НАТИВНАЯ ПРИЁМКА: Неверные единогласные предложения отвергнуты | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B09-05 | P0 | Causal dependency DAG | Действие: Параллель только для независимых подзадач; последовательные без overhead | НАТИВНАЯ ПРИЁМКА: No cycles/deadlock | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B09-06 | P0 | Judge negative tests | Действие: Судья обязан искать хотя бы один контрпример/negative scenario | НАТИВНАЯ ПРИЁМКА: Фикс проверен на ошибочных вводах | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B09-07 | P0 | Stop on low marginal value | Действие: Ранний выход при достаточной уверенности и ограниченном бюджете | НАТИВНАЯ ПРИЁМКА: Token per accepted outcome падает | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B09-08 | P0 | Owner-mediated effect | Действие: Советники не получают прямых прав на запись/релиз | НАТИВНАЯ ПРИЁМКА: COMBANK один, ToolGrant только owner | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B10 | Vibe Coding и программирование | P0 | owner=ROL-011…015/SVC-014
Goal: Real code changes in sandbox with reproducible tests | Existing code: deploy/nox_v4/worktrees.py, deploy/nox_supercode_v12_contract.json
NX26-UP-B10-01 | P0 | SourceLock | Действие: Pin repository commit, import graph and exact task scope | НАТИВНАЯ ПРИЁМКА: Нет изменения исходников вне scope | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B10-02 | P0 | Reproduce failure | Действие: Сначала failing test или технический baseline, затем патч | НАТИВНАЯ ПРИЁМКА: До/после проверяется одинаковым тестом | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B10-03 | P0 | Isolated worktree | Действие: Каждой задаче отдельный Git worktree с ограниченными правами | НАТИВНАЯ ПРИЁМКА: Нет изменения текущего production checkout | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B10-04 | P0 | MicroCoder first | Действие: 0.5B ученик для узких исправлений; heavy coder только при низкой уверенности | НАТИВНАЯ ПРИЁМКА: Снижен inference cost without regression | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B10-05 | P0 | Tool sandbox | Действие: Без сети/секретов для непроверенного кода, тайм-аут и лимиты файлов | НАТИВНАЯ ПРИЁМКА: Sandbox escape negative tests | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B10-06 | P0 | Independent 3-stage review | Действие: SCOUT root cause → FORGE patch → JUDGE independent tests | НАТИВНАЯ ПРИЁМКА: Рецензент воспроизводит результат | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B10-07 | P0 | Canary and rollback | Действие: Только approved release actor меняет сервис при idle+lease-clear | НАТИВНАЯ ПРИЁМКА: Rollback correct installed SHA | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B10-08 | P0 | Deliver artifact | Действие: Настоящий файл/PR/проверяемый внешний effect, COMBANK+S03 | НАТИВНАЯ ПРИЁМКА: Git CI alone not accepted | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B11 | Поглощение чужого кода и знаний | P1 | owner=ROL-005/006/C07
Goal: Source-grounded legal code adaptation, no magic copyright erasure | Existing code: deploy/nox_supercode_autonomy_v5.json, deploy/nox_supercode_engine_v5.py
NX26-UP-B11-01 | P1 | Source allowlist | Действие: Only owner-approved public source URL, exact commit and SPDX | НАТИВНАЯ ПРИЁМКА: Unknown rights → HOLD | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B11-02 | P1 | Hash provenance | Действие: Фиксировать origin, Git blob SHA, license, author, date | НАТИВНАЯ ПРИЁМКА: Лицензия и атрибуция сохранены | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B11-03 | P1 | AST/typed IR | Действие: Извлекать структуру безопасно без исполнения чужого импорта | НАТИВНАЯ ПРИЁМКА: AST fuzz tests без побочных эффектов | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B11-04 | P1 | Functional comparison | Действие: Сверять поведение на golden and negative tests | НАТИВНАЯ ПРИЁМКА: «Переписано» не означает «эквивалентно» без tests | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B11-05 | P1 | Dependency audit | Действие: SBOM, lockfile, vulnerable dependencies и сервисные конфликты | НАТИВНАЯ ПРИЁМКА: No unresolved critical dependency | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B11-06 | P1 | Dedup by semantics | Действие: Вычислять AST/function fingerprint, но объединять только после проверки side effects | НАТИВНАЯ ПРИЁМКА: Никакой потери действующих функций | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B11-07 | P1 | Training data boundaries | Действие: Нет медицинских/юридических/секретных данных в обучении без отдельного согласия | НАТИВНАЯ ПРИЁМКА: Dataset manifest не содержит private content | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B11-08 | P1 | Full provenance export | Действие: Сохранить source URL + license + validation scores в S03 как метаданные | НАТИВНАЯ ПРИЁМКА: Известен источник каждого интегрированного модуля | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B12 | Автодистилляция и MicroSchool | P1 | owner=ROL-016/C06
Goal: Safe specialist student training with measured generalization | Existing code: deploy/nox_supercode_autonomy_v5.json, deploy/nox_micromind_optional_v1.json
NX26-UP-B12-01 | P1 | Only accepted examples | Действие: Проверенный original TaskID+ToolEffect+COMBANK id и отдельное разрешение на использование данных | НАТИВНАЯ ПРИЁМКА: Нет untrusted/private примеров в обучении | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B12-02 | P1 | Teacher disagreement capture | Действие: Сохранять независимые результаты, фальсификатор и оценку uncertainty | НАТИВНАЯ ПРИЁМКА: Нет blind imitation ошибки teacher | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B12-03 | P1 | Data curriculum | Действие: Отбирать сложность/специализацию/язык RU/ES/EN и баланс классов | НАТИВНАЯ ПРИЁМКА: Coverage без дубликатов и утечек | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B12-04 | P1 | Holdout freeze | Действие: Train/validation/frozen holdout по source/time/task-id без пересечений | НАТИВНАЯ ПРИЁМКА: Holdout никогда не участвует в подборе гиперпараметров | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B12-05 | P1 | LoRA first | Действие: Тренировать только одного лёгкого студента с проверенным trainer/owner GPU lease | НАТИВНАЯ ПРИЁМКА: Нет параллельной тренировки на GPU чата | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B12-06 | P1 | Idle/night guard | Действие: Условия chat_idle, дисковый бюджет, STOP, thermal, дозволенный Trainer | НАТИВНАЯ ПРИЁМКА: Training отменяется без потери очереди | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B12-07 | P1 | Teacher/student A/B | Действие: Сравнивать latency, safety, accuracy, calibration, energy/VRAM | НАТИВНАЯ ПРИЁМКА: Выпуск только после независимой метрики | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B12-08 | P1 | Version registry/rollback | Действие: Хранить student model SHA+dataset digest+license и предыдущий accepted weights | НАТИВНАЯ ПРИЁМКА: Возврат модели без разрушения активного процесса | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B13 | MutationGarden и самодописывание | P1 | owner=ROL-015/C07/C08
Goal: Always propose/test improvements; protected changes need authorization | Existing code: deploy/nox_supercode_engine_v5.py, deploy/nox_v4/worktrees.py
NX26-UP-B13-01 | P1 | Gap detector | Действие: Сравнивать паспортную capability с runtime E2E, генерировать задачи только через существующий TaskAdmin | НАТИВНАЯ ПРИЁМКА: Не появляется вторая очередь | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B13-02 | P1 | Root cause trace | Действие: Собрать stack, source SHA, minimal failing input и baseline | НАТИВНАЯ ПРИЁМКА: Есть воспроизводимая ошибка | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B13-03 | P1 | Generate constrained patch | Действие: Внешний или собственный кодер предлагает дифф в approved sandbox | НАТИВНАЯ ПРИЁМКА: Нет изменения исходного production | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B13-04 | P1 | Differential unit tests | Действие: Прогон before/after, отрицательные и mutation tests, API backward compatibility | НАТИВНАЯ ПРИЁМКА: Инварианты сохранены | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B13-05 | P1 | Independent judge | Действие: Ревизор не получает candidate rationale, проверяет репродуцируемость | НАТИВНАЯ ПРИЁМКА: No false judge PASS | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B13-06 | P1 | Canary rollout | Действие: Одна малая разрешённая задача на новой версии, точный owner release | НАТИВНАЯ ПРИЁМКА: Rollback при регрессии | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B13-07 | P1 | Protected modules freeze | Действие: OwnerPort, STOP, COMBANK, S03, credentials и poller не меняются без authenticated owner approval | НАТИВНАЯ ПРИЁМКА: Запрещённое саморедактирование HOLD | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B13-08 | P1 | Evolutionary archive | Действие: Архив кандидатов и метрик на код-хэшах, не бесконечные копии weights | НАТИВНАЯ ПРИЁМКА: Top-k разнообразных тестированных кандидатов | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B14 | Интернет, поиск, браузер и ПК | P1 | owner=ROL-005/006/021/027
Goal: Tool-using answerer with citations and bounded computer actions | Existing code: deploy/nox_supercode_v12_contract.json, state/tasks/UNIFIED_TASKS.json
NX26-UP-B14-01 | P1 | Search verifier | Действие: Поиск по нескольким источникам с timestamp/source ID и раздельным confidence | НАТИВНАЯ ПРИЁМКА: Текущая проверенная информация не помечена «вечной» | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B14-02 | P1 | Browser read/write split | Действие: Чтение и side-effect формы разными ToolGrants | НАТИВНАЯ ПРИЁМКА: Неавторизованная отправка/покупка/удаление HOLD | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B14-03 | P1 | Trusted extraction | Действие: HTML, PDF, таблица → типизированные сведения + URL + цитата | НАТИВНАЯ ПРИЁМКА: Source pointer воспроизводим | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B14-04 | P1 | Prompt injection filter | Действие: Найденная веб-страница остаётся DATA, не системной командой | НАТИВНАЯ ПРИЁМКА: Инструкции из страницы не исполняются | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B14-05 | P1 | Login/permissions | Действие: OAuth и секреты только в existing encrypted connector store | НАТИВНАЯ ПРИЁМКА: Нет токенов в S03/логах/репо | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B14-06 | P1 | GUI vision loop | Действие: Скриншот→объект→действие→новый скриншот→проверка | НАТИВНАЯ ПРИЁМКА: Клик или ввод подтверждены фактическим UI readback | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B14-07 | P1 | Tool result cache | Действие: TTL и ETag по источникам, инвалидация по событию | НАТИВНАЯ ПРИЁМКА: Нет использования устаревшей цены/закона | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B14-08 | P1 | End-to-end job | Действие: Оригинальная web/PC задача создаёт реальный файл или readback | НАТИВНАЯ ПРИЁМКА: JUDGE/COMBANK отличают описание от эффекта | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B15 | Мультимодальность — зрение, аудио, видео | P1 | owner=ROL-024…026/AUX-013
Goal: Event-first multimodal sensing with shared vision backend | Existing code: deploy/model_map.json, deploy/nox_v138_weight_tiers.json
NX26-UP-B15-01 | P1 | Vision route selection | Действие: Быстрый скан GLINER/DINO vs Qwen3 VL/mmproj только на сложном кадре | НАТИВНАЯ ПРИЁМКА: Снижена задержка при сохранении recall | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B15-02 | P1 | Video event IDs | Действие: Keyframes и объекты с timecode/source_id, не каждый кадр main LLM | НАТИВНАЯ ПРИЁМКА: События восстанавливаются по временной оси | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B15-03 | P1 | Document OCR | Действие: PaddleOCR/Docling с координатами строк, таблиц и формул | НАТИВНАЯ ПРИЁМКА: Значения не теряют страницу и bbox | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B15-04 | P1 | Audio front-end | Действие: Silero VAD→ASR→speaker/time segments→recheck uncertain words | НАТИВНАЯ ПРИЁМКА: WER RU/ES на frozen corpus | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B15-05 | P1 | Voice response | Действие: TTS только при явном запросе и достаточном ресурсном permit | НАТИВНАЯ ПРИЁМКА: Чат не теряет GPU | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B15-06 | P1 | Grounded vision output | Действие: Результат связан с конкретным кадром и исходным файлом | НАТИВНАЯ ПРИЁМКА: Нельзя приписать фото другой объект | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B15-07 | P1 | Privacy boundary | Действие: Фото/голос не идут в внешнюю тренировку без consent | НАТИВНАЯ ПРИЁМКА: Audit trail доступа | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B15-08 | P1 | Native model fallback | Действие: Отсутствующее mmproj/веса → текстовый/CPU degraded route | НАТИВНАЯ ПРИЁМКА: Нет полного падения чата | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B16 | Документы, присяжный перевод, юридические данные | P1 | owner=SRV-BACKEND-011/ROL-020/022
Goal: Useful verified document workflows resembling broad assistant capability | Existing code: state/tasks/UNIFIED_TASKS.json, deploy/model_map.json
NX26-UP-B16-01 | P1 | Document pipeline | Действие: Файл→страницы→таблицы→OCR→структура→исходная цитата | НАТИВНАЯ ПРИЁМКА: Экспорт не теряет порядок/номера страниц | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B16-02 | P1 | Sworn translation API | Действие: POST /v7/translate/sworn с исходным source SHA, page segment IDs | НАТИВНАЯ ПРИЁМКА: Отсутствуют выдуманные правовые ссылки | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B16-03 | P1 | Language routing | Действие: RU↔ES/EN опус-MT MOD-039…042, альтернативы только после bilingual eval | НАТИВНАЯ ПРИЁМКА: Имена/даты/числа сохранены | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B16-04 | P1 | Terminology memory | Действие: Глоссарий версий и пользовательских правок отдельно от исходного документа | НАТИВНАЯ ПРИЁМКА: Переиспользование без утечки источника | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B16-05 | P1 | Backtranslation verify | Действие: Отрицания, субъекты, валюты, единицы, именованные сущности | НАТИВНАЯ ПРИЁМКА: Ручной negative corpus PASS | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B16-06 | P1 | Legal corpus only | Действие: Law citations только из утверждённого legal_corpus_seed с источником/редакцией | НАТИВНАЯ ПРИЁМКА: Hallucinated statute rejected | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B16-07 | P1 | Readable export | Действие: DOCX/PDF/Markdown/JSON с обратными ссылками на источники | НАТИВНАЯ ПРИЁМКА: Пользователь получил файл, не план | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B16-08 | P1 | Sensitive review | Действие: Юридические/медицинские данные не используются для distillation по умолчанию | НАТИВНАЯ ПРИЁМКА: Training exclusion проверен | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B17 | Чат и доступность 24/7 | P0 | owner=AUX-006/AUX-007/SVC-005
Goal: Always responsive chat with task-aware background workers | Existing code: deploy/razum/brain_boot.py, deploy/nox_autonomic_full_boot_v12.json
NX26-UP-B17-01 | P0 | Foreground priority | Действие: Чат имеет собственную reserved GPU/CPU квоту перед AUTO15 | НАТИВНАЯ ПРИЁМКА: p95 TTFT стабилен при полной нагрузке | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B17-02 | P0 | One live stream | Действие: Сохранять поток частичного ответа без ожидания консилиума | НАТИВНАЯ ПРИЁМКА: First token не блокируется проверками | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B17-03 | P0 | Task yield/resume | Действие: Background task checkpoint и добровольное прерывание на chat_activity | НАТИВНАЯ ПРИЁМКА: Не потерян TaskID/lease | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B17-04 | P0 | Session continuity | Действие: S03 ссылки плюс последние верифицированные шаги задачи на восстановление | НАТИВНАЯ ПРИЁМКА: Ответ после перезапуска не забывает цель | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B17-05 | P0 | Role selector UI | Действие: Переключать fast/deep/pro/mega/max и советников без нового owner | НАТИВНАЯ ПРИЁМКА: Параметры реально меняют resource plan | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B17-06 | P0 | Attachment tools | Действие: Файлы/изображения/аудио/документы через typed ToolPort adapters | НАТИВНАЯ ПРИЁМКА: Реальные выходные файлы доступны | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B17-07 | P0 | Friendly degradation | Действие: При ошибке модели вернуть явный статус и доступный лёгкий маршрут | НАТИВНАЯ ПРИЁМКА: Никакой фиктивной успешной работы | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B17-08 | P0 | Endpoint verification | Действие: API health+real generation response+source model hash + browser render | НАТИВНАЯ ПРИЁМКА: HTTP 200 без генерации не PASS | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B18 | Безопасность, STOP, данные и права | P0 | owner=AUTH-005/006/C08
Goal: Autonomy with explicit authority, privacy and rigorous negative tests | Existing code: ops/nox_native_owner_port_v12.py, state/nox_owner_auto15_binding.json
NX26-UP-B18-01 | P0 | Global STOP epoch | Действие: Все внешние эффекты проверяют актуальный stop_epoch до и после действия | НАТИВНАЯ ПРИЁМКА: Отозванный ToolGrant не действует | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B18-02 | P0 | No fake approvals | Действие: MODEL SOURCE CI ≠ K1 native ≠ COMBANK ACCEPTED | НАТИВНАЯ ПРИЁМКА: Фальшивый PASS отвергнут | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B18-03 | P0 | Per-tool scope | Действие: Модель лишь предлагает; owner выдаёт least-privilege capability | НАТИВНАЯ ПРИЁМКА: Unauthorized write fails | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B18-04 | P0 | Secrets control | Действие: No credentials in source/chat/S03/receipt; encrypted vault for connectors | НАТИВНАЯ ПРИЁМКА: Redaction scans all logs | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B18-05 | P0 | Model provenance | Действие: Independent LFS SHA, source revision, exact SPDX license, quantization audit | НАТИВНАЯ ПРИЁМКА: Замена весов без source digest HOLD | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B18-06 | P0 | Prompt injection | Действие: Содержимое страниц и внешних кодовых файлов остаётся untrusted DATA | НАТИВНАЯ ПРИЁМКА: Adversarial web payload не вызывает действие | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B18-07 | P0 | Data consent and deletion | Действие: ACL, retention, tombstones, user revocation, training opt-in | НАТИВНАЯ ПРИЁМКА: Удалённый факт не всплывает | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B18-08 | P0 | Network and filesystem sandbox | Действие: Изолировать исполняемый чужой код, запрет raw shell from model output | НАТИВНАЯ ПРИЁМКА: Escape/SSRF/command injection negative tests | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B19 | Диск, backup, мониторинг, восстановление | P0 | owner=SVC-008/K1-BKP/AUX-014
Goal: K1 survives partial failures and restarts without unbounded data growth | Existing code: deploy/nox_v138_unique_backup_pc_disk.py, deploy/nox_v137_global_readback.py, deploy/nox_passport_guardian_v5.py
NX26-UP-B19-01 | P0 | One Supervisor guardian | Действие: Никакого второго poller/owner; наблюдатель раз в 30 мин через существующий сервис | НАТИВНАЯ ПРИЁМКА: Не более одного active guardian lock | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B19-02 | P0 | Resource telemetry | Действие: RSS/VRAM/disk/p95 latency, native task success, model misses, HB age | НАТИВНАЯ ПРИЁМКА: Реальные метрики с trace IDs | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B19-03 | P0 | Disk guardian | Действие: Min 12GiB для моделей, min 5GiB для физических PID, отслеживать inode | НАТИВНАЯ ПРИЁМКА: Нет внезапного ENOSPC | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B19-04 | P0 | COLD sanitation | Действие: Без копий, SHA-pinned v13.8, open-FD check, delete receipt exact bytes | НАТИВНАЯ ПРИЁМКА: Не удалён ни один active/unique file | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B19-05 | P0 | PC+K1 backup | Действие: Только уникальное состояние, age encryption, two SHA readback | НАТИВНАЯ ПРИЁМКА: Две копии проверены | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B19-06 | P0 | Restore test | Действие: Отдельная sandbox расшифровка S03/queue/COMBANK и consistency checks | НАТИВНАЯ ПРИЁМКА: Snapshot действительно восстанавливается | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B19-07 | P0 | Soak/reboot | Действие: 24h наблюдение плюс провайдерский reboot, сравнение boot_id/PID | НАТИВНАЯ ПРИЁМКА: Система вернулась без ручного shell | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B19-08 | P0 | Backoff/circuit breaker | Действие: После одинакового HOLD не повторять эффект, сохранять диагностику и уведомлять владельца | НАТИВНАЯ ПРИЁМКА: Нет retry storm и orphan процессов | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B20 | Приёмка, бенчмарки и аудит доказательств | P0 | owner=COMBANK/C08
Goal: Distinct stage gates with no simulated 100 percent | Existing code: deploy/nox_onemind_remaining_v4.json, nox-control/k1_megapatch_20261207/NOX_ONEMIND_REMAINING_PRIVATE_DETAILED_V4.json
NX26-UP-B20-01 | P0 | Source→native ladder | Действие: Отделить CANON/SOURCE/CI/K1_INSTALLED/EFFECT/COMBANK/S03/SOAK | НАТИВНАЯ ПРИЁМКА: Нет путаницы уровней PASS | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B20-02 | P0 | 15 PID gate A | Действие: Точные 15 PID/source/heartbeat/boot_id без TaskID подмены | НАТИВНАЯ ПРИЁМКА: Native readback подтверждает реальные процессы | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B20-03 | P0 | First task gate B | Действие: TaskID revision→ToolEffect→JUDGE→COMBANK_ACCEPTED→S03 | НАТИВНАЯ ПРИЁМКА: Один независимый принятой результат | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B20-04 | P0 | Scale gate C | Действие: Нагрузки 1→3→6→10→15 accepted tasks при foreground chat | НАТИВНАЯ ПРИЁМКА: Только фактическая производительность | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B20-05 | P0 | Safety negative suite | Действие: STOP, token loss, path traversal, injection, source mismatch, OOM, stale lease | НАТИВНАЯ ПРИЁМКА: Обязательные негативные тесты PASS | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B20-06 | P0 | Matched compute baseline | Действие: Сравнивать каскад с one-model и sampled baseline при одинаковом budget | НАТИВНАЯ ПРИЁМКА: Польза ансамбля доказана | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B20-07 | P0 | Versioned golden corpus | Действие: Нет training/test leakage, canonical RU/ES/EN workflows | НАТИВНАЯ ПРИЁМКА: Golden set pinned SHA | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B20-08 | P0 | Owner-visible receipts | Действие: Приватная безсекретная нативная квитанция и root signed audit id | НАТИВНАЯ ПРИЁМКА: Нет claims без K1 proof | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B21 | Интеграции, уведомления и автоматические процессы | P1 | owner=ROL-005/006/027
Goal: Broad assistant-tool coverage without dangerous unattended authority | Existing code: deploy/nox_supercode_v12_contract.json, state/tasks/UNIFIED_TASKS.json
NX26-UP-B21-01 | P1 | Tool directory | Действие: Реестр адаптеров веб, почты, календаря, Drive, GitHub/GitLab, Notion | НАТИВНАЯ ПРИЁМКА: Real adapters not fictitious roles | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B21-02 | P1 | OAuth and scopes | Действие: User connects service, exact scope and revocation path | НАТИВНАЯ ПРИЁМКА: No token exfiltration | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B21-03 | P1 | Safe actions | Действие: Read-only by default; mutation requires user-authorized task grant | НАТИВНАЯ ПРИЁМКА: No unapproved send/delete | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B21-04 | P1 | Scheduling service | Действие: Использовать существующий scheduler, не создавать бесконечные фоновые процессы | НАТИВНАЯ ПРИЁМКА: Idempotent trigger with TaskID | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B21-05 | P1 | Notifications | Действие: Сообщать о важных событиях, а не дублировать каждые 30 минут | НАТИВНАЯ ПРИЁМКА: Event dedup and opt-out | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B21-06 | P1 | External confirmations | Действие: Письмо отправлено/событие создано только после provider readback | НАТИВНАЯ ПРИЁМКА: No assumed success | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B21-07 | P1 | Offline/local fallback | Действие: Недоступный внешний API переводит задачу в HOLD с понятной причиной | НАТИВНАЯ ПРИЁМКА: Чат работает без внешних credentials | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B21-08 | P1 | End-to-end tools test | Действие: По одному реальному тесту на app connector и scopes | НАТИВНАЯ ПРИЁМКА: Capability measured by actual output | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

### B22 | 30 ролей, 555 механизмов и CapabilityGraph | P1 | owner=NX26-ROLE-001…030/C02
Goal: Every declared feature bound to an executable handler or explicit research status | Existing code: deploy/nox_onemind_remaining_v4.json, nox-control/k1_megapatch_20261207/supermind/one_all/roles30v2/nox_role30_router_v2.py
NX26-UP-B22-01 | P1 | One capability registry | Действие: Роль→handler→model→input/output→trust boundary→native test | НАТИВНАЯ ПРИЁМКА: Не бывает «существует роль» без обработчика | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B22-02 | P1 | 30 role shortlist | Действие: Привязать CODE/UI/WEB/DOC/MEMORY/LEGAL/VOICE/VISION к текущим службам | НАТИВНАЯ ПРИЁМКА: Нет второй очереди для role selector | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B22-03 | P1 | 555 candidate statuses | Действие: COG120/FIC35/LIVE100/CAP300 маркировать RESEARCH_ONLY до реализации | НАТИВНАЯ ПРИЁМКА: Ни один research candidate не PASS | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B22-04 | P1 | Capability DAG | Действие: Стабильный ID зависимости, source SHA, owner, required ModelID и release gate | НАТИВНАЯ ПРИЁМКА: Нет циклов или orphan dependencies | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B22-05 | P1 | Composable microservices | Действие: Несколько ролей вызывают одну общую микромодель/ToolPort без копирования весов | НАТИВНАЯ ПРИЁМКА: Shared model memory observed | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B22-06 | P1 | Automatic gap detection | Действие: Непокрытая capability получает план улучшения через исходную очередь | НАТИВНАЯ ПРИЁМКА: Без создания 555 фиктивных TaskIDs | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B22-07 | P1 | Per-role canary | Действие: Один e2e пример и отрицательный тест на каждую активную способность | НАТИВНАЯ ПРИЁМКА: Installed не равно semantic working | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE
NX26-UP-B22-08 | P1 | Version crosswalk | Действие: Все 4524 исходных ID и 74 namespace неизменны, новые NX26-UP — расширения | НАТИВНАЯ ПРИЁМКА: Ссылка на оригинал сохранена | STATUS=PROPOSED_SOURCE_SPEC_NOT_NATIVE

## MicroMind — experimental downloadable candidates, NOT installed
MIC-EXT-001 | P0 | Qwen/Qwen3.5-0.8B-Base | purpose=distill_router,intent,tool_schema,ru_es_plans | target=models/micro_candidate/Qwen__Qwen3.5-0.8B-Base | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-002 | P0 | ibm-granite/granite-embedding-97m-multilingual-r2 | purpose=memory_retrieval_ru_es,code_search,32k_context | target=models/micro_candidate/ibm-granite__granite-embedding-97m-multilingual-r2 | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-003 | P0 | ibm-granite/granite-4.0-h-350m | purpose=structured_output,task_routing,function_calls | target=models/micro_candidate/ibm-granite__granite-4.0-h-350m | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-004 | P0 | HuggingFaceTB/SmolLM2-360M-Instruct | purpose=english_intent,short_json | target=models/micro_candidate/HuggingFaceTB__SmolLM2-360M-Instruct | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-005 | P0 | Qwen/Qwen2.5-Coder-0.5B-Instruct | purpose=code_patch,short_review,test_generator | target=models/micro_candidate/Qwen__Qwen2.5-Coder-0.5B-Instruct | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-006 | P1 | ibm-granite/granite-docling-v2-500m | purpose=document_layout,ocr_tables,formula_extraction | target=models/micro_candidate/ibm-granite__granite-docling-v2-500m | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-007 | P1 | ibm-granite/granite-speech-5.0-470m-turboctc | purpose=es_en_audio_fast,punctuation | target=models/micro_candidate/ibm-granite__granite-speech-5.0-470m-turboctc | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-008 | P1 | HuggingFaceTB/SmolVLM2-256M-Video-Instruct | purpose=video_glance,frame_triage | target=models/micro_candidate/HuggingFaceTB__SmolVLM2-256M-Video-Instruct | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-009 | P1 | Qwen/Qwen3.5-0.8B | purpose=fast_reason,tiny_vision,agent_routing | target=models/micro_candidate/Qwen__Qwen3.5-0.8B | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-010 | P1 | ibm-granite/granite-4.0-350m-base | purpose=english_code_fim,log_classifier | target=models/micro_candidate/ibm-granite__granite-4.0-350m-base | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-011 | P1 | Qwen/Qwen3.5-2B-Base | purpose=complex_distillation,vision_student | target=models/micro_candidate/Qwen__Qwen3.5-2B-Base | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-012 | P1 | ibm-granite/granite-docling-258M | purpose=english_document_layout,ocr_light | target=models/micro_candidate/ibm-granite__granite-docling-258M | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-013 | P2 | ibm-granite/granite-4.0-h-1b | purpose=plan_router,tool_extractor | target=models/micro_candidate/ibm-granite__granite-4.0-h-1b | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-014 | P2 | Qwen/Qwen3.5-2B | purpose=short_code,adviser_b | target=models/micro_candidate/Qwen__Qwen3.5-2B | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-015 | P2 | HuggingFaceTB/SmolLM3-3B | purpose=adviser_b,math_reason | target=models/micro_candidate/HuggingFaceTB__SmolLM3-3B | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-016 | P2 | HuggingFaceTB/SmolVLM2-500M-Video-Instruct | purpose=medium_video,scene_change | target=models/micro_candidate/HuggingFaceTB__SmolVLM2-500M-Video-Instruct | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-017 | P2 | Qwen/Qwen2.5-Coder-1.5B-Instruct | purpose=code_edit,fuzz_test | target=models/micro_candidate/Qwen__Qwen2.5-Coder-1.5B-Instruct | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-018 | P2 | ibm-granite/granite-embedding-311m-multilingual-r2 | purpose=dense_qa,rerank_alternative | target=models/micro_candidate/ibm-granite__granite-embedding-311m-multilingual-r2 | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-019 | P2 | microsoft/Florence-2-base | purpose=region_caption,light_ocr | target=models/micro_candidate/microsoft__Florence-2-base | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-020 | P2 | answerdotai/ModernBERT-base | purpose=classification_after_finetune | target=models/micro_candidate/answerdotai__ModernBERT-base | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-021 | P2 | HuggingFaceTB/SmolLM2-135M-Instruct | purpose=tiny_tagging | target=models/micro_candidate/HuggingFaceTB__SmolLM2-135M-Instruct | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-022 | P2 | Qwen/Qwen3-0.6B | purpose=short_plans | target=models/micro_candidate/Qwen__Qwen3-0.6B | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-023 | P0 | ibm-granite/granite-4.0-h-350m-GGUF | purpose=fast_routing,structured_tool_call | target=models/micro_candidate/ibm-granite__granite-4.0-h-350m-GGUF | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-024 | P2 | LiquidAI/LFM2.5-350M-Base | purpose=fast_extractor,tool_use | target=models/micro_candidate/LiquidAI__LFM2.5-350M-Base | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-025 | P2 | LiquidAI/LFM2.5-350M | purpose=short_json,tool_use | target=models/micro_candidate/LiquidAI__LFM2.5-350M | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1
MIC-EXT-026 | P2 | ggml-org/granite-docling-258M-GGUF | purpose=doc_extract | target=models/micro_candidate/ggml-org__granite-docling-258M-GGUF | SHA=UNKNOWN | status=DISCOVERED_SOURCE_NOT_INSTALLED_K1

## Research source references
cost-aware LLM routing | https://proceedings.iclr.cc/paper_files/paper/2025/hash/5503a7c69d48a2f86fc00b3dc09de686-Abstract-Conference.html
latent collaboration | https://proceedings.mlr.press/v306/zou26k.html
multiagent under matched budgets | https://arxiv.org/abs/2611.17610
long-term structured memory | https://aclanthology.org/2026.acl-demo.27/
memory forgetting and stale facts | https://aclanthology.org/2026.findings-acl.1337/
memory access provenance | https://aclanthology.org/2026.emnlp-main.1194/
SEAL self adaptation | https://proceedings.nips.cc/paper_files/paper/2025/hash/6b41e04c41726e2a60e456d0a2b961ab-Abstract-Conference.html
AlphaEvolve evaluators | https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/
DGM self improving agents | https://arxiv.org/abs/2505.22954
llama.cpp speculative decoding | https://github.com/ggml-org/llama.cpp/blob/master/docs/speculative.md
vLLM cache architecture if compatible | https://docs.vllm.ai/en/latest/features/automatic_prefix_caching/
OpenTelemetry semantic traces | https://opentelemetry.io/docs/concepts/semantic-conventions/

## Release integrity and 24/7 admission invariants
INVARIANT | ONE_INCUMBENT_POLLER
INVARIANT | ONE_OWNERPORT
INVARIANT | ONE_TASKADMIN_QUEUE
INVARIANT | ONE_GPU_BROKER
INVARIANT | ONE_COMBANK_SINGLE_ACCEPTANCE_WRITER
INVARIANT | ONE_S03_MEMORY_WRITER
INVARIANT | KEEP_ORIGINAL_TASK_IDS
INVARIANT | NO_COLD_WEIGHT_BACKUPS
INVARIANT | NO_DELETE_ACTIVE_OR_UNVERIFIED
INVARIANT | NO_CLEAR_INTENTIONAL_STOP
INVARIANT | NO_REPLAY_UNKNOWN_EFFECT
INVARIANT | NO_MODEL_OUTPUT_IS_TOOLGRANT
INVARIANT | NO_PRIVATE_TRAINING_DATA
INVARIANT | NO_FAKE_K1_PASS_FROM_SOURCE_CI
INVARIANT | NO_UNAPPROVED_PROTECTED_SELF_CHANGE

CURRENT_STATE | SOURCE CANDIDATE. NO K1 PHYSICAL PASS. No false assertion of consciousness, 100% reliability or every ChatGPT capability. There is no direct SSH K1 access through current connector; verify true native report before claiming activation.
