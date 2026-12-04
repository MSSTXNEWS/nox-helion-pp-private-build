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
