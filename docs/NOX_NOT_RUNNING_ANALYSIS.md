# NOX HELION: что НЕ поднято и НЕ запущено (глубокий список)

Дата анализа: 2026-12-05. Ветка `ops-activate`, HEAD `7e246d2` (в `docs/` изменений относительно `b688ffd`, где читались документы, нет).

Источники:
1. Картинка состояния 7 категорий `3fb042a1-image.png` (снимок 2026-12-04, 7 категорий: ДИСК 44, RAM 8, GPU 18, CPU 54, СКАЧАТЬ 39, ЗАПУСТИТЬ-скачанное 31, ЗАПУСТИТЬ-код-НОКС 21).
2. Репо `docs/`: `NOX_FULL_STATE_TABLE.md` (основная таблица состояния), `NOX_MASTER_REGISTRY.md`, `NOX_COMPUTE_ARCHITECTURE.md`, `NOX_EXEC_3_CODE.md`.
3. ПК-мост: `NOX/PCLINK/server/` на подключённом компьютере. Файлы: `up_status.txt` (снимок 2026-12-04T21:29:39Z), `all_up.txt`, `bringup*.txt`, `overnight.txt`, `poller.log`, `slotNN.txt`, `bridge_heartbeat.txt`. Папки `control_reports/` на мосту нет, файла `integrator_selfcode.txt` тоже нет.

Обозначения статусов: **ПОДНЯТА** (подтверждено live: LISTEN или health), **К ЗАПУСКУ**, **ДОКАЧАТЬ** (веса нет на диске), **В ОЧЕРЕДИ**, **НЕПРОВЕРЕНО** (не удалось сверить).

Важно: по live-снимку моста четыре системных сервиса уже слушают порты. Картинка и таблица репо помечают их «К запуску», это устаревшие данные. Ниже live-факт приоритетнее.

---

## Сводка (числами)

| Блок | Не поднято | Пояснение |
|---|---|---|
| A. Системные сервисы | 1 из 6 категории SVC (SVC-COUNCIL) + 7 FATAL + 10 прочих записей supervisor не в RUNNING | razum :8790, gateway :8793, тело :8104, веб :8080 подняты по live |
| B. Скачанные, не запущены | 16 позиций категории 6 (15 ROLE-групп + DL-067) | 9 CPU-служб :8301–8309 подняты; health показывает большинство ролей ACTIVE, это расходится с таблицей |
| C. Код, написанный НОКС, не запущен | 21 позиция категории 7 | Все NOX-001…011 и посевы в стейджинге, `applied=false`; интеграция ждёт проверки |
| D. ДОКАЧАТЬ и решения владельца | ДОКАЧАТЬ 45 (83.2 ГБ, из них 1 gated) + 8 по согласию (134.8 ГБ) + 13 «резерв/устар.» + 1 не нужно (gpt-oss-120b, 63 ГБ) + немапнутые веса 7.1 ГБ + 3 RAM-резидента вне карты | Часть ДОКАЧАТЬ одновременно «резерв/устар.», поэтому не суммируется |

---

## A. Системные сервисы: не подняты или сбоят

| ID | Роль / назначение | Текущий статус | Что нужно поднять | Блокер |
|---|---|---|---|---|
| SVC-COUNCIL | Каскад и совет (llama-swap, GPU-тир по запросу) | **НЕ ПОДНЯТ.** `nox_llama_swap` в supervisor STOPPED; в `bringup`/overnight: `start nox_llama_swap: ERROR (spawn error)` (19:38Z). Противоречие: в health `"swap": "up"`, при этом supervisor говорит STOPPED. Не разрешено | Разобрать причину spawn error, поднять llama-swap, прогнать `nox_council_test.sh` | Сбой запуска процесса. Нужен диагностический слот через поллер |
| SVC-RAZUM | razum :8790, ядро ролей | **ПОДНЯТ** (LISTEN, `/health` ok, brain ACTIVE, active=33, hold=7) | Нет (в репо и на картинке «К запуску» устарело) | Нет |
| SVC-GATEWAY | gateway :8793, guard-шлюз советников | **ПОДНЯТ** (LISTEN) | Нет | Нет |
| SVC-BODY | тело :8104, qwen3.6-35b-a3b Q4, ~22 ГБ VRAM | **ПОДНЯТО** (LISTEN, health `body: up`) | Нет | Нет |
| SVC-WEB | веб :8080 | **ПОДНЯТ** (LISTEN) | Нет | Нет |
| SVC-FATAL | Сервисы supervisor в состоянии FATAL. В доке «6», по live их **7** | **НЕ ПОДНЯТЫ**: `nox_code_lanes`, `nox_dpo5_daily`, `nox_nano_b1`, `nox_self_build`, `nox_ui_fleet25`, `nox_ui_micro_15b`, `nox_ui_micro_15b_b` (статус «Exited too quickly») | Прочитать process log каждого; решить: чинить или убрать из supervisor (решение владельца) | Причина падения в логах не проверена. `nox_self_build` может быть связан с саморабой, это НЕПРОВЕРЕНО |
| CPU-службы :8301–8309 | nox_cpu_embed, reranker, math, router, query_expand, nextedit, code_embed, vision, vad | **ПОДНЯТЫ по health** (9 ролей ACTIVE). Поштучно по портам НЕПРОВЕРЕНО: grep по `830x` в снимке пуст | `supervisorctl status \| grep nox_cpu_` и проверка портов через поллер | Нет по health |

