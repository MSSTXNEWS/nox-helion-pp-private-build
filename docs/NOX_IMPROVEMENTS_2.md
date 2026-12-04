# NOX HELION — IMPROVEMENTS #2: «что не хватает для ВАУ»
Линза: PRO-студии + реальные интеграции инструментов. Формат: название · что · почему ВАУ · реальный инструмент/источник · map-to-NOX.
Статус: [V] = проверено (Miro MCP — официальный, public beta с фев. 2026, developers.miro.com/docs/miro-mcp); [K] = известно по знаниям, не перепроверено; [S] = спекулятивно.
Принцип: готовое движок + тонкий адаптер, не самописное. Ничего не публиковать в web-live.

## A. PRO-студии (готовые движки)
1. Video Studio · монтаж/рендер роликов из текста и таймлайна · ВАУ: «скажи — получи ролик» с субтитрами и озвучкой · Remotion (React→видео) или Revideo, FFmpeg, Whisper для субтитров [K] · map: студия-вкладка шлёт JSON-сцену в Remotion-воркер на сервере, результат в галерею.
2. Video AI-gen шлюз · генерация клипов/апскейл · ВАУ: клип по описанию · Wan 2.x / HunyuanVideo / LTX-Video (open weights), Real-ESRGAN апскейл [K] · map: GPU-очередь на сервере NOX, отдельный адаптер на модель.
3. Music Studio · генерация и редактирование музыки · ВАУ: трек за минуту + стемы · ACE-Step / YuE / MusicGen (open), Demucs (стемы) [K] · map: адаптер «music.generate» + плеер-вейвформа (wavesurfer.js).
4. DAW в браузере · многодорожечный редактор · ВАУ: правка на таймлайне прямо в чате · Tone.js + wavesurfer.js / Audiotool-style; Web Audio API [K] · map: встраиваемый виджет в студии.
5. TTS/голос-клон студия · озвучка, свои голоса · ВАУ: голос NOX · Kokoro / F5-TTS / XTTS-v2 (лицензии проверить) [K] · map: сервис /tts, единый голос для ответов и роликов.
6. Design Studio · векторный/растровый редактор с AI · ВАУ: правка макета словами · Penpot (open-source Figma, есть API) [K]; Excalidraw/tldraw для набросков · map: Penpot в iframe + плагин-адаптер «NOX→Penpot API».
7. Image Studio · генерация/inpaint/апскейл · ВАУ: ComfyUI-граф под капотом, пресеты кнопками · ComfyUI + FLUX/SDXL, Real-ESRGAN, rembg [K] · map: ComfyUI как бэкенд, NOX вызывает workflow по имени.
8. Sworn-translation Studio · заверенный перевод с глоссарием, форматом и штампом · ВАУ: PDF-скан → перевод в той же вёрстке + лист заверения · OCR: Tesseract/PaddleOCR/docTR; MT: NLLB-200 / LLM + translation-memory; CAT-ядро: OmegaT/Weblate-подход (TMX/XLIFF); вёрстка: LibreOffice headless/WeasyPrint [K] · map: пайплайн OCR→TM→LLM→QA-проверка→PDF; юр. заверение остаётся за человеком-присяжным [S по юр. части].
9. Doc Studio · DOCX/XLSX/PPTX/PDF генерация и правка · ВАУ: готовый документ вместо текста · python-docx, openpyxl, python-pptx, LibreOffice headless, pdf-lib [K] · map: tool-набор «office».
10. 3D/CAD-мини-студия · просмотр и генерация 3D · ВАУ: крутить модель в чате · three.js / react-three-fiber, model-viewer; TripoSR/Hunyuan3D (open) [K] · map: виджет 3D в ответе.
11. Subtitles/Dub-pipeline · автодубляж · ВАУ: видео на другом языке · Whisper + NLLB + TTS + FFmpeg [K] · map: цепочка из студий 1/5/8.

