# NOX HELION — IMPROVEMENTS R2 #3: ВАУ-киты и UI-детали 2026 (только ПРОБЕЛЫ)

Линза: киты 2026 + UI-детали. Проверено на пересечение с NOX_UNIFIED_CONCEPT, NOX_IMPROVEMENTS_1..4, NOX_WOW_REFERENCES, NOX_FEATURE_CATALOG (grep: Aceternity, Magic UI, React Bits, Base UI, tweakcn, Theatre, Paper Shaders, Pretext, corner-shape, field-sizing, interpolate-size, scroll-state, dockview, dither/ASCII, MapLibre, MediaPipe, WebXR, splat, Streamdown = 0 упоминаний). Формат: имя · что · почему вау · реальный кит · map-to-NOX · почему-новое. Версии/лицензии сверять онлайн при внедрении; приоритет — концепция/ТЗ владельца на Диске (V29.3, 5 миров). Только для ops-activate, не web-live.

## A. Киты компонентов и реестры (брать готовое)
1. **Animated-registry слой** · копируемые анимированные блоки (текстовые эффекты, hero-фоны, bento, border-beam, marquee) · «дорогой» вид за часы, а не недели · React Bits, Magic UI, Aceternity UI, Motion Primitives (через shadcn-registry) · NOX: витрины миров, hero «Мостика», карточки · Новое: в доках только shadcn как токены, не анимированные реестры.
2. **21st.dev / shadcn-directory как каталог** · поиск готового блока по описанию, установка одной командой · «не писать своё» буквально · 21st.dev, ui.shadcn.com/docs/directory · NOX: шаг «найти готовое» в задачах дизайна · Новое: нет источника-каталога блоков.
3. **Base UI / Ark UI / React Aria** · headless-примитивы нового поколения (popover, combobox, tabs) с a11y · доступность без ручного ARIA · Base UI (MUI/Radix-авторы), Ark UI, React Aria Components · NOX: единый слой примитивов под 5 тем · Новое: Radix упомянут, альтернативы и выбор — нет.
4. **tweakcn / theme-генератор** · визуальный редактор токенов shadcn-темы с экспортом CSS-переменных · владелец крутит тему мира без кода · tweakcn.com (OSS) · NOX: редактор 5 тем миров на `/settings` · Новое: нет визуального редактора тем.
5. **HeroUI / Mantine** · полные готовые наборы с формами/датапикерами/нотификациями · резерв для админ-экранов, где эффекты не нужны · HeroUI, Mantine · NOX: служебные страницы (логи, очередь) · Новое: Tabler/CoreUI есть, React-наборов нет.

## B. Шейдеры, графика, 3D
6. **Paper Shaders** · готовые WebGL-шейдеры (mesh-gradient, grain-gradient, dithering, metaballs, liquid-metal, warp) как React-компоненты, ноль зависимостей · «живой» градиентный фон за 3 строки · @paper-design/shaders-react · NOX: фон каждого мира, орб, hero · Новое: доки говорят «Vanta/OGL/Three» (тяжело); лёгкого шейдер-кита нет.
7. **Dither/ASCII/halftone-пост-эффекты** · ретро-фактурная подача живой картинки · фирменный «киберпанк-оттенок», дёшево по GPU · paper-shaders dithering, postprocessing (pmndrs), shader-gradient · NOX: стиль мира «Бункер/Терминал» · Новое: 0 упоминаний.
8. **Gaussian Splat сцены** · фотореальное 3D-пространство из видео/фото в браузере · вход в «мир» как в реальное место · Spark (SparkJS), gsplat.js, Luma/Polycam экспорт · NOX: net-dive переход, лобби мира · Новое: 3D = three.js+TripoSR, сплатов нет.
9. **Theatre.js** · визуальный таймлайн-редактор поверх Three/DOM · кинематографичные интро и переходы без кода анимации вручную · @theatre/core+studio (Apache-2.0) · NOX: интро миров, онбординг-ролик · Новое: GSAP есть, визуальный секвенсор — нет.
10. **MapLibre + deck.gl** · карта/гео-слои, 3D-колонки, потоки · «глобус» активности агентов/серверов · MapLibre GL, deck.gl · NOX: карта инфраструктуры (если ≥2 хоста), «география» задач · Новое: 0.

