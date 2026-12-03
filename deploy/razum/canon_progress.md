# canon_progress — кодер A (разум), P0 code_razum канона v10

Статусы: **DONE** = критерий закрытия + контрпроверка пройдены локальным тестом на синтетике (веса не нужны);
**DONE(мех.)/HOLD(K1)** = механизм и тест готовы, но живая приёмка требует весов/GPU/сервера — не выдумана.
Обучение не затрагивалось. Запуск: `cd deploy/razum/tests && python3 -m pytest -q` (81 тест).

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
