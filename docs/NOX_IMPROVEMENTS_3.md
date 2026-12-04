# NOX HELION - IMPROVEMENTS #3: что не хватает для ВАУ
Линза: шаблоны 2026, готовые супер-функциональные киты, недостающие WOW-детали UI. Формат: имя · что · почему вау · готовый кит/источник · NOX-map. Лицензии указаны по состоянию на знания автора; перед внедрением сверить в репо кита. Веб-live не трогать.

## A. Готовые киты/сборки (брать готовое, тонкий адаптер)
1. Tabler (MIT) · полный admin-kit: карточки, таблицы, формы, графики, иконки, dark · чистый плотный "пульт" без самописи · tabler.io · NOX: каркас панели Control/Admin, ванильный, без сборщика (CDN/CSS+JS).
2. CoreUI Free (MIT) · admin-kit с sidebar/header/footer, vanilla-вариант · готовая адаптивная оболочка · coreui.io · NOX: запасной каркас панели, если Tabler не зайдёт.
3. AdminLTE 4 (MIT) · Bootstrap-admin, много виджетов (info-box, timeline, kanban) · быстрые "боевые" виджеты · adminlte.io · NOX: виджеты статуса сервера/обучения.
4. Preline UI (MIT) · набор компонентов (tabs, dropdown, modal, stepper) на Tailwind + vanilla JS · аккуратные состояния · preline.co · NOX: меню/модалки/степперы.
5. daisyUI (MIT) · темы-слои поверх CSS, 30+ тем, один класс - новый вид · мгновенная смена "миров" · daisyui.com · NOX: 5 миров = 5 тем.
6. Web Awesome / Shoelace (MIT) · веб-компоненты (drawer, dialog, tabs, tooltip, color-picker) · работают в vanilla без фреймворка · shoelace.style · NOX: готовые drawer/dialog/tabs.
7. Framework7 (MIT) · iOS/Material mobile-kit: bottom tabbar, свайпы, sheet modal, pull-to-refresh · ощущение нативного приложения · framework7.io · NOX: мобильный режим 390px + нижнее меню.
8. Konsta UI / Ionic components (MIT) · нативные iOS/Android-компоненты · точные отклики кнопок · konstaui.com · NOX: ориентир по состояниям тач-кнопок.
9. Open WebUI / LibreChat (чат-кит; проверить лицензию/брендинг) · зрелый чат: стриминг, история, markdown, голос, RAG · "как у больших" · github.com/open-webui, danny-avila/LibreChat · NOX: эталон чата, заимствовать паттерны, не самопис.
10. Grafana-подход + uPlot / Apache ECharts (MIT/Apache-2.0) · быстрые живые графики · "пульс" GPU/loss/токенов в реальном времени · uplot, echarts.apache.org · NOX: дашборд обучения/сервера.
11. Cytoscape.js / sigma.js (MIT) · граф знаний/памяти · визуализация мозга NOX, живые связи · js.cytoscape.org, sigmajs.org · NOX: карта памяти/мира.
12. xterm.js + Monaco (MIT) · терминал и редактор в браузере · "пульт оператора" · xtermjs.org, microsoft/monaco-editor · NOX: консоль сервера и просмотр логов/кода.
13. Home Assistant-стиль карточек (Apache-2.0, ориентир) · плиточный пульт с кликабельными сущностями · мгновенная читаемость · home-assistant.io · NOX: плитки миров/модулей.

## B. Библиотеки эффектов и движения
14. GSAP (ныне бесплатный, вкл. плагины; проверить условия) · таймлайны, ScrollTrigger, Flip, SplitText · кинематографичные появления · gsap.com · NOX: вход в мир, переходы между мирами.
15. Motion (motion.dev, MIT) · лёгкие spring-анимации на WAAPI · живая "упругость" кнопок/панелей · motion.dev · NOX: микровзаимодействия.
16. Lenis (MIT) · плавный скролл · премиальное ощущение прокрутки · lenis.darkroom.engineering · NOX: лента чата/доков.
17. View Transitions API + scroll-driven animations (нативно, Chrome 2026) · морфинг между экранами без JS-библиотек · "app-like" переходы · developer.chrome.com/blog/new-in-web-ui-io26 · NOX: переход меню/страниц, fallback обязателен.
18. tsparticles / Vanta.js / OGL / Three.js (MIT) · частицы, шейдерные фоны, 3D-ядро · живой "мозг" на фоне · github.com/tsparticles, vantajs.com, threejs.org · NOX: ядро NOX, фон миров (лёгкий режим для слабых устройств).
19. Open Props (MIT) · готовые CSS-токены: тени, градиенты, easing, глубина · единая система глубины · open-props.style · NOX: токены тем.
20. Lottie / dotLottie (MIT) · векторные анимации иконок и состояний · живые иконки/лоадеры · lottiefiles.com · NOX: состояния "думает/слушает/ошибка".

