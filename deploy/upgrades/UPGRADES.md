# NOX UPGRADES (скаут, 2026-12-03)
Железо: Quadro RTX 8000 48 ГБ, sm_75 (без FA2/bf16), 128 ГБ RAM. Проверка существования repo: HF API через WebFetch 2026-12-03. Старые модели остаются в map как fallback. Обучение не включено.

| Функция | Было | Предложено (repo) | Бенчмарк (источник) | Размер/квант | Почему под sm_75 | Pareto |
|---|---|---|---|---|---|---|
| эмбеддинги | bge-m3 | Qwen/Qwen3-Embedding-4B-GGUF | MTEB-ML mean 69.45 vs bge-m3 59.56 (карта Qwen3-Embedding-4B-GGUF) | Q4_K_M 2.5 ГБ | GGUF, llama.cpp --embedding, FA2 не нужен | P1 |
| реранк | bge-reranker-v2-m3 | mradermacher/Qwen3-Reranker-4B-GGUF | MMTEB-R 72.74 vs 58.36, MTEB-R 69.76 vs 57.03, MTEB-Code 81.20 vs 41.38 (карта Qwen3-Reranker-4B) | Q4_K_M ~2.5 ГБ | GGUF | P1 |
| зрение | Qwen2.5-VL-7B | Qwen/Qwen3-VL-8B-Instruct-GGUF + mmproj Q8_0 | числа MMMU/DocVQA на карте только картинками [ПРОВЕРИТЬ] | Q4_K_M ~5 ГБ | GGUF+mmproj | P2 |
| STT | whisper-small | ggerganov/whisper.cpp large-v3-turbo-q5_0 | HF open-asr-leaderboard mean WER 7.83, RTFx 200 (карта openai/whisper-large-v3-turbo); ru WER [ПРОВЕРИТЬ] | q5_0 ~0.6 ГБ | whisper.cpp, 4 декодер-слоя | P1 |
| код агентный | Qwen3-Coder-30B | unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF (добавка) | SWE-bench Verified 68.0% (карта mistralai/Devstral-Small-2); у Qwen3-Coder-30B на карте нет [ПРОВЕРИТЬ] | Q4_K_M ~14 ГБ | GGUF, влезает | P2 |
| математика | Qwen2.5-Math-1.5B | unsloth/Qwen3-4B-Thinking-2507-GGUF | AIME25 81.3, HMMT25 55.5, GPQA 65.8, LCB 55.2 (карта Qwen3-4B-Thinking-2507) | Q4_K_M ~2.5 ГБ | GGUF, нано | P1 |
| guard | Qwen3Guard-0.6B | Qwen/Qwen3Guard-Gen-4B | ПОДТВЕРЖДЕНО: arXiv 2510.14276 strict F1 prompt ru 90.7 / es 87.5, response ru 79.0 / es 79.0; apache-2.0 | safetensors ~8 ГБ fp16 | fp16 ок | P3 |
| роутер глубины | - | katanemo/Arch-Router-1.5B.gguf | ПОДТВЕРЖДЕНО: overall 93.17 vs GPT-4o 89.74, Claude-sonnet-3.7 92.79 (arXiv 2506.16655 Tab.1; датасет доменов/действий, не глубины; лиц. katanemo-research) | Q4_K_M ~1 ГБ | GGUF нано | P2 |
| перевод | Helsinki opus-mt | tencent/HY-MT1.5-7B-GGUF | ПОДТВЕРЖДЕНО: arXiv 2512.24092 XCOMET FLORES EN<->XX 0.9093, WMT25 0.6159 (>Gemini 3.0 Pro 0.5505); ru и es в списке карты; чисел по парам нет; лицензия License.txt [ПРОВЕРИТЬ] | Q4_K_M ~4.7 ГБ | GGUF | P3 |
| TTS (ru) | Kokoro | Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice | ru в списке языков; Seed-TTS WER en 1.24 (Base-1.7B); латентность 97 мс (карта) | ~3.5 ГБ fp16 | не GGUF; карта советует FA2 (опционально) - [ПРОВЕРИТЬ] sdpa на Turing | P3 |
| критик/награда | Skywork-Reward-V2-Llama-8B | оставлено | RewardBench 96.4, RB2 84.1, RM-Bench 92.8 (карта) | - | уже лучшее | - |
| факт-чек | MiniCheck-Flan-T5 | Bespoke-MiniCheck-7B (уже в map) | [ПРОВЕРИТЬ] LLM-AggreFact | - | registry обновлён | P2 |

## Новые модели для докачки (в model_map, 64 записи, +11)
qwen3-embed-4b, qwen3-reranker-4b, qwen3-vl-8b (+mmproj), whisper-large-v3-turbo, devstral-small-2-24b, qwen3-4b-thinking-2507, arch-router-1.5b, hy-mt1.5-7b, qwen3guard-4b, qwen3-tts-1.7b.

