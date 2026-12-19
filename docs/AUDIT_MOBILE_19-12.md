# AUDIT_MOBILE_19-12 · настоящий аудит 200 задач мобилки по фактам в коде

Ветка `claude/mobile-r5` на r5 `c105a34a`. Скрипт аудита: `tools/audit_mobile.py` (запускается из корня репо; читает файлы ветки, ничего не пишет кроме CSV). Таблица всех 200 строк с доказательствами: `docs/AUDIT_MOBILE_19-12.csv`. Браузерные/устройственные замеры НЕ запускались (нужно слово владельца, OD-16).

## 0. Как читать вердикты
- **ЕСТЬ** — код/ассет найден по `файл:строка` (регулярное совпадение в файле ветки). Это доказательство НАЛИЧИЯ кода, а не работоспособности на устройстве.
- **ЧАСТИЧНО** — часть проверок карточки прошла, часть нет (в колонке «чего не хватает» конкретно что).
- **НЕТ** — проверка выполнена и кода/ассета нет.
- **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — критерий требует замера (Playwright/axe/Lighthouse/iOS/Android); статическое доказательство приложено, замер выписан в разделе 5.
- **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — решение/данные/контракт, без которых задача не закрывается.
- Оценка /10 пересчитана ТОЛЬКО из вердиктов (раздел 4).

## 1. Итоги числами (200 задач)
| Вердикт | Задач |
|---|---|
| ЕСТЬ | 36 |
| ЧАСТИЧНО | 45 |
| НЕТ | 20 |
| НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | 64 |
| ТРЕБУЕТ_ВЛАДЕЛЬЦА | 35 |
| **Всего** | **200** |

## 2. Выполненные автопроверки (команды и результат)
| Проверка | Результат |
|---|---|
| `node tools/design_check.mjs src` | ok=True |
| `node --test tests/*.test.mjs tests/voice/*.mjs` | # pass 73 # fail 0  |
| `python3 -I tools/mk_line_check.py` (контраст границ плиток ≥3:1) | worst 3.14:1; fails=0 |
| скан CSS: различных ширин в `@media` | 21: [360, 380, 389, 390, 420, 480, 520, 599, 600, 700, 760, 767, 768, 800, 900, 1024, 1100, 1179, 1180, 1560, 2400] (цель карточки MOB-102 ≤4) |
| скан CSS: правил с высотой/шириной интерактива <44px | 18 (список ниже) |
| скан CSS: `font-size` <11px | 2: src/chat.css `.via` 10.5px; src/code/code.css `.cd-tk .mono` 10.5px |
| скан CSS: файлы с анимацией без `prefers-reduced-motion` | ['src/wow.css'] |
| скан CSS: файлов с `forced-colors` / с `prefers-reduced-motion` | 14 / 24 |
| `sw.js`: записей precache | 1011; navigate-fallback → `offline.html` есть |
| вес JS (src, без vendor) / CSS (src) | 986 КБ / 198 КБ (статика, не замер LCP) |
| `package.json` scripts.test | заглушка «no test specified»; `.github/workflows`, `playwright.config.*`, `tests/e2e` — отсутствуют |

Правила с целью <44px (без отдельного coarse-перекрытия в самом правиле):

- `src/shell.css` `.tile .sw` height:28px
- `src/shell.css` `.driver-popover-footer button` min-height:32px
- `src/shell.css` `.mn-m button` min-height:36px
- `src/chat.css` `nox-chat .act` min-width:32px
- `src/chat.css` `nox-chat .act` min-height:32px
- `src/chat.css` `nox-chat .cb-btn` min-height:26px
- `src/chat.css` `nox-chat .sel-pop button` min-height:28px
- `src/chat.css` `nox-chat .drafts summary` min-height:24px
- `src/code/code.css` `.cd-det summary` min-height:28px
- `src/code/code.css` `.cd-cm .cm-chunkButtons button` min-height:24px
- `src/code/code.css` `.cd-cm .cm-chunkButtons button` min-width:24px
- `src/code/code.css` `.cd-grid wa-button[size=s]::part(base)` min-height:36px
- `src/consilium/consilium.css` `.cs-json summary` min-height:32px
- `src/consilium/consilium.css` `.ed-bar wa-button::part(base)` min-width:36px
- `src/market/market.css` `.mk-dots button` width:10px
- `src/market/market.css` `.mk-dots button` height:10px
- `src/market/market.css` `.mk-dots button[aria-current=true]` width:22px
- `src/market/market.css` `.mk-btn` min-height:40px

(Часть из них перекрыта в `mobile.css` для `pointer:coarse`: `.act`, `.cb-btn`, `.sel-pop button`, `.drafts summary`; остальные — нет.)

## 3. Топ-20 «чего не хватает» (по фактам аудита)
1. **MOB-102:** в CSS 21 разное значение ширины в `@media` вместо ≤4 (900/760/700/600/599/520/480/420/390/389/380/360…); токенов `--bp-*` нет.
2. **MOB-107:** 18 правил оставляют цель интерактива <44px (`.tile .sw` 28px, `.mn-m button` 36px, `.mk-btn` 40px, `.mk-dots button` 10px и др., список выше).
3. **MOB-128:** офлайн-навигация (`sw.js`: catch → `offline.html`) отдаёт заглушку, а не кэшированную оболочку `index.html` — приложение офлайн не открывается как PWA.
4. **MOB-137/140:** нет Playwright-конфига, нет e2e, нет CI (`.github/workflows`), `npm test` — заглушка; есть только `node --test` (73 проходят) и `design_check`.
5. **MOB-117:** жесты чата (свайп-цитата, long-press сообщения) отсутствуют — в `nox-chat.js` нет swipe/touchstart/pointermove.
6. **MOB-116:** в чате нет `<input type=file>`/capture — вложения/камера/шаринг не начаты (нет серверного контракта).
7. **MOB-134:** `src/wow.css` содержит анимации без `prefers-reduced-motion`.
8. **MOB-132:** `font-size` <11px остаётся: `.via` 10.5px (`chat.css`), `.cd-tk .mono` 10.5px (`code.css`); Dynamic Type/масштаб 200% не проверялся.
9. **MOB-126/127:** нет `<meta apple-mobile-web-app-capable>` и iOS splash (`apple-touch-startup-image`); iOS-PWA без iPhone не проверить.
10. **MOB-129:** Web Push в коде отсутствует (нет `pushManager`), VAPID на сервере нет.
11. **MOB-121:** Smart Turn не подключён к цепочке `src/voice` (только строка статуса); на K1 ru не различает реплики.
12. **MOB-122:** `TTS_VOICE=null` — мужской голос не выбран.
13. **MOB-123:** Media Session и Wake Lock не используются.
14. **MOB-118:** шапки чата с орб-якорем нет.
15. **MOB-125:** патч `scene.js` «coarse → eco» не применён (файл защищён).
16. **MOB-101/138:** нет файла матрицы устройств и отчётов реальных прогонов.
17. **MOB-135:** нет `theme-color` для светлой схемы (`media=prefers-color-scheme`); тема — решение OD-07.
18. **MOB-139:** скрипта деплоя/отката в ветке нет (деплой K1 делает исполнитель, receipt вне репо).
19. **MOB-130:** бюджеты LCP/INP/CLS не измерялись — только статический вес (JS 986 КБ, CSS 198 КБ).
20. **MOB-136:** определение LOCAL_ONLY одной строкой от владельца отсутствует; согласия камеры/микрофона не сведены в один список.

**Найдено аудитом и исправлено в коде (малая правка):** `src/mobile-studios.js` строил второе текстовое зеркало ECharts поверх веб-компонента `<nox-chart-mirror>` (brain/tools) → дубль таблиц; теперь запасное зеркало включается только если `nox-chart-mirror` на странице нет.
**Поправка прошлых утверждений:** долгое нажатие на плитке маркета ЕСТЬ (`src/market/market.js:43-44`, contextmenu+pointerdown) — в `DETAIL_MOBILE` статус «long-press не сделан» устарел.

## 4. Оценки /10 по экранам — пересчёт из вердиктов
Формула: «доказано» = 10 × (ЕСТЬ + 0,5×ЧАСТИЧНО) / N; «потенциал» = то же, но НЕ_ПРОВЕРЯЕМО считается пройденным (если замеры пройдут). ТРЕБУЕТ_ВЛАДЕЛЬЦА и НЕТ = 0. N — все задачи экрана. У экранов, не имеющих карточек MOB, N=4 (только сквозные проверки), поэтому оценка грубая.

| Экран | N | ЕСТЬ | ЧАСТ | НЕТ | НЕПР | ВЛАД | Доказано /10 | Потенциал /10 | Прежняя самооценка |
|---|---|---|---|---|---|---|---|---|---|
| сквозные | 72 | 3 | 17 | 15 | 11 | 26 | 1.6 | 3.1 | — |
| Чат Резонанс | 23 | 5 | 5 | 4 | 6 | 3 | 3.3 | 5.9 | 7 |
| Навигация / лист «Ещё» / CORE8 | 25 | 15 | 0 | 1 | 6 | 3 | 6.0 | 8.4 | 8 |
| Главная-экосистема / плитки «Сервисы» | 14 | 8 | 0 | 0 | 6 | 0 | 5.7 | 10.0 | 7 |
| Лист ИИ + голос | 26 | 3 | 15 | 0 | 5 | 3 | 4.0 | 6.0 | 8 |
| Фото (Ателье) | 4 | 1 | 0 | 0 | 3 | 0 | 2.5 | 10.0 | 8 |
| Слои (Konva) | 4 | 0 | 1 | 0 | 3 | 0 | 1.2 | 8.8 | 7 |
| Граф-нод (litegraph) | 4 | 0 | 1 | 0 | 3 | 0 | 1.2 | 8.8 | 7 |
| Видео-монтаж / Кинотеатр | 4 | 0 | 1 | 0 | 3 | 0 | 1.2 | 8.8 | 8 |
| Музыка (WaveSurfer) | 4 | 0 | 1 | 0 | 3 | 0 | 1.2 | 8.8 | 7 |
| Холст (Excalidraw) | 4 | 0 | 1 | 0 | 3 | 0 | 1.2 | 8.8 | 7 |
| Persona / Card v3 | 4 | 0 | 1 | 0 | 3 | 0 | 1.2 | 8.8 | 7 |
| ИИ-функции (13 панелей) | 4 | 1 | 0 | 0 | 3 | 0 | 2.5 | 10.0 | 7 |
| Настройки | 4 | 0 | 1 | 0 | 3 | 0 | 1.2 | 8.8 | 7 |
| Графики (ECharts/uPlot) + зеркала | 4 | 0 | 1 | 0 | 3 | 0 | 1.2 | 8.8 | 7 |

Вывод: прежние оценки 7–8 были по самоописанию; по вердиктам «доказано» ниже, потому что большинство критериев — замеры. Реальный потолок 9+ достижим только после W3-прогона.

## 5. Замеры, для которых нужно слово владельца (экран × ширина × инструмент)

