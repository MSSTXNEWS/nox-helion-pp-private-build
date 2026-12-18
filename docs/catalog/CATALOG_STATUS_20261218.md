# NOX — КАТАЛОГ ГОТОВОГО КОДА: ИТОГО по блокам (18.12.2026)

Статусы: ИНТЕГРИРОВАНО = установлено/собрано и подтверждено файлом/логом; ПОДКЛЮЧИТЬ = установлено, но не привязано к рабочему контуру; СКАЧАТЬ/СОБРАТЬ = нет файла/веса/бинаря; HOLD = ждёт решения/условия; НЕ ПРОВЕРЕНО = данных на сегодня нет (не додумывалось).

Источники K1 (read-only, 18.12): res_h001, res_f001, res_g001, res_cat01, res_cat02, res_cat03 (Drive 1uocEL27…); ветка claude/k1-integration-20261218 (REPORT.md, features/build_registry.py); ветка claude/k1-inbox (nox-control/c300/VENDOR_INDEX.md, READY_MAP*.md, 25–26.11).

**Важно:** единого списка «~290–300 позиций» ни на Диске, ни в репо найти не удалось. Здесь 247 позиций из проверяемых источников. Отдельный `state/catalog_247/CATALOG.json` (5170 записей, live 978 / shadow 4122 / down 70) — каталог процессов/органов, к «готовому коду» не относится и сюда не входит.

## Сводка

| Блок | Всего | Интегрировано | Скачать/собрать | Подключить | HOLD | Не проверено | HOLD и причина | Владелец решения |
|---|---|---|---|---|---|---|---|---|
| 1 Сервер/инференс/чат-роутер | 10 | 5 | 0 | 4 | 0 | 1 | рестарт nox_web_server и привязка RTE/skills300 — OD-05, владелец | владелец (рестарт, OD-05) |
| 2 Голос | 14 | 10 | 0 | 2 | 0 | 2 | — | интегратор |
| 3 RAG/память/ingest | 16 | 13 | 0 | 2 | 0 | 1 | — | интегратор |
| 4 Веб/Резонанс | 177 | 0 | 3 | 12 | 2 | 160 | highlight.js: нет браузерного бандла; раздача /features/web и index.html.patch — владелец | владелец (раздача, патч) |
| 5 Графика/видео | 6 | 2 | 2 | 1 | 0 | 1 | flux cold-бандл (HOLD cold_assets_require_preparation); свежий sd.cpp: бинарник потерян, исходники удалены | владелец (flux, sd.cpp) |
| 6 Безопасность/модерация | 12 | 5 | 3 | 1 | 0 | 3 | Prompt-Guard — нужен HF-токен владельца; deberta ×2 пустые/конфиги | владелец (HF-токен, выбор модератора) |
| 7 Инфраструктура/сборка | 12 | 4 | 0 | 0 | 0 | 8 | — | интегратор |
| **ИТОГО** | **247** | **39** | **8** | **22** | **2** | **176** | | |

## Расхождения источников (закрыто сегодня)

- REPORT.md: Qwen3Guard/Kokoro/faster-whisper «HOLD, нет весов» → f001 (докачка OK) + cat03 du: 0.6B 1.5G, 4B 8.3G, Kokoro 1.4G, whisper 1.6G. REGISTRY.json (voice-tract notes) не перегенерирован.
- seg7.log: «Built sd-server», но в bin/ только sd от 23.11 (319 МБ) — свежего бинарника нет.
- build_registry.py: glob по «@scope_name@*» не находит каталоги «@scope__name@*» → @hpcc-js/wasm и @ricky0123/vad-web лежат на диске, но в REGISTRY.json их нет (вывод по сравнению ls и скрипта).
- seg3.log: NO_NPM (npm не был в PATH), но 11 npm-пакетов в features/web/vendor_candidates есть.

## 1 Сервер/инференс/чат-роутер

