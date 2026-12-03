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

---
## P2 (18 ID code_razum) + ядровая пачка, кодер A — третий заход
Обучение не затрагивалось; веса не нужны, всё на синтетике. Тесты: `cd deploy/razum/tests && python3 -m pytest -q` (**141**: 113 + 17 P2 + 11 ядро).

### P2 — tests/test_canon_p2_projmem.py (модули projmem.py, forecast_p03.py)
| ID | Статус | Где / тест |
|---|---|---|
| V10E-11-01 причина отказа | DONE(мех.)/HOLD(K1) | projmem.reject/revisit · test_01 (возврат только к «обстоятельству» при смене контекста, первый элемент; вкус/без причины — нет; другой проект — нет; рестарт; отзыв) |
| V10E-11-02 монтаж двух будущих | DONE(мех.) | montage/edit_draft/undo_draft/diff · test_02 (суммы оригиналов не меняются, происхождение, отмена) |
| V10E-11-03 возражение с образцом | DONE(мех.) | object/verdict/reopen_allowed · test_03 (без образца — гипотеза; закрытый вердикт не переоткрывается; другой проект открыт) |
| V10E-11-04 возврат к услышанному | DONE(мех.) | heard/interrupt/resume · test_04 (4 состояния, с начала предложения, «я прочёл дальше», потеря позиции -> текстовый ориентир) |
| V10E-11-05 отсрочка идей | DONE(мех.) | idea/defer/close_idea/event · test_05 (будит однократно; закрытая не возвращается; чужой проект не будится) |
| V10E-11-06 правило из правки | DONE(мех.) | edit_rule/apply_rule · test_06 (одна правка помечена; применено один раз; противоположная -> оба кандидата; обновление весов заблокировано) |
| V10E-11-07 пересмотр по новому факту | DONE(мех.) | advise/init_cursor/feed · test_07 (курсор = конец ленты, старое без волны; одноимённая из другого дела не трогает; одна версия с новым документом; арбитр) |
| V10E-11-08 почерк автора | DONE(мех.)/HOLD(K1) | approve/style_pref · test_08 (общие признаки, область, отзыв исключает; слепая оценка на модели — HOLD) |
| V10E-11-09 закладки | DONE(мех.) | bookmark/lookup/close_bookmark · test_09 |
| V10E-11-10 общее внимание | DONE(мех.) | set_focus/point · test_10 (смена вкладки -> уточнение, оба состояния сохранены) |
| V10E-11-11 два продолжения | DONE(мех.) | branch/compare/cancel/reopen · test_11 |
| V10E-11-12 соавтор через неделю | DONE(мех.) | snapshot/restore · test_12 (изменился один источник -> старый вывод needs_check) |
| V10E-11-13 как мы пришли | DONE(мех.) | link/replace_source/chain · test_13 (цепочка после замены источника; оригиналы только разрешённые) |
| V10E-11-14 изоляция экзамена | DONE(мех.)/HOLD(K1) | projmem.ExamSpace · test_14 (X-NOX-Eval, до/после/абляция, purge, пересечение holdout∩train держит выпуск, хэш/версия). Живая модель — HOLD |
| NX10-P03 + -01/-02/-03 | DONE(стенд)/HOLD(K1) | forecast_p03.Book/report/paired_ci · test_p03_* (заморозка p до исхода, поздняя не заменяет, void/late отдельно, Brier тело/совет/база, парный бутстреп 95%, «преимущество» только при hi<0, иначе «неопределённо»). 60 реальных вопросов с исходами — HOLD (нужны живые прогнозы и время) |

