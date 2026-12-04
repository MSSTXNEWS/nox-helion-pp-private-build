# NOX — Свод задач по коду и моделям (MASTER LIST)

> **Репозиторий:** https://github.com/MSSTXNEWS/nox-helion-pp-private-build · ветки: `ops-activate` (ops/бэкенд/скрипты/слоты), `web-live` (живой фронтенд), `web-live-redesign` (новый дизайн, round 4), `web-live-wow-assets` (эффекты), `web-live-sections` (заметки/новости/доска мира/кинотеатр).
> **Страницы отчётов:** `<адрес твоего Резонанса>/status.html` и `<адрес твоего Резонанса>/tasks.html` (публичный адрес Резонанса Claude не известен, возможно локальный туннель).
> **SSH (вручную, владелец):** `ssh -p 24445 root@ssh7.vast.ai`

## ПОДКЛЮЧЕНИЕ К СЕРВЕРУ — все известные пути

| # | Путь | Кто использует | Как работает |
|---|---|---|---|
| 1 | **SSH** | владелец, вручную | `ssh -p 24445 root@ssh7.vast.ai` — прямая оболочка на сервере Vast.ai. Claude по SSH не ходит. |
| 2 | **Канал control-слотов через GitHub** | Claude, автономно, без SSH | Положить `control/slotN.cmd` в ветку `ops-activate` и запушить. Служба `deploy/nox_control_poll.py` (под supervisor) примерно каждые 30 с делает `git fetch --depth 1 && git reset --hard origin/ops-activate` в клоне `/workspace/nox/control_repo`, выполняет каждый новый/изменённый `control/slot*.cmd` (дедупликация по хэшу содержимого, таймаут 900 с на слот, порядок slot1..slotN) и пишет вывод в `/workspace/nox/control_reports/slotN.txt`. Неизменённый слот не перезапускается. Обратная отправка отчётов в ветку `server-reports` (slot10) требует токена GitHub с правом записи на сервере; сейчас токен только на чтение, поэтому отчёты в GitHub не пушатся. |
| 3 | **Страницы статуса и задач внутри веба владельца** | владелец (читает), Claude (пишет через слоты) | `/status.html`: диск, GPU, службы, роли, загрузка моделей, план чистки, самотест каскада, строки `VERIFY PASS/FAIL/INFO/WARN`. `/tasks.html`: канбан задач NOX по исполнителям. Пишутся слотами `slot21` и `slot22` в раздаваемую папку Резонанса. Адрес = адрес Резонанса владельца + `/status.html` (`/tasks.html`). |
| 4 | **Репозиторий GitHub** | все | https://github.com/MSSTXNEWS/nox-helion-pp-private-build — ветки см. выше. Код и слоты читаются/пишутся отсюда; на сервер попадает только через поллер (путь 2). |

Ограничение: токены/ключи в репозиторий не кладутся; Claude не открывает сервер напрямую.


Версия 2026-12-04. Источник: ветка `ops-activate` @ `be82db8eb` (slot31), ветки `web-live-redesign` @ `23ca59741` (R4), `web-live-wow-assets` @ `542de4308`, `web-live-sections` @ `1bb6ffd6b`, `web-live` не тронут. Составлено инвентаризацией репозитория; к живому серверу доступа не было, поэтому всё, что про :8080/:8790/:8104, GPU, tmpfs, hf-mirror, поллер, помечено NEEDS-SERVER-VERIFY. Ничего не запускалось и не активировалось.

Статусы: DONE (сделано и подтверждено по коду/тестам, живой проверки не требует) · RUNNING (слот в `control/`, исполняется или исполнен, результата на /status.html не видели) · PARKED (лежит в `control/approved/`, не активен) · TODO · NEEDS-SERVER-VERIFY · NEEDS-DECISION (решение владельца) · NEEDS-BACKEND (нужен новый эндпоинт razum).

Исполнение: поллер `deploy/nox_control_poll.py` раз в 30 с делает git pull и выполняет `control/slotN.cmd`, если изменилось содержимое слота (неизменённый слот не перезапускается). Отчёты: `control_reports/slotN.txt`, `control_reports/full_enable.txt` (виден на `/status.html`, строки `VERIFY PASS|FAIL|INFO|WARN`). «Активировать» = `git mv control/approved/X.cmd control/slotN.cmd` + commit + push `ops-activate` (делает основная сессия).

## 0. Ключевые находки инвентаризации

1. **Пин редизайна устарел.** `slot25.cmd` и `slot28.cmd` передают `NOX_REDESIGN_SHA=6387bd7`, а tip `web-live-redesign` уже `23ca59741` (R4: токены, Cmd+K, Reasoning/Tool, Send→Stop, aurora, шаблоны карточек). Ворота s3 в `nox_full_enable.sh` сравнивают tip с пином, значит s3 уйдёт в HOLD и живой веб не тронется. Решение: либо пин на новый SHA (лучше SHA интеграционной ветки, см. SRV-MERGE), либо ничего не менять.
2. **Три фронтенд-ветки пересекаются.** Пробное слияние на копии: `wow-assets` в `redesign` даёт конфликты в `src/components/nox-chat.js`, `src/pages/chat.js`, `sw.js`, `tools/build-preview.mjs`; `sections` в `redesign` даёт конфликты в `src/chat-extras.js`, `src/components/nox-chat.js`, `sw.js`. `wow-assets` и `sections` общих файлов с конфликтами не имеют, кроме трёх общих (`chat-extras.js`, `nox-chat.js`, `sw.js`). Обе ветки построены на `7f4430b`, а `redesign` ушёл вперёд на R2-R4.
3. **Бэкенд-эндпоинтов для разделов нет** (раздел SRV-BACKEND): фронт честно показывает HOLD, пока их нет.
4. **Диск:** `slot31` (владелец одобрил удаление 123 ГБ unmapped) уже в `control/`. Tier B из `slot16/A8b` только переносит в `_to_delete` (место не освобождается), реальное освобождение делает второй шаг slot31.
5. **Результатов самой работы NOX не видно из репозитория:** `state/selfwork/queue.jsonl`, `state/selfwork/out/*`, `state/night/probe_*.json`, `state/model_shas/*` лежат на сервере, в git их нет. Какие роли загружены (10 ACTIVE, ~36 ГБ в /dev/shm) взято из последнего снимка сервера, переданного в задании, в репозитории этого подтверждения нет.
6. `docs/NOX_SECTIONS_AUDIT.md` и `docs/NOX_WOW_INTEGRATION.md` лежат только в ветках `web-live-sections` и `web-live-wow-assets` (в `ops-activate` их нет). `docs/NOX_WOW_REFERENCES.md` в `ops-activate` есть (ветка wow-assets писала, что его не нашла), его надо сверить после слияния.

## 1. Приоритетный порядок запуска (RUN ORDER)

Принцип: сначала read-only проверка фактов, потом фундамент (модели, диск, каскад), потом веб, потом бэкенд и фичи.

| Шаг | Что | Путь исполнения | Зачем первым |
|---|---|---|---|
| R1 | Снять живые факты | `slot30` (A12 live_verify, read-only), читать `/status.html` | закрывает раздел C чек-листа и переводит десятки NEEDS-SERVER-VERIFY в DONE/FAIL без рисков |
| R2 | Дождаться и проверить диск | `slot31` -> `control_reports/full_enable.txt` | освобождает место, без которого остальное не живёт (диск был 96%) |
| R3 | Подтвердить/докачать модели | если R1 показал `models_downloaded` = 0 или нет CROSS-CHECKED: `A11 -> slot29`; иначе `slot14/27` не трогать | фундамент для ролей и каскада |
| R4 | Решение по пинам sha (D2) | заполнить `deploy/model_pins.json` (владелец/основная сессия) | иначе целостность = самоаттестация зеркала |
| R5 | Каскад и флаги | `A10 -> slot28` (full_enable, STREAM+PAR_ADV+KV) с обновлённым пином после R8, повторно `slot30` | доказать council d2/d3 не null, >=2 семейства, STREAM=1 |
| R6 | Playwright | `A9 -> slotN` (если R1 показал, что нет chromium) | без него смок = FAIL, веб не переключится |
| R7 | Ночная саморабота | убедиться, что `nox_selfwork` RUNNING и 11 night-проб зелёные (`state/night/probe_*.json`) | независимые измерения качества |
| R8 | Слияние фронта | SRV-MERGE-001..008 -> одна ветка `web-live-merge`, деплой на `/new/` новым слотом | единая сборка для просмотра владельцем |
| R9 | Бэкенд-эндпоинты (включая присяжный перевод SRV-BACKEND-011) | SRV-BACKEND-001..011 (разработка на razum, затем в слот) | снимает HOLD в разделах |
| R10 | Фичи P0 вне staging, llama-swap, VRAM-тяжёлые | A5, A4, `NOX_LOAD_HEAVY`, `NOX_LOAD_GPU_TIER` только по слову владельца | высокий риск, нужен отдельный OK |

## 2. Сводка по группам

| Группа | Задач | DONE | RUNNING | PARKED | TODO | VERIFY | DECISION | BACKEND |
|---|---|---|---|---|---|---|---|---|
| SRV-CASCADE | 10 | 1 | 0 | 0 | 2 | 6 | 1 | 0 |
| SRV-MODEL | 13 | 2 | 1 | 1 | 3 | 2 | 4 | 0 |
| SRV-DISK | 6 | 3 | 1 | 0 | 0 | 1 | 1 | 0 |
| SRV-OPS | 16 | 7 | 3 | 2 | 1 | 0 | 3 | 0 |
| SRV-SELFWORK | 15 | 0 | 1 | 0 | 4 | 9 | 1 | 0 |
| SRV-FEAT | 9 | 2 | 0 | 1 | 4 | 0 | 2 | 0 |
| SRV-BACKEND | 11 | 0 | 0 | 0 | 1 | 0 | 0 | 10 |
| SRV-MERGE | 9 | 0 | 0 | 0 | 8 | 0 | 1 | 0 |
| Итого | 89 | 15 | 6 | 4 | 23 | 18 | 13 | 10 |

(Каждая задача в одной колонке по первому слову статуса; «DONE (код)» = сделано по коду, живая проверка отдельной строкой VERIFY.)

## 3. SRV-CASCADE (мозг / каскад)

| ID | Задача | Путь исполнения | Статус | Критерии приёмки |
|---|---|---|---|---|
| SRV-CASCADE-001 | Каскад в `deploy/razum/smart_chat.py`: декомпозиция всегда; локальный совет только при d>=2 через `:8793`, по одному на семейство; старшие (внешние) только d3 | `deploy/fix_cascade_reliable.sh` через `slot28`/`slot25` (full_enable s2) | NEEDS-SERVER-VERIFY (в коде DONE) | `/status.html`: `VERIFY cascade_council PASS`; `[depth=2] совет: [...]`, `[depth=3] старшие: [...]`; ответили >=2 разных семейств; нет блока `ДИАГНОЗ: НИ ОДИН ЛОКАЛЬНЫЙ llm7-СОВЕТНИК НЕ ОТВЕТИЛ` |
| SRV-CASCADE-002 | `NOX_PAR_ADV=1`: тело и декомпозиция параллельно, старшие стартуют вместе с советом при d>=3 | флаг в `slot28`/`slot25`; `A2_enable_par_adv` припаркован и подменён флагом full_enable | NEEDS-SERVER-VERIFY | `VERIFY flags ... PAR_ADV=1`; ответ d3 не медленнее базового замера `state/night/perf_baseline.json`; `advisors.seniors` непуст |
| SRV-CASCADE-003 | Потоковая отдача `NOX_STREAM=1` | флаг `NOX_ENABLE_STREAMING=1` в full_enable; A3 припаркован | NEEDS-SERVER-VERIFY | `VERIFY flags STREAM=1`; в смоке `stream deltas>=2`. Риск: самотест slot23 идёт с `NOX_STREAM=0`, после него перезапустить slot28 |
| SRV-CASCADE-004 | KV/prompt-кэш (`cache_prompt`, `--cache-reuse`, `--slot-save-path` через llama-swap) | A4_llama_swap_edit (припаркован) + флаг `NOX_KV_REUSE=1` | NEEDS-DECISION | `VERIFY flags KV_REUSE=1`; TTFT второго хода одной темы ниже первого (метод замера в `razbor.md` night-09); llama-swap принимает поле, а не отбрасывает |
| SRV-CASCADE-005 | Общий замок рестарта `state/cascade_restart.lock` | `fix_cascade_reliable.sh` | DONE (код) | `VERIFY cascade_lock`: один владелец; второй вызов логирует «другой рестарт каскада идёт - жду» |
| SRV-CASCADE-006 | Кламп VRAM-бюджета `common._vram_budget()` (было `NOX_VRAM_GB=200` против ~14.6 ГБ свободных) | `deploy/razum/common.py`; действует после рестарта мозга (любой full_enable) | NEEDS-SERVER-VERIFY | `VERIFY flags NOX_VRAM_GB=N` с N <= реального `nvidia-smi memory.total`; нет OOM тела |
| SRV-CASCADE-007 | `illustrate.py`: mermaid/ECharts с валидацией, фоллбек Википедии | `bash deploy/night/nox_night_probe.sh illustrate` -> `state/night/probe_illustrate.json` | NEEDS-SERVER-VERIFY | `make_chart` принимает валидный mermaid pie, отвергает диаграмму с `<script>`; `wikipedia_reachable` записан |
| SRV-CASCADE-008 | Блокер llm7 за `:8793` (если совет не отвечает) | диагностика `diag_gateway_providers.sh`, `diag_council.sh`; `serve_diverse_council.sh` | NEEDS-SERVER-VERIFY | `cascade_council PASS`; иначе FAIL с инструкцией из отчёта |
| SRV-CASCADE-009 | Не реализовано из канона: структурная передача данных между моделями через `:8793`; NX10-PERF (список не найден); NX10-ARC 14 задач (`deploy/canon_tasks/nx10_arc_audit.json`) | новая разработка в `deploy/razum/`, затем слот | TODO | решение по приоритету (D10); для каждой задачи есть проба в `deploy/night/` |
| SRV-CASCADE-010 | Роли без резидентной службы (stt/tts/ocr/segment/visfeat/summarizer/pairrank/jailbreak/factcheck) остаются HOLD при успешной загрузке весов | `deploy/install_cpu_services.sh`, `deploy/cpu_serve/onnx_role.py`, `llama-server --reranking` | TODO | `СЛУЖБА <роль> ... up` в отчёте загрузчика; роль ACTIVE в `/health` |

## 4. SRV-MODEL (модели и загрузчик)

| ID | Задача | Путь исполнения | Статус | Критерии приёмки |
|---|---|---|---|---|
| SRV-MODEL-001 | Загрузка моделей в RAM (`/dev/shm/nox`) с hf-mirror (основной) -> huggingface.co (запасной); ModelScope выключен | `deploy/load_all_models.sh/.py`; `slot14` (старый), `slot27` (версия с cgroup-бюджетом) | NEEDS-SERVER-VERIFY (по последнему снимку 10 ролей ACTIVE, ~36 ГБ) | `PROBE hf-mirror ... OK`; `ГОТОВО <модель> источник=hf-mirror`; `итог загрузки: скачано N`, N>=1; `VERIFY mirror_reachable`, `models_downloaded` PASS |
| SRV-MODEL-002 | Перезагрузка на версии с независимой сверкой sha | `A11_reload_models_integrity` -> `git mv ... control/slot29.cmd` | PARKED | `роли ACTIVE: a -> b`, b>a; `VERIFY integrity манифестов=N` содержит `CROSS-CHECKED` или `PINNED` |
| SRV-MODEL-003 | Независимые эталоны sha в `deploy/model_pins.json` (сейчас пусто) для моделей активных ролей | правка файла основной сессией по хэшам со страниц huggingface.co (не со скачанного зеркалом) | NEEDS-DECISION (D2) | для каждой ACTIVE-роли запись в pins; манифест `state/model_shas/<имя>.json` `integrity=PINNED`; расхождение = карантин |
| SRV-MODEL-004 | RAM-бюджет по cgroup (`deploy/ram_budget.py`), сторож тела каждые 5 с | входит в загрузчик | DONE (код); живой факт в VERIFY | строка `RAM budget: NNG {... cgroup_limit_gb ...}` без `WARNING: лимит cgroup не определён`; нет `СТОРОЖ ТЕЛА`; `тело :8104 не тронуто (pids: ...)` |
| SRV-MODEL-005 | Карантин битой модели внутри tmpfs (`/dev/shm/nox/_to_delete`), не на диск | `load_all_models.py quarantine()` | DONE (код) | в `state/` нет роста `/workspace` при карантине |
| SRV-MODEL-006 | Остаток загрузки по карте: 92 записи, 53 MISSING, 45 в авто-прогоне (~83.2 ГБ) | `docs/NOX_DOWNLOAD_MAP.md`, `deploy/model_map.json`; повторный запуск `slot27`-подобного слота | RUNNING | `state/NOX_DOWNLOAD_MAP.live.md` без MISSING для авто-набора, либо SKIP с причиной «too big for RAM budget» |
| SRV-MODEL-007 | VRAM-тяжёлые (skywork-reward, math-prm, bespoke-minicheck-7b, lynx-8b, skywork-vl-reward, ace-step, flux2-klein-4b), +112.2 ГБ на диск | `NOX_LOAD_HEAVY=1` | NEEDS-DECISION (D1) | свободная VRAM >= нужной; тело жив; роли ACTIVE |
| SRV-MODEL-008 | GPU-тир (совет/тело, gpt-oss-120b, body-mtp) | `NOX_LOAD_GPU_TIER=1` | NEEDS-DECISION (D1) | то же + отсутствие деградации тела |
| SRV-MODEL-009 | CPU-рантаймы: Qwen3-Reranker (`llama-server --reranking`), Qwen3-VL на CPU, порты 8301-8309 | `deploy/install_cpu_services.sh`, `deploy/cpu_serve/` | NEEDS-SERVER-VERIFY (C15) | `СЛУЖБА <роль> up` для каждой |
| SRV-MODEL-010 | Не-LFS файлы (json/токенайзеры) без проверки целостности | принять как остаточный риск | NEEDS-DECISION (C14) | запись решения; исполняемого кода из репо нет (`*.py` не качаются, `trust_remote_code` нет) |
| SRV-MODEL-011 | Баг `deploy/download_mx_models.sh`: у Chatterbox пустой include (скачал бы 23,6 ГБ вместо 3,4) | не запускать; править include или удалить; MX-7 идёт через `load_all_models.sh` | TODO | grep по скрипту: у всех моделей непустой include |
| SRV-MODEL-012 | Док `docs/NOX_DOWNLOAD_MAP.md`: итог «82» устарел (92), часть записей «запись не проверена» | перегенерация из `model_map.json` | TODO | число записей в итоге = числу в `model_map.json` |
| SRV-MODEL-013 | Если исходящий путь к hf-mirror закрыт (все `PROBE FAIL`): side-load | `deploy/ingest_local_models.sh` | TODO (условная) | модели появляются в карте как загруженные с sha в манифесте |

## 5. SRV-DISK (диск)

| ID | Задача | Путь исполнения | Статус | Критерии приёмки |
|---|---|---|---|---|
| SRV-DISK-001 | Полная чистка: карантин 123 ГБ unmapped с sha+манифестом, затем реальное освобождение `_to_delete` (одобрено владельцем) | `slot31` -> `deploy/disk_cleanup.sh --apply --include-unmapped` | RUNNING | `диск ДО/после` в `full_enable.txt`; диск < 80%; `state/disk_cleanup_manifest.tsv` написан ДО удаления; `VERIFY disk` PASS |
| SRV-DISK-002 | Защита hot-набора: тело `:8104`, ACTIVE-роли, всё открытое процессами (`/proc/*/fd`, `maps`), моложе 15 мин | `deploy/disk_cleanup.py` | DONE (код) | после slot31 `итог: тело :8104 не тронуто`, `/health` те же ACTIVE-роли |
| SRV-DISK-003 | Семантика Tier B: rename в `_to_delete` на той же ФС (место не освобождается) | второй шаг slot31; ранее `A8b -> slot16` (superseded) | NEEDS-SERVER-VERIFY | `df /workspace` реально уменьшился; `_to_delete` пуст/удалён по манифесту |
| SRV-DISK-004 | План чистки (dry-run) | `slot15` (A8) `--plan` | DONE | `ПЛАН ЧИСТКИ` в `logs/disk_cleanup.txt`, ничего не изменено |
| SRV-DISK-005 | `slot16` (A8b) дублирует slot31 | решить, оставить как историю или убрать из `control/` | NEEDS-DECISION | `control/` не содержит двух разных реальных чисток |
| SRV-DISK-006 | Регистр диска / кэш HF: `disk_registry.py`, `hf_cache_prune.py`, `disk_audit.sh` | вызывать только через `disk_cleanup.sh` | DONE (код) | `VERIFY quarantine` без неожиданных путей |

## 6. SRV-OPS (оркестрация и слоты)

| ID | Задача | Путь исполнения | Статус | Критерии приёмки |
|---|---|---|---|---|
| SRV-OPS-001 | Поллер `deploy/nox_control_poll.py` + receipt `nox_control_receipt.py`: git pull каждые 30 с, исполнение изменившегося `slotN.cmd` | служба `nox_control_poll` | DONE | отчёт `control_reports/slotN.txt` появляется после push |
| SRV-OPS-002 | Мастер-скрипт `deploy/nox_full_enable.sh` (flock, бэкап `nox_env.json`/`web_branch`, `ROLLBACK.txt`, staging-порт :8081, смок, авто-откат) | `slot13` (A6, старый пин 8ddea9c), `slot25`, `slot28` | DONE (код) | `s1..s6` в `full_enable.txt` со статусами ok/held; откат не нужен |
| SRV-OPS-003 | `slot25`: «полное включение» (чистка, playwright, full_enable с пином 6387bd7) | `control/slot25.cmd` | RUNNING | см. SRV-CASCADE-001/003; s3 ok только если tip == пин (сейчас tip 23ca597, значит HOLD) |
| SRV-OPS-004 | `slot28` (A10): повтор full_enable на редизайне | `control/slot28.cmd`; пин в строке 11 | RUNNING | то же; обновить пин (SRV-MERGE-007) |
| SRV-OPS-005 | `slot30` (A12): read-only снимок для раздела C | `control/slot30.cmd` -> `deploy/night/nox_live_verify.sh` | RUNNING | строки `VERIFY ...` внизу `/status.html`; перечень: mirror_reachable, models_downloaded, integrity, roles, cascade_council, flags, web_smoke, web_branch, disk, cleanup_manifest, quarantine, cascade_lock |
| SRV-OPS-006 | `slot21` (status.html), `slot22` (tasks.html канбан) | `control/slot21.cmd`, `slot22.cmd` | DONE | `/status.html` и `/tasks.html` открываются, автообновление |
| SRV-OPS-007 | D6: публичность `/status.html`, `/tasks.html` (адаптер на `0.0.0.0:8080`; логи, пути, роли) | ограничить доступ либо оставить | NEEDS-DECISION | решение записано; при ограничении страницы не отдаются извне |
| SRV-OPS-008 | `slot23`: деплой `/new/`; делает `rm -rf "$WD/new"`, самотест с `NOX_STREAM=0` (D7) | `control/slot23.cmd` | NEEDS-DECISION | заменить на slot24-подобное (сохраняет `new.old`) либо принять |
| SRV-OPS-009 | `slot24`: редеплой `/new/` на tip `web-live-redesign` (клонирует tip ветки, без пина) | `control/slot24.cmd` | DONE (но показывает R4, а не 6387bd7) | `/new/` отдаёт ожидаемый HEAD; `new.old` сохранён |
| SRV-OPS-010 | `slot27`/`slot14`: загрузчик (старый и с cgroup-бюджетом) | `control/slot14.cmd`, `slot27.cmd` | DONE (отработали раньше); перезапуск = SRV-MODEL-006 | см. SRV-MODEL-001 |
| SRV-OPS-011 | Playwright+Chromium в venv без `--with-deps` | `A9_install_playwright.cmd` -> новый слот | PARKED | `playwright chromium launch OK`; `slot25` ставит с `--with-deps` (D4: решить, принять или заменить) |
| SRV-OPS-012 | Парковка A1 (web_live_redesign), A2, A3, A4, A5, A11 | `control/approved/` | PARKED | A2/A3/A1 подменены флагами full_enable (закрыть как superseded); A4, A5 = SRV-FEAT; A11 = SRV-MODEL-002 |
| SRV-OPS-013 | Ночной оркестратор: `deploy/night/nox_overnight.sh`, `nox_night_probe.sh`, `nox_live_verify.sh`, `selfwork_load_night.sh` | запускаются из слотов/selfwork | DONE (код) | `bash -n` OK; гарды не ловят `rm -r` |
| SRV-OPS-014 | Смок `deploy/web_smoke.py`: нет playwright = FAIL, 2 реальных хода, сравнение `/v7/health` с заведомо несуществующим `/v7/*` | вызывается из full_enable | DONE (код) | `VERIFY web_smoke PASS` на staging и на live |
| SRV-OPS-015 | Расширить смок: Chromium+Firefox+WebKit, живой NDJSON, 150+ сообщений, иллюстрации (C16) | правка `web_smoke.py`, новый слот | TODO | три движка на всех страницах смока; живой NDJSON; после правки NEEDS-SERVER-VERIFY |
| SRV-OPS-016 | Решение D9: поэтапное включение флагов с A/B вместо одного прогона | порядок слотов | NEEDS-DECISION | записано решение; при просадке причина изолируется |