### ИНТЕГРИРОВАНО (5)
- SRV-001 · ik_llama.cpp (ik_llama-server, статика) — bin/ik_llama-server 49 232 768 б, 18.12 04:29 (cat03); seg5.log INSTALLED; REPORT: 1 запрос OK 19.96 t/s
- SRV-002 · LiteLLM proxy :8200 (роли nox/tpro…) — seg9.log: /v1/models отвечает (id nox, tpro…)
- SRV-006 · outlines 1.3.3 + outlines_core 0.2.14 — seg4.log pip list
- SRV-007 · instructor 1.18.0 — seg4.log; REGISTRY deps OK; живой вызов через :8200 не тестировался
- SRV-008 · json-repair — state/seg1_receipt.json OK

### ОСТАЛОСЬ ПОДКЛЮЧИТЬ (4)
- SRV-003 · role_router.py → chat_core._p3_direct8104 (алиасы :8200) — REPORT: ROUTER_SELFTEST OK, py_compile OK, бэкап chat_core.py.bak_20261218_integ; процессы НЕ перезапускались → Рестарт nox_web_server (OD-05) — без него не активен; откат state/chat_roles.off
- SRV-004 · Привязка основного чата RTE :8084 / ядро :8090 к ролям :8200 — Владелец: не привязаны; патч-файл docs/k1/patches/ в ветке не найден → Написать .patch (флаг state/chat_roles.off), не применять до решения
- SRV-005 · skills300 → роли — REPORT: не привязан, evidence нет → Таблица skills300→роль, патч
- SRV-009 · features/struct/structured.py (адаптер) — py_compile OK (REPORT); живых запусков нет → Привязать к чату/ядру после рестарта

### НЕ ПРОВЕРЕНО (1)
- SRV-010 · Статус-реестр features/REGISTRY.json: поле voice-tract устарело — REGISTRY.generated не перегенерирован после докачки весов (notes ещё «HOLD whisper/kokoro») → Перегенерировать build_registry.py (чтение/запись только в features/)

## 2 Голос

### ИНТЕГРИРОВАНО (10)
- VOI-001 · faster-whisper 1.2.1 (пакет) — seg2.log pip list
- VOI-002 · faster-whisper-large-v3-turbo (вес) — f001: OK mobiuslabsgmbh→models/mx/faster-whisper-large-v3-turbo; cat03 du 1.6G. model.bin отдельно не проверялся
- VOI-003 · kokoro-onnx 0.6.1 (пакет) — seg2.log
- VOI-004 · Kokoro-82M-ONNX (вес, models/voice/kokoro-tts) — f001: OK onnx-community/Kokoro-82M-v1.0-ONNX; cat03 du 1.4G (закрывает «проверить размер»). REPORT ранее: onnx/ пуст — устарело
- VOI-005 · onnx-asr 0.12.0 — seg2.log
- VOI-006 · sherpa-onnx-core 2.0.4 — seg2.log
- VOI-007 · piper-tts 1.9.2 + ru_RU-dmitri — seg2.log; REGISTRY notes: файлы на месте
- VOI-008 · lingua-language-detector 2.1.1 — seg2.log
- VOI-009 · GigaAM-v3 (ASR) — каталог models/voice/gigaam-v3 есть (ls); размер не измерен
- VOI-010 · silero-vad (вес) — каталог models/voice/silero-vad есть (ls)

### ОСТАЛОСЬ ПОДКЛЮЧИТЬ (2)
- VOI-013 · features/voice/voice.py (адаптер gigaam+piper+silero) — py_compile OK; живых прогонов нет; к чату не привязан → Привязать к голосовому тракту
- VOI-014 · @ricky0123/vad-web 0.0.31 (браузерный VAD) — каталог в vendor_candidates; REGISTRY его не видит (имя «@ricky0123__vad-web» не совпало с glob в build_registry.py — вывод по сравнению ls и скрипта) → Исправить glob; подключить на страницу