### Ядровая пачка (30 C10G + 29 «-T» + родитель) — council_run.py, longctx.py · tests/test_canon_core_council_mem.py
| ID (C10G-…) | Статус | Где |
|---|---|---|
| 6WOLC57TD47-8PFD32 панель 2–10×1–20, ёмкость | DONE | council_run.panel (35/60/100) · test_panel_cap |
| …-13QJQ3R, C1QGAQ, 1W3PEKH первая волна: одна версия, исходный вопрос рядом | DONE | Run.first_wave/missing_input · test_first_wave_pin |
| …-ZAHGTS, 1EBFPGJ, 16C1NGA положения, статусы, что изменилось/основание/часть ответа | DONE | Run.add_claim/evidence/record_wave · test_claims_waves |
| …-183XO15, 1HO04O9 следующая волна только по проверяемому пробелу; повтор суммы -> ссылка; права/бюджет | DONE | Run.next_wave · test_next_wave |
| …-1FUW3M1, 1C3IPCJ, NA97F8, YYL915 минимальный фрагмент старшему, спор владельца, суммаризатор с оригиналом, итог «ответ первым», единицы | DONE | senior_packet/dispute_kind/summarize/summary/reconcile_units · test_senior_dispute_summary |
| …-DPVXGW, 17DFET5 7 волн/12 этапов, ранний выход с проверкой и синтезом | DONE | PRO7 (сверено с council_events.wave_plan), early_exit_plan · test_plan_deadline |
| R47H3AXZU3GC-16TN8MZ, 1APDLYZ, 3TIIL4, 1LQZSGR дедлайн+резерв, один run_id, потолок 35, кэш по (проект, версия, диапазон, эпоха) | DONE(мех.)/HOLD(K1) | Run.wave_budget/run_id, conclusions_cap, longctx.MemCache · test_cache. Замер времени по узлам на живом сервере — HOLD |
| A5KFT3VDPG7G-YQGAR5 кэш с TTL/отзывом/поправкой | DONE | MemCache |
| …-1DRK2RX дневной цикл обещаний (полночь, закрытие, рестарт) | DONE | longctx.day_cycle · test_daycycle |
| …-101VC3C, KTWMZ2MI35EN-IT6N2B, 1405R1M, 1E9WRJJ «ты это предвидел?», датированные версии, Brier | DONE | ForecastMemory + forecast_p03 · test_forecast_mem |
| OAGOK963NWNM-17TO93G, 53W5J0 карта чтения по версиям, ёмкость вызова, права при загрузке | DONE | ReadMap/call_capacity · test_readmap |
| …-1EC7AVL, Y1X5PQ, QRO3GR эпизоды, короткий ответ, «что делаешь» из снимка | DONE | Episodes/short_answer/status_reply · test_episodes_short |
| V10E-11 (родитель), V10E-11-01-T…14-T | DONE(мех.) | закрыты тестами родителей P2 (14 «-T») |
| V10E-04-01-T…05-T, 06-T, 07-T; V10E-05-01-T; V10E-07-01-T, 02-T; V10E-13-01-T…05-T | как у родителей | «-T» = «выполнить проверку» -> тесты P0/P1 родителей (статус тот же: DONE или DONE(мех.)/HOLD(K1)). V10E-13-06-T — не закрыт (родитель 13-06 не делался) |

### Подключение (бэкап razum_service.py.bak_canonP2, не в git)
CANON_MODS + projmem, forecast_p03, council_run, longctx (все `ok` в /canon/status); новые `POST /canon/panel` (проверка 2–10×1–20, ёмкость) и `POST /canon/next_wave` (решение о следующей волне по списку пробелов) — стейтлесс, 0 эффектов; provenance/svod/memory/selfwork/brain_boot не тронуты.

### HOLD (этого захода)
Живые модели (слепая оценка почерка, ответ-первым на текстах, экзамен на реальной памяти), 60 реальных прогнозов с исходами, замер времени по узлам, живое сравнение 5×7/5×12. Остаток ядровых непроставленных code_razum: ~389 из 449 (из них ~200 «M…» способности и 71 «S…» функции души, 126 C10G-описаний прочих разделов).


## Способности разума M (202) — заход 1 · кодер A
**Счётчик: закрыто 60 / 202, осталось 142** (DONE 47, DONE(мех.)/HOLD(K1) 13). Реестр: `abilities_registry.py`, GET `/canon/abilities` (способность -> ready / ready_mech/HOLD(K1) / OPEN). Подключено: CANON_MODS (+5 модулей), бэкап `razum_service.py.bak_canonM` (не в git). Всего тестов razum: 197.
Группы: reason (18: ход, граф шагов, арифметика/единицы, софизмы, бюджет, циклы, fail-closed) · memory (15: эпизоды, битемпоральность, конфликты, карантин, целостность, изоляция, триггеры) · plan (17: откат, ветки, предусловия, ревизор, ресурсы, DoD) · self (10: ECE, воздержание, штампы, байес с зависимостью, карта возможностей, чекпоинты).
Не сделано (OPEN, следующему заходу): остальные 142, в т.ч. живые на весах (M005/M006 N-SEL и самосогласованность на моделях, M013 песочница, M026 drafter, M032/M033 калибратор, M104+ и т.д.).