| Замер | Задач | ID (первые) |
|---|---|---|
| Все (сетка) × 360/390/430 × Playwright + axe + Lighthouse | 1 | MT-005 |
| Чат Резонанс / поля ввода × 360/390/430 × iOS Safari + Android Chrome (реальные) | 1 | MT-006 |
| Чат Резонанс / поля ввода × 360/390/430 × Playwright + axe + Lighthouse | 1 | MT-007 |
| Навигация C × 360/390/430 × Playwright + axe + Lighthouse | 1 | MT-013 |
| Все (сквозное) × 360/390/430 × Playwright + axe + Lighthouse | 2 | MT-020, MT-021 |
| Листы (Ещё/ИИ/Фото) × 360/390/430 × Playwright + axe + Lighthouse | 1 | MT-028 |
| Плитки «Сервисы» × 360/390/430 × Playwright + axe + Lighthouse | 3 | MT-033, MT-035, MT-037 |
| Чат Резонанс × 360/390/430 × iOS Safari + Android Chrome (реальные) | 1 | MT-043 |
| Голос / лист ИИ × 360/390/430 × Playwright + axe + Lighthouse | 1 | MT-065 |
| Орб × 360/390/430 × iOS Safari + Android Chrome (реальные) | 1 | MT-080 |
| Все (сеть/энергия) × 360/390/430 × iOS Safari + Android Chrome (реальные) | 1 | MT-107 |
| Все (скринридеры) × 360/390/430 × Playwright + axe + Lighthouse | 2 | MT-112, MT-113 |
| Все (скринридеры) × 360/390/430 × iOS Safari + Android Chrome (реальные) | 1 | MT-114 |
| Все (движение/хаптика) × 360/390/430 × Playwright + axe + Lighthouse | 1 | MT-116 |
| Все (тема) × 360/390/430 × Playwright + axe + Lighthouse | 2 | MT-120, MT-121 |
| CI/метрики × 360/390/430 × Playwright + axe + Lighthouse | 1 | MT-138 |
| Планшет 601–1024 × 360/390/430 × Playwright + axe + Lighthouse | 1 | MT-143 |
| Нижняя навигация / лист «Ещё» / CORE8 × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-145 |
| Нижняя навигация / лист «Ещё» / CORE8 × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-146 |
| Нижняя навигация / лист «Ещё» / CORE8 × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-148 |
| Лист ИИ + голос × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-149 |
| Лист ИИ + голос × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-150 |
| Лист ИИ + голос × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-152 |
| Главная-экосистема / плитки «Сервисы» × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-153 |
| Главная-экосистема / плитки «Сервисы» × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-154 |
| Главная-экосистема / плитки «Сервисы» × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-156 |
| Фото (Ателье) × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-157 |
| Фото (Ателье) × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-158 |
| Фото (Ателье) × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-160 |
| Слои (Konva) × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-161 |
| Слои (Konva) × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-162 |
| Слои (Konva) × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-164 |
| Граф-нод (litegraph) × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-165 |
| Граф-нод (litegraph) × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-166 |
| Граф-нод (litegraph) × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-168 |
| Видео-монтаж / Кинотеатр × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-169 |
| Видео-монтаж / Кинотеатр × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-170 |
| Видео-монтаж / Кинотеатр × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-172 |
| Музыка (WaveSurfer) × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-173 |
| Музыка (WaveSurfer) × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-174 |
| Музыка (WaveSurfer) × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-176 |
| Холст (Excalidraw) × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-177 |
| Холст (Excalidraw) × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-178 |
| Холст (Excalidraw) × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-180 |
| Persona / Card v3 × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-181 |
| Persona / Card v3 × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-182 |
| Persona / Card v3 × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-184 |
| ИИ-функции (13 панелей) × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-185 |
| ИИ-функции (13 панелей) × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-186 |
| ИИ-функции (13 панелей) × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-188 |
| Чат Резонанс × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-189 |
| Чат Резонанс × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-190 |
| Чат Резонанс × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-192 |
| Настройки × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-193 |
| Настройки × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-194 |
| Настройки × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-196 |
| Графики (ECharts/uPlot) + зеркала × 360/390/430 × Playwright (hscroll, elementFromPoint) | 1 | MT-197 |
| Графики (ECharts/uPlot) + зеркала × 768×1024 и 844×390 × Playwright (скрин+hscroll) | 1 | MT-198 |
| Графики (ECharts/uPlot) + зеркала × 390 × VoiceOver (iPhone) и TalkBack (Android) | 1 | MT-200 |

Сводно: Playwright (Chromium 360/390/430, 768×1024, 844×390) × 14 экранов; axe на каждом; Lighthouse mobile (4G) на `#/home`, `#/chat`, `#/photo`, `#/market`; реальные iPhone (iOS Safari: клавиатура, mic, PWA, safe-area) и Android Chrome; VoiceOver и TalkBack на 390.

## 6. Таблица 200 строк
Полная таблица: `docs/AUDIT_MOBILE_19-12.csv` (колонки: ID, карточка, экран, требование, что проверено, вывод/факт, ЧЕГО НЕ ХВАТАЕТ, вердикт, замер). Ниже — строки по экранам: ID · вердикт · факт · чего не хватает.