### НЕ ПРОВЕРЕНО (2)
- VOI-011 · faster-whisper-small — каталог есть; в f001 hub 2.6M — вероятно неполный → Проверить размер
- VOI-012 · qwen3-asr-0.6b / 1.7b-gguf, qwen3-tts-0.6b / 1.7b — только имена каталогов (ls), содержимое и размеры не мерены → du -sh

## 3 RAG/память/ingest

### ИНТЕГРИРОВАНО (13)
- RAG-001 · flashrank — state/seg1_receipt.json = OK; REGISTRY deps OK
- RAG-002 · bm25s — state/seg1_receipt.json = OK; REGISTRY deps OK
- RAG-003 · sqlite-vec — state/seg1_receipt.json = OK; REGISTRY deps OK
- RAG-004 · rerankers — state/seg1_receipt.json = OK; REGISTRY deps OK
- RAG-005 · fastembed — state/seg1_receipt.json = OK; REGISTRY deps OK
- RAG-006 · model2vec — state/seg1_receipt.json = OK; REGISTRY deps OK
- RAG-008 · trafilatura — seg1_receipt OK
- RAG-009 · markitdown — seg1_receipt OK
- RAG-010 · ddgs — seg1_receipt OK
- RAG-011 · docling 2.159.1 (+core/ibm-models/parse) — seg8.log; включается NOX_DOCLING=1; веса моделей docling не проверялись
- RAG-012 · ragas 0.4.4 — seg4.log
- RAG-013 · bge-m3 embed :8082 (nox_bge_m3_embed) — RUNNING, uptime 15:13:47
- RAG-014 · nox_rerank, nox_mem, nox_searxng (supervisor) — RUNNING (f001)

### ОСТАЛОСЬ ПОДКЛЮЧИТЬ (2)
- RAG-015 · features/rag/memory_search.py (bm25s+sqlite-vec+bge-m3+flashrank) — py_compile OK; нагрузочных/живых тестов нет; к S03/чату не привязан → Привязать к S03/чату
- RAG-016 · features/ingest/loaders.py — py_compile OK; живых прогонов нет → Привязать к загрузке файлов

### НЕ ПРОВЕРЕНО (1)
- RAG-007 · flashrank: веса rerank-модели — «модель качается при первом вызове» — наличие не проверялось → Проверить кэш/докачать

## 4 Веб/Резонанс

### ОСТАЛОСЬ СКАЧАТЬ/СОБРАТЬ (3)
- WEB-016 · [vendor 25.11] arwes-animated 1.0.0-next.25020502 — «FAIL: пусто» в реестре 25.11; VENDOR_READY: не встало (arwes: нужен motion@10) → Собрать/подтянуть заново
- WEB-017 · [vendor 25.11] arwes-frames 1.0.0-next.25020502 — «FAIL: пусто» в реестре 25.11; VENDOR_READY: не встало (arwes: нужен motion@10) → Собрать/подтянуть заново
- WEB-108 · [vendor 25.11] rss-parser 3.13.0 — «FAIL: пусто» в реестре 25.11; VENDOR_READY: не встало (arwes: нужен motion@10) → Собрать/подтянуть заново

### ОСТАЛОСЬ ПОДКЛЮЧИТЬ (12)
- WEB-001 · mermaid 13.0.0 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён → Подключить через nox-viz + index.html.patch
- WEB-002 · echarts 6.1.0 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён → Подключить через nox-viz + index.html.patch
- WEB-003 · katex 0.19.1 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён → Подключить через nox-viz + index.html.patch
- WEB-004 · marked 18.4.2 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён → Подключить через nox-viz + index.html.patch
- WEB-005 · dompurify 3.5.1 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён → Подключить через nox-viz + index.html.patch
- WEB-006 · cytoscape 3.35.1 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён → Подключить через nox-viz + index.html.patch
- WEB-007 · svg-pan-zoom 3.6.2 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён → Подключить через nox-viz + index.html.patch
- WEB-008 · markmap-lib 0.18.13 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён → Подключить через nox-viz + index.html.patch
- WEB-009 · @hpcc-js/wasm 2.38.2 (npm, features/web/vendor_candidates) — каталог есть (cat03 ls); на страницу не подключён; REGISTRY не видит (glob) → Подключить через nox-viz + index.html.patch
- WEB-011 · features/web/nox-viz.js/.css — файлы есть (cat03 ls); не применены → Применить
- WEB-012 · features/web/index.html.patch — файл есть; НЕ применён (REPORT) → Применить после решения (b)
- WEB-013 · Раздача /features/web фронтендом — решение владельца (b) ждёт → Решение владельца