Прочие записи supervisor вне категорий картинки, не в RUNNING (снимок 2026-12-04T21:29Z):

| Статус | Записи | Примечание |
|---|---|---|
| STOPPED | `nox_brain_gnn`, `nox_brain_gnn_si`, `nox_brain_keeper`, `nox_fallback_brain`, `nox_rerank` | В 19:38Z `nox_brain_keeper`: ERROR (abnormal termination). Причина НЕПРОВЕРЕНА |
| BACKOFF | `nox_bringup_watch` | Сторож 24/7 (`bringup_watch.txt` последний раз в 19:37Z) |
| EXITED | `jupyter`, `nox_scoped_coders`, `nox_ui_batch_retry`, `pyworker` | Не сверено, нужны ли они |

Роли HOLD (7) по health `:8790/health`. Все они не ACTIVE, и у каждой своя причина:

| Роль | Модель | Блокер |
|---|---|---|
| audio_gen | ace-step-1.5 (DL-091) | Владелец: GPU-тир ~10 ГБ, по согласию (`owner_consent`) |
| body_mtp | body-mtp (DL-066) | Владелец: 22.66 ГБ, в VRAM только по согласию |
| image_gen | flux2-klein-4b (DL-088) | Владелец: 23.70 ГБ, HEAVY-тир по слову владельца |
| jailbreak | prompt-guard (DL-033) | **HF-gate** (`meta-llama/Llama-Prompt-Guard-2-86M`, доступ владельца) |
| prompt_compress | llmlingua2-mbert (DL-084) | **ДОКАЧАТЬ** (0.80 ГБ) |
| tabular | tabicl-v2-clf (DL-086) | **ДОКАЧАТЬ** (0.12 ГБ) |
| vision_reward | skywork-vl-reward (DL-038) | **HF-gate** + согласие владельца (16.58 ГБ) |

Общая картина по health: `waiting_download: 31`, `free_gb: 11.8`, `advice`: «докачка/вытеснение (nox_bringup.sh)».

---

## B. Скачанные модели, не запущенные (категория 6 без SVC и без CPU-служб)

Категория 6 на картинке: 31 позиция. Из них 6 — SVC (блок A), 9 — CPU-службы (уже подняты), 15 ROLE-групп и DL-067 — это блок B.

Важное расхождение: таблица `NOX_FULL_STATE_TABLE.md` и картинка пишут «CPU по вызову» (служба не поднята, пока роль не включена). Но health показывает большинство этих ролей **ACTIVE** (pairrank, reward, critic, factcheck, summarizer, tts, mmproj, ocr, segment, gui, visfeat, stt и др.). Поштучно по каждой службе статус НЕПРОВЕРЕНО.

