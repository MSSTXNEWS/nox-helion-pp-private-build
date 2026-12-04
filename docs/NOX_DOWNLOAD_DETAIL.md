# NOX HELION — ДЕТАЛЬНЫЙ СПИСОК ЗАГРУЗКИ «модель → роль → размещение» (DL-001..DL-092)

Дата: 2026-12-04 · ветка `ops-activate` · генератор `deploy/gen_download_detail.py` (роль, порт, тир берутся из `model_map.json`, `razum/roles.py`, `load_all_models.py`; статусы из `NOX_MASTER_REGISTRY.md`). Размещение по `NOX_COMPUTE_ARCHITECTURE.md`: ДИСК `/workspace/nox` = мастер всех весов; CPU = службы `nox_cpu_*` :8301-8309 и роли по вызову; RAM = только горячее <=1 ГБ; GPU = тело :8104 + GPU-тир по запросу и тяжёлые только по согласию. Источник загрузки: hf-mirror.com (запасной huggingface.co).

## СВОДКА

| Показатель | Записей | ГБ |
|---|---|---|
| Всего в каноне `model_map.json` | 92 | 282.3 (известный вес) |
| ЕСТЬ (снимок реестра: 7 ЕСТЬ + 31 ЕСТЬ*, `*` = роль ACTIVE, запись на диске не проверена; замер сервера: ~21 на месте) | 38 | n/v |
| ДОКАЧАТЬ (все) | 45 | 83.2 |
| из них авто-докачка без согласий (цепочка `nox_sequence`, слот 44/45) | 44 | 82.1 |
| из них gated (нужен доступ HF владельца): prompt-guard | 1 | 1.1 |
| ПО-СОГЛАСИЮ-тяжёлые (на диск только по слову владельца) | 8 | 134.8 |
| НЕ-НУЖНО (gpt-oss-120b, не качать) | 1 | 63.0 |
| УДАЛИТЬ: немапнутые веса на сервере (не относятся ни к одной роли) | по манифесту | ~7.1 (замер сервера; точный список = `state/cleanup_detail_manifest.tsv` после слота 45) |
| Под вопросом (резерв/устарелое, в карте -> НЕ удаляется) | 13 | n/v |

Замер сервера: всего весов 350.7 ГБ; на месте ~21, догрузить ~45; 123 ГБ ранее одобренных уже вычищены.

Проверка «всё необходимо, нет лишнего»: все 40 ролей классификатора карты (`roles.classify`) имеют модель в карте; ролей в `RULES` без записи в карте: нет. Модели без роли в карте отсутствуют по построению (каждая запись имеет роль), «лишним» может быть только вес на диске ВНЕ карты (раздел 3).

### Тело и ядро

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-001 | body | ядро/тело — тело :8104 (резидент GPU) | n/v | GPU резидент :8104 (ДИСК = мастер) | `unsloth/Qwen3.6-35B-A3B-GGUF` | ЕСТЬ |
| DL-066 | body-mtp | ядро/тело с MTP-головой (замена body для --spec-type draft-mtp) — роль body_mtp (по вызову) | 22.66 | ДИСК (веса по согласию) + GPU on-demand по согласию | `unsloth/Qwen3.6-35B-A3B-MTP-GGUF` | ПО-СОГЛАСИЮ-тяжёлая |