### HOLD (2)
- WEB-010 · highlight.js 11.13.0 — REGISTRY HOLD:entry_not_found — в npm-пакете нет браузерного бандла → Взять готовый CDN-сборочный пакет (кандидат @highlightjs/cdn-assets — не проверено) или собрать
- WEB-116 · [vendor 25.11] stellarium-web-engine  — «SKIP: нужна сборка emscripten (wasm), лицензия AGPL» (VENDOR_READY: сборка не делалась/AGPL/emscripten) → Решение по необходимости

### НЕ ПРОВЕРЕНО (160)
- Реестр site/vendor 25.11 (130 модулей, наличие и подключение сегодня не проверялись): 3d-force-graph 1.80.2, ag-ui 1.0.5, assistant-ui 0.15.38, blocknote 0.57.0, boardgame-io 0.50.2, broadcast-channel 7.4.0, butterchurn 2.6.7, canvas-confetti 1.9.4, chessground 9.2.1, chrono-node 2.10.3, circuitsvis v1.43.3, cmdk 1.1.1, cobe 2.0.1, codemirror 5.63.0, colorjs.io 0.5.2, cosmos-gl 3.6.0, cytoscape 3.35.0, d3 7.9.2, d3-celestial 0.7.35, d3-sankey 0.12.3, d3-shape 3.2.1, dagre 0.8.5, dashjs 5.3.0, deep-chat 2.5.1, dnd-kit-core 6.3.1, drawio git, earth git, echarts 6.1.0, embla-carousel 8.6.0, excalidraw-excalidraw 0.18.1, fabric 7.4.0, fast-average-color 9.6.0, ffmpeg 0.12.15, ffmpeg-core 0.12.10, ffmpeg-util 0.12.2, file-type 22.3.0, foliate-js git, fontsource-doto 5.3.0, frappe-gantt 1.2.2, fuse.js 7.5.0, globe-gl 2.46.2, grapesjs 0.23.9, graphology 0.26.0, gridstack 14.1.1, gsap 3.15.1, highlight.js 11.12.0, hls.js 1.7.4, howler 2.2.4, html-to-image 1.11.13, img-comparison-slider 8.0.7, ios-haptics 3.3.0, jsonforms 3.8.0, jupyterlite pip, katex 0.19.1, kbar 1.0.0, konva 10.11.0, lightweight-charts 5.3.0, lindenmayer 1.5.4, liquid-glass-react 1.1.1, lottie-web 5.13.0, lrc-kit 1.2.1, maplibre-gl 6.19.0, markdown-it 15.0.3, masonry 4.2.2, mermaid 12.3.0, meyda 5.6.3, motion 14.14.0, ninja-keys 1.2.2, nipplejs 1.0.4, nosleep.js 0.12.0, novnc git, ogl 1.0.11, orama-orama 3.1.18, page-flip 2.0.7, paper-design-shaders 0.0.82, pdf-lib 1.17.1, pdfjs 6.5.438, peerjs 1.5.5, perspective-transform 1.1.3, phaser 4.2.1, pixi-filters 6.1.5, pixi.js 8.23.0, pmtiles 4.5.0, postprocessing 6.39.6, qrcode 1.5.4, react-markdown 10.1.0, readability 0.6.0, resonance-audio 1.0.0, reveal.js 6.0.2, ricky0123-vad-web 0.0.31, rive 2.55.1, rjsf-core 6.11.1, schedule-x-calendar 4.9.1, shaka-player 5.3.6, shoelace 2.20.1, sigma 4.0.6, simplex-noise 4.0.3, sonner 2.0.8, sortablejs 1.15.7, style-dictionary 5.8.0, suncalc 2.1.4, swiper 14.4.0, tesseract 7.0.0, theatre 0.7.2, three 0.187.0, three-vrm 3.6.0, tinykeys 4.0.1, tone 15.1.22, transformers-js 4.3.2, tremor 3.18.7, ts-fsrs 5.4.2, tsparticles 4.6.0, tweakpane 4.0.5, typewriter-effect 3.3.0, uplot 1.6.32, uppy-core 6.3.2, vidstack 1.15.7, vidstack-react 1.15.7, vis-timeline 8.5.6, wavesurfer.js 8.1.1, webmidi 3.3.1, xterm 6.0.0, xyflow 13.0.3, y-webrtc 10.3.0, yjs 13.6.33, zustand 5.1.0, animate.css 4.1.1, hover.css 2.3.2, magic.css 1.4.8, @formkit/auto-animate 0.11.0.
- WEB-148 · [READY_MAP 26.11] tldraw — в списке «ещё не вижу в vendor» (26.11); сегодня не проверено
- WEB-149 · [READY_MAP 26.11] pdf.js — в списке «ещё не вижу в vendor» (26.11); сегодня не проверено
- WEB-150 · [READY_MAP 26.11] Tabulator — в списке «ещё не вижу в vendor» (26.11); сегодня не проверено
- WEB-151 · [READY_MAP 26.11] Notyf — в списке «ещё не вижу в vendor» (26.11); сегодня не проверено
- WEB-152 · [READY_MAP 26.11] Plyr — в списке «ещё не вижу в vendor» (26.11); сегодня не проверено
- WEB-153 · [READY_MAP 26.11] Milkdown — в списке «ещё не вижу в vendor» (26.11); сегодня не проверено
- WEB-154 · [READY_MAP 26.11] замена оболочки страницы index: Shoelace sl-card/grid + embla — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-155 · [READY_MAP 26.11] замена оболочки страницы settings: Shoelace tab-group/switch + jsonforms — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-156 · [READY_MAP 26.11] замена оболочки страницы system: gridstack + sl-card (графики оставить) — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-157 · [READY_MAP 26.11] замена оболочки страницы ⌘K глобально: kbar/cmdk вместо nox-cmd — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-158 · [READY_MAP 26.11] замена оболочки страницы music: wavesurfer + howler — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-159 · [READY_MAP 26.11] замена оболочки страницы downloads: sl-card+progress; Uppy для загрузки — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-160 · [READY_MAP 26.11] замена оболочки страницы atlas: globe-gl — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-161 · [READY_MAP 26.11] замена оболочки страницы memory: Cytoscape + sl-tree — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-162 · [READY_MAP 26.11] замена оболочки страницы calendar: FullCalendar (оставить), шапка sl-button-group — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-163 · [READY_MAP 26.11] замена оболочки страницы board: Excalidraw (оставить) + адаптер — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-164 · [READY_MAP 26.11] замена оболочки страницы pdf: pdf.js + blocknote — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-165 · [READY_MAP 26.11] замена оболочки страницы knowledge: Cytoscape mindmap + blocknote — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-166 · [READY_MAP 26.11] замена оболочки страницы projects/tasks: SortableJS канбан — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-167 · [READY_MAP 26.11] замена оболочки страницы mail: Shoelace split/tree + Tabulator — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-168 · [READY_MAP 26.11] замена оболочки страницы tools/integrations: Shoelace + jsonforms — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-169 · [READY_MAP 26.11] замена оболочки страницы assistant: Shoelace + deep-chat — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-170 · [READY_MAP 26.11] замена оболочки страницы widgets: gridstack — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-171 · [READY_MAP 26.11] замена оболочки страницы news: sl-card+sl-tag+embla — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-172 · [READY_MAP 26.11] замена оболочки страницы voice-страница: wavesurfer + sl-button — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-173 · [READY_MAP 26.11] замена оболочки страницы training: ECharts + sl-progress-ring — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-174 · [READY_MAP 26.11] замена оболочки страницы dispatcher: ECharts + gridstack — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-175 · [READY_MAP 26.11] замена оболочки страницы calls: Jitsi/LiveKit (кандидат, лицензия не проверена) — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-176 · [READY_MAP 26.11] замена оболочки страницы finance: Actual Budget/ECharts+Tabulator (кандидат) — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись
- WEB-177 · [READY_MAP 26.11] замена оболочки страницы pc-control: Guacamole/MeshCentral/noVNC (кандидат) — аудит 26.11 (ui_rm1); выполнение/деплой сегодня не проверялись

