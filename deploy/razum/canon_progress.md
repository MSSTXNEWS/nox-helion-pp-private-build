# canon_progress — кодер A (разум), P0 code_razum канона v10

Статусы: **DONE** = критерий закрытия + контрпроверка пройдены локальным тестом на синтетике (веса не нужны);
**DONE(мех.)/HOLD(K1)** = механизм и тест готовы, но живая приёмка требует весов/GPU/сервера — не выдумана.
Обучение не затрагивалось. Запуск: `cd deploy/razum/tests && python3 -m pytest -q` (113 тестов: 81 P0 + 32 P1).

| ID | Статус | Где / тест |
|---|---|---|
| NX10-RZN-007 две оси времени | DONE | reasoning.pick_edition · test_canon_reasoning::test_007 (10/A, 12/B на границе, 10/A на 4 фев; будущая регистрация скрыта) |
| NX10-RZN-014 без лишнего вопроса | DONE | reasoning.enough_parts · test_014 (7: «да», 1/2, 0 вопросов; 9: две ветви + 1 вопрос) |
| NX10-RZN-009 доли по знаменателям | DONE | reasoning.pool_rates · test_009 (10/12=5/6≈83,33%; 70% не подставлено; без чисел попыток UNDEFINED + что не хватает) |
| NX10-RZN-013 причина неопределённости | DONE | reasoning.reconcile · test_013 (дата CONFIRMED; число CONTRADICTED обе пары; убрали числа — MISSING) |
| NX10-RZN-001 общий первоисточник | DONE | provenance.py (расширен: n_roots, цикл E<->F = 0 корней «происхождение не установлено») · test_canon_svod::RZN001Cycle + прежний test_provenance |
| NX10-RZN-019 п.п. vs % | DONE | reasoning.pp_vs_percent · test_019 (+10 п.п., +25% к 40%; база 0 — не определено) |
| NX10-SVD-01 метки NLI, штраф при сбое | DONE(мех.)/HOLD(K1) | svod_nli.normalize_id2label/nli_penalties, svod.stage_nli · test_canon_svod::SVD01 (int/str ключи, оба направления; LABEL_0..2 -> HOLD; исключение 2-й пары и NaN -> штрафы 0). Проверка на живой mDeBERTa — после докачки весов |
| NX10-SVD-02 разные числа/единицы/отрицания | DONE(мех.)/HOLD(K1) | svod_nli.group_verbatim/materially_different, svod.stage_dedup, top-расширение · SVD02 (27,27-копия,99 = 2 NLI-вызова, 3 имени; 27 кг≠27 г; RU/ES/EN отрицания; оба пути дедупа embed/Jaccard) |
| NX10-SVD-03 пятое возражение, тело недоступно | DONE(мех.)/HOLD(K1) | svod_nli.build_materials/unresolved_answer, svod() · SVD03 (27x4+99: обе позиции при NLI и без; крошечный бюджет; тело down -> `HOLD:body-down->unresolved`) |
| V10E-04-06 guard прав и факта | DONE | actions.Guard · test_canon_actions::test_guard_* (отзыв после очереди -> отказ без эффекта; повтор -> прежняя квитанция; тайм-аут -> сверка факта). Подключение в исполнитель selfwork — HOLD: отдельная правка (selfwork не менял, чтобы не ломать) |
| NX10-RZN-015 срок с исполнителями | DONE | reasoning.schedule · test_015 (9/C с 7; 2 исп.: 6/C с 4; цикл A→C→A без срока) |
| NX10-RZN-017 прогноз изменения | DONE | actions.apply_with_forecast · test_017 (state open→closed; лишний priority 2→1 — нет FULL_SUCCESS) |
| NX10-RZN-018 откат только своего | DONE | actions.safe_undo · test_018 (label=X, priority=1, 2 события; конфликт Z сохранён) |
| NX10-RZN-020 фразы о выполнении | DONE | actions.verify_completion · test_020 (a создан/проверен, публикация ожидает; sha=b -> проверка a открыта) |
| NX10-RZN-005 вероятность по семействам | DONE | reasoning.Evidence · test_005_006 (1/2, 3/4, 2 ненулевых вклада; LR неизвестен -> без вероятности) |
| NX10-RZN-006 отзыв свидетельства | DONE | reasoning.Evidence.revoke (идемпотентно, история) · test_005_006 (1/2 вместо 3/4; повтор не меняет; отзыв пересказа E2 -> 3/4) |
| NX10-B12-01 привязка к запросу/потребители аренды | DONE(мех.)/HOLD(K1) | cancel.Coordinator · test_canon_cancel::test_01. Подключение к живой очереди llama-server/prefill — HOLD (сервер); council_bridge.run(scope=) уже слушает отмену |
| NX10-B12-02 отмена в очереди/prefill/генерации | DONE(мех.)/HOLD(K1) | test_02 (A освобождает свои аренды, общий kv-cache остаётся у B, B завершает; время<=бюджет, 1 наблюдатель). Измерение на живой генерации — HOLD |
| NX10-B12-03 опоздавший токен | DONE(мех.)/HOLD(K1) | test_03 (токен отброшен, 0 новых child, финал A не менялся, реконнект — та же квитанция, второго финала нет) |
| NX10-B12 (родитель) | HOLD(K1) | три результата есть на эмуляторе; полный критерий — на живом стенде двух диалогов |
| NX10-B06-01 исходные снимки | DONE | passk.make_tasks/save_inputs · test_01 (30 снимков, 30 эталонов, список разрешённых изменений) |
| NX10-B06-02 120 диалогов | DONE(стенд)/HOLD(K1) | passk.run_pass_k/report · test_02 (120 прогонов эмулятора, pilot_ok; 3/4 верных = 0 задач pass^4 при mean_pass1>=0.7). Пилот на живой модели ≥24/30 — HOLD до весов |
| NX10-B06-03 подмена одного финала | DONE | passk.replace_final · test_03 (3 верных из 4, pass^4=0) |
| NX10-B06 (родитель) | HOLD(K1) | ждёт B06-02 на живом агенте |
| NX10-B13-01 ключ + квитанция | DONE | ledger.OpLedger · test_four_crash_points (по K: состояние, SHA, receipt_id) |
| NX10-B13-02 4 точки сбоя, затем L | DONE | test_four_crash_points (до артефакта/после/после фиксации/после ответа: тот же SHA и ровно 1 эффект; L отдельно; verify по хешу на диске) |
| NX10-B13-03 потерянный ответ / неизвестный исход | DONE | test_lost_reply_after_save, test_unknown_external_goes_to_reconcile (счётчик не растёт; UNKNOWN -> сверка, слепой повтор запрещён) |
| NX10-B13 (родитель) | DONE(мех.) | три результата пройдены; подключение к реальным побочным эффектам сервиса — по месту использования |
| V10E-09-02 сверка ID с живой очередью | DONE(мех.)/HOLD(K1) | actions.reconcile_queue/apply_package · test_0902 (collision, нет parent, устаревшая ревизия, повтор, частичный отказ -> откат, чужие задачи не тронуты). Чтение state/tasks/UNIFIED_TASKS.json на узле — HOLD (сервер) |
| V10E-13-01 паспорт состояния | DONE(мех.)/HOLD(K1) | passport.Passport/pick_executor_by_ram · test_1301_* (остановленный сервис при «установлено»: что поменялось и когда, UNAVAILABLE, перестройка маршрута, новая проба). Сбор реальных устройств/квот на узле — HOLD |
| V10E-13-02 выбор способности | DONE(мех.) | passport.choose_capability/needs_council · test_1302 |
| V10E-13-03 самоподключение с полномочиями | DONE(мех.) | passport.Connector · test_1303 (разрешённый — сам; отозвано/деньги/публикация — HOLD, 0 эффектов, продолжение сохранено; повтор без 2-го ресурса; секрет только ссылкой) |
| V10E-13-04 проба и резерв | DONE(мех.) | passport.probe_and_route · test_1304 (200+пустой файл -> резерв; оба недоступны -> пробел и аренда освобождена) |
| V10E-13-05 непрерывность замысла | DONE(мех.) | passport.Intent · test_1305 (отзыв источника, новый срок, рестарт -> та же задача, ровно один итог, s2 отсутствует, отчёт «где продолжено») |