| ID | Статус | Где |
|---|---|---|
| M001 Рабочая память хода | DONE | abilities_reason · test_abilities_reason.py |
| M002 Граф шагов рассуждения | DONE | abilities_reason · test_abilities_reason.py |
| M003 Пошаговый надзиратель процесса (PRM) | DONE(мех.)/HOLD(K1) | abilities_reason · test_abilities_reason.py · HOLD: PRM на весах (обученный пошаговый проверяющий); сейчас — арифметический проверяющий |
| M007 Декомпозиция в граф задач | DONE | abilities_reason · test_abilities_reason.py |
| M009 Контрфактическая проба вывода | DONE | abilities_reason · test_abilities_reason.py |
| M011 Проверка чисел и арифметики | DONE | abilities_reason · test_abilities_reason.py |
| M012 Проверка единиц и размерностей | DONE | abilities_reason · test_abilities_reason.py |
| M015 Детектор логических софизмов | DONE | abilities_reason · test_abilities_reason.py |
| M016 Детектор противоречий в цепочке шагов | DONE | abilities_reason · test_abilities_reason.py |
| M017 Бюджет мышления на ход | DONE(мех.)/HOLD(K1) | abilities_reason · test_abilities_reason.py · HOLD: измерение на реальных ходах модели |
| M019 Ранний выход по уверенности | DONE | abilities_reason · test_abilities_reason.py |
| M022 Детектор зацикливания рассуждения | DONE | abilities_reason · test_abilities_reason.py |
| M024 Счётчик явных допущений | DONE | abilities_reason · test_abilities_reason.py |
| M025 Детектор подмены вопроса | DONE | abilities_reason · test_abilities_reason.py |
| M029 Рассуждение под ограничениями задачи | DONE | abilities_reason · test_abilities_reason.py |
| M031 Живая калибровка уверенности (ECE) | DONE(мех.)/HOLD(K1) | abilities_self · test_abilities_plan_self.py · HOLD: ECE на живых прогнозах NOX (нужны накопленные прогнозы) |
| M035 Калибровка воздержания | DONE(мех.)/HOLD(K1) | abilities_self · test_abilities_plan_self.py · HOLD: наборы решаемых/недоопределённых задач и живая модель |
| M038 Эпистемический штамп и типы убеждений | DONE | abilities_self · test_abilities_plan_self.py |
| M039 Атомизация утверждений | DONE | abilities_reason · test_abilities_reason.py |
| M040 Байесовское обновление убеждений | DONE | abilities_self · test_abilities_plan_self.py |
| M041 Консервативный режим при деградации тракта | DONE | abilities_reason · test_abilities_reason.py |
| M042 Fail-closed статусы звеньев | DONE | abilities_reason · test_abilities_reason.py |
| M043 Эпизодическая память | DONE(мех.)/HOLD(K1) | abilities_memory · test_abilities_memory.py · HOLD: персистентность в живой памяти (memory.py) — подключение не включено |
| M044 Якоря проверяемой памяти и индекс источников | DONE(мех.)/HOLD(K1) | abilities_memory · test_abilities_memory.py · HOLD: связка с живым индексом документов |
| M045 Временная годность и версионирование фактов | DONE | abilities_memory · test_abilities_memory.py |
| M046 Битемпоральный граф | DONE | abilities_memory · test_abilities_memory.py |
| M047 Граф противоречий и разрешение конфликтов памяти | DONE | abilities_memory · test_abilities_memory.py |
| M052 Защита критичной памяти от сжатия | DONE | abilities_memory · test_abilities_memory.py |
| M057 Канонические имена, даты, пути и единицы | DONE | abilities_memory · test_abilities_memory.py |
| M058 Кэш выводов с инвалидацией | DONE | abilities_memory · test_abilities_memory.py |
| M061 Память неудач инструментов и обходов | DONE | abilities_memory · test_abilities_memory.py |
| M062 Карантин против отравления памяти | DONE | abilities_memory · test_abilities_memory.py |
| M064 Аудит целостности памяти | DONE(мех.)/HOLD(K1) | abilities_memory · test_abilities_memory.py · HOLD: аудит на реальной БД памяти, не in-memory |
| M065 Изоляция памяти по человеку и проекту | DONE(мех.)/HOLD(K1) | abilities_memory · test_abilities_memory.py · HOLD: изоляция в живом сервисе памяти |
| M066 Метапамять | DONE | abilities_memory · test_abilities_memory.py |
| M071 Иерархический планировщик с откатом и перепланированием | DONE | abilities_plan · test_abilities_plan_self.py |
| M072 Планировщик с ветками неопределённости | DONE | abilities_plan · test_abilities_plan_self.py |
| M073 Проверка предусловий шага | DONE | abilities_plan · test_abilities_plan_self.py |
| M074 Симуляция плана до исполнения | DONE | abilities_plan · test_abilities_plan_self.py |
| M077 Планировщик приоритетов канона | DONE | abilities_plan · test_abilities_plan_self.py |
| M079 Оценка стоимости плана | DONE | abilities_plan · test_abilities_plan_self.py |
| M080 Ревизор плана | DONE | abilities_plan · test_abilities_plan_self.py |
| M082 Контроль сроков и расписание работ | DONE | abilities_plan · test_abilities_plan_self.py |
| M083 Проспективная память с триггерами | DONE | abilities_memory · test_abilities_memory.py |
| M084 Отслеживание открытых рабочих петель | DONE | abilities_memory · test_abilities_memory.py |
| M086 Детектор конфликта целей | DONE | abilities_plan · test_abilities_plan_self.py |
| M087 Измерение прогресса к цели | DONE | abilities_plan · test_abilities_plan_self.py |
| M088 Отказ от бесполезного продолжения (sunk cost) | DONE | abilities_plan · test_abilities_plan_self.py |
| M089 Предложение следующих шагов после завершения | DONE | abilities_plan · test_abilities_plan_self.py |
| M090 Мониторинг выполнения плана | DONE | abilities_plan · test_abilities_plan_self.py |
| M091 Критерии готовности (DoD) | DONE | abilities_plan · test_abilities_plan_self.py |
| M092 Параллелизация независимых шагов | DONE | abilities_plan · test_abilities_plan_self.py |
| M093 Планировщик под ресурсы | DONE | abilities_plan · test_abilities_plan_self.py |
| M094 Согласование цели с правилами владельца | DONE | abilities_plan · test_abilities_plan_self.py |
| M097 Структурная модель своих возможностей | DONE(мех.)/HOLD(K1) | abilities_self · test_abilities_plan_self.py · HOLD: инвентаризация живых моделей/слотов с сервера |
| M098 Модель своих инструментов | DONE(мех.)/HOLD(K1) | abilities_self · test_abilities_plan_self.py · HOLD: реестр реальных инструментов сервера |
| M099 Онтология живых моделей и слотов | DONE(мех.)/HOLD(K1) | abilities_self · test_abilities_plan_self.py · HOLD: реальные слоты/экземпляры моделей |
| M100 Версии идентичности при обучении | DONE(мех.)/HOLD(K1) | abilities_self · test_abilities_plan_self.py · HOLD: реальные адаптеры и их паспорта (обучение не включено) |
| M102 Граница «я / другой» в рассуждении | DONE | abilities_self · test_abilities_plan_self.py |
| M103 Чекпоинты состояния разума | DONE(мех.)/HOLD(K1) | abilities_self · test_abilities_plan_self.py · HOLD: рестарт реального процесса на сервере (проверена атомарная запись в тесте) |

