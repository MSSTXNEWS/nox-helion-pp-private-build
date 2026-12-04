# NOX / Резонанс — ВАУ-референсы (дизайн-бенчмарки)

Дата: 2026-12-04. Только для вдохновения и техник, без копирования ассетов.
Статус проверки: OK = страница получена через WebFetch; META = живая, но контент только JS/метаданные; UNVERIFIED = не удалось открыть.
Ограничение: Резонанс остаётся компактным/плотным (как Claude/ChatGPT); стек vanilla-JS + marked + DOMPurify.

## 1. Award-winning «вау»

1. **Lusion** — https://lusion.co — OK (live, © 2026). Awwwards Site of the Year 2023 (Lusion v3, подтверждено в Hall of Fame annuals.awwwards.com). Вау: 3D-сторителлинг, scroll-ритм, счётчики и карточки проектов.
   Взять: (а) один «hero»-момент на пустом чате (мягкий WebGL/canvas-градиент или CSS-аврора за приветствием, гасится при первом сообщении); (б) числовые счётчики с easing для статуса сервера/токенов.
2. **Active Theory** — https://activetheory.net — META (live, контент только в JS). Awwwards SOTY 2018 и 2021 (Hall of Fame). Вау: иммерсивный WebGL, студия-эталон интерактива.
   Взять: (а) плавные page-переходы между экранами/мирами (View Transitions API, crossfade 200-300 мс); (б) курсор-реакция на hover только на десктопе, без влияния на плотность.
3. **Raycast** — https://www.raycast.com — META (live, актуальный контент Raycast 2.0). Вау: тёмный стеклянный (glass) премиум, скриншоты UI с подсказками хоткеев.
   Взять: (а) kbd-бейджи горячих клавиш в подсказках/меню (Cmd+K палитра команд); (б) полупрозрачные панели backdrop-filter: blur + тонкий 1px бордер rgba(255,255,255,.08).

Не подтверждены: победители Awwwards SOTY 2024/2025 и сайты из списка победителей (Hall of Fame отдал только до 2023, annuals.awwwards.com позже блокирует роботов). Для свежих вручную смотреть https://www.awwwards.com/websites/sites_of_the_day/ (UNVERIFIED, из песочницы недоступен).

## 2. Лучшие AI-чат / продуктовые UI

4. **Claude.ai** — https://claude.ai — UNVERIFIED (fetch отказал; описание по сравнительным разборам aiuxplayground.com). Вау: спокойный композер, модель и effort видны до отправки, чипы контекста, artifacts-панель.
   Взять: (а) строка модели/режима прямо в композере; (б) артефакт/код в боковой панели вместо раздувания ленты (сохраняет плотность).
5. **ChatGPT** — https://chatgpt.com — UNVERIFIED напрямую (описание по aiuxplayground.com). Вау: один «+» для вложений/инструментов, съёмные чипы-области, метки результата вместо имён моделей.
   Взять: (а) единое «+»-меню вместо ряда кнопок; (б) убираемые чипы режимов над полем ввода.
6. **Perplexity** — https://www.perplexity.ai — META (live, production). Вау: ответы с цитатами-источниками и follow-up; чипы режимов внутри строки запроса.
   Взять: (а) нумерованные ссылки [1] -> компактный ряд источников под ответом (после DOMPurify); (б) follow-up чипы 1 строкой под последним ответом.
7. **Vercel AI Elements** — https://elements.ai-sdk.dev — OK (live; в конце ноября 2026 переезжает в shadcn/ui). Вау: готовая анатомия чата: Conversation, Message, Reasoning, Sources, Prompt Input, Chain of Thought, Shimmer, Tool.
   Взять: (а) сворачиваемый блок Reasoning/Chain of Thought с shimmer-индикатором во время стрима; (б) карточка Tool-вызова (имя, статус, свёрнутый вывод) как <details>.

## 3. Референсные дизайн-системы

8. **Radix Colors** — https://www.radix-ui.com/colors — OK. Вау: 12-ступенчатые шкалы с назначением каждой ступени (фон, интерактив, бордер, solid, текст), alpha-варианты, контраст по APCA.
   Взять: (а) токены --gray-1..12 + --accent-1..12 как CSS custom properties, темы переключать классом на контейнере; (б) alpha-шкалы для оверлеев и hover без пересчёта цветов.
9. **GitHub Primer** — https://primer.style/foundations/color — OK (контент получен). Вау: функциональные токены по ролям --fgColor-*, --bgColor-*, --borderColor-*, pattern-токены (button, control, overlay) со состояниями.
   Взять: (а) нейминг токенов по роли/состоянию вместо хардкода hex; (б) единые focus-ring токены для клавиатурной доступности.
10. **IBM Carbon** — https://carbondesignsystem.com/elements/color/overview/ — OK (страница обновлена 2026-09-25). Вау: слоистая модель тёмных тем (G90, G100): каждый слой на ступень светлее.
    Взять: (а) elevation через ступени фона (sidebar -> лента -> карточка -> поповер) вместо теней; (б) 8px-сетка и компактные размеры контролов.
11. **Vercel Geist** — https://vercel.com/geist/introduction — OK. Вау: высококонтрастные цвета, Geist Sans/Mono, пресеты материалов (радиусы, заливки, обводки, тени).
    Взять: (а) пара Sans+Mono, моноширинный для кода/метрик; (б) набор «материалов» радиусов/теней как 3-4 CSS-пресета.
12. **shadcn/ui** — https://ui.shadcn.com — OK (live, есть dark-toggle). Вау: копируемые доступные компоненты, тематизация через CSS-переменные.
    Взять: (а) схему переменных --background/--foreground/--muted/--border/--ring; (б) паттерн Command-палитры (Cmd+K) как vanilla-модуль.

## 4. Тёмные, премиальные, плотные

