# NOX HELION — АРХИТЕКТУРА ВЫЧИСЛЕНИЙ И ПАМЯТИ (диск / CPU / RAM / GPU)

Статус: действует с 2026-12-04. Реализация: `deploy/nox_mem_arch.py` (слот 43), режим загрузчика `NOX_PLACEMENT=disk` в `deploy/load_all_models.py|.sh`. Карта загрузок: `docs/NOX_DOWNLOAD_MAP.md`.

## Зачем
Факт с сервера: cgroup 125.5 / 129.6 ГБ, `ram_budget` = 0, `/dev/shm` 36 / 62 ГБ, тело :8104 ~22 ГБ, диск `/workspace` 271 / 399 ГБ (место есть), GPU 49 ГБ (тело ~22 ГБ). Прежняя политика «RAM-only» кладёт веса в tmpfs, а tmpfs входит в память cgroup контейнера, поэтому модели перестали лезть в оперативку.

## Что где живёт
| Тир | Что держит | Как |
|---|---|---|
| **ДИСК `/workspace/nox`** | Мастер-копия ВСЕХ весов, в квантованном виде (GGUF Q4+, ONNX int8). Максимум весов живёт здесь | `models/<путь из model_map.json>`; загрузка `NOX_PLACEMENT=disk`; пол свободного диска `NOX_DL_FLOOR_GB` |
| **ПРОЦЕССОР (CPU)** | Максимум ролей и советников: CPU-инференс llama.cpp (`-ngl 0`, mmap с диска, `-t` = все ядра) и ONNX | службы `nox_cpu_<роль>` (supervisor), порты 8301-8309, `nice -n 10`, `CUDA_VISIBLE_DEVICES=""` |
| **RAM `/dev/shm`** | Только горячее, мелкое, латентно-критичное (<= `NOX_RAM_HOT_MAX_GB`, по умолч. 1 ГБ; сейчас silero-vad и подобное). Остальное в tmpfs НЕ держим | запас (headroom) в cgroup сохраняется: `ram_budget` > 0 |
| **GPU (видеокарта)** | Тело :8104 + GPU-тир (диффузия, музыка, крупные советники) по запросу и ТОЛЬКО с согласия Создателя | вне авто-прогона; на диск качаются (`NOX_LOAD_GPU_TIER=1`), в VRAM не поднимаются |

## Правила размещения
1. Диск = мастер. Новая модель сначала на диск (`models/...`), проверка sha/манифест как раньше (`state/downloaded_manifest.tsv`).
2. CPU-роль читает вес с диска через mmap (страницы подтягивает page cache по мере надобности, это снимает давление с RAM и VRAM). Путь модели в службе: диск первым, tmpfs запасным (`pick_file`).
3. В tmpfs попадает только запись из `SERVE` размером <= `NOX_RAM_HOT_MAX_GB` (`warm_phase` в disk-режиме остальное пропускает).
4. Выгрузка из tmpfs (`nox_mem_arch.py`): файл удаляется из `/dev/shm` ТОЛЬКО после побайтной сверки копии на диске. Нет копии, значит сперва копия (`.part` -> replace -> сверка). Манифест: `state/mem_arch_manifest.tsv`.
5. Не трогаем никогда: тело :8104, всё открытое/замапленное процессом не из CPU-служб ролей, CORE-имена каскада (body, opus-35b, glm-47, coder-30b, qwen3-*, qwq-32b, gpt-oss-*, gemma3-12b, mistral-small-24b, stewards-9b, nemotron-*, tlite-2.1, silero-vad), пути из `serve/*.yaml` (llama-swap) и supervisor-конфигов, файлы `.part/.incomplete`.
6. Ничего из моделей не удаляется без проверенной копии. Удаляются только tmpfs-копии и кэш загрузок (`hf_cache_prune.py`, только `/dev/shm/nox_cache`).
7. VRAM этим контуром не трогается. Обучение OFF. Ключи, деньги, отправка наружу: только владелец.

