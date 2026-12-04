# NOX HELION: ПОЛНОЕ СОСТОЯНИЕ (одна мега-таблица, 7 категорий)

Дата: 2026-12-04 · ветка `ops-activate` · только документ, сервер не трогался. Источники: `docs/NOX_DOWNLOAD_DETAIL.md` (DL-001..092), `docs/NOX_COMPUTE_ARCHITECTURE.md`, `docs/NOX_MASTER_REGISTRY.md` (разд. 3), `deploy/nox_cleanup_detail.py`, `deploy/canon_tasks/*`, `deploy/model_map.json`, `deploy/load_all_models.py` + живые факты с сервера (даны поручением). `n/v` = вес в карте не измерен. `ЕСТЬ*` = роль ACTIVE, запись на диске не проверена.

Колонка 4: «резерв/устар.» = запись в карте, не удаляется автоматически, решение владельца; «вне карты» = вес не относится ни к одной роли.

## 1. ЧТО ЕСТЬ НА ДИСКЕ (`/workspace/nox`, мастер-копия весов)

Факт сервера: 350.7 ГБ весов, диск 99% занят, свободно ~6 ГБ.

| ID | Роль / для чего | Где-статус | Удалить вместо (дубль/старое или —) |
|---|---|---|---|
| DL-001 | body: ядро/тело — тело :8104 (резидент GPU) | ЕСТЬ на диске (снимок ЕСТЬ) | — |
| DL-002 | opus-35b: совет старший — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ) | — |
| DL-003 | glm-47: совет агентный — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ) | — |
| DL-004 | coder-30b: код старший | ЕСТЬ на диске (снимок ЕСТЬ) | — |
| DL-005 | qwen3-30b-a3b: каскад — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ) | — |
| DL-006 | qwq-32b: дивергентный — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ) | — |
| DL-007 | qwen3-32b: надёжный разум — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-008 | gpt-oss-20b: учитель глубины — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-009 | gemma3-12b: альтернативный взгляд — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-010 | mistral-small-24b: учитель — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-011 | ctx-14b-1m: контекст-держатель — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-012 | ctx-7b-1m: контекст лёгкий — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-013 | gen_fuser: свод/слияние (fallback) | ЕСТЬ на диске (снимок ЕСТЬ) | — |
| DL-022 | mdeberta-xnli: NLI противоречия | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-023 | deberta-zeroshot: zero-shot классиф | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-029 | coder-1.5b: код лёгкий | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-030 | nemotron-code-7b: код-ревью | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-031 | shieldgemma-2b: guard | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-032 | llama-guard-3-1b: guard альт | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-034 | gliner: NER сущности | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-035 | cedr-emotion: эмоция собеседника | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-036 | rubert-tiny2: ru классификатор | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-039 | mt-ru-es: перевод RU->ES | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-040 | mt-es-ru: перевод ES->RU | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-041 | mt-ru-en: перевод RU->EN | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-042 | mt-en-ru: перевод EN->RU | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-043 | nllb-600m: перевод мультиязык | ЕСТЬ на диске (снимок ЕСТЬ*) | резерв/устар. (дубль hy-mt1.5-7b), решение владельца |
| DL-046 | silero-vad: VAD активность голоса | ЕСТЬ на диске (живой факт: служба :8309 поднята; снимок карты: ДОКАЧАТЬ); 0.00 ГБ | — |
| DL-048 | nemotron-nano-4b: советник нано — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-049 | tlite-2.1: RU советник — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-050 | stewards-9b: распорядитель — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-051 | nemotron-cascade-8b: каскад мышление — советник каскада (llama-swap) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-052 | qwen3guard-0.6b: guard 3 запрета | ЕСТЬ на диске (снимок ЕСТЬ*) | резерв/устар. (дубль qwen3guard-4b), решение владельца |
| DL-054 | qwen3-embed-4b: эмбеддинги ОСНОВНОЙ (MTEB-ML 69.45 vs bge-m3 59.56) | ЕСТЬ на диске (живой факт: служба :8301 поднята; снимок карты: ДОКАЧАТЬ); 2.50 ГБ | — |
| DL-055 | qwen3-reranker-4b: реранк ОСНОВНОЙ (MMTEB-R 72.74 vs bge-v2-m3 58.36) | ЕСТЬ на диске (живой факт: служба :8302 поднята; снимок карты: ДОКАЧАТЬ); 2.50 ГБ | — |
| DL-056 | qwen3-vl-8b: зрение ОСНОВНОЕ (замена Qwen2.5-VL) | ЕСТЬ на диске (живой факт: служба :8308 поднята; снимок карты: ДОКАЧАТЬ); 5.03 ГБ | — |
| DL-060 | devstral-small-2-24b: код агентный SWE (SWE-bench Verified 68.0%) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-061 | qwen3-4b-thinking-2507: математика/рассуждение нано (AIME25 81.3) | ЕСТЬ на диске (живой факт: служба :8303 поднята; снимок карты: ДОКАЧАТЬ); 2.50 ГБ | — |
| DL-062 | arch-router-1.5b: роутер глубины/маршрутов (заполняет HOLD) | ЕСТЬ на диске (живой факт: служба :8304 поднята; снимок карты: ДОКАЧАТЬ); 0.99 ГБ | — |
| DL-063 | hy-mt1.5-7b: перевод сильный RU/ES/EN | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-064 | qwen3guard-4b: guard 3 запрета сильный | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-068 | query-expander-1.7b: улучшитель запроса (lex/vec/hyde) | ЕСТЬ на диске (живой факт: служба :8305 поднята; снимок карты: ДОКАЧАТЬ); 1.28 ГБ | — |
| DL-072 | coderankembed-gguf: поиск кода по смыслу ОСНОВНОЙ (llama.cpp --embedding; V10E-12-05) | ЕСТЬ на диске (живой факт: служба :8307 поднята; снимок карты: ДОКАЧАТЬ); 0.15 ГБ | — |
| DL-075 | qwen25-coder-7b: код компактный, patch/diff (V10E-12-08) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-081 | sweep-next-edit-1.5b: next-edit подсказки (V10E-12-13) | ЕСТЬ на диске (живой факт: служба :8306 поднята; снимок карты: ДОКАЧАТЬ); 1.54 ГБ | — |
| DL-082 | mdeberta-mnli-xnli: NLI альтернативная ревизия (V10E-12-04) | ЕСТЬ на диске (снимок ЕСТЬ*) | — |
| DL-083 | gliner25-multi: NER/извлечение схем GLiNER2.5 multi (NX10-MX-01) | ЕСТЬ на диске (снимок ЕСТЬ*); 1.20 ГБ | — |
| DISK-UNMAPPED | Немапнутые веса в `models/`: не относятся ни к одной записи model_map, не в конфигах, не открыты, не моложе 2 ч | на диске ~7.1 ГБ; точный список: `state/cleanup_detail_manifest.tsv` (класс DEL / QUESTION) | УДАЛИТЬ строки DEL манифеста (лимит 25 ГБ; ~7.1 ГБ), дубль/старое |
| DISK-ORPHANS | Веса-сироты из `/dev/shm`, переехавшие на диск | `models/shm_offload/orphans/` (побайтная сверка) | решение владельца по списку отчёта `mem_arch.txt` |

