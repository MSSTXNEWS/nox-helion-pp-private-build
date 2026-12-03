# NOX SPEEDUPS (llama.cpp под Quadro RTX 8000, Turing sm_75), 2026-12-03
Источники: README llama.cpp server, docs/speculative.md, docs/build.md, PR #22673/#23269/#19493, HF карты. Что не измерено на Turing - [ПРОВЕРИТЬ] (замер на железе обязателен: llama-bench / llama-server логи).

## 1. Сборка
- `cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75` (docs/build.md: перечислять архитектуры вручную). Только sm_75, тогда ускоряется компиляция и нет лишних ядер.
- FlashAttention в llama.cpp - собственные CUDA-ядра, не flash-attn FA2; поддержка Turing добавлена в PR "CUDA: faster Deepseek FA, add Turing support (#13435)" (заголовок коммита). Значит `-fa on` на RTX 8000 допустим (уже стоит в master.sh/fix_cascade.sh).
- `-DGGML_CUDA_FA_ALL_QUANTS=ON` (алиас GGML_CUDA_FA_QUANTS=all) нужен только для смешанных типов K/V, например K q8_0 + V q4_0; для одинаковых q8_0/q8_0 по умолчанию собрано (не проверено явно - [ПРОВЕРИТЬ] при ошибке запуска).
- Не использовать `GGML_CUDA_FORCE_MMQ` по умолчанию: экономит VRAM, но хуже на больших батчах (docs/build.md). У нас 48 ГБ - не нужно.
- bf16 на Turing нет - брать f16/Q-кванты.

## 2. Флаги llama-server (дефолты по README)
| Цель | Флаг | Заметка |
|---|---|---|
| FA | `-fa on` | дефолт auto; явно on |
| KV-квант | `-ctk q8_0 -ctv q8_0` | дефолт f16; почти без потерь (общеизвестно, замер качества [ПРОВЕРИТЬ]); экономит ~2x KV. q4_0 - только для 262k контекстов, риск качества. Квант V требует FA |
| Слои | `-ngl all` (дефолт auto) | 48 ГБ: Q4_K_M 35B-A3B (~20 ГБ) целиком в VRAM |
| MoE на CPU | `--n-cpu-moe N` / `-ot` | только если не влезает (напр. 70B+); для наших моделей не нужно |
| Батч | `-b 2048 -ub 512` дефолт; для длинных промптов пробовать `-ub 1024..2048` | больше ub = быстрее prefill, больше VRAM; подобрать замером |
| Слоты | `-np N` (дефолт -1 auto), `-kvu` (unified KV) | cont-batching включён по умолчанию (-cb) - отдельно ничего не надо |
| Префикс-кэш | `--cache-reuse 256`, `-cram 8192` (MiB, дефолт 8192) | `--cache-reuse` дефолт 0; помогает совету/своду с общим системным промптом |
| Чекпоинты | `-ctxcp 32` дефолт | для гибридов Qwen3.5/3.6 (рекуррентные слои) |
| jinja | `--jinja` | дефолт включён |
Рекомендуемый шаблон для llama-swap (по образцу в master.sh): `... -fa on --jinja -ngl all -ctk q8_0 -ctv q8_0 --cache-reuse 256 --parallel 1`.

