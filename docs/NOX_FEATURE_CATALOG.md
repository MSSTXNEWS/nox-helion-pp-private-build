# NOX HELION — КАТАЛОГ ФИЧ (docs/NOX_FEATURE_CATALOG.md)

Железо: 1x Quadro RTX 8000 48 ГБ (sm_75, без пакета flash-attn), свободно ~14.6 ГБ VRAM, ~128 ГБ RAM. Правило: новое ставим на CPU/RAM; GPU не трогаем.
Снимок 2026-12-04. Проверка: **PKG** = пакет найден в реестре PyPI/npm, owner/name и лицензия взяты из метаданных реестра; **GH** = страница github.com открыта (существует, лицензия, без признаков архива); **репо** = лежит в нашем репозитории; **UNVERIFIED** = не подтверждено в этом прогоне.
Версии в реестрах на 2026-12-04: mermaid 12.4.1, echarts 6.1.0, marked 18.4.0, dompurify 3.5.1, katex 0.19.1, flashrank 0.2.10, bm25s 0.3.17, faster-whisper 1.2.1, onnx-asr 0.12.0, sherpa-onnx 2.0.3.
Pareto: **P0** = безопасно ставит `deploy/integrate_features_P0.sh` или `load_all_models.sh` (pip/npm, CPU, флаги, тонкие адаптеры; 0 VRAM); **P1** = нужна сборка/решение владельца/правка кода; **P2** = нужен VRAM, тяжёлые зависимости или сомнительная польза.
Ограничения: GitHub API закрыт из песочницы (403), поэтому звёзды и даты коммитов не собирались; лицензии с оговорками уточнить перед включением (Piper — GPL-3, только отдельным процессом; SearXNG — AGPL, только отдельным процессом; веса моделей имеют свои лицензии).

## Что делает P0-скрипт (и чего не делает)
- Ставит в изолированный `feature_venv` (живой venv не трогает): flashrank, bm25s, faster-whisper, piper-tts, sqlite-vec, trafilatura, markitdown, ddgs, model2vec, onnx-asr, sherpa-onnx, kokoro-onnx, lingua-language-detector, json-repair, diskcache, fastembed, rerankers.
- Качает npm-витрину (katex, highlight.js, markmap, graphviz-wasm, cytoscape, svg-pan-zoom, vad-web, mermaid, marked, dompurify) в `features/web/vendor_candidates/` с проверкой sha512 integrity; в web-live/webserve не копирует, не исполняет.
- Поднимает CPU-службы реранка :8861 и голоса :8862 (свои pid; существующие не трогает), локальный оверлей echarts/карточек (с бэкапом index.html), флаги `ops/features.env`, пробу флагов llama-server. `NOX_ILLUSTRATE` не меняется; sha `illustrate.py` сверяется до/после.
- Ничего не удаляет, не обучает, ключей не использует; недоступная сеть = SKIP+лог.

## Каталог (66 позиций)