### Советники совета (каскад, GPU-swap / CPU по вызову)

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-002 | opus-35b | совет старший — советник каскада (llama-swap) | n/v | ДИСК + GPU по запросу (llama-swap) | `mradermacher/Huihui-Qwen3.6-35B-A3B-Claude-4.6-Opus-abliterated-i1-GGUF` | ЕСТЬ |
| DL-003 | glm-47 | совет агентный — советник каскада (llama-swap) | n/v | ДИСК + GPU по запросу (llama-swap) | `unsloth/GLM-4.7-Flash-GGUF` | ЕСТЬ |
| DL-005 | qwen3-30b-a3b | каскад — советник каскада (llama-swap) | n/v | ДИСК + GPU по запросу (llama-swap) | `unsloth/Qwen3-30B-A3B-Instruct-2507-GGUF` | ЕСТЬ |
| DL-006 | qwq-32b | дивергентный — советник каскада (llama-swap) | n/v | ДИСК + GPU по запросу (llama-swap) | `bartowski/Qwen_QwQ-32B-GGUF` | ЕСТЬ |
| DL-007 | qwen3-32b | надёжный разум — советник каскада (llama-swap) | n/v | ДИСК + GPU по запросу (llama-swap) | `bartowski/Qwen_Qwen3-32B-GGUF` | ЕСТЬ* |
| DL-008 | gpt-oss-20b | учитель глубины — советник каскада (llama-swap) | n/v | ДИСК + GPU по запросу (llama-swap) | `ggml-org/gpt-oss-20b-GGUF` | ЕСТЬ* |
| DL-009 | gemma3-12b | альтернативный взгляд — советник каскада (llama-swap) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `unsloth/gemma-3-12b-it-GGUF` | ЕСТЬ* |
| DL-010 | mistral-small-24b | учитель — советник каскада (llama-swap) | n/v | ДИСК + GPU по запросу (llama-swap) | `unsloth/Mistral-Small-3.2-24B-Instruct-2506-GGUF` | ЕСТЬ* |
| DL-011 | ctx-14b-1m | контекст-держатель — советник каскада (llama-swap) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `bartowski/Qwen2.5-14B-Instruct-1M-GGUF` | ЕСТЬ* |
| DL-012 | ctx-7b-1m | контекст лёгкий — советник каскада (llama-swap) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `bartowski/Qwen2.5-7B-Instruct-1M-GGUF` | ЕСТЬ* |
| DL-048 | nemotron-nano-4b | советник нано — советник каскада (llama-swap) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `bartowski/nvidia_Nemotron-3-Nano-4B-GGUF` | ЕСТЬ* |
| DL-049 | tlite-2.1 | RU советник — советник каскада (llama-swap) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `t-tech/T-lite-it-2.1-GGUF` | ЕСТЬ* |
| DL-050 | stewards-9b | распорядитель — советник каскада (llama-swap) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `unsloth/Qwen3.5-9B-GGUF` | ЕСТЬ* |
| DL-051 | nemotron-cascade-8b | каскад мышление — советник каскада (llama-swap) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `mradermacher/Nemotron-Cascade-8B-Thinking-GGUF` | ЕСТЬ* |
| DL-092 | gpt-oss-120b | глубокое рассуждение (канон v10: банк моделей, исторический кандидат) — советник каскада (llama-swap) | 63.00 | ДИСК + GPU по запросу (llama-swap) | `ggml-org/gpt-oss-120b-GGUF` | НЕ-НУЖНО |