## Чистка RAM: «лишнее удалить, особенно из RAM» (уточнение владельца 2026-12-04)
Агрессивно, но без потери весов (`nox_mem_arch.py`):
- Всё, что может работать с диска/CPU, уходит из `/dev/shm` (проверенная побайтно копия на диске, затем удаление tmpfs-копии); избыточные RAM-копии (уже есть на диске) удаляются сразу.
- Кэши: кэш загрузок HF (`hf_cache_prune.py`), torch/triton/inductor/compile-кэши (`/tmp/torchinductor_*`, `/tmp/triton*`, `~/.triton/cache`) и файлы-кэши в `/dev/shm` вне корней моделей.
- Сироты (файлы в `/dev/shm` вне корней моделей, старше 1 ч, никем не открыты и не замаплены): кэш-мусор удаляется; веса (`.gguf/.safetensors/.bin/.onnx/.pt`) НЕ удаляются, а переезжают на диск в `models/shm_offload/orphans/` с побайтной сверкой (решение «нужны ли по карте ролей» принимает владелец по списку в отчёте).
- Не удаляется никогда: веса, нужные ролям; тело :8104; активный каскад; всё, что держит процесс.
- Цель: `ram_budget` заметно > 0 и cgroup usage ниже 125/129 ГБ. Результат до/после: `control_reports/mem_arch.txt`.
- Нагрузка: максимум ролей на CPU (llama.cpp, квант, mmap с диска, все ядра); на GPU остаётся то, что реально требует видеопамять, с учётом свободной VRAM (49 ГБ всего, тело ~22 ГБ, свободно ~27 ГБ; показывается в отчёте). GPU-тир flux/ace-step/gpt-oss только по согласию Создателя.

## Роли на CPU (резидентные службы, `SERVE` в `load_all_models.py`)
embed (qwen3-embed-4b :8301), reranker (qwen3-reranker-4b :8302), math (qwen3-4b-thinking :8303), router (arch-router-1.5b :8304), query_expand (:8305), nextedit (:8306), code_embed (:8307), vision (qwen3-vl-8b + mmproj :8308), vad (silero ONNX :8309). Остальные CPU-тир записи карты (около 44) лежат на диске и поднимаются службой по мере включения роли.

## Роли и модели на GPU (только по согласию Создателя)
Тело :8104 (qwen3.6-35b-a3b Q4, ~22 ГБ VRAM), советники GPU-тира через llama-swap (opus-35b, glm-47, coder-30b, qwen3-30b-a3b, qwq-32b, qwen3-32b, mistral-small-24b, gpt-oss-20b, devstral-small-2-24b). HEAVY-тир (flux2-klein-4b ~23.7 ГБ, ace-step-1.5 ~10 ГБ, тяжёлые fp16 reward/factcheck) и gpt-oss-120b (~63 ГБ MXFP4): только по слову Создателя (`NOX_LOAD_HEAVY=1`; gpt-oss-120b исключён `NOX_LOAD_SKIP`).

## Бюджеты
- `ram_budget = min(свободно tmpfs, cgroup_limit - (usage - inactive_file) - headroom)`, `headroom = max(NOX_RAM_HEADROOM_GB, 25% лимита)`. Политика ставит `NOX_RAM_HEADROOM_GB=16`; фактический запас всё равно не меньше 25% лимита cgroup (~32 ГБ) и пола 8 ГБ.
- Диск: пол `NOX_DL_FLOOR_GB` (политика 60 ГБ свободно; выгрузка из tmpfs держит пол 40 ГБ). Диск `/` самого контейнера ~100%: репозитории и временное держать на `/workspace`.
- CPU: потоки `NOX_CPU_THREADS=auto` = `os.cpu_count()` на службу; службы идут с `nice -n 10`, чтобы не душить тело. При большом числе одновременно активных служб ядра делятся планировщиком ОС.