## C. Современный CSS (нативный вау, без библиотек)
11. **corner-shape: squircle** · «суперэллипс»-углы как у iOS · мгновенно «дорогие» карточки/кнопки · CSS corner-shape (Chromium; fallback border-radius) · NOX: токен `--shape` на всех компонентах · Новое: 0.
12. **scroll-state() container queries** · стили по состоянию: stuck/snapped/scrollable · шапка меняется при прилипании без JS · CSS scroll-state, `container-type: scroll-state` · NOX: sticky top-menu сжимается нативно · Новое: в доках шапка через JS/scroll.
13. **interpolate-size + @starting-style + `<details>`** · плавное раскрытие height:auto, появление из display:none · аккордеоны/попапы без JS-высот · CSS interpolate-size, @starting-style, transition-behavior · NOX: инспектор, FAQ, карточки задач · Новое: популярно «popover», это дополнение.
14. **field-sizing: content** · textarea растёт по тексту сама · композер как в лучших чатах без JS · CSS field-sizing · NOX: поле ввода чата · Новое: 0.
15. **sibling-index()/sibling-count() stagger** · автоматическая каскадная задержка анимации списка в чистом CSS · stagger без GSAP · CSS sibling-index (проверить Baseline) · NOX: появление карточек/сообщений · Новое: stagger заявлен через GSAP/Motion.
16. **Anchor Positioning + popover=hint** · тултипы/меню привязаны к якорю нативно с авто-переворотом · без Floating UI · CSS anchor positioning · NOX: тултипы, контекст-меню, подсказки палитры · Новое: «popover» есть, anchor — нет.
17. **Variable & optical fonts (Fluid axes)** · вес/ширина/оптический размер плавно по состоянию · типографика «дышит» (hover утолщает, активное сжимает) · Inter/Geist/Recursive/Fraunces variable, Fontsource · NOX: заголовки миров, цифры метрик (tabular-nums) · Новое: шрифты — Geist Sans/Mono, оси не использованы.

## D. Текст, чат, стрим
18. **Pretext (text layout без DOM)** · измерение/раскладка многострочного текста вне reflow, ~120 fps · виртуальный чат без «прыжков» высоты, текст-вокруг-фигур · chenglou/pretext (TS, 2026) · NOX: виртуализация длинного чата, магазинная раскладка · Новое: 0; решает прыжки при стриме.
19. **Streamdown / markdown-стрим** · рендер незавершённого markdown/кода/таблиц без мерцания · «живой» ответ без глитчей на полусимволах · Streamdown (Vercel), Shiki-stream · NOX: чат, карточки ответов · Новое: Shiki упомянут, стрим-безопасный рендер — нет.
20. **Текст-эффекты токенов** · мягкое проявление по токену (blur→sharp), shimmer «думаю» · ответ выглядит осмысленным · React Bits Text, AI Elements Shimmer · NOX: стрим и статус «думает» · Новое: «курсор и проявление» есть общим пунктом, конкретных кит-компонентов нет.

## E. Раскладка, данные, ввод
21. **Dockable-рабочее пространство** · перетаскиваемые/плавающие панели, сохранение раскладки · «пилот-кабина» как IDE · dockview, FlexLayout, rc-dock · NOX: Мостик, студии (видео/музыка) · Новое: 3-панельный пульт описан фиксированно; перекладываемых панелей нет.
22. **Chart-кит дашбордов** · плотные красивые графики и спарклайны для телеметрии · Tremor, visx, Observable Plot, Apache ECharts · NOX: Витальность, GPU/VRAM, обучение · Новое: uPlot есть для скорости; витринного кита нет.
23. **Hand/Face tracking (MediaPipe)** · управление жестом/взглядом в браузере, локально · «Minority Report» без железа; paralax от головы · MediaPipe Tasks Web, eye-tracking по веб-камере · NOX: жест-пролистывание, ambient-режим реагирует на присутствие · Новое: 0 (только голос).
24. **Аудио-реактивный UI** · орб/фон реагируют на спектр голоса NOX и музыки · «живой» разум, видно что говорит · Web Audio AnalyserNode, Tone.js, wavesurfer · NOX: орб-присутствие, студия музыки · Новое: орб (Rive) есть, привязки к аудио-спектру нет.
25. **Spatial/Dynamic-Island статус** · прилипающая «капсула» с живой задачей (прогресс обучения, запись) расширяется при тапе · iOS-ощущение, всегда видно главное · Motion layout + Vaul/Sonner, Web Live-activity паттерн · NOX: мобильный пульт, статус обучения · Новое: toast/Sonner есть, постоянной морфирующей капсулы нет.

## Итог
Новых пунктов: **25** (A5, B5, C7, D3, E5). Топ-Парето (дёшево+вау): 6 Paper Shaders, 1 animated-registry, 11 corner-shape, 14 field-sizing, 12 scroll-state, 19 Streamdown, 4 tweakcn, 25 капсула-статус.
