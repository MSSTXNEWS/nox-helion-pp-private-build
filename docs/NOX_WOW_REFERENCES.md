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