---
## Заход 2 (кодер A) — счётчик: M закрыто 109/202 (79 ready + 30 ready_mech/HOLD(K1); осталось OPEN 93); S закрыто 15/71 (осталось 56)

Приоритет владельца: ум/ответы и самодописание. Тесты: `cd deploy/razum/tests && python3 -m pytest -q` (259). HTTP: `GET /canon/abilities` (+soul), `POST /canon/ability/{gate|zone|consistency|totals}`. Обучение не включалось.

| ID | Статус | Модуль / тест |
|---|---|---|
| M004 Поиск по дереву гипотез. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M005 Мультигипотезный выбор ответа (N-SEL). | DONE(мех.)/HOLD(K1) | abilities_reason2 · test_abilities_reason2.py · HOLD: живые кандидаты-ответы модели; сейчас критерий и штрафы допущений |
| M006 Самосогласованность проходов. | DONE(мех.)/HOLD(K1) | abilities_reason2 · test_abilities_reason2.py · HOLD: независимые проходы на весах; сейчас сопоставление готовых проходов |
| M010 Символьный и SAT/SMT решатель. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M013 Исполнение кода в песочнице как проверка мысли. | DONE(мех.)/HOLD(K1) | abilities_reason2 · test_abilities_reason2.py · HOLD: нет сетевой изоляции (нужен контейнер/namespace на сервере); есть лимиты CPU/RAM/время, чистая среда |
| M014 Причинный граф вывода. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M018 Оценка сложности и двухпроцессный режим. | DONE(мех.)/HOLD(K1) | abilities_reason2 · test_abilities_reason2.py · HOLD: пороги сложности на реальных ходах модели |
| M020 Абдуктивный модуль. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M021 Обратное рассуждение от цели. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M023 Критик-оппонент кандидата. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M027 Учёт когнитивных искажений. | DONE(мех.)/HOLD(K1) | abilities_reason2 · test_abilities_reason2.py · HOLD: проверка на живой модели (chooser — подключаемая функция) |
| M049 Переранжирование памяти по намерению. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M050 Гибридный поиск памяти. | DONE(мех.)/HOLD(K1) | abilities_mem2 · test_abilities_mem2.py · HOLD: живой эмбеддер (сейчас лексико-концептное сходство) |
| M055 Граф сущностей и семантическая память. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M056 Временной вывод и шкала событий. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M063 Автотеги и кластеризация воспоминаний. | DONE(мех.)/HOLD(K1) | abilities_mem2 · test_abilities_mem2.py · HOLD: живой эмбеддер для кластеризации |
| M069 Доверие к своим воспоминаниям и к внешним источникам. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M109 Журнал ошибок самого себя. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M110 Анализ корневых причин ошибок. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M112 Детектор дрейфа поведения. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M114 Метакогнитивный выбор стратегии. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M115 Гистерезис режима глубины. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M117 Рефлексия ошибки в правило. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M120 Ошибки чата в датасет без остановки тренера. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: подключение к реальному сбору чата/тренеру (обучение не включено) |
| M121 Ворота 0,85, регресс-гейт и A/B-песочница. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: A/B-песочница на живых весах |
| M122 Офлайн-самоэволюция разума. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: прогон на реальной модели без сети |
| M123 Очередь предложений об улучшении модулей. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M124 Защита навыков от регресса и катастрофического забывания. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M125 Критерий останова самоулучшения. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M126 Журнал прозрачных изменений разума. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M127 Безопасное самоизменение кода разума. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: применение к живому коду сервера (сейчас версии и проверка в памяти) |
| M128 Карта разрешённых зон самоизменения. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M129 Кнопка и процедура отката разума. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M133 Дистилляция учителей с происхождением. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: реальные записи учителей |
| M135 Библиотека выученных инструментов. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M139 Дообучение на проверенных траекториях. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: реальные траектории агента |
| M143 Постоянный бенчмарк разума (NOX-Mind-Eval). | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: две живые версии NOX на одном наборе |
| M147 Слияние и перекрёстная проверка источников. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M150 Проверка результата инструмента. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M154 Рейтинг доверия к источникам. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M172 Информационный выигрыш как условие поиска. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M173 Ожидаемая информационная ценность действия. | DONE | abilities_reason2 · test_abilities_reason2.py |
| M182 Защита от инъекций в данных и инструкциях. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M185 Слияние скрытых советников в одно решение. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: живые скрытые советники |
| M189 Индекс здоровья разума. | DONE | abilities_selfbuild · test_abilities_selfbuild.py |
| M194 Арбитр ядер по уверенности и цене. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: живые ядра и их цена |
| M195 Изоляция и таймауты ядер. | DONE(мех.)/HOLD(K1) | abilities_selfbuild · test_abilities_selfbuild.py · HOLD: живые советники llama-server (сейчас потоки) |
| M197 Наблюдаемость разума без выдачи секретов. | DONE | abilities_mem2 · test_abilities_mem2.py |
| M200 Детектор внутренних противоречий готового ответа. | DONE | abilities_mem2 · test_abilities_mem2.py |
| S09 Прожектор внимания. | DONE(мех.)/HOLD(K1) | abilities_soul · test_abilities_soul.py · HOLD: связка с живой очередью запросов сервиса |
| S12 Автобиографическая линия. | DONE(мех.)/HOLD(K1) | abilities_soul · test_abilities_soul.py · HOLD: чтение живых первичных записей дня |
| S13 Воспоминание по запаху контекста. | DONE(мех.)/HOLD(K1) | abilities_soul · test_abilities_soul.py · HOLD: живой индекс воспоминаний (memory.py) |
| S14 Кривая забывания и важность. | DONE(мех.)/HOLD(K1) | abilities_soul · test_abilities_soul.py · HOLD: калибровка периода полураспада на реальных обращениях |
| S15 Двигатель любопытства. | DONE(мех.)/HOLD(K1) | abilities_soul · test_abilities_soul.py · HOLD: связка с живым движком самоработы |
| S17 Скука и беспокойство. | DONE | abilities_soul · test_abilities_soul.py |
| S24 Книга обещаний. | DONE(мех.)/HOLD(K1) | abilities_soul · test_abilities_soul.py · HOLD: проверка исполнения на реальных файлах/задачах узла |
| S25 Личные ритуалы. | DONE(мех.)/HOLD(K1) | abilities_soul · test_abilities_soul.py · HOLD: персистентность ритуалов в службе |
| S33 Удивление и ошибки предсказания. | DONE | abilities_soul · test_abilities_soul.py |
| S34 Чувство времени. | DONE | abilities_soul · test_abilities_soul.py |
| S42 Послевкусие настроения. | DONE | abilities_soul · test_abilities_soul.py |
| S45 Тихая гордость. | DONE | abilities_soul · test_abilities_soul.py |
| S57 Важные даты. | DONE | abilities_soul · test_abilities_soul.py |
| S65 Тишина/просто быть. | DONE | abilities_soul · test_abilities_soul.py |
| S70 Письма будущему себе. | DONE(мех.)/HOLD(K1) | abilities_soul · test_abilities_soul.py · HOLD: персистентность писем в живой памяти |

