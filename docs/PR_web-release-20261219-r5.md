# web-release r5 = r4 + mobile-r4 (319cceb) — НЕ мёржить без слова владельца
- Главная = экосистема: NOX ID, поиск по сервисам (Fuse), группы сервисов-органов, лента событий из /v7/state/notify + журнал (нет данных → «Событий пока нет»).
- Сервисы (Маркет) без цен/бейджей/фото; 4 вида solid/warm/glass/touch; статус из GET /v7/health/routes, иначе «Нет данных».
- Мобильная часть (mobile-r4): CORE8-орб, лист «Ещё», лист ИИ + createVoice. Слияние: tiles-status.js удалён как дубль провайдера; решения 15–18 (DESIGN_DECISIONS).
- Голос: один путь через лист ИИ, «Слушать» озвучивает ответ nox-chat; STOP-хоткей в nox-chat.
- Проверки: node --check src/*.js; design_check ok; refs 441/0; mk_line worst 3.14 (ночь+день); node --test 46/46. Браузерных замеров нет (OD-16).
- Студии: «Слои» (Konva 10, лассо, маска→Фото, WebP, апскейл/segment), «Граф-нод» (litegraph → ComfyUI API-prompt, docs/FLOW_CONTRACT.md), «Видео-монтаж» (in/out, субтитры, EDL/VTT, docs/VIDEO_CONTRACT.md), Persona (Character Card v3), Холст (PNG), Музыка (стемы/подкаст HOLD), Голос (TTS/Smart Turn из /v7/voice/status), Фото (steps/cfg/sampler/size/LoRA/mask). Эндпоинты K1 отсутствуют → HOLD, «успех» не рисуется.
- Тесты: node --test 50/50 (voice, ai-h11, flow, vedit, persona-card).
- Круг 2 студий: Сервисы (страница сервиса: статус/события, закрепить, копировать, соседние), Холст (библиотеки .excalidrawlib), Код-студия (терминал через K1 lane с подтверждением, docs/CODE_CONTRACT.md), Persona (форма карточки: стиль/голос/память, локально), мультитрек, mermaid→Excalidraw, keyframes.