## 5 Графика/видео

### ИНТЕГРИРОВАНО (2)
- GFX-001 · stable-diffusion.cpp: рабочий bin/sd (старый, 23.11) — bin/sd 319 255 584 б, Nov 23
- GFX-004 · D2 v0.11.0 (bin/d2) — bin/d2 47 214 752 б; seg36.log D2 INSTALLED

### ОСТАЛОСЬ СКАЧАТЬ/СОБРАТЬ (2)
- GFX-002 · stable-diffusion.cpp: свежий бинарник — seg7.log «Built sd-server / SEG7 DONE», но в bin/ только sd от 23.11 (cat03); исходники удалены (владелец) → Пересобрать (клон+cmake) — решение владельца по месту/времени
- GFX-003 · flux cold-бандл — graphics HOLD cold_assets_require_preparation → Подготовить холодный бандл

### ОСТАЛОСЬ ПОДКЛЮЧИТЬ (1)
- GFX-005 · features/diagrams/diagrams.py (D2 серверный рендер) — py_compile OK; живых прогонов нет → Привязать к чату

### НЕ ПРОВЕРЕНО (1)
- GFX-006 · imgsvc :8500 / sun_adapter :8097, Z-Image, Chroma, Qwen-Image-Edit — состояние на 24.11 (imgsvc 503); сегодня не проверено → Проверить :8500/:8097