## Заход 2 (2026-12-03)

### Свод/слияние - top-3, выбор
1. **MoA-агрегатор на своей модели (ВЫБОР)**: промпт Aggregate-and-Synthesize (arXiv 2406.04692 Tab.1), агрегатор Qwen3-30B-A3B-Instruct-2507 (уже в map, "каскад"), финальный ранг Skywork-Reward. Бенчмарк статьи: AlpacaEval 2.0 LC 65.1% vs GPT-4o 57.5%; на наших моделях не мерено [ПРОВЕРИТЬ]. Докачки нет.
2. gen_fuser_3b (fallback): T5-3B pytorch, правка 2023-05, 19 загрузок, не GGUF, карты нет - устарел.
3. FusionFactory (arXiv 2507.10540, код Oulab-uiuc/FusionFactory): thought-level шаблоны +12.7% (малые) / +4.8% (средние) к zero-shot, model-level слабее. Весов не найдено - как идея, не как модель.
Отклонено: SpecFuse (arXiv 2412.07380; training-free, лучше MoA/PairRank на их тесте, но "will release code" - кода нет).
Замечание: на их тесте open-domain IR MoA почти не лучше лучшей одиночной (RougeL 25.47 vs 25.57) - свод мерить на наших задачах.

### Улучшитель запроса
tobil/qmd-query-expansion-1.7B-gguf (добавлен): MIT, 94.5k загрузок, Qwen3-1.7B, SFT+GRPO, выход lex/vec/hyde, q4_k_m 1.28 ГБ; self-eval 92.0% на 31 запросе (слабый бенчмарк). Только en по карте - ru/es [ПРОВЕРИТЬ], для них fallback: нано-LLM с промптом. Отклонён: s-emanuilov/query-expansion-Qwen2.5-7B-GGUF (Apache-2.0, 4.68 ГБ Q4_K_M, без метрик и языков).