| ID | Роль | Модели (ID в таблице) | Статус | Что нужно | Блокер |
|---|---|---|---|---|---|
| ROLE-PAIRRANK | pairrank | pairrm (DL-014, 1.74 ГБ) | ДОКАЧАТЬ / CPU по вызову. health: ACTIVE | Докачать, поднять службу при включении | Докачка / включение роли |
| ROLE-REWARD | reward | skywork-reward-small (DL-016, 3.44 ГБ) | ДОКАЧАТЬ / по вызову. health: ACTIVE | Докачать | Докачка |
| ROLE-CRITIC | critic | compassverifier-3b (DL-087, 6.80 ГБ) | ДОКАЧАТЬ / по вызову. health: ACTIVE | Докачать | Ночной `overnight` отмечает «критик CompassVerifier»: ТРЕБУЕТ СОГЛАСИЯ ВЛАДЕЛЬЦА |
| ROLE-PROMPT_COMPRESS | prompt_compress | llmlingua2-mbert (DL-084, 0.80 ГБ) | ДОКАЧАТЬ, HOLD в health | Докачать | Докачка |
| ROLE-FACTCHECK | factcheck | minicheck (DL-024, 3.13 ГБ), protectai-rejection (DL-090) | ДОКАЧАТЬ / по вызову. health: ACTIVE | Докачать | Докачка; bespoke-minicheck (DL-025) по согласию владельца |
| ROLE-SUMMARIZER | summarizer | mt5-xlsum (DL-078, 2.33 ГБ) | ДОКАЧАТЬ. health: ACTIVE | Докачать | Докачка |
| ROLE-TABULAR | tabular | tabicl-v2-clf (DL-086, 0.12 ГБ) | ДОКАЧАТЬ, HOLD в health | Докачать | Докачка |
| ROLE-JAILBREAK | jailbreak | prompt-guard (DL-033, 1.10 ГБ) | ДОКАЧАТЬ, HOLD в health | Принять HF-доступ | **HF-gate**, доступ владельца |
| ROLE-STT | stt | whisper-small (DL-045), whisper-large-v3-turbo (DL-058, резерв), gigaam-v3 (DL-059), qwen3-asr-0.6b (DL-070, резерв), qwen3-asr-1.7b-gguf (DL-071), faster-whisper-small (DL-079) | ДОКАЧАТЬ. health: ACTIVE | Докачать основные | Два резерва (DL-058, DL-070) ждут решения владельца |
| ROLE-TTS | tts | kokoro-tts (DL-047, резерв), qwen3-tts-1.7b (DL-065), qwen3-tts-0.6b (DL-074, резерв), chatterbox-mtl (DL-089) | ДОКАЧАТЬ. health: ACTIVE | Докачать | DL-089: «только после слепого сравнения» (канон). DL-047, DL-074: решение владельца |
| ROLE-MMPROJ | mmproj | qwen3-vl-8b-mmproj (DL-057), ui-tars-1.5-7b-mmproj (DL-077) | ДОКАЧАТЬ. health: ACTIVE | Докачать | Докачка |
| ROLE-OCR | ocr | paddleocr-vl-1.6 (DL-069) | ДОКАЧАТЬ. health: ACTIVE | Докачать | Докачка |
| ROLE-SEGMENT | segment | sam2.1-hiera-tiny (DL-073) | ДОКАЧАТЬ. health: ACTIVE | Докачать | Докачка |
| ROLE-GUI | gui | ui-tars-1.5-7b (DL-076) | ДОКАЧАТЬ. health: ACTIVE | Докачать | Докачка |
| ROLE-VISFEAT | visfeat | dinov2-small (DL-080), siglip2-base (DL-085) | ДОКАЧАТЬ. health: ACTIVE | Докачать | Докачка |
| DL-067 | draft для -md | draft-qwen3-0.6b (файл-черновик, службы нет) | Не запускается сама по себе | Использовать как draft после докачки основной модели | Зависит от докачки Qwen3-32B/14B |

---

## C. Код, написанный НОКС, не запущен (категория 7, 21 позиция)

Механизм: `razum/selfwork.py`, очередь `state/selfwork/queue.jsonl`, результат `state/selfwork/out/<id>/`. Всё в стейджинге, `applied=false`. Промоут в `state/selfwork/promoted` возможен только после py_compile, AST, песочного импорта и **с согласия владельца**. Живой счёт исходов лежит в `control_reports/integrator_selfcode.txt`, на мосту его нет, поэтому исходы НЕПРОВЕРЕНЫ.

