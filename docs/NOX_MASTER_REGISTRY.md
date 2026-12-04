# NOX HELION — МАСТЕР-РЕЕСТР (загрузки / готовое / сделано ноксом)

Дата: 2026-12-04 · ветка `ops-activate` · документ-реестр: сервер не трогался, ничего не запускалось и не удалялось.

Источники: `deploy/model_map.json` (канон, 92 записи), `docs/NOX_DOWNLOAD_MAP.md` (снимок статусов 2026-12-04), `docs/NOX_COMPUTE_ARCHITECTURE.md` (размещение), `docs/NOX_EXEC_2_READY.md` (173 задачи + 58 ссылочных строк движков чата), `deploy/nox_integrator.py` и `deploy/canon_tasks/*` (self-код).

## СВОДКА

### Загрузки (модели)

| Показатель | Значение |
|---|---|
| Моделей в каноне (`model_map.json`) | **92** (замаплены все; рядом на сервере есть ещё немапнутые веса ~7.1 ГБ) |
| Суммарный вес всех весов (замер сервера) | **350.7 ГБ** |
| ЕСТЬ на месте (замер сервера, последний) | **~21** |
| ДОГРУЗИТЬ / не скачалось (замер сервера) | **~16** |
| ПРОПУСК: GPU-тир / тяжёлые, только по согласию (замер сервера) | **~41** |
| Загружено в RAM (замер сервера) | **2** |
| НЕ-НУЖНО | **gpt-oss-120b** (63 ГБ; владелец не использует, не качать) |

Разбор по записям карты (снимок репо 2026-12-04, статусы из `NOX_DOWNLOAD_MAP.md`; расходится с замером сервера, потому что карта считает роль ACTIVE «есть» без проверки записи):

| Класс | Записей | Известный вес, ГБ | Без замера (n/v) |
|---|---|---|---|
| ЕСТЬ | 7 | 0.0 | 7 |
| ЕСТЬ* | 31 | 1.2 | 30 |
| ДОГРУЗИТЬ | 45 | 83.2 | 0 |
| ПРОПУСК-тяжёлая-по-согласию | 8 | 134.8 | 0 |
| НЕ-НУЖНО | 1 | 63.0 | 0 |
| **Итого** | **92** | **282.2** | 37 |

`ЕСТЬ*` = роль ACTIVE по снимку, сама запись не проверена на диске. Догрузить по карте: **45** записей, **83.2 ГБ** (по измеренным; без замера: 0). Тяжёлые по согласию (не качать без решения владельца): **8** записей, **134.8 ГБ**.

### Готовое к интеграции

| Показатель | Значение |
|---|---|
| Всего задач (лист 2, `NOX_EXEC_2_READY.md`) | **173** |
| + ссылочные строки движков чата (из `NOX_EXEC_CHAT_DETAIL`, все TODO; 9 с NEEDS-DECISION) | **58** (карточки: лист 1 — 40 DES, лист 3 — 18 SRV) |
| Интегрировано (DONE) | **11** |
| В работе (RUNNING/PARTIAL) | **9** |
| Ждёт решения владельца | **26** |
| Нужно (TODO / бэкенд / сверка) | **127** |
| **Осталось (всё кроме DONE)** | **162** |

### Self-код нокса

Живого счёта в репо нет (`state/selfwork/*` живёт на сервере): **живой счёт даёт интегратор (`control_reports/integrator_selfcode.txt`)**. В репо известно только заданное ноксу: **11** ночных задач + посев **207** единиц (покрывают 951 id). Исходы по каждому: см. раздел 3.

### ЧТО НУЖНО (одним блоком)

1. Догрузить **45** моделей (~83.2 ГБ по измеренным) через hf-mirror.com в режиме `NOX_PLACEMENT=disk`; список в разделе 1 (статус ДОГРУЗИТЬ).
2. Решение владельца по тяжёлым GPU-тиру (**8** записей, 134.8 ГБ): качать на диск или оставить ПРОПУСК; без согласия не трогать.
3. Gated-доступ HF владельца: `skywork-vl-reward` (auto-лицензия), `prompt-guard` (ручное одобрение Meta).
4. Проверить на сервере записи со статусом ЕСТЬ* (роль ACTIVE, вес не проверен) и разобрать немапнутые веса ~7.1 ГБ (добавить в карту или отправить в `_to_delete/` по плану).
5. Готовое: закрыть **162** задач, из них решений владельца нужно **26** (лицензии AGPL/GPL, gated-веса и т.п.).
6. Self-код: снять живой счёт `integrator_selfcode.txt`, заполнить исходы NOX-* (раздел 3); промоут только прошедшего проверки и только с согласия.
7. Не нужно: `gpt-oss-120b`.

---

## 1. ЗАГРУЗКИ (модели) — ID `DL-001..DL-092`

Размещение по `NOX_COMPUTE_ARCHITECTURE.md`: диск `/workspace/nox` = мастер всех весов; CPU-службы (llama.cpp `-ngl 0`, mmap) на портах 8301-8309; RAM `/dev/shm` только горячее <=1 ГБ; GPU = тело :8104 + GPU-тир по согласию. Источник: hf-mirror.com, запасной huggingface.co. Размер: ГБ выбранных файлов, `n/v` = не измерен.