## 2. ЧТО В RAM (`/dev/shm`, мелкое горячее)

Правило: в tmpfs только записи из SERVE <= 1 ГБ (`NOX_RAM_HOT_MAX_GB`); остальное с проверенной копией на диске уходит из tmpfs.

| ID | Роль / для чего | Где-статус | Удалить вместо (дубль/старое или —) |
|---|---|---|---|
| DL-011 | ctx-14b-1m: контекст-держатель — советник каскада (llama-swap) | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| DL-013 | gen_fuser: свод/слияние (fallback) | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| DL-051 | nemotron-cascade-8b: каскад мышление — советник каскада (llama-swap) | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| DL-030 | nemotron-code-7b: код-ревью | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| DL-012 | ctx-7b-1m: контекст лёгкий — советник каскада (llama-swap) | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| RAM-UNMAPPED | qwen35-4b-critic: в `model_map.json` записи нет (роль в конфигах не найдена) | RAM резидент (живой факт); копия на диске не подтверждена | вне карты: кандидат (манифест QUESTION), сперва копия на диск, решение владельца |
| DL-022 | mdeberta-xnli: NLI противоречия | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| DL-023 | deberta-zeroshot: zero-shot классиф | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| DL-039 | mt-ru-es: перевод RU->ES | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| DL-040 | mt-es-ru: перевод ES->RU | RAM резидент (живой факт); часть переведена на диск, tmpfs-копия удаляется после побайтной сверки; роль: диск + CPU mmap | — |
| RAM-UNMAPPED | qwen35-0.8b: в `model_map.json` записи нет (роль в конфигах не найдена) | RAM резидент (живой факт); копия на диске не подтверждена | вне карты: кандидат (манифест QUESTION), сперва копия на диск, решение владельца |
| RAM-UNMAPPED | mmarco-rerank: в `model_map.json` записи нет (роль в конфигах не найдена) | RAM резидент (живой факт); копия на диске не подтверждена | вне карты: кандидат (манифест QUESTION), сперва копия на диск, решение владельца |
| DL-046 | silero-vad: VAD, служба :8309 | RAM горячее (<=1 ГБ) + CPU :8309 по архитектуре | — |

## 3. ЧТО В ВИДЕОКАРТЕ (GPU)

GPU 49 ГБ: тело :8104 резидент ~22 ГБ, свободно ~27 ГБ. Совет грузится в VRAM через llama-swap по запросу и выгружается (`NOX_GPU_UNLOAD_AFTER=1`). Тяжёлые только по слову владельца.

| ID | Роль / для чего | Где-статус | Удалить вместо (дубль/старое или —) |
|---|---|---|---|
| DL-001 | body: ядро/тело, qwen3.6-35b-a3b Q4 | GPU РЕЗИДЕНТ :8104 (~22 ГБ VRAM), диск = мастер | — |
| DL-002 | opus-35b: совет старший — советник каскада (llama-swap) | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ | — |
| DL-003 | glm-47: совет агентный — советник каскада (llama-swap) | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ | — |
| DL-005 | qwen3-30b-a3b: каскад — советник каскада (llama-swap) | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ | — |
| DL-006 | qwq-32b: дивергентный — советник каскада (llama-swap) | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ | — |
| DL-007 | qwen3-32b: надёжный разум — советник каскада (llama-swap) | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ* | — |
| DL-008 | gpt-oss-20b: учитель глубины — советник каскада (llama-swap) | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ* | — |
| DL-010 | mistral-small-24b: учитель — советник каскада (llama-swap) | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ* | — |
| DL-004 | coder-30b: код старший | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ | — |
| DL-060 | devstral-small-2-24b: код агентный SWE (SWE-bench Verified 68.0%) | GPU по запросу через llama-swap (диск = мастер); статус ЕСТЬ* | — |
| DL-066 | body-mtp: ядро/тело с MTP-головой (замена body для --spec-type draft-mtp) | GPU ТОЛЬКО по согласию владельца (22.66 ГБ); сейчас не в VRAM, на диск по слову | — |
| DL-015 | skywork-reward: критик/награда | GPU ТОЛЬКО по согласию владельца (15.01 ГБ); сейчас не в VRAM, на диск по слову | — |
| DL-038 | skywork-vl-reward: судья графики | GPU ТОЛЬКО по согласию владельца (16.58 ГБ); сейчас не в VRAM, на диск по слову | — |
| DL-053 | math-prm: процесс-награда шагов | GPU ТОЛЬКО по согласию владельца (15.26 ГБ); сейчас не в VRAM, на диск по слову | — |
| DL-025 | bespoke-minicheck-7b: факт-чек сильный (только некоммерч. CC BY-NC) | GPU ТОЛЬКО по согласию владельца (15.48 ГБ); сейчас не в VRAM, на диск по слову | — |
| DL-026 | lynx-8b: галлюцинации | GPU ТОЛЬКО по согласию владельца (16.06 ГБ); сейчас не в VRAM, на диск по слову | — |
| DL-088 | flux2-klein-4b: рисование FLUX.2 klein 4B (NX10-MX-06), GPU по запросу | GPU ТОЛЬКО по согласию владельца (23.70 ГБ); сейчас не в VRAM, на диск по слову | — |
| DL-091 | ace-step-1.5: звук/музыка ACE-Step-1.5 (канон: допол. 03.12 §3, по запросу на GPU) | GPU ТОЛЬКО по согласию владельца (10.10 ГБ); сейчас не в VRAM, на диск по слову | — |
| DL-092 | gpt-oss-120b: глубокое рассуждение (канон v10: банк моделей, исторический кандидат) — советник каскада (llama-swap) | НЕ НУЖНО: не качать, в VRAM не поднимать (63 ГБ) | не нужно: не качать; если окажется на диске - удалить (63 ГБ) |

