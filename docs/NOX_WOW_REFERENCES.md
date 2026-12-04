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