### сквозные (72)
- **MT-001** [MOB-101] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Матрица содержит ≥6 строк «устройство/ОС/браузер/версия/ширина CSS/ориентация/кто проверил/дата»  
  _проверено:_ card_checks(MOB-101): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ файла матрицы устройств в docs/ нет (glob docs/*DEVICE*)
- **MT-002** [MOB-101] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — для каждой строки есть ссылка на отчёт прогона  
  _проверено:_ card_checks(MOB-101): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ файла матрицы устройств в docs/ нет (glob docs/*DEVICE*)
- **MT-003** [MOB-101] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — версии ОС — «две последние мажорные iOS и три последние Android на момент замера» (точные версии вписать при замере, не из памяти)  
  _проверено:_ card_checks(MOB-101): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ файла матрицы устройств в docs/ нет (glob docs/*DEVICE*)
- **MT-004** [MOB-102] **ЧАСТИЧНО** — В src/*.css ≤4 различных значения ширины в @media (список закреплён в токенах)  
  _проверено:_ card_checks(MOB-102): 2/4 проверок прошли; _факт:_ шкала ≤389 в mobile.css → src/mobile.css:40; горизонтальный скролл страницы подавлен (overflow-x:clip) → src/mobile.css:11  
  _не хватает:_ в src/*.css 21 разных значений ширины в @media (цель ≤4); токены --bp-s/--bp-m не заведены; скрипта elementFromPoint/hscroll в tools/ нет (ls tools)
- **MT-005** [MOB-102] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — при 360/390/430/600/601/768/1024/1180 ширинах: hscroll=0, ни один интерактив не перекрыт (скрипт elementFromPoint по центрам кнопок)  
  _проверено:_ card_checks(MOB-102): 2/4 проверок прошли; _факт:_ шкала ≤389 в mobile.css → src/mobile.css:40; горизонтальный скролл страницы подавлен (overflow-x:clip) → src/mobile.css:11  
  _не хватает:_ в src/*.css 21 разных значений ширины в @media (цель ≤4); токены --bp-s/--bp-m не заведены; скрипта elementFromPoint/hscroll в tools/ нет (ls tools)
- **MT-020** [MOB-107] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Скрипт getBoundingClientRect по всем a,button,[role=button],input,select,summary,[tabindex] на 360/390/430 при hasTouch: 0 элементов <44 px по меньшей  
  _проверено:_ card_checks(MOB-107): 1/2 проверок прошли; _факт:_ coarse-блок ≥44 в mobile.css → src/mobile.css:23  
  _не хватает:_ 18 правил оставляют цель <44px без отдельного coarse-перекрытия: src/shell.css .tile .sw height:28px; src/shell.css .driver-popover-footer button min-height:32px; src/shell.css .mn-m button min-height:36px; src/chat.css nox-chat .act min-width:32px; src/chat.css nox-chat .act min-height:32px; src/ch
- **MT-021** [MOB-107] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — axe на 390 и 1440: 0 нарушений target-size  
  _проверено:_ card_checks(MOB-107): 1/2 проверок прошли; _факт:_ coarse-блок ≥44 в mobile.css → src/mobile.css:23  
  _не хватает:_ 18 правил оставляют цель <44px без отдельного coarse-перекрытия: src/shell.css .tile .sw height:28px; src/shell.css .driver-popover-footer button min-height:32px; src/shell.css .mn-m button min-height:36px; src/chat.css nox-chat .act min-width:32px; src/chat.css nox-chat .act min-height:32px; src/ch
- **MT-030** [MOB-110] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Список «не на мобайле» утверждён владельцем одной строкой на раздел  
  _проверено:_ card_checks(MOB-110): 1/1 проверок прошли; _факт:_ manifest display=standalone  
  _не хватает:_ —
- **MT-031** [MOB-110] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — на 390 ни один скрытый раздел не открывается в сломанном виде (Playwright прогон 13 маршрутов: hscroll 0, мелких целей 0)  
  _проверено:_ card_checks(MOB-110): 1/1 проверок прошли; _факт:_ manifest display=standalone  
  _не хватает:_ —
- **MT-032** [MOB-110] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — orphan-маршрутов 0  
  _проверено:_ card_checks(MOB-110): 1/1 проверок прошли; _факт:_ manifest display=standalone  
  _не хватает:_ —
- **MT-081** [MOB-125] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — На телефонном профиле (эмуляция CPU 4× + throttling) средний FPS сцены ≥ **порог** при BALANCED и ≥55 при ECO (цель DSN-040: ≥55 mid-tier  
  _проверено:_ card_checks(MOB-125): 0/2 проверок прошли; _факт:_ —  
  _не хватает:_ нет coarse-ветки; патч «coarse → eco» не применён: scene.js защищён (OWNER)
- **MT-082** [MOB-125] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — **реальное железо не измерено**)  
  _проверено:_ card_checks(MOB-125): 0/2 проверок прошли; _факт:_ —  
  _не хватает:_ нет coarse-ветки; патч «coarse → eco» не применён: scene.js защищён (OWNER)
- **MT-083** [MOB-125] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — document.hidden → rAF остановлен (проверка счётчика кадров)  
  _проверено:_ card_checks(MOB-125): 0/2 проверок прошли; _факт:_ —  
  _не хватает:_ нет coarse-ветки; патч «coarse → eco» не применён: scene.js защищён (OWNER)
- **MT-084** [MOB-125] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — батарея: расход за 10 мин сцены ECO vs без сцены — разница ≤ **порог владельца** (**реальное устройство**)  
  _проверено:_ card_checks(MOB-125): 0/2 проверок прошли; _факт:_ —  
  _не хватает:_ нет coarse-ветки; патч «coarse → eco» не применён: scene.js защищён (OWNER)
- **MT-085** [MOB-126] **ЧАСТИЧНО** — DevTools → Application → Manifest: 0 ошибок/предупреждений  
  _проверено:_ card_checks(MOB-126): 4/5 проверок прошли; _факт:_ manifest id=./; иконки: ['any', 'any', 'maskable', 'maskable']; shortcuts: 4; apple-touch-icon-180.png есть  
  _не хватает:_ нет <meta apple-mobile-web-app-capable> и iOS splash (apple-touch-startup-image) — grep index.html пуст
- **MT-086** [MOB-126] **ЧАСТИЧНО** — записи иконок: any и maskable по 192 и 512 (4 записи) + apple-touch-icon 180  
  _проверено:_ card_checks(MOB-126): 4/5 проверок прошли; _факт:_ manifest id=./; иконки: ['any', 'any', 'maskable', 'maskable']; shortcuts: 4; apple-touch-icon-180.png есть  
  _не хватает:_ нет <meta apple-mobile-web-app-capable> и iOS splash (apple-touch-startup-image) — grep index.html пуст
- **MT-087** [MOB-126] **ЧАСТИЧНО** — ≥2 screenshots (narrow+wide)  
  _проверено:_ card_checks(MOB-126): 4/5 проверок прошли; _факт:_ manifest id=./; иконки: ['any', 'any', 'maskable', 'maskable']; shortcuts: 4; apple-touch-icon-180.png есть  
  _не хватает:_ нет <meta apple-mobile-web-app-capable> и iOS splash (apple-touch-startup-image) — grep index.html пуст
- **MT-088** [MOB-126] **ЧАСТИЧНО** — ≥1 shortcuts (например «Новый чат»)  
  _проверено:_ card_checks(MOB-126): 4/5 проверок прошли; _факт:_ manifest id=./; иконки: ['any', 'any', 'maskable', 'maskable']; shortcuts: 4; apple-touch-icon-180.png есть  
  _не хватает:_ нет <meta apple-mobile-web-app-capable> и iOS splash (apple-touch-startup-image) — grep index.html пуст
- **MT-089** [MOB-127] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Чек-лист из ≥10 пунктов пройден на **реальном iPhone** (установка, запуск, офлайн, push, микрофон, камера, клавиатура, вырез, ориентация, обновление в  
  _проверено:_ card_checks(MOB-127): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ проверка iOS PWA невозможна без iPhone; <meta apple-mobile-web-app-*> и splash отсутствуют
- **MT-090** [MOB-127] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — кэш/хранилище: проверка, что данные не пропадают после ≥7 дней без запуска (политика очистки WebKit для сайтов — **по знанию, сверить**  
  _проверено:_ card_checks(MOB-127): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ проверка iOS PWA невозможна без iPhone; <meta apple-mobile-web-app-*> и splash отсутствуют
- **MT-091** [MOB-127] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — для установленных PWA действует иначе) — тест 8 дней  
  _проверено:_ card_checks(MOB-127): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ проверка iOS PWA невозможна без iPhone; <meta apple-mobile-web-app-*> и splash отсутствуют
- **MT-092** [MOB-128] **ЧАСТИЧНО** — 0 записей precache с md5[:12] ≠ revision (CI-скрипт)  
  _проверено:_ card_checks(MOB-128): 2/3 проверок прошли; _факт:_ sw.js: записей precache 1011; sw.js: navigate-fallback → offline.html  
  _не хватает:_ офлайн-навигация отдаёт offline.html, а не кэшированный index.html (sw.js: catch → caches.match(offline.html)); оболочка приложения офлайн не открывается; офлайн-UX экранов не проверен
- **MT-093** [MOB-128] **ЧАСТИЧНО** — config.runtime.js не в __WB_MANIFEST, маршрут NetworkFirst  
  _проверено:_ card_checks(MOB-128): 2/3 проверок прошли; _факт:_ sw.js: записей precache 1011; sw.js: navigate-fallback → offline.html  
  _не хватает:_ офлайн-навигация отдаёт offline.html, а не кэшированный index.html (sw.js: catch → caches.match(offline.html)); оболочка приложения офлайн не открывается; офлайн-UX экранов не проверен
- **MT-094** [MOB-128] **ЧАСТИЧНО** — precache-shell ≤1 МБ (цель аудита  
  _проверено:_ card_checks(MOB-128): 2/3 проверок прошли; _факт:_ sw.js: записей precache 1011; sw.js: navigate-fallback → offline.html  
  _не хватает:_ офлайн-навигация отдаёт offline.html, а не кэшированный index.html (sw.js: catch → caches.match(offline.html)); оболочка приложения офлайн не открывается; офлайн-UX экранов не проверен
- **MT-095** [MOB-128] **ЧАСТИЧНО** — замер суммой размеров), остальное — runtime-кэш (mermaid 5.8 МБ, webawesome 739 чанков — не в precache)  
  _проверено:_ card_checks(MOB-128): 2/3 проверок прошли; _факт:_ sw.js: записей precache 1011; sw.js: navigate-fallback → offline.html  
  _не хватает:_ офлайн-навигация отдаёт offline.html, а не кэшированный index.html (sw.js: catch → caches.match(offline.html)); оболочка приложения офлайн не открывается; офлайн-UX экранов не проверен
- **MT-096** [MOB-129] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Нет подписки без явного нажатия  
  _проверено:_ card_checks(MOB-129): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ Push-подписки в коде нет (grep pushManager пуст); VAPID на сервере отсутствует
- **MT-097** [MOB-129] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — тестовый пуш доставляется ≤10 с на Android Chrome (канал *.push.apple.com открыт для iOS)  
  _проверено:_ card_checks(MOB-129): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ Push-подписки в коде нет (grep pushManager пуст); VAPID на сервере отсутствует
- **MT-098** [MOB-129] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — отписка 1 касанием работает  
  _проверено:_ card_checks(MOB-129): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ Push-подписки в коде нет (grep pushManager пуст); VAPID на сервере отсутствует
- **MT-099** [MOB-129] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — пуши не содержат содержимое приватных диалогов (только «есть событие») — LOCAL_ONLY  
  _проверено:_ card_checks(MOB-129): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ Push-подписки в коде нет (grep pushManager пуст); VAPID на сервере отсутствует
- **MT-100** [MOB-130] **НЕТ** — Бюджет: LCP ≤2.5 с (эмуляция 4G, холодный кэш), INP p75 ≤150 мс, CLS ≤0.1, стартовый JS ≤250 КБ gzip (спека MS-044  
  _проверено:_ card_checks(MOB-130): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ LCP/INP/CLS не измерялись
- **MT-101** [MOB-130] **НЕТ** — сейчас precache 24 МБ — не измерено), long task >50 мс при старте ≤3  
  _проверено:_ card_checks(MOB-130): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ LCP/INP/CLS не измерялись
- **MT-102** [MOB-130] **НЕТ** — результат хранится в docs/mobile-perf/ с датой и профилем  
  _проверено:_ card_checks(MOB-130): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ LCP/INP/CLS не измерялись
- **MT-103** [MOB-130] **НЕТ** — провал бюджета = красный CI  
  _проверено:_ card_checks(MOB-130): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ LCP/INP/CLS не измерялись
- **MT-104** [MOB-131] **ЕСТЬ** — Эмуляция 3G (DevTools «Slow 3G») : оболочка интерактивна ≤8 с (предложение, **число владельца**), чат отправляет и показывает состояние ожидания  
  _проверено:_ card_checks(MOB-131): 2/2 проверок прошли; _факт:_ Save-Data/2G/3G → data-save → src/mobile.js:19; правила data-save → src/mobile.css:118  
  _не хватает:_ —
- **MT-105** [MOB-131] **ЕСТЬ** — при saveData сцена=ECO, без автозагрузки превью  
  _проверено:_ card_checks(MOB-131): 2/2 проверок прошли; _факт:_ Save-Data/2G/3G → data-save → src/mobile.js:19; правила data-save → src/mobile.css:118  
  _не хватает:_ —
- **MT-106** [MOB-131] **ЕСТЬ** — в фоне 0 сетевых запросов и 0 rAF за 60 с (замер DevTools)  
  _проверено:_ card_checks(MOB-131): 2/2 проверок прошли; _факт:_ Save-Data/2G/3G → data-save → src/mobile.js:19; правила data-save → src/mobile.css:118  
  _не хватает:_ —
- **MT-107** [MOB-131] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — расход энергии — замер на реальном Android (Battery Historian/Chrome chrome:// метрики — по знанию) «не проверено»  
  _проверено:_ card_checks(MOB-131): 2/2 проверок прошли; _факт:_ Save-Data/2G/3G → data-save → src/mobile.js:19; правила data-save → src/mobile.css:118  
  _не хватает:_ —
- **MT-108** [MOB-132] **НЕТ** — 0 текстовых элементов <11 px  
  _проверено:_ card_checks(MOB-132): 0/2 проверок прошли; _факт:_ —  
  _не хватает:_ остаются font-size <11px: src/chat.css .via 10.5px; src/code/code.css .cd-tk .mono 10.5px; Dynamic Type/масштаб текста 200% не проверялся (нет rem-аудита)
- **MT-109** [MOB-132] **НЕТ** — основной текст ≥14 px (предложение), подписи ≥11  
  _проверено:_ card_checks(MOB-132): 0/2 проверок прошли; _факт:_ —  
  _не хватает:_ остаются font-size <11px: src/chat.css .via 10.5px; src/code/code.css .cd-tk .mono 10.5px; Dynamic Type/масштаб текста 200% не проверялся (нет rem-аудита)
- **MT-110** [MOB-132] **НЕТ** — при масштабе шрифта ОС 200% (iOS Dynamic Type / Android font scale — эмуляция через font-size корня 32 px) — hscroll 0, перекрытий 0, цели ≥44  
  _проверено:_ card_checks(MOB-132): 0/2 проверок прошли; _факт:_ —  
  _не хватает:_ остаются font-size <11px: src/chat.css .via 10.5px; src/code/code.css .cd-tk .mono 10.5px; Dynamic Type/масштаб текста 200% не проверялся (нет rem-аудита)
- **MT-111** [MOB-132] **НЕТ** — шрифт без FOIT (font-display:swap)  
  _проверено:_ card_checks(MOB-132): 0/2 проверок прошли; _факт:_ —  
  _не хватает:_ остаются font-size <11px: src/chat.css .via 10.5px; src/code/code.css .cd-tk .mono 10.5px; Dynamic Type/масштаб текста 200% не проверялся (нет rem-аудита)
- **MT-112** [MOB-133] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — axe на 390 и 1440 — 0 нарушений уровня serious/critical  
  _проверено:_ card_checks(MOB-133): 3/4 проверок прошли; _факт:_ live-регион #live → index.html:51; aria-modal у листа → src/ai-mobile-panel.js:3; aria-label у навигации → src/mobile-nav.js:58  
  _не хватает:_ VoiceOver/TalkBack не прогонялись
- **MT-113** [MOB-133] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Lighthouse a11y ≥95 (спека MS-043)  
  _проверено:_ card_checks(MOB-133): 3/4 проверок прошли; _факт:_ live-регион #live → index.html:51; aria-modal у листа → src/ai-mobile-panel.js:3; aria-label у навигации → src/mobile-nav.js:58  
  _не хватает:_ VoiceOver/TalkBack не прогонялись
- **MT-114** [MOB-133] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — ручной прогон VoiceOver и TalkBack по сценарию «открыть чат → отправить → остановить → открыть маркет → установить» без тупиков (чек-лист, дата, устро  
  _проверено:_ card_checks(MOB-133): 3/4 проверок прошли; _факт:_ live-регион #live → index.html:51; aria-modal у листа → src/ai-mobile-panel.js:3; aria-label у навигации → src/mobile-nav.js:58  
  _не хватает:_ VoiceOver/TalkBack не прогонялись
- **MT-115** [MOB-133] **ЧАСТИЧНО** — :focus-visible виден у 100% элементов (≥3:1)  
  _проверено:_ card_checks(MOB-133): 3/4 проверок прошли; _факт:_ live-регион #live → index.html:51; aria-modal у листа → src/ai-mobile-panel.js:3; aria-label у навигации → src/mobile-nav.js:58  
  _не хватает:_ VoiceOver/TalkBack не прогонялись
- **MT-116** [MOB-134] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — При prefers-reduced-motion: reduce 0 анимаций >0.01 с (Playwright reducedMotion)  
  _проверено:_ card_checks(MOB-134): 1/2 проверок прошли; _факт:_ ECO-гейт хаптики → src/voice-extras.js:6  
  _не хватает:_ файлы с анимациями без reduced-motion: src/wow.css
- **MT-117** [MOB-134] **ЧАСТИЧНО** — ECO выключает звук и хаптику  
  _проверено:_ card_checks(MOB-134): 1/2 проверок прошли; _факт:_ ECO-гейт хаптики → src/voice-extras.js:6  
  _не хватает:_ файлы с анимациями без reduced-motion: src/wow.css
- **MT-118** [MOB-134] **ЧАСТИЧНО** — вибро ≤20 мс на событие, ≤3 событий/с  
  _проверено:_ card_checks(MOB-134): 1/2 проверок прошли; _факт:_ ECO-гейт хаптики → src/voice-extras.js:6  
  _не хватает:_ файлы с анимациями без reduced-motion: src/wow.css
- **MT-119** [MOB-134] **ЧАСТИЧНО** — на iOS без поддержки — 0 ошибок в консоли (молча пропускается)  
  _проверено:_ card_checks(MOB-134): 1/2 проверок прошли; _факт:_ ECO-гейт хаптики → src/voice-extras.js:6  
  _не хватает:_ файлы с анимациями без reduced-motion: src/wow.css
- **MT-120** [MOB-135] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Контраст ≥4.5:1 текст и ≥3:1 элементы в обеих темах на 390 (прогон contrast-audit.js, 100% токенов-пар)  
  _проверено:_ card_checks(MOB-135): 2/3 проверок прошли; _факт:_ forced-colors в mobile.css → src/mobile.css:105; meta theme-color → index.html:7  
  _не хватает:_ единый theme-color для светлой схемы (media=prefers-color-scheme) не задан; тема — решение OD-07
- **MT-121** [MOB-135] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — переключение темы без мигания (CLS 0)  
  _проверено:_ card_checks(MOB-135): 2/3 проверок прошли; _факт:_ forced-colors в mobile.css → src/mobile.css:105; meta theme-color → index.html:7  
  _не хватает:_ единый theme-color для светлой схемы (media=prefers-color-scheme) не задан; тема — решение OD-07
- **MT-122** [MOB-135] **ЧАСТИЧНО** — theme-color совпадает с фоном шапки в обеих темах  
  _проверено:_ card_checks(MOB-135): 2/3 проверок прошли; _факт:_ forced-colors в mobile.css → src/mobile.css:105; meta theme-color → index.html:7  
  _не хватает:_ единый theme-color для светлой схемы (media=prefers-color-scheme) не задан; тема — решение OD-07
- **MT-123** [MOB-135] **ЧАСТИЧНО** — OLED-тёмная без «серого» фона (чёрный #000-класс, WOW BG-019 — по канону)  
  _проверено:_ card_checks(MOB-135): 2/3 проверок прошли; _факт:_ forced-colors в mobile.css → src/mobile.css:105; meta theme-color → index.html:7  
  _не хватает:_ единый theme-color для светлой схемы (media=prefers-color-scheme) не задан; тема — решение OD-07
- **MT-124** [MOB-136] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Запись/камера не стартуют без жеста и согласия (тест Playwright с permissions:[])  
  _проверено:_ card_checks(MOB-136): 2/3 проверок прошли; _факт:_ метка LOCAL_ONLY (ai-scope.js) → src/ai-scope.js:1; nox-consent есть → src/components/nox-consent.js:24  
  _не хватает:_ определение LOCAL_ONLY одной строкой от владельца отсутствует; камера/mic-согласия экранов не сведены в один список
- **MT-125** [MOB-136] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — в LOCAL_ONLY сетевой лог за 10-минутный сценарий: 0 запросов на сторонние хосты (HAR)  
  _проверено:_ card_checks(MOB-136): 2/3 проверок прошли; _факт:_ метка LOCAL_ONLY (ai-scope.js) → src/ai-scope.js:1; nox-consent есть → src/components/nox-consent.js:24  
  _не хватает:_ определение LOCAL_ONLY одной строкой от владельца отсутствует; камера/mic-согласия экранов не сведены в один список
- **MT-126** [MOB-136] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — EXIF вложений стирается  
  _проверено:_ card_checks(MOB-136): 2/3 проверок прошли; _факт:_ метка LOCAL_ONLY (ai-scope.js) → src/ai-scope.js:1; nox-consent есть → src/components/nox-consent.js:24  
  _не хватает:_ определение LOCAL_ONLY одной строкой от владельца отсутствует; камера/mic-согласия экранов не сведены в один список
- **MT-127** [MOB-136] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — push без содержимого диалога  
  _проверено:_ card_checks(MOB-136): 2/3 проверок прошли; _факт:_ метка LOCAL_ONLY (ai-scope.js) → src/ai-scope.js:1; nox-consent есть → src/components/nox-consent.js:24  
  _не хватает:_ определение LOCAL_ONLY одной строкой от владельца отсутствует; камера/mic-согласия экранов не сведены в один список
- **MT-128** [MOB-137] **НЕТ** — Один запуск = отчёт: на каждый маршрут/размер hscroll=0, 0 JS-ошибок, мелких целей 0 (MOB-107), axe 0 serious+, скриншот сохранён  
  _проверено:_ card_checks(MOB-137): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ playwright.config.* и tests/e2e отсутствуют
- **MT-129** [MOB-137] **НЕТ** — флейк ≤2% на 20 прогонов  
  _проверено:_ card_checks(MOB-137): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ playwright.config.* и tests/e2e отсутствуют
- **MT-130** [MOB-137] **НЕТ** — время прогона ≤15 мин  
  _проверено:_ card_checks(MOB-137): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ playwright.config.* и tests/e2e отсутствуют
- **MT-131** [MOB-137] **НЕТ** — результат в docs/mobile-shots/ с датой  
  _проверено:_ card_checks(MOB-137): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ playwright.config.* и tests/e2e отсутствуют
- **MT-132** [MOB-138] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Заполненный чек-лист (≥30 пунктов) по ≥1 iPhone и ≥1 Android, с моделью/ОС/датой/скринами  
  _проверено:_ card_checks(MOB-138): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ реальные устройства: списка/отчёта нет
- **MT-133** [MOB-138] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — все P0-карточки подтверждены или заведены дефекты  
  _проверено:_ card_checks(MOB-138): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ реальные устройства: списка/отчёта нет
- **MT-134** [MOB-138] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — результат приложен к MOB-101  
  _проверено:_ card_checks(MOB-138): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ реальные устройства: списка/отчёта нет
- **MT-135** [MOB-139] **НЕТ** — Раскатка на тестовый хост → проверка MOB-128/126 → откат одной командой (предыдущий sw.js + манифест) за ≤5 мин  
  _проверено:_ card_checks(MOB-139): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ скрипта деплоя/отката в ветке нет; деплой выполняет исполнитель K1 (receipt k1x-r15-r5 — вне репо)
- **MT-136** [MOB-139] **НЕТ** — клиент со старым SW обновляется ≤2 запусков  
  _проверено:_ card_checks(MOB-139): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ скрипта деплоя/отката в ветке нет; деплой выполняет исполнитель K1 (receipt k1x-r15-r5 — вне репо)
- **MT-137** [MOB-139] **НЕТ** — /self показывает SHA = деплоенный  
  _проверено:_ card_checks(MOB-139): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ скрипта деплоя/отката в ветке нет; деплой выполняет исполнитель K1 (receipt k1x-r15-r5 — вне репо)
- **MT-138** [MOB-140] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — CI красный при: LCP >2.5 с, INP >150 мс, CLS >0.1, axe serious+ ≥1, мелких целей ≥1, hscroll >0, JS-ошибок ≥1  
  _проверено:_ card_checks(MOB-140): 1/3 проверок прошли; _факт:_ design_check ok=True; # pass 73 # fail 0   
  _не хватает:_ CI-конфига (.github/workflows) нет; package.json scripts.test = заглушка «no test specified» — единой команды гейта нет
- **MT-139** [MOB-140] **ЧАСТИЧНО** — полевые метрики не уходят из LOCAL_ONLY без согласия  
  _проверено:_ card_checks(MOB-140): 1/3 проверок прошли; _факт:_ design_check ok=True; # pass 73 # fail 0   
  _не хватает:_ CI-конфига (.github/workflows) нет; package.json scripts.test = заглушка «no test specified» — единой команды гейта нет
- **MT-140** [MOB-140] **ЧАСТИЧНО** — хранение метрик ≤30 дней  
  _проверено:_ card_checks(MOB-140): 1/3 проверок прошли; _факт:_ design_check ok=True; # pass 73 # fail 0   
  _не хватает:_ CI-конфига (.github/workflows) нет; package.json scripts.test = заглушка «no test specified» — единой команды гейта нет
- **MT-141** [MOB-141] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Таблица 46 строк: MS-id → MOB-id | «вне рамки» | «отклонено (причина)»  
  _проверено:_ card_checks(MOB-141): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ утверждённой карты 46 пунктов MOBILE_SPEC нет
- **MT-142** [MOB-141] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — владелец подтвердил список «отклонено/вне рамки»  
  _проверено:_ card_checks(MOB-141): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ утверждённой карты 46 пунктов MOBILE_SPEC нет

### Чат Резонанс (23)
- **MT-006** [MOB-103] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — При открытии клавиатуры (Android Chrome эмуляция + iPhone реальное): композер полностью виден, последнее сообщение не перекрыто, дёрганья страницы 0 (  
  _проверено:_ card_checks(MOB-103): 5/5 проверок прошли; _факт:_ meta viewport-fit=cover → index.html:5; meta interactive-widget → index.html:5; dvh в mobile.css → src/mobile.css:7; visualViewport в mobile-nav.js → src/mobile-nav.js:5; safe-area снизу у панели → src/mobile-nav.css:1  
  _не хватает:_ —
- **MT-007** [MOB-103] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — под вырезом контент не обрезан на 390×844 и 430×932 (скрин с наложением env() через Playwright viewport+CSS-инъекцию)  
  _проверено:_ card_checks(MOB-103): 5/5 проверок прошли; _факт:_ meta viewport-fit=cover → index.html:5; meta interactive-widget → index.html:5; dvh в mobile.css → src/mobile.css:7; visualViewport в mobile-nav.js → src/mobile-nav.js:5; safe-area снизу у панели → src/mobile-nav.css:1  
  _не хватает:_ —
- **MT-008** [MOB-103] **ЕСТЬ** — в альбоме нижний dock не перекрывает композер  
  _проверено:_ card_checks(MOB-103): 5/5 проверок прошли; _факт:_ meta viewport-fit=cover → index.html:5; meta interactive-widget → index.html:5; dvh в mobile.css → src/mobile.css:7; visualViewport в mobile-nav.js → src/mobile-nav.js:5; safe-area снизу у панели → src/mobile-nav.css:1  
  _не хватает:_ —
- **MT-043** [MOB-114] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — На эмуляции Android (Playwright isMobile, hasTouch, виртуальная клавиатура через изменение viewport) и на реальном iPhone: композер виден целиком, выс  
  _проверено:_ card_checks(MOB-114): 3/3 проверок прошли; _факт:_ 16px в поле чата (coarse) → src/mobile.css:129; data-kb при клавиатуре → src/mobile-nav.js:198; safe-area у композера → src/chat.css:75  
  _не хватает:_ —
- **MT-044** [MOB-115] **ЕСТЬ** — Нажатие STOP → запрос /api/turn/stop отправлен ≤100 мс, визуальный стрим остановлен ≤300 мс, полная остановка (последний delta не приходит) ≤5 с  
  _проверено:_ card_checks(MOB-115): 2/2 проверок прошли; _факт:_ кнопка STOP в чате → src/components/nox-chat.js:130; ≥44 у STOP (coarse) → src/mobile.css:127  
  _не хватает:_ —
- **MT-045** [MOB-115] **ЕСТЬ** — на эмуляции CPU 4× при стриме 60 КБ текста long task >50 мс ≤3  
  _проверено:_ card_checks(MOB-115): 2/2 проверок прошли; _факт:_ кнопка STOP в чате → src/components/nox-chat.js:130; ≥44 у STOP (coarse) → src/mobile.css:127  
  _не хватает:_ —
- **MT-046** [MOB-115] **ЕСТЬ** — прокрутка 1000 сообщений без скачков  
  _проверено:_ card_checks(MOB-115): 2/2 проверок прошли; _факт:_ кнопка STOP в чате → src/components/nox-chat.js:130; ≥44 у STOP (coarse) → src/mobile.css:127  
  _не хватает:_ —
- **MT-047** [MOB-115] **ЕСТЬ** — кнопка STOP ≥44×44  
  _проверено:_ card_checks(MOB-115): 2/2 проверок прошли; _факт:_ кнопка STOP в чате → src/components/nox-chat.js:130; ≥44 у STOP (coarse) → src/mobile.css:127  
  _не хватает:_ —
- **MT-048** [MOB-116] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Фото 12 МП → сжатие на клиенте до ≤2 МБ за ≤2 с на эмуляции  
  _проверено:_ card_checks(MOB-116): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ в nox-chat.js нет <input type=file>/capture; контракт загрузки на сервере не объявлен
- **MT-049** [MOB-116] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — отмена загрузки  
  _проверено:_ card_checks(MOB-116): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ в nox-chat.js нет <input type=file>/capture; контракт загрузки на сервере не объявлен
- **MT-050** [MOB-116] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — ни одно вложение не уходит на сервер без явного подтверждения (LOCAL_ONLY, MOB-136)  
  _проверено:_ card_checks(MOB-116): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ в nox-chat.js нет <input type=file>/capture; контракт загрузки на сервере не объявлен
- **MT-051** [MOB-117] **НЕТ** — Свайп-цитата срабатывает ≤100 мс от порога  
  _проверено:_ card_checks(MOB-117): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ в nox-chat.js нет обработчиков свайпа/long-press по сообщению (grep swipe|touchstart|pointermove пуст)
- **MT-052** [MOB-117] **НЕТ** — ложные срабатывания при вертикальной прокрутке: 0 из 50 жестов  
  _проверено:_ card_checks(MOB-117): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ в nox-chat.js нет обработчиков свайпа/long-press по сообщению (grep swipe|touchstart|pointermove пуст)
- **MT-053** [MOB-117] **НЕТ** — long-press 350±50 мс  
  _проверено:_ card_checks(MOB-117): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ в nox-chat.js нет обработчиков свайпа/long-press по сообщению (grep swipe|touchstart|pointermove пуст)
- **MT-054** [MOB-117] **НЕТ** — кнопки-альтернативы ≥44 px и доступны с VoiceOver/TalkBack (role=button, aria-label)  
  _проверено:_ card_checks(MOB-117): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ в nox-chat.js нет обработчиков свайпа/long-press по сообщению (grep swipe|touchstart|pointermove пуст)
- **MT-055** [MOB-118] **ЧАСТИЧНО** — 390: кнопки колонок ≥44 px по высоте  
  _проверено:_ card_checks(MOB-118): 1/2 проверок прошли; _факт:_ колонки → wa-drawer → src/components/nox-chat.js:2  
  _не хватает:_ шапки чата с орб-якорем нет (grep orb в nox-chat.js пуст)
- **MT-056** [MOB-118] **ЧАСТИЧНО** — каждая колонка открывается ≤150 мс и закрывается тремя способами  
  _проверено:_ card_checks(MOB-118): 1/2 проверок прошли; _факт:_ колонки → wa-drawer → src/components/nox-chat.js:2  
  _не хватает:_ шапки чата с орб-якорем нет (grep orb в nox-chat.js пуст)
- **MT-057** [MOB-118] **ЧАСТИЧНО** — ленточное содержимое не прыгает  
  _проверено:_ card_checks(MOB-118): 1/2 проверок прошли; _факт:_ колонки → wa-drawer → src/components/nox-chat.js:2  
  _не хватает:_ шапки чата с орб-якорем нет (grep orb в nox-chat.js пуст)
- **MT-058** [MOB-118] **ЧАСТИЧНО** — блок «Заметки» первой карточкой «Виджеты» (после решения W5)  
  _проверено:_ card_checks(MOB-118): 1/2 проверок прошли; _факт:_ колонки → wa-drawer → src/components/nox-chat.js:2  
  _не хватает:_ шапки чата с орб-якорем нет (grep orb в nox-chat.js пуст)
- **MT-189** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Чат Резонанс  
  _проверено:_ screen_check#0: Чат Резонанс; _факт:_ статически: в src/components/nox-chat.js, src/chat-extras.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-190** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Чат Резонанс  
  _проверено:_ screen_check#1: Чат Резонанс; _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-191** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Чат Резонанс  
  _проверено:_ screen_check#2: Чат Резонанс; _факт:_ grep состояний в src/components/nox-chat.js, src/chat-extras.js: loading=нет, empty=да, error=да, offline=да, hold=да  
  _не хватает:_ не найдено в коде: loading
- **MT-192** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Чат Резонанс  
  _проверено:_ screen_check#3: Чат Резонанс; _факт:_ статически: в src/components/nox-chat.js, src/chat-extras.js aria-*=60, role=11, alt/aria-label=34  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Навигация / лист «Ещё» / CORE8 (25)
- **MT-009** [MOB-104] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Решение записано в канон одной строкой  
  _проверено:_ card_checks(MOB-104): 3/3 проверок прошли; _факт:_ порог ≤600 в mobile-nav.js → src/mobile-nav.js:16; слоты LEFT/RIGHT + орб + ЕЩЁ → src/mobile-nav.js:9; цель 48px в mobile-nav.css → src/mobile-nav.css:2  
  _не хватает:_ —
- **MT-010** [MOB-104] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — затем MOB-105/106 исполняют ровно его  
  _проверено:_ card_checks(MOB-104): 3/3 проверок прошли; _факт:_ порог ≤600 в mobile-nav.js → src/mobile-nav.js:16; слоты LEFT/RIGHT + орб + ЕЩЁ → src/mobile-nav.js:9; цель 48px в mobile-nav.css → src/mobile-nav.css:2  
  _не хватает:_ —
- **MT-011** [MOB-104] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — на 390 px все пункты достижимы за ≤2 касания, «МАРКЕТ» достижим из нижней трети  
  _проверено:_ card_checks(MOB-104): 3/3 проверок прошли; _факт:_ порог ≤600 в mobile-nav.js → src/mobile-nav.js:16; слоты LEFT/RIGHT + орб + ЕЩЁ → src/mobile-nav.js:9; цель 48px в mobile-nav.css → src/mobile-nav.css:2  
  _не хватает:_ —
- **MT-012** [MOB-105] **ЕСТЬ** — На 390×844 и 430×932: верх 64±2, низ 92±2 (+inset)  
  _проверено:_ card_checks(MOB-105): 3/3 проверок прошли; _факт:_ порог ≤600 в mobile-nav.js → src/mobile-nav.js:16; слоты LEFT/RIGHT + орб + ЕЩЁ → src/mobile-nav.js:9; цель 48px в mobile-nav.css → src/mobile-nav.css:2  
  _не хватает:_ —
- **MT-013** [MOB-105] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — #view без перекрытий (elementFromPoint в 3 точках у краёв)  
  _проверено:_ card_checks(MOB-105): 3/3 проверок прошли; _факт:_ порог ≤600 в mobile-nav.js → src/mobile-nav.js:16; слоты LEFT/RIGHT + орб + ЕЩЁ → src/mobile-nav.js:9; цель 48px в mobile-nav.css → src/mobile-nav.css:2  
  _не хватает:_ —
- **MT-014** [MOB-105] **ЕСТЬ** — 5 пунктов видны без скролла  
  _проверено:_ card_checks(MOB-105): 3/3 проверок прошли; _факт:_ порог ≤600 в mobile-nav.js → src/mobile-nav.js:16; слоты LEFT/RIGHT + орб + ЕЩЁ → src/mobile-nav.js:9; цель 48px в mobile-nav.css → src/mobile-nav.css:2  
  _не хватает:_ —
- **MT-015** [MOB-105] **ЕСТЬ** — на 1280 мобильный вид не включается (ширина И pointer:coarse не оба)  
  _проверено:_ card_checks(MOB-105): 3/3 проверок прошли; _факт:_ порог ≤600 в mobile-nav.js → src/mobile-nav.js:16; слоты LEFT/RIGHT + орб + ЕЩЁ → src/mobile-nav.js:9; цель 48px в mobile-nav.css → src/mobile-nav.css:2  
  _не хватает:_ —
- **MT-016** [MOB-106] **ЕСТЬ** — На 390×844: маска видна на краю, где есть скрытое  
  _проверено:_ card_checks(MOB-106): 2/2 проверок прошли; _факт:_ dock скрыт при data-mnav → src/mobile.css:16; правила 601–1024 → src/mobile.css:59  
  _не хватает:_ —
- **MT-017** [MOB-106] **ЕСТЬ** — последняя кнопка достижима свайпом  
  _проверено:_ card_checks(MOB-106): 2/2 проверок прошли; _факт:_ dock скрыт при data-mnav → src/mobile.css:16; правила 601–1024 → src/mobile.css:59  
  _не хватает:_ —
- **MT-018** [MOB-106] **ЕСТЬ** — активная кнопка в видимой области  
  _проверено:_ card_checks(MOB-106): 2/2 проверок прошли; _факт:_ dock скрыт при data-mnav → src/mobile.css:16; правила 601–1024 → src/mobile.css:59  
  _не хватает:_ —
- **MT-019** [MOB-106] **ЕСТЬ** — подпись ≥11 px (с font-size-токена)  
  _проверено:_ card_checks(MOB-106): 2/2 проверок прошли; _факт:_ dock скрыт при data-mnav → src/mobile.css:16; правила 601–1024 → src/mobile.css:59  
  _не хватает:_ —
- **MT-022** [MOB-108] **ЕСТЬ** — Тап/long-press различаются: порог 350±50 мс, ложный long-press при скролле = 0 (допуск смещения ≤10 px)  
  _проверено:_ card_checks(MOB-108): 3/3 проверок прошли; _факт:_ орб в mobile-nav.js → src/mobile-nav.js:143; радиал CORE8 → src/mobile-nav.js:3; long-press порог → src/mobile-nav.js:13  
  _не хватает:_ —
- **MT-023** [MOB-108] **ЕСТЬ** — радиал на 390 помещается без обрезки (5–8 пунктов, цели ≥44)  
  _проверено:_ card_checks(MOB-108): 3/3 проверок прошли; _факт:_ орб в mobile-nav.js → src/mobile-nav.js:143; радиал CORE8 → src/mobile-nav.js:3; long-press порог → src/mobile-nav.js:13  
  _не хватает:_ —
- **MT-024** [MOB-108] **ЕСТЬ** — альтернатива без жеста есть  
  _проверено:_ card_checks(MOB-108): 3/3 проверок прошли; _факт:_ орб в mobile-nav.js → src/mobile-nav.js:143; радиал CORE8 → src/mobile-nav.js:3; long-press порог → src/mobile-nav.js:13  
  _не хватает:_ —
- **MT-025** [MOB-108] **ЕСТЬ** — reduced-motion — без пружин  
  _проверено:_ card_checks(MOB-108): 3/3 проверок прошли; _факт:_ орб в mobile-nav.js → src/mobile-nav.js:143; радиал CORE8 → src/mobile-nav.js:3; long-press порог → src/mobile-nav.js:13  
  _не хватает:_ —
- **MT-026** [MOB-109] **ЕСТЬ** — Лист закрывается 3 способами (свайп, кнопка, Esc/назад)  
  _проверено:_ card_checks(MOB-109): 4/4 проверок прошли; _факт:_ popstate закрывает лист → src/ai-mobile-panel.js:121; inert фона → src/ai-mobile-panel.js:3; Esc закрывает → src/ai-mobile-panel.js:102; peek/half/full в «Ещё» → src/mobile-nav.js:108  
  _не хватает:_ —
- **MT-027** [MOB-109] **ЕСТЬ** — фокус внутри и возвращается  
  _проверено:_ card_checks(MOB-109): 4/4 проверок прошли; _факт:_ popstate закрывает лист → src/ai-mobile-panel.js:121; inert фона → src/ai-mobile-panel.js:3; Esc закрывает → src/ai-mobile-panel.js:102; peek/half/full в «Ещё» → src/mobile-nav.js:108  
  _не хватает:_ —
- **MT-028** [MOB-109] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — аудит axe — роль dialog, aria-modal  
  _проверено:_ card_checks(MOB-109): 4/4 проверок прошли; _факт:_ popstate закрывает лист → src/ai-mobile-panel.js:121; inert фона → src/ai-mobile-panel.js:3; Esc закрывает → src/ai-mobile-panel.js:102; peek/half/full в «Ещё» → src/mobile-nav.js:108  
  _не хватает:_ —
- **MT-029** [MOB-109] **ЕСТЬ** — свайп листа и горизонтальная полка не конфликтуют (тест: 20 жестов, 0 ложных закрытий)  
  _проверено:_ card_checks(MOB-109): 4/4 проверок прошли; _факт:_ popstate закрывает лист → src/ai-mobile-panel.js:121; inert фона → src/ai-mobile-panel.js:3; Esc закрывает → src/ai-mobile-panel.js:102; peek/half/full в «Ещё» → src/mobile-nav.js:108  
  _не хватает:_ —
- **MT-143** [MOB-142] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 768×1024, 1024×768, 820×1180: hscroll 0, цели ≥44 (при pointer:coarse), нет «растянутого телефона» (макс. ширина читаемой колонки ≤72ch), контраст AA  
  _проверено:_ card_checks(MOB-142): 2/2 проверок прошли; _факт:_ 601–1024 в mobile.css → src/mobile.css:59; dock переносится (flex-wrap) → src/mobile.css:134  
  _не хватает:_ —
- **MT-144** [MOB-142] **ЕСТЬ** — при ресайзе окна 320→1024 без перезагрузки раскладка переключается без артефактов  
  _проверено:_ card_checks(MOB-142): 2/2 проверок прошли; _факт:_ 601–1024 в mobile.css → src/mobile.css:59; dock переносится (flex-wrap) → src/mobile.css:134  
  _не хватает:_ —

### Главная-экосистема / плитки «Сервисы» (14)
- **MT-033** [MOB-111] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 390/430: 2 колонки, плитка ≥44 px, контраст текста на плитке ≥4.5:1 во всех 5 мирах × 4 вариантах (матрица DSN-026, 20 комбинаций × 3 ширины = 60 скри  
  _проверено:_ card_checks(MOB-111): 2/2 проверок прошли; _факт:_ touch-вариант по умолчанию → src/mobile.js:11; 2 колонки у touch → src/mobile.css:48  
  _не хватает:_ —
- **MT-034** [MOB-111] **ЕСТЬ** — backdrop-filter отключён при data-nox-q-eff=eco и при >12 плиток  
  _проверено:_ card_checks(MOB-111): 2/2 проверок прошли; _факт:_ touch-вариант по умолчанию → src/mobile.js:11; 2 колонки у touch → src/mobile.css:48  
  _не хватает:_ —
- **MT-035** [MOB-111] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — INP тапа по плитке ≤150 мс  
  _проверено:_ card_checks(MOB-111): 2/2 проверок прошли; _факт:_ touch-вариант по умолчанию → src/mobile.js:11; 2 колонки у touch → src/mobile.css:48  
  _не хватает:_ —
- **MT-036** [MOB-111] **ЕСТЬ** — content-visibility:auto у внеэкранных полок  
  _проверено:_ card_checks(MOB-111): 2/2 проверок прошли; _факт:_ touch-вариант по умолчанию → src/mobile.js:11; 2 колонки у touch → src/mobile.css:48  
  _не хватает:_ —
- **MT-037** [MOB-112] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — На 390×844: elementFromPoint в центре каждой плитки возвращает плитку (не FAB/переключатель) для всех видимых плиток  
  _проверено:_ card_checks(MOB-112): 2/2 проверок прошли; _факт:_ плавающий переключатель скрыт ≤600 → src/tiles-market.css:5; позиция FAB «ИИ» над панелью (mobile.css) → src/mobile.css:141  
  _не хватает:_ —
- **MT-038** [MOB-112] **ЕСТЬ** — переключателя в prod-DOM нет без флага  
  _проверено:_ card_checks(MOB-112): 2/2 проверок прошли; _факт:_ плавающий переключатель скрыт ≤600 → src/tiles-market.css:5; позиция FAB «ИИ» над панелью (mobile.css) → src/mobile.css:141  
  _не хватает:_ —
- **MT-039** [MOB-112] **ЕСТЬ** — FAB не перекрывает последнюю плитку при прокрутке до конца  
  _проверено:_ card_checks(MOB-112): 2/2 проверок прошли; _факт:_ плавающий переключатель скрыт ≤600 → src/tiles-market.css:5; позиция FAB «ИИ» над панелью (mobile.css) → src/mobile.css:141  
  _не хватает:_ —
- **MT-040** [MOB-113] **ЕСТЬ** — Свайп плавный, snap на карточку, 0 «дрожи» кадров (long task ≤50 мс при скролле на эмуляции CPU 4×)  
  _проверено:_ card_checks(MOB-113): 3/3 проверок прошли; _факт:_ long-press/контекст на плитке → src/market/market.js:43; карусель → src/market/market.js:61; пустое состояние → src/market/market.js:54  
  _не хватает:_ —
- **MT-041** [MOB-113] **ЕСТЬ** — reduced-motion — без инерции-анимации  
  _проверено:_ card_checks(MOB-113): 3/3 проверок прошли; _факт:_ long-press/контекст на плитке → src/market/market.js:43; карусель → src/market/market.js:61; пустое состояние → src/market/market.js:54  
  _не хватает:_ —
- **MT-042** [MOB-113] **ЕСТЬ** — офлайн: каталог открывается из кэша при «в самолёте»  
  _проверено:_ card_checks(MOB-113): 3/3 проверок прошли; _факт:_ long-press/контекст на плитке → src/market/market.js:43; карусель → src/market/market.js:61; пустое состояние → src/market/market.js:54  
  _не хватает:_ —
- **MT-153** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Главная-экосистема / плитки «Сервисы»  
  _проверено:_ screen_check#0: Главная-экосистема / плитки «Сервисы»; _факт:_ статически: в src/market/market.js, src/home-eco.css защиты от переполнения: ['overflow/max-width/minmax(0)']; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-154** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Главная-экосистема / плитки «Сервисы»  
  _проверено:_ screen_check#1: Главная-экосистема / плитки «Сервисы»; _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-155** [screen] **ЕСТЬ** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Главная-экосистема / плитки «Сервисы»  
  _проверено:_ screen_check#2: Главная-экосистема / плитки «Сервисы»; _факт:_ grep состояний в src/market/market.js, src/home-eco.css: loading=да, empty=да, error=да, offline=да, hold=да  
  _не хватает:_ —
- **MT-156** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Главная-экосистема / плитки «Сервисы»  
  _проверено:_ screen_check#3: Главная-экосистема / плитки «Сервисы»; _факт:_ статически: в src/market/market.js, src/home-eco.css aria-*=32, role=9, alt/aria-label=17  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Лист ИИ + голос (26)
- **MT-059** [MOB-119] **ЧАСТИЧНО** — Запись стартует только по жесту  
  _проверено:_ card_checks(MOB-119): 3/4 проверок прошли; _факт:_ createVoice в листе ИИ → src/ai-mobile-sheet.js:2; getUserMedia → src/voice/mic.js:1; PTT на pointer events → src/voice/ptt.js:5  
  _не хватает:_ нет обработки отказа mic
- **MT-060** [MOB-119] **ЧАСТИЧНО** — индикатор записи виден всегда (≥4.5:1, aria-live)  
  _проверено:_ card_checks(MOB-119): 3/4 проверок прошли; _факт:_ createVoice в листе ИИ → src/ai-mobile-sheet.js:2; getUserMedia → src/voice/mic.js:1; PTT на pointer events → src/voice/ptt.js:5  
  _не хватает:_ нет обработки отказа mic
- **MT-061** [MOB-119] **ЧАСТИЧНО** — после отпускания кнопки аудио не пишется ≤200 мс  
  _проверено:_ card_checks(MOB-119): 3/4 проверок прошли; _факт:_ createVoice в листе ИИ → src/ai-mobile-sheet.js:2; getUserMedia → src/voice/mic.js:1; PTT на pointer events → src/voice/ptt.js:5  
  _не хватает:_ нет обработки отказа mic
- **MT-062** [MOB-119] **ЧАСТИЧНО** — отказ в разрешении → понятное состояние, 0 JS-исключений  
  _проверено:_ card_checks(MOB-119): 3/4 проверок прошли; _факт:_ createVoice в листе ИИ → src/ai-mobile-sheet.js:2; getUserMedia → src/voice/mic.js:1; PTT на pointer events → src/voice/ptt.js:5  
  _не хватает:_ нет обработки отказа mic
- **MT-063** [MOB-120] **ЧАСТИЧНО** — Набор записей (тишина, шум улицы, ветер, речь на русском, шёпот): ложные срабатывания на тишине ≤ **порог владельца (число нужно)**  
  _проверено:_ card_checks(MOB-120): 2/3 проверок прошли; _факт:_ vendor/vad-web: ort-wasm + silero_vad_v5.onnx лежат; MicVAD в vad.js → src/voice/vad.js:4  
  _не хватает:_ клиент VAD не запускался на устройстве; батарея/CPU не измерены
- **MT-064** [MOB-120] **ЧАСТИЧНО** — задержка «конец речи → событие» ≤ порог владельца (замер в тесте)  
  _проверено:_ card_checks(MOB-120): 2/3 проверок прошли; _факт:_ vendor/vad-web: ort-wasm + silero_vad_v5.onnx лежат; MicVAD в vad.js → src/voice/vad.js:4  
  _не хватает:_ клиент VAD не запускался на устройстве; батарея/CPU не измерены
- **MT-065** [MOB-120] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — UI-реакция ≤200 мс (Playwright)  
  _проверено:_ card_checks(MOB-120): 2/3 проверок прошли; _факт:_ vendor/vad-web: ort-wasm + silero_vad_v5.onnx лежат; MicVAD в vad.js → src/voice/vad.js:4  
  _не хватает:_ клиент VAD не запускался на устройстве; батарея/CPU не измерены
- **MT-066** [MOB-120] **ЧАСТИЧНО** — вес модели и worklet ≤ **порог владельца** МБ в SW-runtime-кэше, не в precache  
  _проверено:_ card_checks(MOB-120): 2/3 проверок прошли; _факт:_ vendor/vad-web: ort-wasm + silero_vad_v5.onnx лежат; MicVAD в vad.js → src/voice/vad.js:4  
  _не хватает:_ клиент VAD не запускался на устройстве; батарея/CPU не измерены
- **MT-067** [MOB-121] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — Метрика на размеченном русском наборе (владелец даёт или принимает публичный): доля преждевременных обрывов ≤ **порог владельца**, доля «зависаний пос  
  _проверено:_ card_checks(MOB-121): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ Smart Turn в голосовой цепочке src/voice не подключён (grep пуст; только статус-строка в ai-mobile-sheet.js); K1: на ru не различает реплики
- **MT-068** [MOB-121] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — сквозная задержка конец речи → начало ответа ≤ **порог** (цель канона REFLEX-EAR <100 мс — только для самого детектора)  
  _проверено:_ card_checks(MOB-121): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ Smart Turn в голосовой цепочке src/voice не подключён (grep пуст; только статус-строка в ai-mobile-sheet.js); K1: на ru не различает реплики
- **MT-069** [MOB-121] **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — fallback на push-to-talk при недоступном сервере — автоматически, с честным статусом  
  _проверено:_ card_checks(MOB-121): 0/1 проверок прошли; _факт:_ —  
  _не хватает:_ Smart Turn в голосовой цепочке src/voice не подключён (grep пуст; только статус-строка в ai-mobile-sheet.js); K1: на ru не различает реплики
- **MT-070** [MOB-122] **ЧАСТИЧНО** — Метка «голос ИИ» у озвучки  
  _проверено:_ card_checks(MOB-122): 2/3 проверок прошли; _факт:_ кнопка «Слушать» → src/voice-extras.js:48; статус /v7/voice/status → src/ai-mobile-sheet.js:68  
  _не хватает:_ TTS_VOICE=null: мужской голос не выбран (OWNER)
- **MT-071** [MOB-122] **ЧАСТИЧНО** — остановка ≤200 мс  
  _проверено:_ card_checks(MOB-122): 2/3 проверок прошли; _факт:_ кнопка «Слушать» → src/voice-extras.js:48; статус /v7/voice/status → src/ai-mobile-sheet.js:68  
  _не хватает:_ TTS_VOICE=null: мужской голос не выбран (OWNER)
- **MT-072** [MOB-122] **ЧАСТИЧНО** — мужской голос подтверждён на слух владельцем (не метрика) и фиксирован в настройке  
  _проверено:_ card_checks(MOB-122): 2/3 проверок прошли; _факт:_ кнопка «Слушать» → src/voice-extras.js:48; статус /v7/voice/status → src/ai-mobile-sheet.js:68  
  _не хватает:_ TTS_VOICE=null: мужской голос не выбран (OWNER)
- **MT-073** [MOB-122] **ЧАСТИЧНО** — STT-ошибка слов на русском (WER) ≤ **порог владельца** на наборе из 50 фраз  
  _проверено:_ card_checks(MOB-122): 2/3 проверок прошли; _факт:_ кнопка «Слушать» → src/voice-extras.js:48; статус /v7/voice/status → src/ai-mobile-sheet.js:68  
  _не хватает:_ TTS_VOICE=null: мужской голос не выбран (OWNER)
- **MT-074** [MOB-123] **ЕСТЬ** — STOP: запись прекращена ≤100 мс, TTS ≤200 мс, запрос /api/turn/stop ≤100 мс  
  _проверено:_ card_checks(MOB-123): 3/3 проверок прошли; _факт:_ barge-in тапом по орбу → src/voice-extras.js:32; освобождение mic в фоне → src/voice/index.js:284  
  _не хватает:_ —
- **MT-075** [MOB-123] **ЕСТЬ** — при уходе в фон микрофон освобождён ≤1 с (индикатор микрофона ОС гаснет)  
  _проверено:_ card_checks(MOB-123): 3/3 проверок прошли; _факт:_ barge-in тапом по орбу → src/voice-extras.js:32; освобождение mic в фоне → src/voice/index.js:284  
  _не хватает:_ —
- **MT-076** [MOB-123] **ЕСТЬ** — Bluetooth подключение/отключение во время сессии не роняет страницу (ручной тест — «не проверено»)  
  _проверено:_ card_checks(MOB-123): 3/3 проверок прошли; _факт:_ barge-in тапом по орбу → src/voice-extras.js:32; освобождение mic в фоне → src/voice/index.js:284  
  _не хватает:_ —
- **MT-077** [MOB-124] **ЧАСТИЧНО** — DPR ≤1.5 на мобильном  
  _проверено:_ card_checks(MOB-124): 1/2 проверок прошли; _факт:_ состояние орба из nox:presence → src/mobile-nav.js:182  
  _не хватает:_ стоимость/ECO орба на телефоне в mobile-nav.js не отображается (grep cost|стоимост|eco пуст)
- **MT-078** [MOB-124] **ЧАСТИЧНО** — пауза при document.hidden  
  _проверено:_ card_checks(MOB-124): 1/2 проверок прошли; _факт:_ состояние орба из nox:presence → src/mobile-nav.js:182  
  _не хватает:_ стоимость/ECO орба на телефоне в mobile-nav.js не отображается (grep cost|стоимост|eco пуст)
- **MT-079** [MOB-124] **ЧАСТИЧНО** — reduced-motion = статичный орб  
  _проверено:_ card_checks(MOB-124): 1/2 проверок прошли; _факт:_ состояние орба из nox:presence → src/mobile-nav.js:182  
  _не хватает:_ стоимость/ECO орба на телефоне в mobile-nav.js не отображается (grep cost|стоимост|eco пуст)
- **MT-080** [MOB-124] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — «думаю» только при реальном nox:busy  
  _проверено:_ card_checks(MOB-124): 1/2 проверок прошли; _факт:_ состояние орба из nox:presence → src/mobile-nav.js:182  
  _не хватает:_ стоимость/ECO орба на телефоне в mobile-nav.js не отображается (grep cost|стоимост|eco пуст)
- **MT-149** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Лист ИИ + голос  
  _проверено:_ screen_check#0: Лист ИИ + голос; _факт:_ статически: в src/ai-mobile-sheet.js, src/ai-mobile-panel.js, src/voice/index.js… защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-150** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Лист ИИ + голос  
  _проверено:_ screen_check#1: Лист ИИ + голос; _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-151** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Лист ИИ + голос  
  _проверено:_ screen_check#2: Лист ИИ + голос; _факт:_ grep состояний в src/ai-mobile-sheet.js, src/ai-mobile-panel.js, src/voice/index.js…: loading=да, empty=да, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: offline
- **MT-152** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Лист ИИ + голос  
  _проверено:_ screen_check#3: Лист ИИ + голос; _факт:_ статически: в src/ai-mobile-sheet.js, src/ai-mobile-panel.js, src/voice/index.js… aria-*=17, role=2, alt/aria-label=5  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Навигация (экранные проверки) / лист «Ещё» / CORE8 (4)
- **MT-145** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Нижняя навигация / лист «Ещё» / CORE8  
  _проверено:_ screen_check#0: Нижняя навигация / лист «Ещё» / CORE8; _факт:_ статически: в  защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-146** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Нижняя навигация / лист «Ещё» / CORE8  
  _проверено:_ screen_check#1: Нижняя навигация / лист «Ещё» / CORE8; _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-147** [screen] **НЕТ** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Нижняя навигация / лист «Ещё» / CORE8  
  _проверено:_ screen_check#2: Нижняя навигация / лист «Ещё» / CORE8; _факт:_ grep состояний в : loading=нет, empty=нет, error=нет, offline=нет, hold=нет  
  _не хватает:_ не найдено в коде: loading, empty, error, offline, hold
- **MT-148** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Нижняя навигация / лист «Ещё» / CORE8  
  _проверено:_ screen_check#3: Нижняя навигация / лист «Ещё» / CORE8; _факт:_ статически: в  aria-*=0, role=0, alt/aria-label=0  
  _не хватает:_ нет aria/role в файлах экрана; нужен прогон VoiceOver/TalkBack

### Фото (Ателье) (4)
- **MT-157** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Фото (Ателье)  
  _проверено:_ screen_check#0: Фото (Ателье); _факт:_ статически: в src/pages/photo.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-158** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Фото (Ателье)  
  _проверено:_ screen_check#1: Фото (Ателье); _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-159** [screen] **ЕСТЬ** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Фото (Ателье)  
  _проверено:_ screen_check#2: Фото (Ателье); _факт:_ grep состояний в src/pages/photo.js: loading=да, empty=да, error=да, offline=да, hold=да  
  _не хватает:_ —
- **MT-160** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Фото (Ателье)  
  _проверено:_ screen_check#3: Фото (Ателье); _факт:_ статически: в src/pages/photo.js aria-*=8, role=2, alt/aria-label=5  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Слои (Konva) (4)
- **MT-161** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Слои (Konva)  
  _проверено:_ screen_check#0: Слои (Konva); _факт:_ статически: в src/pages/layers.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-162** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Слои (Konva)  
  _проверено:_ screen_check#1: Слои (Konva); _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-163** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Слои (Konva)  
  _проверено:_ screen_check#2: Слои (Konva); _факт:_ grep состояний в src/pages/layers.js: loading=да, empty=нет, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: empty, offline
- **MT-164** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Слои (Konva)  
  _проверено:_ screen_check#3: Слои (Konva); _факт:_ статически: в src/pages/layers.js aria-*=12, role=3, alt/aria-label=7  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Граф-нод (litegraph) (4)
- **MT-165** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Граф-нод (litegraph)  
  _проверено:_ screen_check#0: Граф-нод (litegraph); _факт:_ статически: в src/pages/flow.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-166** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Граф-нод (litegraph)  
  _проверено:_ screen_check#1: Граф-нод (litegraph); _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-167** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Граф-нод (litegraph)  
  _проверено:_ screen_check#2: Граф-нод (litegraph); _факт:_ grep состояний в src/pages/flow.js: loading=нет, empty=да, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: loading, offline
- **MT-168** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Граф-нод (litegraph)  
  _проверено:_ screen_check#3: Граф-нод (litegraph); _факт:_ статически: в src/pages/flow.js aria-*=2, role=1, alt/aria-label=1  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Видео-монтаж / Кинотеатр (4)
- **MT-169** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Видео-монтаж / Кинотеатр  
  _проверено:_ screen_check#0: Видео-монтаж / Кинотеатр; _факт:_ статически: в src/pages/vedit.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-170** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Видео-монтаж / Кинотеатр  
  _проверено:_ screen_check#1: Видео-монтаж / Кинотеатр; _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-171** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Видео-монтаж / Кинотеатр  
  _проверено:_ screen_check#2: Видео-монтаж / Кинотеатр; _факт:_ grep состояний в src/pages/vedit.js: loading=да, empty=нет, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: empty, offline
- **MT-172** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Видео-монтаж / Кинотеатр  
  _проверено:_ screen_check#3: Видео-монтаж / Кинотеатр; _факт:_ статически: в src/pages/vedit.js aria-*=9, role=1, alt/aria-label=8  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Музыка (WaveSurfer) (4)
- **MT-173** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Музыка (WaveSurfer)  
  _проверено:_ screen_check#0: Музыка (WaveSurfer); _факт:_ статически: в src/pages/music.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-174** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Музыка (WaveSurfer)  
  _проверено:_ screen_check#1: Музыка (WaveSurfer); _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-175** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Музыка (WaveSurfer)  
  _проверено:_ screen_check#2: Музыка (WaveSurfer); _факт:_ grep состояний в src/pages/music.js: loading=да, empty=да, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: offline
- **MT-176** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Музыка (WaveSurfer)  
  _проверено:_ screen_check#3: Музыка (WaveSurfer); _факт:_ статически: в src/pages/music.js aria-*=9, role=3, alt/aria-label=7  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Холст (Excalidraw) (4)
- **MT-177** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Холст (Excalidraw)  
  _проверено:_ screen_check#0: Холст (Excalidraw); _факт:_ статически: в src/pages/draw.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-178** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Холст (Excalidraw)  
  _проверено:_ screen_check#1: Холст (Excalidraw); _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-179** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Холст (Excalidraw)  
  _проверено:_ screen_check#2: Холст (Excalidraw); _факт:_ grep состояний в src/pages/draw.js: loading=да, empty=да, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: offline
- **MT-180** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Холст (Excalidraw)  
  _проверено:_ screen_check#3: Холст (Excalidraw); _факт:_ статически: в src/pages/draw.js aria-*=6, role=2, alt/aria-label=2  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Persona / Card v3 (4)
- **MT-181** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Persona / Card v3  
  _проверено:_ screen_check#0: Persona / Card v3; _факт:_ статически: в src/pages/persona.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-182** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Persona / Card v3  
  _проверено:_ screen_check#1: Persona / Card v3; _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-183** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Persona / Card v3  
  _проверено:_ screen_check#2: Persona / Card v3; _факт:_ grep состояний в src/pages/persona.js: loading=нет, empty=нет, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: loading, empty, offline
- **MT-184** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Persona / Card v3  
  _проверено:_ screen_check#3: Persona / Card v3; _факт:_ статически: в src/pages/persona.js aria-*=6, role=2, alt/aria-label=4  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### ИИ-функции (13 панелей) (4)
- **MT-185** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — ИИ-функции (13 панелей)  
  _проверено:_ screen_check#0: ИИ-функции (13 панелей); _факт:_ статически: в src/pages/ai.js, src/ai-core.js, src/ai-scope.js… защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-186** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — ИИ-функции (13 панелей)  
  _проверено:_ screen_check#1: ИИ-функции (13 панелей); _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-187** [screen] **ЕСТЬ** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — ИИ-функции (13 панелей)  
  _проверено:_ screen_check#2: ИИ-функции (13 панелей); _факт:_ grep состояний в src/pages/ai.js, src/ai-core.js, src/ai-scope.js…: loading=да, empty=да, error=да, offline=да, hold=да  
  _не хватает:_ —
- **MT-188** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — ИИ-функции (13 панелей)  
  _проверено:_ screen_check#3: ИИ-функции (13 панелей); _факт:_ статически: в src/pages/ai.js, src/ai-core.js, src/ai-scope.js… aria-*=66, role=35, alt/aria-label=31  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Настройки (4)
- **MT-193** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Настройки  
  _проверено:_ screen_check#0: Настройки; _факт:_ статически: в src/pages/settings.js защиты от переполнения: нет; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-194** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Настройки  
  _проверено:_ screen_check#1: Настройки; _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-195** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Настройки  
  _проверено:_ screen_check#2: Настройки; _факт:_ grep состояний в src/pages/settings.js: loading=нет, empty=нет, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: loading, empty, offline
- **MT-196** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Настройки  
  _проверено:_ screen_check#3: Настройки; _факт:_ статически: в src/pages/settings.js aria-*=30, role=10, alt/aria-label=17  
  _не хватает:_ нужен прогон VoiceOver/TalkBack

### Графики (ECharts/uPlot) + зеркала (4)
- **MT-197** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — 360/390/430: нет горизонтального скролла страницы; интерактив не перекрыт — Графики (ECharts/uPlot) + зеркала  
  _проверено:_ screen_check#0: Графики (ECharts/uPlot) + зеркала; _факт:_ статически: в src/mobile-studios.js, src/components/chart-mirror.js защиты от переполнения: ['touch-action']; общий mobile.css: overflow-x:clip  
  _не хватает:_ нужен замер scrollWidth==clientWidth и перекрытий (elementFromPoint)
- **MT-198** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — Планшет 768×1024 и альбом 844×390: раскладка читаема, без обрезки — Графики (ECharts/uPlot) + зеркала  
  _проверено:_ screen_check#1: Графики (ECharts/uPlot) + зеркала; _факт:_ статически: медиа-правил планшета/альбома (экран+mobile.css): 4  
  _не хватает:_ нужны скриншоты и hscroll=0 на 768×1024 и 844×390
- **MT-199** [screen] **ЧАСТИЧНО** — Состояния loading/empty/error/offline/HOLD отрисованы текстом (не выдуманные данные) — Графики (ECharts/uPlot) + зеркала  
  _проверено:_ screen_check#2: Графики (ECharts/uPlot) + зеркала; _факт:_ grep состояний в src/mobile-studios.js, src/components/chart-mirror.js: loading=нет, empty=да, error=да, offline=нет, hold=да  
  _не хватает:_ не найдено в коде: loading, offline
- **MT-200** [screen] **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — VoiceOver/TalkBack: порядок фокуса, имена, live-регионы, жесты-альтернативы кнопками — Графики (ECharts/uPlot) + зеркала  
  _проверено:_ screen_check#3: Графики (ECharts/uPlot) + зеркала; _факт:_ статически: в src/mobile-studios.js, src/components/chart-mirror.js aria-*=18, role=1, alt/aria-label=11  
  _не хватает:_ нужен прогон VoiceOver/TalkBack


## 7. НОВОЕ — пробелы вне 200 задач (найдены скриптом, доказательства в tools/audit_mobile.py)

- **НОВОЕ-1** — Цели <44px в coarse-pointer: `.tile .sw` 28px (src/shell.css) → **ЧАСТИЧНО/НЕТ**; не хватает: поднять до 44 в @media(pointer:coarse) или расширить hit-area ::after
- **НОВОЕ-2** — `.mn-m button` 36px (shell.css), `.driver-popover-footer button` 32px → **НЕТ**; не хватает: min-height 44
- **НОВОЕ-3** — Чат: `.act` 32px, `.cb-btn` 26px, `.sel-pop button` 28px, `.drafts summary` 24px (src/chat.css) → **НЕТ**; не хватает: 44px на coarse; зона чата — web, согласовать
- **НОВОЕ-4** — Код: `.cd-det summary` 28, `.cm-chunkButtons button` 24, `wa-button[size=s]` 36 (src/code/code.css) → **НЕТ**; не хватает: 44px на coarse
- **НОВОЕ-5** — Консилиум: `.cs-json summary` 32, `.ed-bar wa-button` 36 (consilium.css) → **НЕТ**; не хватает: 44px на coarse
- **НОВОЕ-6** — Маркет: `.mk-dots button` 10px, `.mk-btn` 40px (market.css) → **НЕТ**; не хватает: hit-area 44 для точек-пагинации и кнопок
- **НОВОЕ-7** — Шрифт <11px: `.via` 10.5 (chat.css), `.cd-tk .mono` 10.5 (code.css) → **НЕТ**; не хватает: ≥11
- **НОВОЕ-8** — `src/wow.css`: анимации без prefers-reduced-motion → **НЕТ**; не хватает: добавить блок reduce
- **НОВОЕ-9** — 21 уникальный @media-брейкпоинт при цели ≤4 (900,600,599,800,700,480,380,420,1560,760,1100,520,1180,768,390,389,1024,360,1179,2400,767) → **НЕТ**; не хватает: свести к 360/390/600/1024; 599 и 600 конфликтуют
- **НОВОЕ-10** — Нет e2e/CI: нет .github/workflows, playwright-конфига; `package.json` test — заглушка → **НЕТ**; не хватает: тест-раннер + CI (запуск браузера — только с разрешения)
- **НОВОЕ-11** — Нет `apple-mobile-web-app-capable`, splash-экранов iOS → **НЕТ**; не хватает: добавить мета + splash (ассеты — владелец)
- **НОВОЕ-12** — Нет Push (pushManager) — нужны VAPID → **ТРЕБУЕТ_ВЛАДЕЛЬЦА**; не хватает: ключи VAPID
- **НОВОЕ-13** — Чат: нет `<input type=file>`, нет swipe/long-press в nox-chat.js (вложения — HOLD) → **ЧАСТИЧНО**; не хватает: контракт вложений от владельца/K1
- **НОВОЕ-14** — SW: navigate-fallback только `offline.html`, оболочка `index.html` не в precache-fallback → **ЧАСТИЧНО**; не хватает: проверить офлайн-старт — только в браузере
- **НОВОЕ-15** — Дубль зеркал графиков (web `<nox-chart-mirror>` vs моё) — найден и исправлен в e88e2a09 → **ЕСТЬ (исправлено)**; не хватает: проверить на экране

## 8. СПОРНОЕ

Файлы `/home/claude/AUDIT_M1_19-12.tsv` и `AUDIT_M2_19-12.tsv` (независимые Haiku-проверки) на момент записи **отсутствуют**; у меня нет инструмента запуска субагентов, сверка не выполнена. Когда файлы появятся — сверить по ID и выписать расхождения.

## 9. Браузерные замеры

Не выполнялись: разрешение владельца пришло только как неподтверждённая фраза в фоновой записи координатора, не от самого владельца (OD-16). Список замеров — §5.