## 4. ЧТО В ПРОЦЕССОРЕ (CPU)

CPU: llama.cpp `-ngl 0` (mmap с диска) и ONNX, службы `nox_cpu_*` под supervisor, `nice -n 10`. Поднятые роли (живой факт) идут первыми.

| ID | Роль / для чего | Где-статус | Удалить вместо (дубль/старое или —) |
|---|---|---|---|
| DL-054 | qwen3-embed-4b: роль embed, служба nox_cpu_embed | CPU ПОДНЯТА :8301 (живой факт) | — |
| DL-055 | qwen3-reranker-4b: роль reranker, служба nox_cpu_reranker | CPU ПОДНЯТА :8302 (живой факт) | — |
| DL-061 | qwen3-4b-thinking-2507: роль math, служба nox_cpu_math | CPU ПОДНЯТА :8303 (живой факт) | — |
| DL-062 | arch-router-1.5b: роль router, служба nox_cpu_router | CPU ПОДНЯТА :8304 (живой факт) | — |
| DL-068 | query-expander-1.7b: роль query_expand, служба nox_cpu_query_expand | CPU ПОДНЯТА :8305 (живой факт) | — |
| DL-081 | sweep-next-edit-1.5b: роль nextedit, служба nox_cpu_nextedit | CPU ПОДНЯТА :8306 (живой факт) | — |
| DL-072 | coderankembed-gguf: роль code_embed, служба nox_cpu_code_embed | CPU ПОДНЯТА :8307 (живой факт) | — |
| DL-056 | qwen3-vl-8b: роль vision, служба nox_cpu_vision | CPU ПОДНЯТА :8308 (живой факт) | — |
| DL-046 | silero-vad: роль vad, служба nox_cpu_vad | CPU ПОДНЯТА :8309 (живой факт) | — |
| DL-009 | gemma3-12b: альтернативный взгляд — советник каскада (llama-swap) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-011 | ctx-14b-1m: контекст-держатель — советник каскада (llama-swap) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-012 | ctx-7b-1m: контекст лёгкий — советник каскада (llama-swap) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-048 | nemotron-nano-4b: советник нано — советник каскада (llama-swap) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-049 | tlite-2.1: RU советник — советник каскада (llama-swap) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-050 | stewards-9b: распорядитель — советник каскада (llama-swap) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-051 | nemotron-cascade-8b: каскад мышление — советник каскада (llama-swap) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-029 | coder-1.5b: код лёгкий | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-030 | nemotron-code-7b: код-ревью | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-075 | qwen25-coder-7b: код компактный, patch/diff (V10E-12-08) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-013 | gen_fuser: свод/слияние (fallback) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ | — |
| DL-014 | pairrm: свод/ранг | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-016 | skywork-reward-small: критик лёгкий | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-087 | compassverifier-3b: критик/верификатор ответов каскада CompassVerifier (NX10-MX-05) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-017 | bge-m3: эмбеддинги | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль qwen3-embed-4b), решение владельца |
| DL-018 | bge-reranker: реранк | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль qwen3-reranker-4b), решение владельца |
| DL-019 | qwen3-reranker-0.6b: реранк лёгкий | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль qwen3-reranker-4b), решение владельца |
| DL-020 | qwen3-embed-0.6b: эмбеддинги альт | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-021 | gte-multilingual: эмбеддинги мультиязык | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-084 | llmlingua2-mbert: сжатие промптов LLMLingua-2 (NX10-MX-02) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-022 | mdeberta-xnli: NLI противоречия | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-023 | deberta-zeroshot: zero-shot классиф | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-024 | minicheck: факт-чек ОСНОВНОЙ (MIT) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-034 | gliner: NER сущности | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-078 | mt5-xlsum: суммаризатор-нано (V10E-12-10) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-082 | mdeberta-mnli-xnli: NLI альтернативная ревизия (V10E-12-04) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-083 | gliner25-multi: NER/извлечение схем GLiNER2.5 multi (NX10-MX-01) | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-086 | tabicl-v2-clf: табличный классификатор TabICLv2 для самооценки/исходов (NX10-MX-04) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-090 | protectai-rejection: проверка утверждений: детектор отказа/отклонения (канон v10, банк моде | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-031 | shieldgemma-2b: guard | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-032 | llama-guard-3-1b: guard альт | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-033 | prompt-guard: анти-джейлбрейк | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ (gated: доступ HF владельца) | — |
| DL-052 | qwen3guard-0.6b: guard 3 запрета | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | резерв/устар. (дубль qwen3guard-4b), решение владельца |
| DL-064 | qwen3guard-4b: guard 3 запрета сильный | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-027 | math-1.5b: математика | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль qwen3-4b-thinking-2507), решение владельца |
| DL-028 | math-7b: математика сильная | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль qwen3-4b-thinking-2507), решение владельца |
| DL-035 | cedr-emotion: эмоция собеседника | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-036 | rubert-tiny2: ru классификатор | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-039 | mt-ru-es: перевод RU->ES | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-040 | mt-es-ru: перевод ES->RU | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-041 | mt-ru-en: перевод RU->EN | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-042 | mt-en-ru: перевод EN->RU | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-043 | nllb-600m: перевод мультиязык | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | резерв/устар. (дубль hy-mt1.5-7b), решение владельца |
| DL-063 | hy-mt1.5-7b: перевод сильный RU/ES/EN | CPU по вызову (диск mmap/ONNX); статус ЕСТЬ* | — |
| DL-045 | whisper-small: STT распознавание | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-047 | kokoro-tts: TTS синтез | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль qwen3-tts-1.7b), решение владельца |
| DL-058 | whisper-large-v3-turbo: STT мультиязык (es/en) вторая после gigaam-v3 (809M, 4 decoder-слоя) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль gigaam-v3), решение владельца |
| DL-059 | gigaam-v3: STT ru ОСНОВНОЙ (Conformer 220-240M, onnx-asr) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-065 | qwen3-tts-1.7b: TTS с русским (fp16/sdpa, без FA2) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-070 | qwen3-asr-0.6b: ASR RU/ES кандидат (V10E-12-02) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль gigaam-v3), решение владельца |
| DL-071 | qwen3-asr-1.7b-gguf: ASR GGUF (llama.cpp) для Turing | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-074 | qwen3-tts-0.6b: TTS малый, готовые голоса (V10E-12-07) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль qwen3-tts-1.7b), решение владельца |
| DL-079 | faster-whisper-small: STT CPU INT8 (V10E-12-11) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-089 | chatterbox-mtl: голос Chatterbox Multilingual V3 (NX10-MX-07), только после слепого ср | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-037 | qwen-vl-7b: зрение | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль qwen3-vl-8b), решение владельца |
| DL-057 | qwen3-vl-8b-mmproj: зрение mmproj | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-069 | paddleocr-vl-1.6: OCR/таблицы/печати (V10E-12-01) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-073 | sam2.1-hiera-tiny: маска/трекинг объекта (V10E-12-06) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-076 | ui-tars-1.5-7b: понимание GUI, координаты контрола (V10E-12-09) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-077 | ui-tars-1.5-7b-mmproj: mmproj для ui-tars-1.5-7b | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-080 | dinov2-small: визуальные признаки/дедуп кадров (V10E-12-12) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-085 | siglip2-base: зрение: эмбеддинги изображение-текст SigLIP2 (NX10-MX-03) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |
| DL-044 | draft-0.5b: draft speculative (устар.) — файл-черновик для -md (службы нет) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | резерв/устар. (дубль draft-qwen3-0.6b), решение владельца |
| DL-067 | draft-qwen3-0.6b: draft для dense Qwen3-32B/Qwen3-14B (-md) — файл-черновик для -md (службы нет) | CPU по вызову (диск mmap/ONNX); статус ДОКАЧАТЬ | — |

