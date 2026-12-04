# NOX HELION — КАРТА ЗАГРУЗОК (docs/NOX_DOWNLOAD_MAP.md)

Источник истины: `deploy/model_map.json` (+ роли `deploy/razum/roles.py`). Эта таблица генерируется `deploy/load_all_models.py --emit-map` (тот же код, что грузит модели).
Снимок: 2026-12-04. Статус по /health: 10 ролей ACTIVE, 25 HOLD (HOLD-роль => все её записи MISSING). Записи ролей ACTIVE помечены *: хотя бы одна запись роли на диске, какая именно — проверит скрипт на сервере..

## Итог

- Записей в карте: 82; MISSING: **45**; из них в авто-прогон (CPU/RAM): **39**, нужно диска **70.1 ГБ** (в RAM-тир ложатся все, что влезают в бюджет RAM).
- Требуют VRAM / не в авто-прогоне: 6 записей MISSING, +78.4 ГБ диска если качать только на диск (`NOX_LOAD_HEAVY=1`).

## Требуют VRAM (компромисс, одобрение Создателя) — НЕ в авто-прогоне

| модель | роль | ГБ | причина |
|---|---|---|---|
| skywork-reward | reward | 15.0 | 8B fp16 HF (15.0 ГБ), нет GGUF; на CPU непрактично; роль reward закрывает skywork-reward-small |
| bespoke-minicheck-7b | factcheck | 15.5 | 7B fp16 HF (15.5 ГБ), нет GGUF, CC BY-NC; роль factcheck закрывает minicheck |
| lynx-8b | factcheck | 16.1 | 8B fp16 HF (16.1 ГБ), нет GGUF; роль factcheck закрывает minicheck |
| skywork-vl-reward | vision_reward | 16.6 | 7B VL fp16 HF (16.6 ГБ), gated(auto); роль vision_reward без него остаётся HOLD |
| math-prm | prm | 15.3 | 7B fp16 HF (15.3 ГБ), нет GGUF; роль prm без него остаётся HOLD |
| body-mtp | body_mtp | 22.7 | GPU-тир (совет/тело, обслуживает swap) |

## Все модели