| # | область | фича | repo | лицензия | проверка | что даёт | цена на нашем железе | подходит (sm_75/CPU/сеть) | интеграция | ранг |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | СКОРОСТЬ | llama.cpp server: prompt/KV cache | ggml-org/llama.cpp | MIT | GH | cache_prompt, --cache-reuse N, --slot-save-path (сохранить/восстановить KV), n-gram lookup, -md draft, MTP, KV q8 | 0 доп. VRAM (KV q8 даёт минус) | sm_75 ок (свои CUDA-FA ядра, не пакет flash-attn) [замер] | P0 пишет ops/llama_speed_flags_available.txt; флаги в конфиг тела — решение владельца | P0 (проба) / P1 (применить) |
| 2 | СКОРОСТЬ | nox_boost.pmap параллельные советники | (в репо) deploy/razum/nox_boost.py | свой | репо | параллельные вызовы советников через gateway :8793 вместо последовательных | 0 VRAM, CPU-потоки | любой | source ops/features.env (NOX_PARALLEL=1); 1 строка в smart_chat | P0 |
| 3 | СКОРОСТЬ | Стриминг SSE + ранние токены | (в репо) NOX_STREAM | свой | репо | уже включён (P0 perf) | 0 | любой | оставить =1 | P0 (есть) |
| 4 | СКОРОСТЬ | ik_llama.cpp | ikawrakow/ik_llama.cpp | MIT | GH | форк: быстрый CPU/гибридный MoE (A3B на RAM), расширенные кванты | сборка с нуля; CPU/RAM | CPU ок; sm_75 [замер] | отдельный бинарь на другом порту для CPU-советников; тело не заменяет | P1 |
| 5 | СКОРОСТЬ | LiteLLM gateway | BerriAI/litellm | MIT | PKG | ретраи, fallback, таймауты, единый OpenAI-API к llama-server/CPU | CPU ~200 МБ RAM | любой | альтернатива сломанному llama-swap, рядом с gateway :8793 | P1 |
| 6 | СКОРОСТЬ | Спекулятивное декодирование EAGLE | SafeAILab/EAGLE | Apache-2.0 | GH | ускорение генерации x2-3 на HF-стеке | нужен GPU + обучение драфта (обучение запрещено) | sm_75 без FA хуже | не для GGUF-стека; брать MTP/-md из llama.cpp | P2 |
| 7 | СКОРОСТЬ | BitNet (1-bit CPU) | microsoft/BitNet | MIT | GH | CPU-инференс 1.58-bit моделей | CPU/RAM | CPU | только если появится нужная модель | P2 |
| 8 | СКОРОСТЬ | vLLM | vllm-project/vllm | Apache-2.0 | GH | батчинг/paged KV | жрёт VRAM (свободно 14.6 ГБ) | Turing ограниченно | не при текущем VRAM | P2 |
| 9 | СКОРОСТЬ | LMCache / SGLang / Medusa / Lookahead / PowerInfer | LMCache/LMCache, sgl-project/sglang, FasterDecoding/Medusa, hao-ai-lab/LookaheadDecoding, SJTU-IPADS/PowerInfer | ? | UNVERIFIED | KV-офлоад, radix-кэш, мульти-голова драфт | GPU / ломают стек llama.cpp | ? | не проверялись в этом прогоне | P2 |
| 10 | RAG | FlashRank (ONNX-реранкер) | PrithivirajDamodaran/FlashRank | Apache-2.0 | PKG | реранк 30-170 МБ, CPU, без torch | 0 VRAM; ~0.2 ГБ RAM | CPU | rerank_svc :8861 (P0), nox_boost.rerank | P0 |
| 11 | RAG | bm25s | xhluca/bm25s | MIT | PKG | быстрый лексический поиск (гибрид с вектором) | CPU | CPU | pip в feature_venv (P0); гибрид BM25+вектор в recall | P0 |
| 12 | RAG | sqlite-vec | asg017/sqlite-vec | MIT/Apache-2.0 | PKG (owner/repo в метаданных PyPI не указан: owner UNVERIFIED) | векторы в SQLite для памяти M0-M7 | CPU | CPU | pip (P0); recall поверх эмбед-службы :8301 | P0 |
| 13 | RAG | rerankers (единый API) | AnswerDotAI/rerankers | Apache-2.0 | PKG | подмена реранкеров одним кодом | CPU | CPU | pip (P0) | P0 |
| 14 | RAG | fastembed | qdrant/fastembed | Apache-2.0 | PKG | ONNX CPU эмбеддинги/sparse/реранк без torch | CPU | CPU | pip (P0); запасной путь к :8301 | P0 |
| 15 | RAG | model2vec | MinishLab/model2vec | MIT | PKG | статические эмбеддинги, в сотни раз быстрее, 8-30 МБ | CPU | CPU | pip (P0); дедуп/кластеры | P0 |
| 16 | RAG | trafilatura | adbar/trafilatura | Apache-2.0 | PKG | чистый текст страниц для RAG/поиска | CPU | нужна сеть | pip (P0) | P0 |
| 17 | RAG | markitdown | microsoft/markitdown | MIT | PKG | PDF/DOCX/PPTX/HTML -> markdown | CPU | CPU | pip (P0); загрузка файлов в чат | P0 |
| 18 | RAG | ddgs (веб-поиск) | deedy5/ddgs | MIT | PKG | поиск без ключей | CPU | нужна сеть сервера | pip (P0); tool search для тела | P0 |
| 19 | RAG | SearXNG (self-host) | searxng/searxng | AGPL-3.0 | GH | метапоиск своим инстансом | CPU | нужна сеть | отдельный процесс (AGPL — не линковать в код NOX) | P1 |
| 20 | RAG | Docling / marker (сложные PDF) | docling-project/docling; datalab-to/marker | MIT; Apache-2.0 (код; веса отдельно) | PKG | таблицы/формулы/OCR из PDF | torch + модели 1-3 ГБ; CPU медленно | CPU | отдельный venv, по вызову | P1 |
| 21 | RAG | crawl4ai | unclecode/crawl4ai | Apache-2.0 | PKG | краулер под LLM | нужен Chromium | нужна сеть | не сейчас | P2 |
| 22 | RAG | FlagEmbedding (bge-m3, bge-reranker) | FlagOpen/FlagEmbedding | MIT (код) | PKG | bge-m3, bge-reranker-v2-m3 (модели в карте) | CPU | CPU | модели грузит load_all_models.sh | P0 (модель) |
| 23 | RAG | Qwen3-Embedding/Reranker GGUF | QwenLM/Qwen3-Embedding | Apache-2.0 | HF-проверено (карта); GH UNVERIFIED | SOTA MMTEB для ru/es | CPU 2.5 ГБ каждый | CPU через llama-server :8301/:8302 | load_all_models.sh (резидент) | P0 |
| 24 | RAG | text-embeddings-inference | huggingface/text-embeddings-inference | Apache-2.0 | GH | быстрый эмбед-сервер, CPU-образ | CPU | CPU | альтернатива :8301 | P1 |
| 25 | RAG | LlamaIndex / Haystack / LightRAG / nano-graphrag | run-llama/llama_index; deepset-ai/haystack; HKUDS/LightRAG; gusye1234/nano-graphrag | MIT; Apache-2.0; MIT; MIT | PKG | пайплайны/GraphRAG | тяжёлые зависимости; GraphRAG = много вызовов LLM | CPU | брать идеи, не фреймворк (канон: тонкие адаптеры) | P2 |
| 26 | RAG | mem0 / Letta | mem0ai/mem0; letta-ai/letta | Apache-2.0 | PKG (mem0 repo в PyPI не указан); Letta UNVERIFIED | память фактов/сон | CPU | CPU | память M0-M7 уже своя; брать приёмы | P2 |
| 27 | КАЧЕСТВО | MoA (Mixture-of-Agents) | togethercomputer/MoA | Apache-2.0 | GH | многослойная агрегация советников | 3-6 вызовов LLM | любой | Aggregate-and-Synthesize уже в своде; замерить | P1 |
| 28 | КАЧЕСТВО | LLM-Blender (PairRM/GenFuser) | llm-blender/LLM-Blender | ? | UNVERIFIED (PyPI llm-blender 0.0.2 без repo-url) | ранжирование кандидатов + слияние | PairRM 1.7 ГБ CPU | CPU | модель pairrm в карте | P1 |
| 29 | КАЧЕСТВО | MiniCheck (факт-чек) | Liyan06/MiniCheck | MIT (PyPI) | PKG (owner UNVERIFIED: repo не указан) | проверка утверждений по контексту | 3.1 ГБ CPU | CPU | модель minicheck в карте | P0 (модель) |
| 30 | КАЧЕСТВО | json-repair | mangiucugna/json_repair | MIT | PKG | чинит JSON от LLM -> стабильный критик/verifier | CPU | CPU | pip (P0) | P0 |
| 31 | КАЧЕСТВО | Outlines / guidance / instructor | dottxt-ai/outlines; guidance-ai/guidance; 567-labs/instructor | Apache-2.0; MIT; MIT | PKG | структурный вывод | CPU; llama-server сам умеет grammar/json_schema | любой | использовать встроенный json_schema llama-server | P1 |
| 32 | КАЧЕСТВО | DSPy | stanfordnlp/dspy | MIT | PKG | оптимизация промптов/пайплайнов | много вызовов LLM | CPU | офлайн-эксперименты | P2 |
| 33 | КАЧЕСТВО | ragas / deepeval | vibrantlabsai/ragas; confident-ai/deepeval | Apache-2.0 | PKG | оценка RAG/ответов | LLM-судья | CPU | приёмка качества | P1 |
| 34 | КАЧЕСТВО | GLiNER / Presidio | urchade/GLiNER; data-privacy-stack/presidio | Apache-2.0; MIT | PKG | NER/PII | CPU 0.2 ГБ | CPU | роль ner | P1 |
| 35 | ВИЗУАЛ | Mermaid (все типы) | mermaid-js/mermaid | MIT | PKG | flowchart, sequence, gantt, mindmap, timeline, sankey, xychart, quadrant, kanban, architecture, ER, state | 0 (браузер) | браузер | витрина v12.4.1 (кандидат); расширить промпт illustrate.py типами — решение владельца; NOX_ILLUSTRATE не трогается | P0 (кандидат) / P1 (промпт) |
| 36 | ВИЗУАЛ | ECharts в чате | apache/echarts | Apache-2.0 | PKG | блок echarts (JSON) -> интерактивный график; уже в web-live vendor | 0 | браузер | features/web/nox-plus.js (оверлей P0, локальный webserve) | P0 |
| 37 | ВИЗУАЛ | KaTeX | KaTeX/KaTeX | MIT | PKG | формулы в ответах | 0 | браузер | витрина (P0) | P0 (кандидат) |
| 38 | ВИЗУАЛ | highlight.js | highlightjs/highlight.js | BSD-3-Clause | PKG | подсветка кода | 0 | браузер | витрина (P0) | P0 (кандидат) |
| 39 | ВИЗУАЛ | markmap | markmap/markmap | MIT | PKG | mindmap из markdown-списка | 0 | браузер | витрина (P0) | P0 (кандидат) |
| 40 | ВИЗУАЛ | Graphviz WASM | hpcc-systems/hpcc-js-wasm | Apache-2.0 | PKG | DOT-графы без сервера | 0 | браузер | витрина (P0) | P0 (кандидат) |
| 41 | ВИЗУАЛ | Cytoscape.js / svg-pan-zoom / vis-network | cytoscape/cytoscape.js; bumbu/svg-pan-zoom; visjs/vis-network | MIT; BSD-2; Apache-2.0 OR MIT | PKG | графы знаний, зум/пан диаграмм | 0 | браузер | витрина (P0: cytoscape, svg-pan-zoom) | P0 (кандидат) |
| 42 | ВИЗУАЛ | D3 / Observable Plot / Chart.js / Plotly | d3/d3; observablehq/plot; chartjs/Chart.js; plotly/plotly.js | ISC; ISC; MIT; MIT | PKG | альтернативы ECharts | Plotly крупный | браузер | не нужны, пока есть ECharts | P2 |
| 43 | ВИЗУАЛ | D2 (диаграммы-как-код) | terrastruct/d2 | MPL-2.0 | GH | красивые схемы в SVG, один бинарь Go | CPU | CPU | сервис /diagram: текст -> SVG | P1 |
| 44 | ВИЗУАЛ | mermaid-cli / mermaid-isomorphic | mermaid-js/mermaid-cli; remcohaszing/mermaid-isomorphic | MIT | PKG | SVG/PNG на сервере (нужен headless Chromium) | ~300 МБ + Chromium | CPU | нужен браузер | P2 |
| 45 | ВИЗУАЛ | stable-diffusion.cpp | leejet/stable-diffusion.cpp | MIT | GH | локальная картинка на CPU (SD1.5/SDXL-turbo GGUF), 2-6 ГБ | CPU/RAM; минуты на картинку | CPU | сборка + модель; flux/ComfyUI остаются | P1 |
| 46 | ВИЗУАЛ | FastSD CPU | rupeshs/fastsdcpu | MIT | GH | SD-Turbo/LCM на CPU (OpenVINO) | CPU | CPU | запасной вариант | P2 |
| 47 | ВИЗУАЛ | Real-ESRGAN | xinntao/Real-ESRGAN | BSD-3-Clause | GH | апскейл | CPU медленно | опц. | — | P2 |
| 48 | ВИЗУАЛ | Moondream (VLM 2B) | vikhyat/moondream | Apache-2.0 | GH | лёгкое зрение/описание | ~2-4 ГБ CPU | CPU | запасной к Qwen3-VL-8B | P2 |
| 49 | UI | marked + DOMPurify (уже в web-live) | markedjs/marked; cure53/DOMPurify | MIT; MPL-2.0 OR Apache-2.0 | PKG | markdown рендер + санитайз | 0 | браузер | обновления — витрина (P0), в web-live не заменять | P0 (есть) |
| 50 | UI | marked-highlight / marked-katex-extension | markedjs/marked-highlight; UziTech/marked-katex-extension | MIT | PKG | код+формулы в marked без смены движка | 0 | браузер | подключение — владелец | P1 |
| 51 | UI | Карточки (vanilla CSS/JS) | (в репо) deploy/features/web/nox-plus.css | свой | репо | карточный вид ответов поверх существующего UI | 0 | браузер | оверлей P0 в webserve | P0 |
| 52 | UI | Alpine.js / htmx / Lit / Pico.css | alpinejs/alpine; bigskysoftware/htmx; lit/lit; picocss/pico | MIT; 0BSD; BSD-3-Clause; MIT | PKG | лёгкие паттерны без переписывания на фреймворк | 15-50 КБ | браузер | точечно (виджеты), чат не переписывать | P2 |
| 53 | UI | Open WebUI / LobeChat (референс UX) | open-webui/open-webui; lobehub/lobe-chat | ? | UNVERIFIED | Artifacts, ветки, голос — смотреть UX | — | — | только референс, код не берём | P2 |
| 54 | ГОЛОС | faster-whisper | SYSTRAN/faster-whisper | MIT | PKG | STT CPU int8 (small ~0.5 ГБ) | CPU 2-4 потока | CPU | voice_svc :8862 + pip (P0); модель whisper-small | P0 |
| 55 | ГОЛОС | onnx-asr + GigaAM v3 | istupakov/onnx-asr; salute-developers/GigaAM | MIT; MIT | PKG / GH | русский STT (WER 8.4 по карте GigaAM), ONNX CPU | 1.1 ГБ | CPU | pip (P0); модель gigaam-v3 из load_all_models.sh; роутинг по языку (lingua) | P0 |
| 56 | ГОЛОС | sherpa-onnx | k2-fsa/sherpa-onnx | Apache-2.0 | PKG | STT+TTS+VAD+диаризация на ONNX CPU, есть русские модели | CPU | CPU | pip (P0); запасной единый стек | P0 |
| 57 | ГОЛОС | Piper TTS | OHF-voice/piper1-gpl (бывш. rhasspy/piper) | GPL-3.0-or-later | PKG | быстрый CPU TTS ru/en | CPU, ~60 МБ голос | CPU | только отдельным процессом (GPL); voice_svc | P0 |
| 58 | ГОЛОС | Kokoro ONNX | thewh1teagle/kokoro-onnx; hexgrad/kokoro | см. репо; Apache-2.0 | PKG / GH | качественный TTS 82M, CPU | 0.1-0.4 ГБ; русского нет | CPU | pip (P0); en/es; ru — Piper | P0 |
| 59 | ГОЛОС | Silero models / VAD / stress | snakers4/silero-models; snakers4/silero-vad; snakers4/silero-stress | MIT | PKG | русский TTS, VAD, ударения | torch в пакете; ONNX-VAD без torch | CPU | VAD из карты (:8309); torch-пакеты не ставим | P1 |
| 60 | ГОЛОС | Smart-turn (конец реплики) | pipecat-ai/smart-turn | BSD-2-Clause | GH | детектор завершения фразы (ONNX CPU) | ~8-30 МБ | CPU | в репо cpu_serve/turn_detect.py | P1 |
| 61 | ГОЛОС | Pipecat / RealtimeSTT | pipecat-ai/pipecat; KoljaB/RealtimeSTT | BSD-2-Clause; Apache-2.0 | PKG | оркестрация full-duplex | тянет зависимости | CPU | брать идеи, стек свой | P2 |
| 62 | ГОЛОС | Browser VAD | @ricky0123/vad-web (npm) | ISC | PKG (repo-url в npm пуст) | VAD в браузере, экономит трафик | 0 | браузер | витрина (P0) | P0 (кандидат) |
| 63 | ГОЛОС | Qwen3-TTS / Qwen3-ASR | QwenLM/Qwen3-TTS; Qwen/Qwen3-ASR-0.6B (HF) | Apache-2.0 | HF проверено; GH UNVERIFIED | ru TTS/ASR | 0.6-1.7B; CPU медленно | CPU? | модели в карте; рантайм UNVERIFIED | P1 |
| 64 | СЕРВИНГ | llama-swap (СЛОМАН у нас) | mostlygeek/llama-swap | MIT | GH | горячая смена моделей | — | — | не чиним; обход: gateway :8793 + отдельные llama-server порты | — |
| 65 | СЕРВИНГ | CPU-службы ролей на портах 8301-8309 | (в репо) deploy/load_all_models.sh | свой | репо | мелкие роли резидентно на CPU, без swap | 0 VRAM; ~20 ГБ RAM | CPU | load_all_models.sh (supervisor nox_cpu_*) | P0 |
| 66 | СЕРВИНГ | Ollama / LocalAI / Portkey gateway | ollama/ollama; mudler/LocalAI; Portkey-AI/gateway | ? | UNVERIFIED | альтернативные менеджеры/шлюзы | свой демон на модель | ? | не проверялись; LiteLLM достаточно | P2 |