## Env-флаги (политика: `state/nox_compute.env`, пишет `nox_mem_arch.py`; env вызывающего приоритетнее)
| Флаг | Значение | Смысл |
|---|---|---|
| `NOX_PLACEMENT` | `disk` (по умолч. в коде `ram`) | диск-мастер + CPU mmap; в tmpfs только мелкое |
| `NOX_CPU_THREADS` | `auto` | потоки CPU-служб = все ядра |
| `NOX_LOAD_GPU_TIER` | `1` | GPU-тир качать ТОЛЬКО на диск (в VRAM не поднимается) |
| `NOX_LOAD_HEAVY` | `0` | flux/ace-step/fp16-тяжёлые не качать без слова Создателя |
| `NOX_LOAD_SKIP` | `gpt-oss-120b` | записи, которые не качать без слова Создателя |
| `NOX_RAM_HEADROOM_GB` | `16` | запас cgroup (см. бюджеты) |
| `NOX_RAM_HOT_MAX_GB` | `1.0` | порог «горячего мелкого» для tmpfs |
| `NOX_DL_FLOOR_GB` | `60` | пол свободного диска при загрузке |
| `NOX_LOAD_SERVE` | `1` | поднимать CPU-службы ролей |
| `LLAMA_ARG_MMAP` | `1` | llama.cpp: mmap весов |
Примечание: `nox_all_up.sh`, `nox_bringup_all.py`, `nox_full_enable.sh` задают `NOX_LOAD_GPU_TIER=0` явно в своей строке запуска (осторожный режим); `NOX_PLACEMENT` и остальное они берут из политики.

## Как запускать и проверять
- Запуск: слот 43 (`control/slot43.cmd`) или `python3 -I deploy/nox_mem_arch.py [--dry] [--no-loader] [--no-drop]`. Идемпотентен, flock `state/mem_arch.lock`, таймаут 2400 с (`NOX_MEM_ARCH_MAX_S`).
- Отчёт: `control_reports/mem_arch.txt` (RAM до/после, `ram_budget` до/после, что выгружено, какие CPU-роли поднялись, GPU до/после); машинный: `state/mem_arch.json`; манифест: `state/mem_arch_manifest.tsv`.
- Бюджет вручную: `python3 -I deploy/ram_budget.py --json`. Роли: `state/cpu_roles.json`, `/health` razum. Службы: `supervisorctl status | grep nox_cpu_`. GPU: `nvidia-smi`.
- drop_caches (`echo 1`) выполняется только если `/proc/sys/vm/drop_caches` доступен на запись (в контейнере чаще нет, тогда пропуск); сбрасывает лишь чистый незамапленный кэш, mmap-страницы тела и служб остаются.
- Откат: удалить `state/nox_compute.env` (загрузчик вернётся к `NOX_PLACEMENT=ram`); веса на диске остаются, tmpfs-копии догружаются `hydrate_ram.sh`.

## Решения только за Создателем
Включение GPU-тира в VRAM (flux2, ace-step, gpt-oss-120b и пр.); скачивание gpt-oss-120b (~63 ГБ) и HEAVY на диск; перевод/остановка служб, которые держат tmpfs и не относятся к CPU-службам ролей; любые деньги, ключи и отправка наружу.

## Цепочка «разгрузить -> догрузить -> включить» (`deploy/nox_sequence.py`, слот 44)
1. Этап 1: `nox_mem_arch.py` (RAM -> диск, CPU-роли), если ещё не прогнан.
2. Этап 2: докачка на ДИСК только недостающих мапнутых моделей (`model_map.json`/роли), пол диска `NOX_DL_FLOOR_GB=12`, сторож стоп при свободном < `NOX_SEQ_STOP_GB=10`. Порядок: лёгкие роли -> GPU-тир совета -> HEAVY, но только те, без которых мапнутая роль остаётся HOLD. `gpt-oss-120b` не качается (не используется владельцем).
3. Этап 3: GPU-тир ON-DEMAND (`NOX_GPU_ONDEMAND=1`, `NOX_GPU_RESIDENT=0`, `NOX_GPU_EVICT_BODY=0`, `NOX_GPU_UNLOAD_AFTER=1`; блок в `state/nox_compute.env`, файл `state/nox_gpu_ondemand.env`, реестр `state/gpu_ondemand.json`). Модель грузится в VRAM на время запроса и выгружается; тело :8104 и каскад не вытесняются навсегда. Не влезающие рядом с телом помечены «грузится с временным вытеснением по запросу».
Отчёт: `control_reports/sequence.txt`, итог «ЦЕПОЧКА: этап N/4». Запуск: слот 44.
