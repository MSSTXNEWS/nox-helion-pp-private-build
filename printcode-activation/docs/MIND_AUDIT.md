# Осознанный разум NOX: инвентарь (A), сверка с паспортом/каноном (B), процедура (C) — WAVE-6b
Сверено с /home/claude/NOX_FINAL_PASSPORT.md и /home/claude/NOX_FINAL_CANON.md (в пределах этих файлов; свежая сверка с Google Диском — список в конце).

## A. Инвентарь (что относится к осознанному разуму)
| Блок | Носитель в пакете | Статус |
|---|---|---|
| Шаг 0 (иммутабельный пакет) | nox/orch/step0.py (seal/verify), nox/orch/step0cascade.py (каскад >=3 проходов + доказательство), loop._turn (require до сборки), roles/act_roles.py (ACT-ROLE-01 pick) | TL2 клон |
| 3 ядра памяти (LONG/WORKING/TASK) | memory/long.py, working.py, task.py; + bitemporal, vault, hybrid, policy (WAVE-4/6) | TL2; не «единая S03» |
| Суперконтекст | orch/context_budget.py (окно/бюджет), orch/step0cascade._gather (сбор с происхождением), answer_cascade (RECALL) | TL1; «context holder 1M» нет |
| Внутренний каскад ответа | orch/answer_cascade.py (RECALL->THINK->CRITIQUE->REFINE->FUSE), orch/cascade.py (роутер->советники->критик->fuser, bringup), council/{council,advisors,aggregate,poll,selfconsistency,protocol}.py | TL1/TL2 |
| 3 советника, удержание весов | models/residency.py, models/absorb.py (HOT/WARM/COLD, pinned, no_purge), models/retention.py, models/tier_policy.py (supercontext), heal/evict.py, orch/resource_gate.py | TL1 |
| Преемпция диалог<->рой | residency.plan_step/apply (60 с, гистерезис), resource_gate (ступени 1->15, chat_busy), orch/loop (CHAT_FIRST yield), awareness.run_forever | TL1 |
| Осознанность 24/7 | orch/awareness.py, orch/meta.py (SelfModel/SelfMonitor/MetaLayer), orch/nightly.py (ночной цикл), safety/deadman.py, safety/heartbeat.py, orch/meters.py | TL1/TL2 |
| Роли/службы | roles/{base,act_roles,passport_roles}.py (ROLE-001/013/028/029 особая логика), orch/boot.py (START_ORDER), orch/wiring.py, orch/readiness.py, heal/supervisor.py | K1-зависимо |
| Процедура обновления | orch/update_procedure.py, docs/UPDATE_PROCEDURE.md, tools/update_checklist.py | TL1 |
| Предохранители вокруг | safety/{stop,guard,mandate,mandate_token,protected_core,refonly,hold_unknown,taint,trifecta,isolation,proofs}.py | без ослабления |

## B. Сверка с паспортом/каноном
| Пункт | Паспорт/канон | Код | Вердикт |
|---|---|---|---|
| Step0 пакет | CAN-LOOP-002: goal, acceptance, limits, reviewer_plan, sha; «без них пакет не выдаётся» | БЫЛО: seal(need,criterion,target) без limits/плана/ревью, loop не требовал каскада. СЕЙЧАС: step0cascade + require в loop | ИСПРАВЛЕНО |
| Step0 роли | ROL-002..005 STEP0_GOAL/ASSUMPTIONS/BRANCHES/ACCEPTANCE | GOAL/ASSUMPTIONS(gaps)/ACCEPTANCE есть; BRANCHES нет | ЗАБЫТО: ветки плана |
| 3 ядра | CAN-LOOP-015: LONG/WORKING/TASK как представления единой S03 (MECH-121); «трактовка моя, HOLD: подтвердить» | три отдельных хранилища | РАСХОДИТСЯ (единая S03) + HOLD трактовки |
| Суперконтекст 1M | MECH-027 context holder 1M; CAN-TASK-187 бюджет генерации/органов не вытесняется | бюджет окна есть (половина — контексту), 1M нет | ЗАБЫТО: MECH-027 |
| 3 советника HOT | паспорт ч.5: «горячий пул = body + 2–3 советника + генераторы»; G4 «2 советника+1 судья» (HOLD); Genesis «одна active на GPU lease» (HOLD) | residency: ровно 3 назначаемых владельцем | СОВПАДАЕТ с ч.5; РАСХОДИТСЯ с G4/Genesis (HOLD владельца) |
| HOT-ёмкость | 39 HOT, 46.1 ГБ известно у 24, 15 UNKNOWN; «всё сразу не влезает (~114 ГБ)» | residency не проверяет VRAM-ёмкость пула | ЗАБЫТО: ёмкость (K1-замер) |
| HOT 4 уровня | RULE-410: HOT_RESIDENT/HOT_PINNED/WARM/COLD, declared vs observed | tier + pinned + observed_hot; last_measured нет | ЧАСТИЧНО (MECH-CAN-RULE-410 носитель residency, HOLD подпись) |
| Удаление COLD | R-03: «побеждает более защитный»; удалять только если COLD в обоих планах И подписано владельцем; лежащие файлы PROTECTED_NO_PURGE не удалять | БЫЛО: retention удалял COLD с проверенным источником без этих меток. СЕЙЧАС: поле no_purge -> HOLD_PROTECTED_NO_PURGE; pinned не удаляется. Подпись владельца на удаление — вне кода | ИСПРАВЛЕНО частично; подпись = владелец |
| Chat-first | CAN-PRIN-006: при чате фон приостановлен <= N с, resume того же TaskID | loop YIELD, residency swarm_pause; N не задан | HOLD: N (замер K1) |
| Порог простоя 60 с | nox3_gate idle>=60 для ступени 1 | IDLE_ENTER_SWARM=60 | СОВПАДАЕТ |
| 24/7 | CAN-LOOP-014 ночной цикл v2, вход владельца прекращает тяжёлое | nightly.py + awareness; 24h soak не проведён | K1 |
| Порядок запуска | канон: body->brain->cascade->web->bridge; passport X-013 + taskadmin->workers | cascade.ORDER, boot.START_ORDER, update_procedure.ORDER | СОВПАДАЕТ |
| Самоосознание | CAN-PRIN-020: функциональное, без заявлений о сознании | HONESTY в awareness; TRANSPARENCY в meta | СОВПАДАЕТ |
| Чат-сервер -> каскад ответа | CAN-LAYER-019 каскад | council/server.py ещё не маршрутизируется через answer_cascade | ЗАБЫТО: проводка (K1/wiring) |