| ID | Что это | Статус | Почему не запущено | Блокер |
|---|---|---|---|---|
| NOX-001 | council_reliability (советники через шлюз :8793) | Стейджинг, applied=false | Ждёт проверки интегратором | Прогон после поднятия SVC-COUNCIL (сейчас не поднят) |
| NOX-002 | cascade_invariants (тесты дизайна каскада) | Стейджинг, applied=false | Ждёт проверки | Зависит от каскада (SVC-COUNCIL) |
| NOX-003 | illustrate_selfcheck (иллюстрации + фоллбек) | Стейджинг, applied=false | Ждёт проверки | Проверка интегратором |
| NOX-004 | post_load_roles_check (проверка ролей после загрузки) | Стейджинг, applied=false | Ждёт проверки | Зависит от ROLE-групп (блок B) |
| NOX-005 | review_integrate_features_P0 | Стейджинг, applied=false | Staging-гейт: `features_P0` в staging, `wired=29 skipped=3` | Подключение одной строкой в `smart_chat` — **решение владельца**; TEST rerank/voice live «службы не запускались» |
| NOX-006 | review_web_redesign (превью карточного UI) | Стейджинг, applied=false | Ждёт проверки | Веб-флип через владельца |
| NOX-007 | perf_baseline (замер каскада до оптимизаций) | Стейджинг, applied=false | Ждёт проверки | Зависит от SVC-COUNCIL |
| NOX-008 | perf_parallel_advisors (A/B параллельных советников) | Стейджинг, applied=false | Ждёт проверки | Зависит от SVC-COUNCIL |
| NOX-009 | perf_prompt_kv_cache | Стейджинг, applied=false | Ждёт проверки | Проверка интегратором |
| NOX-010 | perf_streaming_polish | Стейджинг, applied=false | Ждёт проверки | Проверка интегратором |
| NOX-011 | canon_audit (аудит рамок собственного выхода) | Стейджинг, applied=false | Ждёт проверки | Проверка интегратором |
| NOX-012 (V10E) | Посев `selfwork_seed_full.jsonl`, группа V10E, 58 ед. | В очереди selfwork, стейджинг | Посев, не запущен | Промоут только с согласия владельца |
| NOX-012 (full-C0T1) | Посев, 24 ед. | В очереди | Посев | То же |
| NOX-012 (full-C0T2) | Посев, 1 ед. | В очереди | Посев | То же |
| NOX-012 (full-C0T3) | Посев, 29 ед. | В очереди | Посев | То же |
| NOX-012 (full-C0T4) | Посев, 20 ед. | В очереди | Посев | То же |
| NOX-012 (full-C1T2) | Посев, 8 ед. | В очереди | Посев | То же |
| NOX-012 (full-C1T3) | Посев, 21 ед. | В очереди | Посев | То же |
| NOX-012 (full-C1T4) | Посев, 46 ед. | В очереди | Посев | То же |
| NOX-SEED-1 | Первый посев `selfwork_seed.jsonl`, 173 ед. | Уже засеяно (в посев-2 пропускается) | Выполнен ранее, исход у интегратора | Нет, исход НЕПРОВЕРЕН |
| NOX-LIVE | `state/selfwork/out/*` (каталоги кода), loose-патчи, `queue.jsonl`, `done.json`, `holds.json` | Сервер | Живой счёт даёт интегратор | Файлы на сервере, на мосту не видны |

**Гейты канона (НЕ запускать без явного согласия владельца):**
- Обучение / посев на весах: OFF до согласия (`NOX_COMPUTE_ARCHITECTURE.md`, п. 7; overnight: «ТРЕБУЕТ СОГЛАСИЯ ВЛАДЕЛЬЦА: обучение (OFF), тяжёлый тир NOX_LOAD_HEAVY, критик CompassVerifier, запись пам…»).
- Промоут selfwork: только с согласия владельца (`deploy/nox_integrator.py`).
- Тяжёлый тир (`NOX_LOAD_HEAVY`) и GPU-тир: по слову владельца.

---

## D. Докачка и решения владельца

**ДОКАЧАТЬ (нет веса на диске):** по карте 45 позиций, 83.2 ГБ, 44 авто-докачка без согласий и 1 gated (`NOX_FULL_STATE_TABLE.md`, раздел 5). Полный построчный перечень в таблице не сверен целиком. Из выгрузки видны, например: pairrm (DL-014), skywork-reward-small (DL-016), compassverifier-3b (DL-087, 6.80 ГБ), bge-m3 (DL-017), bge-reranker (DL-018), qwen3-reranker-0.6b (DL-019), qwen3-embed-0.6b (DL-020), gte-multilingual (DL-021), llmlingua2-mbert (DL-084), minicheck (DL-024), mt5-xlsum (DL-078), tabicl-v2 (DL-086), protectai-rejection (DL-090), prompt-guard (DL-033, gated), math-1.5b (DL-027), math-7b (DL-028), whisper-small (DL-045), kokoro (DL-047), whisper-large-v3-turbo (DL-058), gigaam-v3 (DL-059), qwen3-tts-1.7b (DL-065), qwen3-asr-0.6b (DL-070), qwen3-asr-1.7b-gguf (DL-071), qwen3-tts-0.6b (DL-074), faster-whisper-small (DL-079), chatterbox-mtl (DL-089), qwen-vl-7b (DL-037), qwen3-vl-8b-mmproj (DL-057), paddleocr-vl (DL-069), sam2.1 (DL-073), ui-tars (DL-076, DL-077), dinov2 (DL-080), siglip2 (DL-085). Плюс ряд моделей, уже поднятых службами, но с пометкой ДОКАЧАТЬ в карте (например, DL-054, DL-055, DL-068, DL-081, DL-072, DL-046): это расхождение карты с живым фактом, см. оговорки.