## 6 Безопасность/модерация

### ИНТЕГРИРОВАНО (5)
- SEC-001 · Qwen3Guard-Gen-0.6B (вес) — f001 OK; cat03 du 1.5G
- SEC-002 · Qwen3Guard-Gen-4B (вес) — f001 OK; cat03 du 8.3G (закрывает «проверить размер»). REPORT ранее «только конфиги» — устарело
- SEC-008 · Falconsai/nsfw_image_detection + nateraw/vit-age-classifier — models/warm/image-guard-20261215 = 655M; REPORT: причина safety_models_unavailable снята
- SEC-010 · presidio-analyzer 2.2.365 + spaCy en_core_web_sm / ru_core_news_sm — REPORT: get_installed_models → оба
- SEC-011 · GLiNER 0.2.30 + веса models/spec/gliner — pip log; du 1.1G; загрузка модели не проверялась

### ОСТАЛОСЬ СКАЧАТЬ/СОБРАТЬ (3)
- SEC-004 · Llama-Prompt-Guard-2-86M — models/spec/prompt-guard = 48K (README+LICENSE); dl_prompt-guard.log; gated → Нужен HF-токен владельца (вводит сам)
- SEC-005 · deberta-v3-small-prompt-injection-v2 — models/guard/… = 24K (по размеру только конфиги) → Докачать веса
- SEC-006 · protectai/deberta-v3-base-prompt-injection-v2 — models/guard/… = 4.0K (пустой каталог) → Докачать веса