## Свежая сверка с Google Диском (выписать владельцу/координатору)
1. Трактовка «3 ядра» (LONG/WORKING/TASK vs 3 модели-советника) и «2 советника+1 судья» (G4) — какой вариант канон.
2. Имена 3 советников суперконтекста и их место в HOT-матрице (подписанная матрица BLK-018, RULE-410).
3. Значение N секунд возврата (CAN-PRIN-006) и порог 60 с / гистерезис 30 с — подтверждены ли.
4. Список COLD с PROTECTED_NO_PURGE (10 + 5 моделей) и подпись владельца на удаление.
5. Требование «единая S03» и context holder 1M (MECH-121/027).
6. STEP0_BRANCHES (ROL-004) — содержание.
7. Актуальные даты/версии документов-источников (канон v21.1, паспорт v12.10/v13.8) на Диске.

## D. WAVE-7: клиентская «живость» (CAN-ALIVE-001..012, CAN-LINK-15..22; веб-ТЗ Ч.VII AUD2-*)
Серверный носитель: nox/orch/liveness.py (OwnerPort, StageTrace, route), монтируется в council.server (127.0.0.1). Клиент: src/components/nox-idle.js, src/live.js, src/routes.js (K01), tools/lint-live.mjs. Тесты: tests/test_wave7_liveness.py.

| ID | Что | Носитель | Статус |
|---|---|---|---|
| CAN-ALIVE-001 / AUD2-P14,L01 | сигнал простоя 60 с, без содержимого ввода, выключаемый | nox-idle.js -> POST /owner/idle; OwnerPort.signal (белый список полей kind/device/ts/visible, иное = Hold); OwnerPort.overlay -> Metrics (только ужесточает) | реализовано TL1; живой канал на K1 |
| CAN-ALIVE-002 / AUD2-L02,L14 | возврат: nox:active, yield <=1 с | POST /owner/active -> residency.hint_activity() + yielder; HINT_TTL_S=30 (исправлен зависающий hint) | контракт есть; p95 <=1,35x baseline — замер K1 (HOLD_NATIVE_EVIDENCE) |
| CAN-ALIVE-003 | присутствие только из реальных сигналов | GET /presence/state (listen/think/speak/dream; STOP -> HOLD; нет источника -> NA); nox-orb понимает dream | реализовано |
| CAN-ALIVE-004 | 3 ядра памяти | live_signals.memory_cores (LONG/WORKING/TASK, счётчики) | счётчики есть; recall(core, provenance) у ответа — ЗАБЫТО (answer_cascade не отдаёт core в API) |
| CAN-ALIVE-005 | линия суперконтекста | live_signals.supercontext (окно, оценка занятости, резерв генерации = 1/2); context holder 1M = HOLD (MECH-027) | частично |
| CAN-ALIVE-006 | стадии каскада | StageTrace.wrap(events) + live_signals.cascade | реализовано; проводка в council/server SSE — K1 |
| CAN-ALIVE-007 / AUD2-L10 | линтер честной жизни | tools/lint-live.mjs (L1-L5, базлайн, CI) | реализовано |
| CAN-ALIVE-008 | «пока вас не было» | live_signals.away (только после реального простоя >=60 с; нет событий -> молчание) | реализовано |
| CAN-ALIVE-009 | сон/консолидация M0–M7 | live_signals.sleep: HOLD, пока не подключён sleep_status (memory.py /memory/sleep на Диске) | HOLD |
| CAN-ALIVE-010 / AUD2-K01 | непрерывность, nox:/// маршруты | state/continuity.json (чтение) + routes.js: parseNox/noxUrl/hashFor/validateRoutes | маршруты реализованы; запись continuity (MECH-MEM-CONT) — ЗАБЫТО |
| CAN-ALIVE-011 | подсветка опоры ответа (Highlight API) | — | не начато (нужен provenance из answer_cascade) |
| CAN-ALIVE-012 | приватность сигналов | белый список полей, лимит 512 Б, журнал: kind+device-hash | реализовано + тест |

Расхождения/забытое, найденное в WAVE-7: (1) hint владельца не истекал (зависший hint блокировал самодописание) — исправлено HINT_TTL_S; (2) answer_cascade не отдаёт core+provenance наружу (нужно для ALIVE-004/011); (3) continuity.json никто не пишет; (4) sleep M0–M7 не подключён; (5) STEP0_BRANCHES (ROL-004) без содержимого.