### Код

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-004 | coder-30b | код старший — роль code (по вызову) | n/v | ДИСК + GPU по запросу (llama-swap) | `unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF` | ЕСТЬ |
| DL-029 | coder-1.5b | код лёгкий — роль code (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `bartowski/Qwen2.5-Coder-1.5B-Instruct-GGUF` | ЕСТЬ* |
| DL-030 | nemotron-code-7b | код-ревью — роль code (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `bartowski/nvidia_OpenCodeReasoning-Nemotron-7B-GGUF` | ЕСТЬ* |
| DL-060 | devstral-small-2-24b | код агентный SWE (SWE-bench Verified 68.0%) — роль code (по вызову) | n/v | ДИСК + GPU по запросу (llama-swap) | `unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF` | ЕСТЬ* |
| DL-072 | coderankembed-gguf | поиск кода по смыслу ОСНОВНОЙ (llama.cpp --embedding; V10E-12-05) — служба nox_cpu_code_embed :8307 | 0.15 | ДИСК + CPU-служба :8307 (mmap) | `brandtcormorant/CodeRankEmbed-Q8_0-GGUF` | ДОКАЧАТЬ |
| DL-075 | qwen25-coder-7b | код компактный, patch/diff (V10E-12-08) — роль code (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen2.5-Coder-7B-Instruct-GGUF` | ЕСТЬ* |
| DL-081 | sweep-next-edit-1.5b | next-edit подсказки (V10E-12-13) — служба nox_cpu_nextedit :8306 | 1.54 | ДИСК + CPU-служба :8306 (mmap) | `sweepai/sweep-next-edit-1.5B` | ДОКАЧАТЬ |

### Свод, ранжирование, критики, награда

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-013 | gen_fuser | свод/слияние (fallback) — роль fuser (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `llm-blender/gen_fuser_3b` | ЕСТЬ |
| DL-014 | pairrm | свод/ранг — роль pairrank (по вызову) | 1.74 | ДИСК + CPU по вызову (mmap/ONNX) | `llm-blender/PairRM` | ДОКАЧАТЬ |
| DL-015 | skywork-reward | критик/награда — роль reward (по вызову) | 15.01 | ДИСК (веса по согласию) + GPU on-demand по согласию | `Skywork/Skywork-Reward-V2-Llama-3.1-8B` | ПО-СОГЛАСИЮ-тяжёлая |
| DL-016 | skywork-reward-small | критик лёгкий — роль reward (по вызову) | 3.44 | ДИСК + CPU по вызову (mmap/ONNX) | `Skywork/Skywork-Reward-V2-Qwen3-1.7B` | ДОКАЧАТЬ |
| DL-038 | skywork-vl-reward | судья графики — роль vision_reward (по вызову) | 16.58 | ДИСК (веса по согласию) + GPU on-demand по согласию | `Skywork/Skywork-VL-Reward-7B` | ПО-СОГЛАСИЮ-тяжёлая (gated) |
| DL-053 | math-prm | процесс-награда шагов — роль prm (по вызову) | 15.26 | ДИСК (веса по согласию) + GPU on-demand по согласию | `Qwen/Qwen2.5-Math-PRM-7B` | ПО-СОГЛАСИЮ-тяжёлая |
| DL-087 | compassverifier-3b | критик/верификатор ответов каскада CompassVerifier (NX10-MX-05) — роль critic (по вызову) | 6.80 | ДИСК + CPU по вызову (mmap/ONNX) | `opencompass/CompassVerifier-3B` | ДОКАЧАТЬ |

### Память и поиск (эмбеддинги, реранк, запрос)

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-017 | bge-m3 | эмбеддинги — роль embed (по вызову) | 2.27 | ДИСК + CPU по вызову (mmap/ONNX) | `BAAI/bge-m3` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-018 | bge-reranker | реранк — роль reranker (по вызову) | 2.27 | ДИСК + CPU по вызову (mmap/ONNX) | `BAAI/bge-reranker-v2-m3` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-019 | qwen3-reranker-0.6b | реранк лёгкий — роль reranker (по вызову) | 1.19 | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen3-Reranker-0.6B` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-020 | qwen3-embed-0.6b | эмбеддинги альт — роль embed (по вызову) | 1.19 | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen3-Embedding-0.6B` | ДОКАЧАТЬ |
| DL-021 | gte-multilingual | эмбеддинги мультиязык — роль embed (по вызову) | 0.60 | ДИСК + CPU по вызову (mmap/ONNX) | `Alibaba-NLP/gte-multilingual-base` | ДОКАЧАТЬ |
| DL-054 | qwen3-embed-4b | эмбеддинги ОСНОВНОЙ (MTEB-ML 69.45 vs bge-m3 59.56) — служба nox_cpu_embed :8301 | 2.50 | ДИСК + CPU-служба :8301 (mmap) | `Qwen/Qwen3-Embedding-4B-GGUF` | ДОКАЧАТЬ |
| DL-055 | qwen3-reranker-4b | реранк ОСНОВНОЙ (MMTEB-R 72.74 vs bge-v2-m3 58.36) — служба nox_cpu_reranker :8302 | 2.50 | ДИСК + CPU-служба :8302 (mmap) | `mradermacher/Qwen3-Reranker-4B-GGUF` | ДОКАЧАТЬ |
| DL-068 | query-expander-1.7b | улучшитель запроса (lex/vec/hyde) — служба nox_cpu_query_expand :8305 | 1.28 | ДИСК + CPU-служба :8305 (mmap) | `tobil/qmd-query-expansion-1.7B-gguf` | ДОКАЧАТЬ |
| DL-084 | llmlingua2-mbert | сжатие промптов LLMLingua-2 (NX10-MX-02) — роль prompt_compress (по вызову) | 0.80 | ДИСК + CPU по вызову (mmap/ONNX) | `microsoft/llmlingua-2-bert-base-multilingual-cased-meetingbank` | ДОКАЧАТЬ |

### Проверка фактов, NLI, классификаторы, NER

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-022 | mdeberta-xnli | NLI противоречия — роль nli (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` | ЕСТЬ* |
| DL-023 | deberta-zeroshot | zero-shot классиф — роль classifier (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `MoritzLaurer/deberta-v3-base-zeroshot-v2.0` | ЕСТЬ* |
| DL-024 | minicheck | факт-чек ОСНОВНОЙ (MIT) — роль factcheck (по вызову) | 3.13 | ДИСК + CPU по вызову (mmap/ONNX) | `lytang/MiniCheck-Flan-T5-Large` | ДОКАЧАТЬ |
| DL-025 | bespoke-minicheck-7b | факт-чек сильный (только некоммерч. CC BY-NC) — роль factcheck (по вызову) | 15.48 | ДИСК (веса по согласию) + GPU on-demand по согласию | `bespokelabs/Bespoke-MiniCheck-7B` | ПО-СОГЛАСИЮ-тяжёлая |
| DL-026 | lynx-8b | галлюцинации — роль factcheck (по вызову) | 16.06 | ДИСК (веса по согласию) + GPU on-demand по согласию | `PatronusAI/Llama-3-Patronus-Lynx-8B-Instruct` | ПО-СОГЛАСИЮ-тяжёлая |
| DL-034 | gliner | NER сущности — роль ner (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `urchade/gliner_multi_pii-v1` | ЕСТЬ* |
| DL-078 | mt5-xlsum | суммаризатор-нано (V10E-12-10) — роль summarizer (по вызову) | 2.33 | ДИСК + CPU по вызову (mmap/ONNX) | `csebuetnlp/mT5_multilingual_XLSum` | ДОКАЧАТЬ |
| DL-082 | mdeberta-mnli-xnli | NLI альтернативная ревизия (V10E-12-04) — роль nli (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli` | ЕСТЬ* |
| DL-083 | gliner25-multi | NER/извлечение схем GLiNER2.5 multi (NX10-MX-01) — роль ner (по вызову) | 1.20 | ДИСК + CPU по вызову (mmap/ONNX) | `fastino/gliner2.5-multi-v1` | ЕСТЬ* |
| DL-086 | tabicl-v2-clf | табличный классификатор TabICLv2 для самооценки/исходов (NX10-MX-04) — роль tabular (по вызову) | 0.12 | ДИСК + CPU по вызову (mmap/ONNX) | `jingang/TabICL` | ДОКАЧАТЬ |
| DL-090 | protectai-rejection | проверка утверждений: детектор отказа/отклонения (канон v10, банк моде — роль factcheck (по вызову) | 0.35 | ДИСК + CPU по вызову (mmap/ONNX) | `protectai/distilroberta-base-rejection-v1` | ДОКАЧАТЬ |

### Безопасность (guard, анти-джейлбрейк)

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-031 | shieldgemma-2b | guard — роль guard (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `QuantFactory/shieldgemma-2b-GGUF` | ЕСТЬ* |
| DL-032 | llama-guard-3-1b | guard альт — роль guard (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `QuantFactory/Llama-Guard-3-1B-GGUF` | ЕСТЬ* |
| DL-033 | prompt-guard | анти-джейлбрейк — роль jailbreak (по вызову) | 1.10 | ДИСК + CPU по вызову (mmap/ONNX) | `meta-llama/Llama-Prompt-Guard-2-86M` | ДОКАЧАТЬ (gated: доступ HF владельца) |
| DL-052 | qwen3guard-0.6b | guard 3 запрета — роль guard (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen3Guard-Gen-0.6B` | ЕСТЬ*; резерв/устар. (под вопросом, не удаляется) |
| DL-064 | qwen3guard-4b | guard 3 запрета сильный — роль guard (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen3Guard-Gen-4B` | ЕСТЬ* |

### Математика и рассуждение

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-027 | math-1.5b | математика — роль math (по вызову) | 0.99 | ДИСК + CPU по вызову (mmap/ONNX) | `bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-028 | math-7b | математика сильная — роль math (по вызову) | 4.68 | ДИСК + CPU по вызову (mmap/ONNX) | `bartowski/Qwen2.5-Math-7B-Instruct-GGUF` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-061 | qwen3-4b-thinking-2507 | математика/рассуждение нано (AIME25 81.3) — служба nox_cpu_math :8303 | 2.50 | ДИСК + CPU-служба :8303 (mmap) | `unsloth/Qwen3-4B-Thinking-2507-GGUF` | ДОКАЧАТЬ |

### Эмоция

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-035 | cedr-emotion | эмоция собеседника — роль emotion (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `fyaronskiy/ruRoberta-large-ru-go-emotions` | ЕСТЬ* |
| DL-036 | rubert-tiny2 | ru классификатор — роль classifier (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `cointegrated/rubert-tiny2` | ЕСТЬ* |

### Перевод

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-039 | mt-ru-es | перевод RU->ES — роль translation (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `Helsinki-NLP/opus-mt-ru-es` | ЕСТЬ* |
| DL-040 | mt-es-ru | перевод ES->RU — роль translation (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `Helsinki-NLP/opus-mt-es-ru` | ЕСТЬ* |
| DL-041 | mt-ru-en | перевод RU->EN — роль translation (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `Helsinki-NLP/opus-mt-ru-en` | ЕСТЬ* |
| DL-042 | mt-en-ru | перевод EN->RU — роль translation (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `Helsinki-NLP/opus-mt-en-ru` | ЕСТЬ* |
| DL-043 | nllb-600m | перевод мультиязык — роль translation (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `facebook/nllb-200-distilled-600M` | ЕСТЬ*; резерв/устар. (под вопросом, не удаляется) |
| DL-063 | hy-mt1.5-7b | перевод сильный RU/ES/EN — роль translation (по вызову) | n/v | ДИСК + CPU по вызову (mmap/ONNX) | `tencent/HY-MT1.5-7B-GGUF` | ЕСТЬ* |

### Голос (STT, TTS, VAD)

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-045 | whisper-small | STT распознавание — роль stt (по вызову) | 0.49 | ДИСК + CPU по вызову (mmap/ONNX) | `ggerganov/whisper.cpp` | ДОКАЧАТЬ |
| DL-046 | silero-vad | VAD активность голоса — служба nox_cpu_vad :8309 | 0.00 | ДИСК + RAM (горячее <=1 ГБ) + CPU :8309 | `onnx-community/silero-vad` | ДОКАЧАТЬ |
| DL-047 | kokoro-tts | TTS синтез — роль tts (по вызову) | 0.45 | ДИСК + CPU по вызову (mmap/ONNX) | `onnx-community/Kokoro-82M-v1.0-ONNX` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-058 | whisper-large-v3-turbo | STT мультиязык (es/en) вторая после gigaam-v3 (809M, 4 decoder-слоя) — роль stt (по вызову) | 0.57 | ДИСК + CPU по вызову (mmap/ONNX) | `ggerganov/whisper.cpp` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-059 | gigaam-v3 | STT ru ОСНОВНОЙ (Conformer 220-240M, onnx-asr) — роль stt (по вызову) | 1.12 | ДИСК + CPU по вызову (mmap/ONNX) | `istupakov/gigaam-v3-onnx` | ДОКАЧАТЬ |
| DL-065 | qwen3-tts-1.7b | TTS с русским (fp16/sdpa, без FA2) — роль tts (по вызову) | 4.52 | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` | ДОКАЧАТЬ |
| DL-070 | qwen3-asr-0.6b | ASR RU/ES кандидат (V10E-12-02) — роль stt (по вызову) | 1.88 | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen3-ASR-0.6B` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-071 | qwen3-asr-1.7b-gguf | ASR GGUF (llama.cpp) для Turing — роль stt (по вызову) | 2.52 | ДИСК + CPU по вызову (mmap/ONNX) | `ggml-org/Qwen3-ASR-1.7B-GGUF` | ДОКАЧАТЬ |
| DL-074 | qwen3-tts-0.6b | TTS малый, готовые голоса (V10E-12-07) — роль tts (по вызову) | 2.49 | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-079 | faster-whisper-small | STT CPU INT8 (V10E-12-11) — роль stt (по вызову) | 0.49 | ДИСК + CPU по вызову (mmap/ONNX) | `Systran/faster-whisper-small` | ДОКАЧАТЬ |
| DL-089 | chatterbox-mtl | голос Chatterbox Multilingual V3 (NX10-MX-07), только после слепого ср — роль tts (по вызову) | 3.40 | ДИСК + CPU по вызову (mmap/ONNX) | `ResembleAI/chatterbox` | ДОКАЧАТЬ |

### Зрение (VL, OCR, GUI, признаки, сегментация)

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-037 | qwen-vl-7b | зрение — роль vision (по вызову) | 4.68 | ДИСК + CPU по вызову (mmap/ONNX) | `ggml-org/Qwen2.5-VL-7B-Instruct-GGUF` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-056 | qwen3-vl-8b | зрение ОСНОВНОЕ (замена Qwen2.5-VL) — служба nox_cpu_vision :8308 | 5.03 | ДИСК + CPU-служба :8308 (mmap) | `Qwen/Qwen3-VL-8B-Instruct-GGUF` | ДОКАЧАТЬ |
| DL-057 | qwen3-vl-8b-mmproj | зрение mmproj — роль mmproj (по вызову) | 0.75 | ДИСК + CPU по вызову (mmap/ONNX) | `Qwen/Qwen3-VL-8B-Instruct-GGUF` | ДОКАЧАТЬ |
| DL-069 | paddleocr-vl-1.6 | OCR/таблицы/печати (V10E-12-01) — роль ocr (по вызову) | 1.92 | ДИСК + CPU по вызову (mmap/ONNX) | `PaddlePaddle/PaddleOCR-VL-1.6` | ДОКАЧАТЬ |
| DL-073 | sam2.1-hiera-tiny | маска/трекинг объекта (V10E-12-06) — роль segment (по вызову) | 0.16 | ДИСК + CPU по вызову (mmap/ONNX) | `facebook/sam2.1-hiera-tiny` | ДОКАЧАТЬ |
| DL-076 | ui-tars-1.5-7b | понимание GUI, координаты контрола (V10E-12-09) — роль gui (по вызову) | 4.68 | ДИСК + CPU по вызову (mmap/ONNX) | `mradermacher/UI-TARS-1.5-7B-GGUF` | ДОКАЧАТЬ |
| DL-077 | ui-tars-1.5-7b-mmproj | mmproj для ui-tars-1.5-7b — роль mmproj (по вызову) | 0.86 | ДИСК + CPU по вызову (mmap/ONNX) | `mradermacher/UI-TARS-1.5-7B-GGUF` | ДОКАЧАТЬ |
| DL-080 | dinov2-small | визуальные признаки/дедуп кадров (V10E-12-12) — роль visfeat (по вызову) | 0.09 | ДИСК + CPU по вызову (mmap/ONNX) | `facebook/dinov2-small` | ДОКАЧАТЬ |
| DL-085 | siglip2-base | зрение: эмбеддинги изображение-текст SigLIP2 (NX10-MX-03) — роль visfeat (по вызову) | 1.60 | ДИСК + CPU по вызову (mmap/ONNX) | `google/siglip2-base-patch16-224` | ДОКАЧАТЬ |

### Диффузия и генерация звука (GPU по согласию)

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-088 | flux2-klein-4b | рисование FLUX.2 klein 4B (NX10-MX-06), GPU по запросу — роль image_gen (по вызову) | 23.70 | ДИСК (веса по согласию) + GPU on-demand по согласию | `black-forest-labs/FLUX.2-klein-4B` | ПО-СОГЛАСИЮ-тяжёлая |
| DL-091 | ace-step-1.5 | звук/музыка ACE-Step-1.5 (канон: допол. 03.12 §3, по запросу на GPU) — роль audio_gen (по вызову) | 10.10 | ДИСК (веса по согласию) + GPU on-demand по согласию | `ACE-Step/Ace-Step1.5` | ПО-СОГЛАСИЮ-тяжёлая |

### Роутер и draft (ускорение)

| ID | Модель | РОЛЬ (зачем / сервис, порт) | ГБ | Размещение | Источник (HF-репо через hf-mirror.com) | Статус |
|---|---|---|---|---|---|---|
| DL-044 | draft-0.5b | draft speculative (устар.) — файл-черновик для -md (службы нет) | 0.40 | ДИСК + CPU по вызову (mmap/ONNX) | `bartowski/Qwen2.5-0.5B-Instruct-GGUF` | ДОКАЧАТЬ; резерв/устар. (под вопросом, не удаляется) |
| DL-062 | arch-router-1.5b | роутер глубины/маршрутов (заполняет HOLD) — служба nox_cpu_router :8304 | 0.99 | ДИСК + CPU-служба :8304 (mmap) | `katanemo/Arch-Router-1.5B.gguf` | ДОКАЧАТЬ |
| DL-067 | draft-qwen3-0.6b | draft для dense Qwen3-32B/Qwen3-14B (-md) — файл-черновик для -md (службы нет) | 0.64 | ДИСК + CPU по вызову (mmap/ONNX) | `unsloth/Qwen3-0.6B-GGUF` | ДОКАЧАТЬ |

## 2. Дубли и устаревшее по ролям (только из карты; НЕ удаляется автоматически)

| Роль | Основная (по priority/PREF roles.py) | Резерв/устар. |
|---|---|---|
| draft | draft-qwen3-0.6b | draft-0.5b |
| embed | qwen3-embed-4b | bge-m3 |
| guard | qwen3guard-4b | qwen3guard-0.6b |
| math | qwen3-4b-thinking-2507 | math-1.5b, math-7b |
| reranker | qwen3-reranker-4b | bge-reranker, qwen3-reranker-0.6b |
| stt | gigaam-v3 | whisper-large-v3-turbo, qwen3-asr-0.6b |
| translation | hy-mt1.5-7b | nllb-600m |
| tts | qwen3-tts-1.7b | kokoro-tts, qwen3-tts-0.6b |
| vision | qwen3-vl-8b | qwen-vl-7b |

Резерв остаётся: роль без него теряет откат. Удаление резерва только по слову владельца.

## 3. Чистка (слот 45, `deploy/nox_cleanup_detail.py`)

- Кандидат на удаление = вес в `$R/models`, который НЕ принадлежит ни одной записи `model_map.json` (по папке `path`), НЕ упомянут в конфигах (`serve/*.yaml`, supervisor, `state/*.json`), НЕ открыт процессом, не моложе 2 ч, нет недокачки рядом, не обучение/чекпойнт, не CORE-имя (body, opus, glm, coder, qwen3*, qwq, gpt-oss, gemma3, mistral-small, stewards, nemotron, tlite, silero).
- Сначала манифест `state/cleanup_detail_manifest.tsv` (путь, размер, sha256, класс DEL/QUESTION, причина, дубль-чего), затем удаление только строк DEL с повторной сверкой размер+mtime+sha256+не открыт. Лимит 25 ГБ: больше -> ничего не удаляется. Сомнение -> QUESTION (не удаляется).
- Отчёт: `control_reports/cleanup_detail.txt`.

## 4. Докачка по архитектуре (цепочка `deploy/nox_sequence.py`, этап 2)

- Фаза 2a (CPU-роли) покрывает записей ДОКАЧАТЬ: 44 из 45 без gated (82.1 ГБ). Не покрыты авто-фазой: prompt-guard.
- Исправлено в слоте 45: прежняя цепочка в фазе 2b тянула body-mtp (22.7 ГБ), а в 2c — HEAVY, нужные мапнутым ролям (math-prm, skywork-vl-reward, flux2-klein-4b, ace-step-1.5), то есть тяжёлые без согласия. Теперь HEAVY + body-mtp + gated + gpt-oss-120b качаются ТОЛЬКО если владелец записал разрешение в `state/owner_consent.json` (`{"heavy": true, "gated": true, "names": [...]}`); без файла они в `NOX_LOAD_SKIP` и в GPU-реестр не попадают.
- Пол диска `NOX_DL_FLOOR_GB=12`, сторож стоп при свободном < 10 ГБ; тело :8104 и обучение не затрагиваются.