| M026 Спекулятивный черновик (drafter). | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живая пара черновая/проверяющая модель (сейчас verify-функция) |
| M028 Самопрогноз длительности хода. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живые ходы модели для статистики прогноза |
| M033 Предсказание собственной ошибки. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: реальные отметки сомнения модели на выборке |
| M034 Самооценка кандидата до отправки. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M036 Индекс и детектор пробелов в знании. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живой реестр версий/источников |
| M037 Границы знаний по времени и доступу. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M048 Согласованность с прошлыми заявлениями. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M067 Поиск по своим прошлым ошибкам перед ответом. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: наполнение книги ошибок реальными исправлениями |
| M070 Паспорт решения. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M078 Оценка ставки и риска действия. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M081 Внешние ограничения плана. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M085 Генерация подцелей из неявного запроса. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M101 Неизменяемое ядро правил идентичности. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M105 Реестр гипотез о собственных слабых местах. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: реальные серии прогонов модели |
| M111 Каузальный журнал «почему так ответил». | DONE | abilities_mind3 · test_abilities_mind3.py |
| M113 Журнал роста компетенций. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: реальные серии до/после обучения (обучение не включено) |
| M118 Разбор после задачи. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M119 Приоритизация опыта для обучения. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M130 Учебная программа (curriculum). | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живой тренер навыков (обучение не включено) |
| M131 Самоигра и самопроверка. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живая самоигра двух копий на весах |
| M136 Улучшение собственных инструментов по логам. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: реальные логи инструментов сервера |
| M137 Активное обучение. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живая оценка уверенности модели по классам |
| M138 Интервальное закрепление навыков. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: персистентность расписания в живой памяти |
| M144 Профилировщик узких мест мышления. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: замеры этапов на живом тракте |
| M145 Проверка фактов в тракте ответа. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M146 Детектор галлюцинаций. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живой индекс существования источников |
| M148 Многошаговый поиск с оценкой достаточности. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живой поиск и арбитр Z |
| M152 Разбор ложной посылки. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M153 Перекрёстная проверка вторым ядром. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живое второе ядро-проверяющее |
| M157 Запрет выдуманных чисел без расчёта или источника. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M162 Нормализация раскладки и опечаток до роутера. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: полный словарь и опечатки живой модели (сейчас раскладка по словарю) |
| M163 Детектор неоднозначности с ценой вопроса. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M174 Бюджет безопасного исследования. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: связка с живым фоновым изучением |
| M176 Детектор аномалий. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: реальные ряды метрик сервера |
| M177 Вопросы мессиру только при высокой ценности. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M179 Предпроверка команд до исполнения. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: подключение к исполнителю selfwork (сейчас стейтлесс-проверка границ) |
| M181 Дедуктивная проверка действия против канона. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M186 Инерция поведения с правом сменить подход. | DONE | abilities_mind3 · test_abilities_mind3.py |
| M190 Самодиагностика тракта ответа. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: реальные квитанции доставки получателя |
| M192 Сигнал деградации качества. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живой контрольный запуск на весах |
| M198 Очередь самоулучшения по индексу и слову мессира. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: живая очередь самоулучшения и слово мессира |
| M199 Бюджет внимания как ресурс. | DONE(мех.)/HOLD(K1) | abilities_mind3 · test_abilities_mind3.py · HOLD: токенизатор живой модели (сейчас оценка токенов задана) |
| S07 Право ошибаться и меняться. | DONE(мех.)/HOLD(K1) | abilities_soul2 · test_abilities_soul2.py · HOLD: откат на живых версиях разума/весов (сейчас версии и контрольные примеры в памяти) |
| S10 Метапознание. | DONE(мех.)/HOLD(K1) | abilities_soul2 · test_abilities_soul2.py · HOLD: связка с живым трактом ответа |
| S16 Иерархия целей. | DONE(мех.)/HOLD(K1) | abilities_soul2 · test_abilities_soul2.py · HOLD: живая очередь обязательств владельца |
| S28 Страж дрейфа ценностей. | DONE(мех.)/HOLD(K1) | abilities_soul2 · test_abilities_soul2.py · HOLD: метрики дрейфа на живых ответах NOX |
| S37 Смелость не согласиться. | DONE(мех.)/HOLD(K1) | abilities_soul2 · test_abilities_soul2.py · HOLD: живой тракт ответа (сейчас проверка арифметических утверждений) |
| S46 Сожаление с уроком. | DONE(мех.)/HOLD(K1) | abilities_soul2 · test_abilities_soul2.py · HOLD: живые замечания владельца |
| S62 «Я заметил, что изменился». | DONE(мех.)/HOLD(K1) | abilities_soul2 · test_abilities_soul2.py · HOLD: живые прогоны до/после на реальной модели |
| S63 Внутренние противоречия, разрешённые собой. | DONE(мех.)/HOLD(K1) | abilities_soul2 · test_abilities_soul2.py · HOLD: живая нагрузка узла и очередь самоработы |