Не закрыто в P0 (нужны живые веса/сервер): родители B12/B06 целиком; пилоты на живой модели; K1-проверка SVD на реальных NLI/fuser (NX10-SVD-04 уже HOLD в svod.py).

---
## P1 (40 ID code_razum), кодер A — второй заход
Те же статусы. Обучение не затрагивалось; все тесты — синтетика, без весов. Запуск: `cd deploy/razum/tests && python3 -m pytest -q` (113 тестов).

| ID | Статус | Где / тест |
|---|---|---|
| NX10-RZN-003 различающий тест | DONE | reasoning2.pick_test · test_canon_p1_reasoning::test_003 (B, {0:H1,1:H2}; бюджет 1 — «неразличимы», потрачено 0) |
| NX10-RZN-004 минимальный конфликт | DONE | reasoning2.min_conflicts · test_004 ({A,B}; снятие A -> 3, B -> 5; контрпример B: x≤5 -> допустимо, 5; строгие неравенства) |
| NX10-RZN-008 смена смещения часов | DONE | reasoning2.duration · test_008 (3600 с, UTC 00:30→01:30; без смещений — UNDEFINED) |
| NX10-RZN-010 допуск и порог | DONE | reasoning2.interval_check · test_010 ([1,47;1,53]: 1,50 не определено, 1,54 выполнено, 1,46 нарушено) |
| NX10-RZN-011 разворот после группировки | DONE | reasoning2.standardize · test_011 (36%/74%; 60%/50%, +10 п.п., разворот; без весов — «условно») |
| NX10-RZN-012 наблюдение vs do() | DONE | reasoning2.scm_query/do_from_data · test_012 (1 и 1/2; по парам без уравнений — UNDEFINED) |
| NX10-RZN-016 minimax-regret | DONE | reasoning2.regret_choice · test_016 (A=(0,3), B=(3,0) ничья; B(S1)=4 -> только B; expected без вероятностей — UNDEFINED) |
| NX10-RZN-021 перестановка условий | DONE (узкая грамматика RU/ES) | reasoning2.remaining_length · test_021 (2,7 м/270 см в обеих; 0,03 м -> 2,97 м). Свободный текст — на модели, HOLD(K1) |
| NX10-RZN-022 ложная предпосылка | DONE | reasoning2.check_premise · test_022 (B на 3 меньше, 21, причина неизвестна; без A — только B=9 и запрос A) |
| NX10-RZN-002 происхождение по диапазону | DONE | reasoning2.span_roots · test_002 (42 -> {A}; 48 -> {B}; 0,7 мин — не новый замер; усреднения нет) |
| V10E-04-01 две шкалы | DONE(мех.)/HOLD(K1) | svod_ext.arbitrate · test_0401 (шкалы раздельно с версиями; длинный ответ с неверным числом — контрпример+ссылка, ниже; перестановка входа не меняет победителя; SHA и счётчики вызовов). Живые Skywork/PairRM/bge-reranker — HOLD |
| V10E-04-02 противоречия RU/ES | DONE(мех.)/HOLD(K1) | svod_ext.nli_verdict/eval_nli · test_0402 (высокий entailment при 5 мг vs 5 г -> к источнику; UNKNOWN≠CONTRADICTED; отчёт по языку/классу). Живой mDeBERTa — HOLD |
| V10E-04-03 дедуп и происхождение | DONE | svod_ext.dedup/ScopedCache · test_0403 (4 перепечатки = 1 основание; отрицание и исключение видимы; кэш по проекту/правам/версии) |
| V10E-04-04 доказательство весов | DONE(мех. офлайн)/HOLD(K1) | svod_ext.weights_manifest/StageRun/n_pairs/sample_vs_full · test_0404 (поимённо недостающее, fallback verified=False, 10 пар из 5). Проверка каталога models/svod, Transformers-сервис, CPU/GPU, 2-я копия — HOLD (сервер/GPU) |
| V10E-04-05 карточка, GenFuser/Best-of | DONE(мех.)/HOLD(K1) | svod_ext.card_missing/build_final/ablate · test_0405 (новое число 99 заблокировано, оговорка сохранена, дубли = один, абляции различимы; GenFuser = pending: нет verified weight). Сравнение top-1/rank+extract/rank+GenFuser на скрытом корпусе — HOLD |
| V10E-04-07 self-refine | DONE | svod_ext.RefineDriver · test_0407 (потолок/дедлайн/«нет прироста» с остатком; дата -> пересчёт зависимого; пределы frozen, смена инструкции игнорируется; запрещённое действие — отказ) |
| V10E-07-01 профили и волны | DONE(мех.)/HOLD(K1) | council_events.wave_plan/Budget · test_0701 (3×1, 3×5, 5×7 по канону 1–2…12, 5×12, MAX 12+доп. после этапа 10 только с названным вопросом; отдельные счётчики). Раскладка «Глубокий» — выведена, в каноне не задана. Живой /council — HOLD |
| V10E-07-02 события и 27 испытаний | DONE(мех.)/HOLD(K1) | council_events.EventLog/TestCatalog · test_0702 (sequence растёт; Last-Event-ID — только недостающее; повтор не плодит ответ/экспертизу; STOP). Список 27 ID из вечернего отчёта в репозитории отсутствует -> каталог принимает записи, пропуск ≠ успех; сами ID — HOLD (нужен отчёт владельца) |
| V10E-05-01 держатель «Я» | DONE(мех.)/HOLD(K1) | selfcore.SelfCore/no_training_audit · test_0501 (атомарная запись, ожидаемая версия, журнал отмены, последняя целая копия, отзыв до ответа, устаревшее = пробел, TTL, аудит 0 trainer jobs/хешей). Физический 7B/14B-1M, профили 32K–1M, замеры — HOLD |
| V10E-09-01 пакет и DAG | DONE(мех.)/HOLD(сервер) | planner.Planner/PortStatus · test_0901 (один package_id на повтор; цикл отклонён; зависимость до допуска; статус порта по хосту+версии; рестарт не дублирует запуск). Реальные :8777/:8104 — HOLD |
| NX10-P02, -01, -02, -03 | DONE | depgraph.Case · test_canon_p1_self_dep (5 док/20 тезисов/4 ответа; прямые+транзитивные; парафраз = 0 пересмотров и 0 чтений; выборочный == полный, читает меньше; отзыв: текст скрыт и в старых ответах, чужой проект — отказ) |
| NX10-B01, -01, -02, -03 | DONE(стенд)/HOLD(K1) | evals.make_b01/b01_report · test_b01 (60=48+12; разрыв, Уилсон, ≥10/12 воздержаний; недостижимый потолок при need>5; «оба слабы — поиск не причина»). Прогон на LongMemEval-S и живой модели — HOLD |
| NX10-B02, -01, -02, -03 | DONE(стенд)/HOLD(K1) | evals.make_journals/b02_run/drop_cause_turn · test_b02 (20 журналов RU/ES по 6–8, 100 вопросов, macro-F1≥0,85, 0 выдуманных из 20; удаление реплики-причины -> ORDER). Эталонный классификатор — код, не модель; результат модели — HOLD |
| NX10-B03, -01, -02, -03 | DONE(стенд)/HOLD(K1) | evals.effective_length/fits · test_b03 (окно по худшей категории; провал 64K + успех 128K -> окно 16K, пропуск отмечен; скрытая обрезка отдельно). Генератор RULER v1 и прогон на модели — HOLD |
| NX10-B05, -01, -02, -03 | DONE(стенд)/HOLD(K1) | evals.make_dossiers/b05_score · test_b05 (30 досье = 150 фактов; 5 мг -> 5 г = критическая ошибка; короткий ответ — низкая полнота; чужая дата). Сравнение свода и одиночного тела на модели — HOLD |