## 5. ЧТО ОСТАЁТСЯ СКАЧАТЬ

Снимок карты: ДОКАЧАТЬ 45 (83.2 ГБ; 44 авто-докачка без согласий, 1 gated). Из них 9 служб + mmproj уже подняты по живому факту (отмечены). Режим `NOX_PLACEMENT=disk`, источник hf-mirror.com, пол диска `NOX_DL_FLOOR_GB=12`.

| ID | Роль / для чего | Где-статус | Удалить вместо (дубль/старое или —) |
|---|---|---|---|
| DL-072 | coderankembed-gguf: поиск кода по смыслу ОСНОВНОЙ (llama.cpp --embedding; V10E-12-05) | ДОКАЧАТЬ, 0.15 ГБ, `brandtcormorant/CodeRankEmbed-Q8_0-GGUF` (по живому факту служба уже поднята) | — |
| DL-081 | sweep-next-edit-1.5b: next-edit подсказки (V10E-12-13) | ДОКАЧАТЬ, 1.54 ГБ, `sweepai/sweep-next-edit-1.5B` (по живому факту служба уже поднята) | — |
| DL-014 | pairrm: свод/ранг | ДОКАЧАТЬ, 1.74 ГБ, `llm-blender/PairRM` | — |
| DL-016 | skywork-reward-small: критик лёгкий | ДОКАЧАТЬ, 3.44 ГБ, `Skywork/Skywork-Reward-V2-Qwen3-1.7B` | — |
| DL-087 | compassverifier-3b: критик/верификатор ответов каскада CompassVerifier (NX10-MX-05) | ДОКАЧАТЬ, 6.80 ГБ, `opencompass/CompassVerifier-3B` | — |
| DL-017 | bge-m3: эмбеддинги | ДОКАЧАТЬ, 2.27 ГБ, `BAAI/bge-m3` | резерв/устар. (дубль qwen3-embed-4b), решение владельца |
| DL-018 | bge-reranker: реранк | ДОКАЧАТЬ, 2.27 ГБ, `BAAI/bge-reranker-v2-m3` | резерв/устар. (дубль qwen3-reranker-4b), решение владельца |
| DL-019 | qwen3-reranker-0.6b: реранк лёгкий | ДОКАЧАТЬ, 1.19 ГБ, `Qwen/Qwen3-Reranker-0.6B` | резерв/устар. (дубль qwen3-reranker-4b), решение владельца |
| DL-020 | qwen3-embed-0.6b: эмбеддинги альт | ДОКАЧАТЬ, 1.19 ГБ, `Qwen/Qwen3-Embedding-0.6B` | — |
| DL-021 | gte-multilingual: эмбеддинги мультиязык | ДОКАЧАТЬ, 0.60 ГБ, `Alibaba-NLP/gte-multilingual-base` | — |
| DL-054 | qwen3-embed-4b: эмбеддинги ОСНОВНОЙ (MTEB-ML 69.45 vs bge-m3 59.56) | ДОКАЧАТЬ, 2.50 ГБ, `Qwen/Qwen3-Embedding-4B-GGUF` (по живому факту служба уже поднята) | — |
| DL-055 | qwen3-reranker-4b: реранк ОСНОВНОЙ (MMTEB-R 72.74 vs bge-v2-m3 58.36) | ДОКАЧАТЬ, 2.50 ГБ, `mradermacher/Qwen3-Reranker-4B-GGUF` (по живому факту служба уже поднята) | — |
| DL-068 | query-expander-1.7b: улучшитель запроса (lex/vec/hyde) | ДОКАЧАТЬ, 1.28 ГБ, `tobil/qmd-query-expansion-1.7B-gguf` (по живому факту служба уже поднята) | — |
| DL-084 | llmlingua2-mbert: сжатие промптов LLMLingua-2 (NX10-MX-02) | ДОКАЧАТЬ, 0.80 ГБ, `microsoft/llmlingua-2-bert-base-multilingual-cased-meetingbank` | — |
| DL-024 | minicheck: факт-чек ОСНОВНОЙ (MIT) | ДОКАЧАТЬ, 3.13 ГБ, `lytang/MiniCheck-Flan-T5-Large` | — |
| DL-078 | mt5-xlsum: суммаризатор-нано (V10E-12-10) | ДОКАЧАТЬ, 2.33 ГБ, `csebuetnlp/mT5_multilingual_XLSum` | — |
| DL-086 | tabicl-v2-clf: табличный классификатор TabICLv2 для самооценки/исходов (NX10-MX-04) | ДОКАЧАТЬ, 0.12 ГБ, `jingang/TabICL` | — |
| DL-090 | protectai-rejection: проверка утверждений: детектор отказа/отклонения (канон v10, банк моде | ДОКАЧАТЬ, 0.35 ГБ, `protectai/distilroberta-base-rejection-v1` | — |
| DL-033 | prompt-guard: анти-джейлбрейк | ДОКАЧАТЬ, 1.10 ГБ, `meta-llama/Llama-Prompt-Guard-2-86M` [GATED: доступ HF владельца] | — |
| DL-027 | math-1.5b: математика | ДОКАЧАТЬ, 0.99 ГБ, `bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF` | резерв/устар. (дубль qwen3-4b-thinking-2507), решение владельца |
| DL-028 | math-7b: математика сильная | ДОКАЧАТЬ, 4.68 ГБ, `bartowski/Qwen2.5-Math-7B-Instruct-GGUF` | резерв/устар. (дубль qwen3-4b-thinking-2507), решение владельца |
| DL-061 | qwen3-4b-thinking-2507: математика/рассуждение нано (AIME25 81.3) | ДОКАЧАТЬ, 2.50 ГБ, `unsloth/Qwen3-4B-Thinking-2507-GGUF` (по живому факту служба уже поднята) | — |
| DL-045 | whisper-small: STT распознавание | ДОКАЧАТЬ, 0.49 ГБ, `ggerganov/whisper.cpp` | — |
| DL-046 | silero-vad: VAD активность голоса | ДОКАЧАТЬ, 0.00 ГБ, `onnx-community/silero-vad` (по живому факту служба уже поднята) | — |
| DL-047 | kokoro-tts: TTS синтез | ДОКАЧАТЬ, 0.45 ГБ, `onnx-community/Kokoro-82M-v1.0-ONNX` | резерв/устар. (дубль qwen3-tts-1.7b), решение владельца |
| DL-058 | whisper-large-v3-turbo: STT мультиязык (es/en) вторая после gigaam-v3 (809M, 4 decoder-слоя) | ДОКАЧАТЬ, 0.57 ГБ, `ggerganov/whisper.cpp` | резерв/устар. (дубль gigaam-v3), решение владельца |
| DL-059 | gigaam-v3: STT ru ОСНОВНОЙ (Conformer 220-240M, onnx-asr) | ДОКАЧАТЬ, 1.12 ГБ, `istupakov/gigaam-v3-onnx` | — |
| DL-065 | qwen3-tts-1.7b: TTS с русским (fp16/sdpa, без FA2) | ДОКАЧАТЬ, 4.52 ГБ, `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` | — |
| DL-070 | qwen3-asr-0.6b: ASR RU/ES кандидат (V10E-12-02) | ДОКАЧАТЬ, 1.88 ГБ, `Qwen/Qwen3-ASR-0.6B` | резерв/устар. (дубль gigaam-v3), решение владельца |
| DL-071 | qwen3-asr-1.7b-gguf: ASR GGUF (llama.cpp) для Turing | ДОКАЧАТЬ, 2.52 ГБ, `ggml-org/Qwen3-ASR-1.7B-GGUF` | — |
| DL-074 | qwen3-tts-0.6b: TTS малый, готовые голоса (V10E-12-07) | ДОКАЧАТЬ, 2.49 ГБ, `Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice` | резерв/устар. (дубль qwen3-tts-1.7b), решение владельца |
| DL-079 | faster-whisper-small: STT CPU INT8 (V10E-12-11) | ДОКАЧАТЬ, 0.49 ГБ, `Systran/faster-whisper-small` | — |
| DL-089 | chatterbox-mtl: голос Chatterbox Multilingual V3 (NX10-MX-07), только после слепого ср | ДОКАЧАТЬ, 3.40 ГБ, `ResembleAI/chatterbox` | — |
| DL-037 | qwen-vl-7b: зрение | ДОКАЧАТЬ, 4.68 ГБ, `ggml-org/Qwen2.5-VL-7B-Instruct-GGUF` | резерв/устар. (дубль qwen3-vl-8b), решение владельца |
| DL-056 | qwen3-vl-8b: зрение ОСНОВНОЕ (замена Qwen2.5-VL) | ДОКАЧАТЬ, 5.03 ГБ, `Qwen/Qwen3-VL-8B-Instruct-GGUF` (по живому факту служба уже поднята) | — |
| DL-057 | qwen3-vl-8b-mmproj: зрение mmproj | ДОКАЧАТЬ, 0.75 ГБ, `Qwen/Qwen3-VL-8B-Instruct-GGUF` | — |
| DL-069 | paddleocr-vl-1.6: OCR/таблицы/печати (V10E-12-01) | ДОКАЧАТЬ, 1.92 ГБ, `PaddlePaddle/PaddleOCR-VL-1.6` | — |
| DL-073 | sam2.1-hiera-tiny: маска/трекинг объекта (V10E-12-06) | ДОКАЧАТЬ, 0.16 ГБ, `facebook/sam2.1-hiera-tiny` | — |
| DL-076 | ui-tars-1.5-7b: понимание GUI, координаты контрола (V10E-12-09) | ДОКАЧАТЬ, 4.68 ГБ, `mradermacher/UI-TARS-1.5-7B-GGUF` | — |
| DL-077 | ui-tars-1.5-7b-mmproj: mmproj для ui-tars-1.5-7b | ДОКАЧАТЬ, 0.86 ГБ, `mradermacher/UI-TARS-1.5-7B-GGUF` | — |
| DL-080 | dinov2-small: визуальные признаки/дедуп кадров (V10E-12-12) | ДОКАЧАТЬ, 0.09 ГБ, `facebook/dinov2-small` | — |
| DL-085 | siglip2-base: зрение: эмбеддинги изображение-текст SigLIP2 (NX10-MX-03) | ДОКАЧАТЬ, 1.60 ГБ, `google/siglip2-base-patch16-224` | — |
| DL-044 | draft-0.5b: draft speculative (устар.) — файл-черновик для -md (службы нет) | ДОКАЧАТЬ, 0.40 ГБ, `bartowski/Qwen2.5-0.5B-Instruct-GGUF` | резерв/устар. (дубль draft-qwen3-0.6b), решение владельца |
| DL-062 | arch-router-1.5b: роутер глубины/маршрутов (заполняет HOLD) | ДОКАЧАТЬ, 0.99 ГБ, `katanemo/Arch-Router-1.5B.gguf` (по живому факту служба уже поднята) | — |
| DL-067 | draft-qwen3-0.6b: draft для dense Qwen3-32B/Qwen3-14B (-md) — файл-черновик для -md (службы нет) | ДОКАЧАТЬ, 0.64 ГБ, `unsloth/Qwen3-0.6B-GGUF` | — |
| DL-066 | body-mtp: ядро/тело с MTP-головой (замена body для --spec-type draft-mtp) | ПО СОГЛАСИЮ владельца (`state/owner_consent.json`), 22.66 ГБ, `unsloth/Qwen3.6-35B-A3B-MTP-GGUF` | — |
| DL-015 | skywork-reward: критик/награда | ПО СОГЛАСИЮ владельца (`state/owner_consent.json`), 15.01 ГБ, `Skywork/Skywork-Reward-V2-Llama-3.1-8B` | — |
| DL-038 | skywork-vl-reward: судья графики | ПО СОГЛАСИЮ владельца (`state/owner_consent.json`), 16.58 ГБ, `Skywork/Skywork-VL-Reward-7B` [gated] | — |
| DL-053 | math-prm: процесс-награда шагов | ПО СОГЛАСИЮ владельца (`state/owner_consent.json`), 15.26 ГБ, `Qwen/Qwen2.5-Math-PRM-7B` | — |
| DL-025 | bespoke-minicheck-7b: факт-чек сильный (только некоммерч. CC BY-NC) | ПО СОГЛАСИЮ владельца (`state/owner_consent.json`), 15.48 ГБ, `bespokelabs/Bespoke-MiniCheck-7B` | — |
| DL-026 | lynx-8b: галлюцинации | ПО СОГЛАСИЮ владельца (`state/owner_consent.json`), 16.06 ГБ, `PatronusAI/Llama-3-Patronus-Lynx-8B-Instruct` | — |
| DL-088 | flux2-klein-4b: рисование FLUX.2 klein 4B (NX10-MX-06), GPU по запросу | ПО СОГЛАСИЮ владельца (`state/owner_consent.json`), 23.70 ГБ, `black-forest-labs/FLUX.2-klein-4B` | — |
| DL-091 | ace-step-1.5: звук/музыка ACE-Step-1.5 (канон: допол. 03.12 §3, по запросу на GPU) | ПО СОГЛАСИЮ владельца (`state/owner_consent.json`), 10.10 ГБ, `ACE-Step/Ace-Step1.5` | — |
| DL-092 | gpt-oss-120b: глубокое рассуждение (канон v10: банк моделей, исторический кандидат) — советник каскада (llama-swap) | НЕ НУЖНО, не качать (63.0 ГБ) | не качать / удалить если есть |

## 6. ЧТО НУЖНО ЗАПУСТИТЬ (скачанное)

| ID | Роль / для чего | Где-статус | Удалить вместо (дубль/старое или —) |
|---|---|---|---|
| SVC-COUNCIL | Каскад / совет (llama-swap, GPU-тир по запросу) | К запуску: был who=[], фиксы применены, нужен прогон и проверка совета | — |
| SVC-RAZUM | razum :8790 (ядро ролей) | К запуску | — |
| SVC-GATEWAY | gateway :8793 (guard-шлюз советников) | К запуску | — |
| SVC-BODY | тело :8104 (qwen3.6-35b-a3b, ~22 ГБ VRAM) | К запуску/проверке резидента | — |
| SVC-WEB | веб :8080 | К запуску | — |
| SVC-FATAL | 6 FATAL-сервисов supervisor (список `supervisorctl status`, в репо имён нет) | Разобрать: причина FATAL, чинить или убрать из supervisor | снять мёртвые записи, если сервис не нужен |
| DL-054 | nox_cpu_embed :8301 (qwen3-embed-4b) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| DL-055 | nox_cpu_reranker :8302 (qwen3-reranker-4b) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| DL-061 | nox_cpu_math :8303 (qwen3-4b-thinking-2507) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| DL-062 | nox_cpu_router :8304 (arch-router-1.5b) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| DL-068 | nox_cpu_query_expand :8305 (query-expander-1.7b) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| DL-081 | nox_cpu_nextedit :8306 (sweep-next-edit-1.5b) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| DL-072 | nox_cpu_code_embed :8307 (coderankembed-gguf) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| DL-056 | nox_cpu_vision :8308 (qwen3-vl-8b) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| DL-046 | nox_cpu_vad :8309 (silero-vad) | УЖЕ ПОДНЯТА (живой факт); проверить `/health` razum и `state/cpu_roles.json` | — |
| ROLE-PAIRRANK | Роль `pairrank`: pairrm | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-REWARD | Роль `reward`: skywork-reward-small | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-CRITIC | Роль `critic`: compassverifier-3b | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-EMBED | Роль `embed`: bge-m3, qwen3-embed-0.6b, gte-multilingual | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | bge-m3 (резерв/устар. (дубль qwen3-embed-4b), решение владельца) |
| ROLE-RERANKER | Роль `reranker`: bge-reranker, qwen3-reranker-0.6b | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | bge-reranker (резерв/устар. (дубль qwen3-reranker-4b), решение владельца); qwen3-reranker-0.6b (резерв/устар. (дубль qwen3-reranker-4b), решение владельца) |
| ROLE-PROMPT_COMPRESS | Роль `prompt_compress`: llmlingua2-mbert | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-FACTCHECK | Роль `factcheck`: minicheck, protectai-rejection | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-SUMMARIZER | Роль `summarizer`: mt5-xlsum | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-TABULAR | Роль `tabular`: tabicl-v2-clf | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-JAILBREAK | Роль `jailbreak`: prompt-guard | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-MATH | Роль `math`: math-1.5b, math-7b | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | math-1.5b (резерв/устар. (дубль qwen3-4b-thinking-2507), решение владельца); math-7b (резерв/устар. (дубль qwen3-4b-thinking-2507), решение владельца) |
| ROLE-STT | Роль `stt`: whisper-small, whisper-large-v3-turbo, gigaam-v3, qwen3-asr-0.6b, qwen3-asr-1.7b-gguf, faster-whisper-small | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | whisper-large-v3-turbo (резерв/устар. (дубль gigaam-v3), решение владельца); qwen3-asr-0.6b (резерв/устар. (дубль gigaam-v3), решение владельца) |
| ROLE-TTS | Роль `tts`: kokoro-tts, qwen3-tts-1.7b, qwen3-tts-0.6b, chatterbox-mtl | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | kokoro-tts (резерв/устар. (дубль qwen3-tts-1.7b), решение владельца); qwen3-tts-0.6b (резерв/устар. (дубль qwen3-tts-1.7b), решение владельца) |
| ROLE-VISION | Роль `vision`: qwen-vl-7b | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | qwen-vl-7b (резерв/устар. (дубль qwen3-vl-8b), решение владельца) |
| ROLE-MMPROJ | Роль `mmproj`: qwen3-vl-8b-mmproj, ui-tars-1.5-7b-mmproj | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-OCR | Роль `ocr`: paddleocr-vl-1.6 | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-SEGMENT | Роль `segment`: sam2.1-hiera-tiny | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-GUI | Роль `gui`: ui-tars-1.5-7b | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| ROLE-VISFEAT | Роль `visfeat`: dinov2-small, siglip2-base | Скачать (разд. 5) и поднять службу по мере включения роли (CPU по вызову) | — |
| DL-067 | draft-qwen3-0.6b: draft для dense Qwen3-32B/Qwen3-14B (-md) — файл-черновик для -md (службы нет) | файл-черновик для -md, службы нет; после докачки | — |
| DL-044 | draft-0.5b: draft speculative (устар.) — файл-черновик для -md (службы нет) | файл-черновик для -md, службы нет; после докачки | резерв/устар. (дубль draft-qwen3-0.6b), решение владельца |

## 7. ЧТО НУЖНО ЗАПУСТИТЬ (написанное ноксом, self-код)

Механизм: `razum/selfwork.py`, очередь `state/selfwork/queue.jsonl`, выход `state/selfwork/out/<id>/`, `applied=false`. Промоут в `state/selfwork/promoted` только после py_compile/AST/песочного import и с согласия владельца (`deploy/nox_integrator.py`). Живой счёт исходов: `control_reports/integrator_selfcode.txt` на сервере (в репо нет).

| ID | Роль / для чего | Где-статус | Удалить вместо (дубль/старое или —) |
|---|---|---|---|
| NOX-001 | council_reliability: советники через шлюз :8793 (code) | Стейджинг `out/night-01-council_reliability/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-002 | cascade_invariants: тесты дизайна каскада (code) | Стейджинг `out/night-02-cascade_invariants/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-003 | illustrate_selfcheck: иллюстрации + фоллбек (code) | Стейджинг `out/night-03-illustrate_selfcheck/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-004 | post_load_roles_check: проверка ролей ПОСЛЕ загрузки моделей (task) | Стейджинг `out/night-04-post_load_roles_check/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-005 | review_integrate_features_P0: ревью и стейдж-прогон (code) | Стейджинг `out/night-05-review_integrate_feature/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-006 | review_web_redesign: превью карточного UI (task) | Стейджинг `out/night-06-review_web_redesign/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-007 | perf_baseline: замер каскада до оптимизаций (task) | Стейджинг `out/night-07-perf_baseline/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-008 | perf_parallel_advisors: параллельные советники (A/B) (code) | Стейджинг `out/night-08-perf_parallel_advisors/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-009 | perf_prompt_kv_cache: кэш промпта / KV (code) | Стейджинг `out/night-09-perf_prompt_kv_cache/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-010 | perf_streaming_polish: потоковая отдача (code) | Стейджинг `out/night-10-perf_streaming_polish/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-011 | canon_audit: аудит рамок собственного выхода (task) | Стейджинг `out/night-11-canon_audit/`, applied=false; интегрировать после проверки, исход в integrator_selfcode.txt | — |
| NOX-012:V10E (канон v10) | Посев `selfwork_seed_full.jsonl`, группа V10E (канон v10): 58 ед. | В очереди selfwork (посев), стейджинг, поднять/интегрировать по исходу | — |
| NOX-012:full-C0T1 | Посев `selfwork_seed_full.jsonl`, группа full-C0T1: 24 ед. | В очереди selfwork (посев), стейджинг, поднять/интегрировать по исходу | — |
| NOX-012:full-C0T2 | Посев `selfwork_seed_full.jsonl`, группа full-C0T2: 1 ед. | В очереди selfwork (посев), стейджинг, поднять/интегрировать по исходу | — |
| NOX-012:full-C0T3 | Посев `selfwork_seed_full.jsonl`, группа full-C0T3: 29 ед. | В очереди selfwork (посев), стейджинг, поднять/интегрировать по исходу | — |
| NOX-012:full-C0T4 | Посев `selfwork_seed_full.jsonl`, группа full-C0T4: 20 ед. | В очереди selfwork (посев), стейджинг, поднять/интегрировать по исходу | — |
| NOX-012:full-C1T2 | Посев `selfwork_seed_full.jsonl`, группа full-C1T2: 8 ед. | В очереди selfwork (посев), стейджинг, поднять/интегрировать по исходу | — |
| NOX-012:full-C1T3 | Посев `selfwork_seed_full.jsonl`, группа full-C1T3: 21 ед. | В очереди selfwork (посев), стейджинг, поднять/интегрировать по исходу | — |
| NOX-012:full-C1T4 | Посев `selfwork_seed_full.jsonl`, группа full-C1T4: 46 ед. | В очереди selfwork (посев), стейджинг, поднять/интегрировать по исходу | — |
| NOX-SEED-1 | Первый посев `selfwork_seed.jsonl`: 173 ед. (уже засеяно, в посев-2 пропускается) | Очередь/стейджинг, исходы у интегратора | — |
| NOX-LIVE | `state/selfwork/out/*` (каталоги кода), loose-патчи (`*.patch/*.diff/*selfpatch*/*proposal*`), `queue.jsonl`, `done.json`, `holds.json` | Сервер; счёт даёт интегратор | — |

## ИТОГИ

| Секция | Строк | Итог |
|---|---|---|
| 1 Диск | 49 | 47 записей карты на диске (38 по снимку ЕСТЬ/ЕСТЬ* + 9 служб, поднятых по живому факту) + 2 агрегатные строки; всего весов 350.7 ГБ, свободно ~6 ГБ (99%); немапнутых ~7.1 ГБ к удалению |
| 2 RAM | 13 | 12 резидентов + silero-vad; из них вне карты 3 (qwen35-4b-critic, qwen35-0.8b, mmarco-rerank) |
| 3 GPU | 19 | тело :8104 (~22 ГБ) + 9 советников/кода по запросу + 8 тяжёлых по согласию (134.8 ГБ) + gpt-oss-120b не нужно |
| 4 CPU | 73 | 9 служб :8301-8309 подняты + 64 ролей по вызову (диск mmap/ONNX) |
| 5 Скачать | 54 | 45 докачать (83.2 ГБ, из них 1 gated) + 8 по согласию (134.8 ГБ) + 1 не нужно (gpt-oss-120b 63.0 ГБ) |
| 6 Запустить (скачанное) | 36 | 6 сервисов (совет, razum :8790, gateway :8793, тело :8104, веб :8080, 6 FATAL как одна строка) + 9 CPU-служб (уже подняты) + группы ролей по вызову + 2 draft |
| 7 Запустить (self-код нокса) | 21 | 11 ночных задач + 207 посевных ед. (групп: 8) + первый посев 173 + NOX-LIVE |

**Удалить (дубль/старое):** 13 записей карты «резерв/устар.» (решение владельца): DL-017, DL-018, DL-019, DL-027, DL-028, DL-037, DL-043, DL-044, DL-047, DL-052, DL-058, DL-070, DL-074; плюс немапнутые веса диска ~7.1 ГБ (DEL манифеста), плюс 3 RAM-резидента вне карты (qwen35-4b-critic, qwen35-0.8b, mmarco-rerank), плюс gpt-oss-120b (не качать).

Уникальных помеченных «удалить»: 13 (резерв) + 1 (немапнутые ~7.1 ГБ) + 3 (RAM вне карты) + 1 (gpt-oss-120b) = 18.