| # | модель | роль | repo | ГБ на диске | где работает | режим | статус | источник докачки | repo проверен |
|---|---|---|---|---|---|---|---|---|---|
| 1 | body | body | unsloth/Qwen3.6-35B-A3B-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | present* | - | карта V12 2026-12-03 |
| 2 | opus-35b | advisor | mradermacher/Huihui-Qwen3.6-35B-A3B-Claude-4.6-Opus-abliterated-i1-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | present* | - | карта V12 2026-12-03 |
| 3 | glm-47 | advisor | unsloth/GLM-4.7-Flash-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | present* | - | карта V12 2026-12-03 |
| 4 | coder-30b | code | unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | present* | - | карта V12 2026-12-03 |
| 5 | qwen3-30b-a3b | advisor | unsloth/Qwen3-30B-A3B-Instruct-2507-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | present* | - | карта V12 2026-12-03 |
| 6 | qwq-32b | advisor | bartowski/Qwen_QwQ-32B-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | present* | - | карта V12 2026-12-03 |
| 7 | qwen3-32b | advisor | bartowski/Qwen_Qwen3-32B-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 8 | gpt-oss-20b | advisor | ggml-org/gpt-oss-20b-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 9 | gemma3-12b | advisor | unsloth/gemma-3-12b-it-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 10 | mistral-small-24b | advisor | unsloth/Mistral-Small-3.2-24B-Instruct-2506-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 11 | ctx-14b-1m | advisor | bartowski/Qwen2.5-14B-Instruct-1M-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 12 | ctx-7b-1m | advisor | bartowski/Qwen2.5-7B-Instruct-1M-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 13 | gen_fuser | fuser | llm-blender/gen_fuser_3b | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); без *.py (remote-code не качаем) | present* | - | карта V12 2026-12-03 |
| 14 | pairrm | pairrank | llm-blender/PairRM | 1.74 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); без *.py (remote-code не качаем) | MISSING | HF `llm-blender/PairRM` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 15 | skywork-reward | reward | Skywork/Skywork-Reward-V2-Llama-3.1-8B | 15.01 | VRAM требуется (компромисс, одобрение Создателя) | - | MISSING | HF `Skywork/Skywork-Reward-V2-Llama-3.1-8B` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 16 | skywork-reward-small | reward | Skywork/Skywork-Reward-V2-Qwen3-1.7B | 3.44 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `Skywork/Skywork-Reward-V2-Qwen3-1.7B` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 17 | bge-m3 | embed | BAAI/bge-m3 | 2.27 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `BAAI/bge-m3` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 18 | bge-reranker | reranker | BAAI/bge-reranker-v2-m3 | 2.27 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `BAAI/bge-reranker-v2-m3` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 19 | qwen3-reranker-0.6b | reranker | Qwen/Qwen3-Reranker-0.6B | 1.19 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `Qwen/Qwen3-Reranker-0.6B` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 20 | qwen3-embed-0.6b | embed | Qwen/Qwen3-Embedding-0.6B | 1.19 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `Qwen/Qwen3-Embedding-0.6B` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 21 | gte-multilingual | embed | Alibaba-NLP/gte-multilingual-base | 0.60 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); без *.py (remote-code не качаем) | MISSING | HF `Alibaba-NLP/gte-multilingual-base` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 22 | mdeberta-xnli | nli | MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7 | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 23 | deberta-zeroshot | classifier | MoritzLaurer/deberta-v3-base-zeroshot-v2.0 | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 24 | minicheck | factcheck | lytang/MiniCheck-Flan-T5-Large | 3.13 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `lytang/MiniCheck-Flan-T5-Large` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 25 | bespoke-minicheck-7b | factcheck | bespokelabs/Bespoke-MiniCheck-7B | 15.48 | VRAM требуется (компромисс, одобрение Создателя) | - | MISSING | HF `bespokelabs/Bespoke-MiniCheck-7B` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 26 | lynx-8b | factcheck | PatronusAI/Llama-3-Patronus-Lynx-8B-Instruct | 16.06 | VRAM требуется (компромисс, одобрение Создателя) | - | MISSING | HF `PatronusAI/Llama-3-Patronus-Lynx-8B-Instruct` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 27 | math-1.5b | math | bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF | 0.99 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 28 | math-7b | math | bartowski/Qwen2.5-Math-7B-Instruct-GGUF | 4.68 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `bartowski/Qwen2.5-Math-7B-Instruct-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 29 | coder-1.5b | code | bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 30 | nemotron-code-7b | code | bartowski/nvidia_OpenCodeReasoning-Nemotron-7B-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 31 | shieldgemma-2b | guard | QuantFactory/shieldgemma-2b-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 32 | llama-guard-3-1b | guard | QuantFactory/Llama-Guard-3-1B-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 33 | prompt-guard | jailbreak | meta-llama/Llama-Prompt-Guard-2-86M | 1.10 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); gated(manual, Meta): нужен одобренный доступ владельца HF | MISSING | HF `meta-llama/Llama-Prompt-Guard-2-86M` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 34 | gliner | ner | urchade/gliner_multi_pii-v1 | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); без *.py (remote-code не качаем) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 35 | cedr-emotion | emotion | fyaronskiy/ruRoberta-large-ru-go-emotions | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 36 | rubert-tiny2 | classifier | cointegrated/rubert-tiny2 | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 37 | qwen-vl-7b | vision | ggml-org/Qwen2.5-VL-7B-Instruct-GGUF | 4.68 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `ggml-org/Qwen2.5-VL-7B-Instruct-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 38 | skywork-vl-reward | vision_reward | Skywork/Skywork-VL-Reward-7B | 16.58 | VRAM требуется (компромисс, одобрение Создателя) | -; gated(auto): нужно принять лицензию на HF | MISSING | HF `Skywork/Skywork-VL-Reward-7B` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 39 | mt-ru-es | translation | Helsinki-NLP/opus-mt-ru-es | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 40 | mt-es-ru | translation | Helsinki-NLP/opus-mt-es-ru | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 41 | mt-ru-en | translation | Helsinki-NLP/opus-mt-ru-en | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 42 | mt-en-ru | translation | Helsinki-NLP/opus-mt-en-ru | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 43 | nllb-600m | translation | facebook/nllb-200-distilled-600M | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 44 | draft-0.5b | draft | bartowski/Qwen2.5-0.5B-Instruct-GGUF | 0.40 | CPU/RAM | файл-черновик для -md у GPU-swap | MISSING | HF `bartowski/Qwen2.5-0.5B-Instruct-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 45 | whisper-small | stt | ggerganov/whisper.cpp | 0.49 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `ggerganov/whisper.cpp` `ggml-small.bin` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 46 | silero-vad | vad | onnx-community/silero-vad | 0.00 | CPU/RAM | резидент onnx_role.py :8309 | MISSING | HF `onnx-community/silero-vad` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 47 | kokoro-tts | tts | onnx-community/Kokoro-82M-v1.0-ONNX | 0.45 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `onnx-community/Kokoro-82M-v1.0-ONNX` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 48 | nemotron-nano-4b | advisor | bartowski/nvidia_Nemotron-3-Nano-4B-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 49 | tlite-2.1 | advisor | t-tech/T-lite-it-2.1-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 50 | stewards-9b | advisor | unsloth/Qwen3.5-9B-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 51 | nemotron-cascade-8b | advisor | mradermacher/Nemotron-Cascade-8B-Thinking-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 52 | qwen3guard-0.6b | guard | Qwen/Qwen3Guard-Gen-0.6B | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 53 | math-prm | prm | Qwen/Qwen2.5-Math-PRM-7B | 15.26 | VRAM требуется (компромисс, одобрение Создателя) | - | MISSING | HF `Qwen/Qwen2.5-Math-PRM-7B` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 54 | qwen3-embed-4b | embed | Qwen/Qwen3-Embedding-4B-GGUF | 2.50 | CPU/RAM | резидент llama-server -ngl 0 :8301 | MISSING | HF `Qwen/Qwen3-Embedding-4B-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 55 | qwen3-reranker-4b | reranker | mradermacher/Qwen3-Reranker-4B-GGUF | 2.50 | CPU/RAM | резидент llama-server -ngl 0 :8302 | MISSING | HF `mradermacher/Qwen3-Reranker-4B-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 56 | qwen3-vl-8b | vision | Qwen/Qwen3-VL-8B-Instruct-GGUF | 5.03 | CPU/RAM | резидент llama-server -ngl 0 :8308 | MISSING | HF `Qwen/Qwen3-VL-8B-Instruct-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 57 | qwen3-vl-8b-mmproj | mmproj | Qwen/Qwen3-VL-8B-Instruct-GGUF | 0.75 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `Qwen/Qwen3-VL-8B-Instruct-GGUF` `*mmproj*Q8_0*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 58 | whisper-large-v3-turbo | stt | ggerganov/whisper.cpp | 0.57 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `ggerganov/whisper.cpp` `*large-v3-turbo-q5_0.bin` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 59 | gigaam-v3 | stt | istupakov/gigaam-v3-onnx | 1.12 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `istupakov/gigaam-v3-onnx` `*e2e_rnnt*` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 60 | devstral-small-2-24b | code | unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF | n/v | GPU/swap (существующий; не трогаем) | - | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 61 | qwen3-4b-thinking-2507 | math | unsloth/Qwen3-4B-Thinking-2507-GGUF | 2.50 | CPU/RAM | резидент llama-server -ngl 0 :8303 | MISSING | HF `unsloth/Qwen3-4B-Thinking-2507-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 62 | arch-router-1.5b | router | katanemo/Arch-Router-1.5B.gguf | 0.99 | CPU/RAM | резидент llama-server -ngl 0 :8304 | MISSING | HF `katanemo/Arch-Router-1.5B.gguf` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 63 | hy-mt1.5-7b | translation | tencent/HY-MT1.5-7B-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 64 | qwen3guard-4b | guard | Qwen/Qwen3Guard-Gen-4B | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 65 | qwen3-tts-1.7b | tts | Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice | 4.52 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); без *.py (remote-code не качаем) | MISSING | HF `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 66 | body-mtp | body_mtp | unsloth/Qwen3.6-35B-A3B-MTP-GGUF | 22.66 | GPU/swap (существующий; не трогаем) | - | MISSING | HF `unsloth/Qwen3.6-35B-A3B-MTP-GGUF` `*UD-Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 67 | draft-qwen3-0.6b | draft | unsloth/Qwen3-0.6B-GGUF | 0.64 | CPU/RAM | файл-черновик для -md у GPU-swap (резидентной службы нет) | MISSING | HF `unsloth/Qwen3-0.6B-GGUF` `*Q8_0*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 68 | query-expander-1.7b | query_expand | tobil/qmd-query-expansion-1.7B-gguf | 1.28 | CPU/RAM | резидент llama-server -ngl 0 :8305 | MISSING | HF `tobil/qmd-query-expansion-1.7B-gguf` `*q4_k_m*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 69 | paddleocr-vl-1.6 | ocr | PaddlePaddle/PaddleOCR-VL-1.6 | 1.92 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); без *.py (remote-code не качаем) | MISSING | HF `PaddlePaddle/PaddleOCR-VL-1.6` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 70 | qwen3-asr-0.6b | stt | Qwen/Qwen3-ASR-0.6B | 1.88 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); без *.py (remote-code не качаем) | MISSING | HF `Qwen/Qwen3-ASR-0.6B` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 71 | qwen3-asr-1.7b-gguf | stt | ggml-org/Qwen3-ASR-1.7B-GGUF | 2.52 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `ggml-org/Qwen3-ASR-1.7B-GGUF` `*Q8_0*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 72 | coderankembed-gguf | code_embed | brandtcormorant/CodeRankEmbed-Q8_0-GGUF | 0.15 | CPU/RAM | резидент llama-server -ngl 0 :8307 | MISSING | HF `brandtcormorant/CodeRankEmbed-Q8_0-GGUF` `*q8_0*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 73 | sam2.1-hiera-tiny | segment | facebook/sam2.1-hiera-tiny | 0.16 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `facebook/sam2.1-hiera-tiny` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 74 | qwen3-tts-0.6b | tts | Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice | 2.49 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU); без *.py (remote-code не качаем) | MISSING | HF `Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 75 | qwen25-coder-7b | code | Qwen/Qwen2.5-Coder-7B-Instruct-GGUF | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |
| 76 | ui-tars-1.5-7b | gui | mradermacher/UI-TARS-1.5-7B-GGUF | 4.68 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `mradermacher/UI-TARS-1.5-7B-GGUF` `*Q4_K_M*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 77 | ui-tars-1.5-7b-mmproj | mmproj | mradermacher/UI-TARS-1.5-7B-GGUF | 0.86 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `mradermacher/UI-TARS-1.5-7B-GGUF` `*mmproj-Q8_0*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 78 | mt5-xlsum | summarizer | csebuetnlp/mT5_multilingual_XLSum | 2.33 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `csebuetnlp/mT5_multilingual_XLSum` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 79 | faster-whisper-small | stt | Systran/faster-whisper-small | 0.49 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `Systran/faster-whisper-small` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 80 | dinov2-small | visfeat | facebook/dinov2-small | 0.09 | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | MISSING | HF `facebook/dinov2-small` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 81 | sweep-next-edit-1.5b | nextedit | sweepai/sweep-next-edit-1.5B | 1.54 | CPU/RAM | резидент llama-server -ngl 0 :8306 | MISSING | HF `sweepai/sweep-next-edit-1.5B` `*q8_0*.gguf` (зеркало https://hf-mirror.com) | HF API 2026-12-04 |
| 82 | mdeberta-mnli-xnli | nli | MoritzLaurer/mDeBERTa-v3-base-mnli-xnli | n/v | CPU/RAM | веса на диске+RAM, загрузка по вызову (CPU) | role ACTIVE; запись не проверена | - | карта V12 2026-12-03 |

## Примечания

- ГБ = только выбранные файлы (не весь репозиторий): GGUF по `include`; HF-репозитории — один формат весов (safetensors, иначе pytorch_model*.bin, иначе onnx) + конфиги/токенайзер; `*.py` из репозиториев не качаются (недоверенный код). `n/v` = не измерялось (роль ACTIVE).
- Скачанное недоверенно: каталог на модель (`models/...`), sha256 каждого файла в `state/model_shas/<имя>.json`, строка в `state/downloaded_manifest.tsv`. Битое -> `models/_to_delete/` (не удаляется).
- RAM-тир: копия в tmpfs `/dev/shm/nox/<имя>` (диск остаётся мастером). Резидентные CPU-службы на портах 8301-8309 (вне скана brain_boot 8090-8200, чтобы не перехватывать роли совета); конфиг supervisor `nox_cpu_<роль>`; реестр `state/cpu_roles.json`.
- GATED: skywork-vl-reward (auto-лицензия), prompt-guard (ручное одобрение Meta) — без HF-доступа владельца скрипт пропускает с причиной; ключи не используются.
- Рантайм не проверен на сервере (нет доступа): llama-server `--reranking` для Qwen3-Reranker GGUF и CPU-инференс Qwen3-VL-8B/Qwen3-TTS/PaddleOCR-VL — UNVERIFIED до первого запуска; скрипт честно помечает службу down и роль остаётся ACTIVE по весам.
- stt/tts/ocr/segment/visfeat/summarizer/pairrank/jailbreak/factcheck: резидентной службы в этой задаче нет (нужны библиотеки onnx-asr / whisper.cpp-server / transformers) — веса на диске+RAM, роль ACTIVE по весам (так считает brain_boot).
- Побочное наблюдение: `download_all.py`/`dl_daemon.py` переключают зеркало через `os.environ['HF_ENDPOINT']` во время работы, а huggingface_hub читает его при импорте — зеркало, вероятно, не срабатывало; `load_all_models.py` передаёт `endpoint=` явно.

## Дополнение 2026-12-04 (forgotten-sweep): MX-7 + пропуски канона v10

Существующие записи не менялись; добавлено 10 записей в `deploy/model_map.json` (итого 92) — `deploy/load_all_models.py` подхватывает их сам. Репозитории проверены по HF API (через WebFetch) 2026-12-04; все не gated. `include` теперь может быть списком шаблонов через `|` (изменены `load_all_models.select_allow` и `download_all.files_of`; прежние записи без `|` ведут себя как раньше).

| модель | роль | repo | ГБ (оценка) | тир | проверка |
|---|---|---|---|---|---|
| gliner25-multi | ner (запасной, priority 9) | fastino/gliner2.5-multi-v1 | 1.2 | CPU/RAM авто | repo VERIFIED; Apache-2.0 |
| llmlingua2-mbert | prompt_compress | microsoft/llmlingua-2-bert-base-multilingual-cased-meetingbank | 0.8 | CPU/RAM авто | repo VERIFIED; нужен ли именно mBERT-вариант — подтвердить у владельца |
| siglip2-base | visfeat (после dinov2) | google/siglip2-base-patch16-224 | 1.6 | CPU/RAM авто | repo VERIFIED; Apache-2.0 |
| tabicl-v2-clf | tabular | jingang/TabICL (`tabicl-classifier-v2-20260212.ckpt`) | 0.12 | CPU/RAM авто | repo+файл VERIFIED; BSD-3; `.ckpt` = pickle, недоверенный: загружать только после ревью |
| compassverifier-3b | critic | opencompass/CompassVerifier-3B | 6.8 | CPU/RAM авто (веса); служба opt-in | repo VERIFIED; Apache-2.0 |
| chatterbox-mtl | tts (после kokoro, priority 9) | ResembleAI/chatterbox (только файлы V3) | 3.4 | CPU/RAM авто | repo VERIFIED (MIT); **состав файлов V3 UNVERIFIED** (репо 23.6 ГБ, pt+safetensors) |
| protectai-rejection | factcheck (запасной) | protectai/distilroberta-base-rejection-v1 | 0.35 | CPU/RAM авто | repo VERIFIED; Apache-2.0; из канона v10 (банк моделей) |
| flux2-klein-4b | image_gen | black-forest-labs/FLUX.2-klein-4B | 23.7 | **ТИР СОЗДАТЕЛЯ (VRAM)**, только `NOX_LOAD_HEAVY=1` на диск | repo VERIFIED; Apache-2.0 |
| ace-step-1.5 | audio_gen | ACE-Step/Ace-Step1.5 | 10.1 | **ТИР СОЗДАТЕЛЯ (VRAM)** | repo VERIFIED (MIT); рантайм-код `*.py` не качаем -> нужен пакет ACE-Step, UNVERIFIED |
| gpt-oss-120b | advisor (глубокое рассуждение) | ggml-org/gpt-oss-120b-GGUF (`gpt-oss-120b-MXFP4.gguf`) | ~63 | **GPU-тир**, только `NOX_LOAD_GPU_TIER=1` | repo VERIFIED; размер файла UNVERIFIED; диск почти полон |

Авто-прогон добавляет ~13.7 ГБ диска (6 CPU-моделей + protectai). Не добавлено (repo не подтверждён): DUSHA (эмоции по речи, канон v10); RouteLLM-класс и Promptist-класс закрываются существующими arch-router-1.5b и query-expander-1.7b. `download_mx_models.sh` для MX-7 больше не нужен (его запись Chatterbox без `include` качала бы весь репо 23.6 ГБ — не запускать).

## Приоритет загрузки (load_rank) — малые CPU/советники первыми

| rank | модель | роль | ГБ | hf (основной через hf-mirror) | ModelScope (выкл) |
|---|---|---|---|---|---|
| 0 | silero-vad | vad | 0.002 | `onnx-community/silero-vad` | `onnx-community/silero-vad` |
| 1 | qwen3-reranker-0.6b | reranker | 1.19 | `Qwen/Qwen3-Reranker-0.6B` | `Qwen/Qwen3-Reranker-0.6B` |
| 2 | qwen3-embed-0.6b | embed | 1.19 | `Qwen/Qwen3-Embedding-0.6B` | `Qwen/Qwen3-Embedding-0.6B` |
| 3 | query-expander-1.7b | query_expand | 1.28 | `tobil/qmd-query-expansion-1.7B-gguf` | null |
| 4 | mt5-xlsum | summarizer | 2.33 | `csebuetnlp/mT5_multilingual_XLSum` | null |
| 5 | minicheck | factcheck | 3.13 | `lytang/MiniCheck-Flan-T5-Large` | `lytang/MiniCheck-Flan-T5-Large` |
| 6 | arch-router-1.5b | router | 0.99 | `katanemo/Arch-Router-1.5B.gguf` | `katanemo/Arch-Router-1.5B.gguf` |
| 7 | math-1.5b | math | 0.99 | `bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF` | `bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF` |
| 8 | qwen3-4b-thinking-2507 | math | 2.5 | `unsloth/Qwen3-4B-Thinking-2507-GGUF` | `unsloth/Qwen3-4B-Thinking-2507-GGUF` |
| 9 | draft-0.5b | draft | 0.4 | `bartowski/Qwen2.5-0.5B-Instruct-GGUF` | `Qwen/Qwen2.5-0.5B-Instruct-GGUF` |
| 10 | draft-qwen3-0.6b | draft | 0.64 | `unsloth/Qwen3-0.6B-GGUF` | `Qwen/Qwen3-0.6B-GGUF` |
| 11 | whisper-small | stt | 0.49 | `ggerganov/whisper.cpp` | `ggerganov/whisper.cpp` |
| 12 | bge-m3 | embed | 2.27 | `BAAI/bge-m3` | `BAAI/bge-m3` |
| 13 | bge-reranker | reranker | 2.27 | `BAAI/bge-reranker-v2-m3` | `BAAI/bge-reranker-v2-m3` |
| 14 | qwen3-embed-4b | embed | 2.5 | `Qwen/Qwen3-Embedding-4B-GGUF` | `Qwen/Qwen3-Embedding-4B-GGUF` |
| 15 | qwen3-reranker-4b | reranker | 2.5 | `mradermacher/Qwen3-Reranker-4B-GGUF` | null |
| 16 | coderankembed-gguf | code_embed | 0.15 | `brandtcormorant/CodeRankEmbed-Q8_0-GGUF` | null |
| 17 | sweep-next-edit-1.5b | nextedit | 1.54 | `sweepai/sweep-next-edit-1.5B` | null |
| 18 | kokoro-tts | tts | 0.45 | `onnx-community/Kokoro-82M-v1.0-ONNX` | null |

Сумма приоритетного набора: **26.8 ГБ** в RAM. Остальные CPU/RAM-модели идут следом по размеру (всего ~84 ГБ при безлимитном RAM-бюджете; не влезшие -> SKIP).  

## Источники (model_map.json -> `sources`)

- Каждая запись: `sources{hf, modelscope, modelscope_verified, mirror:'hf-mirror', direct, hf_verified}`, `size_gb`, `tier` (cpu<=5 ГБ | ram | vram), `priority` (прежний порядок), `load_rank` (глобальный порядок; 100 = после приоритетных).
- ModelScope ids: 22 из 92 записей. Страница существует (WebFetch 2026-12-04): Qwen/Qwen3-Reranker-0.6B, Qwen/Qwen3-Embedding-0.6B, BAAI/bge-m3, BAAI/bge-reranker-v2-m3, unsloth/Qwen3-4B-Thinking-2507-GGUF, Qwen/Qwen3-0.6B-GGUF, Qwen/Qwen2.5-0.5B-Instruct-GGUF, bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF, lytang/MiniCheck-Flan-T5-Large, katanemo/Arch-Router-1.5B.gguf, Qwen/Qwen3-Embedding-4B-GGUF, ggerganov/whisper.cpp, onnx-community/silero-vad. Остальные ModelScope ids (Qwen3-VL/Guard/ASR/TTS, Qwen2.5-Coder GGUF) — UNVERIFIED. Имена файлов на ModelScope могут отличаться от HF — не проверялось. С сервера modelscope.cn не резолвится: в цикле загрузки ВЫКЛ.
- HF repo ids: проверены по HF API в прошлой сессии (45 записей ролей HOLD, 2026-12-04) и WebFetch в этой (arch-router, math-1.5b, whisper.cpp, mt5-xlsum, qwen3-reranker-0.6b, query-expander); остальные — из карты V12, помечены `hf_verified: UNVERIFIED-this-session`.
- Прямых URL (`direct`) нет: надёжного публичного прямого источника без HF-протокола не найдено. Добавить можно в `sources.direct`; либо `NOX_EXTRA_HF_MIRRORS=https://зеркало1,...` (HF-совместимые).
- Нет источника на hf-mirror/HF -> side-load `deploy/ingest_local_models.sh`.

## Дисковая гигиена

- `deploy/disk_cleanup.sh --plan` (по умолч.; ничего не трогает) / `--apply`: Tier A (кэши, недокачки, мусор) удаляется; Tier B (веса вне hot-набора) -> sha256+`state/disk_cleanup_manifest.tsv` -> `_to_delete/` (обратимо). Припарковано: `control/approved/A8_disk_cleanup.cmd` (план), `A8b_disk_cleanup_apply.cmd` (применить после просмотра плана).
- Auto-prune: loader чистит `/dev/shm/nox_cache` после каждой модели и в конце; HF-кэш на диск не пишется (HF_HOME=/dev/shm/nox_cache).