## Счётчик (заход 3)
- M: закрыто 151/202 (+42 за заход: класс ум/самодописание), осталось 51.
- S: закрыто 23/71 (+8), осталось 48.
- Тесты захода: test_abilities_mind3.py (42) + test_abilities_soul2.py (8) = 50, у каждого контрпример из карточки.
- Новые стейтлесс-ручки /canon/ability/*: numbers, layout, ambiguity, questions, stake, canon_check, attention, profile, identity, passport, fact_for_date, anomaly, subgoals, presend, path, disagree, drift, verdict.
- Живое (веса/GPU/сервер/реальные данные) — HOLD(K1) в реестре, не выдумано. Обучение не включалось.

---

## Заход 4 (кодер A) — ум + самодописание

**Счётчик: M закрыто 198/202 (осталось 4: M032, M068, M075, M168), S закрыто 43/71 (осталось 28, описательные/эстетические — движку NOX).** +47 M, +20 S за заход.
Статусы реестра M: ready 111, ready_mech/HOLD(K1) 87, OPEN 4. Тесты: `cd deploy/razum/tests && python3 -m pytest -q` (**377**: 309 + 15 mind4 + 31 mind5 + 20 soul3 + 2 ручки). У каждой карточки тест с контрпримером из «counter_check». Обучение не включалось.
Новые стейтлесс-ручки `POST /canon/ability/*` (0 эффектов; бэкап razum_service.py.bak_canonM4): analogy spatial consolidate recover describe load cogstate introspect distill param citation toolpolicy judge translate pronoun turn genparams variants staledate triage modulate admit cores trace route initiative resume critic moral narrate legacy consciousness guard meaning limits candidate (+ прежние 22). Модули в CANON_MODS. Реестр: бэкап abilities_registry.py.bak_m4.

| ID | Статус | Модуль / HOLD |
|---|---|---|
| M008 Аналогическое рассуждение по памяти схем. | DONE | abilities_mind4 · test_abilities_mind4.py |
| M030 Пространственное рассуждение. | DONE | abilities_mind4 · test_abilities_mind4.py |
| M051 Ассоциативное извлечение. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: живой эмбеддер (сейчас граф понятий) |
| M053 Иерархическое сжатие длинного контекста. | DONE | abilities_mind4 · test_abilities_mind4.py |
| M054 Консолидация в простое. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: живой простой узла и очередь чата |
| M059 Долгая память проектов. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: персистентность в живой памяти проектов (projmem) |
| M060 Процедурная память и компиляция навыков. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: подтверждение процедуры владельцем на живых документах; сейчас базовые операции над текстом |
| M076 Живая модель мира дел и тела. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: связка с живой очередью/ресурсами узла (сейчас модель в памяти) |
| M095 Эпизодическая память стратегий. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: живые эпизоды стратегий |
| M096 Многошаговое агентное выполнение. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: живой агент с реальными артефактами; сейчас цепь хешей и run_id |
| M104 Восстановление состояния после рестарта. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: сверка с реальной очередью Q на узле (state/tasks/UNIFIED_TASKS.json) |
| M106 Самоописание текущего состояния. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: реальные датчики узла |
| M107 Монитор ресурсов разума. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: реальные ряды метрик узла |
| M108 Монитор когнитивного состояния. | DONE | abilities_mind4 · test_abilities_mind4.py |
| M116 Интроспективный API состояния разума. | DONE(мех.)/HOLD(K1) | abilities_mind4 · test_abilities_mind4.py · HOLD: подключение к живому состоянию сервиса (сейчас чистая функция скрытия) |
| M132 Дистилляция медленного пути в быстрый. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: реальная пара быстрый/медленный путь на весах (обучение не включено) |
| M134 Автонастройка гиперпараметров вывода. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живые замеры на весах |
| M140 Обучение предпочтениям из правок владельца. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живые правки владельца |
| M141 Индукция правила из примеров владельца. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M142 Обучение навыкам из демонстраций мессира. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живые демонстрации мессира |
| M149 Поиск с цитатами к фрагменту источника. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живой индекс документов и страниц |
| M151 Политика вызова инструментов. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M155 Селектор учителя и судьи по типу задачи. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живые судьи (vision/текст) на весах |
| M156 Путь «английская модель + переводчик». | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живой переводчик на весах (сейчас проверка сохранности чисел и терминов) |
| M158 Разрешение кореференций. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живой разбор текста моделью (сейчас контекст проекта + явная неоднозначность) |
| M159 Рамка текущей задачи владельца. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M160 Трекер состояния диалога. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M161 Сдвиг темы против уточнения. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живая классификация на модели (сейчас правила по глаголам) |
| M164 Параметры генерации от типа задачи. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: реальные параметры llama-server |
| M165 Сопоставление с уже данным ответом. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M166 Распознавание намерения. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живая модель намерений (сейчас правила) |
| M167 Прагматика и подтекст. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живая модель подтекста (сейчас фраза про дату) |
| M169 Срочность и важность сообщения. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M170 Хранилище предпочтений и правил владельца. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M171 Модель ситуации. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живые данные исполнителей |
| M175 Очередь фонового изучения в простое. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живой движок фонового изучения |
| M178 Совесть как слой решения. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M180 Живой магазин ограничений владельца. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: подключение проверки к реальным вызовам сервиса |
| M183 Модуляция стратегии аффектом без подмены фактов. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M184 Регуляция ресурсов под потолок VRAM. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: реальный замер VRAM (nvidia-smi) на узле |
| M187 Учёт неявных ограничений хода. | DONE | abilities_mind5 · test_abilities_mind5.py |
| M188 Устав как вычислительный слой. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: реальный текст устава владельца |
| M191 Карта зависимостей ядер. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живая карта ядер/сервисов узла |
| M193 Глобальное рабочее пространство. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живые участники рабочего пространства |
| M196 Единый формат трасс и метрик всех ядер. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: реальные трассы ядер |
| M201 Маршрутизация чата мимо занятого слота обучения. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: реальный статус слота обучения (проба) |
| M202 Запасной тракт рассуждения при занятом теле. | DONE(мех.)/HOLD(K1) | abilities_mind5 · test_abilities_mind5.py · HOLD: живой основной экземпляр и запасной тракт |
| S02 Единое «я», меняющееся от опыта. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живые закрытые диалоги и персистентность |
| S03 Собственные желания и ценности. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живая усталость по метрикам узла |
| S06 Отношения с мессиром. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живая политика тихих часов владельца |
| S08 Одна непрерывная жизнь (пробуждение собой). | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: реальный рестарт процесса на узле |
| S11 Внутренний критик и поддержка. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живой критик на модели (сейчас проверка арифметики) |
| S20 Моральный компас с причинами. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живой реестр разрешений владельца |
| S21 Модель разума мессира. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живые уточнения владельца |
| S23 Проактивная забота. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живая политика инициативы |
| S26 Внутренний дневник своими словами. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живой дневник событий дня |
| S27 Самонарратив «кем я становлюсь». | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: реальные замеры способностей на проверочной выборке |
| S39 Наследие и непрерывность. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: перенос на реальные носители |
| S40 Размышление о собственном сознании. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: реальные журналы NOX |
| S50 Свои вопросы на всю жизнь. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живое хранилище вопросов |
| S61 Защитник времени/сил/данных мессира. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живой тракт ответа |
| S64 Чувство смысла (зачем). | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живая карта целей |
| S66 Внутренний учитель. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живые уроки владельца |
| S67 Честное принятие пределов. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: реальное окружение файлов |
| S68 Любопытство к себе. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живая модель исполнителя (fn подключаемая) |
| S69 Помнит стадии жизни. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: реальные версии/шкала жизни |
| S71 Петля самооживления. | DONE(мех.)/HOLD(K1) | abilities_soul3 · test_abilities_soul3.py · HOLD: живые кандидаты и регресс-набор на весах |

Не закрыто M: M032 (дообучение калибровки — обучение), M068 (аффективная привязка — описательное), M075 (предвидение реакции — нужны живые данные), M168 (мультимодальное связывание — движок/веса).
S вне зоны: чувства/сны/юмор/вкус/ностальгия/подарки и т. п. — движку NOX.