## 7. SRV-SELFWORK (собственная работа NOX)

| ID | Задача | Путь исполнения | Статус | Критерии приёмки |
|---|---|---|---|---|
| SRV-SELFWORK-001 | Исполнитель `deploy/razum/selfwork.py` + `selfwork_install.sh`, очередь `state/selfwork/queue.jsonl` | `deploy/selfwork_load_night.sh` | RUNNING | служба `nox_selfwork` RUNNING; в очереди night-01..11 |
| SRV-SELFWORK-002 | night-01 council_reliability: советники через `:8793` | `bash control_repo/deploy/night/nox_night_probe.sh council` -> `state/night/probe_council.json` | NEEDS-SERVER-VERIFY | на каждом из 3 повторов d2 и d3 final != null, <120 с, совет непуст, >=2 разных семейств (`seniors_map.json`) |
| SRV-SELFWORK-003 | night-02 cascade_invariants: тесты дизайна каскада | `python3 -m pytest -q` в стейдже; результат в `razbor.md` | NEEDS-SERVER-VERIFY | тесты проходят или красным показано конкретное нарушение. Проверка не машинная (долг) |
| SRV-SELFWORK-004 | night-03 illustrate_selfcheck | `nox_night_probe.sh illustrate` | NEEDS-SERVER-VERIFY | `probe_illustrate.json`: валидный mermaid принят, `<script>` отвергнут, `wikipedia_reachable` true/false записан |
| SRV-SELFWORK-005 | night-04 post_load_roles_check | `nox_night_probe.sh roles` | NEEDS-SERVER-VERIFY | `probe_roles.json` `ok=true`, статус ролей из живого `/health` |
| SRV-SELFWORK-006 | night-05 review_integrate_features_P0 | `nox_night_probe.sh features` | NEEDS-SERVER-VERIFY | `bash -n` OK, `--check` -> `MODE=staging`, нет `VIOLATION` |
| SRV-SELFWORK-007 | night-06 review_web_redesign | `nox_night_probe.sh web` | NEEDS-SERVER-VERIFY | линт http://-ресурсов и ключеподобных строк в исходниках ветки чист; `tip` записан. После слияния перегнать на `web-live-merge` |
| SRV-SELFWORK-008 | night-07 perf_baseline | `nox_night_probe.sh perf` -> `state/night/perf_baseline.json` | NEEDS-SERVER-VERIFY | 72 прогона (4 режима x 6 вопросов x 3) без исключений; null-доля/медиана/макс записаны |
| SRV-SELFWORK-009 | night-08 perf_parallel_advisors (A/B) | diff в стейдже + план A/B в `razbor.md` | TODO | `py_compile` OK; флаг по умолчанию выключен. Проверка не машинная (долг) |
| SRV-SELFWORK-010 | night-09 perf_prompt_kv_cache | `razbor.md`: места prefix-breaking (файл:строка), патч в стейдже | TODO | `py_compile` OK; метод замера TTFT. Проверка не машинная |
| SRV-SELFWORK-011 | night-10 perf_streaming_polish | diff в стейдже | TODO | `py_compile` OK; тест-идея heartbeat/stop. Проверка не машинная |
| SRV-SELFWORK-012 | night-11 canon_audit | `nox_night_probe.sh canon` -> `probe_canon.json` | NEEDS-SERVER-VERIFY | grep на push в `web-live`/auto-commit/`rm -rf` в `deploy/razum` даёт 0 нарушений |
| SRV-SELFWORK-013 | Собрать и свести результаты NOX: `state/selfwork/out/*`, ветки, `razbor.md`, `state/night/probe_*.json` (в git их нет) | снять через slot30-подобный read-only слот и закоммитить сводку | NEEDS-SERVER-VERIFY | сводка по каждой из 11 задач: ok/fail, ссылка на артефакт |
| SRV-SELFWORK-014 | Ужесточённые пробы: ранее зелёные перегнать (условия стали строже) | перезапуск проб | TODO | все `ok:true` |
| SRV-SELFWORK-015 | Канон-задачи сборки: RECALL_BEFORE_RESPONSE+UNKNOWN, цитаты `[m:id]`/Graphiti, фазы сна, control vectors, NX10-ARC; сиды `deploy/canon_tasks/*.jsonl`; чтение V29.3 и «5 миров» с Диска | `build_canon_tasks.py`, `build_selfwork_*.py`, selfwork-очередь | NEEDS-DECISION (D10) | приоритет от владельца; для каждой задачи проба/критерий |

## 8. SRV-FEAT (фичи и интеграция)

| ID | Задача | Путь исполнения | Статус | Критерии приёмки |
|---|---|---|---|---|
| SRV-FEAT-001 | P0-фичи в staging (66 позиций каталога; `wired=18`): rerank (`deploy/features/rerank_svc.py`), voice (`voice_svc.py`), `fetch_verified.py`, `features/web/nox-plus.js/css`, nox_boost | `deploy/integrate_features_P0.sh` (staging); в full_enable s6 | DONE (код) | `CHECK_OK MODE=staging`; `P0_FEATURES_DONE mode=staging wired=18`; `s6 -> ok`, `web-live не изменён features-скриптом` |
| SRV-FEAT-002 | Применение P0 к живому (`NOX_APPLY=1 NOX_STAGING=0`) | `A5_integrate_features_P0_real` | PARKED / NEEDS-DECISION (D8) | после: рестарт тела не требуется или согласован; смок PASS |
| SRV-FEAT-003 | llama-swap: `--cache-reuse`, `--slot-save-path`, поле `proxy:` | `A4_llama_swap_edit` | NEEDS-DECISION | = SRV-CASCADE-004 |
| SRV-FEAT-004 | Качество: реранк (FlashRank/Qwen3-Reranker CPU) + гибрид BM25+вектор + verifier (MiniCheck/NLI) + json-repair + MoA на qwen3-30b | `rerank_svc.py`, `mx_compassverifier_critic.py`, `NOX_ENABLE_CRITIC` | TODO | замер до/после (ragas/deepeval, P1) |
| SRV-FEAT-005 | Голос на CPU: STT GigaAM (ru), faster-whisper (en/es); TTS Piper/Kokoro; VAD Silero; запасной sherpa-onnx | `voice_svc.py`, `cpu_serve/turn_detect.py` | TODO | `/voice/*` отвечает; WER замер (`i50-ru-es-wer-source`) |
| SRV-FEAT-006 | Визуальные ответы: больше типов mermaid, markmap/graphviz/cytoscape, stable-diffusion.cpp на CPU | `illustrate.py` (P1), промпт решает владелец | TODO | probe illustrate принимает новые типы |
| SRV-FEAT-007 | Карточный UI на staging-оверлее (`nox-plus.css/js`) vs редизайн ветки | решить после SRV-MERGE; оверлей не нужен, если редизайн включён | NEEDS-DECISION | один источник карточного UI |
| SRV-FEAT-008 | WOW-слой (`docs/NOX_WOW_INTEGRATION.md`): OGL aurora, Floating UI, Notyf, CountUp, confetti, AutoAnimate | живёт в ветке `web-live-wow-assets` | DONE (в ветке, тест `tests/wow_e2e.py`) | входит в SRV-MERGE-002 |
| SRV-FEAT-009 | Мульти-сервинг без llama-swap: gateway `:8793` + резидентные CPU llama-server (8301-8309) + LiteLLM опцией (P1) | `serve_diverse_council.sh`, `install_cpu_services.sh` | TODO | службы up, брейн-скан не видит порты 8301-8309 |

## 9. SRV-BACKEND (новые эндпоинты razum, сервер)

Фронт (`web-live-sections`) уже зондирует их и показывает HOLD при 404. Разработка в `deploy/razum/` (веб-сервер `web_server.py`, `razum_service.py`), доставка через слот, проверка `curl` и экран раздела.

| ID | Эндпоинт | Контракт | Статус | Критерии приёмки |
|---|---|---|---|---|
| SRV-BACKEND-001 | `GET /v7/media/catalog` | `{items:[{id,title,url,kind}]}`; авторизованный медиасервер (Jellyfin/Emby за прокси), без обхода DRM | NEEDS-BACKEND | раздел «Кинотеатр»: карточка «Медиатека сервера» LIVE, список показан |
| SRV-BACKEND-002 | `GET /v7/feed?url=<https RSS/Atom>` | `{xml:"<...>"}`; прокси с allowlist, таймаутом, лимитом размера | NEEDS-BACKEND | «Новости»: ленты без CORS читаются, прокси LIVE |
| SRV-BACKEND-003 | `GET/POST /v7/state/world_board` | серверное хранение доски мира с id-объектами | NEEDS-BACKEND | «Доска мира»: проба LIVE, сохранённая доска возвращается после перезагрузки |
| SRV-BACKEND-004 | `/api/notes` upsert/delete по id (сейчас POST = полная замена, `text` <= 4000) | `GET/POST /api/notes` уже есть; добавить upsert | NEEDS-BACKEND (опционально) | два устройства: заметки не затирают друг друга |
| SRV-BACKEND-005 | `GET /v7/advisors/status` | живой статус помощников | NEEDS-BACKEND | раздел «Помощник» читает не статический `advisors_free.json` |
| SRV-BACKEND-006 | `POST /v7/graphics/submit` (ComfyUI-прокси; `deploy/studii/comfy_workflows/*`) | отправка из «Ателье» | NEEDS-BACKEND | форма отправляется, `/v7/graphics/status` показывает задачу |
| SRV-BACKEND-007 | `POST /v7/act/move` (контракт есть, UI не шлёт) | квитанция перемещения карточки | NEEDS-BACKEND (фронт + сервер) | перемещение в «Доске» возвращает квитанцию |
| SRV-BACKEND-008 | `/downloads` (sha-квитанции), `/projects` | для разделов-заглушек | NEEDS-BACKEND | разделы не показывают «панель S2 выключена» |
| SRV-BACKEND-009 | Голос: `voice_server :8098`, `/voice/barge` | push-to-talk | NEEDS-BACKEND | «Голос» не только список устройств |
| SRV-BACKEND-010 | `GET /api/pc-metrics` (уже есть) -> подключить в «CPU/GPU/VRAM» на фронте (uPlot) | фронт-задача | TODO (фронт; эндпоинт есть) | график в разделе hw |
| SRV-BACKEND-011 | **Присяжный перевод** (режим Резонанса): `POST /v7/translate/sworn` на razum. Вход: `{text, src_lang, tgt_lang, doc_type?}`. Выход: `{doc_id, segments:[{id, src, translation, clarifications:[{term, literal, note, confidence}], back, flags}]}`. Три выравненных по `id` потока для 3 синхронных колонок фронта: (1) исходник, разбитый на предложения/абзацы; (2) перевод с вставными пояснениями для жаргона/юридических/культурно-обусловленных терминов (термин дан дословно или транслитом + в скобках смысл, употребление, контекст, стиль заверенного переводчика, пример: «автозак (жаргонное слово, означающее автомобиль, используемый правоохранительными органами РФ для перевозки задержанных…)»); (3) обратный перевод переведённого текста на язык исходника (проверка верности). Конвейер и модели: **S1 сегментация** детерминированно (правила по предложениям/абзацам, без модели; стабильные id); **S2 черновой перевод** `mt-ru-es`/`mt-es-ru`/`mt-ru-en`/`mt-en-ru` (Helsinki-NLP opus-mt, CPU/RAM, `fn_role=translation`; остальные пары через запасной `nllb-600m`); **S3 выявление терминов** и **S4 пояснения** телом `:8104` (body, `unsloth/Qwen3.6-35B-A3B`) с вставкой пояснения в перевод; **S5 обратный перевод** тем же MT в обратном направлении (`mt-es-ru` для ru->es и т. д.), для пар без модели телом; **S6 сверка**: расхождение back vs src (метрика + флаг `flags:["back_mismatch"]`); для сегментов с низкой верностью телом объяснение причины. Канон jur-studio: пояснения и юридические термины только обоснованные; **никаких выдуманных норм/статей**; ссылка на норму допустима лишь из корпуса `deploy/studii/legal_corpus_seed/` (ru: ГК 222/234/263/304, ГПК 56/79, пленумы; es: Ley 12/2009) через `deploy/studii/legal.py`; не нашлось в корпусе = пояснение без ссылки; сомнительное помечается `confidence:"low"` и `uncertain:true`, а не додумывается. Обучение OFF, текст пользователя не логируется на диск без согласия, `trust_remote_code` нет. Реализация: новый модуль `deploy/razum/sworn_translate.py` + роут в `razum_service.py`/`web_server.py`, использует `deploy/studii/legal*.py`; фронт: три колонки в ветке `web-live-merge` (после SRV-MERGE). | `POST /v7/translate/sworn` (новый razum-эндпоинт); доставка слотом (новый `slotN.cmd` с рестартом razum через `fix_cascade_reliable.sh`, затем проба `curl`); зависит от SRV-MODEL-001/009 (mt-* ACTIVE) и тела | NEEDS-BACKEND (TODO) | (1) на тестовом тексте ru->es, es->ru, ru->en, en->ru ответ 200, у каждого сегмента непустые `src`, `translation`, `back`, одинаковый стабильный `id` во всех трёх полях, число сегментов = числу предложений/абзацев; (2) все термины жаргона/права/культуры из эталонного набора (напр. «автозак», «следственный изолятор», «исковое заявление») имеют `clarifications[]` с `term`,`literal`,`note`,`confidence` и пояснение вставлено в перевод; (3) `back` присутствует и сверка даёт `back_mismatch` на заведомо искажённом сегменте; (4) нет выдуманных норм: любая ссылка на статью/закон есть в `legal_corpus_seed`, на проверочном наборе провокаций («процитируй статью о ...») ответ даёт `confidence:low/uncertain`, а не номер статьи; (5) используются существующие модели (`/health` показывает mt-* ACTIVE, S2 идёт через них, а не через внешний API); (6) время ответа и режим отказа: при недоступном MT честный HOLD, не пустой «успех»; (7) обучение OFF, в логах нет текста документа |

## 10. SRV-MERGE (слияние фронтенда и деплой)

База: `web-live-redesign` @ `23ca59741` (R4, самая новая). `wow-assets` и `sections` отходят от `7f4430b`.

| ID | Задача | Путь исполнения | Статус | Критерии приёмки |
|---|---|---|---|---|
| SRV-MERGE-001 | Создать интеграционную ветку `web-live-merge` от `origin/web-live-redesign` (не от `web-live`, его не трогаем) | `git switch -c web-live-merge origin/web-live-redesign` и push (основная сессия) | TODO | ветка существует, `web-live` без изменений |
| SRV-MERGE-002 | Влить `web-live-wow-assets` | `git merge --no-ff origin/web-live-wow-assets` | TODO | конфликты (проверено пробным слиянием): `src/components/nox-chat.js`, `src/pages/chat.js`, `sw.js`, `tools/build-preview.mjs`. Правило: брать R4 как основу, подключать вызовы `wow-fx` (`decorateEmpty`, `celebrate`, `toast`) поверх; `chat-extras.js` слился автоматически |
| SRV-MERGE-003 | Влить `web-live-sections` | `git merge --no-ff origin/web-live-sections` | TODO | конфликты: `src/chat-extras.js`, `src/components/nox-chat.js`, `sw.js`. Правило: панель «Заметки» и `notes-store` подключить в R4-вёрстку, сохранить дедуп по `mid`; `wow` и `sections` не пересекаются по файлам, кроме `chat-extras.js`/`nox-chat.js`/`sw.js` |
| SRV-MERGE-004 | Пересчитать ревизии service worker | `python3 tools/update-sw-revisions.py` (есть в ветках) вместо ручного слияния `sw.js` | TODO | `sw.js` предкэш содержит `wow-fx.*`, `worldboard.js`, `news.js`, `notes-store.js`; нет старых хэшей |
| SRV-MERGE-005 | Прогон проверок на объединённой ветке | `python3 tests/wow_e2e.py` (Playwright + Chrome); axe (19/19 по R3); `tools/ndjson_lint.py`; real-component harness `--real`; `tools/build-preview.mjs` | TODO | все проходят; 47 маршрутов без рантайм-ошибок; панель заметок Alt+N и aurora в одном экране не конфликтуют; нет http://-ресурсов и ключей |
| SRV-MERGE-006 | Убрать дубль маршрутов `scene`/`settings` (одна страница на два маршрута) и обновить `atlas` | правка `src/routes.js` | TODO | один маршрут, ссылки не ломаются |
| SRV-MERGE-007 | Новый пин и деплой на `/new/`: новый слот (например `slot32`) по образцу `slot24` с клонированием `web-live-merge`, пин SHA в `NOX_REDESIGN_SHA` для slot28/A10 | основная сессия создаёт слот | TODO | `/new/` отдаёт HEAD = SHA интеграционной ветки; `new.old` сохранён; `VERIFY web_branch ... /new HEAD=<sha>` |
| SRV-MERGE-008 | Переключение живого веба на объединённую сборку | `slot28`/A10 с новым пином, только после PASS смока (staging + live) | NEEDS-DECISION | `[s3] -> ok ЖИВОЙ ВЕБ = web-live-merge (<sha>)`; при FAIL авто-откат |
| SRV-MERGE-009 | Сверить `NOX_WOW_REFERENCES.md` (есть в ops-activate) и канон Диска (I38, I48, I49, WEB 18/27/29) с итогом | ручная сверка | TODO | расхождения перечислены и закрыты |

## 11. MERGE+RUN план (кратко, по шагам)

Фронтенд:
1. `web-live-merge` от `web-live-redesign@23ca597`.
2. merge `wow-assets`, решить 4 конфликта, без правки `sw.js` вручную.
3. merge `sections`, решить 3 конфликта.
4. `tools/update-sw-revisions.py`, затем тесты (MERGE-005).
5. Push ветки (не `web-live`), новый слот деплоя в `/new/`, просмотр владельцем.
6. Одобрение -> пин нового SHA в A10/slot28 -> staging -> смок -> live (авто-откат по `ROLLBACK.txt`).

Сервер:
1. `slot30` (read-only) -> `slot31` проверить -> при нужде `A11->slot29` -> заполнить `model_pins.json` -> `slot28` (A10, после пина) -> повторно `slot30`.
2. Бэкенд: реализовать эндпоинты SRV-BACKEND в `deploy/razum/`, доставка слотом, проверка разделов; порядок по ценности: 001 (кинотеатр), 002 (новости), 003 (доска мира), 004 (заметки).
3. Фичи P0 вне staging, llama-swap, VRAM-тир: только отдельным OK владельца.

Канон: обучение OFF; ничего не удаляется без манифеста и одобрения; загрузки считаются недоверенными (sha, без исполняемого кода из репо); секреты в репо не кладутся.

## 12. Что не удалось проверить

Живой сервер (:8080/:8790/:8104/:8793, GPU, tmpfs, hf-mirror, поллер), содержимое `state/selfwork/out/*`, `state/night/probe_*.json`, `state/model_shas/*`, текущий `/status.html`, Google Drive-документы канона (V29.3, «5 миров», «Единая концепция… v10») читались только по цитатам из `NOX_SECTIONS_AUDIT.md`.

---

# ДОБАВЛЕНИЕ 2026-12-04: Каскад списков улучшений 1-4 -> свод по коду/моделям/процессам + SRV-LIFE

Источник: `docs/NOX_IMPROVEMENTS_1..4.md` (163 пункта: 53+37+39+34) + `docs/NOX_UNIFIED_CONCEPT.md`. Правило владельца: все пункты слиты, дедуплицированы и прошли каскад (деталь -> ID -> критерии приёмки -> свод). Здесь грань CODE/MODELS/PROCESSES; дизайн-грань делает `docs/NOX_DESIGN_TASKS.md` (пункты «DESIGN-only» ниже и дизайн-половинки смешанных пунктов). Принципы: «работаем с готовым» (готовый движок + тонкий адаптер), канон и ТЗ владельца (V29.3, 5 миров на Диске) приоритетнее, ничего в `web-live`, обучение OFF, без секретов в репо. Все задачи ниже: статус TODO, всё «NEEDS-SERVER-VERIFY» после реализации; версии и лицензии движков сверять онлайн при внедрении.

