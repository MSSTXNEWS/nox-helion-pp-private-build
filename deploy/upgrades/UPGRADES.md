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
| guard | Qwen3Guard-0.6B | Qwen/Qwen3Guard-Gen-4B | существует (18.7k загрузок); числа [ПРОВЕРИТЬ] | safetensors ~8 ГБ fp16 | fp16 ок | P3 |
| роутер глубины (HOLD) | - | katanemo/Arch-Router-1.5B.gguf | точность маршрутизации [ПРОВЕРИТЬ] | Q4_K_M ~1 ГБ | GGUF нано | P2 |
| перевод | Helsinki opus-mt | tencent/HY-MT1.5-7B-GGUF | карта без чисел, ссылка на arXiv 2512.24092 [ПРОВЕРИТЬ]; ru и es поддержаны | Q4_K_M ~4.7 ГБ | GGUF | P3 |
| TTS (ru) | Kokoro | Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice | ru в списке языков; Seed-TTS WER en 1.24 (Base-1.7B); латентность 97 мс (карта) | ~3.5 ГБ fp16 | не GGUF; карта советует FA2 (опционально) - [ПРОВЕРИТЬ] sdpa на Turing | P3 |
| критик/награда | Skywork-Reward-V2-Llama-8B | оставлено | RewardBench 96.4, RB2 84.1, RM-Bench 92.8 (карта) | - | уже лучшее | - |
| факт-чек | MiniCheck-Flan-T5 | Bespoke-MiniCheck-7B (уже в map) | [ПРОВЕРИТЬ] LLM-AggreFact | - | registry обновлён | P2 |

## Новые модели для докачки (в model_map, 64 записи, +11)
qwen3-embed-4b, qwen3-reranker-4b, qwen3-vl-8b (+mmproj), whisper-large-v3-turbo, devstral-small-2-24b, qwen3-4b-thinking-2507, arch-router-1.5b, hy-mt1.5-7b, qwen3guard-4b, qwen3-tts-1.7b.

## Кандидаты, НЕ добавлены (нужна проверка)
- draft для Qwen3.6-35B-A3B: unsloth/Qwen3.5-0.8B-GGUF существует; совпадение токенайзера и работа spec-decoding на гибридной архитектуре [ПРОВЕРИТЬ]. Qwen2.5-0.5B для Qwen3.x не подходит по словарю [ПРОВЕРИТЬ].
- улучшитель запроса (HOLD): unsloth/Qwen3.5-4B-GGUF существует; готовой Promptist-модели нет.
- gpt-oss-safeguard-20b (openai, существует) как policy-guard: GGUF не проверен.
- translategemma-4b-it (google, существует, gated manual): GGUF не проверен.
- свод/слияние: gen_fuser_3b (2023) устарел, готового GGUF-замены не найдено.

## Ограничения скаута
huggingface.co напрямую недоступен (proxy 403), проверка шла через WebFetch HF API; размеры квантов, кроме Qwen3-Embedding-4B, оценочные. Google Drive канон v10 не читался.