| ID | Модель | Роль | ГБ | Размещение | Источник | Статус | Замаплена |
|---|---|---|---|---|---|---|---|
| DL-001 | body | body | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `unsloth/Qwen3.6-35B-A3B-GGUF` | ЕСТЬ | да (model_map #1) |
| DL-002 | opus-35b | advisor | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `mradermacher/Huihui-Qwen3.6-35B-A3B-Claude-4.6-Opus-abliterated-i1-GGUF` | ЕСТЬ | да (model_map #2) |
| DL-003 | glm-47 | advisor | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `unsloth/GLM-4.7-Flash-GGUF` | ЕСТЬ | да (model_map #3) |
| DL-004 | coder-30b | code | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF` | ЕСТЬ | да (model_map #4) |
| DL-005 | qwen3-30b-a3b | advisor | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `unsloth/Qwen3-30B-A3B-Instruct-2507-GGUF` | ЕСТЬ | да (model_map #5) |
| DL-006 | qwq-32b | advisor | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `bartowski/Qwen_QwQ-32B-GGUF` | ЕСТЬ | да (model_map #6) |
| DL-007 | qwen3-32b | advisor | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `bartowski/Qwen_Qwen3-32B-GGUF` | ЕСТЬ* | да (model_map #7) |
| DL-008 | gpt-oss-20b | advisor | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `ggml-org/gpt-oss-20b-GGUF` | ЕСТЬ* | да (model_map #8) |
| DL-009 | gemma3-12b | advisor | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `unsloth/gemma-3-12b-it-GGUF` | ЕСТЬ* | да (model_map #9) |
| DL-010 | mistral-small-24b | advisor | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `unsloth/Mistral-Small-3.2-24B-Instruct-2506-GGUF` | ЕСТЬ* | да (model_map #10) |
| DL-011 | ctx-14b-1m | advisor | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `bartowski/Qwen2.5-14B-Instruct-1M-GGUF` | ЕСТЬ* | да (model_map #11) |
| DL-012 | ctx-7b-1m | advisor | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `bartowski/Qwen2.5-7B-Instruct-1M-GGUF` | ЕСТЬ* | да (model_map #12) |
| DL-013 | gen_fuser | fuser | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `llm-blender/gen_fuser_3b` | ЕСТЬ | да (model_map #13) |
| DL-014 | pairrm | pairrank | 1.74 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `llm-blender/PairRM` | ДОГРУЗИТЬ | да (model_map #14) |
| DL-015 | skywork-reward | reward | 15.01 | GPU-тир по согласию (веса на диск) | hf-mirror.com -> HF `Skywork/Skywork-Reward-V2-Llama-3.1-8B` | ПРОПУСК-тяжёлая-по-согласию | да (model_map #15) |
| DL-016 | skywork-reward-small | reward | 3.44 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Skywork/Skywork-Reward-V2-Qwen3-1.7B` | ДОГРУЗИТЬ | да (model_map #16) |
| DL-017 | bge-m3 | embed | 2.27 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `BAAI/bge-m3` | ДОГРУЗИТЬ | да (model_map #17) |
| DL-018 | bge-reranker | reranker | 2.27 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `BAAI/bge-reranker-v2-m3` | ДОГРУЗИТЬ | да (model_map #18) |
| DL-019 | qwen3-reranker-0.6b | reranker | 1.19 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen3-Reranker-0.6B` | ДОГРУЗИТЬ | да (model_map #19) |
| DL-020 | qwen3-embed-0.6b | embed | 1.19 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen3-Embedding-0.6B` | ДОГРУЗИТЬ | да (model_map #20) |
| DL-021 | gte-multilingual | embed | 0.60 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Alibaba-NLP/gte-multilingual-base` | ДОГРУЗИТЬ | да (model_map #21) |
| DL-022 | mdeberta-xnli | nli | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` | ЕСТЬ* | да (model_map #22) |
| DL-023 | deberta-zeroshot | classifier | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `MoritzLaurer/deberta-v3-base-zeroshot-v2.0` | ЕСТЬ* | да (model_map #23) |
| DL-024 | minicheck | factcheck | 3.13 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `lytang/MiniCheck-Flan-T5-Large` | ДОГРУЗИТЬ | да (model_map #24) |
| DL-025 | bespoke-minicheck-7b | factcheck | 15.48 | GPU-тир по согласию (веса на диск) | hf-mirror.com -> HF `bespokelabs/Bespoke-MiniCheck-7B` | ПРОПУСК-тяжёлая-по-согласию | да (model_map #25) |
| DL-026 | lynx-8b | factcheck | 16.06 | GPU-тир по согласию (веса на диск) | hf-mirror.com -> HF `PatronusAI/Llama-3-Patronus-Lynx-8B-Instruct` | ПРОПУСК-тяжёлая-по-согласию | да (model_map #26) |
| DL-027 | math-1.5b | math | 0.99 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF` | ДОГРУЗИТЬ | да (model_map #27) |
| DL-028 | math-7b | math | 4.68 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `bartowski/Qwen2.5-Math-7B-Instruct-GGUF` | ДОГРУЗИТЬ | да (model_map #28) |
| DL-029 | coder-1.5b | code | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF` | ЕСТЬ* | да (model_map #29) |
| DL-030 | nemotron-code-7b | code | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `bartowski/nvidia_OpenCodeReasoning-Nemotron-7B-GGUF` | ЕСТЬ* | да (model_map #30) |
| DL-031 | shieldgemma-2b | guard | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `QuantFactory/shieldgemma-2b-GGUF` | ЕСТЬ* | да (model_map #31) |
| DL-032 | llama-guard-3-1b | guard | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `QuantFactory/Llama-Guard-3-1B-GGUF` | ЕСТЬ* | да (model_map #32) |
| DL-033 | prompt-guard | jailbreak | 1.10 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `meta-llama/Llama-Prompt-Guard-2-86M` | ДОГРУЗИТЬ | да (model_map #33) |
| DL-034 | gliner | ner | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `urchade/gliner_multi_pii-v1` | ЕСТЬ* | да (model_map #34) |
| DL-035 | cedr-emotion | emotion | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `fyaronskiy/ruRoberta-large-ru-go-emotions` | ЕСТЬ* | да (model_map #35) |
| DL-036 | rubert-tiny2 | classifier | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `cointegrated/rubert-tiny2` | ЕСТЬ* | да (model_map #36) |
| DL-037 | qwen-vl-7b | vision | 4.68 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `ggml-org/Qwen2.5-VL-7B-Instruct-GGUF` | ДОГРУЗИТЬ | да (model_map #37) |
| DL-038 | skywork-vl-reward | vision_reward | 16.58 | GPU-тир по согласию (веса на диск) | hf-mirror.com -> HF `Skywork/Skywork-VL-Reward-7B` | ПРОПУСК-тяжёлая-по-согласию | да (model_map #38) |
| DL-039 | mt-ru-es | translation | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Helsinki-NLP/opus-mt-ru-es` | ЕСТЬ* | да (model_map #39) |
| DL-040 | mt-es-ru | translation | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Helsinki-NLP/opus-mt-es-ru` | ЕСТЬ* | да (model_map #40) |
| DL-041 | mt-ru-en | translation | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Helsinki-NLP/opus-mt-ru-en` | ЕСТЬ* | да (model_map #41) |
| DL-042 | mt-en-ru | translation | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Helsinki-NLP/opus-mt-en-ru` | ЕСТЬ* | да (model_map #42) |
| DL-043 | nllb-600m | translation | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `facebook/nllb-200-distilled-600M` | ЕСТЬ* | да (model_map #43) |
| DL-044 | draft-0.5b | draft | 0.40 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `bartowski/Qwen2.5-0.5B-Instruct-GGUF` | ДОГРУЗИТЬ | да (model_map #44) |
| DL-045 | whisper-small | stt | 0.49 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `ggerganov/whisper.cpp` | ДОГРУЗИТЬ | да (model_map #45) |
| DL-046 | silero-vad | vad | 0.00 | диск + CPU-служба mmap (:8309) | hf-mirror.com -> HF `onnx-community/silero-vad` | ДОГРУЗИТЬ | да (model_map #46) |
| DL-047 | kokoro-tts | tts | 0.45 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `onnx-community/Kokoro-82M-v1.0-ONNX` | ДОГРУЗИТЬ | да (model_map #47) |
| DL-048 | nemotron-nano-4b | advisor | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `bartowski/nvidia_Nemotron-3-Nano-4B-GGUF` | ЕСТЬ* | да (model_map #48) |
| DL-049 | tlite-2.1 | advisor | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `t-tech/T-lite-it-2.1-GGUF` | ЕСТЬ* | да (model_map #49) |
| DL-050 | stewards-9b | advisor | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `unsloth/Qwen3.5-9B-GGUF` | ЕСТЬ* | да (model_map #50) |
| DL-051 | nemotron-cascade-8b | advisor | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `mradermacher/Nemotron-Cascade-8B-Thinking-GGUF` | ЕСТЬ* | да (model_map #51) |
| DL-052 | qwen3guard-0.6b | guard | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen3Guard-Gen-0.6B` | ЕСТЬ* | да (model_map #52) |
| DL-053 | math-prm | prm | 15.26 | GPU-тир по согласию (веса на диск) | hf-mirror.com -> HF `Qwen/Qwen2.5-Math-PRM-7B` | ПРОПУСК-тяжёлая-по-согласию | да (model_map #53) |
| DL-054 | qwen3-embed-4b | embed | 2.50 | диск + CPU-служба mmap (:8301) | hf-mirror.com -> HF `Qwen/Qwen3-Embedding-4B-GGUF` | ДОГРУЗИТЬ | да (model_map #54) |
| DL-055 | qwen3-reranker-4b | reranker | 2.50 | диск + CPU-служба mmap (:8302) | hf-mirror.com -> HF `mradermacher/Qwen3-Reranker-4B-GGUF` | ДОГРУЗИТЬ | да (model_map #55) |
| DL-056 | qwen3-vl-8b | vision | 5.03 | диск + CPU-служба mmap (:8308) | hf-mirror.com -> HF `Qwen/Qwen3-VL-8B-Instruct-GGUF` | ДОГРУЗИТЬ | да (model_map #56) |
| DL-057 | qwen3-vl-8b-mmproj | mmproj | 0.75 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen3-VL-8B-Instruct-GGUF` | ДОГРУЗИТЬ | да (model_map #57) |
| DL-058 | whisper-large-v3-turbo | stt | 0.57 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `ggerganov/whisper.cpp` | ДОГРУЗИТЬ | да (model_map #58) |
| DL-059 | gigaam-v3 | stt | 1.12 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `istupakov/gigaam-v3-onnx` | ДОГРУЗИТЬ | да (model_map #59) |
| DL-060 | devstral-small-2-24b | code | n/v | GPU/swap (диск = мастер) | hf-mirror.com -> HF `unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF` | ЕСТЬ* | да (model_map #60) |
| DL-061 | qwen3-4b-thinking-2507 | math | 2.50 | диск + CPU-служба mmap (:8303) | hf-mirror.com -> HF `unsloth/Qwen3-4B-Thinking-2507-GGUF` | ДОГРУЗИТЬ | да (model_map #61) |
| DL-062 | arch-router-1.5b | router | 0.99 | диск + CPU-служба mmap (:8304) | hf-mirror.com -> HF `katanemo/Arch-Router-1.5B.gguf` | ДОГРУЗИТЬ | да (model_map #62) |
| DL-063 | hy-mt1.5-7b | translation | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `tencent/HY-MT1.5-7B-GGUF` | ЕСТЬ* | да (model_map #63) |
| DL-064 | qwen3guard-4b | guard | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen3Guard-Gen-4B` | ЕСТЬ* | да (model_map #64) |
| DL-065 | qwen3-tts-1.7b | tts | 4.52 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` | ДОГРУЗИТЬ | да (model_map #65) |
| DL-066 | body-mtp | body_mtp | 22.66 | GPU/swap (диск = мастер) | hf-mirror.com -> HF `unsloth/Qwen3.6-35B-A3B-MTP-GGUF` | ПРОПУСК-тяжёлая-по-согласию | да (model_map #66) |
| DL-067 | draft-qwen3-0.6b | draft | 0.64 | диск + CPU-служба mmap (файл-черновик для -md у GPU-swap (резидентной службы нет)) | hf-mirror.com -> HF `unsloth/Qwen3-0.6B-GGUF` | ДОГРУЗИТЬ | да (model_map #67) |
| DL-068 | query-expander-1.7b | query_expand | 1.28 | диск + CPU-служба mmap (:8305) | hf-mirror.com -> HF `tobil/qmd-query-expansion-1.7B-gguf` | ДОГРУЗИТЬ | да (model_map #68) |
| DL-069 | paddleocr-vl-1.6 | ocr | 1.92 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `PaddlePaddle/PaddleOCR-VL-1.6` | ДОГРУЗИТЬ | да (model_map #69) |
| DL-070 | qwen3-asr-0.6b | stt | 1.88 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen3-ASR-0.6B` | ДОГРУЗИТЬ | да (model_map #70) |
| DL-071 | qwen3-asr-1.7b-gguf | stt | 2.52 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `ggml-org/Qwen3-ASR-1.7B-GGUF` | ДОГРУЗИТЬ | да (model_map #71) |
| DL-072 | coderankembed-gguf | code_embed | 0.15 | диск + CPU-служба mmap (:8307) | hf-mirror.com -> HF `brandtcormorant/CodeRankEmbed-Q8_0-GGUF` | ДОГРУЗИТЬ | да (model_map #72) |
| DL-073 | sam2.1-hiera-tiny | segment | 0.16 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `facebook/sam2.1-hiera-tiny` | ДОГРУЗИТЬ | да (model_map #73) |
| DL-074 | qwen3-tts-0.6b | tts | 2.49 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice` | ДОГРУЗИТЬ | да (model_map #74) |
| DL-075 | qwen25-coder-7b | code | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Qwen/Qwen2.5-Coder-7B-Instruct-GGUF` | ЕСТЬ* | да (model_map #75) |
| DL-076 | ui-tars-1.5-7b | gui | 4.68 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `mradermacher/UI-TARS-1.5-7B-GGUF` | ДОГРУЗИТЬ | да (model_map #76) |
| DL-077 | ui-tars-1.5-7b-mmproj | mmproj | 0.86 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `mradermacher/UI-TARS-1.5-7B-GGUF` | ДОГРУЗИТЬ | да (model_map #77) |
| DL-078 | mt5-xlsum | summarizer | 2.33 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `csebuetnlp/mT5_multilingual_XLSum` | ДОГРУЗИТЬ | да (model_map #78) |
| DL-079 | faster-whisper-small | stt | 0.49 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `Systran/faster-whisper-small` | ДОГРУЗИТЬ | да (model_map #79) |
| DL-080 | dinov2-small | visfeat | 0.09 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `facebook/dinov2-small` | ДОГРУЗИТЬ | да (model_map #80) |
| DL-081 | sweep-next-edit-1.5b | nextedit | 1.54 | диск + CPU-служба mmap (:8306) | hf-mirror.com -> HF `sweepai/sweep-next-edit-1.5B` | ДОГРУЗИТЬ | да (model_map #81) |
| DL-082 | mdeberta-mnli-xnli | nli | n/v | диск + CPU/RAM по вызову | hf-mirror.com -> HF `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` | ЕСТЬ* | да (model_map #82) |
| DL-083 | gliner25-multi | ner | 1.20 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `fastino/gliner2.5-multi-v1` | ЕСТЬ* | да (model_map #83) |
| DL-084 | llmlingua2-mbert | prompt_compress | 0.80 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `microsoft/llmlingua-2-bert-base-multilingual-cased-meetingbank` | ДОГРУЗИТЬ | да (model_map #84) |
| DL-085 | siglip2-base | visfeat | 1.60 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `google/siglip2-base-patch16-224` | ДОГРУЗИТЬ | да (model_map #85) |
| DL-086 | tabicl-v2-clf | tabular | 0.12 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `jingang/TabICL` | ДОГРУЗИТЬ | да (model_map #86) |
| DL-087 | compassverifier-3b | critic | 6.80 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `opencompass/CompassVerifier-3B` | ДОГРУЗИТЬ | да (model_map #87) |
| DL-088 | flux2-klein-4b | image_gen | 23.70 | GPU-тир по согласию (веса на диск) | hf-mirror.com -> HF `black-forest-labs/FLUX.2-klein-4B` | ПРОПУСК-тяжёлая-по-согласию | да (model_map #88) |
| DL-089 | chatterbox-mtl | tts | 3.40 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `ResembleAI/chatterbox` | ДОГРУЗИТЬ | да (model_map #89) |
| DL-090 | protectai-rejection | factcheck | 0.35 | диск + CPU/RAM по вызову | hf-mirror.com -> HF `protectai/distilroberta-base-rejection-v1` | ДОГРУЗИТЬ | да (model_map #90) |
| DL-091 | ace-step-1.5 | audio_gen | 10.10 | GPU-тир по согласию (веса на диск) | hf-mirror.com -> HF `ACE-Step/Ace-Step1.5` | ПРОПУСК-тяжёлая-по-согласию | да (model_map #91) |
| DL-092 | gpt-oss-120b | advisor | 63.00 | GPU/swap (диск = мастер) | hf-mirror.com -> HF `ggml-org/gpt-oss-120b-GGUF` | НЕ-НУЖНО | да (model_map #92) |

**Итог раздела 1:** всего 92 записей; измеренный вес 282.2 ГБ (общий замер сервера 350.7 ГБ); догрузить 45 записей, 83.2 ГБ; пропуск тяжёлых по согласию 8, 134.8 ГБ; не нужно 1 (gpt-oss-120b, 63 ГБ).

---

## 2. ГОТОВОЕ (к интеграции) — ID из `NOX_EXEC_2_READY.md`

Статус: ИНТЕГРИРОВАНО = DONE; В РАБОТЕ = RUNNING/PARTIAL; ЖДЁТ РЕШЕНИЯ = NEEDS-DECISION/PARKED; НУЖНО = TODO, NEEDS-BACKEND, NEEDS-SERVER-VERIFY. Колонка «Основа» = готовый движок/компонент, закреплённый в задаче (если задан).

| ID | Тир | Что / зачем | Основа (готовое) | Исходный статус | Статус реестра |
|---|---|---|---|---|---|
| SRV-OPS-005 | P0 | `slot30` (A12): read-only снимок для раздела C | готовый `nox_live_verify.sh`; метрики через Prometheus node_exporter + DCGM (OPS-037) | RUNNING | В РАБОТЕ |
| SRV-OPS-001 | P0 | Поллер `deploy/nox_control_poll.py` + receipt `nox_control_receipt.py`: git pull каждые 30 с, исполнение… | текущий поллер `nox_control_poll.py` (git); альтернативы: systemd path/timer, Argo-подобный GitOps (не нужны) | DONE | ИНТЕГРИРОВАНО |
| SRV-OPS-002 | P0 | Мастер-скрипт `deploy/nox_full_enable.sh` (flock, бэкап `nox_env.json`/`web_branch`, `ROLLBACK.txt`,… | готовое в репозитории: `slot13` (A6, старый пин 8ddea9c), `slot25`, `slot28` | DONE (код) | ИНТЕГРИРОВАНО |
| SRV-OPS-044 | P0 | Закрытый удалённый доступ к 24/7 серверу | Tailscale (tailscale serve, не funnel) или WireGuard / Headscale + WebAuthn | TODO | НУЖНО |
| SRV-OPS-019 | P0 | Trace Everything: Langfuse + OpenTelemetry GenAI | Langfuse (self-host) + OpenTelemetry GenAI semantic conventions | TODO | НУЖНО |
| SRV-DISK-001 | P0 | Полная чистка: карантин 123 ГБ unmapped с sha+манифестом, затем реальное освобождение `_to_delete` (одобрено владельцем) | `ncdu`/`dust` для аудита + готовые `disk_cleanup.sh/.py` (манифест sha до удаления) | RUNNING | В РАБОТЕ |
| SRV-DISK-003 | P0 | Семантика Tier B: rename в `_to_delete` на той же ФС (место не освобождается) | готовое в репозитории: второй шаг slot31; ранее `A8b -> slot16` (superseded) | NEEDS-SERVER-VERIFY | НУЖНО (бэкенд/сверка на сервере) |
| SRV-DISK-002 | P0 | Защита hot-набора: тело `:8104`, ACTIVE-роли, всё открытое процессами (`/proc/*/fd`, `maps`), моложе 15 мин | готовое в репозитории: `deploy/disk_cleanup.py` | DONE (код) | ИНТЕГРИРОВАНО |
| SRV-MODEL-001 | P0 | Загрузка моделей в RAM (`/dev/shm/nox`) с hf-mirror (основной) -> huggingface.co (запасной); ModelScope выключен | `huggingface_hub` + `hf_transfer`, зеркало hf-mirror (готовый `load_all_models.py`) | NEEDS-SERVER-VERIFY (по последнему снимку 10 ролей ACTIVE, ~ | НУЖНО (бэкенд/сверка на сервере) |
| SRV-MODEL-004 | P0 | RAM-бюджет по cgroup (`deploy/ram_budget.py`), сторож тела каждые 5 с | cgroup v2 `memory.max`/`memory.current` (готовый `ram_budget.py`) | DONE (код); живой факт в VERIFY | ИНТЕГРИРОВАНО |
| SRV-MODEL-003 | P0 | Независимые эталоны sha в `deploy/model_pins.json` (сейчас пусто) для моделей активных ролей | sha256 с huggingface.co (не со скачанного зеркалом) + `deploy/model_pins.json` | NEEDS-DECISION (D2) | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-MODEL-002 | P0 | Перезагрузка на версии с независимой сверкой sha | `huggingface_hub` snapshot_download + sha256 с независимой страницы модели | PARKED | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-MODEL-017 | P0 | Эмбеддинги и реранкер для памяти | Qwen3-Embedding-0.6B/4B, bge-m3, Qwen3-Reranker CPU | TODO | НУЖНО |
| SRV-MODEL-016 | P0 | Лицензионный аудит моделей и китов | `pip-licenses`, `license-checker`, ручная таблица для весов | TODO | НУЖНО |
| SRV-LIFE-027 | P0 | Управление данными «я»: шифрование, экспорт, удаление | LUKS/age-шифрование бэкапов, Postgres RLS, манифест удаления | TODO | НУЖНО |
| SRV-LIFE-026 | P0 | Оценка «живости» и безопасности: eval-сьют | promptfoo / DeepEval / Inspect, Langfuse-датасеты | TODO | НУЖНО |
| SRV-LIFE-002 | P0 | Долговременная память: Mem0 + pgvector | Mem0 (OSS) + Postgres/pgvector, эмбеддинги MODEL-017; Letta как альтернатива | TODO | НУЖНО |
| SRV-MERGE-001 | P0 | Создать интеграционную ветку `web-live-merge` от `origin/web-live-redesign` (не от `web-live`, его не трогаем) | git (`switch -c`, `merge --no-ff`) | TODO | НУЖНО |
| SRV-MERGE-002 | P0 | Влить `web-live-wow-assets` | готовое в репозитории: `git merge --no-ff origin/web-live-wow-assets` | TODO | НУЖНО |
| SRV-MERGE-003 | P0 | Влить `web-live-sections` | готовое в репозитории: `git merge --no-ff origin/web-live-sections` | TODO | НУЖНО |
| SRV-MERGE-004 | P0 | Пересчитать ревизии service worker | Workbox (`workbox-build injectManifest`) вместо ручной правки `sw.js`; готовый `tools/update-sw-revisions.py` | TODO | НУЖНО |
| SRV-MERGE-005 | P0 | Прогон проверок на объединённой ветке | Playwright + axe-core + Lighthouse CI | TODO | НУЖНО |
| DES-SEC-048 | P0 | Слить ветку web-live-sections в web-live-redesign | — | TODO | НУЖНО |
| DES-PERF-002 | P0 | Бюджет после слияния wow/sections | — | TODO | НУЖНО |
| DES-CANON-002 | P0 | Принцип «работаем с готовым» | — | PARTIAL | В РАБОТЕ |
| DES-CANON-003 | P0 | Эталон V29.3: доступ к исходнику | — | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-CANON-004 | P0 | «5 миров»: исходный документ | — | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-CANON-016 | P0 | Доступ к Drive-оригиналам для дизайна | — | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-QA-001 | P0 | Firefox: unit + e2e + a11y | — | TODO | НУЖНО |
| DES-QA-002 | P0 | WebKit / iOS Safari | — | TODO | НУЖНО |
| DES-QA-003 | P0 | Real-brain smoke (--real) на :8081 | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-QA-004 | P0 | Заменить синтетические фикстуры записями реального мозга | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-QA-007 | P0 | Ворота переключения web-live: пин SHA и одобрение | — | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-OPS-003 | P1 | `slot25`: «полное включение» (чистка, playwright, full_enable с пином 6387bd7) | готовое в репозитории: `control/slot25.cmd` | RUNNING | В РАБОТЕ |
| SRV-OPS-004 | P1 | `slot28` (A10): повтор full_enable на редизайне | готовое в репозитории: `control/slot28.cmd`; пин в строке 11 | RUNNING | В РАБОТЕ |
| SRV-OPS-006 | P1 | `slot21` (status.html), `slot22` (tasks.html канбан) | Uptime Kuma как эталон страницы статуса (OPS-028) | DONE | ИНТЕГРИРОВАНО |
| SRV-OPS-007 | P1 | D6: публичность `/status.html`, `/tasks.html` (адаптер на `0.0.0.0:8080`; логи, пути, роли) | готовое в репозитории: ограничить доступ либо оставить | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-OPS-008 | P1 | `slot23`: деплой `/new/`; делает `rm -rf "$WD/new"`, самотест с `NOX_STREAM=0` (D7) | готовое в репозитории: `control/slot23.cmd` | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-OPS-009 | P1 | `slot24`: редеплой `/new/` на tip `web-live-redesign` (клонирует tip ветки, без пина) | готовое в репозитории: `control/slot24.cmd` | DONE (но показывает R4, а не 6387bd7) | ИНТЕГРИРОВАНО |
| SRV-OPS-010 | P1 | `slot27`/`slot14`: загрузчик (старый и с cgroup-бюджетом) | готовое в репозитории: `control/slot14.cmd`, `slot27.cmd` | DONE (отработали раньше); перезапуск = SRV-MODEL-006 | ИНТЕГРИРОВАНО |
| SRV-OPS-016 | P1 | Решение D9: поэтапное включение флагов с A/B вместо одного прогона | готовое в репозитории: порядок слотов | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-OPS-021 | P1 | Живой Kanban задач (Planka/Plane + синхронизация) | Planka или Plane (self-host, REST), синхронизатор | TODO | НУЖНО |
| SRV-OPS-026 | P1 | Пуши и PWA: Web Push, ntfy, Telegram | pywebpush + Workbox (клиент), ntfy self-host | TODO | НУЖНО |
| SRV-OPS-030 | P1 | Sandbox-исполнение для кода и selfwork | gVisor (`runsc`) / Firecracker, либо E2B self-host; Docker rootless как минимум | TODO | НУЖНО |
| SRV-OPS-032 | P1 | MCP-хаб: реестр коннекторов с правами | MCP SDK, реестр modelcontextprotocol/servers, Composio как опция | TODO | НУЖНО |
| SRV-DISK-004 | P1 | План чистки (dry-run) | готовое в репозитории: `slot15` (A8) `--plan` | DONE | ИНТЕГРИРОВАНО |
| SRV-DISK-006 | P1 | Регистр диска / кэш HF: `disk_registry.py`, `hf_cache_prune.py`, `disk_audit.sh` | готовое в репозитории: вызывать только через `disk_cleanup.sh` | DONE (код) | ИНТЕГРИРОВАНО |
| SRV-DISK-007 | P1 | Квоты и жизненный цикл артефактов студий | правила в `disk_registry.py`, ffmpeg-перекодирование | TODO | НУЖНО |
| SRV-MODEL-005 | P1 | Карантин битой модели внутри tmpfs (`/dev/shm/nox/_to_delete`), не на диск | готовое в репозитории: `load_all_models.py quarantine()` | DONE (код) | ИНТЕГРИРОВАНО |
| SRV-MODEL-006 | P1 | Остаток загрузки по карте: 92 записи, 53 MISSING, 45 в авто-прогоне (~83.2 ГБ) | `huggingface_hub`/`hf_transfer`, карта `model_map.json` (готово) | RUNNING | В РАБОТЕ |
| SRV-MODEL-009 | P1 | CPU-рантаймы: Qwen3-Reranker (`llama-server --reranking`), Qwen3-VL на CPU, порты 8301-8309 | llama.cpp `llama-server --reranking`, ONNX Runtime, faster-whisper, sherpa-onnx | NEEDS-SERVER-VERIFY (C15) | НУЖНО (бэкенд/сверка на сервере) |
| SRV-MODEL-010 | P1 | Не-LFS файлы (json/токенайзеры) без проверки целостности | готовое в репозитории: принять как остаточный риск | NEEDS-DECISION (C14) | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-MODEL-014 | P1 | Локальные open-модели: vLLM + LiteLLM, роутинг локально/облако | vLLM (+ llama.cpp для CPU), LiteLLM proxy, Qwen3.x/DeepSeek/Llama | TODO | НУЖНО |
| SRV-MODEL-015 | P1 | Набор моделей мультимодальности и голоса (пины и sha) | HF-зеркало + `deploy/model_pins.json` | TODO | НУЖНО |
| SRV-LIFE-003 | P1 | Эпизодическая и темпоральная память: граф Graphiti | Graphiti (Zep) + FalkorDB/Neo4j | TODO | НУЖНО |
| SRV-MERGE-006 | P1 | Убрать дубль маршрутов `scene`/`settings` (одна страница на два маршрута) и обновить `atlas` | готовое в репозитории: правка `src/routes.js` | TODO | НУЖНО |
| SRV-MERGE-007 | P1 | Новый пин и деплой на `/new/`: новый слот (например `slot32`) по образцу `slot24` с клонированием… | готовое в репозитории: основная сессия создаёт слот | TODO | НУЖНО |
| SRV-MERGE-008 | P1 | Переключение живого веба на объединённую сборку | готовое в репозитории: `slot28`/A10 с новым пином, только после PASS смока (staging + live) | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-MERGE-009 | P1 | Сверить `NOX_WOW_REFERENCES.md` (есть в ops-activate) и канон Диска (I38, I48, I49, WEB 18/27/29) с итогом | готовое в репозитории: ручная сверка | TODO | НУЖНО |
| SRV-MERGE-010 | P1 | Токены темы: Style Dictionary из ТЗ V29.3 | Style Dictionary / Tokens Studio, Open Props | TODO | НУЖНО |
| SRV-CASCADE-004 | P1 | KV/prompt-кэш (`cache_prompt`, `--cache-reuse`, `--slot-save-path` через llama-swap) | llama.cpp `--cache-reuse`/`--slot-save-path` через llama-swap; альтернатива vLLM prefix caching / SGLang RadixAttention | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-CASCADE-010 | P1 | Роли без резидентной службы (stt/tts/ocr/segment/visfeat/summarizer/pairrank/jailbreak/factcheck) остаются… | llama.cpp `llama-server --reranking`, ONNX Runtime, sherpa-onnx (CPU-роли) | TODO | НУЖНО |
| SRV-CASCADE-011 | P1 | Спекулятивное декодирование и prefix-cache (скорость как ощущение) | llama.cpp `--model-draft` / vLLM speculative / SGLang RadixAttention | TODO | НУЖНО |
| SRV-CASCADE-019 | P1 | Поток агент↔UI по стандарту AG-UI | AG-UI (github.com/ag-ui-protocol/ag-ui, клиенты CopilotKit/LangGraph); тонкий адаптер | TODO | НУЖНО |
| SRV-BACKEND-012 | P1 | OpenAPI и контрактные тесты для всех `/v7/*` | FastAPI/OpenAPI, schemathesis | TODO | НУЖНО |
| SRV-BACKEND-014 | P1 | Passkey/WebAuthn как «рука владельца» для необратимого (step-up) | SimpleWebAuthn (JS) / py_webauthn | TODO | НУЖНО |
| SRV-FEAT-001 | P1 | P0-фичи в staging (66 позиций каталога; `wired=18`): rerank (`deploy/features/rerank_svc.py`), voice… | готовое в репозитории: `deploy/integrate_features_P0.sh` (staging); в full_enable s6 | DONE (код) | ИНТЕГРИРОВАНО |
| SRV-FEAT-004 | P1 | Качество: реранк (FlashRank/Qwen3-Reranker CPU) + гибрид BM25+вектор + verifier (MiniCheck/NLI) + json-repair… | готовое в репозитории: `rerank_svc.py`, `mx_compassverifier_critic.py`, `NOX_ENABLE_CRITIC` | TODO | НУЖНО |
| SRV-FEAT-005 | P1 | Голос на CPU: STT GigaAM (ru), faster-whisper (en/es); TTS Piper/Kokoro; VAD Silero; запасной sherpa-onnx | готовое в репозитории: `voice_svc.py`, `cpu_serve/turn_detect.py` | TODO | НУЖНО |
| SRV-FEAT-010 | P1 | Голос full-duplex: перебивание, паузы, без кнопки | LiveKit Agents или Pipecat + Silero VAD + faster-whisper/GigaAM + Kokoro; Moshi как опциональный эксперимент | TODO | НУЖНО |
| SRV-FEAT-011 | P1 | Провайдеры TTS и фирменный голос NOX | Kokoro/F5-TTS, интерфейс `TTSProvider` | TODO | НУЖНО |
| SRV-FEAT-033 | P1 | Google Workspace как источник правды (ТЗ, концепция) | Google Drive/Docs MCP, Workspace API | TODO | НУЖНО |
| DES-PERF-003 | P1 | Измерение на реальном GPU и мобильном | — | TODO | НУЖНО |
| DES-PERF-006 | P1 | Ленивая загрузка и precache service worker | — | PARTIAL | В РАБОТЕ |
| DES-PERF-007 | P1 | Перф- и тестовые ворота в CI | — | TODO | НУЖНО |
| DES-PERF-009 | P1 | Скорость как ощущение: стриминг, оптимистичный UI, prefetch | — | TODO | НУЖНО |
| DES-PERF-005 | P1 | Большая история и виртуализация | — | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-CANON-013 | P1 | Вендор: закреплённые версии, лицензии, SHA, офлайн | — | PARTIAL | В РАБОТЕ |
| DES-CANON-018 | P1 | Аудит лицензий готовых китов | — | TODO | НУЖНО |
| DES-CANON-022 | P1 | Каталог готовых блоков: 21st.dev и shadcn directory | — | TODO | НУЖНО |
| DES-QA-005 | P1 | Визуальная регрессия: скриншоты миров/схем/шаблонов | — | TODO | НУЖНО |
| DES-QA-006 | P1 | e2e для секций (заметки, доска мира, новости, кинотеатр) | — | TODO | НУЖНО |
| DES-QA-008 | P1 | XSS/CSP и безопасность богатых ответов | — | PARTIAL | В РАБОТЕ |
| DES-QA-009 | P1 | Матрица Playwright 390/768/1200/1920 на ключевых страницах | — | TODO | НУЖНО |
| SRV-OPS-027 | P2 | Miro MCP: доска миров и задач | официальный Miro MCP server (public beta, фев. 2026) | TODO | НУЖНО |
| SRV-OPS-028 | P2 | Uptime Kuma: статус и SLO | Uptime Kuma (self-host) | TODO | НУЖНО |
| SRV-OPS-031 | P2 | n8n «нервы» и рецепты | n8n (self-host) / Activepieces, Temporal как опция | TODO | НУЖНО |
| SRV-OPS-033 | P2 | Каналы Telegram/Slack/Email и непрерывность сессии | Telegram Bot API, Slack Bolt, IMAP/SMTP, Matrix-мост как опция | TODO | НУЖНО |
| SRV-OPS-035 | P2 | GitHub: PR-бот и статус-бейджи | GitHub MCP server / `gh api` (REST) | TODO | НУЖНО |
| SRV-OPS-036 | P2 | Vercel: только превью-ссылки | Vercel MCP / CLI `vercel deploy` (preview) | TODO | НУЖНО |
| SRV-OPS-037 | P2 | Метрики реального времени: Prometheus/DCGM | Prometheus + node_exporter + DCGM exporter, парсер лога обучения | TODO | НУЖНО |
| SRV-OPS-038 | P2 | Веб-консоль сервера (xterm.js + Monaco): бэкенд | ttyd/pty по WebSocket + xterm.js, Monaco | TODO | НУЖНО |
| SRV-OPS-039 | P2 | CI-гейты качества UI: a11y, вьюпорты, reduced-motion | Playwright + @axe-core/playwright, Lighthouse CI | TODO | НУЖНО |
| SRV-OPS-040 | P2 | Шина событий MQTT | Mosquitto (MQTT) + мост в Мостик | TODO | НУЖНО |
| SRV-LIFE-030 | P2 | Память как git-репозиторий (blame/revert/ветки) | Letta Context Repositories / MemFS; Mem0/Graphiti остаются индексом | TODO | НУЖНО |
| SRV-LIFE-037 | P2 | Тест Бейслайна (baseline drift) | LIFE-026 + ночной cron | TODO | НУЖНО |
| SRV-BACKEND-010 | P2 | `GET /api/pc-metrics` (уже есть) -> подключить в «CPU/GPU/VRAM» на фронте (uPlot) | uPlot (графики) + готовый `/api/pc-metrics` | TODO (фронт; эндпоинт есть) | НУЖНО |
| SRV-FEAT-018 | P2 | Артефакты-приложения в чате: песочница и галерея | Sandpack/iframe sandbox + OPS-030, `nox-gallery` | TODO | НУЖНО |
| SRV-FEAT-021 | P2 | Video Studio на Remotion | Remotion (или Revideo), FFmpeg, Whisper | TODO | НУЖНО |
| SRV-FEAT-022 | P2 | Генерация видео и обложек: GPU-очередь | Wan 2.x / LTX-Video / HunyuanVideo, Real-ESRGAN, FLUX; API внешних как опция | TODO | НУЖНО |
| SRV-FEAT-023 | P2 | Image Studio: ComfyUI с пресетами | ComfyUI + FLUX/SDXL, Real-ESRGAN, rembg | TODO | НУЖНО |
| SRV-FEAT-026 | P2 | Doc Studio: офис-инструменты | python-docx, openpyxl, python-pptx, LibreOffice headless, pdf-lib | TODO | НУЖНО |
| SRV-FEAT-028 | P2 | Код-студия: code-server и деплой в превью | code-server, Claude Code/Agent SDK, Vercel preview (OPS-036) | TODO | НУЖНО |
| SRV-FEAT-029 | P2 | Data/Dashboard-студия | Evidence / Metabase / Observable Framework | TODO | НУЖНО |
| SRV-FEAT-031 | P2 | Figma Dev Mode MCP -> токены дизайн-системы | Figma Dev Mode MCP, Style Dictionary | TODO | НУЖНО |
| SRV-FEAT-032 | P2 | Notion: двусторонняя синхронизация страниц проекта | Notion MCP (официальный) | TODO | НУЖНО |
| SRV-FEAT-036 | P2 | Цифровой двойник проекта и граф знаний | Graphiti/Neo4j или FalkorDB, Cytoscape/sigma данные | TODO | НУЖНО |
| SRV-FEAT-041 | P2 | Голосовая верификация владельца (speaker-ID) | SpeechBrain ECAPA-TDNN / sherpa-onnx speaker embedding (уже в каталоге пакетов) | TODO | НУЖНО |
| SRV-FEAT-057 | P2 | Типографика-движок Typst + Pandoc + Gotenberg | Typst (Apache-2.0), Pandoc (GPL, внешний процесс), Gotenberg (MIT) | TODO | НУЖНО |
| SRV-FEAT-058 | P2 | Досье-сборщик (OCR -> индекс -> пакет) | OCRmyPDF (MPL-2), Paperless-ngx (GPL-3, отдельный сервис), pdfcpu (Apache-2.0) | TODO | НУЖНО |
| SRV-FEAT-059 | P2 | Content Credentials (C2PA) на всё сгенерированное | c2patool / c2pa-rs (Apache-2.0/MIT), SDK Python/JS | TODO | НУЖНО |
| SRV-FEAT-062 | P2 | Нейтральные протоколы: CalDAV/CardDAV, IMAP/SMTP, WebDAV, Obsidian-vault | Radicale/Nextcloud (CalDAV), imap/smtp-MCP, Obsidian vault как папка md | TODO | НУЖНО |
| DES-SEC-063 | P2 | Каркас панели Control на Tabler (запасной — CoreUI) | — | TODO | НУЖНО |
| DES-SEC-064 | P2 | Боевые виджеты: AdminLTE info-box/timeline + плитки в стиле Home Assistant | — | TODO | НУЖНО |
| DES-SEC-065 | P2 | Готовые примитивы: Shoelace/Web Awesome + Preline (drawer, dialog, tabs, stepper, tooltip) | — | TODO | НУЖНО |
| DES-SEC-109 | P2 | Dockable-рабочее пространство (dockview) | — | TODO | НУЖНО |
| DES-SEC-110 | P2 | Chart-кит дашбордов телеметрии | — | TODO | НУЖНО |
| DES-SEC-071 | P2 | Kanban живых задач: карточки двигает ИИ, человек меняет приоритет | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-079 | P2 | Статус-страница и SLO в стиле Uptime Kuma | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-083 | P2 | Консоль сервера и код-студия: xterm.js + Monaco | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-085 | P2 | MCP-хаб: реестр коннекторов-«органов» с правами на каждый | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-086 | P2 | Карточки коннекторов: Notion, GitHub, Google Workspace, Figma | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-087 | P2 | Каналы Telegram/Slack/Email и единая беседа | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-088 | P2 | Деплой-коннектор: превью-ссылка для каждой версии, только preview | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-089 | P2 | Workflow-автоматизации: визуальные сценарии «если X → NOX делает Y» | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-090 | P2 | Sandbox-исполнение: окно безопасного запуска кода/экспериментов | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-PERF-011 | P2 | Бюджет живых графиков и потоков | — | TODO | НУЖНО |
| DES-PERF-012 | P2 | Offline-first PWA и бесшовная докачка | — | TODO | НУЖНО |
| DES-PERF-013 | P2 | Pretext: раскладка текста без DOM для виртуального чата | — | TODO | НУЖНО |
| DES-FEAT-024 | P2 | MCP-клиент: подключение инструментов | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-FEAT-025 | P2 | Запуск кода и терминал-карточка | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| SRV-OPS-011 | P3 | Playwright+Chromium в venv без `--with-deps` | Playwright (`playwright install --with-deps chromium firefox webkit`) | PARKED | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-OPS-012 | P3 | Парковка A1 (web_live_redesign), A2, A3, A4, A5, A11 | готовое в репозитории: `control/approved/` | PARKED | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-DISK-005 | P3 | `slot16` (A8b) дублирует slot31 | готовое в репозитории: решить, оставить как историю или убрать из `control/` | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-MODEL-007 | P3 | VRAM-тяжёлые (skywork-reward, math-prm, bespoke-minicheck-7b, lynx-8b, skywork-vl-reward, ace-step,… | готовое в репозитории: `NOX_LOAD_HEAVY=1` | NEEDS-DECISION (D1) | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-MODEL-008 | P3 | GPU-тир (совет/тело, gpt-oss-120b, body-mtp) | готовое в репозитории: `NOX_LOAD_GPU_TIER=1` | NEEDS-DECISION (D1) | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-MODEL-011 | P3 | Баг `deploy/download_mx_models.sh`: у Chatterbox пустой include (скачал бы 23,6 ГБ вместо 3,4) | готовое в репозитории: не запускать; править include или удалить; MX-7 идёт через `load_all_models.sh` | TODO | НУЖНО |
| SRV-MODEL-012 | P3 | Док `docs/NOX_DOWNLOAD_MAP.md`: итог «82» устарел (92), часть записей «запись не проверена» | готовое в репозитории: перегенерация из `model_map.json` | TODO | НУЖНО |
| SRV-MODEL-013 | P3 | Если исходящий путь к hf-mirror закрыт (все `PROBE FAIL`): side-load | `rsync`/`huggingface-cli upload` -> side-load с ПК владельца | TODO (условная) | НУЖНО |
| SRV-LIFE-016 | P3 | On-device LoRA-самообучение: OFF по умолчанию | Unsloth/PEFT LoRA, RLAIF-оценка, `deploy/enable_training.sh` (не вызывается) | TODO | НУЖНО |
| SRV-FEAT-002 | P3 | Применение P0 к живому (`NOX_APPLY=1 NOX_STAGING=0`) | готовое в репозитории: `A5_integrate_features_P0_real` | PARKED / NEEDS-DECISION (D8) | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-FEAT-003 | P3 | llama-swap: `--cache-reuse`, `--slot-save-path`, поле `proxy:` | готовое в репозитории: `A4_llama_swap_edit` | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-FEAT-009 | P3 | Мульти-сервинг без llama-swap: gateway `:8793` + резидентные CPU llama-server (8301-8309) + LiteLLM опцией (P1) | готовое в репозитории: `serve_diverse_council.sh`, `install_cpu_services.sh` | TODO | НУЖНО |
| SRV-FEAT-019 | P3 | Совместная доска tldraw с курсором ИИ | tldraw sync + SDK, Excalidraw как запасной | TODO | НУЖНО |
| SRV-FEAT-020 | P3 | Penpot: дизайн-студия через API | Penpot (open-source), REST/плагины | TODO | НУЖНО |
| SRV-FEAT-024 | P3 | Music Studio: генерация, стемы, DAW-данные | ACE-Step / YuE / MusicGen, Demucs | TODO | НУЖНО |
| SRV-FEAT-027 | P3 | 3D-студия: просмотр и генерация | TripoSR / Hunyuan3D, three.js; Gaussian splats и World Labs Marble как опция | TODO | НУЖНО |
| SRV-FEAT-030 | P3 | Dub-pipeline: автодубляж | Whisper, NLLB-200, Kokoro/F5-TTS, FFmpeg, цепочка студий 1/5/8 | TODO | НУЖНО |
| SRV-FEAT-037 | P3 | Жесты и внимание (MediaPipe, opt-in) | MediaPipe Hands/Face | TODO | НУЖНО |
| SRV-FEAT-039 | P3 | Home Assistant: умный дом как орган | Home Assistant REST/WebSocket API, MQTT (OPS-040) | TODO | НУЖНО |
| SRV-FEAT-044 | P3 | Resolve-мост «финиш в DaVinci» | DaVinci Resolve Python scripting API; комьюнити davinci-resolve-mcp (samuelgursky) — лицензию проверить | TODO | НУЖНО |
| SRV-FEAT-045 | P3 | OTIO-обмен таймлайнами | OpenTimelineIO (ASWF, Apache-2.0) + адаптеры | TODO | НУЖНО |
| SRV-FEAT-046 | P3 | Цвет-пайплайн (видео + печать) | OpenColorIO, ffmpeg lut3d/ociofilter, Pillow ImageCms / littlecms | TODO | НУЖНО |
| SRV-FEAT-047 | P3 | Громкость и мастеринг по стандартам | ffmpeg loudnorm, pyloudnorm; Matchering (GPL-3, внешний процесс) | NEEDS-DECISION — решение владельца: Matchering GPL-3 (способ | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-FEAT-048 | P3 | Диаризация + пословное выравнивание + QC субтитров | WhisperX (BSD-2), pyannote.audio (MIT, веса — условия), Aegisub/ASS как формат | NEEDS-DECISION — решение владельца: pyannote gated-веса (при | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-FEAT-049 | P3 | Липсинк-дубляж | LatentSync (ByteDance), MuseTalk (Tencent) | NEEDS-DECISION — решение владельца: Лицензии весов липсинка  | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-FEAT-050 | P3 | Клик-вырезание и ротоскопия видео | SAM 2 (Apache-2.0), RobustVideoMatting / MatAnyone (лицензию проверить) | TODO | НУЖНО |
| SRV-FEAT-051 | P3 | Интерполяция кадров и видео-реставрация | RIFE (MIT), Real-ESRGAN video-режим / Video2X | TODO | НУЖНО |
| SRV-FEAT-052 | P3 | Нотная студия | Spotify Basic Pitch (Apache-2.0), MusicXML, Verovio / LilyPond / abcjs | TODO | НУЖНО |
| SRV-FEAT-053 | P3 | Код-CAD: параметрическое 3D для реальных деталей | build123d / CadQuery (Apache-2.0), OpenSCAD, FreeCAD headless, ezdxf; IfcOpenShell для BIM | TODO | НУЖНО |
| SRV-FEAT-054 | P3 | Говорящий 3D-аватар (VRM + виземы) | three-vrm (MIT), виземы из аудио; NVIDIA Audio2Face-3D (проверить открытость) | TODO | НУЖНО |
| SRV-FEAT-055 | P3 | RAW-фото и DAM (медиатека) | darktable-cli, exiftool, Immich (AGPL-3) | NEEDS-DECISION — решение владельца: Immich AGPL-3 (отдельный | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-FEAT-056 | P3 | Сертифицируемый перевод: ЭЦП + штамп времени + TBX | pyHanko (MIT), Okapi Framework, translate-toolkit | TODO | НУЖНО |
| SRV-FEAT-060 | P3 | OBS/трансляция: NOX-режиссёр | OBS WebSocket 5 (встроен в OBS) + OBS MCP-серверы (проверить), виртуальная камера, NDI | TODO | НУЖНО |
| SRV-FEAT-061 | P3 | Продакшн-трекинг и таймкод-ревью (Kitsu) | Kitsu/Zou (CG-Wire, AGPL-3) | NEEDS-DECISION — решение владельца: Kitsu AGPL-3 | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-SEC-077 | P3 | Доска миров в Miro (MCP): карта 5 миров как живая доска | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-078 | P3 | Совместный холст tldraw/Excalidraw: курсор ИИ, скриншот → vision → действие | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-080 | P3 | Digital twin: 3D/граф-карта инфраструктуры и проекта в реальном времени | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-096 | P3 | Design Studio: Penpot + tldraw, правка макета словами | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-108 | P3 | Карта инфраструктуры и «география» задач (MapLibre + deck.gl) | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-119 | P3 | Пульт-PWA: удалённый доступ, устройства и ACL | — | NEEDS-BACKEND | НУЖНО (бэкенд/сверка на сервере) |
| DES-SEC-107 | P3 | Админ-экраны на HeroUI/Mantine (логи, очередь) | — | NEEDS-DECISION | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-CANON-015 | P3 | Проверка атрибуций [U] в WOW_REFERENCES | — | TODO | НУЖНО |

**Итог раздела 2:** всего 173; интегрировано 11; в работе 9; ждёт решения владельца 26; нужно 127; осталось 162.

По тирам (всего / интегрировано): P0 33/4, P1 51/7, P2 47/0, P3 42/0.

### 2б. Чат: готовые движки (ID из NOX_EXEC_CHAT_DETAIL, слито 2026-12-05)

Карточки лежат в `NOX_EXEC_1_DESIGN.md` (DES-*) и `NOX_EXEC_3_CODE.md` (SRV-*); движки с лицензиями и ссылками — в `NOX_EXEC_2_READY.md`, раздел «Чат: готовые движки». Исходный статус всех — TODO.

| ID | Тир | Что / зачем | Лист карточки | Исходный статус | Статус реестра |
|---|---|---|---|---|---|
| DES-TRANS-013-DETAIL | P1 | Ввод оригинала: PDF.js (текстовый слой) -> OCR (Tesseract.js / PaddleOCR-VL) -> чистый текст с координатами | 1 | TODO | НУЖНО |
| DES-TRANS-014-DETAIL | P1 | Сегментация и стабильные id сегментов (Intl.Segmenter + pySBD), выравнивание трёх колонок, синхронная прокрутк | 1 | TODO | НУЖНО |
| DES-TRANS-015-DETAIL | P1 | Слой 2: локальный машинный перевод (Bergamot в браузере + Opus-MT/CTranslate2 на сервере) как мгновенный черно | 1 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-TRANS-016-DETAIL | P1 | Слой 3 (razum): присяжный перевод с вставными пояснениями («автозак» и др.) и структурой clarifications | 1 | TODO | НУЖНО |
| DES-TRANS-017-DETAIL | P1 | Обратный перевод (правая колонка) и спорные места: jsdiff + back_mismatch | 1 | TODO | НУЖНО |
| DES-TRANS-018-DETAIL | P2 | Глоссарий и память переводов: TMX/XLIFF импорт-экспорт, принудительная терминология | 1 | TODO | НУЖНО |
| DES-TRANS-019-DETAIL | P1 | Режим «Присяжный перевод»: оболочка, маршрут, мобильные вкладки, состояния и честность (HOLD/ошибки) | 1 | TODO | НУЖНО |
| DES-TRANS-020-DETAIL | P2 | Экспорт: заверенный лист, перевод с пояснениями, обратный перевод (Typst/Gotenberg) + honest-блок «заверяет че | 1 | TODO | НУЖНО |
| DES-TRANS-021-DETAIL | P1 | Gold-набор и оценка качества присяжного перевода (ru<->es, ru<->en, терминология, обратный перевод, честность) | 1 | TODO | НУЖНО |
| SRV-BACKEND-011-A | P1 | Контракт `POST /v7/translate/sworn`: схема, OpenAPI, версии, ошибки | 3 | TODO | НУЖНО |
| SRV-BACKEND-011-B | P1 | Конвейер перевода на razum: ingest -> сегментация -> MT -> присяжный слой -> back -> QA (оркестрация, кэш, отм | 3 | TODO | НУЖНО |
| SRV-BACKEND-011-C | P1 | QA присяжного перевода: MiniCheck/NLI, числа и даты, LanguageTool, guard честности (нормы только из корпуса) | 3 | TODO | НУЖНО |
| SRV-BACKEND-011-D | P1 | Потоковая выдача по сегментам (SSE), возобновление, отмена, телеметрия конвейера | 3 | TODO | НУЖНО |
| DES-NOTES-001 | P1 | Правая панель заметок в чате: закреплённая колонка, раскладка, режимы (закреплена/плавающая/свёрнута) | 1 | TODO | НУЖНО |
| DES-NOTES-002 | P1 | Карточки-заметки: модель данных, редактор Tiptap, цвета/теги/закрепление, хранение IndexedDB (Dexie) | 1 | TODO | НУЖНО |
| DES-NOTES-003 | P1 | Drag из ответа в заметки: выделение -> «в заметки», перетаскивание карточки-цитаты, сохранение провенанса | 1 | TODO | НУЖНО |
| DES-NOTES-004 | P1 | Автосвязь заметок с диалогом: backlinks, подсветка в ленте, deep-link, привязка к чату | 1 | TODO | НУЖНО |
| DES-NOTES-005 | P2 | Поиск, теги, закрепление и смысловая связь заметок (MiniSearch + эмбеддинги qwen3-embed) | 1 | TODO | НУЖНО |
| SRV-NOTES-001 | P1 | Серверное хранилище заметок: `/api/notes` upsert/delete по id, ревизии, синхронизация (Yjs опционально) | 3 | TODO | НУЖНО |
| DES-NOTES-006 | P2 | Автопредложение заметки: «сохранить в заметки?» из ответа (mini-nox/razum), без автосохранения | 1 | TODO | НУЖНО |
| DES-NOTES-007 | P1 | Тесты, a11y и честность панели заметок: сквозной набор e2e (десктоп/мобильный/офлайн) | 1 | TODO | НУЖНО |
| SRV-SEARCH-001 | P1 | Слой веб-поиска: провайдер-абстракция (SearXNG / Brave / Tavily), флаги лицензий, кеш, лимиты | 3 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-SEARCH-002 | P1 | Чтение источников: trafilatura + Readability, безопасная выборка страниц, очистка, метаданные, дедуп фрагменто | 3 | TODO | НУЖНО |
| SRV-SEARCH-003 | P1 | Новости: свежесть, RSS (feedparser), кластеризация сюжетов, API для статьи и виджета W44 | 3 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| SRV-CASCADE-021 | P1 | Синтез ответа-статьи на razum: план -> под-вопросы -> поиск -> чтение -> синтез -> проверка -> провенанс [n] | 3 | TODO | НУЖНО |
| DES-CARD-032 | P1 | Шаблон «Статья»: карточка ответа как статья новостного сайта (заголовок, лид, секции, факты, источники, дата а | 1 | TODO | НУЖНО |
| DES-CARD-033 | P2 | Источники статьи: link-preview (favicon, заголовок, og:image), hover-цитаты, безопасный unfurl на сервере | 1 | TODO | НУЖНО |
| DES-WIDGET-044-DETAIL | P2 | Новостной виджет W44 (+ погода/курсы): GridStack-плитки, ленты, кластеры сюжетов, honest-HOLD | 1 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-WIDGET-044-DETAIL-B | P2 | Разбор сюжета: из плитки новостей — в статью-ответ с источниками и сравнением позиций | 1 | TODO | НУЖНО |
| DES-CARD-034-TEMPLATE-SELECTOR | P0 | Движок выбора шаблона ответа по содержанию (адаптивно): правило выбора, сигналы, приоритеты, ручная смена | 1 | TODO | НУЖНО |
| DES-CARD-035-TPL-CHART | P1 | Шаблон T1 «Статья + график» (ECharts/uPlot): когда есть числовой ряд; правила осей, подписей и честности данны | 1 | TODO | НУЖНО |
| DES-CARD-036-TPL-COMPARE | P1 | Шаблон T3 «Статья + таблица-сравнение»: таблица критериев, подсветка различий, рекомендация без навязывания | 1 | TODO | НУЖНО |
| DES-CARD-037-TPL-FACTS | P1 | Шаблон T2 «Статья + факты»: блок мини-статов (число/дата/имя/итог), без графика | 1 | TODO | НУЖНО |
| DES-CARD-038-TPL-PLACES | P2 | Шаблон T4 «Статья + места/карта» (MapLibre + PMTiles): адреса и маршруты только при валидных координатах | 1 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-CARD-039-TPL-PLAIN-PROCESS | P1 | Шаблон T5 «Сухой ответ» (чистая статья) и подшаблон T1p «Статья + диаграмма процесса» (Mermaid) | 1 | TODO | НУЖНО |
| SRV-CASCADE-022 | P0 | Серверный подготовитель структуры ответа: meta.template, series/facts/places/compare + валидатор и запрет выду | 3 | TODO | НУЖНО |
| DES-CARD-040-TEMPLATE-GATE | P1 | Гейт качества шаблонов: корпус, метрики выбора, визуальная регрессия, переключатель в настройках | 1 | TODO | НУЖНО |
| SRV-CASCADE-COUNCIL-001 | P0 | Внести движок Консилиума в репозиторий: deploy/consilium/ (код, реестр, тесты, лог сборки) без мусора и без се | 3 | TODO | НУЖНО |
| SRV-CASCADE-COUNCIL-002 | P0 | Единый контракт событий: адаптер событий engine (wave/advisor/final) -> EventLog (sequence, wave_id, claim_id, | 3 | TODO | НУЖНО |
| SRV-CASCADE-COUNCIL-003 | P0 | SSE-эндпоинт /council с журналом на диске: replay по run_id, Last-Event-ID, лимиты и ретенция | 3 | TODO | НУЖНО |
| DES-COUNCIL-001 | P0 | SSE-монитор дебата: оси волн, граф claim->модель (Cytoscape), лента реплик, состояния call/start/answer/done | 1 | TODO | НУЖНО |
| DES-COUNCIL-002 | P1 | Replay дебата: ползунок по sequence, скорость, шаги вперёд/назад, сравнение двух запусков | 1 | TODO | НУЖНО |
| SRV-CASCADE-COUNCIL-004 | P0 | Подключение движка к каскаду: NOX_COUNCIL_ENGINE, маршрут d>=2, арбитр/судья, деградации и фоллбек | 3 | TODO | НУЖНО |
| SRV-CASCADE-COUNCIL-005 | P1 | Этап 2 движка (из BUILD_LOG «На ЭТАП 2»): держатель контекста, CouncilMemory, extract_claims, арбитр, адаптивн | 3 | TODO | НУЖНО |
| SRV-CASCADE-COUNCIL-006 | P1 | Приёмка и безопасность консилиума: e2e, нагрузка, приватность журналов, лицензии зависимостей, VERIFY | 3 | TODO | НУЖНО |
| SRV-MINI-001 | P1 | Эндпоинт mini-nox: `POST /v7/suggest` — короткое продолжение ввода, отдельный быстрый сервис на CPU | 3 | TODO | НУЖНО |
| SRV-MINI-002 | P2 | Качество и безопасность mini-nox: оффлайн-оценка, A/B моделей, приватность контекста, лимиты | 3 | TODO | НУЖНО |
| DES-GHOST-001 | P1 | Ghost-текст в композере: серая подсказка продолжения, Tab принимает, Esc отклоняет, IME-безопасно | 1 | TODO | НУЖНО |
| DES-GHOST-002 | P1 | Политика подсказок: когда показывать, приватность контекста, переключатели, «не пишем в память», честный HOLD | 1 | TODO | НУЖНО |
| DES-GHOST-003 | P2 | Метрики и контроль качества подсказок: принятие, латентность, регрессия, отчёт | 1 | TODO | НУЖНО |
| DES-STUDIO-CHAT-000 | P0 | Каркас студийного чата: реестр студий, схема «роль -> структура чата -> карточки -> движок», общий компонент | 1 | TODO | НУЖНО |
| DES-STUDIO-CHAT-001-WRITER | P1 | Студия «Писатель»: структура чата (проект -> главы -> сцены), карточки (идея, план, сцена, правка, персонаж),  | 1 | TODO | НУЖНО |
| DES-STUDIO-CHAT-002-DESIGNER | P1 | Студия «Дизайнер»: структура чата (бриф -> направления -> макет -> ревью), карточки (бриф, мудборд, токены, ма | 1 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-STUDIO-CHAT-003-LAWYER | P0 | Студия «Юрист»: структура чата (дело -> позиции -> документы), карточки (факты, нормы, позиция, риск, проект д | 1 | TODO | НУЖНО |
| DES-STUDIO-CHAT-004-PHOTO | P1 | Студия «Фото»: структура чата (исходник -> версии -> маски -> финал), карточки (задача, вариации, маска, до/по | 1 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-STUDIO-CHAT-005-VIDEO | P1 | Студия «Видео»: структура чата (идея -> сценарий -> раскадровка -> таймлайн -> рендер), карточки, движки Revid | 1 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-STUDIO-CHAT-006-MUSIC | P2 | Студия «Музыка»: структура чата (идея -> стиль -> аранжировка -> дорожки -> мастер), карточки, движки ACE-Step | 1 | TODO | ЖДЁТ РЕШЕНИЯ ВЛАДЕЛЬЦА |
| DES-STUDIO-CHAT-007-GATE | P1 | Приёмка студийных чатов: общий пакет e2e, честность/лицензии, производительность, сводка по 6 студиям | 1 | TODO | НУЖНО |

**Итог раздела 2б:** 58 ID (DES 40 + SRV 18); ждёт решения владельца 9; нужно 49. Всего уникальных ID в трёх листах: 693 (было 635).

---

## 3. СДЕЛАНО НОКСОМ (self-код) — ID `NOX-001..`

Правила: AI-код нокса недоверенный; только стейджинг (`applied=false`), промоут = копия в `state/selfwork/promoted` после py_compile/AST/песочного import и только с согласия владельца (`deploy/nox_integrator.py`).

**Живой счёт: из `control_reports/integrator_selfcode.txt` (интегратор).** В репо данных об исходах нет, ниже структура и то, что нокс получил как задание. Колонка «Исход» заполняется по `integrator_selfcode.txt`: ИНТЕГРИРОВАНО / СТЕЙДЖИНГ / ЖДЁТ СОГЛАСИЯ.

| ID | Задание ноксу (`selfwork_night.jsonl`) | Тип | Исход |
|---|---|---|---|
| NOX-001 | night-01-council_reliability | code | [живой счёт: integrator_selfcode.txt] |
| NOX-002 | night-02-cascade_invariants | code | [живой счёт: integrator_selfcode.txt] |
| NOX-003 | night-03-illustrate_selfcheck | code | [живой счёт: integrator_selfcode.txt] |
| NOX-004 | night-04-post_load_roles_check | task | [живой счёт: integrator_selfcode.txt] |
| NOX-005 | night-05-review_integrate_feature | code | [живой счёт: integrator_selfcode.txt] |
| NOX-006 | night-06-review_web_redesign | task | [живой счёт: integrator_selfcode.txt] |
| NOX-007 | night-07-perf_baseline | task | [живой счёт: integrator_selfcode.txt] |
| NOX-008 | night-08-perf_parallel_advisors | code | [живой счёт: integrator_selfcode.txt] |
| NOX-009 | night-09-perf_prompt_kv_cache | code | [живой счёт: integrator_selfcode.txt] |
| NOX-010 | night-10-perf_streaming_polish | code | [живой счёт: integrator_selfcode.txt] |
| NOX-011 | night-11-canon_audit | task | [живой счёт: integrator_selfcode.txt] |
| NOX-012.. | посев `selfwork_seed_full.jsonl`: 207 единиц, покрывают 951 id (ранее покрыто 1127) | code/task | [живой счёт: integrator_selfcode.txt] |
| NOX-LIVE | `state/selfwork/out/*` (каталоги кода), loose-патчи (`*.patch/*.diff/*selfpatch*/*proposal*`), `queue.jsonl`, `done.json`, `holds.json` | — | [живой счёт: integrator_selfcode.txt] |

**Итог раздела 3:** в репо заданий ноксу: 11 ночных + 207 посевных единиц; сделанных единиц self-кода (out/*, loose-патчи, queue/done/holds): **живой счёт даёт интегратор (`integrator_selfcode.txt`)**, в репо не фиксируется.

