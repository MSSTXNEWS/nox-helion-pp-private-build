# MODEL_BANK: роль -> основная модель -> fallback (финальная вычитка 2026-12-03)

Источник истины: `deploy/model_map.json` (поля `fn_role` + `priority`: 0 = основная, дальше fallback по возрастанию; `roles.py` выбирает по ним однозначно). Репозитории проверены HF API (WebFetch); битые заменены на проверенные, прежние - в `note` с пометкой ФОЛБЭК-репо.

Статус: **диск** = уже на сервере (скрин: ядро/body, opus-35b, glm-47, qwq-32b, qwen3-30b-a3b, coder-30b, gen_fuser, GigaAM, а также flux и legal-e5 вне model_map); **качается** = в очереди dl_daemon (class disk), основная роль подхватится при появлении весов.

| Роль | Основная | Размер / квант | Fallback (по приоритету) | Статус основной |
|---|---|---|---|---|
| ядро / тело (`body`) | body | 35B-A3B MoE, UD-Q4_K_M | - | диск |
| советники / совет / каскад / контекст (`advisor`) | opus-35b | 35B-A3B, i1-Q4_K_M | glm-47, qwen3-30b-a3b, qwq-32b, qwen3-32b, mistral-small-24b, gpt-oss-20b, gemma3-12b, stewards-9b, tlite-2.1, nemotron-cascade-8b, nemotron-nano-4b, ctx-14b-1m, ctx-7b-1m | диск |
| код (`code`) | coder-30b | 30B-A3B, IQ4_XS | devstral-small-2-24b, nemotron-code-7b, qwen25-coder-7b, coder-1.5b | диск |
| свод / слияние (alias svod) (`fuser`) | gen_fuser | 3B T5, pytorch | - | диск |
| свод: ранг (`pairrank`) | pairrm | 0.4B, pytorch | - | качается |
| критик / награда (`reward`) | skywork-reward | 8B, HF | skywork-reward-small | качается |
| эмбеддинги (`embed`) | qwen3-embed-4b | 4B, Q4_K_M GGUF | bge-m3, qwen3-embed-0.6b, gte-multilingual | качается |
| реранк (`reranker`) | qwen3-reranker-4b | 4B, Q4_K_M GGUF | bge-reranker, qwen3-reranker-0.6b | качается |
| NLI противоречия (`nli`) | mdeberta-xnli | ~0.3B, HF | mdeberta-mnli-xnli | качается |
| классификатор (`classifier`) | deberta-zeroshot | ~0.2B, HF | rubert-tiny2 | качается |
| факт-чек / галлюцинации (`factcheck`) | minicheck | 0.8B Flan-T5-L, HF | bespoke-minicheck-7b, lynx-8b | качается |
| математика / рассуждение (`math`) | qwen3-4b-thinking-2507 | 4B, Q4_K_M | math-7b, math-1.5b | качается |
| guard (`guard`) | qwen3guard-4b | 4B, HF | shieldgemma-2b, qwen3guard-0.6b, llama-guard-3-1b | качается |
| анти-джейлбрейк (`jailbreak`) | prompt-guard | 86M, HF | - | качается |
| NER (`ner`) | gliner | ~0.2B, HF | - | качается |
| эмоция (`emotion`) | cedr-emotion | ~0.4B, HF | - | качается |
| зрение (`vision`) | qwen3-vl-8b | 8B, Q4_K_M (+mmproj Q8_0) | qwen-vl-7b | качается |
| судья графики (`vision_reward`) | skywork-vl-reward | 7B, HF | - | качается |
| перевод (`translation`) | hy-mt1.5-7b | 7B, Q4_K_M | nllb-600m, mt-ru-es, mt-es-ru, mt-ru-en, mt-en-ru | качается |
| draft speculative (`draft`) | draft-qwen3-0.6b | 0.6B, Q8_0 | draft-0.5b | качается |
| STT (alias voice) (`stt`) | gigaam-v3 | ~0.24B, ONNX e2e-RNNT | whisper-large-v3-turbo, qwen3-asr-0.6b, qwen3-asr-1.7b-gguf, whisper-small, faster-whisper-small | диск |
| VAD (`vad`) | silero-vad | ~2M, ONNX | - | качается |
| TTS (`tts`) | qwen3-tts-1.7b | 1.7B, HF fp16 | qwen3-tts-0.6b, kokoro-tts | качается |
| процесс-награда шагов (`prm`) | math-prm | 7B, HF | - | качается |
| mmproj-компаньоны (`mmproj`) | qwen3-vl-8b-mmproj | mmproj Q8_0 | ui-tars-1.5-7b-mmproj | качается |
| роутер (`router`) | arch-router-1.5b | 1.5B, Q4_K_M | - | качается |
| тело с MTP (эксперимент, не авто-замена) (`body_mtp`) | body-mtp | 35B-A3B + MTP, UD-Q4_K_M | - | качается |
| улучшитель запроса (`query_expand`) | query-expander-1.7b | 1.7B, q4_k_m | - | качается |
| OCR / документы (`ocr`) | paddleocr-vl-1.6 | ~1B, bf16 HF | - | качается |
| поиск кода по смыслу (`code_embed`) | coderankembed-gguf | 137M, Q8_0 | - | качается |
| сегментация (`segment`) | sam2.1-hiera-tiny | 39M, HF | - | качается |
| GUI-агент (`gui`) | ui-tars-1.5-7b | 7B, Q4_K_M | - | качается |
| суммаризатор-нано (`summarizer`) | mt5-xlsum | 0.6B, HF | - | качается |
| визуальные признаки (`visfeat`) | dinov2-small | ~22M, HF | - | качается |
| next-edit подсказки (`nextedit`) | sweep-next-edit-1.5b | 1.5B, q8_0 | - | качается |