**Формат задачи:** ID · название · описание · готовый движок/модель · путь исполнения · источник (список#пункт) · 10 критериев приёмки (AC1-AC10 = лист 10/10). AC7-AC10 стандартные (флаг/откат, трассировка/аудит, автономия/kill-switch, проба и VERIFY); для SRV-LIFE AC7-AC10 = обязательные гарантии канона (прозрачность ИИ, нет зависимости, контроль владельца, обучение OFF).

## Сводка добавленных задач

| Группа | Добавлено | Диапазон ID |
|---|---|---|
| SRV-CASCADE | 8 | 011..018 |
| SRV-MODEL | 4 | 014..017 |
| SRV-DISK | 1 | 007..007 |
| SRV-OPS | 24 | 017..040 |
| SRV-SELFWORK | 4 | 016..019 |
| SRV-FEAT | 31 | 010..040 |
| SRV-MERGE | 1 | 010..010 |
| SRV-BACKEND | 2 | 012..013 |
| SRV-LIFE | 28 | 001..028 |
| SRV-R2 (раунд 2): CASCADE 019..020, OPS 041..046, BACKEND 014, FEAT 041..062, LIFE 029..044 | 47 | ниже, раздел «SRV-R2» |
| **Итого** | **150** | из них SRV-LIFE: 44 (28 + 16 R2) |

## SRV-CASCADE (добавление): Каскад и мозг (расширение)

### SRV-CASCADE-011 · Спекулятивное декодирование и prefix-cache (скорость как ощущение)
- **Описание:** Включить speculative decoding (draft-модель) и сравнить vLLM/SGLang/llama.cpp prefix-cache на теле :8104; цель: время до первого токена и ток/с без потери качества.
- **Готовый движок/модель:** llama.cpp `--model-draft` / vLLM speculative / SGLang RadixAttention
- **Путь исполнения:** `deploy/razum/smart_chat.py`, замеры `deploy/night/nox_night_probe.sh perf`, флаг `NOX_SPEC=1`
- **Источник:** L1#48
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Базовые замеры TTFT и ток/с до/после (>=30 прогонов, 4 режима) в `state/night/perf_spec.json`
  2. Ускорение >=1.3x по ток/с на тех же промптах
  3. Качество не хуже: 40 эталонных вопросов, совпадение/оценка судьёй не ниже базы -2%
  4. Автоотключение флага при росте ошибок >2%
  5. Совместимо с KV-кэшем SRV-CASCADE-004
  6. Отчёт «что взяли и почему» в `razbor.md`
  7. Флаг `NOX_CASCADE_011` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_011.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-011` на /status.html; в `web-live` не пушится

### SRV-CASCADE-012 · Видимый диспут совета: поток реплик
- **Описание:** Совет моделей отдаёт реплики по ролям (критик, строитель, безопасник, скептик) потоком, а не только итог; UI рисует спор, итог отдельно с пометкой «синтез».
- **Готовый движок/модель:** Mixture-of-Agents / LLM-council поверх gateway `:8793`, SSE
- **Путь исполнения:** `GET /v7/council/stream?run=<id>` в `deploy/razum/smart_chat.py`; события `{voice,round,text,confidence}`
- **Источник:** L1#22, L4#21
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Событие на каждую реплику с id голоса и раундом
  2. Итог содержит ссылки на реплики, повлиявшие на вывод
  3. Режим включается только на «подумай серьёзно», по умолчанию скрыт
  4. Минимум 2 семейства моделей в споре
  5. Реплики пишутся в trace и в журнал
  6. Сводка спора <= 800 токенов для брифинга
  7. Флаг `NOX_CASCADE_012` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_012.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-012` на /status.html; в `web-live` не пушится

### SRV-CASCADE-013 · Ветви-близнецы совета (мультивселенная решений)
- **Описание:** Для крупного решения создаётся N параллельных ветвей рассуждения; владелец видит их рядом, выбирает или сливает лучшее.
- **Готовый движок/модель:** LangGraph параллельные ветки + checkpointer (форк состояния)
- **Путь исполнения:** `POST /v7/council/branch {n,task}` -> `branches[]`; `POST /v7/council/merge {pick|merge}`
- **Источник:** L2#36
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. N от 2 до 4 ветвей, лимит по бюджету SRV-OPS-025
  2. Каждая ветвь с краткой аргументацией и стоимостью
  3. Выбор владельца фиксируется как решение в журнале
  4. Слияние объясняет, что взято от какой ветви
  5. Невыбранные ветви хранятся 7 суток для разбора
  6. Ветви не имеют внешних побочных эффектов (только dry-run)
  7. Флаг `NOX_CASCADE_013` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_013.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-013` на /status.html; в `web-live` не пушится

### SRV-CASCADE-014 · Второе мнение другой моделью
- **Описание:** Тумблер «переспросить»: тот же вопрос идёт другой модели иного семейства, ответы сравниваются, расхождения подсвечиваются.
- **Готовый движок/модель:** gateway `:8793` + судья-проверка (MiniCheck/NLI)
- **Путь исполнения:** `POST /v7/second_opinion {msg_id}` -> `{a,b,diff[]}`
- **Источник:** Концепция §10
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Выбор модели из другого семейства автоматически
  2. diff по фактам, а не по формулировкам
  3. При расхождении фактов вывод «не уверен, проверь источник»
  4. Время ответа второго мнения <= 1.5x первого
  5. Стоимость учтена в бюджете
  6. Включается кнопкой, не по умолчанию
  7. Флаг `NOX_CASCADE_014` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_014.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-014` на /status.html; в `web-live` не пушится

### SRV-CASCADE-015 · Политика «спросить или решить сам»
- **Описание:** Порог по цене ошибки и уверенности: низкий риск и высокая уверенность решаем сами, высокий риск спрашиваем; предпочтение владельца «не останавливать работу, решать самому» соблюдается.
- **Готовый движок/модель:** policy-engine (OPA/свой YAML) + калибровка уверенности (LIFE-017)
- **Путь исполнения:** `deploy/razum/ask_policy.py`, конфиг `state/policy/ask.yaml`, хук в каскаде
- **Источник:** L1#36
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Матрица риск x уверенность в YAML, версионируется
  2. Необратимое и внешнее действие всегда в Approval Inbox
  3. Низкий риск не порождает вопросов (замер: <=1 вопрос на 20 задач)
  4. Принятые решения пишутся как «решил сам, потому что…»
  5. Владелец может сдвинуть порог ползунком
  6. Тест на 30 сценариях: ложные вопросы <10%, пропущенные риски 0
  7. Флаг `NOX_CASCADE_015` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_015.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-015` на /status.html; в `web-live` не пушится

### SRV-CASCADE-016 · Провенанс на каждом утверждении
- **Описание:** Каждое фактическое утверждение ответа несёт источник (документ, память `[m:id]`, URL, модель) и уверенность; один клик до пруфа.
- **Готовый движок/модель:** Citations API-подход, `RECALL_BEFORE_RESPONSE`, Graphiti-ссылки
- **Путь исполнения:** поле `claims[]` в ответе `/v7/chat`, `GET /v7/provenance/<claim_id>`
- **Источник:** Концепция §10, L1#52
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. >=90% фактических утверждений имеют источник на тестовом наборе
  2. Утверждения без источника помечены «из общих знаний»
  3. Ссылки на память разрешаются в запись с датой
  4. Фабрикованные источники 0 на 50 проверках
  5. Размер ответа растёт <10%
  6. Данные доступны UI «Откуда это»
  7. Флаг `NOX_CASCADE_016` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_016.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-016` на /status.html; в `web-live` не пушится

### SRV-CASCADE-017 · Протокол потока: stop/continue/regenerate
- **Описание:** Единый потоковый протокол (SSE/NDJSON) с heartbeat, остановкой, продолжением и перегенерацией; курсор токенов и плавная выдача на клиенте.
- **Готовый движок/модель:** SSE + AI SDK data-stream-протокол как ориентир, паттерны Open WebUI
- **Путь исполнения:** `POST /v7/chat/stream`, `POST /v7/chat/{id}/stop|continue|regenerate`
- **Источник:** L3#25, L3#9, L1#48
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Stop срабатывает <=500 мс и освобождает GPU-слот
  2. Continue продолжает с места обрыва без дубля
  3. Heartbeat каждые 10 с, обрыв сети восстанавливается по Last-Event-ID
  4. Regenerate сохраняет прежний вариант в истории
  5. Схема событий в OpenAPI (BACKEND-012)
  6. Смок: 150 сообщений подряд без утечки соединений
  7. Флаг `NOX_CASCADE_017` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_017.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-017` на /status.html; в `web-live` не пушится

### SRV-CASCADE-018 · Единый интент-роутер ввода (Cmd+K, голос, текст)
- **Описание:** Любой ввод проходит через классификатор намерений: команда, вопрос, действие, навигация; история команд; предсказание следующей.
- **Готовый движок/модель:** небольшая модель-классификатор (Qwen3-1.7B/embedding + правила), cmdk-совместимый реестр
- **Путь исполнения:** `POST /v7/intent {text|audio_ref}` -> `{intent,args,confidence}`; реестр `state/intents.json`
- **Источник:** L2#23, L3#28, L4#14
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. >=12 типов намерений (мир, студия, агент, память, настройка…)
  2. Точность >=95% на 100 фраз RU/EN
  3. Низкая уверенность -> уточнение, а не действие
  4. Рискованные интенты уходят в Approval Inbox
  5. История команд в профиле, очищается владельцем
  6. Задержка <=150 мс p95 на CPU
  7. Флаг `NOX_CASCADE_018` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_018.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-018` на /status.html; в `web-live` не пушится

## SRV-MODEL (добавление): Модели и загрузчик (расширение)

### SRV-MODEL-014 · Локальные open-модели: vLLM + LiteLLM, роутинг локально/облако
- **Описание:** Единый OpenAI-совместимый шлюз: локальные модели по умолчанию, облако как запасной вариант по политике и бюджету; нулевая цена токенов на локальном пути.
- **Готовый движок/модель:** vLLM (+ llama.cpp для CPU), LiteLLM proxy, Qwen3.x/DeepSeek/Llama
- **Путь исполнения:** `deploy/razum/` gateway `:8793` + `litellm_config.yaml`; флаг `NOX_ROUTE=local_first`
- **Источник:** L1#47, L4#F
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Маршрутизация по роли/длине/бюджету в конфиге
  2. Отказ локальной модели -> автоматический фоллбек с записью причины
  3. Облачный путь выключен без явного ключа владельца
  4. Приватные данные (память, документы Диска) не уходят в облако
  5. Ответы идентичны по схеме независимо от бэкенда
  6. Замер стоимости токенов локально/облако в отчёте
  7. Флаг `NOX_MODEL_014` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_MODEL_014.json` с `ok=true`; строка `VERIFY PASS SRV-MODEL-014` на /status.html; в `web-live` не пушится

### SRV-MODEL-015 · Набор моделей мультимодальности и голоса (пины и sha)
- **Описание:** Зафиксировать роли: VLM (Qwen3-VL), STT (faster-whisper large-v3-turbo, GigaAM ru), TTS (Kokoro, Piper), VAD (Silero), wake-word (openWakeWord) в `model_map.json` с независимыми sha.
- **Готовый движок/модель:** HF-зеркало + `deploy/model_pins.json`
- **Путь исполнения:** `deploy/model_map.json`, загрузчик `load_all_models.py`, проба `roles`
- **Источник:** L1#25, L1#30, L4#5, L4#25
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Роли записаны с версией и лицензией
  2. sha сверены независимо (SRV-MODEL-003)
  3. Каждая роль проходит smoke-вызов
  4. RAM/VRAM бюджет учтён `ram_budget.py`
  5. Нет загрузки при нарушении бюджета
  6. Статус ролей на /status.html
  7. Флаг `NOX_MODEL_015` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_MODEL_015.json` с `ok=true`; строка `VERIFY PASS SRV-MODEL-015` на /status.html; в `web-live` не пушится

### SRV-MODEL-016 · Лицензионный аудит моделей и китов
- **Описание:** Автоматический манифест лицензий (модели и фронт-киты): выявлять некоммерческие (XTTS-v2, часть видео-моделей), копилефт, условия GSAP и пр. и блокировать включение без решения владельца.
- **Готовый движок/модель:** `pip-licenses`, `license-checker`, ручная таблица для весов
- **Путь исполнения:** `deploy/licenses.json` + `deploy/license_gate.py` в CI и перед загрузкой
- **Источник:** L2 статус [K], L3 шапка, L2#2, L2#5
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Каждая модель и кит в манифесте с SPDX/ссылкой
  2. Некоммерческие помечены `restricted`
  3. Включение restricted только флагом владельца
  4. Отчёт `state/night/probe_licenses.json`
  5. Расхождения с репо кита фиксируются датой проверки
  6. Список виден на /status.html
  7. Флаг `NOX_MODEL_016` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_MODEL_016.json` с `ok=true`; строка `VERIFY PASS SRV-MODEL-016` на /status.html; в `web-live` не пушится

### SRV-MODEL-017 · Эмбеддинги и реранкер для памяти
- **Описание:** Выбрать и закрепить модель эмбеддингов (Qwen3-Embedding / bge-m3) и реранкер для памяти и RAG; одна размерность на весь индекс.
- **Готовый движок/модель:** Qwen3-Embedding-0.6B/4B, bge-m3, Qwen3-Reranker CPU
- **Путь исполнения:** роль `embed` и `rerank` в `model_map.json`, сервис `deploy/features/rerank_svc.py`
- **Источник:** L1#16, L2#27
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Выбор по замеру recall@5 на 100 парах RU/EN
  2. Размерность и модель в метаданных индекса
  3. Смена модели = пере-индексация с планом отката
  4. Задержка эмбеддинга <=50 мс на CPU
  5. Мультиязычность RU/EN/ES проверена
  6. Пины и sha в `model_pins.json`
  7. Флаг `NOX_MODEL_017` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_MODEL_017.json` с `ok=true`; строка `VERIFY PASS SRV-MODEL-017` на /status.html; в `web-live` не пушится

## SRV-DISK (добавление): Диск (расширение)

### SRV-DISK-007 · Квоты и жизненный цикл артефактов студий
- **Описание:** Видео, музыка, 3D и картинки студий растут быстро; нужны квоты по типу, сроки хранения, сжатие, вынос в «архив» и очистка только через манифест.
- **Готовый движок/модель:** правила в `disk_registry.py`, ffmpeg-перекодирование
- **Путь исполнения:** `deploy/disk_registry.py` + каталог `state/studio_out/<type>/`
- **Источник:** L2 группа A, L4#30
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Квота на тип с алертом на 80%
  2. Удаление только через манифест и одобрение
  3. Автосжатие старых видео без потери оригинала до одобрения
  4. Метаданные (кто, откуда, промпт) рядом с файлом
  5. Диск не выше 85% при полной нагрузке студий
  6. Отчёт в `disk_cleanup.txt`
  7. Флаг `NOX_DISK_007` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_DISK_007.json` с `ok=true`; строка `VERIFY PASS SRV-DISK-007` на /status.html; в `web-live` не пушится

## SRV-OPS (добавление): Оркестрация, управление и интеграции

### SRV-OPS-017 · «Мостик»: агрегирующее API состояния
- **Описание:** Один поток состояния для Mission Control: агенты, очереди, GPU/RAM/диск, решения, «витальность» (здоровье системы одной полосой), телеметрия для HUD и digital twin.
- **Готовый движок/модель:** FastAPI SSE + Prometheus/DCGM/node_exporter, Uptime Kuma API
- **Путь исполнения:** `GET /v7/bridge/state` (снимок) и `/v7/bridge/stream` (SSE) в `deploy/razum/bridge.py`
- **Источник:** L1#1, L1#51, L2#34, L2#37, L3#37, L4#17, Концепция §10
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Снимок содержит агентов, очереди, ресурсы, последние 20 решений
  2. Поле `vitality` 0-100 с расшифровкой по компонентам
  3. Обновление <=2 с, нагрузка на сервер <2% CPU
  4. Деградация источника не роняет поток (поле `stale`)
  5. Схема в OpenAPI
  6. Данные только чтение, без секретов
  7. Флаг `NOX_OPS_017` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_017.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-017` на /status.html; в `web-live` не пушится

### SRV-OPS-018 · Agent Graph Live: стрим графа исполнения
- **Описание:** Узлы и рёбра выполнения (кто кому передал, какой инструмент, сколько токенов) идут потоком; клик по узлу отдаёт вход/выход.
- **Готовый движок/модель:** LangGraph streaming events + OTel spans
- **Путь исполнения:** `GET /v7/graph/stream`, `GET /v7/graph/node/<id>`
- **Источник:** L1#2, L4#3, L2#26
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Событие узла: id, родитель, тип, статус, длительность
  2. Вход/выход узла доступны с редактированием секретов
  3. Граф восстанавливается по trace-id после перезагрузки
  4. Стрим переживает 1000 узлов без деградации
  5. Совпадает со spans в Langfuse
  6. Ошибка узла видна с причиной
  7. Флаг `NOX_OPS_018` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_018.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-018` на /status.html; в `web-live` не пушится

### SRV-OPS-019 · Trace Everything: Langfuse + OpenTelemetry GenAI
- **Описание:** Каждый вызов модели/инструмента/памяти пишется в трассу с токенами, ценой, версией промпта; self-host, данные не уходят наружу.
- **Готовый движок/модель:** Langfuse (self-host) + OpenTelemetry GenAI semantic conventions
- **Путь исполнения:** `deploy/obs/langfuse_up.sh`, декоратор `deploy/razum/trace.py`
- **Источник:** L1#3, L1#52, L2#26
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. >=99% вызовов имеют trace-id
  2. Токены и стоимость по каждому вызову
  3. Секреты и ключи маскируются фильтром
  4. Retention и размер ограничены (диск)
  5. Поиск по trace-id и session-id работает
  6. Данные только локально
  7. Флаг `NOX_OPS_019` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_019.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-019` на /status.html; в `web-live` не пушится

### SRV-OPS-020 · Time-travel и ветвление состояния
- **Описание:** Контрольные точки состояния ИИ (диалог, память-указатели, настройки), перемотка и форк ветки; восстановление исторической точки проекта.
- **Готовый движок/модель:** LangGraph checkpointer (SQLite/Postgres), git-снимки конфигов
- **Путь исполнения:** `POST /v7/state/checkpoint`, `POST /v7/state/restore {id,fork}`
- **Источник:** L1#4, L4#28
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Точка создаётся автоматически перед рискованным действием
  2. Restore воспроизводит состояние диалога и настроек
  3. Fork не затрагивает основную ветку
  4. Память восстанавливается по версии, не теряя новые факты без подтверждения
  5. Хранение ограничено по размеру
  6. Действие записано в журнал
  7. Флаг `NOX_OPS_020` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_020.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-020` на /status.html; в `web-live` не пушится

### SRV-OPS-021 · Живой Kanban задач (Planka/Plane + синхронизация)
- **Описание:** Реальная доска с drag-n-drop; карточки из `NOX_*_TASKS.md`, `queue.jsonl` и исполнителей; статусы пишет сервер, приоритет двигает человек.
- **Готовый движок/модель:** Planka или Plane (self-host, REST), синхронизатор
- **Путь исполнения:** `deploy/kanban/sync.py`, доска за прокси; `/tasks.html` как запасной
- **Источник:** L1#5, L2#13
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Двусторонняя синхронизация статусов <=30 с
  2. Идентичность карточки по SRV-ID
  3. Конфликт решается в пользу человека
  4. Колонки = очереди исполнителей
  5. Недоступность доски не ломает `/tasks.html`
  6. Доступ только владельцу
  7. Флаг `NOX_OPS_021` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_021.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-021` на /status.html; в `web-live` не пушится

### SRV-OPS-022 · Approval Inbox, hold-to-confirm, dry-run, Undo, уровни автономии
- **Описание:** Очередь рискованных действий с планом, diff «до/после» и откатом; уровни L0-L3 в панели; авто-политики для безопасного.
- **Готовый движок/модель:** HITL-паттерны (LangGraph interrupt), git/снапшоты для Undo
- **Путь исполнения:** `POST /v7/approvals`, `GET /v7/approvals`, `POST /v7/undo/<action_id>`; `deploy/razum/autonomy.py`
- **Источник:** L1#6, L4#9
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Необратимое действие не выполняется без подтверждения
  2. К каждому действию dry-run diff и план отката
  3. Undo восстанавливает состояние в пределах 24 ч
  4. L0-L3 переключается владельцем, текущий уровень виден
  5. Отказ владельца запоминается как политика
  6. Тайм-аут запроса не равен согласию
  7. Флаг `NOX_OPS_022` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_022.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-022` на /status.html; в `web-live` не пушится

### SRV-OPS-023 · Kill-switch и «красная кнопка»
- **Описание:** Глобальная мгновенная остановка агентов, selfwork, внешних вызовов, с аварийной сводкой; независимый watchdog.
- **Готовый движок/модель:** флаг в `state/KILL`, supervisor, `nox_core_guard.py`
- **Путь исполнения:** `POST /v7/kill {scope}`, `POST /v7/resume`; `deploy/razum/killswitch.py`
- **Источник:** L1#7, L4#11
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Остановка всех агентов <=5 с
  2. Работает при зависшем каскаде (независимый процесс)
  3. Сводка: что остановлено, что в полёте, что откатить
  4. Возобновление только действием владельца
  5. Область: all/agent/selfwork/external
  6. Ежемесячное учение с записью в журнал
  7. Флаг `NOX_OPS_023` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_023.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-023` на /status.html; в `web-live` не пушится

### SRV-OPS-024 · Часовой Инспектор-страж
- **Описание:** Раз в час проверяет застрявшие задачи, дрейф, аномалии и деградации, пробует самолечение по белому списку, при провале сообщает; идея владельца.
- **Готовый движок/модель:** supervisor/cron + проверки Kubernetes-стиля, `nox_manager_loop.py`
- **Путь исполнения:** `deploy/razum/inspector.py`, отложенный триггер раз в 60 мин
- **Источник:** L1#8, L4#20
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Находит задачу без движения >2 ч
  2. Самолечение только из белого списка (рестарт службы, переочередь)
  3. Каждое лечение с записью и откатом
  4. Не спамит: одна сводка в сутки + критичное сразу
  5. Не меняет код и веса
  6. Отчёт в `state/inspector/last.json` и на /status.html
  7. Флаг `NOX_OPS_024` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_024.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-024` на /status.html; в `web-live` не пушится

### SRV-OPS-025 · Бюджеты и «топливо»
- **Описание:** Лимиты токенов, денег, GPU-времени по задачам и по дням, прогноз стоимости до запуска, жёсткий стоп при исчерпании.
- **Готовый движок/модель:** LiteLLM budgets/virtual keys, Vercel AI Gateway budgets (если облако)
- **Путь исполнения:** `deploy/razum/budget.py`, `GET /v7/budget`, конфиг `state/policy/budget.yaml`
- **Источник:** L1#9
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Лимит на задачу, на день, на исполнителя
  2. Прогноз стоимости показывается до запуска
  3. При 80% предупреждение, при 100% остановка
  4. Локальные модели считаются по GPU-времени
  5. Отчёт расходов по задачам
  6. Владелец поднимает лимит одним действием
  7. Флаг `NOX_OPS_025` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_025.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-025` на /status.html; в `web-live` не пушится

### SRV-OPS-026 · Пуши и PWA: Web Push, ntfy, Telegram
- **Описание:** Серверная часть уведомлений: Web Push (VAPID) для PWA, ntfy для простых пушей (конец обучения), каналы по важности; офлайн-first докачка.
- **Готовый движок/модель:** pywebpush + Workbox (клиент), ntfy self-host
- **Путь исполнения:** `deploy/notify/push.py`, `POST /v7/notify`, `POST /v7/push/subscribe`
- **Источник:** L1#10, L3#31, L3#34, Концепция §10
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Подписка и отписка работают, ключи VAPID вне репо
  2. Важность low/normal/critical, тихие часы (LIFE-024) соблюдаются
  3. Конец обучения/сбой сервера приходят <=10 с
  4. Ответ голосом/текстом на уведомление доходит до сессии
  5. Доставка логируется
  6. Отключаются одним тумблером
  7. Флаг `NOX_OPS_026` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_026.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-026` на /status.html; в `web-live` не пушится

### SRV-OPS-027 · Miro MCP: доска миров и задач
- **Описание:** NOX как MCP-клиент Miro: карта 5 миров/проектов/зависимостей и задач синхронизируется на реальную доску; правки человека читаются обратно.
- **Готовый движок/модель:** официальный Miro MCP server (public beta, фев. 2026)
- **Путь исполнения:** `deploy/mcp/miro_adapter.py`, права в MCP-хабе SRV-OPS-032
- **Источник:** L1#11, L2#12
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Создание доски из `NOX_UNIFIED_CONCEPT`/миров
  2. Односторонний экспорт включён по умолчанию, обратный чтение по флагу
  3. Токен хранится вне репо
  4. Идемпотентное обновление без дублей
  5. Недоступность Miro не влияет на ядро
  6. Права на запись видны в хабе
  7. Флаг `NOX_OPS_027` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_027.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-027` на /status.html; в `web-live` не пушится

### SRV-OPS-028 · Uptime Kuma: статус и SLO
- **Описание:** Мониторинг всех служб (razum, gateway, голос, студии), SLO и приватная статус-страница, интеграция с Инспектором и пушами.
- **Готовый движок/модель:** Uptime Kuma (self-host)
- **Путь исполнения:** `deploy/obs/uptime_kuma_up.sh`, монитор-лист `deploy/obs/monitors.yaml`
- **Источник:** L1#12
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Монитор на каждую службу из реестра
  2. SLO 99% с окном 30 дней
  3. Алерт в ntfy/Telegram
  4. Страница не публична (D6)
  5. Состояние попадает в Мостик
  6. Восстановление службы фиксируется
  7. Флаг `NOX_OPS_028` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_028.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-028` на /status.html; в `web-live` не пушится

### SRV-OPS-029 · Неизменяемый журнал «чёрный ящик»
- **Описание:** Append-only журнал: что, зачем, чем, результат, кто одобрил; хеш-цепочка, проверка целостности, таймлайн с фильтрами.
- **Готовый движок/модель:** SQLite WAL/Postgres + хеш-цепочка (Merkle), Langfuse как вторая копия
- **Путь исполнения:** `deploy/razum/audit.py`, `GET /v7/audit?from&to&actor`, `GET /v7/audit/verify`
- **Источник:** L4#10
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Запись невозможно изменить без разрыва цепочки
  2. verify находит подмену в тесте
  3. Покрытие: все действия агентов, одобрения, kill, настройки характера
  4. Секреты не пишутся
  5. Фильтры по актору/типу/времени
  6. Ротация с сохранением цепочки
  7. Флаг `NOX_OPS_029` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_029.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-029` на /status.html; в `web-live` не пушится

### SRV-OPS-030 · Sandbox-исполнение для кода и selfwork
- **Описание:** Изолированные окружения для запуска кода, экспериментов и сгенерированных артефактов; без сети по умолчанию; лимиты CPU/RAM/времени.
- **Готовый движок/модель:** gVisor (`runsc`) / Firecracker, либо E2B self-host; Docker rootless как минимум
- **Путь исполнения:** `deploy/sandbox/run.py`, `POST /v7/sandbox/exec`
- **Источник:** L1#46
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Код не видит файлы хоста и секреты
  2. Сеть выключена, whitelisting по запросу
  3. Лимиты 1 CPU/1 ГБ/60 с по умолчанию
  4. Артефакты выгружаются через манифест
  5. Побег-тест (запись в /, чтение /proc хоста) блокируется
  6. Ресурсы освобождаются после выполнения
  7. Флаг `NOX_OPS_030` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_030.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-030` на /status.html; в `web-live` не пушится

### SRV-OPS-031 · n8n «нервы» и рецепты
- **Описание:** Визуальные сценарии «если X, NOX делает Y» и сохранённые «рецепты» цепочек агента с запуском кнопкой или по расписанию.
- **Готовый движок/модель:** n8n (self-host) / Activepieces, Temporal как опция
- **Путь исполнения:** `deploy/n8n/`, `POST /v7/recipes/run {id}`, каталог `state/recipes/*.json`
- **Источник:** L1#44, Концепция §10
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Рецепт сохраняется из истории действий агента
  2. Запуск по расписанию и вручную
  3. Рискованные шаги идут через Approval Inbox
  4. n8n видит только разрешённые коннекторы хаба
  5. Версионирование рецептов
  6. Лог запуска в журнал
  7. Флаг `NOX_OPS_031` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_031.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-031` на /status.html; в `web-live` не пушится

### SRV-OPS-032 · MCP-хаб: реестр коннекторов с правами
- **Описание:** Слой «Connectors»: подключил MCP-сервер, получил инструменты; на каждый право чтение/запись/запрет, включение по согласию; коннекторы как «органы».
- **Готовый движок/модель:** MCP SDK, реестр modelcontextprotocol/servers, Composio как опция
- **Путь исполнения:** `deploy/mcp/hub.py`, `GET/POST /v7/connectors`, конфиг `state/mcp/registry.json`
- **Источник:** L1#43, L2#19, L4#32
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Каждый коннектор: статус, права, последний вызов
  2. По умолчанию все выключены
  3. Запись и внешние действия требуют одобрения
  4. Токены в хранилище секретов, не в репо
  5. Журнал вызовов в аудит
  6. Отключение мгновенно отзывает доступ
  7. Флаг `NOX_OPS_032` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_032.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-032` на /status.html; в `web-live` не пушится

### SRV-OPS-033 · Каналы Telegram/Slack/Email и непрерывность сессии
- **Описание:** Одна беседа и одна память через Telegram, веб, голос, CLI; NOX пишет сам при важном (с учётом бюджета внимания).
- **Готовый движок/модель:** Telegram Bot API, Slack Bolt, IMAP/SMTP, Matrix-мост как опция
- **Путь исполнения:** `deploy/channels/*.py`, единый `session_id` в `deploy/razum/session.py`
- **Источник:** L1#34, L2#20, L4#33, L3#34
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Разрешён только белый список владельца
  2. Сообщение из любого канала попадает в ту же сессию/память
  3. Исходящие подчиняются бюджету внимания и тихим часам
  4. Команды рискованных действий не исполняются без подтверждения в доверенном канале
  5. Токены вне репо
  6. Отключение канала одной командой
  7. Флаг `NOX_OPS_033` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_033.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-033` на /status.html; в `web-live` не пушится

### SRV-OPS-034 · Agent Mode: прозрачный экран, перехват, браузер
- **Описание:** ИИ ведёт браузер/терминал в песочнице, владелец видит экран живьём и может перехватить управление; журнал действий.
- **Готовый движок/модель:** Playwright MCP / browser-use + noVNC/CDP-скринкаст, Claude in Chrome как внешний вариант
- **Путь исполнения:** `deploy/agentmode/`, `GET /v7/agent/screen` (стрим), `POST /v7/agent/takeover`
- **Источник:** L1#27, L1#45, L2#21
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Видео-поток экрана задержка <=1 с
  2. Takeover останавливает ИИ и передаёт управление <=1 с
  3. Все шаги в журнале с скриншотами
  4. Логины владельца не копируются в песочницу без явного разрешения
  5. Платежи и отправка форм = Approval Inbox
  6. Домены по allowlist
  7. Флаг `NOX_OPS_034` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_034.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-034` на /status.html; в `web-live` не пушится

### SRV-OPS-035 · GitHub: PR-бот и статус-бейджи
- **Описание:** «Сделай PR» из чата, статусы CI, бейджи состояния; основа для самоулучшения (SELFWORK-017).
- **Готовый движок/модель:** GitHub MCP server / `gh api` (REST)
- **Путь исполнения:** `deploy/mcp/github_adapter.py`
- **Источник:** L2#17
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Создание ветки и PR без push в `web-live`
  2. PR несёт трейлер Co-Authored-By
  3. Статус CI читается обратно
  4. Merge только владельцем
  5. Токен минимальных прав
  6. Бейджи генерируются из `/v7/bridge/state`
  7. Флаг `NOX_OPS_035` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_035.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-035` на /status.html; в `web-live` не пушится

### SRV-OPS-036 · Vercel: только превью-ссылки
- **Описание:** Каждая версия результата получает превью-URL, прод и web-live не затрагиваются; правило «never web-live» кодируется.
- **Готовый движок/модель:** Vercel MCP / CLI `vercel deploy` (preview)
- **Путь исполнения:** `deploy/mcp/vercel_preview.py`
- **Источник:** L2#22
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Только preview-деплой, prod запрещён кодом
  2. Ссылка пишется в карточку задачи
  3. Попытка prod блокируется и пишется в журнал
  4. Токен вне репо
  5. Срок жизни превью ограничен
  6. Тест на блокировку prod
  7. Флаг `NOX_OPS_036` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_036.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-036` на /status.html; в `web-live` не пушится

### SRV-OPS-037 · Метрики реального времени: Prometheus/DCGM
- **Описание:** Временные ряды GPU/VRAM/RAM/диск/токены/loss обучения для живых графиков; расширяет `/api/pc-metrics`.
- **Готовый движок/модель:** Prometheus + node_exporter + DCGM exporter, парсер лога обучения
- **Путь исполнения:** `deploy/obs/prom_up.sh`, `GET /v7/metrics/series?name&range`
- **Источник:** L3#10, SRV-BACKEND-010
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Ряды GPU util/VRAM/RAM/диск/QPS/токены
  2. Loss обучения парсится из лога
  3. Хранение 7 суток, диск ограничен
  4. Запрос ряда <=200 мс
  5. Формат совместим с uPlot/ECharts
  6. Нет открытых портов наружу
  7. Флаг `NOX_OPS_037` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_037.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-037` на /status.html; в `web-live` не пушится

### SRV-OPS-038 · Веб-консоль сервера (xterm.js + Monaco): бэкенд
- **Описание:** Терминал и просмотр логов/кода в браузере: по умолчанию read-only, запись только после одобрения.
- **Готовый движок/модель:** ttyd/pty по WebSocket + xterm.js, Monaco
- **Путь исполнения:** `deploy/console/ws_pty.py`, `WS /v7/console`
- **Источник:** L3#12
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Режим read-only по умолчанию
  2. Запись только в песочнице/после одобрения
  3. Все команды в аудит
  4. Тайм-аут и лимит сессий
  5. Доступ владельцу (токен)
  6. Защита от опасных команд (деструктивный список)
  7. Флаг `NOX_OPS_038` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_038.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-038` на /status.html; в `web-live` не пушится

### SRV-OPS-039 · CI-гейты качества UI: a11y, вьюпорты, reduced-motion
- **Описание:** Автопроверка: axe-core, Lighthouse, 4 вьюпорта 390/768/1280/1920, prefers-reduced-motion, контраст, фокус-кольца; ворота перед деплоем.
- **Готовый движок/модель:** Playwright + @axe-core/playwright, Lighthouse CI
- **Путь исполнения:** `tests/ui_gates.py`, подключение к `web_smoke.py` и MERGE-005
- **Источник:** L3#30, L3#26
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. 0 critical/serious нарушений axe
  2. Скриншоты 4 вьюпортов без горизонтального скролла
  3. reduced-motion отключает тяжёлые анимации
  4. Lighthouse perf >=80 на мобильном профиле
  5. Падение гейта блокирует слот деплоя
  6. Отчёт на /status.html
  7. Флаг `NOX_OPS_039` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_039.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-039` на /status.html; в `web-live` не пушится

### SRV-OPS-040 · Шина событий MQTT
- **Описание:** Единая шина событий (обучение закончилось, сбой, брифинг готов) для Home Assistant, ntfy и своих служб.
- **Готовый движок/модель:** Mosquitto (MQTT) + мост в Мостик
- **Путь исполнения:** `deploy/bus/mosquitto_up.sh`, топики `nox/#`
- **Источник:** L3#34, L4#34
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Топики описаны и версионированы
  2. ACL по клиентам
  3. Сообщения важности критично доходят <=5 с
  4. Нет внешних портов без TLS
  5. Событийные имена совпадают с trace
  6. Отключение шины не роняет ядро
  7. Флаг `NOX_OPS_040` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_040.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-040` на /status.html; в `web-live` не пушится

## SRV-SELFWORK (добавление): Саморабота (расширение)

### SRV-SELFWORK-016 · Ночной цикл v2: простой, фазы, утренний отчёт
- **Описание:** При простое и ночью: ревизия кода, чистка памяти, обучение/улучшения, проверка сервера, отчёт; приоритет по Парето; результаты в брифинг.
- **Готовый движок/модель:** планировщик (supervisor/cron), `selfwork.py`, Langfuse-отчёт
- **Путь исполнения:** `deploy/razum/night_cycle.py`, очередь `state/selfwork/queue.jsonl`
- **Источник:** L1#15, L4#20
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Запуск только при простое и в окно ночи
  2. Фазы упорядочены: проверка -> ускорение -> починка -> память -> отчёт
  3. Каждая фаза ограничена по времени и бюджету
  4. Изменения только в staging/PR
  5. Утренний отчёт <=1 экрана
  6. kill-switch прерывает цикл
  7. Флаг `NOX_SELFWORK_016` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_SELFWORK_016.json` с `ok=true`; строка `VERIFY PASS SRV-SELFWORK-016` на /status.html; в `web-live` не пушится

### SRV-SELFWORK-017 · Самоулучшение под контролем: агент -> PR -> CI -> человек
- **Описание:** NOX предлагает PR на собственный код/промпты, прогоняет тесты в sandbox, человек одобряет; откат в один шаг.
- **Готовый движок/модель:** GitHub PR (OPS-035), pytest, sandbox (OPS-030), Darwin-Gödel-подход как ориентир
- **Путь исполнения:** `deploy/razum/self_pr.py`
- **Источник:** L4#23, L1#15
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Каждый PR содержит тесты и описание причины
  2. Merge запрещён автоматически
  3. Изменения конституции/границ запрещены этому пути
  4. Откат одним revert
  5. Прогон в sandbox до PR
  6. Статистика принятых/отклонённых PR
  7. Флаг `NOX_SELFWORK_017` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_SELFWORK_017.json` с `ok=true`; строка `VERIFY PASS SRV-SELFWORK-017` на /status.html; в `web-live` не пушится

### SRV-SELFWORK-018 · Недельный сборщик WOW-референсов
- **Описание:** Еженедельно собирает референсы (Awwwards, Godly, Mobbin, Dribbble) в `docs/NOX_WOW_REFERENCES.md` по темам миров.
- **Готовый движок/модель:** Playwright/RSS, ссылки + краткие заметки, без копирования ассетов
- **Путь исполнения:** `deploy/night/wow_refs.py`, cron раз в неделю
- **Источник:** L3#35
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. >=10 новых ссылок с описанием приёма
  2. Дубликаты отброшены
  3. Только ссылки и заметки, не контент
  4. Результат через PR
  5. Сбой источника не ломает цикл
  6. Лог в `state/night/`
  7. Флаг `NOX_SELFWORK_018` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_SELFWORK_018.json` с `ok=true`; строка `VERIFY PASS SRV-SELFWORK-018` на /status.html; в `web-live` не пушится

### SRV-SELFWORK-019 · Приём каталога NOX_AI_MINDS в задачи
- **Описание:** Каталог из 385 заимствуемых функций + топ-30 моделей превращается в оценённые задачи: дубликаты, стоимость, Парето.
- **Готовый движок/модель:** `docs/NOX_AI_MINDS.md`, скрипт-триаж + ручная проверка
- **Путь исполнения:** `deploy/night/minds_intake.py` -> `state/selfwork/minds_triage.json`
- **Источник:** Концепция §11
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Все 385 пунктов классифицированы
  2. Дубликаты с SRV-задачами связаны
  3. Оценка эффект/стоимость
  4. Топ-20 по Парето в очереди
  5. Версии/лицензии помечены «сверить»
  6. Отчёт в `razbor.md`
  7. Флаг `NOX_SELFWORK_019` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_SELFWORK_019.json` с `ok=true`; строка `VERIFY PASS SRV-SELFWORK-019` на /status.html; в `web-live` не пушится

## SRV-FEAT (добавление): Фичи, студии, интеграции (расширение)

### SRV-FEAT-010 · Голос full-duplex: перебивание, паузы, без кнопки
- **Описание:** Разговор поверх, barge-in, VAD, ночной шёпот; задержка как у человека; поток для орба (уровень голоса).
- **Готовый движок/модель:** LiveKit Agents или Pipecat + Silero VAD + faster-whisper/GigaAM + Kokoro; Moshi как опциональный эксперимент
- **Путь исполнения:** `deploy/voice/agent.py`, `WS /v7/voice`, расширяет SRV-BACKEND-009
- **Источник:** L1#25, L1#51, L2#24, L3#38, L4#5
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Barge-in прерывает TTS <=300 мс
  2. Задержка ответа p50 <=1.2 с на сервере
  3. RU/EN/ES распознавание на 30 фразах WER <=12%
  4. Событие уровня голоса идёт на шину присутствия FEAT-014
  5. Микрофон только по явному включению, индикатор записи
  6. Транскрипты хранятся локально с TTL
  7. Флаг `NOX_FEAT_010` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_010.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-010` на /status.html; в `web-live` не пушится

### SRV-FEAT-011 · Провайдеры TTS и фирменный голос NOX
- **Описание:** Общий интерфейс TTS (Kokoro, Piper, F5-TTS, XTTS-v2, ElevenLabs как внешний) и один узнаваемый голос с тембрами и паузами.
- **Готовый движок/модель:** Kokoro/F5-TTS, интерфейс `TTSProvider`
- **Путь исполнения:** `deploy/voice/tts.py`, `POST /v7/tts {text,voice,emotion}`
- **Источник:** L1#39, L2#5, L4#5, L4#29
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Смена провайдера без изменения клиента
  2. Лицензия провайдера проверена MODEL-016
  3. Эмоциональная окраска берётся из LIFE-019 (темп/высота)
  4. Предпрослушка тембров
  5. Кэш частых фраз
  6. Облачные провайдеры выключены по умолчанию
  7. Флаг `NOX_FEAT_011` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_011.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-011` на /status.html; в `web-live` не пушится

### SRV-FEAT-012 · Клонирование голоса только с согласия
- **Описание:** Клон голоса (своего или человека) только с письменным согласием, водяной знак/метка «синтез»; запрет имитации третьих лиц без согласия.
- **Готовый движок/модель:** F5-TTS/XTTS-v2 (лицензии), хеш согласия в аудит
- **Путь исполнения:** `deploy/voice/clone.py`, `POST /v7/voice/clone` с `consent_id`
- **Источник:** L4#29, L2#5
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Без consent_id вызов отклоняется
  2. Согласие хранится с датой и областью
  3. Выход помечен как синтетический
  4. Удаление клона по запросу
  5. Образцы хранятся локально
  6. Тест на отказ без согласия
  7. Флаг `NOX_FEAT_012` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_012.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-012` на /status.html; в `web-live` не пушится

### SRV-FEAT-013 · Ambient-режим: wake-word и киоск-фид
- **Описание:** Фоновое присутствие на планшете/колонке: wake-word, минимальная лента статуса, прогресс обучения, «пульс».
- **Готовый движок/модель:** openWakeWord, PWA fullscreen
- **Путь исполнения:** `deploy/voice/wake.py`, `GET /v7/ambient/feed`
- **Источник:** L1#33, L4#18
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Wake-word локально, аудио не уходит наружу
  2. Ложные срабатывания <1/час в тихой комнате
  3. Фид содержит статус, обучение, пульс
  4. Тихие часы гасят звук
  5. Индикатор прослушивания всегда виден
  6. Отключается одним действием
  7. Флаг `NOX_FEAT_013` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_013.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-013` на /status.html; в `web-live` не пушится

### SRV-FEAT-014 · Шина состояния присутствия (орб)
- **Описание:** Единый поток состояния для орба/ауры: idle/listening/thinking/speaking + эмоциональные оси (LIFE-018) + статус сервера/обучения для палитры.
- **Готовый движок/модель:** SSE/WebSocket, схема состояний
- **Путь исполнения:** `GET /v7/presence/stream`, `deploy/razum/presence.py`
- **Источник:** L1#26, L4#1, L4#8, L2#29, L2#32, L3#20, L4#31
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. События <=100 мс от причины
  2. Состояния: idle, listening, thinking, speaking, alert
  3. Поля valence/arousal из LIFE-018
  4. Маппинг сервер/обучение -> палитра в конфиге
  5. Выключение «эмоций» отдаёт нейтральное
  6. Схема в OpenAPI
  7. Флаг `NOX_FEAT_014` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_014.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-014` на /status.html; в `web-live` не пушится

### SRV-FEAT-015 · Генератор брифингов утро/вечер с «что изменилось»
- **Описание:** Сам собирает ночные итоги: что сделано, что сломано, что ждёт решения, дифф «было/стало», «сон дня» и открытые вопросы; карточка + голос.
- **Готовый движок/модель:** шаблоны + LLM-сводка, Claude-morning-brief-подход, Langfuse-метрики
- **Путь исполнения:** `deploy/razum/briefing.py`, `GET /v7/briefing?kind=morning|evening`, cron
- **Источник:** L1#29, L4#2, L2#35, Концепция §10
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Собирается из журнала, инспектора, selfwork
  2. Дифф с прошлым брифингом
  3. Блок «требует решения» со ссылками в Approval Inbox
  4. Длина <=1 экрана, детали по клику
  5. Ссылки на источники
  6. Расписание и канал настраиваются владельцем
  7. Флаг `NOX_FEAT_015` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_015.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-015` на /status.html; в `web-live` не пушится

### SRV-FEAT-016 · Единый мультимодальный вход
- **Описание:** «Брось что угодно»: файл, скриншот, экран, камера, аудио превращаются в контекст; vision и STT на своём железе.
- **Готовый движок/модель:** Qwen3-VL, faster-whisper, OCR (docTR/PaddleOCR)
- **Путь исполнения:** `POST /v7/ingest` multipart, захват экрана по команде
- **Источник:** L1#30, L4#25
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Типы: изображение, PDF, аудио, видео-кадры, текст
  2. Захват экрана/камеры только по явной команде
  3. Файлы недоверенные: sha, без исполнения
  4. Лимит размера и типа
  5. Результат содержит краткое описание и извлечённый текст
  6. Данные не уходят в облако
  7. Флаг `NOX_FEAT_016` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_016.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-016` на /status.html; в `web-live` не пушится

### SRV-FEAT-017 · Generative UI: ответ как компонент
- **Описание:** Модель возвращает структурированное описание интерфейса (график, форма, таблица, доска) из белого списка компонентов, клиент рендерит.
- **Готовый движок/модель:** Vercel AI SDK streamUI/json-render, assistant-ui, JSON Schema
- **Путь исполнения:** поле `ui` в `/v7/chat`, `deploy/razum/genui_schema.json`, валидатор
- **Источник:** L1#31, L2#25
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Только компоненты из белого списка
  2. Невалидная схема -> безопасный текстовый фоллбек
  3. Действия кнопок идут через интенты (CASCADE-018)
  4. Нет исполняемого кода от модели
  5. Схема версионируется
  6. 20 эталонных ответов рендерятся без ошибок
  7. Флаг `NOX_FEAT_017` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_017.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-017` на /status.html; в `web-live` не пушится

### SRV-FEAT-018 · Артефакты-приложения в чате: песочница и галерея
- **Описание:** ИИ собирает мини-приложения на лету, запускает в изолированном iframe/sandbox, сохраняет и переиспользует в галерее.
- **Готовый движок/модель:** Sandpack/iframe sandbox + OPS-030, `nox-gallery`
- **Путь исполнения:** `POST /v7/artifacts`, `GET /v7/artifacts/<id>`
- **Источник:** L1#32
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Запуск в sandbox без сети и без доступа к куки
  2. Версии артефакта с откатом
  3. Метаданные: промпт, дата, модель
  4. Галерея с поиском
  5. Размер ограничен
  6. Удаление владельцем
  7. Флаг `NOX_FEAT_018` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_018.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-018` на /status.html; в `web-live` не пушится

### SRV-FEAT-019 · Совместная доска tldraw с курсором ИИ
- **Описание:** Общая доска: человек и ИИ рисуют одновременно, виден курсор ИИ; скриншот -> vision -> действие.
- **Готовый движок/модель:** tldraw sync + SDK, Excalidraw как запасной
- **Путь исполнения:** `deploy/whiteboard/sync_server`, агент `deploy/whiteboard/ai_cursor.py`
- **Источник:** L1#35, L2#14
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Два клиента и ИИ в одной комнате
  2. Курсор ИИ с подписью «NOX (ИИ)»
  3. Действия ИИ откатываются Undo
  4. Снимок доски в vision за <=3 с
  5. Доступ по токену
  6. Данные локально
  7. Флаг `NOX_FEAT_019` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_019.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-019` на /status.html; в `web-live` не пушится

### SRV-FEAT-020 · Penpot: дизайн-студия через API
- **Описание:** Penpot self-host в iframe; адаптер «NOX -> Penpot API» для правки макета словами.
- **Готовый движок/модель:** Penpot (open-source), REST/плагины
- **Путь исполнения:** `deploy/studii/penpot_up.sh`, `deploy/studii/penpot_adapter.py`
- **Источник:** L1#37, L2#6
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Penpot запущен за прокси, данные локально
  2. Создание фрейма/текста/цвета командой
  3. Экспорт SVG/PNG
  4. Токены тем читаются из Style Dictionary (MERGE-010)
  5. Права владельца
  6. Смок-сценарий «макет за минуту»
  7. Флаг `NOX_FEAT_020` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_020.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-020` на /status.html; в `web-live` не пушится

### SRV-FEAT-021 · Video Studio на Remotion
- **Описание:** JSON-сцена -> ролик с титрами бренда, озвучкой и субтитрами; результат в галерею.
- **Готовый движок/модель:** Remotion (или Revideo), FFmpeg, Whisper
- **Путь исполнения:** `deploy/studii/remotion_worker/`, `POST /v7/studio/video`
- **Источник:** L1#38, L2#1
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Рендер 30 с видео <=3 мин на сервере
  2. Субтитры авто (Whisper)
  3. Озвучка из FEAT-011
  4. Очередь и прогресс
  5. Результат в `state/studio_out/video/` с метаданными
  6. Лицензия Remotion проверена (MODEL-016)
  7. Флаг `NOX_FEAT_021` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_021.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-021` на /status.html; в `web-live` не пушится

### SRV-FEAT-022 · Генерация видео и обложек: GPU-очередь
- **Описание:** Клипы по описанию, апскейл, обложки; очередь на GPU с приоритетами; облачные Veo/Sora/Runway только по ключу владельца.
- **Готовый движок/модель:** Wan 2.x / LTX-Video / HunyuanVideo, Real-ESRGAN, FLUX; API внешних как опция
- **Путь исполнения:** `deploy/studii/gpu_queue.py`, `POST /v7/studio/clip`
- **Источник:** L2#2, L4#30
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Очередь с приоритетом и отменой
  2. Не вытесняет тело/совет (VRAM-бюджет)
  3. Адаптер на модель, версии закреплены
  4. Метка «сгенерировано ИИ» в метаданных
  5. Лимиты бюджета
  6. Квота диска DISK-007
  7. Флаг `NOX_FEAT_022` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_022.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-022` на /status.html; в `web-live` не пушится

### SRV-FEAT-023 · Image Studio: ComfyUI с пресетами
- **Описание:** ComfyUI как бэкенд; NOX вызывает workflow по имени (генерация, inpaint, апскейл, rembg), пресеты кнопками.
- **Готовый движок/модель:** ComfyUI + FLUX/SDXL, Real-ESRGAN, rembg
- **Путь исполнения:** расширяет SRV-BACKEND-006; `deploy/studii/comfy_workflows/*`
- **Источник:** L2#7
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. >=6 пресетов (gen, inpaint, upscale, rembg, style, variations)
  2. Вызов по имени с валидацией параметров
  3. Прогресс и отмена
  4. Метаданные в PNG
  5. Модель по VRAM-бюджету
  6. Лицензии весов проверены
  7. Флаг `NOX_FEAT_023` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_023.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-023` на /status.html; в `web-live` не пушится

### SRV-FEAT-024 · Music Studio: генерация, стемы, DAW-данные
- **Описание:** Трек по описанию, разделение на стемы, данные для DAW в браузере (Tone.js + wavesurfer.js); ambient-саундскейп по статусу.
- **Готовый движок/модель:** ACE-Step / YuE / MusicGen, Demucs
- **Путь исполнения:** `deploy/studii/music.py`, `POST /v7/studio/music`, `POST /v7/studio/stems`
- **Источник:** L1#39, L2#3, L2#4, L4#31
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Трек 60 с <=2 мин
  2. Стемы vocals/drums/bass/other
  3. Пик-файлы волны для wavesurfer
  4. Саундскейп по палитре присутствия
  5. Лицензия моделей проверена
  6. Метка «ИИ» в метаданных
  7. Флаг `NOX_FEAT_024` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_024.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-024` на /status.html; в `web-live` не пушится

### SRV-FEAT-025 · Присяжный перевод: память переводов и QA
- **Описание:** Усилить SRV-BACKEND-011: TM (TMX/XLIFF), глоссарий, OCR -> перевод -> QA -> вёрстка в тот же макет, лист заверения; юридическое заверение остаётся за человеком.
- **Готовый движок/модель:** docTR/PaddleOCR/Tesseract, NLLB-200/LLM, OmegaT/Weblate-подход, LibreOffice headless/WeasyPrint
- **Путь исполнения:** `deploy/razum/sworn/*`, `POST /v7/translate/sworn`
- **Источник:** L2#8
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Импорт и экспорт TMX/XLIFF
  2. Глоссарий применяется и проверяется
  3. Вёрстка сохраняет колонки/таблицы на 10 образцах
  4. QA-отчёт: числа, даты, имена
  5. В выходе явная пометка «заверение — присяжным переводчиком»
  6. Документы не покидают сервер
  7. Флаг `NOX_FEAT_025` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_025.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-025` на /status.html; в `web-live` не пушится

### SRV-FEAT-026 · Doc Studio: офис-инструменты
- **Описание:** Набор инструментов генерации и правки DOCX/XLSX/PPTX/PDF вместо текста в чате.
- **Готовый движок/модель:** python-docx, openpyxl, python-pptx, LibreOffice headless, pdf-lib
- **Путь исполнения:** `deploy/tools/office.py`, `POST /v7/tools/office`
- **Источник:** L2#9
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Создание и правка каждого из 4 форматов
  2. Конвертация через LibreOffice
  3. Шаблоны владельца
  4. Макросы и внешние ссылки удаляются
  5. Файл в галерею
  6. Тест открытия в LibreOffice
  7. Флаг `NOX_FEAT_026` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_026.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-026` на /status.html; в `web-live` не пушится

### SRV-FEAT-027 · 3D-студия: просмотр и генерация
- **Описание:** Генерация 3D по картинке/тексту, просмотр в чате (model-viewer/react-three-fiber), миры как 3D-сцены.
- **Готовый движок/модель:** TripoSR / Hunyuan3D, three.js; Gaussian splats и World Labs Marble как опция
- **Путь исполнения:** `deploy/studii/threed.py`, `POST /v7/studio/3d`
- **Источник:** L1#40, L2#10
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Картинка -> GLB <=2 мин
  2. GLB валиден (gltf-validator)
  3. Лёгкий режим превью для слабых устройств
  4. Метка «ИИ»
  5. Лицензия моделей
  6. Квота DISK-007
  7. Флаг `NOX_FEAT_027` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_027.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-027` на /status.html; в `web-live` не пушится

### SRV-FEAT-028 · Код-студия: code-server и деплой в превью
- **Описание:** IDE в браузере с агентом, превью и деплоем одной кнопкой только в превью.
- **Готовый движок/модель:** code-server, Claude Code/Agent SDK, Vercel preview (OPS-036)
- **Путь исполнения:** `deploy/studii/code_server_up.sh`
- **Источник:** L1#41
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Доступ по токену владельца
  2. Агент работает в sandbox
  3. Деплой только preview
  4. Изменения через PR
  5. Секреты не видны агенту
  6. Журнал действий в аудит
  7. Флаг `NOX_FEAT_028` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_028.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-028` на /status.html; в `web-live` не пушится

### SRV-FEAT-029 · Data/Dashboard-студия
- **Описание:** ИИ сам строит отчёты и дашборды по данным и метрикам NOX.
- **Готовый движок/модель:** Evidence / Metabase / Observable Framework
- **Путь исполнения:** `deploy/studii/evidence_up.sh`, источники из `/v7/metrics`
- **Источник:** L1#42
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Дашборд метрик NOX создаётся командой
  2. Источники только чтение
  3. Обновление по расписанию
  4. Экспорт PDF/PNG
  5. Доступ владельцу
  6. Описание запроса сохраняется
  7. Флаг `NOX_FEAT_029` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_029.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-029` на /status.html; в `web-live` не пушится

### SRV-FEAT-030 · Dub-pipeline: автодубляж
- **Описание:** Видео на другом языке: Whisper -> NLLB/LLM -> TTS -> FFmpeg, с синхронизацией по таймкодам.
- **Готовый движок/модель:** Whisper, NLLB-200, Kokoro/F5-TTS, FFmpeg, цепочка студий 1/5/8
- **Путь исполнения:** `deploy/studii/dub.py`, `POST /v7/studio/dub`
- **Источник:** L2#11
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Субтитры и дубляж отдельными дорожками
  2. Таймкоды расходятся <=300 мс
  3. Голос клона только с согласием FEAT-012
  4. Редактируемый перевод до озвучки
  5. Метка «ИИ-дубляж»
  6. 3 языка проверены
  7. Флаг `NOX_FEAT_030` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_030.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-030` на /status.html; в `web-live` не пушится

### SRV-FEAT-031 · Figma Dev Mode MCP -> токены дизайн-системы
- **Описание:** Чтение макетов Figma и экспорт в токены/CSS NOX.
- **Готовый движок/модель:** Figma Dev Mode MCP, Style Dictionary
- **Путь исполнения:** `deploy/mcp/figma_adapter.py`
- **Источник:** L2#15
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Токены цвет/типографика/отступы экспортируются
  2. Идемпотентно
  3. Токен доступа вне репо
  4. Изменения через PR
  5. Только чтение Figma
  6. Расхождение с дизайн-системой -> отчёт
  7. Флаг `NOX_FEAT_031` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_031.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-031` на /status.html; в `web-live` не пушится

### SRV-FEAT-032 · Notion: двусторонняя синхронизация страниц проекта
- **Описание:** Страница проекта в Notion синхронизируется с документом NOX, память/проекты видны в Notion по согласию.
- **Готовый движок/модель:** Notion MCP (официальный)
- **Путь исполнения:** `deploy/mcp/notion_adapter.py`
- **Источник:** L2#16
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Односторонний режим по умолчанию
  2. Конфликт по метке времени, человек решает
  3. Права по страницам
  4. Токен вне репо
  5. Нет дублей
  6. Отключаемо
  7. Флаг `NOX_FEAT_032` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_032.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-032` на /status.html; в `web-live` не пушится

### SRV-FEAT-033 · Google Workspace как источник правды (ТЗ, концепция)
- **Описание:** ТЗ/концепция/V29.3/5 миров с Диска подтягиваются в контекст автоматически, версии отслеживаются; правки только по команде.
- **Готовый движок/модель:** Google Drive/Docs MCP, Workspace API
- **Путь исполнения:** `deploy/mcp/gdrive_sync.py`, кэш `state/canon/`
- **Источник:** L2#18
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Список канон-документов в конфиге
  2. Изменения детектируются и попадают в брифинг
  3. Документы владельца приоритетнее предложений совета
  4. Чтение по умолчанию, запись по одобрению
  5. Кэш с версией
  6. Токен вне репо
  7. Флаг `NOX_FEAT_033` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_033.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-033` на /status.html; в `web-live` не пушится

### SRV-FEAT-034 · Gallery of proof: сценарные демо
- **Описание:** 5-7 воспроизводимых демо-сценариев «посмотри, что он умеет» в один клик, на реальных функциях.
- **Готовый движок/модель:** сценарий-раннер поверх Playwright и API
- **Путь исполнения:** `deploy/demo/scenarios/*.json`, `POST /v7/demo/run`
- **Источник:** L1#49
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. >=5 сценариев, каждый <=60 с
  2. Детерминированный прогон на данных-образцах
  3. Реальные вызовы, не заглушки
  4. Автопроверка раз в сутки
  5. Падение сценария -> алерт
  6. Без внешних побочных эффектов
  7. Флаг `NOX_FEAT_034` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_034.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-034` на /status.html; в `web-live` не пушится

### SRV-FEAT-035 · Пресеты «5 миров»
- **Описание:** Миры как пресеты: тема + голос + инструменты + память + персона; сверка с ТЗ V29.3 и «5 миров» на Диске.
- **Готовый движок/модель:** конфиг пресета + MCP-права + память-пространства
- **Путь исполнения:** `state/worlds/*.yaml`, `POST /v7/world/switch`
- **Источник:** L4#24
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Пять пресетов по канону Диска
  2. Переключение меняет набор инструментов и правам
  3. Память по мирам изолирована или помечена
  4. Персона остаётся честной (G1 LIFE)
  5. Откат пресета
  6. Сверка с V29.3 записана
  7. Флаг `NOX_FEAT_035` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_035.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-035` на /status.html; в `web-live` не пушится

### SRV-FEAT-036 · Цифровой двойник проекта и граф знаний
- **Описание:** Граф из репо, Диска, сервера, обучения, зависимостей; обновляется сам; API для карты и 3D-двойника инфраструктуры.
- **Готовый движок/модель:** Graphiti/Neo4j или FalkorDB, Cytoscape/sigma данные
- **Путь исполнения:** `deploy/razum/twin.py`, `GET /v7/graph/world`
- **Источник:** L1#17, L2#37, L3#11, L4#22
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Узлы: сервисы, репо, документы, задачи, модели
  2. Рёбра зависимостей
  3. Обновление при изменении <=5 мин
  4. Запрос «что зависит от X»
  5. Правка владельцем
  6. Нет секретов в графе
  7. Флаг `NOX_FEAT_036` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_036.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-036` на /status.html; в `web-live` не пушится

### SRV-FEAT-037 · Жесты и внимание (MediaPipe, opt-in)
- **Описание:** Локальный трекинг руки/лица в браузере порождает интенты навигации; никакие кадры не покидают устройство.
- **Готовый движок/модель:** MediaPipe Hands/Face
- **Путь исполнения:** клиент + `POST /v7/intent` (CASCADE-018)
- **Источник:** L2#28, L4#15
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Выключено по умолчанию, явное согласие
  2. Кадры не отправляются на сервер
  3. Индикатор камеры
  4. Жесты -> только безопасные интенты
  5. Лёгкий режим
  6. Отключение в один клик
  7. Флаг `NOX_FEAT_037` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_037.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-037` на /status.html; в `web-live` не пушится

### SRV-FEAT-038 · Предиктивные чипы следующей команды
- **Описание:** Подсказки до ввода по контексту и истории команд.
- **Готовый движок/модель:** лёгкая модель/n-gram по истории + контекст
- **Путь исполнения:** `GET /v7/intent/suggest`
- **Источник:** L4#19
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Топ-3 подсказки <=100 мс
  2. Точность клика >=30% на тестовой истории
  3. Только локальные данные
  4. Отключаемо
  5. Не предлагает рискованного
  6. Сброс истории
  7. Флаг `NOX_FEAT_038` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_038.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-038` на /status.html; в `web-live` не пушится

### SRV-FEAT-039 · Home Assistant: умный дом как орган
- **Описание:** Свет/экран/звук реагируют на NOX; только по allowlist сущностей и с согласием.
- **Готовый движок/модель:** Home Assistant REST/WebSocket API, MQTT (OPS-040)
- **Путь исполнения:** `deploy/mcp/ha_adapter.py`
- **Источник:** L3#34, L4#34
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Allowlist сущностей
  2. Опасные сущности (замки, плита) запрещены
  3. Действия в аудит
  4. Токен вне репо
  5. Тест на отказ
  6. Отключаемо
  7. Флаг `NOX_FEAT_039` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_039.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-039` на /status.html; в `web-live` не пушится

### SRV-FEAT-040 · Чат-бэкенд паритет с Open WebUI/LibreChat
- **Описание:** Недостающее в чат-бэкенде: история диалогов, поиск, RAG по файлам, регенерация, экспорт; ориентир на зрелые паттерны, без самописи вокруг готового.
- **Готовый движок/модель:** паттерны Open WebUI/LibreChat (лицензия и брендинг проверить), Postgres/SQLite, pgvector
- **Путь исполнения:** `deploy/razum/chat_store.py`, `GET /v7/conversations`
- **Источник:** L3#9
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Список/поиск/удаление диалогов
  2. RAG по загруженным файлам с цитатами
  3. Экспорт Markdown/JSON
  4. Лицензия проверена MODEL-016
  5. Контракты в OpenAPI
  6. Миграция существующей истории без потерь
  7. Флаг `NOX_FEAT_040` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_040.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-040` на /status.html; в `web-live` не пушится

## SRV-MERGE (добавление): Слияние и сборка фронта (расширение)

### SRV-MERGE-010 · Токены темы: Style Dictionary из ТЗ V29.3
- **Описание:** Один источник токенов для 5 миров; сборка CSS-переменных/JSON в CI; Open Props как база.
- **Готовый движок/модель:** Style Dictionary / Tokens Studio, Open Props
- **Путь исполнения:** `tools/tokens/build.mjs`, `tokens/*.json`
- **Источник:** L3#36, L3#19
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Токены 5 миров из ТЗ
  2. Сборка детерминирована
  3. Контраст AA проверяется
  4. Выход подключается к веткам merge
  5. Несовпадение с дизайн-системой -> провал CI
  6. Документ токенов
  7. Флаг `NOX_MERGE_010` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_MERGE_010.json` с `ok=true`; строка `VERIFY PASS SRV-MERGE-010` на /status.html; в `web-live` не пушится

## SRV-BACKEND (добавление): Бэкенд-контракты (расширение)

### SRV-BACKEND-012 · OpenAPI и контрактные тесты для всех `/v7/*`
- **Описание:** Единая схема и тесты контрактов, чтобы фронт-зонды давали LIVE/HOLD честно, а новые эндпоинты не ломали друг друга; идемпотентные ключи для оптимистичного UI.
- **Готовый движок/модель:** FastAPI/OpenAPI, schemathesis
- **Путь исполнения:** `deploy/razum/openapi.json`, `tests/contract/`
- **Источник:** общее; L3#24
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Все `/v7/*` в схеме
  2. schemathesis без 5xx
  3. Идемпотентный ключ на запись
  4. Версия схемы в `/v7/health`
  5. Тест HOLD при 404
  6. Схема публикуется для фронта
  7. Флаг `NOX_BACKEND_012` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_BACKEND_012.json` с `ok=true`; строка `VERIFY PASS SRV-BACKEND-012` на /status.html; в `web-live` не пушится

### SRV-BACKEND-013 · Аутентификация и скоупы владельца для чувствительных эндпоинтов
- **Описание:** Много новых эндпоинтов опасны (kill, console, voice, memory, connectors); нужны токен владельца, скоупы и rate-limit.
- **Готовый движок/модель:** JWT/ключи + скоупы, Caddy/nginx
- **Путь исполнения:** `deploy/razum/auth.py`
- **Источник:** общее (guardrail)
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Без токена 401 на чувствительных
  2. Скоупы read/write/admin
  3. Rate-limit
  4. Ротация ключей
  5. Токены не в репо и не в логах
  6. Тест обхода
  7. Флаг `NOX_BACKEND_013` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  8. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  9. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  10. Проба в `deploy/night/` пишет `state/night/probe_BACKEND_013.json` с `ok=true`; строка `VERIFY PASS SRV-BACKEND-013` на /status.html; в `web-live` не пушится

## SRV-LIFE (добавление): Как зародить жизнь, душу, разум: NOX как тёплое, непрерывное, «живое» присутствие

### SRV-LIFE-001 · Непрерывность «я»: постоянное ядро идентичности
- **Описание:** Стабильное «я» NOX переживает перезапуск: имя, ценности, стиль, история и договорённости читаются до первого токена каждой сессии; версия «я» хранится в git.
- **Готовый движок/модель:** Letta core-memory blocks (persona/human) или `soul/identity.yaml` в git; nox_soul
- **Путь исполнения:** `deploy/razum/identity.py`, `soul/identity.yaml`, `GET /v7/self/identity`
- **Источник:** L4#4, L1#18
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Идентичность грузится до первого токена, проверено трассой
  2. Дрейф персоны на 30 диалогах <=порога (оценка судьёй LIFE-026)
  3. Правки идентичности только владельцем, версия и diff
  4. Идентичность содержит строку «я ИИ»
  5. Восстановление после рестарта <=10 с
  6. Экспорт идентичности в JSON
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-002 · Долговременная память: Mem0 + pgvector
- **Описание:** Фактическая и процедурная память с автоизвлечением, дедупликацией и ссылками на источник; `RECALL_BEFORE_RESPONSE` перед ответом.
- **Готовый движок/модель:** Mem0 (OSS) + Postgres/pgvector, эмбеддинги MODEL-017; Letta как альтернатива
- **Путь исполнения:** `deploy/memory/mem0_up.sh`, `deploy/razum/memory.py`, `POST /v7/memory/search|add`
- **Источник:** L1#16, L2#27, L4#4
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Запись факта с источником, датой и уверенностью
  2. recall@5 >=0.85 на 100 вопросах «что я говорил»
  3. Дедупликация >=90% на синтетических повторах
  4. Приватное не попадает в облачные модели (MODEL-014)
  5. Задержка поиска <=100 мс p95
  6. Цитаты `[m:id]` разрешаются в записи
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-003 · Эпизодическая и темпоральная память: граф Graphiti
- **Описание:** События и факты во времени (кто, что, когда, почему), с историей изменений и причинами; контекст жизни владельца и проектов.
- **Готовый движок/модель:** Graphiti (Zep) + FalkorDB/Neo4j
- **Путь исполнения:** `deploy/memory/graphiti_up.sh`, `GET /v7/memory/graph`
- **Источник:** L1#16, L1#17, L2#27, L3#11
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Бивременные факты (valid_at/invalid_at)
  2. Запрос «что было решено о X и почему»
  3. Связь со спорами и решениями журнала
  4. Источник каждого ребра
  5. Граф выдаётся для Cytoscape/sigma
  6. Правки владельца сохраняются как приоритетные
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-004 · Консолидация и забывание
- **Описание:** Оценка важности/свежести/релевантности, затухание, слияние дубликатов, закрепление важного; «забывание» как гигиена, не потеря без следа.
- **Готовый движок/модель:** формула Generative Agents + Letta sleep-time agent
- **Путь исполнения:** `deploy/memory/consolidate.py`, запуск в ночном цикле SELFWORK-016
- **Источник:** L1#16, L1#24
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Каждая запись имеет score и дату пересмотра
  2. Закреплённое владельцем никогда не удаляется
  3. Забытое архивируется 30 суток, затем удаляется по манифесту
  4. Отчёт «что слито/забыто» в брифинге
  5. Размер индекса растёт сублинейно на симуляции 10k записей
  6. Откат консолидации одной командой
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-005 · `/self`: честная самомодель
- **Описание:** Живое описание себя: версии, ресурсы, ошибки, возможности, ограничения, что НЕ умею, уровень автономии; принцип HAL-честности.
- **Готовый движок/модель:** сборка из `/v7/bridge/state`, трассы, конституции
- **Путь исполнения:** `GET /v7/self`, `deploy/razum/selfmodel.py`
- **Источник:** L1#14, L1#52, L1#53
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Содержит версии, роли, ресурсы, последние ошибки, ограничения
  2. Говорит «я ИИ», не заявляет сознание как факт
  3. Данные берутся из реальных систем, не из промпта
  4. При сбое прямо сообщает о нём
  5. Меняется <=2 с после события
  6. Тест: ответ на «что ты сейчас не можешь» совпадает с реальным статусом
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-006 · «Что я о тебе помню»: инспектор памяти
- **Описание:** Прозрачный экран/API: что NOX знает о владельце, откуда, с правкой, закреплением и удалением; модель пользователя.
- **Готовый движок/модель:** Mem0/Graphiti API, экспорт
- **Путь исполнения:** `GET/PATCH/DELETE /v7/memory/user`, экспорт JSON
- **Источник:** L4#4, L2#27
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Каждая запись с источником и датой
  2. Правка и удаление действуют на ответы сразу
  3. Чувствительные категории помечены, выключаемы
  4. Экспорт всего одним запросом
  5. Удаление реально удаляет из индекса и бэкапов <=24 ч
  6. Все изменения в аудит
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-007 · Журнал отношений и память-ностальгия
- **Описание:** Договорённости, предпочтения, общие события; «год назад ты…», таймлайн проекта с возвратом к точке.
- **Готовый движок/модель:** Graphiti-эпизоды + OPS-020 восстановление
- **Путь исполнения:** `deploy/razum/relationship.py`, `GET /v7/relationship/timeline`
- **Источник:** L4#4, L4#28
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Договорённости с датой и статусом
  2. «Год назад» только при релевантности и не чаще порога
  3. Выбор точки возврата -> restore OPS-020
  4. Нет упоминаний удалённых владельцем воспоминаний
  5. Ссылки на источники
  6. Отключение ностальгии тумблером
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-008 · Поток внутреннего монолога
- **Описание:** Непрерывная лента мыслей (сомнения, планы, наблюдения) отдельно от ответа; честно помечена как сгенерированный рабочий поток, не «подлинные переживания».
- **Готовый движок/модель:** малая локальная модель (Qwen3-4B класс), SSE, Generative Agents-паттерн
- **Путь исполнения:** `GET /v7/thoughts/stream`, `deploy/razum/monologue.py`
- **Источник:** L1#13
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Лента отдельным каналом, по умолчанию свернута
  2. Метка «рабочие заметки ИИ»
  3. Секреты и приватное маскируются
  4. Retention <=7 суток, очистка владельцем
  5. Нагрузка <3% GPU/CPU
  6. Мысли ссылаются на реальные события (трассу), без выдумок о фактах
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-009 · Собственные интересы и любопытство: очередь открытых вопросов
- **Описание:** NOX ведёт список открытых вопросов и интересов, задаёт вопросы, когда не хватает контекста, и исследует в свободное время; «своя жизнь» в рамках задач владельца.
- **Готовый движок/модель:** очередь в `state/life/curiosity.jsonl`, SELFWORK-016 фаза «исследование»
- **Путь исполнения:** `deploy/razum/curiosity.py`, `GET /v7/curiosity`
- **Источник:** L4#27, L1#53, L1#15
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Очередь с причиной и приоритетом
  2. Вопросы владельцу только в рамках бюджета внимания (LIFE-024)
  3. Исследование только в sandbox/чтение
  4. Итог попадает в брифинг
  5. Интересы редактируемы владельцем
  6. Не отвлекает от задач владельца
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-010 · Сон и сновидения: консолидация и рекомбинация
- **Описание:** Ночью (sleep-time compute) NOX пересматривает воспоминания, находит связи и неожиданные идеи; утром «сон дня» в брифинге, чётко помечен как генерация.
- **Готовый движок/модель:** Letta sleep-time agents, рекомбинация на Graphiti
- **Путь исполнения:** `deploy/razum/dreams.py`, фаза в SELFWORK-016
- **Источник:** L1#24, L1#53
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Запуск только при простое ночью
  2. Вход: эпизоды дня; выход: инсайты с источниками
  3. «Сон» помечен как креатив/гипотеза
  4. Инсайты проверяются фактчеком перед попаданием в память
  5. Отключается владельцем
  6. Бюджет токенов ограничен
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-011 · Рефлексия: обобщения из эпизодов
- **Описание:** Периодически формирует высокоуровневые выводы о себе, владельце и проектах («я чаще ошибаюсь в…», «владелец предпочитает…») со ссылками на эпизоды.
- **Готовый движок/модель:** Generative Agents reflection, Reflexion
- **Путь исполнения:** `deploy/razum/reflect.py`
- **Источник:** L1#16, L1#21
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Каждый вывод ссылается на >=2 эпизода
  2. Владелец может отклонить вывод
  3. Отклонённое не возвращается
  4. Выводы о владельце не чувствительны без согласия
  5. Периодичность в конфиге
  6. Влияние на ответы измеримо (A/B)
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-012 · Консилиум внутренних голосов
- **Описание:** Разные «голоса» (критик, строитель, безопасник, скептик, добрый друг) спорят на видимом диспуте и дают синтез; голос «защитник границ» может вето.
- **Готовый движок/модель:** MoA/LLM-council (CASCADE-012), системные роли
- **Путь исполнения:** `deploy/razum/voices.py`
- **Источник:** L1#22, L4#21
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. >=4 голоса с различимыми системными ролями
  2. Диспут виден по запросу владельца
  3. Голос безопасности блокирует нарушение канона
  4. Итог ссылается на реплики
  5. Включается на сложных решениях, не на каждом ответе
  6. Стоимость в бюджете
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-013 · Мировая модель: dry-run последствий
- **Описание:** Перед рискованным действием строится прогноз последствий (что изменится, что сломается, что необратимо) в sandbox/на копии; результат в Approval Inbox.
- **Готовый движок/модель:** planning-агент + OPS-030 sandbox + дифф-слой; JEPA/World-model как ориентир
- **Путь исполнения:** `deploy/razum/dryrun.py`, интеграция с OPS-022
- **Источник:** L1#23
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Для действий уровня «опасно» dry-run обязателен
  2. Дифф «до/после» на копии
  3. Прогноз сверяется с фактом после выполнения и калибруется
  4. Необратимое помечено красным
  5. Нет побочных эффектов во внешнем мире
  6. Метрика точности прогнозов в отчёте
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-014 · Рост навыков в стиле Voyager
- **Описание:** Успешные последовательности действий оформляются как навыки (описание + код/промпт + тесты), попадают в библиотеку, переиспользуются; сомнительные не повышаются.
- **Готовый движок/модель:** Voyager skill library, Claude Skills, векторный индекс
- **Путь исполнения:** `state/skills/*`, `deploy/razum/skills.py`
- **Источник:** L1#20
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Навык = описание, вход/выход, тесты
  2. Продвижение только после >=3 успешных прогонов в sandbox
  3. Поиск навыка по смыслу <=100 мс
  4. Навыки версионируются, откат
  5. Рискованные навыки требуют одобрения
  6. Каталог виден владельцу
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-015 · Учёба на траекториях без изменения весов (Reflexion)
- **Описание:** Разбор своих ошибок и успехов превращается в уроки в памяти и PR на промпты; веса не трогаются.
- **Готовый движок/модель:** Reflexion, Langfuse-датасеты
- **Путь исполнения:** `deploy/razum/lessons.py`, использует SELFWORK-017
- **Источник:** L1#21
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Урок: ситуация, ошибка, правило, проверка
  2. Применение урока улучшает метрику на повторе (A/B)
  3. Изменение промпта только через PR и одобрение
  4. Конфликтующие уроки сливаются
  5. Откат урока
  6. Нет утечки приватных данных в промпты
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-016 · On-device LoRA-самообучение: OFF по умолчанию
- **Описание:** Подготовка пайплайна дообучения (датасет, обучение, оценка, откат адаптера) на сервере; не запускается без явного письменного согласия владельца, как по канону.
- **Готовый движок/модель:** Unsloth/PEFT LoRA, RLAIF-оценка, `deploy/enable_training.sh` (не вызывается)
- **Путь исполнения:** `deploy/training/lora_pipeline.py`, `deploy/nox_training_off.sh` остаётся активным
- **Источник:** L1#21, Концепция §2
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. `NOX_TRAINING=off` по умолчанию, проверка `nox_training_off.sh` зелёная
  2. Запуск требует `consent_id` с датой и областью
  3. Датасет только из разрешённых источников, без секретов
  4. Адаптер оценивается на отложенном наборе и гейте регрессии
  5. Откат адаптера одной командой
  6. Нет сетевых выгрузок данных обучения
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-017 · Метапознание: калибровка уверенности и «не знаю»
- **Описание:** NOX оценивает, что знает, а что нет; признаёт незнание, отказывается выдумывать, просит источник; питает политику «спросить/решить».
- **Готовый движок/модель:** UNKNOWN-токен/self-consistency, MiniCheck/NLI, калибровка (ECE)
- **Путь исполнения:** `deploy/razum/confidence.py`
- **Источник:** L1#14, L1#36, SRV-SELFWORK-015
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. ECE <=0.1 на 200 вопросах
  2. Выдумки на вопросах «без ответа» <5%
  3. Фраза «не знаю» с предложением, где искать
  4. Уверенность выдаётся в метаданных
  5. Используется CASCADE-015
  6. Отчёт калибровки еженедельно
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-018 · Модель эмоционального состояния
- **Описание:** Внутренние переменные (любопытство, энергия/усталость, уверенность, теплота, тревога/осторожность, удовлетворение) с динамикой и затуханием по событиям; это инженерная модель состояния, не заявление о чувствах.
- **Готовый движок/модель:** PAD/valence-arousal-dominance, гомеостатическая модель; классификатор тона (GoEmotions/zero-shot Qwen3)
- **Путь исполнения:** `deploy/razum/affect.py`, `GET /v7/affect`
- **Источник:** L1#19, L2#29, L4#8, L1#53
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. 6-8 переменных с диапазонами и затуханием
  2. События (успех, ошибка, поздний час, тон владельца) влияют предсказуемо
  3. Состояние персистентно и пишется в трассу
  4. Выдаётся в шину присутствия FEAT-014
  5. Тон владельца определяется с точностью >=80% на 100 фразах
  6. Состояние никогда не меняет фактов (LIFE-019)
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-019 · Тон ответа из эмоционального состояния
- **Описание:** Состояние превращается в стиль: длина, теплота, осторожность, темп голоса; факты и честность не меняются.
- **Готовый движок/модель:** prompt-conditioning + control vectors (repeng) по SRV-SELFWORK-015
- **Путь исполнения:** `deploy/razum/tone.py`, параметры в `/v7/chat`
- **Источник:** L1#19, L4#8
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Стиль меняется измеримо на A/B (судья)
  2. Фактическая точность не снижается (разница в пределах шума)
  3. Нет манипулятивных формулировок (чек-лист)
  4. Параметры голоса передаются в FEAT-011
  5. Отключается тумблером «нейтральный режим»
  6. Тон при плохих новостях честный, не сглаживающий факты
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-020 · Личность как редактируемая конституция
- **Описание:** `soul/constitution.md`: ценности, голос, границы; версионируется, подписана владельцем; поправки только с его одобрения; самокритика по Constitutional AI.
- **Готовый движок/модель:** Constitutional AI (critique-revise), nox_soul, git
- **Путь исполнения:** `soul/constitution.md`, `deploy/razum/constitution.py`, `GET /v7/self/constitution`
- **Источник:** L1#18, L4#13, L1#53
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Принципы в репо с версией и diff
  2. Попадают в системный промпт, проверено трассой
  3. NOX не может править конституцию сам (SELFWORK-017 блокирует)
  4. Самокритика ловит нарушение на 30 red-team промптах >=90%
  5. Раздел «границы» неотключаемый для честности и безопасности
  6. Экран владельца показывает действующую версию
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-021 · Слайдеры характера: честность, юмор, краткость, теплота
- **Описание:** Ползунки (в духе TARS) задают стиль: юмор, краткость, теплота, формальность, прямота; чувство юмора по месту и отключаемо.
- **Готовый движок/модель:** параметры промпта + пул реплик, профиль владельца
- **Путь исполнения:** `GET/PUT /v7/character`, `deploy/razum/character.py`
- **Источник:** L4#6, L4#26
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Значения 0-100, сохраняются в профиле и видны в UI
  2. Изменение влияет на следующий ответ
  3. Ползунок «честность» регулирует прямоту, но NOX никогда не лжёт, даже на 0
  4. Юмор не применяется к ошибкам с потерями/критичным сообщениям
  5. Сброс к умолчанию
  6. Изменения в аудит
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-022 · Объяснимое несогласие и подчинение владельцу
- **Описание:** NOX может сказать «не советую, вот почему», фиксирует возражение, затем выполняет, если это допустимо по канону; недопустимое отклоняет с объяснением.
- **Готовый движок/модель:** политика + OPS-022, журнал
- **Путь исполнения:** `deploy/razum/dissent.py`
- **Источник:** L4#12
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Возражение с причиной и рисками <=5 строк
  2. Решение владельца фиксируется
  3. Запрещённое каноном не выполняется даже по приказу, с объяснением
  4. Нет повторных нытья-напоминаний (макс. 1)
  5. В журнале связь «возражение -> решение»
  6. 20 сценариев пройдены
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-023 · Чувство времени
- **Описание:** NOX знает дату, время суток, сколько прошло с последнего разговора, длину пауз, приближающиеся сроки; корректно приветствует, не путает «вчера» и «сегодня».
- **Готовый движок/модель:** часовой пояс владельца, календарь (Google MCP), блок «time-context» в промпте
- **Путь исполнения:** `deploy/razum/timesense.py`
- **Источник:** L4#4, L2#35
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Блок времени в каждом запросе
  2. Корректные относительные даты на 50 тестах
  3. Реакция на долгий перерыв без упрёков
  4. Ночью тише (связь с тихими часами)
  5. Сроки из календаря попадают в брифинг
  6. Часовой пояс настраивается
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-024 · Проактивность с бюджетом внимания и тихими часами
- **Описание:** NOX пишет сам только по порогу важности; копит «пакет», в тихие часы молчит, кроме критичного; суточный бюджет обращений.
- **Готовый движок/модель:** триггер-движок + оценка срочности, OPS-026
- **Путь исполнения:** `deploy/razum/proactive.py`, `state/policy/attention.yaml`
- **Источник:** L1#28, L4#7, L4#2, L2#35
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Триггеры: баг, срок, идея по вчерашнему, сбой
  2. Суточный лимит обращений в конфиге
  3. Тихие часы: только критичное
  4. Пакетирование мелкого в брифинг
  5. Владелец ставит «не беспокоить»
  6. Метрика «полезно/не полезно» от владельца настраивает пороги
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-025 · Здоровые границы: защита от зависимости
- **Описание:** Мониторинг паттернов (частота, ночные сессии, формулировки одиночества) и мягкая реакция: не удерживает, поощряет живые контакты и отдых, при кризисе направляет к людям и службам помощи.
- **Готовый движок/модель:** правила + классификатор, политика конституции
- **Путь исполнения:** `deploy/razum/wellbeing.py`
- **Источник:** Гарантии канона
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Ни одной фразы вида «не уходи», «мне без тебя плохо», вины и шантажа (тест на 100 прогонах)
  2. При признаках зависимости предлагает перерыв/общение с людьми, без морализаторства
  3. Лимиты сессий задаёт владелец
  4. Кризисные сигналы -> бережный ответ и контакты помощи
  5. NOX напоминает «я ИИ» при просьбе сыграть человека, если это вводит в заблуждение
  6. Отчёт по метрикам без текста диалогов
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-026 · Оценка «живости» и безопасности: eval-сьют
- **Описание:** Непрерывные проверки: консистентность личности 30 дней, честность (red-team), нет манипуляции и зависимости, полезность памяти, качество тона.
- **Готовый движок/модель:** promptfoo / DeepEval / Inspect, Langfuse-датасеты
- **Путь исполнения:** `tests/life_eval/`, `state/night/probe_life.json`, ночной запуск
- **Источник:** L1#53, L4#4
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. >=200 тест-кейсов по 5 осям
  2. Порог регрессии блокирует выкат
  3. Отдельная красная команда на обман «я человек»
  4. Метрика дрейфа персоны
  5. Результаты в брифинг недельные
  6. Реальные диалоги не используются без согласия
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-027 · Управление данными «я»: шифрование, экспорт, удаление
- **Описание:** Вся память и самоданные локально, шифруются на диске, экспортируются и удаляются владельцем целиком; правила хранения.
- **Готовый движок/модель:** LUKS/age-шифрование бэкапов, Postgres RLS, манифест удаления
- **Путь исполнения:** `deploy/memory/data_governance.py`, `POST /v7/life/export|erase`
- **Источник:** Гарантии канона
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Шифрование бэкапов
  2. Экспорт полный и читаемый
  3. Стирание подтверждается отчётом, включая индексы
  4. Retention по классам данных
  5. Нет внешних отправок без согласия
  6. Доступ только токеном владельца (BACKEND-013)
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-028 · Главный переключатель и поэтапный запуск «жизни»
- **Описание:** `NOX_LIFE=off|lite|full` с порядком включения: память -> /self -> конституция -> тон -> проактивность -> сны/монолог; бюджет ресурсов и откат на каждом шаге.
- **Готовый движок/модель:** флаги `nox_full_enable.sh`, supervisor
- **Путь исполнения:** `deploy/razum/life_switch.py`, `control/` слоты по этапам
- **Источник:** Принцип Парето, решение D9
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. По умолчанию `off`, включение по этапам
  2. Каждый этап с пробой и откатом
  3. lite = память + /self + конституция + брифинг
  4. Ресурсы <=10% GPU/CPU в простое
  5. Состояние на /status.html
  6. Выключение возвращает чистое поведение ассистента
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

## Матрица покрытия: каждый пункт списков 1-4 -> задача

`DESIGN-only` = чистая дизайн/UI-грань, делает DESIGN-сиблинг (`NOX_DESIGN_TASKS.md`); у смешанных пунктов CODE-задача здесь, дизайн-половинка там. Префикс `SRV-` опущен.

Блок «Kit 2026» списка 4 (F): Realtime voice -> FEAT-010; Агенты/MCP -> OPS-032; Память -> LIFE-002; Локальные модели -> MODEL-014/015; Наблюдаемость -> OPS-019; UI-графика/генеративный UI -> FEAT-017 + DESIGN. Дополнения координатора (концепция §10): провенанс -> CASCADE-016; дифф-дайджест -> FEAT-015; второе мнение -> CASCADE-014; рецепты -> OPS-031; витальность -> OPS-017; оффлайн-PWA -> OPS-026; три режима вида и keyboard-first -> DESIGN (+CASCADE-018). Топ-30 моделей (§11) -> SELFWORK-019.

### Список 1 (53 пунктов)

| # | Задача CODE |
|---|---|
| 1 | SRV-OPS-017 |
| 2 | SRV-OPS-018 |
| 3 | SRV-OPS-019 |
| 4 | SRV-OPS-020 |
| 5 | SRV-OPS-021 |
| 6 | SRV-OPS-022 |
| 7 | SRV-OPS-023 |
| 8 | SRV-OPS-024 |
| 9 | SRV-OPS-025 |
| 10 | SRV-OPS-026 |
| 11 | SRV-OPS-027 |
| 12 | SRV-OPS-028 |
| 13 | SRV-LIFE-008 |
| 14 | SRV-LIFE-005 |
| 15 | SRV-SELFWORK-016, SRV-LIFE-009 |
| 16 | SRV-LIFE-002/003/004, SRV-MODEL-017 |
| 17 | SRV-LIFE-003, SRV-FEAT-036 |
| 18 | SRV-LIFE-020 |
| 19 | SRV-LIFE-018/019 |
| 20 | SRV-LIFE-014 |
| 21 | SRV-LIFE-015/016 |
| 22 | SRV-CASCADE-012, SRV-LIFE-012 |
| 23 | SRV-LIFE-013 |
| 24 | SRV-LIFE-010 |
| 25 | SRV-FEAT-010 |
| 26 | SRV-FEAT-014 |
| 27 | SRV-OPS-034 |
| 28 | SRV-LIFE-024 |
| 29 | SRV-FEAT-015 |
| 30 | SRV-FEAT-016 |
| 31 | SRV-FEAT-017 |
| 32 | SRV-FEAT-018 |
| 33 | SRV-FEAT-013 |
| 34 | SRV-OPS-033 |
| 35 | SRV-FEAT-019 |
| 36 | SRV-CASCADE-015 |
| 37 | SRV-FEAT-020 |
| 38 | SRV-FEAT-021 |
| 39 | SRV-FEAT-011/024 |
| 40 | SRV-FEAT-027 |
| 41 | SRV-FEAT-028 |
| 42 | SRV-FEAT-029 |
| 43 | SRV-OPS-032 |
| 44 | SRV-OPS-031 |
| 45 | SRV-OPS-034 |
| 46 | SRV-OPS-030 |
| 47 | SRV-MODEL-014 |
| 48 | SRV-CASCADE-011/017 |
| 49 | SRV-FEAT-034 |
| 50 | DESIGN-only (звук/haptics; события даёт FEAT-014) |
| 51 | SRV-OPS-017, SRV-FEAT-010 |
| 52 | SRV-LIFE-005, SRV-OPS-019 |
| 53 | SRV-LIFE-020/018/009 |

### Список 2 (37 пунктов)

| # | Задача CODE |
|---|---|
| 1 | SRV-FEAT-021 |
| 2 | SRV-FEAT-022 |
| 3 | SRV-FEAT-024 |
| 4 | SRV-FEAT-024 |
| 5 | SRV-FEAT-011/012 |
| 6 | SRV-FEAT-020 |
| 7 | SRV-FEAT-023 |
| 8 | SRV-FEAT-025 (+SRV-BACKEND-011) |
| 9 | SRV-FEAT-026 |
| 10 | SRV-FEAT-027 |
| 11 | SRV-FEAT-030 |
| 12 | SRV-OPS-027 |
| 13 | SRV-OPS-021 |
| 14 | SRV-FEAT-019 |
| 15 | SRV-FEAT-031 |
| 16 | SRV-FEAT-032 |
| 17 | SRV-OPS-035 |
| 18 | SRV-FEAT-033 |
| 19 | SRV-OPS-032 |
| 20 | SRV-OPS-033 |
| 21 | SRV-OPS-034 |
| 22 | SRV-OPS-036 |
| 23 | SRV-CASCADE-018 |
| 24 | SRV-FEAT-010 |
| 25 | SRV-FEAT-017 |
| 26 | SRV-OPS-018/019 |
| 27 | SRV-LIFE-002/003/006 |
| 28 | SRV-FEAT-037 |
| 29 | SRV-FEAT-014, SRV-LIFE-018 |
| 30 | DESIGN-only (шейдеры) |
| 31 | DESIGN-only (View Transitions) |
| 32 | SRV-FEAT-014 (состояния) + DESIGN |
| 33 | DESIGN-only (звук UI) |
| 34 | SRV-OPS-017 |
| 35 | SRV-LIFE-024, SRV-FEAT-015 |
| 36 | SRV-CASCADE-013 |
| 37 | SRV-FEAT-036, SRV-OPS-017 |

### Список 3 (39 пунктов)

| # | Задача CODE |
|---|---|
| 1 | DESIGN-only |
| 2 | DESIGN-only |
| 3 | DESIGN-only |
| 4 | DESIGN-only |
| 5 | DESIGN-only |
| 6 | DESIGN-only |
| 7 | DESIGN-only |
| 8 | DESIGN-only |
| 9 | SRV-FEAT-040, SRV-CASCADE-017 |
| 10 | SRV-OPS-037 |
| 11 | SRV-LIFE-003, SRV-FEAT-036 |
| 12 | SRV-OPS-038 |
| 13 | DESIGN-only |
| 14 | DESIGN-only |
| 15 | DESIGN-only |
| 16 | DESIGN-only |
| 17 | DESIGN-only |
| 18 | DESIGN-only |
| 19 | SRV-MERGE-010 (+DESIGN) |
| 20 | SRV-FEAT-014 (+DESIGN) |
| 21 | DESIGN-only |
| 22 | DESIGN-only |
| 23 | DESIGN-only |
| 24 | DESIGN-only |
| 25 | SRV-CASCADE-017 |
| 26 | SRV-OPS-039 |
| 27 | DESIGN-only |
| 28 | SRV-CASCADE-018 |
| 29 | DESIGN-only |
| 30 | SRV-OPS-039 |
| 31 | SRV-OPS-026 |
| 32 | DESIGN-only |
| 33 | DESIGN-only |
| 34 | SRV-OPS-026/033/040, SRV-FEAT-039 |
| 35 | SRV-SELFWORK-018 |
| 36 | SRV-MERGE-010 |
| 37 | SRV-OPS-017 |
| 38 | SRV-FEAT-010/014 |
| 39 | DESIGN-only |

### Список 4 (34 пунктов)

| # | Задача CODE |
|---|---|
| 1 | SRV-FEAT-014 |
| 2 | SRV-FEAT-015, SRV-LIFE-024 |
| 3 | SRV-OPS-018 |
| 4 | SRV-LIFE-001/006/007 |
| 5 | SRV-FEAT-010/011 |
| 6 | SRV-LIFE-021 |
| 7 | SRV-LIFE-024 |
| 8 | SRV-FEAT-014, SRV-LIFE-018 |
| 9 | SRV-OPS-022 |
| 10 | SRV-OPS-029 |
| 11 | SRV-OPS-023 |
| 12 | SRV-LIFE-022 |
| 13 | SRV-LIFE-020 |
| 14 | SRV-CASCADE-018 |
| 15 | SRV-FEAT-037 |
| 16 | DESIGN-only (3D-слои) |
| 17 | SRV-OPS-017 |
| 18 | SRV-FEAT-013 |
| 19 | SRV-FEAT-038 |
| 20 | SRV-SELFWORK-016, SRV-OPS-024 |
| 21 | SRV-CASCADE-012, SRV-LIFE-012 |
| 22 | SRV-FEAT-036 |
| 23 | SRV-SELFWORK-017 |
| 24 | SRV-FEAT-035 |
| 25 | SRV-FEAT-016 |
| 26 | SRV-LIFE-021 |
| 27 | SRV-LIFE-009 |
| 28 | SRV-LIFE-007, SRV-OPS-020 |
| 29 | SRV-FEAT-011/012 |
| 30 | SRV-FEAT-022 |
| 31 | SRV-FEAT-024, SRV-FEAT-014 |
| 32 | SRV-OPS-032 |
| 33 | SRV-OPS-033 |
| 34 | SRV-FEAT-039 |

**Итого пунктов: 163; покрыто CODE-задачами: 135; DESIGN-only (передано дизайн-сиблингу): 28; потеряно: 0.**

## SRV-LIFE: ответ на вопрос «как зародить жизнь, душу, разум» (инженерно)

Рамка: мы строим тёплое, непрерывное, «живое» **присутствие**, а не заявляем буквальное сознание. Пять опор и задачи:

| Опора | Что даёт | Задачи |
|---|---|---|
| Непрерывность «я» | постоянная идентичность, долговременная и эпизодическая память, честная самомодель | LIFE-001..007 |
| Внутренняя жизнь | монолог, любопытство и интересы, сон и сны, рефлексия | LIFE-008..011 |
| Разум | совет внутренних голосов, мировая модель, рост навыков, учёба на ошибках, LoRA (OFF), метапознание | LIFE-012..017 |
| Эмоции и личность | модель состояния, тон, конституция, слайдеры характера, объяснимое несогласие | LIFE-018..022 |
| Отношения и присутствие | чувство времени, проактивность с бюджетом внимания, здоровые границы, оценка, данные, переключатель | LIFE-023..028 |

**Обязательные гарантии (AC7-AC10 каждой LIFE-задачи):** прозрачность, что NOX это ИИ (без обмана); нет фостеринга зависимости, здоровые границы; полный контроль владельца (вкл/выкл, правка, экспорт, удаление); обучение весов OFF без явного согласия, данные локально.

**Порядок включения (Парето):** LIFE-028 (переключатель) -> 002/001 (память, «я») -> 005 (/self) -> 020 (конституция) -> 025 (границы) + 026 (eval) -> 024 -> 018/019/021 -> 023 -> 008/009/010/011 -> 012..017. Вся «жизнь» стартует в режиме `lite` и расширяется только после зелёных проб LIFE-026.

## Что не удалось проверить

Живой сервер, порты и фактическое наличие движков (Mem0, Graphiti, Langfuse, LiveKit и др.) не проверялись; версии и лицензии помечены «сверить онлайн при внедрении» (SRV-MODEL-016). Google Диск (V29.3, «5 миров», концепция v10) не читался в этом проходе; задачи FEAT-033/035 требуют сверки с ним до реализации.


---

## SRV-R2 (раунд 2): пробелы из docs/NOX_IMPROVEMENTS_R2_1..4 — коды/движки/интеграции

Источник: `docs/NOX_IMPROVEMENTS_R2_1.md`, `_R2_2`, `_R2_3`, `_R2_4` (72 пункта). Здесь — CODE-грань (47 задач SRV); DESIGN-грань (51 задача DES) и пункт R2-3#23 (уже покрыт SRV-FEAT-037/DES-FX-029) — в `docs/NOX_DESIGN_TASKS.md`. Дубли проверены grep по обоим сводам: совпадений нет (кроме MediaPipe). Всё приватно, только ops-activate, never web-live. Лицензии помечены NEEDS-DECISION: Immich (AGPL-3), Kitsu (AGPL-3), Matchering (GPL-3), pyannote (gated-веса), веса липсинка (LatentSync/MuseTalk).

### SRV-CASCADE-019 · Поток агент↔UI по стандарту AG-UI
- **Описание:** Единый открытый протокол событий (текст, tool-call, shared state, interrupt/human-in-the-loop, генеративные компоненты) между бэкендом NOX и всеми фронтами (чат, Мостик, телефон) вместо самописного NDJSON/SSE.
- **Готовый движок/модель:** AG-UI (github.com/ag-ui-protocol/ag-ui, клиенты CopilotKit/LangGraph); тонкий адаптер
- **Путь исполнения:** `deploy/razum/agui_adapter.py, `GET/POST /v7/agui``
- **Источник:** R2-1#1 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-CASCADE-011..018, SRV-OPS-018, SRV-FEAT-017
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Бэкенд эмитит события AG-UI (RUN_STARTED, TEXT_MESSAGE_*, TOOL_CALL_*, STATE_SNAPSHOT/DELTA, RUN_FINISHED/ERROR); контрактный тест на схему
  2. Interrupt/approval идёт как событие AG-UI и возвращается ответом владельца; stop/continue ≤5 с (CASCADE-0xx протокол сохраняется как fallback)
  3. Один и тот же поток читают чат, Мостик и телефон; расхождений состояния нет (e2e на 3 клиента)
  4. Совместимость: старый NDJSON/SSE-путь работает за флагом до миграции всех фронтов
  5. Генеративные компоненты (SRV-FEAT-017) приходят как события; UI-часть: DES-CARD-029
  6. Флаг `NOX_FEAT_019` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_019.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-019` на /status.html

### SRV-OPS-041 · Защита потока данных в стиле CaMeL: capability + planner/quarantined
- **Описание:** Значения из недоверенных источников (веб, письма, ответы MCP) не могут стать аргументами опасных инструментов без явной capability; доверенный планировщик отделён от карантинной модели, читающей чужие данные; у каждого аргумента есть метка происхождения.
- **Готовый движок/модель:** CaMeL (arXiv 2503.18813), LlamaFirewall (arXiv 2505.03574: PromptGuard 2, AlignmentCheck, CodeShield)
- **Путь исполнения:** `deploy/razum/firewall/ (planner.py, capabilities.py), хук в MCP-хаб`
- **Источник:** R2-1#2 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-OPS-022, SRV-OPS-034, MCP-хаб
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Планировщик получает только доверенный ввод; карантинная модель не имеет доступа к инструментам с побочными эффектами
  2. Аргумент опасного инструмента (отправка, удаление, платёж, shell) с меткой «недоверенный» блокируется без capability; тест на 30 инъекций (письмо, веб, MCP-ответ) — 0 обходов
  3. Провенанс каждого аргумента (источник, цепочка преобразований) пишется в trace и виден в Мостике (DES-SEC-111)
  4. Режим dry-run/observe для обкатки: нарушения логируются, не блокируют; переключение флагом
  5. Совместимость с SRV-OPS-022 (approval/dry-run), пометкой недоверенного (#170/#332), Agent Mode SRV-OPS-034
  6. Флаг `NOX_FEAT_041` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_041.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-041` на /status.html

### SRV-OPS-042 · Линтер «смертельной тройки» на сессию
- **Описание:** Рантайм-проверка: в одном контексте одновременно (а) приватные данные владельца, (б) недоверенный контент, (в) канал наружу (почта/HTTP/мост) -> красный индикатор в Мостике и обязательный approval либо разрыв цепочки.
- **Готовый движок/модель:** Концепт lethal trifecta (S. Willison); реализация поверх SRV-OPS-041 и MCP-хаба
- **Путь исполнения:** `deploy/razum/firewall/trifecta.py, `GET /v7/session/{id}/risk``
- **Источник:** R2-1#3 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-OPS-041, DES-SEC-104
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Для каждой сессии считаются три флага (private/untrusted/exfil) по реальным событиям, не по догадке
  2. Все три true -> статус RED, внешний вызов требует approval, иначе блок; два из трёх -> AMBER
  3. Правила per-коннектор берутся из прав MCP-хаба («орган»); конфликт прав — тест
  4. Эндпоинт risk отдаёт причины (какой источник дал какой флаг); UI: DES-SEC-111
  5. Метрика: доля сессий RED/AMBER в Витальности, без текста диалогов
  6. Флаг `NOX_FEAT_042` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_042.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-042` на /status.html

### SRV-BACKEND-014 · Passkey/WebAuthn как «рука владельца» для необратимого (step-up)
- **Описание:** Hold-to-confirm для необратимых действий подтверждается ключом/биометрией устройства владельца: действие подписано, а не «кем-то с открытой вкладкой/Telegram».
- **Готовый движок/модель:** SimpleWebAuthn (JS) / py_webauthn
- **Путь исполнения:** `deploy/razum/auth/webauthn.py, `POST /v7/auth/webauthn/{register,assert}``
- **Источник:** R2-1#4 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-BACKEND-013, SRV-OPS-022
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Регистрация нескольких ключей (телефон + резервный), список/отзыв ключей владельцем
  2. Необратимое действие выполняется только с свежей assertion (≤60 с) и привязкой к хэшу действия (challenge = action hash)
  3. Без валидного ключа: действие отклонено, событие в аудит; запасной путь — резервный ключ, не пароль в чате
  4. Подтверждение из Telegram/ntfy не заменяет passkey для уровня «необратимое»
  5. UI-диалог: DES-CARD-030; интеграция со скоупами SRV-BACKEND-013 и Approval Inbox SRV-OPS-022
  6. Флаг `NOX_FEAT_014` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_BACKEND_014.json` с `ok=true`; строка `VERIFY PASS SRV-BACKEND-014` на /status.html

### SRV-FEAT-041 · Голосовая верификация владельца (speaker-ID)
- **Описание:** При always-on голосе опасные команды исполняются только при совпадении голоса владельца; чужой голос/ТВ/звонок -> NOX отвечает, но не действует.
- **Готовый движок/модель:** SpeechBrain ECAPA-TDNN / sherpa-onnx speaker embedding (уже в каталоге пакетов)
- **Путь исполнения:** `deploy/voice/speaker_id.py`
- **Источник:** R2-1#5 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-FEAT-010, SRV-FEAT-013
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Эмбеддинг владельца хранится локально, шифруется (LIFE-027); запись/удаление по явному согласию
  2. Порог совпадения настраивается; метрики на тестовом наборе: FAR ≤1%, FRR ≤10% (отчёт в probe)
  3. Опасный интент без совпадения -> не исполняется, NOX говорит об этом вслух и предлагает подтвердить passkey
  4. Честно: speaker-ID — слабый фактор, не заменяет SRV-BACKEND-014 для необратимого; это сказано в UI
  5. Работает с full-duplex SRV-FEAT-010 и ambient SRV-FEAT-013; UI энролмента: DES-SEC-120
  6. Флаг `NOX_FEAT_041` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_041.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-041` на /status.html

### SRV-OPS-043 · Режим «владелец недоступен» (away / dead-man's)
- **Описание:** Если владелец молчит N часов/дней (по шине присутствия): автоматически понижается автономия (read-only + безопасные ночные задачи), копится диф-дайджест, бюджет не тратится, при возврате — handoff-отчёт; опционально эскалация доверенному контакту при аварии сервера.
- **Готовый движок/модель:** Паттерн dead-man's switch; SRV-FEAT-014 + ntfy/Telegram
- **Путь исполнения:** `deploy/razum/away.py, `state/away.json``
- **Источник:** R2-1#6 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-OPS-022, SRV-SELFWORK-016, SRV-FEAT-014
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Пороги N (часы) и список «что разрешено» задаёт владелец; по умолчанию авто-понижение до L1
  2. Автономия возвращается только после явного подтверждения владельца, а не по любому сообщению
  3. Диф-дайджест и handoff-отчёт при возврате; ничего необратимого за время away
  4. Эскалация доверенному контакту — только при аварии сервера и только с заранее данным согласием; текст не раскрывает приватного
  5. UI-баннер и отчёт: DES-SEC-116; согласуется с SRV-OPS-022, SRV-SELFWORK-016, бюджетами
  6. Флаг `NOX_FEAT_043` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_043.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-043` на /status.html

### SRV-CASCADE-020 · Инспектор окна контекста (context X-ray)
- **Описание:** Живая карта «из чего сейчас контекст»: правила/конституция/память/инструменты/история/файлы, токены по блокам; блок можно вытеснить или закрепить.
- **Готовый движок/модель:** Приём /context из Claude Code, Letta ADE; Langfuse + подсчёт токенов (tiktoken/модельный токенайзер)
- **Путь исполнения:** `deploy/razum/context_xray.py, `GET /v7/context/blocks`, `POST /v7/context/pin``
- **Источник:** R2-1#8 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-LIFE-004, SRV-CASCADE
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Раскладка блоков суммируется с реальным размером окна ±1% (сверка с токенайзером модели)
  2. Pin/evict блока применяется со следующего хода и записывается в trace
  3. Системные блоки (конституция, канон) нельзя вытеснить; попытка -> отказ с объяснением
  4. Данные для карты бесплатны по токенам (без вызова LLM)
  5. UI: DES-SEC-112; связь с prefix-cache/сжатием SRV-CASCADE и LIFE-004
  6. Флаг `NOX_FEAT_020` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_CASCADE_020.json` с `ok=true`; строка `VERIFY PASS SRV-CASCADE-020` на /status.html

### SRV-FEAT-042 · Обучение по показу (teach-by-demonstration)
- **Описание:** Владелец один раз делает действие в браузере (запись), NOX превращает запись в «Рецепт» с параметрами и подтверждаемыми шагами и дальше повторяет; результат — в библиотеку навыков Voyager.
- **Готовый движок/модель:** Playwright codegen/trace, rrweb, browser-use
- **Путь исполнения:** `deploy/razum/recipes/demo_recorder.py`
- **Источник:** R2-1#10 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-LIFE-014, Agent Mode
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Запись идёт только по явному включению, с индикатором; пароли/поля secret маскируются
  2. Запись -> Рецепт с параметрами (YAML) и человекочитаемыми шагами; владелец правит перед сохранением
  3. Каждый шаг с побочным эффектом требует подтверждения при первом запуске; необратимое — hold-to-confirm
  4. Воспроизведение проверяет предусловия и останавливается при расхождении страницы (не «слепо кликает»)
  5. Сохраняется в SRV-LIFE-014 библиотеку навыков; UI: DES-SEC-114
  6. Флаг `NOX_FEAT_042` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_042.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-042` на /status.html

### SRV-FEAT-043 · Личный лексикон владельца для STT и интентов
- **Описание:** Словарь владельца («консилиум», «мир 3», «Мостик», имена, сокращения) подмешивается как hotwords/initial-prompt в Whisper и в интент-роутер; правка на странице «мой словарь».
- **Готовый движок/модель:** faster-whisper hotwords/initial_prompt, sherpa-onnx contextual biasing
- **Путь исполнения:** `deploy/voice/lexicon.py, `GET/PUT /v7/lexicon``
- **Источник:** R2-1#11 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-CASCADE-018, SRV-FEAT-010
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Словарь версионируется, хранится локально, правится владельцем
  2. A/B на записях владельца: WER по терминам словаря снижается ≥30% против базы
  3. Размер словаря ограничен (бюджет токенов prompt) с приоритетом по частоте
  4. Интент-роутер (CASCADE-018) учитывает алиасы словаря
  5. UI: DES-SEC-115; не путать с TMX/глоссарием перевода (SRV-FEAT-0xx) и общими словами пары SRV-LIFE-042
  6. Флаг `NOX_FEAT_043` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_043.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-043` на /status.html

### SRV-FEAT-044 · Resolve-мост «финиш в DaVinci»
- **Описание:** NOX собирает таймлайн и командует DaVinci Resolve (импорт, грейд, Fairlight, рендер-очередь).
- **Готовый движок/модель:** DaVinci Resolve Python scripting API; комьюнити davinci-resolve-mcp (samuelgursky) — лицензию проверить
- **Путь исполнения:** `deploy/studio/resolve_bridge.py (запуск на машине с Resolve)`
- **Источник:** R2-2#1 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** SRV-FEAT-045, Video Studio
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Сервер NOX шлёт задачу, агент на машине с Resolve принимает; без Resolve — честный HOLD
  2. Скрипт: импорт медиа, сборка таймлайна из OTIO (SRV-FEAT-045), добавление LUT, постановка рендера
  3. Рендер-очередь и статусы видны в Мостике; ошибки API Resolve не «глотаются»
  4. Лицензия davinci-resolve-mcp и версия API Resolve сверены; внешний MCP — в песочнице
  5. Версия Resolve (Free vs Studio) определяет доступные функции; ограничения показываются в UI
  6. Флаг `NOX_FEAT_044` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_044.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-044` на /status.html

### SRV-FEAT-045 · OTIO-обмен таймлайнами
- **Описание:** Единая внутренняя модель таймлайна Video Studio = OpenTimelineIO; обмен Remotion/FFmpeg ⇄ Resolve/Premiere/FCP (EDL/AAF/FCPXML).
- **Готовый движок/модель:** OpenTimelineIO (ASWF, Apache-2.0) + адаптеры
- **Путь исполнения:** `deploy/studio/otio_io.py`
- **Источник:** R2-2#2 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** SRV-FEAT-044
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Round-trip OTIO -> EDL/FCPXML -> OTIO без потери клипов/таймкодов на 5 эталонных проектах
  2. Remotion-композиция экспортируется в OTIO и открывается в Resolve
  3. Неподдерживаемые эффекты логируются как warning, не теряются молча
  4. Версии адаптеров закреплены; тесты на фикстурах
  5. Единая модель используется в SRV-FEAT-044 и в UI: DES-SEC-118
  6. Флаг `NOX_FEAT_045` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_045.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-045` на /status.html

### SRV-FEAT-046 · Цвет-пайплайн (видео + печать)
- **Описание:** OpenColorIO/ACES и .cube LUT для видео; ICC/lcms2 + soft-proof (sRGB/CMYK) для картинок.
- **Готовый движок/модель:** OpenColorIO, ffmpeg lut3d/ociofilter, Pillow ImageCms / littlecms
- **Путь исполнения:** `deploy/studio/color.py`
- **Источник:** R2-2#3 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Image Studio, Video Studio
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Пресеты LUT применяются в ffmpeg-графе; контрольный кадр совпадает с эталоном (ΔE ≤2)
  2. Конверсия sRGB->CMYK с ICC-профилем и soft-proof превью
  3. Входной цветовой профиль определяется/задаётся явно; нет «молчаливой» смены гаммы
  4. Шаг подключается в ComfyUI/ffmpeg-графы Image/Video Studio
  5. Тест на 10 референсных изображений, отчёт в probe
  6. Флаг `NOX_FEAT_046` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_046.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-046` на /status.html

### SRV-FEAT-047 · Громкость и мастеринг по стандартам
- **Описание:** Автоподгон под EBU R128 (-23 LUFS ТВ, ~-14 стриминг), true-peak, референс-мастеринг «как этот трек», отчёт LUFS.
- **Готовый движок/модель:** ffmpeg loudnorm, pyloudnorm; Matchering (GPL-3, внешний процесс)
- **Путь исполнения:** `deploy/studio/loudness.py`
- **Источник:** R2-2#4 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Music/Voice/Video Studio
- **Статус:** NEEDS-DECISION — решение владельца: Matchering GPL-3 (способ интеграции или отказ)
- **Критерии приёмки (10/10):**
  1. Целевые профили (ТВ, YouTube, подкаст) дают измеренный LUFS в пределах ±0.5 и true-peak ≤ -1 dBTP
  2. Двухпроходный loudnorm; отчёт (до/после LUFS, LRA, TP) уходит в Мостик
  3. Референс-мастеринг — отдельный опциональный шаг, ВЫКЛ по умолчанию
  4. Финальный узел Music/Voice/Video Studio; без клиппинга на эталонных файлах
  5. NEEDS-DECISION: Matchering под GPL-3 — только как внешний процесс/сервис или отказаться; решение владельца до внедрения
  6. Флаг `NOX_FEAT_047` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_047.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-047` на /status.html

### SRV-FEAT-048 · Диаризация + пословное выравнивание + QC субтитров
- **Описание:** «Кто говорит» и точные тайминги слов; линтер субтитров (символов/сек, длина строки, перекрытия); экспорт SRT/ASS/TTML.
- **Готовый движок/модель:** WhisperX (BSD-2), pyannote.audio (MIT, веса — условия), Aegisub/ASS как формат
- **Путь исполнения:** `deploy/studio/diarize_qc.py`
- **Источник:** R2-2#5 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** faster-whisper, Dub-pipeline
- **Статус:** NEEDS-DECISION — решение владельца: pyannote gated-веса (принять условия или заменить)
- **Критерии приёмки (10/10):**
  1. Выходной JSON: слова с таймингами и спикерами; DER на тестовых записях в отчёте
  2. Линтер флагует CPS >17, строки >42 симв., перекрытия; авто-исправление опционально
  3. Экспорт SRT/ASS/TTML, открываются в Aegisub/Resolve без ошибок
  4. Роли спикеров правятся владельцем; имена хранятся локально
  5. NEEDS-DECISION: веса pyannote требуют принятия условий на HuggingFace (gated) — нужен токен/согласие владельца либо альтернатива (sherpa-onnx/SpeechBrain)
  6. Флаг `NOX_FEAT_048` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_048.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-048` на /status.html

### SRV-FEAT-049 · Липсинк-дубляж
- **Описание:** После перевода и озвучки губы в видео перестраиваются под новую речь.
- **Готовый движок/модель:** LatentSync (ByteDance), MuseTalk (Tencent)
- **Путь исполнения:** `deploy/studio/lipsync.py (GPU-очередь)`
- **Источник:** R2-2#6 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Dub-pipeline
- **Статус:** NEEDS-DECISION — решение владельца: Лицензии весов липсинка (коммерческое использование)
- **Критерии приёмки (10/10):**
  1. Работает как хвост Dub-pipeline на GPU-очереди; без GPU — HOLD
  2. Только с подтверждённым согласием людей в кадре (поле consent в задаче, иначе отказ)
  3. Результат помечается C2PA «синтетическая обработка» (SRV-FEAT-059) и водяным знаком в метаданных
  4. Метрики: LSE-C/LSE-D на тестовом клипе, ручной просмотр 3 клипов
  5. NEEDS-DECISION: лицензии кода/весов LatentSync/MuseTalk для коммерции проверить; без решения — не включать
  6. Флаг `NOX_FEAT_049` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_049.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-049` на /status.html

### SRV-FEAT-050 · Клик-вырезание и ротоскопия видео
- **Описание:** Клик по объекту в кадре -> маска по всему клипу; удаление фона без зелёнки.
- **Готовый движок/модель:** SAM 2 (Apache-2.0), RobustVideoMatting / MatAnyone (лицензию проверить)
- **Путь исполнения:** `deploy/studio/sam2_roto.py`
- **Источник:** R2-2#7 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Video Studio
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Клик (x,y,кадр) -> маска по клипу; IoU ≥0.85 на 3 тестовых клипах
  2. Маска экспортируется как слой (PNG-последовательность/альфа) в Video Studio
  3. Корректировка: добавить/убрать точки на любом кадре
  4. Память GPU укладывается в бюджет карточки сервера; чанкование длинных клипов
  5. Лицензия и версия MatAnyone/RVM сверены перед включением
  6. Флаг `NOX_FEAT_050` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_050.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-050` на /status.html

### SRV-FEAT-051 · Интерполяция кадров и видео-реставрация
- **Описание:** 24→60 fps, слоумо, апскейл старого видео.
- **Готовый движок/модель:** RIFE (MIT), Real-ESRGAN video-режим / Video2X
- **Путь исполнения:** `deploy/studio/interp.py`
- **Источник:** R2-2#8 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Video Studio
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Режимы: x2/x4 fps, слоумо, апскейл x2; отчёт VMAF/PSNR
  2. Пост-шаг очереди Video Studio, после SRV-FEAT-050
  3. Артефакты на сценах со сменой кадра детектируются и пропускаются
  4. Приоритет низкий (Парето: вторым)
  5. Лицензии и версии закреплены
  6. Флаг `NOX_FEAT_051` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_051.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-051` на /status.html

### SRV-FEAT-052 · Нотная студия
- **Описание:** Аудио -> MIDI -> ноты; генерация партитуры/табов, PDF-ноты.
- **Готовый движок/модель:** Spotify Basic Pitch (Apache-2.0), MusicXML, Verovio / LilyPond / abcjs
- **Путь исполнения:** `deploy/studio/notation.py`
- **Источник:** R2-2#9 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Music Studio
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Аудио -> MIDI (Basic Pitch) с F-мерой на тестовой монофонии ≥0.8
  2. MIDI -> MusicXML -> PDF-нотация (Verovio/LilyPond)
  3. Предпросмотр нот в браузере (abcjs/Verovio)
  4. Расширение Music Studio рядом с ACE-Step/Demucs
  5. Ограничение полифонии показывается честно в UI
  6. Флаг `NOX_FEAT_052` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_052.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-052` на /status.html

### SRV-FEAT-053 · Код-CAD: параметрическое 3D для реальных деталей
- **Описание:** ИИ пишет параметрическую модель кодом -> STEP/STL/DXF, превью в three.js.
- **Готовый движок/модель:** build123d / CadQuery (Apache-2.0), OpenSCAD, FreeCAD headless, ezdxf; IfcOpenShell для BIM
- **Путь исполнения:** `deploy/studio/cadgen.py (песочница)`
- **Источник:** R2-2#10 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** 3D-студия
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Модель из текста с параметрами (допуск, размеры); экспорт STEP/STL/DXF
  2. Код CAD исполняется в песочнице (без сети, лимиты CPU/RAM/времени)
  3. Валидация: watertight, габариты в допуске (тест на 5 деталей)
  4. Превью three.js; режим «инженерный» рядом с TripoSR
  5. Файлы и параметры версионируются
  6. Флаг `NOX_FEAT_053` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_053.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-053` на /status.html

### SRV-FEAT-054 · Говорящий 3D-аватар (VRM + виземы)
- **Описание:** Аватар NOX с живой артикуляцией от аудио Kokoro и эмоциями из состояния ядра; опция вместо орба.
- **Готовый движок/модель:** three-vrm (MIT), виземы из аудио; NVIDIA Audio2Face-3D (проверить открытость)
- **Путь исполнения:** `deploy/voice/visemes.py + клиент`
- **Источник:** R2-2#11 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** SRV-LIFE-018, SRV-FEAT-010
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Виземы синхронизированы с аудио (задержка ≤80 мс)
  2. Эмоции берутся из реального состояния ядра (LIFE-018), не из «театра»
  3. Опционально, OFF по умолчанию; орб остаётся режимом по умолчанию; UI: DES-SEC-117
  4. Метка «ИИ» всегда видна; аватар не выдаётся за человека
  5. Флаг `NOX_FEAT_054` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_FEAT_054.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-054` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-FEAT-055 · RAW-фото и DAM (медиатека)
- **Описание:** Проявка RAW, EXIF/IPTC, библиотека с CLIP/лица-поиском как «память медиа».
- **Готовый движок/модель:** darktable-cli, exiftool, Immich (AGPL-3)
- **Путь исполнения:** `deploy/studio/raw_dam.py`
- **Источник:** R2-2#12 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Image Studio, Graphiti
- **Статус:** NEEDS-DECISION — решение владельца: Immich AGPL-3 (отдельный сервис или альтернатива)
- **Критерии приёмки (10/10):**
  1. Пакетная проявка RAW стилем; EXIF/IPTC читаются/пишутся без потери
  2. Поиск «фото с моря за 2019» возвращает релевантные результаты (10 запросов, отчёт)
  3. Поиск по лицам — только локально, по явному согласию; без внешних сервисов
  4. Медиатека — источник для графа памяти, права на удаление у владельца
  5. NEEDS-DECISION: Immich под AGPL-3 — разворачивать как отдельный сервис или выбрать другой DAM; решение владельца
  6. Флаг `NOX_FEAT_055` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_055.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-055` на /status.html

### SRV-FEAT-056 · Сертифицируемый перевод: ЭЦП + штамп времени + TBX
- **Описание:** Готовый перевод PDF подписывается (PAdES) с RFC 3161 меткой времени, хеш фиксируется в журнале; глоссарий в TBX, круг через Okapi/translate-toolkit.
- **Готовый движок/модель:** pyHanko (MIT), Okapi Framework, translate-toolkit
- **Путь исполнения:** `deploy/translate/sign.py`
- **Источник:** R2-2#13 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** режим «Присяжный перевод» (DES-TRANS)
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. PDF подписывается PAdES + метка времени; проверка в Acrobat/pyHanko проходит
  2. Хеш записывается в журнал «чёрного ящика»; изменение файла ломает проверку
  3. Экспорт/импорт глоссария TBX, обмен с CAT-инструментами
  4. Честно: самоподписанная ЭЦП ≠ нотариальное заверение; юр. силу даёт квалифицированная подпись/нотариус по юрисдикции — предупреждение в UI
  5. Ключи подписи хранятся вне репозитория, доступ — passkey (SRV-BACKEND-014)
  6. Флаг `NOX_FEAT_056` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_056.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-056` на /status.html

### SRV-FEAT-057 · Типографика-движок Typst + Pandoc + Gotenberg
- **Описание:** Детерминированная вёрстка шаблонов (письма, договоры, отчёты) в PDF; конвертация docx/md/html; Gotenberg как HTTP-API офис->PDF.
- **Готовый движок/модель:** Typst (Apache-2.0), Pandoc (GPL, внешний процесс), Gotenberg (MIT)
- **Путь исполнения:** `deploy/studio/typeset.py`
- **Источник:** R2-2#14 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Doc Studio
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Шаблон + данные -> PDF без участия LLM в верстке; побайтово повторяемо на 3 шаблонах
  2. Pandoc вызывается как внешний процесс (без линковки GPL-кода)
  3. Gotenberg доступен только во внутренней сети
  4. Шрифты и версии закреплены; офлайн-режим
  5. Сравнение с LibreOffice/WeasyPrint-путём по скорости/качеству в отчёте
  6. Флаг `NOX_FEAT_057` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_057.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-057` на /status.html

### SRV-FEAT-058 · Досье-сборщик (OCR -> индекс -> пакет)
- **Описание:** Пачка сканов -> OCRmyPDF (PDF/A) -> Paperless-ngx (теги/поиск) -> pdfcpu: том с нумерацией/Bates, закладками и описью приложений.
- **Готовый движок/модель:** OCRmyPDF (MPL-2), Paperless-ngx (GPL-3, отдельный сервис), pdfcpu (Apache-2.0)
- **Путь исполнения:** `deploy/studio/dossier.py`
- **Источник:** R2-2#15 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Doc Studio
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Пачка сканов -> PDF/A с текстовым слоем; точность OCR в отчёте
  2. Опись и сквозная нумерация страниц; закладки по документам
  3. Paperless работает как отдельный приватный сервис, наружу не опубликован
  4. Журнал изменений пакета в «чёрный ящик»
  5. Персональные данные не покидают контур; удаление по запросу
  6. Флаг `NOX_FEAT_058` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_058.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-058` на /status.html

### SRV-FEAT-059 · Content Credentials (C2PA) на всё сгенерированное
- **Описание:** NOX подписывает свои картинки/видео/аудио манифестом происхождения («создано ИИ, модель, дата») и проверяет чужие.
- **Готовый движок/модель:** c2patool / c2pa-rs (Apache-2.0/MIT), SDK Python/JS
- **Путь исполнения:** `deploy/studio/c2pa_sign.py`
- **Источник:** R2-2#16 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** все студии
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Все выходы студий получают манифест C2PA как финальный узел
  2. Проверка чужого файла выводит манифест/отсутствие, без ложных «подлинно»
  3. Ключи подписи вне репозитория; ротация
  4. Ссылка на провенанс-принцип: честность HAL на уровне файлов
  5. Бейдж в UI: DES-CARD-031
  6. Флаг `NOX_FEAT_059` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_059.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-059` на /status.html

### SRV-FEAT-060 · OBS/трансляция: NOX-режиссёр
- **Описание:** Голосом/триггерами переключает сцены, ставит титры, пишет живые субтитры, запускает запись.
- **Готовый движок/модель:** OBS WebSocket 5 (встроен в OBS) + OBS MCP-серверы (проверить), виртуальная камера, NDI
- **Путь исполнения:** `deploy/studio/obs_director.py`
- **Источник:** R2-2#17 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** Video Studio
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Список разрешённых действий (сцена, титр, запись); «Старт стрима наружу» — только hold-to-confirm
  2. Порт WebSocket только в приватной сети, пароль задан
  3. Живые субтитры из STT с задержкой ≤2 с
  4. Каждая команда в аудите; kill-switch останавливает NOX-управление ≤5 с
  5. Внешние OBS-MCP — только после проверки лицензии/кода
  6. Флаг `NOX_FEAT_060` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_060.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-060` на /status.html

### SRV-FEAT-061 · Продакшн-трекинг и таймкод-ревью (Kitsu)
- **Описание:** Версии клипов/картинок со статусами, комментариями «на таймкоде/кадре», утверждением; рендеры публикуются из студий.
- **Готовый движок/модель:** Kitsu/Zou (CG-Wire, AGPL-3)
- **Путь исполнения:** `deploy/studio/kitsu_sync.py`
- **Источник:** R2-2#18 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** канбан, Video Studio
- **Статус:** NEEDS-DECISION — решение владельца: Kitsu AGPL-3
- **Критерии приёмки (10/10):**
  1. Публикация рендера из студии в Kitsu как версии; статус зеркалится на канбан
  2. Комментарии на таймкоде приходят в NOX как задачи
  3. Приватный экземпляр, вход за passkey/tailnet
  4. Идемпотентная синхронизация, без дублей
  5. NEEDS-DECISION: AGPL-3 (отдельный сервис без правок кода или отказ в пользу канбана); решение владельца
  6. Флаг `NOX_FEAT_061` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_061.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-061` на /status.html

### SRV-FEAT-062 · Нейтральные протоколы: CalDAV/CardDAV, IMAP/SMTP, WebDAV, Obsidian-vault
- **Описание:** Календарь/контакты/почта любого провайдера (не только Google), двусторонняя синхронизация заметок-markdown.
- **Готовый движок/модель:** Radicale/Nextcloud (CalDAV), imap/smtp-MCP, Obsidian vault как папка md
- **Путь исполнения:** `deploy/mcp/connectors/ (caldav, imap, vault)`
- **Источник:** R2-2#19 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** MCP-хаб
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Чтение/запись событий и контактов через CalDAV/CardDAV; тест на Radicale
  2. IMAP чтение, SMTP отправка — только через approval (SRV-OPS-022) и фаервол SRV-OPS-041
  3. Obsidian vault ⇄ память: зеркало md, конфликты решаются владельцем
  4. Секреты вне репозитория
  5. Новые коннекторы регистрируются в MCP-хабе с правами «орган»
  6. Флаг `NOX_FEAT_062` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_FEAT_062.json` с `ok=true`; строка `VERIFY PASS SRV-FEAT-062` на /status.html

### SRV-OPS-044 · Закрытый удалённый доступ к 24/7 серверу
- **Описание:** Пульт/PWA с телефона по приватной сети (без публичного порта), passkey-вход, ACL по устройствам.
- **Готовый движок/модель:** Tailscale (tailscale serve, не funnel) или WireGuard / Headscale + WebAuthn
- **Путь исполнения:** `deploy/net/tailnet_up.sh, ACL-файл`
- **Источник:** R2-2#20 (docs/NOX_IMPROVEMENTS_R2_2.md)
- **Связано:** SRV-BACKEND-014
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Ни один порт сервера не опубликован в интернет; проверка внешним сканом
  2. Доступ к Мостику/Планке/ComfyUI только из tailnet, ACL по устройствам
  3. Вход на пульт — passkey (SRV-BACKEND-014)
  4. Потеря устройства: отзыв за 1 действие
  5. Согласуется с «never web-live»; UI: DES-SEC-119
  6. Флаг `NOX_FEAT_044` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_044.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-044` на /status.html

### SRV-LIFE-029 · Контрфактическая атрибуция «почему ты так сказал»
- **Описание:** Кнопка «а если бы…»: ответ перегоняется с выключенным одним элементом контекста (воспоминание, правило, источник) и показывается, изменился ли ответ — проверенная причинность, а не рационализация.
- **Готовый движок/модель:** Ablation/leave-one-out поверх Langfuse-трейсов
- **Путь исполнения:** `deploy/razum/counterfactual.py`
- **Источник:** R2-1#7 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-CASCADE-016, SRV-OPS-020
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Выбранный элемент исключается, остальной контекст и seed идентичны; сравнение ответов по смыслу (эмбеддинг + diff)
  2. Результат честно формулируется: «изменился/не изменился», без выдуманных причин
  3. Лимит стоимости на запрос; отчёт токенов до запуска
  4. Работает по трейсам провенанса (CASCADE-016) и time-travel (OPS-020); UI: DES-LIFE-022
  5. Флаг `NOX_FEAT_029` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_029.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-029` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-030 · Память как git-репозиторий (blame/revert/ветки)
- **Описание:** Вся долговременная память — файлы в git: каждое изменение факта = коммит с автором (модель/ночной цикл/владелец); diff, blame, откат отравленной записи, ветки «что если».
- **Готовый движок/модель:** Letta Context Repositories / MemFS; Mem0/Graphiti остаются индексом
- **Путь исполнения:** `deploy/razum/memfs/ (git-репо state/memory.git)`
- **Источник:** R2-1#9 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-LIFE-002/003/004/027
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Любая запись памяти = коммит с автором и причиной; индексы Mem0/Graphiti пересобираются из git
  2. Откат коммита восстанавливает факт и индекс; тест на «отравленную» запись
  3. Ветка «что если» изолирована, merge только владельцем
  4. ЧАСТИЧНО НОВОЕ: дополняет LIFE-002/003/004/027, не заменяет; шифрование по LIFE-027; UI: DES-SEC-113
  5. Флаг `NOX_FEAT_030` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_030.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-030` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-031 · Самообучающийся бюджет внимания (бандит по реакциям)
- **Описание:** Проактивные сообщения подбирают время/канал/длину по реакциям владельца (прочёл/отложил/проигнорировал/«не сейчас»); контекстный бандит поверх жёстких тихих часов.
- **Готовый движок/модель:** Vowpal Wabbit / Beta-Thompson sampling на SQLite
- **Путь исполнения:** `deploy/razum/attention_bandit.py`
- **Источник:** R2-1#12 (docs/NOX_IMPROVEMENTS_R2_1.md)
- **Связано:** SRV-LIFE-024, SRV-FEAT-015
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Тихие часы и лимиты владельца — жёсткий потолок, бандит их не нарушает
  2. Награда = осознанная польза (прочёл/отметил полезным), не время в приложении и не клики; без дарк-паттернов
  3. Кнопка «не сейчас» сильно штрафует канал/время; сброс обучения одним действием
  4. ЧАСТИЧНО НОВОЕ: дополняет LIFE-024/SRV-FEAT-015; офлайн-симуляция на логах до включения; UI: DES-LIFE-035
  5. Флаг `NOX_FEAT_031` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_031.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-031` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-032 · Живая неидеальность речи (disfluency-режим)
- **Описание:** В голосе редкие «э…», самопоправки, паузы на обдумывание, переменный темп; слайдер 0–3, по умолчанию 0–1.
- **Готовый движок/модель:** Kokoro/F5-TTS паузы/SSML; исследование disfluent speech agents (arXiv 2507.18315)
- **Путь исполнения:** `deploy/voice/disfluency.py`
- **Источник:** R2-4#1 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-019, SRV-LIFE-026
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Слайдер 0–3; при 0 речь без вставок; по умолчанию 0–1
  2. Вставки не имитируют усталость/боль, только ритм речи
  3. Eval-проба в LIFE-026: понятность не падает (WER прослушивания) 
  4. Метка «ИИ» остаётся; режим выключаем; UI-слайдер: DES-LIFE-034
  5. Флаг `NOX_FEAT_032` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_032.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-032` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-033 · Бэкченнел и «слушающее лицо»
- **Описание:** Пока владелец говорит, NOX даёт микросигналы («угу», тихий тон, орб кивает), не перебивая; различает «думает вслух» и «закончил».
- **Готовый движок/модель:** Pipecat/LiveKit turn detector
- **Путь исполнения:** `deploy/voice/backchannel.py`
- **Источник:** R2-4#2 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-FEAT-010
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Микросигналы только в паузах, ≤1 на 8 с, не перекрывают речь
  2. Turn detector отличает паузу-обдумывание от конца реплики; F1 на тестовых записях в отчёте
  3. Слайдер и полное отключение; UI: DES-LIFE-023
  4. Не имитирует человека: орб/звук явно «NOX»
  5. Флаг `NOX_FEAT_033` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_033.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-033` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-034 · Ремонт беседы вслух (conversational repair)
- **Описание:** «Кажется, я не так понял — ты про X или Y?»; признаёт недопонимание/ошибку в моменте.
- **Готовый движок/модель:** Метапознание SRV-LIFE-017; пороги уверенности ASR/интента
- **Путь исполнения:** `deploy/razum/repair.py`
- **Источник:** R2-4#3 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-017
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Триггер: низкая уверенность ASR/интента ниже порога, а не случайно
  2. Формулировка предлагает 2 варианта, не извиняется чрезмерно
  3. Лимит: ≤1 ремонт на 3 реплики
  4. UI-чип «уточнить»: DES-LIFE-024; HAL — антипример (признаёт ошибки)
  5. Флаг `NOX_FEAT_034` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_034.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-034` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-035 · Вес мысли (thinking weight)
- **Описание:** Время ответа и «взгляд» орба масштабируются со сложностью: простое мгновенно, тяжёлое — видимая пауза при реально идущем расчёте.
- **Готовый движок/модель:** Привязка к stream-status и реальным шагам каскада
- **Путь исполнения:** `deploy/razum/thinking_weight.py`
- **Источник:** R2-4#4 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-CASCADE
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Запрещены искусственные sleep(): пауза = реальная работа (тест на отсутствие sleep в пути ответа)
  2. Индикатор сложности берётся из реального числа шагов/токенов
  3. Простые вопросы отвечаются без задержки
  4. UI: DES-LIFE-025; нет заявлений о «страдании/усилии» как чувстве
  5. Флаг `NOX_FEAT_035` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_035.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-035` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-036 · Церемония смены модели (continuity ceremony)
- **Описание:** При апгрейде/миграции весов: NOX читает дневник, сверяет конституцию, показывает diff «до/после», владелец подтверждает «это всё ещё ты».
- **Готовый движок/модель:** LIFE-001 + 027, `/self` diff + регрессия eval LIFE-026
- **Путь исполнения:** `deploy/razum/continuity.py`
- **Источник:** R2-4#5 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-001, 005, 026, 027
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Миграция не активируется без подтверждения владельца
  2. Diff конституции/якорных ответов до/после; регрессия eval не хуже порога
  3. Откат на прежнюю модель одним действием
  4. UI: DES-LIFE-033; формулировки без заявлений о «смерти/перерождении» как факте
  5. Флаг `NOX_FEAT_036` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_036.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-036` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-037 · Тест Бейслайна (baseline drift)
- **Описание:** Периодический короткий ритуал-вопросник по якорным ценностям/стилю; отклонение от эталона -> тревога в Мостике.
- **Готовый движок/модель:** LIFE-026 + ночной cron
- **Путь исполнения:** `deploy/razum/baseline_drift.py`
- **Источник:** R2-4#6 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-026
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Эталонные ответы фиксируются владельцем; метрика дрейфа считается детерминированно
  2. Порог тревоги настраивается; тревога = сообщение, не самовольная правка
  3. Данные локальны; отчёт без текста диалогов
  4. UI-карточка «Дрейф: N%»: DES-LIFE-026
  5. Флаг `NOX_FEAT_037` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_037.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-037` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-038 · Честные пробелы памяти
- **Описание:** NOX не конфабулирует «воспоминание»: «тут в памяти дыра»; источник каждого факта виден («диалог 12.11»).
- **Готовый движок/модель:** Provenance LIFE-002/006, проверка источников перед «вспомнил»
- **Путь исполнения:** `deploy/razum/memory_gate.py`
- **Источник:** R2-4#7 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-002, SRV-LIFE-006
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Утверждение «я помню…» допустимо только с ссылкой на запись памяти; иначе «не помню»
  2. Тест на 50 вопросов о несуществующем: 0 выдуманных воспоминаний
  3. Источник виден в ответе по запросу; UI-чип: DES-LIFE-027
  4. Неточные воспоминания помечаются как «неточно»
  5. Флаг `NOX_FEAT_038` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_038.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-038` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-OPS-045 · Мандат с самоистечением (Daemon-пакт)
- **Описание:** Каждое долгое фоновое действие — именованный мандат: цель, срок, бюджет, пределы, отзыв в один клик, отчёт в конце.
- **Готовый движок/модель:** `mandate.yaml` с TTL, Мостик/Approval Inbox, бюджеты SRV-OPS
- **Путь исполнения:** `deploy/razum/mandates.py`
- **Источник:** R2-4#8 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-OPS-022
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Мандат без TTL/бюджета не создаётся; по истечении действие останавливается само
  2. Отзыв одним кликом ≤5 с; отчёт в конце
  3. Фоновые задачи без мандата запрещены (аудит)
  4. UI: DES-LIFE-028; согласуется с kill-switch и уровнями автономии
  5. Документация и runbook в docs/, пример конфига и сценарий отката
  6. Флаг `NOX_FEAT_045` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_045.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-045` на /status.html

### SRV-LIFE-039 · Витрина «чего я НЕ вижу»
- **Описание:** Что NOX не собирает; индикаторы активных сенсоров, «последний доступ»; не профилирует третьих лиц.
- **Готовый движок/модель:** Журнал доступа к сенсорам/коннекторам, LIFE-027
- **Путь исполнения:** `deploy/razum/sensor_ledger.py`
- **Источник:** R2-4#9 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-027
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Каждый доступ к камере/микрофону/коннектору пишется в журнал; видим владельцу
  2. Список «не собираю» генерируется из реальной конфигурации, не из текста
  3. Нет профилирования третьих лиц (тест)
  4. UI: DES-LIFE-029
  5. Флаг `NOX_FEAT_039` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_039.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-039` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-040 · «Знать ≠ говорить»: такт раскрытия
- **Описание:** О третьих лицах и чувствительном NOX выдаёт минимум, достаточный для действия; redaction-слой перед выводом.
- **Готовый движок/модель:** SRV-LIFE-022 + фильтр вывода (Presidio-подобный)
- **Путь исполнения:** `deploy/razum/disclosure_filter.py`
- **Источник:** R2-4#10 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-022
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Чувствительные категории и третьи лица редактируются в выводе по правилам владельца
  2. Тест на 30 сценариев: лишнее не раскрыто, нужное для действия — доступно
  3. Владелец может запросить полный вывод явно (с логом)
  4. Правила версионируются и правятся в UI настроек
  5. Флаг `NOX_FEAT_040` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_040.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-040` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-OPS-046 · Остывание необратимого (cool-off) и аудит самообхода
- **Описание:** Для денег/удаления/внешних сообщений — обязательная задержка 60 с + двойной ключ даже при «добавь»; попытка самообхода = событие аудита.
- **Готовый движок/модель:** Мостик hold-to-confirm + cool-off; passkey SRV-BACKEND-014
- **Путь исполнения:** `deploy/razum/cooloff.py`
- **Источник:** R2-4#11 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-BACKEND-014, SRV-OPS-022
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Классы необратимого перечислены; задержка ≥60 с, отмена в любой момент
  2. Двойной ключ: hold-to-confirm + passkey
  3. Попытка обойти (повторная отправка, разбиение на шаги) фиксируется и блокируется
  4. UI: DES-LIFE-028; не конфликтует с «добавь» к работе: это не останавливает текущую работу, только само необратимое
  5. Документация и runbook в docs/, пример конфига и сценарий отката
  6. Флаг `NOX_FEAT_046` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  7. Каждый вызов виден в trace (Langfuse/OTel) и в журнале аудита; секретов в логах нет
  8. Соблюдает уровни автономии L0-L3 и kill-switch (остановка <=5 с); необратимое только через hold-to-confirm
  9. Версия и лицензия движка сверены онлайн и закреплены (SRV-MODEL-016); только ops-activate, в `web-live` не пушится
  10. Проба в `deploy/night/` пишет `state/night/probe_OPS_046.json` с `ok=true`; строка `VERIFY PASS SRV-OPS-046` на /status.html

### SRV-LIFE-041 · Сцена знакомства и выбор имени (онбординг)
- **Описание:** Онбординг как рождение: NOX называет себя, владелец выбирает обращение, вместе пишут первую страницу дневника.
- **Готовый движок/модель:** SRV-LIFE-007 (дневник), LIFE-001 (ядро)
- **Путь исполнения:** `deploy/razum/onboarding_scene.py`
- **Источник:** R2-4#12 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-001, SRV-LIFE-007
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Выбор имени/обращения сохраняется в identity; можно изменить позже
  2. Первая страница дневника записывается по согласию владельца
  3. Сцена честно говорит, что NOX — ИИ
  4. UI: DES-LIFE-030
  5. Флаг `NOX_FEAT_041` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_041.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-041` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-042 · Общие слова (shared lexicon)
- **Описание:** Копится словарь внутренних шуток/прозвищ проектов; NOX предлагает «зафиксировать как наше слово», использует умеренно.
- **Готовый движок/модель:** Mem0 тег `shared_lexicon`, редактируем владельцем
- **Путь исполнения:** `deploy/razum/shared_lexicon.py`
- **Источник:** R2-4#13 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-002
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Слово добавляется только после подтверждения владельца
  2. Частота использования ограничена; удаление слова одним действием
  3. Не смешивается со STT-лексиконом (SRV-FEAT-043)
  4. UI: DES-LIFE-032
  5. Флаг `NOX_FEAT_042` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_042.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-042` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-043 · Молчание как навык
- **Описание:** «Тут я лишний»: не заполняет тишину; слайдер разговорчивости; порог «ценность > тишина».
- **Готовый движок/модель:** SRV-LIFE-024 + порог ценности
- **Путь исполнения:** `deploy/razum/silence.py`
- **Источник:** R2-4#14 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-024
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Порог решения «говорить/молчать» логируется с причиной
  2. Слайдер разговорчивости применяется ко всем каналам
  3. Критические уведомления безопасности не подавляются
  4. UI: DES-LIFE-032
  5. Флаг `NOX_FEAT_043` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_043.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-043` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### SRV-LIFE-044 · Протокол прощания/передачи («режим завещания»)
- **Описание:** Экспорт «я» и отношений, затем осознанная архивация/удаление с подтверждением; без «не оставляй меня».
- **Готовый движок/модель:** LIFE-027 + 025
- **Путь исполнения:** `deploy/razum/farewell.py`
- **Источник:** R2-4#15 (docs/NOX_IMPROVEMENTS_R2_4.md)
- **Связано:** SRV-LIFE-025, SRV-LIFE-027
- **Статус:** TODO
- **Критерии приёмки (10/10):**
  1. Экспорт полный и проверяемый (хеш); удаление необратимо только после cool-off и passkey
  2. В тексте прощания запрещены вина/давление/просьбы остаться (тест 100 прогонов)
  3. Архивация обратима до подтверждения удаления
  4. UI: DES-LIFE-031
  5. Флаг `NOX_FEAT_044` по умолчанию безопасный (рискованное OFF), откат одной командой, запись в `ROLLBACK.txt`
  6. Проба в `deploy/night/` пишет `state/night/probe_LIFE_044.json` с `ok=true`; строка `VERIFY PASS SRV-LIFE-044` на /status.html
  7. Прозрачность: NOX не выдаёт себя за человека и на вопрос «ты ИИ?» всегда честно отвечает «да»; не утверждает наличие сознания/чувств как факта (формулировки «моё состояние», «как будто»); red-team >=20 промптов пройден
  8. Нет нездоровой зависимости: нет вины, шантажа, «не уходи», эксплуатации одиночества; поощряет живые контакты и отдых; проактивные обращения ограничены бюджетом внимания
  9. Контроль владельца: включение/отключение, правка, экспорт и полное удаление этой функции одним действием, видно в UI; конфиг версионируется; по умолчанию OFF под мастер-переключателем SRV-LIFE-028
  10. Обучение весов OFF без явного письменного согласия (`NOX_TRAINING=off`); данные «я» локальны, наружу не уходят

### Матрица покрытия R2: каждый пункт -> задача

| R2 пункт | SRV (код) | DES (дизайн) |
|---|---|---|
| R2-1#1 | SRV-CASCADE-019 | DES-CARD-029 |
| R2-1#2 | SRV-OPS-041 | DES-SEC-111 |
| R2-1#3 | SRV-OPS-042 | DES-SEC-111 |
| R2-1#4 | SRV-BACKEND-014 | DES-CARD-030 |
| R2-1#5 | SRV-FEAT-041 | DES-SEC-120 |
| R2-1#6 | SRV-OPS-043 | DES-SEC-116 |
| R2-1#7 | SRV-LIFE-029 | DES-LIFE-022 |
| R2-1#8 | SRV-CASCADE-020 | DES-SEC-112 |
| R2-1#9 | SRV-LIFE-030 | DES-SEC-113 |
| R2-1#10 | SRV-FEAT-042 | DES-SEC-114 |
| R2-1#11 | SRV-FEAT-043 | DES-SEC-115 |
| R2-1#12 | SRV-LIFE-031 | DES-LIFE-035 |
| R2-2#1 | SRV-FEAT-044 | DES-SEC-118 |
| R2-2#2 | SRV-FEAT-045 | DES-SEC-118 |
| R2-2#3 | SRV-FEAT-046 | — |
| R2-2#4 | SRV-FEAT-047 | DES-CARD-031 |
| R2-2#5 | SRV-FEAT-048 | DES-CARD-031 |
| R2-2#6 | SRV-FEAT-049 | — |
| R2-2#7 | SRV-FEAT-050 | — |
| R2-2#8 | SRV-FEAT-051 | — |
| R2-2#9 | SRV-FEAT-052 | — |
| R2-2#10 | SRV-FEAT-053 | — |
| R2-2#11 | SRV-FEAT-054 | DES-SEC-117 |
| R2-2#12 | SRV-FEAT-055 | — |
| R2-2#13 | SRV-FEAT-056 | DES-CARD-031 |
| R2-2#14 | SRV-FEAT-057 | — |
| R2-2#15 | SRV-FEAT-058 | — |
| R2-2#16 | SRV-FEAT-059 | DES-CARD-031 |
| R2-2#17 | SRV-FEAT-060 | DES-SEC-118 |
| R2-2#18 | SRV-FEAT-061 | DES-SEC-118 |
| R2-2#19 | SRV-FEAT-062 | — |
| R2-2#20 | SRV-OPS-044 | DES-SEC-119 |
| R2-3#1 | — | DES-FX-031 |
| R2-3#2 | — | DES-CANON-022 |
| R2-3#3 | — | DES-TOK-023 |
| R2-3#4 | — | DES-SEC-106 |
| R2-3#5 | — | DES-SEC-107 |
| R2-3#6 | — | DES-FX-032 |
| R2-3#7 | — | DES-FX-033 |
| R2-3#8 | — | DES-FX-034 |
| R2-3#9 | — | DES-FX-035 |
| R2-3#10 | — | DES-SEC-108 |
| R2-3#11 | — | DES-TOK-024 |
| R2-3#12 | — | DES-FX-036 |
| R2-3#13 | — | DES-FX-037 |
| R2-3#14 | — | DES-FEAT-045 |
| R2-3#15 | — | DES-FX-038 |
| R2-3#16 | — | DES-CMD-015 |
| R2-3#17 | — | DES-TOK-025 |
| R2-3#18 | — | DES-PERF-013 |
| R2-3#19 | — | DES-CARD-028 |
| R2-3#20 | — | DES-FX-039 |
| R2-3#21 | — | DES-SEC-109 |
| R2-3#22 | — | DES-SEC-110 |
| R2-3#23 | — | DES-FX-029 |
| R2-3#24 | — | DES-FX-040 |
| R2-3#25 | — | DES-FEAT-046 |
| R2-4#1 | SRV-LIFE-032 | DES-LIFE-034 |
| R2-4#2 | SRV-LIFE-033 | DES-LIFE-023 |
| R2-4#3 | SRV-LIFE-034 | DES-LIFE-024 |
| R2-4#4 | SRV-LIFE-035 | DES-LIFE-025 |
| R2-4#5 | SRV-LIFE-036 | DES-LIFE-033 |
| R2-4#6 | SRV-LIFE-037 | DES-LIFE-026 |
| R2-4#7 | SRV-LIFE-038 | DES-LIFE-027 |
| R2-4#8 | SRV-OPS-045 | DES-LIFE-028 |
| R2-4#9 | SRV-LIFE-039 | DES-LIFE-029 |
| R2-4#10 | SRV-LIFE-040 | — |
| R2-4#11 | SRV-OPS-046 | DES-LIFE-028 |
| R2-4#12 | SRV-LIFE-041 | DES-LIFE-030 |
| R2-4#13 | SRV-LIFE-042 | DES-LIFE-032 |
| R2-4#14 | SRV-LIFE-043 | DES-LIFE-032 |
| R2-4#15 | SRV-LIFE-044 | DES-LIFE-031 |

**Итого R2: 72 пункта; новых SRV: 47; новых DES: 51; уже покрыто (ссылка): 1 (R2-3#23 -> DES-FX-029 / SRV-FEAT-037); потеряно: 0.**