## Итог по областям
- **Скорость каскада:** P0 = параллель советников (nox_boost) + проба флагов llama.cpp (cache-reuse, slot-save, n-gram, -md/MTP); применять к телу может только владелец (перезапуск). Выигрыш без VRAM: мелкие роли уходят с GPU на CPU (load_all_models.sh).
- **Качество уровня ChatGPT:** реранк (FlashRank / Qwen3-Reranker на CPU) + гибрид BM25+вектор + verifier (MiniCheck/NLI) + json-repair + MoA на qwen3-30b. P1: замеры ragas/deepeval.
- **Визуальные ответы:** echarts-в-чате (оверлей P0) + больше типов mermaid (P1: промпт illustrate.py, решает владелец) + витрина markmap/graphviz/cytoscape; локальные картинки на CPU — stable-diffusion.cpp (P1).
- **Карточный UI:** vanilla JS + marked + DOMPurify (уже), карточный CSS-оверлей (P0), без смены фреймворка.
- **Голос на CPU:** STT GigaAM (onnx-asr, ru) + faster-whisper (en/es); TTS Piper (ru/en, отдельным процессом) + Kokoro (en/es); VAD Silero ONNX; sherpa-onnx как запасной единый стек.
- **Надёжный мульти-сервинг:** без llama-swap: gateway :8793 + резидентные CPU-llama-server (порты 8301-8309, вне скана brain_boot) + LiteLLM опцией (P1).