## B. Реальные интеграции инструментов (через MCP/API)
12. Miro · доски, схемы, стикеры, диаграммы из чата · ВАУ: план проекта рисуется на реальной доске · официальный Miro MCP Server (public beta) [V] · map: NOX как MCP-клиент → вкладка «Доска», карта миров/задач синхронизируется в Miro.
13. Kanban (реальный) · Kanban с drag-n-drop, живой · ВАУ: задачи агентов видны как карточки · Planka / Focalboard / Plane (self-host, REST API) [K]; либо GitHub Projects · map: очередь исполнителей = колонки доски, статусы пишет сервер.
14. Whiteboard (реальный) · бесконечный холст · ВАУ: рисуешь — NOX понимает · tldraw (SDK, есть «make real») / Excalidraw (embed) [K] · map: холст-вкладка, скриншот→vision→действие.
15. Figma · чтение дизайнов, Dev Mode → код · ВАУ: макет в код/в тему NOX · Figma MCP (Dev Mode MCP server) [K] · map: адаптер «figma→tokens→CSS» для дизайн-системы NOX.
16. Notion · база знаний, заметки, БД · ВАУ: память/проекты в Notion · Notion MCP (официальный) [K] · map: двусторонний sync «страница проекта ↔ док NOX».
17. GitHub · issues/PR/CI из чата · ВАУ: «сделай PR» · GitHub MCP server + gh CLI [K] · map: уже ядро репозитория; добавить PR-бот и статус-бейджи.
18. Google Workspace · Drive/Docs/Sheets/Calendar/Gmail · ВАУ: ТЗ с Диска читается и правится живьём · Google Drive/Docs MCP, Workspace API [K] · map: «источник правды» — ТЗ/концепция с Диска подтягиваются в контекст автоматически.
19. MCP-хаб · единый реестр коннекторов · ВАУ: подключил сервер — получил инструменты, как в Claude · MCP SDK, реестр modelcontextprotocol/servers [K] · map: слой «Connectors» в NOX с вкл/выкл и правами на каждый.
20. Slack/Telegram/Email-мосты · NOX пишет и слушает там, где пользователь · ВАУ: отчёт в Telegram, команды голосом · Telegram Bot API, Slack Bolt, IMAP/SMTP [K] · map: канал-адаптеры к одному агентному ядру.
21. Browser/Computer use · NOX сам ходит по сайтам и ставит драйверы · ВАУ: делает работу руками · Playwright MCP, browser-use [K] · map: песочница на сервере, журнал действий.
22. Vercel/деплой-коннектор · превью-ссылки для каждой версии · ВАУ: каждый результат — ссылка · Vercel MCP [K] · map: только preview, не прод (правило «never web-live»).

## C. Управление / ИИ / взаимодействие
23. Command palette (Ctrl+K) · всё по клавише · ВАУ: скорость · cmdk / kbar [K] · map: единая палитра команд мира/студий/агентов.
24. Голос-в-реальном-времени · говорить с NOX как с человеком, перебивать · LiveKit Agents / Pipecat + Whisper + Kokoro [K] · map: режим «разговор» в чате.
25. Генеративный UI · ответ рисует интерфейс (формы, графики, таблицы) · Vercel AI SDK generative UI, A2UI-подобные схемы [K] · map: ответ NOX = компонент, не текст.
26. Агентные трейсы · видно «как думает» и что делает каждый исполнитель · Langfuse / OpenTelemetry [K] · map: живая панель «ход мысли», оценка исполнителей по Парето.
27. Долгая память со ссылками · граф памяти + поиск · Mem0 / Graphiti / pgvector [K] · map: «Память» мира, правка пользователем.
28. Жесты/камера/AR-управление · MediaPipe hand tracking · ВАУ: управление рукой в воздухе · MediaPipe [K] · map: опциональный режим навигации по 3D-миру.
29. Эмоциональная реакция интерфейса · цвет/дыхание ядра от тона диалога · ВАУ: «живой» ИИ · WebGL-шейдеры + sentiment [S] · map: аура NOX реагирует на тон.

## D. ВАУ-набор 2026 (веб)
30. Шейдерные фоны/ядро · WebGPU + Three.js/TSL; Spline, Rive (интерактивные анимации) [K] · map: ядро NOX и переходы между мирами.
31. View Transitions API + scroll-driven animations · нативные плавные переходы без тяжёлого JS [K] · map: смена миров/вкладок.
32. Lottie/Rive персонаж-ассистент · живой аватар с состояниями (слушает/думает/говорит) [K] · map: лицо NOX в чате.
33. Звуковой дизайн интерфейса · Howler.js / Tone.js, тихие UI-звуки [K] · map: отклики на действия, ambient по миру.

## E. Sci-fi идеи ИИ (спекулятивно, [S])
34. JARVIS-HUD · полупрозрачная панель телеметрии вокруг ядра (Iron Man) · map: статус сервера, обучения, очередей в одном HUD.
35. Westworld/«Her»-режим · непрерывный ambient-собеседник, помнит день, проактивно предлагает (фильм Her) · map: проактивные «инспектор»-отчёты по таймеру.
36. «Совет» как мультивселенная · параллельные ветки решения-близнецы, пользователь сливает лучшую (Dr. Strange/Everything Everywhere) · map: консилиум = ветки, выбор Парето.
37. Digital twin сервера · 3D-карта инфраструктуры NOX в реальном времени (Tron) · map: ускорение сервера/обучения видно вживую.

Итого пунктов: 37.
Приоритет Парето (первые 8): 12 Miro, 13 Kanban, 18 Google Workspace, 19 MCP-хаб, 1 Remotion, 8 Sworn-translation, 6 Penpot, 25 Generative UI.