### Верификация заход-1
- Arch-Router-1.5B: ПОДТВЕРЖДЕНО (см. таблицу). Оговорка: роутинг по политикам доменов/действий; "глубину" задавать как политики.
- HY-MT1.5-7B: ПОДТВЕРЖДЕНО ru+es; Q4_K_M 4.62 ГБ; рекомендуемые temp 0.7 top_k 20 top_p 0.6 rep 1.05; лицензия не проверена.
- Qwen3Guard-Gen-4B: ПОДТВЕРЖДЕНО цифрами (см. таблицу); 0.6B: ru 85.7 / es 85.3, 8B: ru 91.9 / es 88.9.
- draft Qwen3.6-35B-A3B: токенайзер ПОДТВЕРЖДЕН (vocab_size 248320 у Qwen3.5-0.8B и Qwen3.6-35B). НО обе - гибрид Gated DeltaNet; draft-модель на гибриде требует checkpoint/restore (llama.cpp PR #19493, merge не подтверждён), на RTX 3090 Qwen3.6-35B-A3B выигрыша не было (135.7 t/s база vs 116-133). Лучше: встроенный MTP (mtp_num_hidden_layers=1), GGUF unsloth/Qwen3.6-35B-A3B-MTP-GGUF существует, PR #22673 merged. Добавлено body-mtp. Для dense Qwen3-32B: Qwen3-0.6B (vocab 151936 совпадает), добавлено draft-qwen3-0.6b. Qwen2.5-0.5B оставлен как fallback. На Turing замер [ПРОВЕРИТЬ].

### Остаются [ПРОВЕРИТЬ]
VL-8B числа, whisper ru WER, Devstral vs Coder-30B, Qwen3-TTS sdpa на Turing, MiniCheck LLM-AggreFact, MoA на наших моделях, query-expander ru/es, лицензии Arch-Router и HY-MT, MTP-скорость на RTX 8000, gpt-oss-safeguard/translategemma GGUF.

### Топ-приоритеты
P1: MTP (body-mtp) + флаги из SPEEDUPS.md; MoA-свод. P2: query-expander, Arch-Router. P3: draft-qwen3-0.6b для dense 32B.

## Ограничения скаута
huggingface.co напрямую недоступен (proxy 403), проверка шла через WebFetch HF API; размеры квантов, кроме Qwen3-Embedding-4B, оценочные. Google Drive канон v10 не читался.

## Заход 3 (2026-12-03)

### Закрытые роли
Непокрытых HOLD в function_registry нет (роутер, свод, улучшитель закрыты в заходах 1-2). Коды "калибровка", "хранитель_голоса" - логика, модель не нужна. Новое: **stt ru** - GigaAM-v3 (istupakov/gigaam-v3-onnx, MIT, 220-240M). WER ru (карта ai-sage/GigaAM-v3): avg RNNT 8.4 / CTC 9.2 vs Whisper-large-v3 25.1; Open 2.6 vs 12.0, Golos Farfield 3.9 vs 16.7, Callcenter 9.5 vs 23.9, Natural Speech 6.9 vs 13.6. Оговорка: сравнение с large-v3, не turbo; whisper-turbo ru WER отдельно не найден [ПРОВЕРИТЬ]. Вывод: ru -> GigaAM e2e-RNNT, остальное -> whisper turbo.

### Верификация [ПРОВЕРИТЬ] из заходов 1-2
| Пункт | Итог | Источник |
|---|---|---|
| Qwen3-VL-8B числа | ПОДТВЕРЖДЕНО: MMMU 69.6, MathVista 77.2, DocVQA 96.1, OCRBench 896, ChartQA 89.6 vs Qwen2.5-VL-7B 58.6/68.2/95.7/864/87.3 (текст извлечён WebFetch из PDF, перепроверить глазами) | arXiv 2511.21631 Table 4; карта Qwen2.5-VL-7B |
| whisper ru vs GigaAM | GigaAM-v3 лучше (см. выше); whisper turbo ru WER [ПРОВЕРИТЬ] | карта ai-sage/GigaAM-v3 |
| Devstral vs Coder-30B | Devstral Small 2: 68.0 (Apache-2.0); у Coder-30B-A3B первичного SWE-bench нет - сравнение НЕ подтверждено, [ПРОВЕРИТЬ]; Devstral остаётся добавкой | mistral.ai/news/devstral-2-vibe-cli; карта Qwen3-Coder-30B |
| MiniCheck | LLM-AggreFact цифры только на картинках [ПРОВЕРИТЬ]. НОВОЕ: Bespoke-MiniCheck-7B = CC BY-NC 4.0 (некоммерч.), en-only, GGUF нет; Flan-T5-Large = MIT | карты HF |
| Arch-Router лицензия | LICENSE = DigitalOcean Community License: коммерция только по отдельной лицензии. Для коммерческого NOX - риск | LICENSE в katanemo/Arch-Router-1.5B.gguf |
| HY-MT лицензия | Tencent HY Community: не действует в ЕС/UK/Ю.Корея; >100M MAU - запрос лицензии; нельзя использовать выходы для улучшения других моделей (не для синтетики обучения!) | License.txt в tencent/HY-MT1.5-7B-GGUF |
| Qwen3-TTS ru | ru в 10 языках, WER 3.212 (колонки неоднозначны); русского пресет-спикера нет; sdpa на Turing - [ПРОВЕРИТЬ] замером. F5-TTS_RUSSIAN - CC BY-NC | карта Qwen3-TTS-CustomVoice; HF API |

### Кванты (диск/VRAM)
Размеры по HF tree (GB): Qwen3.6-35B-A3B UD-IQ4_XS 17.73 / UD-Q4_K_M 22.13 / UD-Q4_K_XL 22.36 / UD-Q5_K_M 26.46; Coder-30B IQ4_XS 16.38 / UD-Q4_K_XL 17.67 / Q4_K_M 18.56 / Q5_K_M 21.73; Embedding-4B Q4_K_M 2.50 / Q8_0 4.28.
- Тело Qwen3.6-35B: оставить UD-Q4_K_M. IQ4_XS экономит 4.4 ГБ, но KLD заметно хуже (замер Unsloth на Qwen3.5-35B-A3B: UD-Q4_K_XL mean KLD 0.0137, Q4_K_M 0.0192, bartowski IQ4_XS 0.0234; unsloth.ai/docs/models/qwen3.5/gguf-benchmarks, для 3.6 не мерено). UD-Q4_K_XL (+0.23 ГБ) - чуть лучше, но body-mtp завязан на UD-Q4_K_M, менять не нужно.
- Coder-30B: IQ4_XS уже самый маленький; при 48 ГБ можно поднять до UD-Q4_K_XL (+1.3 ГБ, ниже KLD по аналогии с выше, на Coder не мерено [ПРОВЕРИТЬ]). Экономии диска нет - это апгрейд качества.
- Эмбеддинги/реранк: Q4_K_M оставить. Статья (arXiv 2609.16391, fake-quant W4 g16, не K-кванты): Qwen3-Emb-0.6B retention W4 100.4%, W8 99.8%, но пересечение top-10 при W4 0.796 (W8 0.967) - для порядка выдачи Q8_0 (+1.8 ГБ) надёжнее; ресурсов хватает, решение: Q8_0 для embed-4b, если реранк-цепочка чувствительна. [ПРОВЕРИТЬ] на своём корпусе.
- Остальное (gemma3-12b, mistral-small, QwQ, qwen3-32b Q4_K_M): данных для снижения/повышения нет, оставлено.

### Топ-приоритеты захода 3
P1: GigaAM-v3 для ru STT; решение по лицензиям (Arch-Router коммерция, Bespoke-MiniCheck NC, HY-MT запрет на синтетику) до включения в обучение. P2: Coder UD-Q4_K_XL, Q8_0 для embed. P3: серверинг - ничего не менять (llama.cpp).