## 3. Speculative decoding
### 3a. Qwen3.6-35B-A3B: MTP (приоритет)
- В config Qwen3.6-35B-A3B `mtp_num_hidden_layers: 1`; vLLM-рецепт на карте: `qwen3_next_mtp`, 2 токена. llama.cpp: PR #22673 "MTP Support" merged, `--spec-type draft-mtp --spec-draft-n-max 2..3` (дефолт n-max стал 3 в PR #23269), `--spec-draft-p-min` дефолт 0.0.
- GGUF с MTP-тензорами: `unsloth/Qwen3.6-35B-A3B-MTP-GGUF` (UD-Q4_K_M есть; обычный unsloth/Qwen3.6-35B-A3B-GGUF MTP-файлов не содержит). Добавлено в map как body-mtp. Нужен свежий llama.cpp (после #22673/#23269) - пересобрать.
- Команда: `llama-server -m Qwen3.6-35B-A3B-UD-Q4_K_M.gguf --spec-type draft-mtp --spec-draft-n-max 3 -fa on --jinja -ngl all -ctk q8_0 -ctv q8_0 --no-mmproj` (--no-mmproj если зрение не нужно, экономит VRAM).
- Результаты отчётов: автор PR >2x при 75% acceptance (3 токена); DGX Spark 27B: 28.3 vs 13.1 t/s при c1, но при c4 29.9 vs 41.5 (MTP вредит параллели); на RTX 3090 для 35B-A3B (PR #19493, ngram-режимы) выигрыша не было. Вывод: включать MTP только для слота с `--parallel 1` (одиночный диалог); для совета с параллельными запросами - без MTP. Выигрыш на RTX 8000 [ПРОВЕРИТЬ] замером.
### 3b. Dense (Qwen3-32B и др.): draft-модель
- `-md Qwen3-0.6B-Q8_0.gguf --spec-draft-n-max 8 --spec-draft-n-min 1 -ngld all` (в новой CLI `-md/--spec-draft-model`, `--spec-draft-n-max`, `-ngld`; в старых сборках `--draft-max/--draft-min`). Совпадение vocab: Qwen3-0.6B и Qwen3-32B оба 151936 (config). Числа ускорения на Turing не найдены [ПРОВЕРИТЬ].
- Qwen2.5-0.5B для Qwen3: vocab тоже 151936 у Qwen3, у Qwen2.5-0.5B не проверялся [ПРОВЕРИТЬ]; взят Qwen3-0.6B.
### 3c. Без модели: n-gram (для кода/правки текста)
- `--spec-type ngram-mod --spec-ngram-mod-n-match 24 --spec-ngram-mod-n-min 48 --spec-ngram-mod-n-max 64` (docs/speculative.md). Отчёты PR #19493: Qwen3.5-2B 138 -> 208 t/s (RTX 4000 Ada), но ~10% медленнее на обычном тексте; для агентного кода Devstral/Coder - попробовать, для чата не включать.
- Для гибридов (Gated DeltaNet) откат состояния идёт через checkpoints (`--spec-use-checkpoints on --ctx-checkpoints 12` по PR #19493); один тестер видел расхождение логитов после reject (0/5 в coding-agent) - не включать на проде без регрессионной проверки.

## 4. llama-swap (mostlygeek/llama-swap, docs/config.example.yaml)
- `macros:` для общих флагов: `"common": "-fa on --jinja -ngl all -ctk q8_0 -ctv q8_0"`, подстановка `${common}` в cmd.
- `ttl:` на модель (0 = не выгружать, -1 = глобальный); `healthCheckTimeout:` дефолт 120 с (мин. 15), для 35B поднять до 300-500.
- `hooks.on_startup.preload: ["body"]`.
- Группы: `swap/exclusive/persistent` - держать нано (router, guard, embed, rerank, query-expander ~ 6 ГБ суммарно) в группе `persistent: true, swap: false`, большие (35B, 32B) в группе swap: true. Либо `matrix` с `sets`. Синтаксис group/matrix взят из example.yaml, в разных версиях llama-swap отличается (`routing.router.use`) - сверить с установленной версией.
- Draft-пример для llama-swap в источниках не найден; cmd со строкой llama-server как в п.3.

## 5. Порядок внедрения
1. Пересобрать llama.cpp (sm_75, свежий master). 2. KV q8_0 + --cache-reuse везде. 3. MTP-слот body-mtp с --parallel 1, замер A/B (llama-bench / t/s в логах). 4. draft Qwen3-0.6B для Qwen3-32B. 5. macros/persistent группа в llama-swap.yaml.

## 6. Заход 3: альтернативы llama.cpp под Turing sm_75 (2026-12-03)
Вывод: **llama.cpp остаётся оптимальным**; vLLM/SGLang технически запускаются на sm_75, но не дают выигрыша для нашего профиля (1 GPU 48 ГБ, GGUF, много моделей со swap, нано-первыми).
- vLLM: GPU-установка требует compute capability 7.5+ (docs.vllm.ai/en/latest/getting_started/installation/gpu/) - Turing проходит. FLASH_ATTN не работает на 7.5 (FA2 нужен >=8.0), доступны TRITON_ATTN и FLEX_ATTENTION (docs.vllm.ai/en/stable/design/attention_backends/); выбирать явно `--attention-backend TRITON_ATTN`; FlashInfer в основном >=8.x. Модели, требующие FA3/FlashInfer (gpt-oss), на T4 не взлетают (discuss.vllm.ai, тред 1673, ответ бота, мейнтейнером не подтверждён).
- vLLM + GGUF: "highly experimental and under-optimized" (docs.vllm.ai/en/stable/features/quantization/gguf/), нужен out-of-tree vllm-gguf-plugin; наши модели - GGUF и MoE. Нет смысла.
- SGLang: FlashInfer по умолчанию "only supports sm75 and above" (docs.sglang.io install), при проблемах `--attention-backend triton --sampling-backend pytorch`; нужен CUDA 13 toolkit. Модели в safetensors/fp8, GGUF не основной путь. Нет смысла.
- Когда vLLM имел бы смысл: много одновременных запросов (десятки) к одной safetensors/AWQ-модели - у NOX такой нагрузки нет; решение: оставить llama.cpp + llama-swap. Бенчмарка vLLM vs llama.cpp на sm_75 не найдено [ПРОВЕРИТЬ] замером, если нагрузка вырастет.
- Не проверялось: ik_llama.cpp и др. форки.

## 7. STT-сервинг
GigaAM-v3 не llama.cpp: ONNX через onnx-asr (istupakov/gigaam-v3-onnx, MIT) на CPU/onnxruntime-gpu; GGUF-конверты (handy-computer/gigaam-v3-e2e-rnnt-gguf) требуют transcribe.cpp, не llama.cpp. whisper-large-v3-turbo остаётся на whisper.cpp для не-ru.