13. **Linear** — https://linear.app — OK (live, changelog от 2026-12-03, theme-color #08090a). Блог «How we redesigned the Linear UI» (https://linear.app/now/how-we-redesigned-the-linear-ui) подтверждает: тема из 3 входов (base, accent, contrast) вместо 98 переменных, LCH-генератор, Inter Display для заголовков + Inter для текста, повышенная плотность навигации и меньше визуального шума.
    Взять: (а) генерация всей темы из base/accent/contrast (3 переменные + color-mix()/oklch) вместо ручной палитры; (б) нейтральный, почти не синий near-black фон (#08090a), 1px полупрозрачные разделители, Inter Display для заголовков.
14. **Raycast** (см. п.3) — вторая плотная тёмная опора: компактные списки со shortcut-подсказками, стеклянные панели.

## Что делать в первую очередь (Парето)
1. Токены: Radix-шкала 1..12 + Primer-нейминг + Linear-генерация темы (oklch/color-mix).
2. Слои фона по Carbon вместо теней.
3. Reasoning/Tool как сворачиваемые блоки + shimmer при стриме (AI Elements).
4. Cmd+K палитра + kbd-бейджи (Raycast/shadcn).
5. Один wow-момент: аврора/canvas на пустом чате (Lusion/Active Theory), выключается при prefers-reduced-motion.

---

# Каталог ~100 микро-деталей «вау» (расширение)

Легенда источников: [V] = подтверждено fetch на уровне сайта/экосистемы (Linear, Radix, Carbon, Primer, AI Elements, Raycast, shadcn, Geist, Perplexity). [U] = UNVERIFIED: приём широко известен, но конкретную реализацию у указанного автора я не открывал (проверка сайтов sonner, MDN View Transitions, animations.dev не удалась из-за блокировки запросов). Все how-to: vanilla JS, CSS custom properties, marked + DOMPurify, компактная плотность (контролы 28-32px, шрифт 13-14px).
Общее правило: анимации только transform/opacity, 120-200 мс, `prefers-reduced-motion` гасит всё.

## A. Кнопки (15)
1. Press-scale · Linear/Raycast [U] · `:active{transform:scale(.97)}` + transition 80мс.
2. Hover-подсветка границы · Primer (токены borderColor-emphasis) [V токены] · на hover менять только `--btn-border` токеном.
3. Radial glow за курсором · Linear/Vercel [U] · pointermove пишет `--mx/--my`, фон `radial-gradient(at var(--mx) var(--my), rgba(255,255,255,.08), transparent 60%)`.
4. Ripple · Material [U] · span в точке клика, scale 0->2 + fade, удалять по `animationend`.
5. Magnetic · студийные сайты (Lusion-класс) [U] · translate кнопки на 15% вектора до курсора в радиусе 60px; только для hero-CTA, не в плотных рядах.
6. Loading -> success морф · Vercel/Geist [U] · `data-state=loading|done`, спиннер заменяет иконку, ширина фикс (min-width), через 1.2с галочка.
7. Disabled с причиной · Primer [U] · `aria-disabled` + tooltip «почему».
8. Split-button (действие + стрелка меню) · GitHub [U] · две кнопки в одном контейнере, общий border-radius.
9. Иконка-кнопка с tooltip и kbd · Raycast [V] · `title` заменить на свой tooltip с `<kbd>`.
10. Toggle-кнопка с pressed-состоянием · Radix Toggle [V примитив] · `aria-pressed` + стиль по атрибуту.
11. Кнопка копирования -> галочка 1.5с · GitHub/ChatGPT [U] · после clipboard.writeText подмена иконки.
12. Кнопка «стоп» заменяет «отправить» во время стрима · ChatGPT/Claude [U] · один элемент, смена `data-state`.
13. Градиентная обводка (conic) на primary · Linear-стиль [U] · `@property --angle` + conic-gradient border, медленное вращение на hover.
14. Shine-sweep · маркетинг-сайты [U] · псевдоэлемент `::after` с наклонным градиентом, translateX на hover.
15. Focus-visible кольцо 2px · Radix/Primer (`--focus-outlineColor`) [V] · `:focus-visible{outline:2px solid var(--ring);outline-offset:2px}`.

## B. Меню (14)
16. Cmd+K палитра команд · Raycast/shadcn Command [V] · модал с input, фильтр по массиву, ↑↓/Enter, группы.
17. Fuzzy-поиск с подсветкой совпадений · Raycast [U] · скоринг подпоследовательности + `<mark>`.
18. Появление меню scale .96->1 + fade, origin у триггера · Radix (Popover/DropdownMenu) [V примитив] · `transform-origin` из позиции триггера, 120мс.
19. Stagger пунктов · [U] · `animation-delay: calc(var(--i)*20ms)`, максимум 8 пунктов.
20. Context menu по ПКМ в ленте/сайдбаре · Radix ContextMenu [V примитив] · `contextmenu` event, позиция с клэмпом по viewport.
21. Вложенные подменю с «безопасным треугольником» · Radix/macOS [U] · задержка закрытия 150мс или проверка вектора курсора.
22. Typeahead по меню · Radix [U] · буфер символов 500мс -> фокус на совпавший пункт.
23. Roving tabindex + стрелки · Radix [V keyboard nav] · один `tabindex=0`, остальные -1.
24. Выделение пункта «скользящей» подложкой · Vercel nav [U] · один абсолютный div едет к hovered пункту (transform + width).
25. Radial/pie меню для быстрых действий · игровые UI [U] · опционально; 6 секторов по conic-gradient, только на долгом нажатии.
26. «+»-меню композера · ChatGPT/Claude/Perplexity [V через teardown] · один «+» вместо ряда кнопок.
27. Model selector с описанием и kbd · AI Elements Model Selector [V] · список с группами, текущий отмечен.
28. Закрытие по Esc/клику вне + возврат фокуса · Radix [V] · сохранить `document.activeElement` перед открытием.
29. Popover на Popover API (`popover`, top layer) · веб-платформа [U] · без z-index войн, light-dismiss бесплатно.
30. Подсказки kbd справа в каждом пункте · Raycast [V] · `margin-left:auto` + `<kbd>`.

## C. Движение (14)
31. Единые токены easing/duration · Material 3 motion (сайт не открылся) [U] · `--ease-out:cubic-bezier(.2,.8,.2,1); --dur-1:120ms; --dur-2:200ms`.
32. View Transitions API для смены экранов · MDN [U] · `document.startViewTransition(()=>render())`, fallback без анимации.
33. FLIP для перестановки списка чатов · Flip-техника [U] · измерить до/после, invert transform, play.
34. Shimmer-текст во время «думаю» · AI Elements Shimmer [V] · `background-clip:text` + анимированный gradient.
35. Потоковый вывод с плавным проявлением новых токенов · чат-продукты [U] · оборачивать новые слова в span с fade 150мс (после DOMPurify, на уровне DOM-вставки).
36. Fade-edge у прокрутки · [U] · `mask-image: linear-gradient` сверху/снизу контейнера.
37. Параллакс фона на pointermove · Lusion/Active Theory-класс [V классом] · 2-3 слоя с translate 4-12px; только пустое состояние.
38. Scroll-driven анимации (`animation-timeline: scroll()`) · CSS [U] · появление шапки/тени при прокрутке без JS.
39. Spring-подобная кривая · [U] · `linear()` easing с точками пружины для открытия панелей.
40. Анимация высоты `<details>`/Reasoning · AI Elements Reasoning [V компонент] · `grid-template-rows:0fr -> 1fr`.
41. Анимация появления сообщения (translateY 4px + fade) · [U] · 160мс, только последнее сообщение.
42. Плавная смена темы кругом от кнопки · View Transitions + clip-path [U] · `clip-path: circle()` от координат клика.
43. Number ticker (счётчики) · Lusion-класс [V классом] · rAF + easeOutCubic по `textContent`, `font-variant-numeric:tabular-nums`.
44. Прогресс-бар с неопределённым состоянием · Carbon/Primer [U] · translateX у полосы 30% ширины.

## D. Обратная связь (15)
45. Toast-стек со сжатием и свайпом · sonner (shadcn) [U, сайт не открылся] · контейнер `aria-live=polite`, лимит 3, авто-скрытие 4с.
46. Toast promise: loading -> success/error · sonner [U] · одна функция принимает Promise.
47. Skeleton-загрузка по форме контента · Carbon/Primer [U] · блоки с shimmer-градиентом.
48. Empty states с одной подсказкой и CTA · Linear [U] · иконка 24px + строка + кнопка.
49. Inline-валидация с иконкой и aria-describedby · Primer [U].
50. Optimistic UI: сообщение сразу в ленте, ошибка -> «повторить» · чат-продукты [U].
51. Индикатор соединения (точка online/stream) · [U] · цветная точка + tooltip, пульс при стриме.
52. Тактильный отклик `navigator.vibrate(10)` · мобильные [U] · на важные действия, с проверкой поддержки.
53. Подсветка изменённой строки (flash 600мс) · GitHub [U] · класс `.flash` с fade фона.
54. Счётчик символов/токенов в композере · Claude/ChatGPT [U] · появляется при >80% лимита.
55. Подтверждение деструктивных действий «Undo 5с» вместо диалога · Gmail/Linear [U] · toast с Undo, реальное удаление по таймеру.
56. Прогресс загрузки вложений на чипе · Perplexity/ChatGPT чипы [V через teardown] · кольцо SVG stroke-dashoffset.
57. Tooltip с задержкой 400мс и мгновенный после первого · Radix Tooltip (skipDelayDuration) [V примитив] · общий таймер «прогрето».
58. Статус ошибки с кодом и кнопкой «скопировать лог» · [U].
59. Звук-подтверждение (опционально, по умолчанию выкл) · [U] · короткий WebAudio клик 20мс.

## E. Навигация (12)
60. Cmd+K + `?` оверлей всех горячих клавиш · Linear/Raycast [V Raycast kbd] · модал-таблица из одного реестра хоткеев.
61. Единый реестр действий (id, label, kbd, run) · Raycast/Linear [U] · палитра, меню и оверлей читают один массив.
62. Последовательности клавиш `g` затем `c` · Linear/GitHub [U] · буфер 800мс.
63. Сворачиваемый сайдбар с запоминанием · Linear [V плотность навигации] · `localStorage`, ширина через CSS var.
64. Закреплённые/недавние чаты секциями · ChatGPT/Claude [U].
65. Breadcrumb/заголовок чата с inline-переименованием · Linear/Notion [U] · dblclick -> contenteditable, Enter/Esc.
66. Inline edit в ленте (правка отправленного) · ChatGPT/Claude [U] · textarea на месте сообщения.
67. Якорь «вниз» с бейджем новых · мессенджеры [U] · IntersectionObserver на последнем сообщении.
68. Поиск по чатам с контекстом и подсветкой · [U].
69. Deep-link на сообщение (`#msg-id`) + flash · GitHub [U].
70. Skip-link и landmarks · Primer/Carbon a11y [V системы] · первая фокусируемая ссылка «к вводу».
71. Фокус в поле ввода по `/` или на любой печатный символ · GitHub `/` [U].

## F. Темы (12)
72. Тема из 3 входов (base/accent/contrast) · Linear [V] · `oklch(from var(--base) ...)` / `color-mix` для производных.
73. Шкала 1..12 с назначением ступеней · Radix Colors [V] · 1-2 фон, 3-5 интерактив, 6-8 бордер, 9-10 solid, 11-12 текст (маппинг из общих знаний).
74. Тёмные слои «каждый на ступень светлее» · Carbon [V] · `--layer-1..3`.
75. Токены по роли/состоянию · Primer [V] · `--fg-muted`, `--bg-hover`, `--border-emphasis`.
76. Alpha-шкалы для оверлеев · Radix [V] · hover = `--gray-a3`.
77. Переключение класса темы на контейнере · Radix [V] · `.dark` на корне, `color-scheme`.
78. `prefers-color-scheme` + ручной override · shadcn [V toggle] · три состояния system/light/dark.
79. `prefers-contrast` / повышенный контраст · Linear (contrast variable) [V] · третий вход темы.
80. Акцентный цвет пользователя · Linear/GitHub [U] · одна переменная, всё остальное производное.
81. Пара Sans+Mono · Geist [V] · mono для кода/метрик, `tabular-nums`.
82. Presets радиусов/обводок/теней (3-4) · Geist Materials [V] · `--mat-flat/raised/overlay`.
83. Светлая тема без «белого ожога» (#fafafa, не #fff) · [U].

## G. Delight / «вау» (18)
84. Приветствие по времени суток и имени · [U].
85. Aurora/mesh-градиент на пустом чате · Lusion/Active Theory-класс [V классом] · 2 blur-радиал-градиента, медленный drift, off при `reduced-motion`.
86. Курсорный spotlight на карточках · Linear/Vercel [U] · `--mx/--my` как у кнопки.
87. Confetti на редких событиях (первый экспорт, завершение обучения) · [U] · canvas 40 частиц, 1.2с.
88. Пасхалка: Konami/триггерная фраза · [U].
89. «Печатная машинка» для приветствия/подсказок · [U] · один раз за сессию.
90. Подсказки-чипы (3 примера запроса) с перелистыванием · Perplexity/ChatGPT [V через teardown].
91. Follow-up чипы под ответом · Perplexity [V live, детали из общих знаний].
92. Карточка источника при hover на [1] · Perplexity [U] · popover с favicon/доменом.
93. Свёрнутый Chain of Thought с длительностью «думал 12с» · AI Elements [V] · таймер между first token и началом ответа.
94. Tool-card со статусом (queued/running/done) · AI Elements Queue/Task/Tool [V].
95. Checkpoint/ветка разговора · AI Elements Checkpoint [V] · маркер «вернуться сюда».
96. Подсветка кода + кнопка copy/wrap в углу блока · ChatGPT/Claude [U] · marked renderer + DOMPurify.
97. Умный пустой экран «миры» (5 миров NOX) с превью · NOX-ТЗ [U] · карточки-переключатели.
98. Звёздный/частичный фон за заголовком (canvas, 30fps cap) · Active Theory-класс [V классом].
99. Микро-копирайтинг статусов («думаю…», «ищу…») вместо спиннера · Claude/Perplexity [U].
100. Режим «фокус»: скрыть сайдбар и хром до ввода · [U] · класс на `body`, transition 200мс.

## Экосистемы: как держат согласованность (что красть)
- **Linear** [V] — одна генерация темы из 3 входов; плотная навигация; единые хоткеи. Брать: тема-генератор, реестр действий, `g`-последовательности.
- **Radix** [V] — headless-примитивы: фокус, клавиатура, ARIA отделены от стиля; 12-ступенчатые цвета. Брать: модуль «поведение отдельно, вид токенами» (menu/popover/tooltip как ~3 vanilla-класса).
- **Vercel Geist** [V] — Sans+Mono, материалы. Брать: 3-4 пресета материала на все поверхности.
- **shadcn/ui** [V] — CSS-переменные как контракт темы, копируемые компоненты. Брать: контракт `--background/--foreground/--muted/--border/--ring`.
- **Raycast** [V] — один реестр команд питает палитру, меню, подсказки kbd. Брать: единый `ACTIONS[]`.
- **GitHub Primer** [V] — функциональные токены по роли/состоянию, pattern-токены. Брать: нейминг и общий focus-ring.
- **IBM Carbon** [V] — слои фона вместо теней, сетка 8px. Брать: elevation = ступень фона.
- **Vercel AI Elements** [V] — каталог чат-компонентов (Reasoning, Shimmer, Tool, Queue, Checkpoint, Inline Citation). Брать: анатомию стрим-сообщения.

Принцип согласованности: один источник правды (токены + реестр действий + набор easing/duration), все поверхности (чат, сайдбар, палитра, тосты) читают его; новый эффект добавляется как токен/примитив, а не локальный CSS.

Не открывал (запрос заблокирован): sonner.emilkowal.ski, MDN View Transition API, animations.dev, m3.material.io/motion. Атрибуции [U] требуют проверки перед показом владельцу как «у X сделано именно так».

---

# Раздел 3. «Из будущего»: футуристичные сайты и экосистемы (2026-12-04)

Не дублирует 13 сайтов раздела 1 (Lusion, Active Theory, Raycast, Linear и др.). Статусы: OK = получено WebFetch; META = живая, но видны только метаданные/JS; UNVERIFIED = не подтверждено.
Правило для Резонанса: «будущее» только в оболочке (пустой экран, шапка, палитра, оверлеи), плотная лента сообщений остаётся спокойной. Всё гасится по `prefers-reduced-motion`, canvas ограничен 30 fps и ставится на паузу при `document.hidden`.

## 3.1 Футуристичные сайты и студии

1. **Unseen Studio** — https://www.unseen.co — OK (live, © 2026). Вау: вход-«ворота» (Enter / Enter without audio), «Drag to explore our world» (перетаскиваемое пространство), «Click & Hold», опциональный звук, фильтр проектов Branding/Digital/Motion/Experiment.
   Взять: (а) press-and-hold подтверждение опасных действий (кольцо заполняется 600 мс, pointerdown/up + CSS `conic-gradient`); (б) заставка при первом запуске с выбором «со звуком / без» (один раз, `localStorage`).
2. **Basement Studio** — https://basement.studio — OK (live, тёмная схема, услуга «3D & Motion Design», полноэкранное меню с `Close [ESC]`). Вау: тёмный брутальный стиль с 3D.
   Взять: (а) полноэкранный оверлей-меню/палитра с подсказкой `[ESC]` в углу; (б) моно-типографика меток в квадратных скобках для статусов (`[STREAMING]`).
3. **Bruno Simon — portfolio** — https://bruno-simon.com — OK (live; весь сайт это 3D-мир, где ездят на машинке; серверные функции типа счёта кругов отключены). Вау: игра вместо навигации.
   Взять: (а) «пасхалка-мир»: скрытый режим, включается хоткеем, где фон чата реагирует на курсор (лёгкий canvas); (б) физика-подобная инерция у перетаскиваемых панелей (rAF + затухание скорости).
4. **Resn** — https://resn.co.nz — META (агентство, на снимке только метаданные; Awwwards SOTY 2020 и 2022 из Hall of Fame раздела 1). Вау: экспериментальные интерактивные кампании.
   Взять: идеи только по их кейсам после ручного просмотра; без деталей реализации (не проверено).
5. **Cuberto** — https://www.cuberto.com — OK (© 2026, showreel-видео в шапке, карточки услуг). Вау: кинематографичный showreel и кастомный курсор-стиль студии (курсор по общеизвестным кейсам, UNVERIFIED на этом снимке).
   Взять: (а) кастомный курсор-«пузырь» над интерактивными зонами, `mix-blend-mode:difference`, только `(pointer:fine)`; (б) autoplay muted loop видео-фон пустого экрана.
6. **Obys** — https://obys.agency — OK (live, © 2026). Вау: переключатель вида работ Vertical / Horizontal / Grid, дублированные списки для бесконечной бегущей строки.
   Взять: (а) переключатель вида списка чатов (список / сетка карточек) одним сегмент-контролом; (б) marquee из `animation: translateX(-50%)` с дублированным контентом для ленты «миров».
7. **Locomotive** — https://www.locomotive.ca — OK (Монреаль, © 2026; у них же Locomotive Scroll, https://scroll.locomotive.ca, UNVERIFIED подробности). Вау: образцовая работа со скроллом, ссылка на их смусс-скролл.
   Взять: (а) parallax-слои через CSS `animation-timeline: scroll()` (без JS); (б) см. Lenis ниже.
8. **Dogstudio** — https://www.dogstudio.co — OK по снимку (live; посимвольно разбитые заголовки, showreel с «Toggle sound», сетка кейсов с «Discover»; название студии и атрибуцию тегов проверять по сайту, UNVERIFIED). Вау: посимвольная анимация заголовков.
   Взять: stagger по буквам для приветствия пустого экрана (split по `Array.from(text)`, `animation-delay: calc(var(--i)*18ms)`), один раз за сессию.
9. **Awwwards — недавние Sites of the Day** — https://www.awwwards.com/websites/sites_of_the_day/ — OK, но снимок свежий только до июля 2025: U x Machina (09.07.2025, Developer Award), The ADHD experience, Homerun (Developer Award), Duroc, Studio Nuts (Developer Award). URL самих сайтов не получены: UNVERIFIED. Использовать как поисковую ленту «вау»-идей, а не как готовый список.

## 3.2 Инструменты-экосистемы «из будущего» (то, на чём это делается)

10. **Lenis** — https://lenis.dev — OK. <5 КБ, `new Lenis()`, вертикаль/горизонталь, snap, инерция, единый «ход» колеса/трекпада/тача, синхронизация WebGL и DOM. Вау: ощущение «масла» при скролле.
    Взять: мягкая инерция только для пустого/лендинг-экрана и палитры. В ленте чата оставить нативный скролл (плотность, a11y, `scroll-anchoring`).
11. **GSAP** — https://gsap.com — OK. Теперь бесплатна для всех (заявление на странице, при поддержке Webflow); плагины ScrollTrigger, SplitText, Flip. Вау: стандарт индустрии для таймлайнов.
    Взять: идею Flip (FLIP-перестановка списка) и SplitText; реализовывать на WAAPI вручную (~30 строк), чтобы не тащить библиотеку.
12. **Rive** — https://rive.app — OK. 2D/3D движок интерактивных анимаций со State Machine, веб-рантайм JS (MIT, без роялти). Вау: анимации реагируют на состояния продукта.
    Взять: один маленький `.riv` для «думающего» индикатора с состояниями idle/thinking/streaming/error вместо CSS-спиннера (опционально, один рантайм ~ десятки КБ, UNVERIFIED размер).
13. **WebGL Fluid Simulation** — https://webgl-fluid-simulation.vercel.app — META (демо жидкостной симуляции, заявлена работа на мобильных; авторство и лицензия UNVERIFIED). Вау: дымчатая жидкость под курсором.
    Взять: фон пустого экрана «жидкая аврора» на 1 canvas, разрешение симуляции 128, пауза при потере фокуса; fallback на CSS-градиент.
14. **three.js examples** — https://threejs.org/examples/ — META (каталог демо, содержимое на снимке не видно). Вау: шейдеры, частицы, постобработка.
    Взять: готовые частицы/звёздное поле как референс для «hero»; грузить лениво (`import()`), только после первого простоя.

## 3.3 Дизайн-языки и экосистемы «из будущего»

15. **Apple Liquid Glass (Materials, HIG)** — https://developer.apple.com/design/human-interface-guidelines/materials — OK. Вау: «жидкое стекло» как отдельный функциональный слой для навигации/контролов над контентом. Правила из HIG: не использовать в слое контента, применять экономно, варианты regular (блюр + корректировка яркости, для текста) и clear (для богатых фонов, +тёмное затемнение 35% над светлым фоном), вибрантные цвета на материалах.
    Взять: (а) стекло ТОЛЬКО для шапки, композера, палитры и поповеров: `backdrop-filter: blur(16px) saturate(1.4)` + 1px светлый бордер; лента сообщений без стекла; (б) два пресета `--glass-regular` (для текста) и `--glass-clear` (над авророй) + затемнение, а при `prefers-reduced-transparency` / `prefers-contrast` fallback на сплошной слой Carbon.
16. **Apple visionOS HIG** — https://developer.apple.com/design/human-interface-guidelines/designing-for-visionos — OK. Вау: окна-плоскости в пространстве, иммерсия по уровням, «стекло» адаптируется к фону. Принципы: минимально нужный уровень иммерсии для каждого момента, окна для привычных задач, комфорт и отсутствие резкого движения.
    Взять: (а) «уровни иммерсии» в Резонансе: Compact (по умолчанию) -> Focus (скрыт хром) -> Ambient (фон-аврора, только на пустом экране); (б) hover-«приподнимание» карточки на 2-4 px и лёгкий наклон (`perspective` + `rotateX/Y` по `pointermove`, максимум 4°) только на крупных карточках миров.
17. **HUDS+GUIS** — https://www.hudsandguis.com — OK (live, статьи до «2026 Recap», разборы HUD/GUI из фильмов, игр, сериалов, теги holographic/schematics/cockpit; ссылка на книгу FUI). Вау: каталог sci-fi интерфейсов и FUI-культуры.
    Взять: (а) HUD-акценты в статусной строке: тонкие уголки-рамки (`::before/::after` с `border` на 2 углах), моно-цифры, тикающие значения; (б) «прицельные» метки загрузки (бегущая линия 1px) вместо спиннера.
18. **Nothing (дизайн-язык бренда)** — https://www.nothing.tech — частично OK (магазин открыт, Ear (note) только по waitlist; про dot-matrix и монохром на снимке подтверждения нет: UNVERIFIED). Вау: узнаваемая смелая индустриальная эстетика бренда.
    Взять: только после ручного просмотра сайта; потенциально точечная пиксельная/dot-matrix индикация (CSS `radial-gradient` сетка точек) для индикатора стрима.

## 3.4 Приёмы «из будущего» для Резонанса (производительно и компактно)
1. **Glass-слой** для шапки/композера/палитры по Liquid Glass (см. п.15); контент без стекла.
2. **Aurora/fluid-фон** пустого экрана: CSS-градиенты, либо 1 canvas, 30 fps, пауза в фоне, off при `reduced-motion`.
3. **Press-and-hold подтверждение** (Unseen) для удаления чата/сброса.
4. **HUD-уголки и моно-метки** `[STREAMING]` (Basement/HUDS+GUIS) в статусной строке.
5. **Курсорный spotlight + лёгкий tilt** на карточках миров (visionOS-приподнимание), только `(pointer:fine)`.
6. **Уровни иммерсии** Compact/Focus/Ambient как переключатель режима вида.
7. **Посимвольное приветствие** (Dogstudio-класс) один раз за сессию.
8. **Rive/CSS-индикатор состояний** idle/thinking/streaming/error.
Безопасность/производительность: анимировать только transform/opacity, `will-change` точечно, `IntersectionObserver` для остановки, `prefers-reduced-motion` и `prefers-reduced-transparency` обязательны, тяжёлое (three.js, fluid) подгружать лениво после первого простоя.

Не подтверждено: победители Awwwards после июля 2025 (в снимке нет), URL сайтов-победителей, авторство/лицензия WebGL Fluid Simulation, размер Rive-рантайма, dot-matrix у Nothing, реализация конкретных эффектов в Cuberto/Dogstudio/Resn (смотрелась только разметка).

---

# Раздел 4. Фичи и функции («полезно И вау»)

Источники проверки (fetch, 2026-12-04): aiuxplayground.com (сравнения output/composer, [A]), saasui.design/ai-chat-interface-design ([S], заявления страницы, не независимо проверены), eug.github.io разбор интерфейса ассистента ([E]), elements.ai-sdk.dev (список компонентов, [AE]). [U] = UNVERIFIED: фича широко известна, но в этих источниках не подтверждена. ★ = высокая ценность (Pareto). Уже покрытое в разделах 1-3 и каталоге из 100 пунктов (Cmd+K, `?`-оверлей, g-последовательности, shimmer, Reasoning-блок, toast Undo, follow-up чипы, source hover-card, copy->галочка, stop/send, inline-rename, scroll-to-latest) не повторяется.
Стек: vanilla JS, marked, DOMPurify; данные в `localStorage`/IndexedDB; без новых зависимостей.

## 4.1 Ввод и композер
1. ★ **Слэш-команды `/`** (меню с фильтром: /model, /summarize, /table, /clear) · Claude/ChatGPT [U] · полезно: действия без мыши · `input` слушает начало строки `/`, показ списка из реестра ACTIONS, Enter выполняет.
2. ★ **Шаблоны/сниппеты промптов с переменными `{{тема}}`** · ChatGPT prompt starters [S], Notion AI starters [S] · один клик вместо набора · массив шаблонов в `localStorage`, подстановка и курсор на первую `{{}}`.
3. ★ **Быстрый переключатель модель/режим/effort в композере** · Claude (model и effort видны до отправки) [A], ChatGPT picker с тирами [S] · цена/качество под контролем · `<button>` + popover, значение уходит в payload запроса и в `data-*` строки.
4. **Режимы-чипы внутри поля (Search, Think, Research)** · Perplexity focus modes [S], DeepSeek DeepThink/Search [A-список] · один тоггл вместо промпта · набор `aria-pressed` чипов над textarea.
5. **Quote-chip из выделения** · Claude: выделенный текст становится чипом цитаты в композере [A] · точечные правки · `selectionchange` -> плавающая кнопка «Ответить на это» -> чип в композере с `> ` цитатой.
6. **Выделение -> «Спросить / Проверить источники / Добавить в follow-up»** · ChatGPT Ask ChatGPT, Perplexity Add to follow-up [A] · wow: действие у самой строки · `mouseup` + `getSelection().getRangeAt(0).getBoundingClientRect()` -> мини-тулбар 3 кнопки.
7. **↑ в пустом поле = править последнее сообщение** · общее руководство, ChatGPT [S] · скорость · keydown ArrowUp при пустом value.
8. **Автосохранение черновика** · [U] · не теряется текст при перезагрузке · `input` с debounce 300мс -> `localStorage[chatId]`, очистка при отправке.
9. **Вложения-чипы с превью и размером, drag-and-drop** · Perplexity (имя и размер файла) [A] · `dragover/drop` + FileReader, чип с кольцом прогресса.
10. **Голосовой ввод (диктовка) и push-to-talk** · диктовка у большинства, live-voice у всех кроме DeepSeek, у DeepSeek push-to-talk [E] · руки свободны · `webkitSpeechRecognition` (если есть) -> текст в textarea; hold-to-talk по `pointerdown/up`.
11. **Прикреплённые контекст-чипы (system/проект)** · Claude context chips [A] · видно, что «в контексте» · строка чипов над полем, удаляемые, попадают в системный промпт.
12. **Temporary chat (без сохранения)** · Claude, ChatGPT, DeepSeek, Grok [E] · приватность · флаг `ephemeral`, не пишем в хранилище, значок-призрак в шапке.

## 4.2 Действия над сообщением
13. ★ **Edit -> ветка (версии N/N)** · Claude: правка пользовательского сообщения ветвит тред, «Try again» с навигацией 1/N [A]; ChatGPT: regenerate с N/N [A] · не теряешь варианты · у сообщения массив `variants[]`, стрелки ‹ 2/3 ›, в запрос идёт активная ветка.
14. ★ **Regenerate / Try again** · ChatGPT, Claude [A] · один клик перегенерации с сохранением старого · см. п.13.
15. ★ **Reshape-меню: Короче / Длиннее / Проще / Объясни подробнее** · Gemini (Longer, Shorter) [A] · правка без набора промпта · кнопки отправляют шаблон `«сделай короче: …»` как follow-up.
16. **Copy as Markdown / как текст / только код** · [U] (copy у Claude подтверждён [A]) · под нужный приёмник · исходный markdown сохраняется в данных сообщения, не берём из DOM.
17. **Read-aloud (TTS)** · Claude read-aloud [A] · wow: слушаешь ответ · `speechSynthesis.speak(new SpeechSynthesisUtterance(plainText))`, кнопка стоп.
18. **Pin / Star сообщения** · [U] · быстрый возврат к важному · `starred:true` в данных, раздел «Избранное» в палитре.
19. **Continue (дописать оборванное)** · [U] · спасает обрыв стрима · кнопка шлёт «продолжи с последнего слова» с хвостом ответа.
20. **Feedback 👍/👎 + причина** · Claude (feedback в output) [A-список] · улучшение моделей/обучение NOX · запись в журнал рядом с `messageId`.
21. **Реакции-эмодзи на сообщение** · [U] · лёгкая обратная связь · popover из 6 эмодзи, счётчик в чипе.
22. **Share одного ответа как ссылка с превью-карточкой** · ChatGPT [A], Perplexity sharing [S] · wow: делишься одним ответом · на сервере сохранить снимок, `og:`-карточка; локально в виде exported HTML.

## 4.3 Разговоры: навигация и хранение
23. ★ **Полнотекстовый поиск по всем чатам с переходом к сообщению** · ChatGPT, Claude (поиск по истории) [S] · находишь за секунды · индекс в IndexedDB/простой инвертированный Map, результат -> `#chat/msg` + flash.
24. ★ **Экспорт в Markdown / PDF / DOCX** · Perplexity per-answer export PDF/MD/DOCX [A] · работа уходит наружу · MD из данных; PDF через `window.print()` со стилем `@media print`.
25. **Оглавление чата (TOC по вопросам пользователя)** · [U] · навигация по длинному чату · правая мини-панель из `.msg.user` + IntersectionObserver для текущего.
26. **Папки/проекты/коллекции + теги** · Perplexity collections [S], Claude/ChatGPT projects [U] · порядок в десятках чатов · поле `folderId`, drag чата в папку.
27. **Закреплённые чаты и недавние** · ChatGPT/Claude sidebar [S] · скорость доступа · секции по флагам `pinned`, `lastTs`.
28. **Memory / персонализация (профиль, тон, память)** · ChatGPT, Claude, Perplexity [A-список] · ответы «про тебя» · хранилище фактов + toggle «использовать память», показывать в чипах.
29. **Local-first + оффлайн-очередь с повтором** · [U] · работает без сети · запись сначала в IndexedDB, неотправленные в очередь, `online` event -> retry.
30. **Мульти-выбор сообщений/чатов (удалить, экспорт, слить)** · [U] · массовые операции · `shift+click` диапазон, панель действий снизу.

## 4.4 Стрим и прозрачность работы
31. ★ **«Thought for Ns» + сворачиваемое рассуждение** · ChatGPT «Thought» [A], Grok «Thought for 20s» [S] · доверие без шума · таймер между отправкой и первым токеном, `<details>` свёрнут.
32. ★ **Карточки шагов/инструментов (running/done) + рабочий таймер и Stop** · Manus: working timer и stop [S]; v0 шаги [S]; AI Elements Tool/Queue/Plan [AE] · агент «виден» · массив шагов в данных, рендер статусных строк, общий Stop через `AbortController`.
33. ★ **Inline-цитаты [1] + список источников** · Perplexity inline numbered [S], ChatGPT source cards [S], Gemini inline source chips [A], AI Elements Inline Citation/Sources [AE] · проверяемость · `marked` расширение `[n]` -> sup-ссылка, после DOMPurify; список источников под ответом.
34. **Clarifying-question карточка** · Claude [S] · меньше промахов · ответ ассистента с `choices[]` рисуется кнопками, клик отправляет выбор.
35. **Tokens/sec и стоимость на сообщение** · Groq Cloud tokens-per-second [S] · прозрачность · счётчик по чанкам стрима, показ в тултипе под ответом.
36. **Context meter (сколько окна занято)** · AI Elements Context [AE] · предупреждение до обрыва · тонкая полоса в композере из оценки токенов (длина/4).
37. **Подтверждение действий агента (human-in-the-loop)** · Perplexity tool permissions [A-список], Claude Code permission mode [S], AI Elements Confirmation [AE] · безопасность · карточка «Разрешить / Всегда / Отклонить» перед запуском шага.

## 4.5 Артефакты и power-функции
38. ★ **Side-panel/Artifacts: код, документ, превью** · Claude split-pane (preview, code, publish) [A]; v0/Lovable live-превью рядом с чатом [S] · wow и экономия места в ленте · блок `<artifact>` выносится в правую панель, превью в `<iframe sandbox srcdoc>`.
39. **Запуск/превью кода (HTML/JS) в песочнице** · v0, Lovable [S], Claude artifacts [A] · мгновенный результат · `iframe sandbox="allow-scripts"` без `allow-same-origin`.
40. **Diff-просмотр правок** · Cursor inline diffs [S] · видно, что изменилось · построчный diff (LCS ~40 строк) с `<ins>/<del>`.
41. **Copy code с именем файла и кнопка Wrap** · [U] · удобный перенос · renderer `marked` для ```lang:filename, шапка блока с кнопками.
42. **Canvas/редактор «Писать вместе»** · ChatGPT writing blocks, Google AI Mode Canvas [A-список/S] · правка документа рядом с чатом · `contenteditable` в панели п.38.
43. **Checkpoint (откат разговора к точке)** · AI Elements Checkpoint [AE] · безопасные эксперименты · маркер в ленте, «вернуть» обрезает `variants` после него.
44. **Undo/Redo на уровне чата** · [U] · страховка от ошибок · стек операций над данными чата, Ctrl+Z вне поля ввода.

## 4.6 Утилиты-«вау»
45. ★ **«Превратить в таблицу/график/список»** · Gemini таблицы и Sheets-handoff [A], Perplexity tabs Answer/Links/Images [A] · структурирует ответ · кнопка шлёт шаблон-follow-up, ответ в таблице `marked` -> DOMPurify, кнопка «CSV».
46. **Summarize-this / TL;DR длинного ответа или вставленного текста** · [U] · экономия времени · кнопка у блока >N слов, шаблон-запрос.
47. **Translate на лету (кнопка + выбор языка)** · [U] · мультиязычность · реестр языков, запрос с шаблоном.
48. **Handoff в Docs/Gmail/Sheets-подобные цели** · Gemini overflow actions Docs/Gmail/Sheets [A] · работа продолжается в инструментах · `navigator.share`/`mailto:`/скачать CSV.
49. **Prompt starters на пустом экране (3-4 чипа)** · Gemini и Grok quickstart chips [E], ChatGPT prompt starters [S] · быстрый старт · массив чипов, клик отправляет.
50. **Reasoning/Think-режимы и Deep Research как отдельный режим** · GLM Deep Think, DeepSeek DeepThink, Perplexity Pro Search [A/S] · глубина по запросу · флаг в запросе + прогресс-карточка шагов (п.32).

## ★ Топ-10 для приоритета (Pareto)
1. Слэш-команды `/` (п.1) + реестр ACTIONS общий с Cmd+K.
2. Edit -> ветка и Regenerate с N/N (п.13-14).
3. Быстрый переключатель модель/режим/effort в композере (п.3).
4. Полнотекстовый поиск по чатам с jump-to-message (п.23).
5. «Thought for Ns» + сворачиваемое рассуждение (п.31).
6. Карточки шагов/инструментов + Stop + таймер (п.32).
7. Inline-цитаты [n] + источники (п.33).
8. Side-panel/artifacts с превью в sandbox (п.38).
9. Экспорт MD/PDF (п.24) + Copy as Markdown (п.16).
10. Шаблоны промптов + «превратить в таблицу/список» (п.2, п.45).

Не подтверждено прямой проверкой: почти все «как сделать» (это инженерные предложения); наличие у конкретного продукта п.7, 8, 12-ГПТ-детали, 16, 18-19, 21, 25-27, 29-30, 41, 44, 46-47 помечено [U] или опирается на заявления страниц-обзоров ([S]). Продукты в разборах менялись; перед показом владельцу как «у X именно так» перепроверить на самом продукте (прямой fetch claude.ai/chatgpt.com недоступен).

---

# Раздел 4b. Фичи и функции: расширение (пункты 51-170)

Продолжение раздела 4; нумерация сквозная, дубли с 1-50 и разделами 1-3 не повторяются.
Метки: [P] = подтверждено fetch в этом раунде (Claude Projects, modelcontextprotocol.io, ChatGPT agent, Notion AI, Perplexity blog, AI Elements каталог). [AE] = компонент из каталога AI Elements. [A]/[S] = из обзоров раздела 4. [U] = UNVERIFIED (паттерн известен, у названного продукта не открывал). ★ = в Pareto-15 для NOX.
How-to: vanilla JS + marked + DOMPurify + сервер razum (HTTP/SSE, SQLite/файлы, очередь selfwork). Для NOX всё, что идёт на сервер, логируется в журнал и видно на status/kanban.

## 4b.1 Мультимодальность
51. **Paste-image из буфера (Ctrl+V)** · ChatGPT/Claude [U] · скриншот прямо в чат · `paste` event -> `clipboardData.files` -> чип-превью.
52. **Анализ изображения (vision)** · ChatGPT/Claude/Gemini [U] · «что на фото» · base64/multipart на razum, модель с vision.
53. **Screenshot-to-chat (захват экрана)** · [U] · `navigator.mediaDevices.getDisplayMedia` -> canvas -> PNG-чип.
54. **Аннотация/рисование на картинке перед отправкой** · [U] · указываешь пальцем, где проблема · overlay canvas, стрелка/рамка, merge в PNG.
55. **OCR текста с картинки** · [U] · «вытащи текст» · tesseract.js лениво, либо vision-модель на razum.
56. **PDF-ингест (текст + страницы)** · Claude Projects: загрузка документов как знание [P] · pdf.js на клиенте или разбор на razum, чанки в индекс.
57. **CSV/XLSX-ингест с авто-профилем колонок** · [U] · быстрый обзор данных · парсинг, показ схемы/типов в чипе.
58. **Drag-and-drop целой папки/множества файлов** · [U] · `webkitdirectory`, дерево вложений с чекбоксами.
59. **Аудио-вложение + транскрипция (Whisper-класс)** · Notion AI Meeting Notes (транскрипт + саммари) [P] · файл -> razum -> текст + резюме.
60. **Веб-камера снимок / живое наблюдение** · Gemini/ChatGPT voice+camera [U] · `getUserMedia`, кадр раз в N сек.
61. **«Прикрепи что угодно» единый dropzone** · [U] · один обработчик по MIME, роутер парсеров.
62. **Генерация изображений в ленте с вариантами** · ChatGPT image creation banner [S] · карточка, 4 варианта, «сделай похожее».
63. **Image Input в «Prompt Input»/Attachments компонент** · AI Elements Attachments [AE] · эталон анатомии чипов вложений.

## 4b.2 Голос
64. ★ **Hands-free диалог (VAD: сам определяет конец фразы)** · ChatGPT/Gemini live voice [S: live voice у всех кроме DeepSeek] · разговор без рук · WebAudio AnalyserNode по порогу тишины 800мс -> отправка.
65. **Push-to-talk (удерживать)** · DeepSeek [S] · `pointerdown/up` + пробел.
66. **Выбор голоса и скорости озвучки** · AI Elements Voice Selector [AE] · `speechSynthesis.getVoices()` + слайдер rate.
67. **Выбор микрофона** · AI Elements Mic Selector [AE] · `enumerateDevices`.
68. **Живая транскрипция с промежуточным текстом** · AI Elements Speech Input/Transcription [AE] · interimResults в серый текст.
69. **Barge-in (перебить голос ассистента)** · live voice [U] · при речи пользователя `speechSynthesis.cancel()`.
70. **Озвучка по предложениям во время стрима** · [U] · очередь utterance по точкам, старт до конца ответа.
71. **Аватар/Persona индикатор голоса (орб)** · AI Elements Persona [AE] · анимированный орб, амплитуда из AnalyserNode.
72. **Голосовые команды («создай задачу…», «покажи статус»)** · Perplexity Teammates: звонок для назначения задач и смены приоритетов (Max, mobile) [P] · NOX: фраза -> intent -> selfwork/status.
73. **Плеер аудио-ответа с перемоткой** · AI Elements Audio Player [AE] · `<audio>` + кастомные контролы.

## 4b.3 Агенты и автоматизация
74. ★ **Agent mode: браузер + терминал + API + коннекторы** · ChatGPT agent (visual/text browser, terminal, direct API, connectors) [P] · «сделай за меня» · razum запускает шаги, SSE-события в карточки шагов.
75. ★ **Пауза / вмешательство / частичный результат** · ChatGPT agent: прервать, пауза, сводка прогресса, стоп с частичным результатом [P] · кнопки управляют флагом в очереди selfwork.
76. ★ **Take over (перехват управления пользователем)** · ChatGPT agent: пользователь сам логинится в браузере агента [P] · «передать пользователю» шаг со статусом waiting_human.
77. ★ **Запросы разрешения на значимые действия + Watch Mode** · ChatGPT agent [P], Claude Code permission mode [S] · карточка «Разрешить/Всегда/Нет», политика по классам действий.
78. **Custom Agents по триггеру/расписанию** · Notion Custom Agents [P] · cron-таблица на razum, тригеры: время, файл, статус карточки.
79. ★ **Фоновые задачи с уведомлением о завершении** · Manus agent runs [S] · задача идёт без открытой вкладки · очередь selfwork + `Notification` API/бейдж в заголовке.
80. **Очередь шагов/план (Plan, Queue, Task)** · AI Elements Plan/Queue/Task [AE] · видно, что будет делаться дальше.
81. **Редактируемый план до запуска (approve plan)** · Lovable Plan mode [S] · пользователь правит шаги списком.
82. **Workflow-билдер (узлы и связи)** · AI Elements Workflow: Canvas/Node/Edge [AE] · визуальный граф автоматизаций · SVG-узлы с drag, JSON-граф на razum.
83. **Запуск по событию (webhook/файл/почта)** · Notion agents on trigger [P] · endpoint `/hook/:id` на razum -> задача.
84. **Повтор по ошибке с backoff и логом** · [U] · очередь selfwork: retries 3, экспоненциально, лог шага.
85. **Агент рассуждает вслух: журнал шагов с временем** · Manus working timer/steps [S] · лента событий SSE с таймстампами.
86. **Мульти-агентные «специалисты» с ролями** · [U] · NOX-консилиум: ролевые системные промпты, сводка в чате.
87. ★ **Самостоятельная работа NOX (selfwork) видимая в чате** · NOX-специфично · блок «Что я делаю сейчас» из очереди selfwork, ссылка на kanban.
88. **Computer use / управление компьютером** · Perplexity Computer (в Pro недельный лимит, [P]) · на razum только через изолированную песочницу.
89. **Code Mode: один скрипт вместо цепочки вызовов инструментов** · Perplexity Agent API Code Mode [P] · razum выполняет скрипт, возвращает итог одним ответом.

## 4b.4 Память и персонализация
90. ★ **Долговременная память (факты о пользователе) + «что ты обо мне знаешь»** · ChatGPT/Claude/Perplexity memory [A-список] · персональные ответы · таблица facts в razum, страница-просмотр с удалением.
91. ★ **Память по темам/проектам (раздельные пространства)** · Claude Projects: свой набор чатов + knowledge base [P] · `projectId` на чате, поиск знаний только в проекте.
92. ★ **Project knowledge (загруженные документы как контекст) + RAG при нехватке окна** · Claude Projects, RAG mode до 10x ёмкости [P] · чанки + эмбеддинги/BM25 на razum.
93. **Custom instructions на глобальном и проектном уровне** · Claude project instructions [P], ChatGPT [S] · два textarea, склейка в system.
94. **Персоны и стили ответа (Concise/Formal/…)** · ChatGPT tone presets, Perplexity response style [A-список] · сегмент-контрол, шаблоны system.
95. **Запомни это / Забудь это (команды)** · [U] · «запомни X» -> запись в facts с подтверждением toast.
96. **Прозрачность: какие воспоминания использованы в ответе** · [U] · чип «память: 3» -> список.
97. **Авто-саммари профиля работы (Session summary)** · [U] · razum раз в сутки сжимает чаты в заметки.
98. **Контекст «Мои документы» из Google Диска (ТЗ NOX)** · NOX-специфично · connector читает Диск, закрепляет ТЗ как постоянный контекст.
99. **Профиль по вертикалям (работа/юр./код)** · Perplexity vertical profiles [A-список] · переключатель профиля = набор инструкций.

## 4b.5 Интеграции и коннекторы
100. ★ **MCP-клиент: «подключи свои инструменты»** · MCP — открытый стандарт связи ИИ с данными, инструментами и воркфлоу; поддерживают Claude, ChatGPT, VS Code, Cursor [P] · razum как MCP-клиент, список серверов в настройках, tool-call карточки.
101. **MCP Apps: интерактивные приложения внутри чата** · MCP extensions/apps [P] · iframe sandbox внутри сообщения.
102. **Gmail/Calendar/Drive-коннекторы** · ChatGPT connectors Gmail/GitHub [P], Perplexity connectors [A-список] · OAuth на razum, чтение по запросу.
103. **Enterprise-поиск по подключённым приложениям (Slack, Drive)** · Notion Enterprise Search [P] · единый поиск в палитре по источникам.
104. **GitHub: репо, PR, коммиты, статус CI** · Notion/ChatGPT GitHub connector [P], AI Elements Commit [AE] · карточки PR, `gh`-токен на razum; для NOX: статус ветки ops-activate.
105. **Notion/Slack/Asana-коннекторы** · Notion AI Connectors (GitHub, Asana) [P] · через MCP-серверы.
106. **БД-коннектор (SQL read-only)** · MCP databases [P] · razum выполняет SELECT в read-only роли.
107. **Любой REST API как «инструмент» (OpenAPI -> tools)** · [U] · импорт OpenAPI, генерация схемы функций.
108. **Open In Chat (глубокие ссылки в чат с предзаполнением)** · AI Elements Open In Chat [AE] · `?q=` параметр.
109. **Webhook-исходящие уведомления (Telegram/почта)** · [U] · razum шлёт итог selfwork.
110. **Time Machine: ограничение поиска по дате** · Perplexity Search/Context API [P] · фильтр «до даты» в режиме исследования.

## 4b.6 Совместная работа
111. **Общий чат по ссылке (read-only)** · ChatGPT share link [A], Perplexity share [S] · снимок на razum, токен в URL.
112. **Доступ «Can view / Can edit», отключение sharing владельцем** · Claude Projects sharing (Team/Enterprise) [P] · роли в таблице share, проверка на razum.
113. **Комментарии к сообщениям** · [U] · тред под сообщением, счётчик-бейдж.
114. **Мультиплеер (курсоры, одновременный набор)** · [U] · SSE/WebSocket presence, цветные аватары.
115. **Командные пространства/воркспейсы** · Claude/ChatGPT Team [U] · `workspaceId`, общие проекты.
116. **Publish/embed (iframe-виджет чата)** · Claude artifacts publish [A] · публичный URL артефакта + `<iframe>`-сниппет.
117. **Просмотр без логина по ссылке с превью (og:)** · ChatGPT preview card [A] · серверный рендер мета-тегов.
118. **Журнал изменений/аудит (кто что изменил)** · [U] · append-only лог на razum, страница истории.

## 4b.7 Разработка и код
119. ★ **Sandbox: запуск кода (Python/JS) с выводом в карточке** · AI Elements Sandbox/Terminal [AE], ChatGPT terminal [P] · изолированный воркер/контейнер на razum, stdout по SSE.
120. **File Tree + просмотр файлов проекта** · AI Elements File Tree [AE] · дерево из ответа сервера, клик открывает в панели.
121. **Terminal-компонент (логи с ANSI)** · AI Elements Terminal [AE] · ANSI -> span через маленький парсер.
122. **Test Results / Stack Trace карточки** · AI Elements [AE] · парсинг вывода, свёртка по ошибкам.
123. **Commit/PR превью и «зафиксировать правку»** · AI Elements Commit [AE] · razum делает commit по workflow ops-activate.
124. **JSX/HTML Web Preview с адресной строкой** · AI Elements Web Preview/JSX Preview [AE] · `iframe srcdoc` + кнопки reload/открыть.
125. **Schema Display (структуры API/БД)** · AI Elements Schema Display [AE] · таблица полей из JSON Schema.
126. **Environment Variables панель (маскирование)** · AI Elements [AE] · значения скрыты, «показать» по клику.
127. **Package Info (версии зависимостей)** · AI Elements [AE] · карточка из registry.
128. **Версионирование артефакта (v1/v2/diff)** · Claude artifacts versions [U] · массив версий + diff п.40.
129. **Repo awareness (контекст репозитория)** · Cursor [S] · razum индексирует файлы repo, поиск по символам.
130. **Деплой в один клик с логом** · v0/Lovable [S] · razum запускает deploy-скрипт, поток логов; для NOX: nox_all.sh.
131. **Agent-компонент: карточка агента (модель, инструкции, tools)** · AI Elements Agent [AE] · паспорт исполнителя в кабинете.

## 4b.8 Данные и анализ
132. ★ **Загрузил данные -> таблица/график в чате** · ChatGPT/Claude analysis [U]; Gemini таблицы [A] · razum считает, клиент рисует SVG-график (без библиотеки, ~80 строк).
133. **SQL-режим: вопрос -> запрос -> результат + «показать SQL»** · [U] · read-only роль, подсветка SQL.
134. **Pivot/группировка по клику на колонку** · [U] · клиентская агрегация Map.
135. **Скачать результат CSV/JSON/XLSX** · Gemini -> Sheets handoff [A] · Blob + `a[download]`.
136. **Мини-дашборд закреплённый (status-страница NOX)** · NOX-специфично · карточки метрик из `/status.json`, автообновление SSE.
137. **Сортировка/фильтр таблиц в ответах** · [U] · клик по `th` сортирует DOM-таблицу.
138. **Sparkline в строках** · [U] · inline SVG polyline.
139. **Kanban-доска задач NOX с drag-and-drop** · NOX-специфично; Linear-класс [U] · колонки по статусу очереди, HTML5 DnD, PATCH на razum.
140. **Сравнение двух файлов/таблиц (diff данных)** · [U] · ключи строк, подсветка изменений.

## 4b.9 Знания и исследование
141. ★ **Deep Research режим: план -> шаги -> отчёт** · Notion Research Mode [P], Perplexity Pro Search/Deep Research [S] · прогресс-карточка + итоговый документ с источниками.
142. **Сравнить ответы разных моделей рядом** · [U] · один промпт N моделям, колонки.
143. **Fact-check утверждения: «проверить источники» на выделении** · Perplexity Check sources [A] · выделение -> запрос с пометкой.
144. **Менеджер источников (включить/исключить/доверие)** · Perplexity source chips (trust) [S] · чекбоксы доменов, фильтр поиска.
145. **Related questions (связанные вопросы)** · Perplexity, Manus [S] · генерируется после ответа.
146. **Focus-режимы (академ./соцсети/финансы)** · Perplexity research intent modes [E] · флаг домена источников.
147. **Вкладки ответа: Answer / Links / Images** · Perplexity [A] · три панели одного ответа.
148. **Spaces/коллекции исследования** · Perplexity collections [S] · папки + общий контекст.
149. **Meeting Notes: запись -> саммари -> action items** · Notion AI Meeting Notes [P] · MediaRecorder -> razum.
150. **Автозаполнение полей (Autofill)** · Notion Autofill [P] · колонка таблицы заполняется моделью построчно.

## 4b.10 Продуктивность
151. **Переменные в шаблонах + формы** · [U] · `{{var}}` -> мини-форма перед отправкой.
152. **Batch: один промпт на список входов** · [U] · вставка списка, очередь selfwork, таблица результатов.
153. **Quick-switch чатов (Ctrl+Tab/Alt+цифра)** · браузеры/Linear [U] · MRU-список.
154. **Command bar с историей и закреплёнными** · Raycast [раздел 1] · см. п.16; добавить «Недавние».
155. **Saved prompts с горячей клавишей** · [U] · привязка `Alt+1..9`.
156. **Multi-select + массовые действия** · см. п.30; добавить «в проект».
157. **AI blocks: «улучшить/продолжить» в редакторе** · Notion AI blocks [P] · контекстное меню абзаца.
158. **Question-карточка (структурированный вопрос ассистента)** · AI Elements Question [AE] · варианты-кнопки.
159. **Suggestion-чипы по контексту** · AI Elements Suggestion [AE] · генерируются после ответа.
160. **Snippet-вставка (кусок кода/текста по ключу)** · AI Elements Snippet [AE] · `;;key` раскрывается.

## 4b.11 Доступность и i18n
161. ★ **Масштаб шрифта и плотности (Compact/Cozy)** · [U] · `--fs` и `--gap` через слайдер, `rem`-единицы.
162. **Режим экранного диктора: aria-live для стрима** · [U] · `role=log`, аккумулировать по предложению, не по токену.
163. **Высокий контраст + dyslexia-шрифт (OpenDyslexic)** · [U] · классы на корне; `prefers-contrast`.
164. **Перевод интерфейса (i18n словари)** · [U] · `data-i18n` + JSON, язык из `navigator.language`.
165. **RTL-поддержка (логические свойства CSS)** · [U] · `margin-inline`, `dir="auto"` на сообщениях.
166. **Навигация только с клавиатуры + видимый фокус** · Radix/Primer [раздел 1] · порядок табуляции, skip-link.
167. **Reduced motion/transparency как настройки в UI** · Apple HIG Materials (reduce transparency) [раздел 3] · тумблеры, дублируют media queries.

## 4b.12 Доверие, безопасность, контроль
168. ★ **Редактор system prompt + температура/top_p в UI** · [U] · панель «Параметры», сохраняется в чат.
169. **Data controls: экспорт и удаление всех данных, incognito** · ChatGPT clears browsing data/sessions [P], temporary chat [E] · кнопки «скачать архив»/«удалить всё» -> razum.
170. **Защита от prompt injection: пометка недоверенного контента** · ChatGPT agent trained/monitored against injection [P] · внешний текст в рамке «из внешнего источника», инструментам нельзя исполнять инструкции оттуда.
171. **Журнал действий агента (аудит) + откат** · [U] · append-only лог, кнопка «отменить» для обратимых.
172. **Метры токенов/стоимости на чат и в сумме за день** · Groq tokens/sec [S] · счётчики в razum, виджет в статусе.
173. **Self-aware статус NOX: «что я умею/не могу сейчас»** · NOX-специфично · `/capabilities.json` с состоянием модулей (GPU, обучение, очередь).

## 4b.13 Игра и вовлечение (умеренно, не мешает плотности)
174. **Серии (streak) дней использования** · Duolingo-класс [U] · счётчик в профиле, без навязчивых попапов.
175. **Достижения (первый экспорт, 100 сообщений)** · [U] · набор правил, toast + значок.
176. **Реакции на ответы** · см. п.21.
177. **Темы-«миры» NOX (5 миров) как переключатель оформления** · NOX-ТЗ [раздел 2 п.97] · набор токенов, смена с круговым reveal.
178. **Пасхалки (Konami, `/matrix`)** · [U] · скрытые команды в реестре.
179. **Celebration при завершении долгой задачи selfwork** · [U] · мягкий confetti п.87 каталога 100.
180. **«Дневной обзор» NOX утром (что сделано за ночь)** · NOX-специфично · карточка на пустом экране из журнала selfwork.

## ★ Pareto-15 для NOX (always-on, свой сервер, selfwork, status/kanban)
1. Agent mode с карточками шагов и SSE (п.74) + Plan/Queue (п.80).
2. Пауза/вмешательство/частичный результат (п.75) и Take over (п.76).
3. Разрешения на значимые действия + Watch Mode (п.77) и защита от prompt injection (п.170).
4. Фоновые задачи с уведомлениями (п.79) + «Что я делаю сейчас» из selfwork (п.87).
5. Долговременная память + страница «что ты обо мне знаешь» (п.90).
6. Проекты/знания: раздельные пространства + RAG по документам, включая ТЗ с Диска (п.91, п.92, п.98).
7. MCP-клиент как единая точка «подключи инструменты» (п.100).
8. Sandbox запуска кода + терминал-карточка (п.119, п.121).
9. Kanban и status-дашборд внутри чата (п.136, п.139).
10. Deep Research с отчётом и источниками (п.141).
11. Hands-free голос + голосовые команды (п.64, п.72).
12. Данные -> таблица/график, скачать CSV (п.132, п.135).
13. Редактор system prompt/параметров + метры токенов/стоимости (п.168, п.172).
14. Data controls: экспорт/удаление/incognito (п.169) + журнал действий (п.171).
15. Масштаб/плотность и a11y-тумблеры (п.161-163, п.167).
(Из раздела 4 остаются в топе: слэш-команды, edit->ветка, поиск по чатам, Thought for Ns, inline-цитаты, artifacts.)

Не подтверждено прямой проверкой: все пункты с [U], конкретные детали UI у ChatGPT/Claude/Gemini вне [P]/[A]/[S]-источников; «как сделать» это инженерные предложения для стека NOX. Не удалось/не пытались открыть: help.openai.com, claude.ai, chatgpt.com напрямую.