## На диске вне model_map
- flux (рисование, ComfyUI) - см. deploy/studii/setup_flux.sh
- legal-e5 (юр. эмбеддинги) - repo в карте не указан, не выдумываю; в function_registry добавлена функция `юр_эмбеддинги`

## Решения по спорным ролям
- advisor: opus-35b > glm-47 > qwen3-30b-a3b > qwq-32b > остальные; роль advisor ведёт именно совет, остальные модели используются по имени (brain_boot advisors).
- stt: gigaam-v3 (ru, на диске) основной; whisper-large-v3-turbo - es/en; qwen3-asr-* - кандидаты без приёмки на ru/es.
- tts: qwen3-tts-1.7b (есть ru); kokoro-tts - запасной (ru не заявлен).
- factcheck: minicheck (MIT) основной; bespoke-minicheck-7b сильнее, но CC BY-NC (только некоммерчески).
- math: qwen3-4b-thinking-2507 основной (AIME25 81.3), Qwen2.5-Math 7B/1.5B - fallback.
- translation: hy-mt1.5-7b основной (лицензия Tencent HY: не ЕС/UK/Ю.Корея); opus-mt / nllb - лёгкий fallback.
- body-mtp вынесен в отдельную роль `body_mtp`: body остаётся основным, пока замер MTP на Turing не подтвердит ускорение.
- Дубль coderankembed (safetensors) свёрнут в fallback-комментарий записи coderankembed-gguf.

## Заменённые битые repo (HF API, 2026-12-03)

- mistral-small-24b: bartowski/Mistral-Small-3.2-24B-Instruct-2506-GGUF -> unsloth/Mistral-Small-3.2-24B-Instruct-2506-GGUF
- shieldgemma-2b: bartowski/shieldgemma-2b-GGUF -> QuantFactory/shieldgemma-2b-GGUF
- llama-guard-3-1b: bartowski/Llama-Guard-3-1B-GGUF -> QuantFactory/Llama-Guard-3-1B-GGUF
- whisper-small: ggml-org/whisper.cpp -> ggerganov/whisper.cpp
- nemotron-nano-4b: bartowski/nvidia_NVIDIA-Nemotron-3-Nano-4B-GGUF -> bartowski/nvidia_Nemotron-3-Nano-4B-GGUF

## Не проверено напрямую
- на диске и потому не перепроверялись: body, opus-35b, glm-47, coder-30b, qwen3-30b-a3b, qwq-32b.