### ОСТАЛОСЬ ПОДКЛЮЧИТЬ (1)
- SEC-012 · features/pii/pii_filter.py — py_compile OK; живых прогонов нет → Привязать к входу/выходу чата и логам

### НЕ ПРОВЕРЕНО (3)
- SEC-003 · Подключение Qwen3Guard в цепочку модерации чата — данных о привязке нет (модерация «всегда включена» — чем именно, не проверено) → Выяснить текущий модератор, решить 0.6B/4B
- SEC-007 · Galvanize-3 (models/guard, 570M) — назначение и привязка неизвестны → Определить роль
- SEC-009 · LlamaGuard / ShieldGemma / granite-guardian — упомянуты, наличие весов не перечислено → Инвентаризация models/guard

## 7 Инфраструктура/сборка

### ИНТЕГРИРОВАНО (4)
- INF-001 · feature_venv (pip list ≈246 строк; imptest 23 пакета OK) — cat03: pip list = 248 строк с заголовком; REPORT: 23 import OK (channel/imptest.json)
- INF-002 · features/REGISTRY.json (18 записей: 7 адаптеров, d2, ik_llama, 9 web) — cat01: entries n=18; статусы adapter_ready 7, candidate 8, installed 2, HOLD 1
- INF-003 · seg1…seg9 + seg36 (скрипты и логи) — seg1,2,4,5,6,7,8,9,36 DONE по логам; seg3 лог «NO_NPM» (npm не в PATH) — пакеты потом добыты другим путём, каталог есть
- INF-005 · supervisor: 17 RUNNING, jupyter EXITED — f001 supervisor

### НЕ ПРОВЕРЕНО (8)
- INF-004 · Сегмент 6 (d2 URL=пусто в seg6.log) vs D2 в seg36 — seg6.log «URL=»; D2 установлен скриптом seg36 — документировать, что владелец сегмента 6 = seg36
- INF-006 · [READY_MAP_SRV 26.11] watchdog/stewards → supervisord — решение 26.11 по чтению; сегодня не проверено (пилот cascade) → По Парето, после чата
- INF-007 · [READY_MAP_SRV 26.11] Huey SQLite для новых фоновых задач — решение 26.11 по чтению; сегодня не проверено → По Парето, после чата
- INF-008 · [READY_MAP_SRV 26.11] logrotate/supervisord maxbytes — решение 26.11 по чтению; сегодня не проверено → По Парето, после чата
- INF-009 · [READY_MAP_SRV 26.11] Мониторинг: uptime-kuma + beszel (уже работают по 26.11) — решение 26.11 по чтению; сегодня не проверено (в f001 supervisor не видны) → По Парето, после чата
- INF-010 · [READY_MAP_SRV 26.11] Lighthouse CI для QA — решение 26.11 по чтению; сегодня не проверено → По Парето, после чата
- INF-011 · [READY_MAP_SRV 26.11] lm-eval / promptfoo для ворот обучения — решение 26.11 по чтению; сегодня не проверено → По Парето, после чата
- INF-012 · [READY_MAP_SRV 26.11] LiteLLM этап 1 в шлюзе советников — решение 26.11 по чтению; сегодня не проверено → По Парето, после чата

## Приоритет Парето (что даёт больше всего)

1. Рестарт nox_web_server (OD-05) + привязка RTE :8084/:8090 и skills300 к ролям :8200 — активирует role_router.
2. Привязка features: rag/memory_search, pii_filter к чату.
3. Веб: применить nox-viz + index.html.patch, подключить 10 пакетов из vendor_candidates; исправить glob в build_registry.py.
4. Графика: flux cold-бандл, пересборка sd.cpp.
5. Безопасность: HF-токен для Prompt-Guard, докачка deberta ×2, решение по модератору (Qwen3Guard 0.6B/4B).

Ничего не устанавливалось и не скачивалось на K1; изменений K1 нет, кроме трёх read-only cat-команд (cat01–cat03).