## C. WOW-детали UI, которых не хватает
21. TOP-меню: sticky, glass-blur, сжимается при скролле, индикатор статуса (сервер/модель/обучение) живым пульсом · ощущение живой системы · NOX: единая шапка на всех страницах.
22. BOTTOM-меню (мобильное): 4-5 вкладок, safe-area, активная "капля" с морфингом, haptic-like отклик, скрытие при скролле вниз · как нативное приложение · Framework7/Konsta как образец · NOX: Чат, Миры, Пульт, Память, Ещё.
23. Состояния кнопок: default/hover/active/focus-visible/loading/success/error/disabled, у всех единое время и easing · ощущение качества · Open Props + Motion · NOX: единый компонент кнопки.
24. Скелетоны вместо спиннеров, оптимистичный UI, плавные появления списков (stagger) · "мгновенность" · GSAP/Motion · NOX: загрузка чата и дашбордов.
25. Печать/стриминг ответа с курсором и мягким проявлением токенов, остановка/продолжение · "живой" ИИ · паттерн ChatGPT/Open WebUI · NOX: чат.
26. Адаптив 390px → wide: контейнерные запросы (@container), clamp()-типографика, 1 колонка → 2 → 3-панельный пульт, сайдбар → bottom-nav · одинаково красиво везде · нативный CSS · NOX: проверка Playwright на 390/768/1280/1920.
27. Глубина/стекло/свет: многослойные тени, внутреннее свечение, noise-текстура, градиентные границы, курсорный "spotlight" на карточках · премиальная материальность · Open Props, CSS · NOX: карточки миров.
28. Командная палитра Ctrl/Cmd+K (cmdk-подобная; ninja-keys MIT) · быстрый доступ ко всему · "суперсила" · github.com/ssleptsov/ninja-keys · NOX: поиск по мирам/командам/памяти.
29. Звук и haptics: тихие UI-звуки, вибро на мобиле (navigator.vibrate), выключаемо · эмоция · Howler.js (MIT) · NOX: вход в мир, ответ готов.
30. prefers-reduced-motion, dark/light, high-contrast, фокус-кольца, a11y-аудит · профессиональность · axe-core (MPL-2.0) · NOX: обязательный гейт качества.
31. PWA: установка, офлайн-оболочка, push-готовность · "приложение на телефоне" · Workbox (MIT) · NOX: установка пульта на телефон.
32. Онбординг/первый запуск: короткий тур, подсказки, пустые состояния с иллюстрациями · первое впечатление · Driver.js / Shepherd (MIT) · NOX: первый вход.

## D. Студии, интеграции, концепты (кратко)
33. Студии-ориентиры по ВАУ: Active Theory, Resn, Locomotive, Darkroom · сайты-эталоны шейдеров/скролла · брать приёмы, не копировать · NOX: референсы для заставки и миров.
34. Интеграции: Telegram-бот пульта, webhook/ntfy-пуши о конце обучения, Home Assistant/MQTT как шина событий · NOX живёт 24/7 и сам пишет · NOX: уведомления сервера.
35. Концепт-площадки: Awwwards, Godly, Mobbin (паттерны мобильных меню), Dribbble · живой поток референсов под вкус · NOX: еженедельный сбор в docs/NOX_WOW_REFERENCES.md.
36. Дизайн-токены: Style Dictionary / Tokens Studio (Apache/MIT) · один источник темы для 5 миров · NOX: токены из ТЗ V29.3.

## E. Sci-fi идеи для ИИ
37. JARVIS-HUD (Iron Man) · полупрозрачный HUD с телеметрией и радиальными индикаторами вокруг ядра · вау "пульт командира" · NOX: главный экран пульта (SVG/Canvas).
38. "Her" OS1 / Samantha · тёплый голос, дыхание интерфейса, минимализм без кнопок, интонационный отклик · эмоциональная связь · NOX: голосовой режим с визуализацией дыхания.
39. Severance / Westworld "narrative"-панели и Ghost in the Shell "net-dive" · визуал погружения в слои памяти/мира · NOX: переход в мир как "ныряние" через слои.