### Доводка P0-родителей (офлайн-часть) — tests/test_canon_p1_b12_b06_b13.py
- **B12**: cancel.Coordinator.disconnect (отсоединение клиента ≠ отмена: NOT_CANCELLED, исполнители не освобождены), .table, .gap; тест на council_bridge.run с двумя диалогами (отменённый — «cancelled», без final; соседний — final). Живая очередь llama-server/prefill и замер на реальной генерации — HOLD(K1).
- **B06**: passk.full_report (Уилсон, разбор по видам, `live=False` -> «HOLD(K1): эмулятор» и accepted=False), check_task_set. Пилот ≥24/30 на живом агенте — HOLD(K1).
- **B13**: ledger.OpLedger.recover (хеш на диске, CORRUPT/UNKNOWN после рестарта) и write_file (реальный файловый эффект под ключом, один эффект, восстановление удалённого файла, CONFLICT).

### Подключение в сервис (razum_service.py, бэкап razum_service.py.bak_canonP1, не в git)
`GET /canon/status` (модули + сверка ledger), `POST /canon/ledger` (идемпотентная запись по ключу), `POST /canon/guard` (сухой прогон Guard.check, 0 эффектов); импорты ленивые — сбой даёт HOLD, провенанс/свод/память/selfwork/brain_boot не затронуты. Тест: TWire. **Не подключено (риск)**: Guard в исполнитель selfwork и ledger в побочные эффекты selfwork; passport и reasoning/reasoning2 в smart_chat — оставлены библиотеками (нужна отдельная правка с живой проверкой; smart_chat не менялся).

### HOLD (общее)
Живые веса (mDeBERTa, bge-m3/reranker, Skywork/PairRM, GenFuser, 7B/14B-1M держатель), GPU/сервер (:8777/:8104, очередь, UNIFIED_TASKS.json), реальный /council, пилоты на живой модели, внешние бенчмарки (LongMemEval-S, RULER v1, LoCoMo), 27 ID вечернего отчёта.