**По согласию владельца (8 позиций, 134.8 ГБ):** body-mtp (DL-066, 22.66), skywork-reward (DL-015, 15.01), skywork-vl-reward (DL-038, 16.58, gated), math-prm (DL-053, 15.26), bespoke-minicheck-7b (DL-025, 15.48, CC BY-NC), lynx-8b (DL-026, 16.06), flux2-klein-4b (DL-088, 23.70), ace-step-1.5 (DL-091, 10.10). Файл `state/owner_consent.json` ссылается в таблице; его содержимое НЕПРОВЕРЕНО.

**Не нужно (1):** gpt-oss-120b (DL-092, 63.0 ГБ): не качать, если окажется на диске, удалить (решение владельца).

**«Резерв / устар.», решение владельца (13):** DL-017, DL-018, DL-019, DL-027, DL-028, DL-037, DL-043, DL-044, DL-047, DL-052, DL-058, DL-070, DL-074. Часть из них в ДОКАЧАТЬ, поэтому не суммируется со списком выше.

**Немапнутые и вне карты:**
- DISK-UNMAPPED: веса в `models/`, ~7.1 ГБ, не относятся ни к одной записи `model_map`. Манифест `state/cleanup_detail_manifest.tsv`, класс DEL / QUESTION. Удаление: решение владельца (лимит 25 ГБ).
- DISK-ORPHANS: веса-сироты из `/dev/shm`, переехали в `models/shm_offload/orphans/`. Решение владельца по `mem_arch.txt`.
- RAM-UNMAPPED (3): qwen35-4b-critic, qwen35-0.8b, mmarco-rerank. Нет в `model_map.json`, копия на диске не подтверждена. Сперва копия на диск, затем решение владельца.

**Диск:** по доке свободно ~6 ГБ (99%). По health `free_gb: 11.8`. Это расхождение, НЕПРОВЕРЕНО какой показатель имеется в виду.

---

## Честные оговорки

1. **Прямого доступа к процессам сервера нет.** Статусы A и B взяты из снимка моста `up_status.txt` (2026-12-04T21:29:39Z, то есть около суток до даты анализа). Это не текущее состояние, и сверки `ps`/портов в реальном времени не было.
2. **Противоречия не разрешены:**
   - `llama-swap`: health пишет `swap: up`, supervisor пишет STOPPED с ошибкой spawn.
   - SVC-FATAL: в доке 6, по live 7.
   - Роли ROLE-*: таблица «CPU по вызову / ДОКАЧАТЬ», health «ACTIVE».
   - Модели, помеченные ДОКАЧАТЬ в карте, но с живой службой (DL-046, DL-054, DL-055, DL-056, DL-061, DL-062, DL-068, DL-072, DL-081).
   - Картинка и таблица репо помечают SVC-RAZUM, SVC-GATEWAY, SVC-BODY, SVC-WEB как «К запуску», но live их подтверждает.
3. **Порты 8301–8309 не проверены поштучно.** Health даёт роли ACTIVE, grep по `830x` в снимке пуст.
4. **Исходы selfwork (NOX-001…NOX-LIVE) не проверены.** Файл `integrator_selfcode.txt` на мосту отсутствует.
5. **`owner_consent.json`** упоминается в таблице, его содержимое не читалось.
6. **Для точного ответа нужен диагностический слот через поллер:** `supervisorctl status` (полный список), `ss -ltnp` или аналог для портов 8104, 8790, 8793, 8080 и 8301–8309, `curl` `/health` каждого сервиса, `journalctl`/лог FATAL-сервисов и `nvidia-smi`. Результат должен прийти в `control_report` на мост.
7. Подключение и выполнение команд на сервере в этом анализе НЕ выполнялись: только чтение документов и файлов моста. Тесты не запускались. Ничего не удалялось, ничего не промоутилось, ключи и деньги не затрагивались.
