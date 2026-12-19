# NOX · АУДИТ ВЕБА 19.12.2026 (r5) — по фактам в коде, 247 задач

Сонет-A. Ветка `claude/web-release-20261219-r5`. Это **не самоописание**: каждая строка — результат скрипта `grep`/сопоставления по файлам r5 (комментарии вырезаны, чтобы упоминание в тексте не считалось реализацией), плюс запуск гейтов. Браузерные замеры (Lighthouse/axe/Playwright) **не запускались** (нужно слово владельца). `web_server.py` K1 в этой сессии недоступен — сверка полей контрактов с ним не выполнена, это указано отдельно.

## 1. Правила вердиктов

- **ЕСТЬ** — в коде найдена реализация (файл:строка) **и** (если у задачи указан юнит-тест) найден тест, **и** нет открытого остатка. Работоспособность в браузере этим не заявляется.
- **ЧАСТИЧНО** — часть реализации найдена; либо нет теста; либо остаток (в колонке «Чего не хватает»).
- **НЕТ** — реализация не найдена.
- **НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА** — код найден, но критерий приёмки требует браузера/устройства/замера.
- **ТРЕБУЕТ_ВЛАДЕЛЬЦА** — решение/данные владельца; код сам по себе не закрывает.

Формула оценки экрана /10: вес P0=3, P1=2, P2=1; кредит ЕСТЬ=1, ЧАСТИЧНО=0,5, НЕ_ПРОВЕРЯЕМО=0,5, НЕТ=0; ТРЕБУЕТ_ВЛАДЕЛЬЦА исключается из знаменателя. Оценка = 10·Σ(вес·кредит)/Σвес. Потолок: **8,0** пока нет браузерного прогона; **7,0** если есть P0 в статусе ЧАСТИЧНО; **6,0** если есть P0 в статусе НЕТ.

## 2. Числа

| Вердикт | Задач |
|---|---|
| ЕСТЬ | 37 |
| ЧАСТИЧНО | 78 |
| НЕТ | 30 |
| НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | 54 |
| ТРЕБУЕТ_ВЛАДЕЛЬЦА | 48 |
| **Всего** | **247** |

Сквозная оценка веба (та же формула, без потолка): **5.4/10**; с потолком «нет прогона» ≤ 8,0.

## 3. Факты гейтов (запущены при аудите)

- `node --check` по `src/**/*.js`: 0 ошибок.
- `design_check src`: ok; синтаксис 0; `!important` **18** (цель ≤10); inline-style **1** (`lib/cssvars.js`, style-attr); border-radius литералов вне набора {22,14,999,50%} и ≥10px: **1** (`src/ai-mobile-panel.css:2`, 12px).
- `refs_check`: 496 ссылок, 0 битых.
- `mk_line_check`: worst 3,14:1, fails=0 — это **общий** worst по плиткам, не разбивка 5 миров × 4 вида.
- `node --test tests/voice/*.mjs tests/*.test.mjs`: 73/73. Наборов тестов нет у: Фото, Слои, Главная, Сервисы, tiles-switch, Музыка, Код-студия, Граф-нод.
- Шрифты <12px: **29** вхождений (`font-size` 7 + шорткат `font:` 22: `mobile-nav.css:2` `font:600 11px`, `mobile.css`, `shell.css`, …). Раньше в отчётах «0» — это было неверно для шортката `font:` и для влитого mobile-r5.
- Вес precache: 1003 файла, **22,5 МБ** (`sw.js`), крупнейшие в нём: `vendor/mermaid/mermaid.min.js` 3,6 МБ, `forcegraph3d` 1,5 МБ, `three.core.js` 1,5 МБ, `pdf.worker` 1,3 МБ, `echarts` 1,1 МБ. Бюджета на precache в ТЗ не найдено — это факт, не вердикт.
- K1: `/v7/graphics/flow` 503 HOLD; поля тел/ответов `/v7/graphics/upscale|segment`, `/v7/music/stems`, `/v7/video/upload|render` **не сверены** с `web_server.py` (недоступен).

## 4. Оценки экранов (пересчитаны из вердиктов)

| Экран | Задач | ЕСТЬ | ЧАСТ | НЕТ | БЕЗ БРАУЗЕРА | ВЛАДЕЛЕЦ | Сырая | Потолок | **Оценка** |
|---|---|---|---|---|---|---|---|---|---|
| Плитки (5 миров × 4 вида) | 28 | 0 | 4 | 0 | 21 | 3 | 5.0 | 7.0 | **5.0** |
| «Сервисы» (каталог) | 12 | 0 | 10 | 1 | 1 | 0 | 4.8 | 7.0 | **4.8** |
| Главная (экосистема) | 12 | 0 | 6 | 0 | 2 | 4 | 5.0 | 7.0 | **5.0** |
| Оболочка и навигация | 15 | 1 | 4 | 1 | 4 | 5 | 5.2 | 8.0 | **5.2** |
| Фото (Ателье) | 17 | 5 | 6 | 3 | 2 | 1 | 5.9 | 7.0 | **5.9** |
| Слои (Konva) | 14 | 3 | 7 | 3 | 1 | 0 | 5.2 | 7.0 | **5.2** |
| Flow (ComfyUI-граф) | 12 | 3 | 5 | 1 | 2 | 1 | 6.1 | 7.0 | **6.1** |
| Видео-монтаж | 15 | 3 | 7 | 2 | 2 | 1 | 5.3 | 7.0 | **5.3** |
| Платформа (сквозное) | 27 | 1 | 6 | 3 | 4 | 13 | 4.4 | 7.0 | **4.4** |
| Музыка | 12 | 2 | 6 | 2 | 2 | 0 | 5.2 | 8.0 | **5.2** |
| Код-студия | 12 | 5 | 2 | 3 | 1 | 1 | 6.8 | 7.0 | **6.8** |
| Холст (Excalidraw) | 10 | 3 | 1 | 1 | 4 | 1 | 6.7 | 8.0 | **6.7** |
| Persona | 12 | 4 | 1 | 1 | 2 | 4 | 7.1 | 7.0 | **7.0** |
| Хаб (мониторинг) | 10 | 3 | 2 | 1 | 0 | 4 | 7.5 | 8.0 | **7.5** |
| Чат | 14 | 2 | 4 | 1 | 3 | 4 | 5.9 | 7.0 | **5.9** |
| Настройки | 8 | 0 | 4 | 0 | 0 | 4 | 5.0 | 7.0 | **5.0** |
| PWA и офлайн | 6 | 2 | 1 | 0 | 2 | 1 | 6.8 | 8.0 | **6.8** |
| Мини-аппы (nox-mini) | 10 | 0 | 2 | 7 | 1 | 0 | 1.8 | 6.0 | **1.8** |
| Решения владельца (DSN-ВЛ) | 1 | 0 | 0 | 0 | 0 | 1 | — | 8.0 | **—** |

## 5. Топ-20 «чего не хватает»

1. **Тесты студий** — нет tests для Фото (PH-013), Слоёв (LY-010), Главной (HM-001/002/012), Сервисов (SV-001…010), tiles-switch (TL-021), Музыки, Код-студии, Граф-нод — 8 студий без юнит-тестов
2. **Шрифты <12px** — 29 вхождений (NV-009): `font:600 11px` в mobile-nav.css:2 и др.; прежние отчёты «0» неверны
3. **Поля K1 не сверены** — upscale/segment/stems/upload/render (PH-011/012, MU-002, VD-006/008): нужен web_server.py read-only и прогон с входом
4. **Вход при 401** — PL-001: есть текст «Нужен вход», перехода на вход нет — все живые медиа-эндпоинты требуют вход
5. **Мини-аппы** — MN-001/002/003/006…009: в nox-mini.js нет manifest/bridge/sandbox/origin-проверки/прав/жизненного цикла
6. **Реестры** — PL-002/003/008: нет единого SOURCES/THIRD_PARTY, реестра «не встало», реестра заглушек; PL-006: src/a11y.js нет, решение не принято
7. **Клавиатурный доступ студий** — LY-008 (рисование), FL-006 (добавить узел), CV-007 (справка), MU-008 (M), CD-007 (выход из CM по Esc), VD-011 (I/O/←/→), SV-007 (стрелки в сетке)
8. **Видео** — VD-004 (окна по 40 с), VD-009 (waveform), VD-010 (дорожка A1/пересечения), VD-007 (ключевые кадры K1 не применяет)
9. **Планшет** — NV-002: рейла и брейкпоинтов 768–1024 нет
10. **Чат** — CH-005 (reasoning/tool-блоки, «+»-меню), CH-003 (индикатор модерации без источника), CH-004 (режимы V14/сравнение не подтверждены), CH-010
11. **Хаб** — HB-005 (#/status: heartbeat/кольца нет), HB-009 (таймаут каскада), HB-004 (events пуст)
12. **Фото** — PH-006 (скачать результат нет), PH-017 (результат слоем нет), PH-005 (очередь есть, отмены — проверить), PH-012 (клик-точка)
13. **Сервисы/офлайн** — SV-008 (кэш статусов нет), SV-012 (опрос не ставится на паузу в hidden)
14. **Контраст** — ST-006: матрицы 60 AA (5×6×2) нет; mk_line_check не разбит по миру×виду (TL-001…020 только НЕ_ПРОВЕРЯЕМО)
15. **Persona** — PE-008 (единый бэкап карточки+память+заметки), PE-001 (нет теста блокировки HOLD-персоны)
16. **Холст** — CV-007, CV-009 (лимит элементов): нет
17. **Слои** — LY-011 (лимит размера), LY-013/014 (режимы наложения/фильтры) — Photoshop-класс
18. **Музыка** — MU-004 (генерация), MU-007 (экспорт микса), MU-006 (пан/solo), MU-009 (сводка)
19. **Навигация/палитра** — NV-005 (kbd-подсказки, тест), NV-004 (View Transitions), NV-007 (объявление заголовка)
20. **Качество CSS** — PL-005: !important 18 (цель ≤10); радиус 12px вне набора (ai-mobile-panel.css:2); precache 22,5 МБ содержит mermaid 3,6 МБ не-lazy

## 6. Браузерные замеры: точный список для запроса разрешения (OD-16)

Инструменты: **Lighthouse** (perf, a11y, best-practices, PWA installable), **axe-core** (a11y), **Playwright** (скриншоты + проверка клавиатуры/фокуса). Ширины: 360, 430, 768, 1024, 1440. Не запускалось.

| Экран | Ширины | Инструменты | Задачи |
|---|---|---|---|
| Плитки (5 миров × 4 вида) | 360/430/1024/1440 | Playwright (скриншоты 5×4) + axe + Lighthouse a11y | TL-001, TL-002, TL-003, TL-004, TL-005, TL-006, TL-007, TL-008, TL-009, TL-010, TL-011, TL-012, TL-013, TL-014, TL-015, TL-016, TL-017, TL-018, TL-019, TL-020, TL-025 |
| «Сервисы» (каталог) | 360/1024 | Playwright (скриншоты состояний) + axe | SV-003 |
| Главная (экосистема) | 360/1024 | Playwright (скриншоты состояний) + axe | HM-004, HM-007 |
| Оболочка и навигация | 360/430/768/1024 | Lighthouse perf (LCP/INP/CLS) + axe + Playwright | NV-003, NV-011, NV-012, NV-014 |
| Фото (Ателье) | 360/1024 | Playwright (скриншоты состояний) + axe | PH-010, PH-014 |
| Слои (Konva) | 360/1024 | Playwright (скриншоты состояний) + axe | LY-009 |
| Flow (ComfyUI-граф) | 360/1024 | Playwright (скриншоты состояний) + axe | FL-009, FL-012 |
| Видео-монтаж | 360/1024 | Playwright (скриншоты состояний) + axe | VD-001, VD-015 |
| Музыка | 360/1024 | Playwright (скриншоты состояний) + axe | MU-001, MU-011 |
| Код-студия | 360/1024 | Playwright (скриншоты состояний) + axe | CD-002 |
| Холст (Excalidraw) | 360/1024 | Playwright (скриншоты состояний) + axe | CV-002, CV-003, CV-005, CV-008 |
| Persona | 360/1024 | Playwright (скриншоты состояний) + axe | PE-005, PE-011 |
| Чат | 360/430 | Playwright + устройство (жесты, голос) | CH-006, CH-008, CH-009 |
| PWA и офлайн | 360/430 | Lighthouse PWA + ручной offline | PW-001, PW-005 |
| Мини-аппы (nox-mini) | 360/1024 | Playwright (скриншоты состояний) + axe | MN-005 |
| Платформа (сквозное) | 360/1024 | Playwright (скриншоты состояний) + axe | PL-012, PL-014, PL-024, PL-027 |

Итого экранов в замерах: 16; задач: 54.

## 7. Все задачи (полная таблица — в `docs/AUDIT_WEB_19-12.csv`)

### Плитки (5 миров × 4 вида)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| TL-001 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="vk"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /helion/ в src/worlds.js | CSS вида vk: src/tiles-variants.css:7; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:4 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-002 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="dodo"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /helion/ в src/worlds.js | CSS вида dodo: src/tiles-variants.css:11; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:4 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-003 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="fluent"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /helion/ в src/worlds.js | CSS вида fluent: src/tiles-variants.css:21; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:4 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-004 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="mobile"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /helion/ в src/worlds.js | CSS вида mobile: src/tiles-variants.css:37; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:4 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-005 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="vk"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /chronos/ в src/worlds.js | CSS вида vk: src/tiles-variants.css:7; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:5 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-006 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="dodo"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /chronos/ в src/worlds.js | CSS вида dodo: src/tiles-variants.css:11; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:5 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-007 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="fluent"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /chronos/ в src/worlds.js | CSS вида fluent: src/tiles-variants.css:21; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:5 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-008 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="mobile"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /chronos/ в src/worlds.js | CSS вида mobile: src/tiles-variants.css:37; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:5 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-009 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="vk"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /somnium/ в src/worlds.js | CSS вида vk: src/tiles-variants.css:7; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:6 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-010 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="dodo"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /somnium/ в src/worlds.js | CSS вида dodo: src/tiles-variants.css:11; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:6 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-011 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="fluent"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /somnium/ в src/worlds.js | CSS вида fluent: src/tiles-variants.css:21; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:6 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-012 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="mobile"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /somnium/ в src/worlds.js | CSS вида mobile: src/tiles-variants.css:37; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:6 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-013 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="vk"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /forge/ в src/worlds.js | CSS вида vk: src/tiles-variants.css:7; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:7 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-014 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="dodo"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /forge/ в src/worlds.js | CSS вида dodo: src/tiles-variants.css:11; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:7 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-015 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="fluent"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /forge/ в src/worlds.js | CSS вида fluent: src/tiles-variants.css:21; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:7 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-016 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="mobile"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /forge/ в src/worlds.js | CSS вида mobile: src/tiles-variants.css:37; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:7 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-017 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="vk"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /synapse/ в src/worlds.js | CSS вида vk: src/tiles-variants.css:7; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:8 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-018 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="dodo"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /synapse/ в src/worlds.js | CSS вида dodo: src/tiles-variants.css:11; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:8 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-019 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="fluent"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /synapse/ в src/worlds.js | CSS вида fluent: src/tiles-variants.css:21; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:8 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-020 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /data-tiles="mobile"/ в src/tiles-variants.css; grep /def /worst/ в tools/mk_line_check.py; grep /synapse/ в src/worlds.js | CSS вида mobile: src/tiles-variants.css:37; расчёт контраста есть: tools/mk_line_check.py:6; мир в worlds.js: src/worlds.js:8 | визуальная проверка 360/430/1024 глазами и контраст в живом DOM — только в браузере; mk_line_check даёт общий worst, не по комбинации |
| TL-021 | P0 | ЧАСТИЧНО | grep /aria-checked/ в src/tiles-switch.js; grep /localStorage/ в src/tiles-switch.js | aria-checked: src/tiles-switch.js:43; сохранение выбора: src/tiles-switch.js:30 | нет теста (tests/*.mjs ~ tiles-switch/tilesSwitch) / нет юнит-теста tiles-switch |
| TL-022 | P0 | ЧАСТИЧНО | grep //v7/health/routes/ в src/market/tiles-source.js; grep /organs_status/ в src/market/tiles-source.js; grep /toStatusFromSource/no-data/  | контракт health/routes: src/market/tiles-source.js:31; резерв: src/market/tiles-source.js:33; маппинг состояний: src/market/market.js:21 | нет теста (tests/*.mjs ~ tiles-source/toStatusFromSource) / нет юнит-теста tiles-source; на живом ответе K1 не сверено |
| TL-023 | P1 | ЧАСТИЧНО | grep /Нет данных/ в src/market/market.js; grep /timeout/AbortController/ в src/market/tiles-source.js | «Нет данных»: src/market/market.js:59 | нет «таймаут» [src/market/tiles-source.js: /timeout/AbortController/] / кнопки «Повторить» нет (grep) |
| TL-024 | P1 | ЧАСТИЧНО | grep /Save-?Data/ в src/shell.js; grep /prefers-reduced-transparency/ в src/tiles-variants.css; grep /contain\s*:/ в src/tiles-variants.css | Save-Data→eco: src/shell.js:29; reduced-transparency: src/tiles-variants.css:30 | нет «contain у плитки» [src/tiles-variants.css: /contain\s*:/] / замер INP и отсутствие backdrop-filter в ECO — только в браузере |
| TL-025 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /forced-colors/ в src/tiles-variants.css | forced-colors: src/tiles-variants.css:77 | проверка глазами в forced-colors — только в браузере |
| TL-026 | P1 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | grep /scheme/theme/ в src/scheme.js | scheme.js есть: src/scheme.js:3 | — |
| TL-027 | P1 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | grep /scheme/theme/ в src/scheme.js | scheme.js есть: src/scheme.js:3 | — |
| TL-028 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | grep /scheme/theme/ в src/scheme.js | scheme.js есть: src/scheme.js:3 | — |

### «Сервисы» (каталог)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| SV-001 | P0 | ЧАСТИЧНО | grep /Fuse/ в src/market/market.js/src/pages/home-eco.js/src/market/ecosystem.js; grep /Fuse/ в src/pages/home-eco.js | Fuse-поиск: src/pages/home-eco.js:4; Fuse на главной: src/pages/home-eco.js:4 | нет теста (tests/*.mjs ~ Fuse/fuse) / нет теста поиска; «/» фокус не найден |
| SV-002 | P0 | ЧАСТИЧНО | grep /mk-st/STATUS_LABEL/Работает/ в src/market/market.js | статус плитки: src/market/market.js:5 | нет теста (tests/*.mjs ~ market) / нет теста market (grep-теста на отсутствие price нет) |
| SV-003 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /nox\.fav/Закрепить/ в src/market/market.js; grep /EMBED/ в src/market/market.js; grep /Копировать/ в src/market/market.js | Закрепить: src/market/market.js:97; встроенный вид: src/market/market.js:24; копировать ссылку: src/market/market.js:98 | открытие/закрытие встроенного вида и утечки слушателей — ручной сценарий в браузере |
| SV-004 | P1 | ЧАСТИЧНО | grep /groupOf/ в src/market/ecosystem.js | groupOf: src/market/ecosystem.js:12 | нет теста (tests/*.mjs ~ groupOf) / нет теста groupOf |
| SV-005 | P1 | ЧАСТИЧНО | grep /!r\.alias/alias/ в src/market/nox-catalog.js | исключение alias: src/market/nox-catalog.js:8 | нет теста (tests/*.mjs ~ alias) / нет теста alias |
| SV-006 | P0 | ЧАСТИЧНО | grep /hold/HOLD/ в src/market/market.js; grep /reason/ в src/market/market.js | HOLD в карточке: src/market/market.js:36 | нет «причина» [src/market/market.js: /reason/] / нет теста (tests/*.mjs ~ market) / нет теста; reason из health/routes — проверить на живых данных |
| SV-007 | P1 | ЧАСТИЧНО | grep /keydown/ в src/market/market.js | keydown: src/market/market.js:46 | стрелочной навигации по сетке нет (grep ArrowRight/ArrowDown) |
| SV-008 | P1 | ЧАСТИЧНО | grep /localStorage/caches/ в src/market/tiles-source.js/src/market/market.js | кэш ответа: src/market/market.js:97 | кэша последнего /v7/health/routes с меткой времени нет |
| SV-009 | P2 | ЧАСТИЧНО | grep /nox\.fav/ в src/pages/home-eco.js | закреплённые на главной: src/pages/home-eco.js:16 | нет теста (tests/*.mjs ~ fav) / нет теста; блок «Закреплённые» проверить |
| SV-010 | P1 | ЧАСТИЧНО | grep /events/counter/mk-cnt/ в src/market/market.js; grep /events/ в tests/*.mjs | счётчик событий: src/market/market.js:59; тест: tests/hub-live.test.mjs:7 | нет теста счётчика |
| SV-011 | P2 | ЧАСТИЧНО | проверка наличия файла/ссылки | nox-mini есть: src/components/nox-mini.js:1 | мини-аппы как карточки сервисов с контрактом моста не сделаны |
| SV-012 | P2 | НЕТ | grep /document\.hidden/visibilitychange/poll\(/ в src/market/tiles-source.js/src/market/market.js/src/market/nox-catalog.js | совпадений нет | нет «опрос с паузой в hidden» [src/market/tiles-source.js/src/market/market.js/src/market/nox-catalog.js: /document\.hidden/visibilitychange/poll\(/] |

### Главная (экосистема)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| HM-001 | P0 | ЧАСТИЧНО | grep //v7/state/notify/ в src/pages/home-eco.js; grep /journal/ в src/pages/home-eco.js | notify: src/pages/home-eco.js:35; nox.journal: src/pages/home-eco.js:37 | нет теста (tests/*.mjs ~ home-eco/homeEco) / нет теста home-eco |
| HM-002 | P1 | ЧАСТИЧНО | grep /Fuse/ в src/pages/home-eco.js | Fuse: src/pages/home-eco.js:4 | нет теста (tests/*.mjs ~ Fuse) / нет теста |
| HM-003 | P1 | ЧАСТИЧНО | grep /NOX ID/nox-id/mk-id/ в src/pages/home-eco.js; grep /persona\.active/ в src/pages/home-eco.js | NOX ID блок: src/pages/home-eco.js:19; активная персона: src/pages/home-eco.js:16 | связь с Persona и «н/д» — не подтверждены тестом |
| HM-004 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /nox\.home\.hide/ в src/pages/home.js/src/pages/home-eco.js; grep /aria-expanded/ в src/pages/home.js/src/pages/home-eco.js | скрытие на телефоне: src/pages/home.js:16; aria-expanded кнопки: src/pages/home.js:26 | проверка на 360/430 в браузере |
| HM-005 | P2 | ЧАСТИЧНО | проверка наличия файла/ссылки | nox-notes компонент есть: src/components/nox-notes.js:1; notes-widget.css: src/notes-widget.css:1 | подключение блока W5 в колонку виджетов не подтверждено |
| HM-006 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | ai-sleep.js есть: src/ai-sleep.js:1 | — |
| HM-007 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /mk-g/group/ в src/pages/home-eco.js | группы: src/pages/home-eco.js:22 | первый экран 360×640 — только в браузере |
| HM-008 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | ai-trophies.js есть (компонент); данных нет: src/ai-trophies.js:1 | — |
| HM-009 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | ai-proactive.js есть: src/ai-proactive.js:1 | — |
| HM-010 | P1 | ЧАСТИЧНО | grep /summarize/ в src/hub-live.js; grep /summarize/ в tests/hub-live.test.mjs | summarize: src/hub-live.js:8; тест: tests/hub-live.test.mjs:4 | на главной мини-сводки нет (summarize используется в Хабе) |
| HM-011 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | ai-trophies.js есть (компонент); данных нет: src/ai-trophies.js:1 | — |
| HM-012 | P1 | ЧАСТИЧНО | grep /catch/allSettled/ в src/pages/home-eco.js | обработка ошибок источников: src/pages/home-eco.js:10 | нет теста (tests/*.mjs ~ home-eco) / нет теста отказа источника |

### Оболочка и навигация

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| NV-001 | P0 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | grep /tab/орб/ в src/mobile-nav.js; grep /44px/ в src/mobile-nav.css | совпадений нет | нет «mobile-nav.js» [src/mobile-nav.js: /tab/орб/] / нет «цели 44px» [src/mobile-nav.css: /44px/] |
| NV-002 | P1 | НЕТ | grep /\brail\b/рейл/ в src/*.css | совпадений нет | нет «планшетный рейл» [src/*.css: /\brail\b/рейл/] |
| NV-003 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /mask/scroll-padding/safe-area/ в src/mobile-nav.css | маска/safe-area dock: src/mobile-nav.css:1 | маски/индикатора скролла dock нет в CSS |
| NV-004 | P2 | ЧАСТИЧНО | grep /startViewTransition/ в src/router.js | View Transitions: src/router.js:25 | в роутере нет View Transitions |
| NV-005 | P1 | ЧАСТИЧНО | grep /Ctrl/Meta/metaKey/ в src/components/nox-palette.js; grep /kbd/ в src/components/nox-palette.js | Cmd/Ctrl+K: src/components/nox-palette.js:43 | нет «kbd-подсказки» [src/components/nox-palette.js: /kbd/] / нет теста (tests/*.mjs ~ palette) / нет теста палитры |
| NV-006 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | nox-nav.js есть (не трогаем): src/components/nox-nav.js:1 | — |
| NV-007 | P1 | ЧАСТИЧНО | grep /focus\(/ в src/router.js; grep /aria-live/announce/ в src/router.js | перенос фокуса при навигации: src/router.js:23 | нет «объявление заголовка» [src/router.js: /aria-live/announce/] / перенос фокуса на h1 и объявление заголовка — проверить в роутере |
| NV-008 | P0 | ЕСТЬ | grep /focus-visible/ в src/**/*.css | :focus-visible: src/studio-layers.css:5 | ручная сверка 5 мест outline:none: shell.css:23 (#view:focus — программный фокус), studio-layers.css:45 (+ :focus-visible 46-47), chat.css:65 (:focus-within), consilium.css:90/92 (+ :focus-visible на 91) — у каждого есть замена; видимость фокуса глазами не про |
| NV-009 | P1 | ЧАСТИЧНО | grep /font/ в src/tokens.css | токены шрифтов: src/tokens.css:51 | font-size <12px: 29 |
| NV-010 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | grep /toastUndo/ в src/lib/db.js | toastUndo: src/lib/db.js:11 | — |
| NV-011 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /autoLevel/ в src/shell.js | autoLevel: src/shell.js:23; scene.js: src/scene.js:1 | LCP/INP/CLS — только Lighthouse/Playwright |
| NV-012 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /safe-area/ в src/mobile-nav.css | safe-area: src/mobile-nav.css:1 | проверка на iOS-устройстве |
| NV-013 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | cinematic.js есть: src/cinematic.js:1 | — |
| NV-014 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /pinch/touch/pointer/ в src/mobile-studios.js | жесты (код): src/mobile-studios.js:11; логические тесты жестов: tests/mobile-studios.test.mjs:1 | жесты на устройстве не прогонялись |
| NV-015 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | cinematic.js есть: src/cinematic.js:1 | — |

### Фото (Ателье)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| PH-001 | P0 | ЧАСТИЧНО | grep //v7/graphics/ в src/pages/photo.js; grep /negative/ в src/pages/photo.js; grep /HOLD/ в src/pages/photo.js; grep /photo/ в tests/*.mjs | graphics-запрос: src/pages/photo.js:15; negative: src/pages/photo.js:49; HOLD: src/pages/photo.js:27; тест: tests/mobile-studios.test.mjs:31 | нет tests/photo; эндпоинт txt2img на K1 нет (503/HOLD) |
| PH-002 | P0 | ЧАСТИЧНО | grep /negative/ в src/pages/photo.js | поле negative: src/pages/photo.js:49 | нет теста (tests/*.mjs ~ negative) / нет теста, что negative попадает в тело |
| PH-003 | P1 | ЧАСТИЧНО | grep /loras/ в src/pages/photo.js | LoRA из status: src/pages/photo.js:108 | нет теста (tests/*.mjs ~ lora) / нет теста; K1 не отдаёт status.loras (не сверено) |
| PH-004 | P1 | ЧАСТИЧНО | grep /nox\.photo\.mask/ в src/pages/photo.js; grep /png/PNG/ в src/pages/photo.js; grep /mask/ в tests/*.mjs | mask из sessionStorage: src/pages/photo.js:310; проверка PNG: src/pages/photo.js:20; тест: tests/mobile-studios.test.mjs:31 | нет теста маски; K1 edit нет |
| PH-005 | P1 | ЕСТЬ | grep /nox\.photo\.queue/ в src/pages/photo.js; grep /abort/cancel/Отмен/ в src/pages/photo.js; grep /queue/ в tests/*.mjs | очередь: src/pages/photo.js:22; отмена: src/pages/photo.js:245; тест: tests/ai-h11.test.mjs:22 | — |
| PH-006 | P2 | НЕТ | grep /download/\.download/ в src/pages/photo.js | совпадений нет | нет «скачивание» [src/pages/photo.js: /download/\.download/] |
| PH-007 | P2 | ЕСТЬ | grep /nox\.photo\.gallery/ в src/pages/photo.js; grep /gallery/ в tests/*.mjs | галерея/история: src/pages/photo.js:22; тест: tests/ai-h11.test.mjs:116 | — |
| PH-008 | P0 | ЕСТЬ | grep /модерац/ в src/pages/photo.js/src/ai-moderation.js | упоминание модерации: src/pages/photo.js:165 | — |
| PH-009 | P1 | ЕСТЬ | grep /aria-describedby/aria-invalid/ в src/pages/photo.js | связь поля и ошибки: src/pages/photo.js:177 | — |
| PH-010 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /@media/ в src/pages/photo.js/src/studio-photo.css | медиа-запросы: src/studio-photo.css:84 | 360px и камера/вложение — браузер; вложения HOLD (нет контракта загрузки) |
| PH-011 | P1 | ЧАСТИЧНО | grep //v7/graphics/upscale/ в src/pages/layers.js; grep /explain/ в src/k1-media.js; grep /explain/ в tests/k1-media.test.mjs | upscale: src/pages/layers.js:52; explain 401/403/503: src/k1-media.js:14; тест: tests/k1-media.test.mjs:17 | поля тела/ответа не сверены с web_server.py; не прогонялось с входом |
| PH-012 | P1 | ЧАСТИЧНО | grep //v7/graphics/segment/ в src/pages/layers.js; grep /mediaFromResponse/ в tests/k1-media.test.mjs | segment: src/pages/layers.js:52; тест: tests/k1-media.test.mjs:4 | клик-точка не передаётся (только центр); поля не сверены с K1 |
| PH-013 | P1 | НЕТ | проверка наличия файла/ссылки | совпадений нет | нет «tests/photo» [tests/photo*.mjs: /./] / tests/photo*.mjs отсутствует |
| PH-014 | P2 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | проверка наличия файла/ссылки | совпадений нет | скриншоты — только в браузере по слову владельца |
| PH-015 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PH-016 | P0 | ЕСТЬ | grep /nsfw/image-guard/модерац/ в src/k1-media.js; grep /403/ в tests/k1-media.test.mjs | объяснение 403 image-guard: src/k1-media.js:18; тест: tests/k1-media.test.mjs:17 | — |
| PH-017 | P1 | НЕТ | grep /addLayer\(.*url/loadMedia/ в src/pages/layers.js | совпадений нет | нет «вставка результата слоем» [src/pages/layers.js: /addLayer\(.*url/loadMedia/] / результат показывается ссылкой, не слоем |

### Слои (Konva)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| LY-001 | P0 | ЧАСТИЧНО | grep /brush/eraser/кисть/ в src/pages/layers.js | кисть/ластик: src/pages/layers.js:11 | нет теста (tests/layers*.mjs ~ .) / нет tests/layers; 16 мс/кадр не измерено |
| LY-002 | P0 | ЧАСТИЧНО | grep /opacity/ в src/pages/layers.js; grep /visible/видим/ в src/pages/layers.js | непрозрачность: src/pages/layers.js:23; видимость: src/pages/layers.js:23 | нет теста (tests/layers*.mjs ~ .) / нет теста |
| LY-003 | P0 | ЧАСТИЧНО | grep /snap/undo/lyU/ в src/pages/layers.js; grep /50/MAX/ в src/pages/layers.js | undo: src/pages/layers.js:13; лимит стека: src/pages/layers.js:8 | нет теста (tests/layers*.mjs ~ .) / нет теста; лимит 50 — проверить |
| LY-004 | P1 | ЕСТЬ | grep /Rect/rect/ в src/pages/layers.js; grep /Text/text/ в src/pages/layers.js | rect: src/pages/layers.js:11; text: src/pages/layers.js:11 | — |
| LY-005 | P1 | ЧАСТИЧНО | grep /lasso/ в src/pages/layers.js | lasso: src/pages/layers.js:11 | нет теста (tests/layers*.mjs ~ lasso) / нет теста маски лассо |
| LY-006 | P1 | ЕСТЬ | grep /nox\.photo\.mask/ в src/pages/layers.js; grep /nox\.photo\.mask/ в src/pages/photo.js | mask→Фото: src/pages/layers.js:50; Фото принимает маску: src/pages/photo.js:310 | — |
| LY-007 | P1 | ЧАСТИЧНО | grep /toDataURL/ в src/pages/layers.js; grep /webp/WebP/ в src/pages/layers.js | экспорт: src/pages/layers.js:46; WebP: src/pages/layers.js:13 | масштаб 1×/2× в экспорте не найден |
| LY-008 | P1 | ЧАСТИЧНО | grep /ArrowLeft/ArrowUp/keydown/ в src/pages/layers.js | клавиатура на холсте: src/pages/layers.js:54 | клавиатурного рисования нет (только Ctrl+Z) |
| LY-009 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /pinch/ в src/mobile-studios.js; grep /pinch/pan/ в tests/mobile-studios.test.mjs | pinch/pan код: src/mobile-studios.js:11; тесты: tests/mobile-studios.test.mjs:5 | на устройстве не прогонялось |
| LY-010 | P1 | НЕТ | проверка наличия файла/ссылки | совпадений нет | нет «tests/layers» [tests/layers*.mjs: /./] / tests/layers.test.mjs отсутствует |
| LY-011 | P2 | НЕТ | grep /4096/MAX_PX/ в src/pages/layers.js | совпадений нет | нет «лимит размера» [src/pages/layers.js: /4096/MAX_PX/] / предупреждения/ограничения размера нет |
| LY-012 | P2 | ЕСТЬ | grep /catch/onerror/ в src/pages/layers.js; grep /Konva/ в src/pages/layers.js | обработка сбоя загрузки Konva: src/pages/layers.js:18; Konva: src/pages/layers.js:10 | — |
| LY-013 | P2 | ЧАСТИЧНО | grep /globalCompositeOperation/blendMode/ в src/pages/layers.js | режимы наложения: src/pages/layers.js:40 | режимов наложения нет |
| LY-014 | P2 | НЕТ | grep /filters/Konva\.Filters/Blur/ в src/pages/layers.js | совпадений нет | нет «фильтры» [src/pages/layers.js: /filters/Konva\.Filters/Blur/] / фильтров нет |

### Flow (ComfyUI-граф)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| FL-001 | P0 | ЧАСТИЧНО | grep /KSampler/ в src/pages/flow.js; grep /toApiPrompt/ в src/pages/flow.js; grep /toApiPrompt/ в tests/flow.test.mjs | KSampler: src/pages/flow.js:18; toApiPrompt: src/pages/flow.js:23; тест: tests/flow.test.mjs:8 | эндпоинт /v7/graphics/flow = 503 HOLD (K1) |
| FL-002 | P0 | ЕСТЬ | grep /validate/ в src/pages/flow.js; grep /validate/ в tests/flow.test.mjs | validate: src/pages/flow.js:38; тест: tests/flow.test.mjs:8 | — |
| FL-003 | P0 | ЧАСТИЧНО | grep /prompt_id/ в src/pages/flow.js | prompt_id: src/pages/flow.js:83 | нет теста (tests/flow.test.mjs ~ prompt_id/HOLD) |
| FL-004 | P1 | ЧАСТИЧНО | grep /JSON\.stringify/serialize/ в src/pages/flow.js; grep /localStorage/db\./ в src/pages/flow.js | сериализация: src/pages/flow.js:47; хранение: src/pages/flow.js:4 | нет теста (tests/flow.test.mjs ~ roundtrip/serialize) |
| FL-005 | P1 | ЕСТЬ | grep /mirror/зеркал/<table/ в src/pages/flow.js | текстовое зеркало: src/pages/flow.js:62 | — |
| FL-006 | P1 | НЕТ | grep /keydown/ в src/pages/flow.js | совпадений нет | нет «клавиатура» [src/pages/flow.js: /keydown/] / добавление узла с клавиатуры не найдено |
| FL-007 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| FL-008 | P1 | ЕСТЬ | grep /min/max/ в src/pages/flow.js; grep /range/min/max/ в tests/flow.test.mjs | диапазоны: src/pages/flow.js:47; тест: tests/flow.test.mjs:5 | — |
| FL-009 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /color/slot/ в src/pages/flow.js | цвета слотов: src/pages/flow.js:31 | контраст связей — в браузере/расчёт не сделан |
| FL-010 | P2 | ЧАСТИЧНО | grep /db\.graphs/ в src/pages/graph.js; grep /forcegraph3d/ в src/pages/graph.js; grep /graph/ в tests/*.mjs | IndexedDB схемы: src/pages/graph.js:52; 3D-вид: src/pages/graph.js:69; тест: tests/mobile-studios.test.mjs:26 | нет теста graph.js |
| FL-011 | P2 | ЧАСТИЧНО | grep /centerOnNode/ds\.scale/fit/ в src/pages/flow.js | центрирование: src/pages/flow.js:69 | minimap нет |
| FL-012 | P2 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | проверка наличия файла/ссылки | совпадений нет | скриншоты — только в браузере по слову владельца |

### Видео-монтаж

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| VD-001 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /Plyr/ в src/pages/vedit.js; grep /setRange/i0/ в src/pages/vedit.js; grep /in/out/toEdl/ в tests/vedit.test.mjs | Plyr: src/pages/vedit.js:39; vendor plyr: vendor/plyr/plyr.min.js:1; in/out: src/pages/vedit.js:42; тест: tests/vedit.test.mjs:2 | поведение Plyr — только в браузере |
| VD-002 | P0 | ЧАСТИЧНО | grep /parseCues/ в src/pages/vedit.js; grep /toVtt/ в src/pages/vedit.js; grep /parseCues/toVtt/ в tests/vedit.test.mjs | parseCues: src/pages/vedit.js:12; toVtt: src/pages/vedit.js:17; тест: tests/vedit.test.mjs:4 | SRT-экспорт не найден |
| VD-003 | P0 | ЧАСТИЧНО | grep //v7/subtitles/ в src/stt-client.js; grep /recognize/ в src/pages/vedit.js; grep /recognize/ в tests/stt-client.test.mjs | POST subtitles: src/stt-client.js:50; вызов: src/pages/vedit.js:5; тест: tests/stt-client.test.mjs:9 | на живом K1 с входом не прогонялось |
| VD-004 | P1 | НЕТ | grep /offset/окн/ в src/stt-client.js | совпадений нет | нет «нарезка окон» [src/stt-client.js: /offset/окн/] / нарезки на окна по 40 с нет — только первые 40 с |
| VD-005 | P1 | ЕСТЬ | grep /valueAt/ в src/pages/vedit.js; grep /valueAt/ в tests/vedit.test.mjs | valueAt: src/pages/vedit.js:19; тест: tests/vedit.test.mjs:15 | — |
| VD-006 | P0 | ЧАСТИЧНО | grep //v7/video/render/ в src/pages/vedit.js; grep //v7/video/upload/ в src/pages/vedit.js; grep /checkEdl/ в src/k1-media.js; grep /checkEd | render: src/pages/vedit.js:71; upload: src/pages/vedit.js:67; лимиты: src/k1-media.js:45; тест: tests/k1-media.test.mjs:11 | поля тела/ответа не сверены с web_server.py; с входом не прогонялось |
| VD-007 | P1 | ЧАСТИЧНО | grep /не применяет/ в src/pages/vedit.js; grep /keyframes/ключев/ в src/k1-media.js; grep /keyframes/notes/ в tests/k1-media.test.mjs | пометка: src/pages/vedit.js:87; заметка keyframes: src/k1-media.js:52; тест: tests/k1-media.test.mjs:11 | K1 keyframes не применяет — решение (применять на вебе) не принято |
| VD-008 | P1 | ЧАСТИЧНО | grep //v7/video/upload/ в src/pages/vedit.js | upload: src/pages/vedit.js:67; тест: tests/k1-media.test.mjs | контракт upload (имя поля/ответ) не сверён; тест на upload-ответ нет |
| VD-009 | P2 | НЕТ | grep /waveform/decodeAudioData/wavesurfer/ в src/pages/vedit.js | совпадений нет | нет «waveform» [src/pages/vedit.js: /waveform/decodeAudioData/wavesurfer/] / дорожки waveform нет |
| VD-010 | P2 | ЧАСТИЧНО | grep /СУБ/veSub/ в src/pages/vedit.js | дорожка субтитров: src/pages/vedit.js:30 | дорожка A1 и проверка пересечений не найдены |
| VD-011 | P1 | ЧАСТИЧНО | grep /keyboard/ в src/pages/vedit.js | Plyr keyboard: src/pages/vedit.js:40 | горячих клавиш I/O/←/→ монтажа нет |
| VD-012 | P2 | ЕСТЬ | grep /Загрузите/Нет файла/Сначала загрузите/ в src/pages/vedit.js | пустое состояние: src/pages/vedit.js:33 | — |
| VD-013 | P1 | ЕСТЬ | grep /не открывается/ в src/pages/vedit.js | сообщение о кодеке: src/pages/vedit.js:52 | — |
| VD-014 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| VD-015 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /scrub/timeline/таймлайн/ в src/mobile-studios.js | скраб (код): src/mobile-studios.js:119 | на устройстве не прогонялось |

### Платформа (сквозное)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| PL-001 | P0 | ЧАСТИЧНО | grep /401/ в src/k1-media.js; grep /401/ в tests/k1-media.test.mjs | текст 401: src/k1-media.js:17; тест: tests/k1-media.test.mjs:17 | перехода на вход (login flow) нет |
| PL-002 | P0 | ЧАСТИЧНО | проверка наличия файла/ссылки | vendor/licenses/: vendor/licenses/pdfjs.LICENSE:1 | единого реестра SOURCES/THIRD_PARTY нет |
| PL-003 | P1 | НЕТ | проверка наличия файла/ссылки | совпадений нет | нет «реестр не встало» [docs/*VENDOR*/docs/*vendor*: /./] / реестра нет |
| PL-004 | P1 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | grep /Content-Security-Policy/ в index.html | совпадений нет | нет «CSP-meta» [index.html: /Content-Security-Policy/] |
| PL-005 | P2 | ЧАСТИЧНО | grep /important/ в tools/design_check.mjs | design_check считает: tools/design_check.mjs:317 | !important: 17 (цель ≤10) |
| PL-006 | P1 | НЕТ | проверка наличия файла/ссылки | совпадений нет | нет «src/a11y.js» [src/a11y.js: /./] / src/a11y.js отсутствует: решение не принято |
| PL-007 | P1 | ЧАСТИЧНО | проверка наличия файла/ссылки | vendor webawesome: vendor/webawesome/web-types.json:1 | состав деплоя Web Awesome не сверен (используемые компоненты не перечислены) |
| PL-008 | P1 | НЕТ | проверка наличия файла/ссылки | совпадений нет | нет «реестр заглушек» [docs/*заглуш*/docs/*STUB*: /./] / реестра заглушек нет |
| PL-009 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-010 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-011 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-012 | P2 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | проверка наличия файла/ссылки | совпадений нет | скриншоты |
| PL-013 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-014 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /autoLevel/ в src/shell.js | autoLevel: src/shell.js:23; scene.js: src/scene.js:1 | LCP/INP/CLS — только Lighthouse/Playwright |
| PL-015 | P0 | ЧАСТИЧНО | проверка наличия файла/ссылки | наборы тестов: tests/mobile-studios.test.mjs:1 | нет тестов у: Фото, Слои, Главная, Сервисы, tiles-switch, Музыка, Код-студия |
| PL-016 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-017 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-018 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-019 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-020 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-021 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-022 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-023 | P1 | ЕСТЬ | проверка наличия файла/ссылки | nox-owner-queue: src/components/nox-owner-queue.js:1 | — |
| PL-024 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /contain/prefers-reduced-transparency/ в src/tiles-variants.css | contain/reduced-transparency: src/tiles-variants.css:30 | замер INP — браузер |
| PL-025 | P0 | ЧАСТИЧНО | grep /HOLD/ в src/components/nox-state.js | HOLD-статус: src/components/nox-state.js:15 | grep-теста «0 кнопок без обработчика» нет |
| PL-026 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PL-027 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /min-height:\s*(4[4-9]/[5-9]\d)px/ в src/mobile*.css | цели ≥44px (min-height): src/mobile-studios.css:10 | зависит от DSN-010/011/012 и проверки в браузере |

### Музыка

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| MU-001 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /Multitrack/ в src/pages/music.js | Multitrack: src/pages/music.js:31; бандл: vendor/wavesurfer/multitrack.bundle.js:1 | синхронное воспроизведение — в браузере |
| MU-002 | P1 | ЧАСТИЧНО | grep //v7/music/stems/ в src/pages/music.js; grep /showResult/ в src/pages/music.js; grep /mediaFromResponse/ в tests/k1-media.test.mjs | stems: src/pages/music.js:47; вывод: src/pages/music.js:5; тест: tests/k1-media.test.mjs:4 | поля тела/ответа не сверены с K1; с входом не прогонялось |
| MU-003 | P2 | ЧАСТИЧНО | grep //v7/music/podcast/ в src/pages/music.js | podcast: src/pages/music.js:39 | эндпоинт на K1 нет (HOLD) |
| MU-004 | P2 | НЕТ | grep /ace-?step//v7/music/generate/ в src/pages/music.js | совпадений нет | нет «генерация» [src/pages/music.js: /ace-?step//v7/music/generate/] / генерации музыки в UI нет |
| MU-005 | P1 | ЕСТЬ | grep /createObjectURL/ в src/pages/music.js | локальные файлы: src/pages/music.js:32 | — |
| MU-006 | P1 | ЧАСТИЧНО | grep /volume/ в src/pages/music.js | громкость: src/pages/music.js:33 | пан/mute/solo не найдены |
| MU-007 | P2 | НЕТ | grep /OfflineAudioContext/ в src/pages/music.js | совпадений нет | нет «экспорт микса» [src/pages/music.js: /OfflineAudioContext/] / экспорта микса нет |
| MU-008 | P1 | ЧАСТИЧНО | grep /keydown/ в src/pages/music.js | клавиатура: src/pages/music.js:68 | клавиша M (mute) не найдена |
| MU-009 | P1 | ЧАСТИЧНО | grep /Дорожек:/ в src/pages/music.js | сводка дорожек: src/pages/music.js:34 | текстовая сводка с длительностью — только счётчик |
| MU-010 | P2 | ЕСТЬ | grep /shaka/ в src/pages/section.js; grep /media-chrome/ в src/pages/section.js | Shaka: src/pages/section.js:95; Media Chrome: src/pages/section.js:113 | — |
| MU-011 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /44px/@media/ в src/studio-video.css/src/mobile-studios.css | цели/медиа: src/studio-video.css:10 | 360px — браузер |
| MU-012 | P2 | ЧАСТИЧНО | grep /не загрузился/catch/ в src/pages/music.js | ошибка: src/pages/music.js:28 | сообщение о формате при decodeAudioData не найдено |

### Код-студия

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| CD-001 | P0 | ЕСТЬ | grep /autocompletion/ в src/pages/code.js; grep /searchKeymap/ в src/pages/code.js; grep /history/ в src/pages/code.js | автодополнение: src/pages/code.js:139; поиск: src/pages/code.js:139; история: src/pages/code.js:139 | — |
| CD-002 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /CM\.vim/ в src/pages/code.js; grep /replit/vim/ в vendor/codemirror/codemirror.js | vim(): src/pages/code.js:139; vim в бандле: vendor/codemirror/codemirror.js:27 | работа режимов vim — в браузере |
| CD-003 | P0 | ЧАСТИЧНО | grep //v7/code/exec/ в src/pages/code.js; grep /NoxConsent/ в src/pages/code.js | exec: src/pages/code.js:264; consent: src/pages/code.js:12 | эндпоинта /v7/code/exec на K1 нет (HOLD) |
| CD-004 | P1 | ЕСТЬ | grep /IS_TEST/ в src/pages/code.js | тесты: src/pages/code.js:150 | — |
| CD-005 | P1 | ЕСТЬ | grep /MergeView/ в src/pages/code.js; grep /unifiedMergeView/ в src/pages/code.js | MergeView: src/pages/code.js:143; unified: src/pages/code.js:144 | — |
| CD-006 | P1 | ЕСТЬ | grep /persist/ в src/pages/code.js | persist: src/pages/code.js:51 | — |
| CD-007 | P0 | ЧАСТИЧНО | grep /indentWithTab/ в src/pages/code.js | indentWithTab: src/pages/code.js:139 | indentWithTab ловит Tab; выхода из редактора по Esc нет (grep Escape: 0) |
| CD-008 | P1 | ЕСТЬ | grep /import\(.*codemirror/loadScript/ в src/pages/code.js | ленивая загрузка: src/pages/code.js:11 | — |
| CD-009 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| CD-010 | P2 | НЕТ | grep /символ/symbol-bar/ в src/pages/code.js | совпадений нет | нет «панель символов» [src/pages/code.js: /символ/symbol-bar/] / панели символов для телефона нет |
| CD-011 | P2 | НЕТ | grep /openhands/next-?edit/ в src/pages/code.js | совпадений нет | нет «агентный контур» [src/pages/code.js: /openhands/next-?edit/] / нет эндпоинта и UI |
| CD-012 | P2 | НЕТ | grep /openhands/next-?edit/ в src/pages/code.js | совпадений нет | нет «агентный контур» [src/pages/code.js: /openhands/next-?edit/] / нет эндпоинта и UI |

### Холст (Excalidraw)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| CV-001 | P0 | ЕСТЬ | grep /NoxExcalidraw/ в src/pages/draw.js | Excalidraw: src/pages/draw.js:23; бандл: vendor/excalidraw/mermaid-to-excalidraw.lazy.js:1 | — |
| CV-002 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /mermaid/ в src/pages/draw.js | mermaid→excalidraw: src/pages/draw.js:16 | работа в браузере не проверена |
| CV-003 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /updateLibrary/excalidrawlib/ в src/pages/draw.js | библиотеки: src/pages/draw.js:16 | работа в браузере не проверена |
| CV-004 | P1 | ЕСТЬ | grep /exportToSvg/ в src/pages/draw.js; grep /PNG/png/ в src/pages/draw.js | SVG: src/pages/draw.js:54; PNG: src/pages/draw.js:16 | — |
| CV-005 | P2 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /theme/ в src/pages/draw.js | тема: src/pages/draw.js:23 | контраст в обеих темах — в браузере |
| CV-006 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| CV-007 | P2 | НЕТ | grep /горяч/shortcuts/клавиш/ в src/pages/draw.js | совпадений нет | нет «справка по клавишам» [src/pages/draw.js: /горяч/shortcuts/клавиш/] / справки по горячим клавишам нет |
| CV-008 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /pinch/ в src/mobile-studios.js | pinch: src/mobile-studios.js:11 | на устройстве не прогонялось |
| CV-009 | P2 | ЧАСТИЧНО | grep /elements\.length/MAX_EL/ в src/pages/draw.js | лимит элементов: src/pages/draw.js:53 | лимита/предупреждения нет |
| CV-010 | P2 | ЕСТЬ | grep /catch/ в src/pages/draw.js | обработка сбоя: src/pages/draw.js:19 | — |

### Persona

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| PE-001 | P0 | ЧАСТИЧНО | grep /IDENTITY_CONFLICT_HOLD/ в src/pages/persona.js; grep /disabled/ в src/pages/persona.js | HOLD_ID: src/pages/persona.js:16; блок выбора: src/pages/persona.js:43 | нет теста (tests/*.mjs ~ IDENTITY_CONFLICT/HOLD_ID) / нет теста блокировки выбора |
| PE-002 | P0 | ЕСТЬ | grep /validateCard/ в src/persona-card.js; grep /validateCard/ в tests/persona-card.test.mjs | validateCard: src/persona-card.js:5; тест: tests/persona-card.test.mjs:2 | — |
| PE-003 | P1 | ЕСТЬ | grep /normalizeCard/ в src/persona-card.js; grep /normalizeCard/ в tests/persona-card.test.mjs | normalizeCard: src/persona-card.js:16; тест: tests/persona-card.test.mjs:2 | — |
| PE-004 | P0 | ЕСТЬ | grep /normalizeFacts/ в src/persona-memory.js; grep /mergeFacts/ в src/persona-memory.js; grep /mergeFacts/ в tests/persona-memory.test.mjs | normalizeFacts: src/persona-memory.js:12; mergeFacts: src/persona-memory.js:24; тест: tests/persona-memory.test.mjs:3 | — |
| PE-005 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /NoxMilkdown/ в src/persona-memory.js | Milkdown: src/persona-memory.js:58; бандл: vendor/milkdown/milkdown.lazy.js:1 | работа Milkdown и fallback — в браузере; версия канона — решение владельца |
| PE-006 | P1 | ЕСТЬ | grep /voiceEngines/ в src/persona-memory.js; grep //v7/voice/status/ в src/persona-memory.js; grep /voiceEngines/ в tests/persona-memory.tes | voiceEngines: src/persona-memory.js:26; voice/status: src/persona-memory.js:40; тест: tests/persona-memory.test.mjs:3 | — |
| PE-007 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| PE-008 | P1 | НЕТ | grep /export.*all/backup/nox-persona-backup/ в src/persona-memory.js | совпадений нет | нет «полный бэкап» [src/persona-memory.js: /export.*all/backup/nox-persona-backup/] / единого экспорта (карточки+память+заметки) нет — экспорт только памяти |
| PE-009 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | nox-soul-hold.js есть: src/components/nox-soul-hold.js:1 | — |
| PE-010 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | nox-soul-hold.js есть: src/components/nox-soul-hold.js:1 | — |
| PE-011 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /wa-dialog/ в src/pages/persona.js | wa-dialog: src/pages/persona.js:24 | возврат фокуса — только в браузере |
| PE-012 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | nox-soul-hold.js есть: src/components/nox-soul-hold.js:1 | — |

### Хаб (мониторинг)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| HB-001 | P0 | ЕСТЬ | grep /summarize/ в src/hub-live.js; grep //v7/health/routes/ в src/hub-live.js; grep /summarize/ в tests/hub-live.test.mjs | summarize: src/hub-live.js:8; routes: src/hub-live.js:28; тест: tests/hub-live.test.mjs:4 | — |
| HB-002 | P1 | ЕСТЬ | grep /uplot/uPlot/ в src/hub-live.js | uPlot: src/hub-live.js:24 | — |
| HB-003 | P1 | ЕСТЬ | grep /mirror/<table/зеркал/ в src/hub-live.js/src/components/chart-mirror.js | зеркало: src/hub-live.js:19 | — |
| HB-004 | P1 | ЧАСТИЧНО | grep /events/ в src/hub-live.js | events: src/hub-live.js:11 | K1 events пуст — на данных не проверить |
| HB-005 | P2 | НЕТ | grep /heartbeat/ring/кольц/ в src/pages/status.js | совпадений нет | нет «heartbeat/кольца» [src/pages/status.js: /heartbeat/ring/кольц/] / heartbeat/кольца в #/status не найдены |
| HB-006 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | nox-status.js есть: src/components/nox-status.js:1 | — |
| HB-007 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| HB-008 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| HB-009 | P1 | ЧАСТИЧНО | grep /timeout/AbortController/ в src/ai-cascade.js | ai-cascade.js: src/ai-cascade.js:1 | нет «таймаут» [src/ai-cascade.js: /timeout/AbortController/] / проверка с живым :8200 /health (медленный) не выполнялась |
| HB-010 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | nox-status.js есть: src/components/nox-status.js:1 | — |

### Чат

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| CH-001 | P0 | ЕСТЬ | grep /streamTurn/ в src/api.js; grep /aria-live/ в src/components/nox-chat.js | streamTurn: src/api.js:53; aria-live: src/components/nox-chat.js:84; тест: tests/ai-h11.test.mjs | — |
| CH-002 | P0 | ЧАСТИЧНО | grep /isStopShortcut/ в src/ai-stop.js; grep /isStopShortcut/ в src/components/nox-chat.js; grep /removeEventListener/ в src/components/nox- | isStopShortcut: src/ai-stop.js:26; регистрация: src/components/nox-chat.js:6; снятие: src/components/nox-chat.js:72 | нет теста (tests/*.mjs ~ isStopShortcut) |
| CH-003 | P1 | ЧАСТИЧНО | grep /mountModeration/ в src/ai-moderation.js | mountModeration: src/ai-moderation.js:49 | эндпоинт модерации не назван (url:null) — индикатор без источника |
| CH-004 | P1 | ЧАСТИЧНО | grep /branch/ветк/export/экспорт/ в src/components/nox-chat.js/src/chat-extras.js | ветки/экспорт: src/components/nox-chat.js:26 | режимы V14/сравнение ответов не подтверждены |
| CH-005 | P1 | НЕТ | grep /reasoning/tool-block/<details/ в src/components/nox-chat.js/src/chat-extras.js | совпадений нет | нет «reasoning/tool-блоки» [src/components/nox-chat.js/src/chat-extras.js: /reasoning/tool-block/<details/] / блоки reasoning/tool и «+»-меню не найдены |
| CH-006 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /attachListenButton/ в src/ai-mobile-sheet.js; grep /nox:ai-sheet-toggle/ в src/mobile-nav.js | Слушать: src/ai-mobile-sheet.js:8; одна ветка голоса: src/mobile-nav.js:50; тесты voice: tests/voice/pure.test.mjs:1 | голос на устройстве не проверялся |
| CH-007 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | ai-lexicon.js: src/ai-lexicon.js:1; ai-council.js: src/ai-council.js:1 | — |
| CH-008 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /swipe/touchstart/pointerdown/long-?press/удержан/ в src/mobile*.js/src/ai-mobile*.js | жесты: src/mobile-studios.js:30 | на устройстве не прогонялось |
| CH-009 | P2 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | проверка наличия файла/ссылки | ai-orb.js: src/ai-orb.js:1 | центр чата — в браузере |
| CH-010 | P1 | ЧАСТИЧНО | grep /mini/nox-chat/ в src/chat-extras.js/src/shell.js/src/components/nox-chat.js | мини-чат: src/shell.js:10 | наличие мини-чата на каждой странице не подтверждено |
| CH-011 | P1 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| CH-012 | P0 | ЕСТЬ | grep /catch/error/прерван/ в src/components/nox-chat.js; grep /error/abort/ в tests/ai-h11.test.mjs | обработка обрыва: src/components/nox-chat.js:22; тест: tests/ai-h11.test.mjs:45 | — |
| CH-013 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | ai-lexicon.js: src/ai-lexicon.js:1; ai-council.js: src/ai-council.js:1 | — |
| CH-014 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | ai-lexicon.js: src/ai-lexicon.js:1; ai-council.js: src/ai-council.js:1 | — |

### Настройки

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| ST-001 | P0 | ЧАСТИЧНО | grep /localStorage/ в src/scheme.js | сохранение схемы: src/scheme.js:7 | нет теста (tests/*.mjs ~ scheme) / нет теста scheme |
| ST-002 | P1 | ЧАСТИЧНО | grep /autoLevel/ в src/shell.js; grep /eco/ECO/ в src/pages/settings.js | autoLevel: src/shell.js:23; переключатель ECO: src/pages/settings.js:9 | нет теста (tests/*.mjs ~ autoLevel) / нет теста autoLevel |
| ST-003 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| ST-004 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| ST-005 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| ST-006 | P1 | ЧАСТИЧНО | grep /matrix/60/ в tools/*.py | калькулятор 60 ячеек: tools/mk_line_check.py:11 | матрицы 5×6×2 нет (mk_line_check считает линии плиток) |
| ST-007 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
| ST-008 | P1 | ЧАСТИЧНО | grep /очист/clear/ в src/pages/settings.js | очистка локальных данных: src/pages/settings.js:93 | кнопки «Очистить локальные данные» нет |

### PWA и офлайн

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| PW-001 | P0 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /maskable/ в manifest.webmanifest/manifest.json; grep /shortcuts/ в manifest.webmanifest/manifest.json | maskable: manifest.webmanifest:32; shortcuts: manifest.webmanifest:60 | installable — Lighthouse |
| PW-002 | P0 | ЕСТЬ | grep /precache/PRECACHE/CACHE/ в sw.js | regen: tools/regen_sw_precache.py:1; sw.js: sw.js:3 | — |
| PW-003 | P1 | ЧАСТИЧНО | grep /offline/ в sw.js/offline.html | офлайн-страница: sw.js:2 | сценарий offline в браузере не проверен |
| PW-004 | P2 | ЕСТЬ | grep /queue/очеред/ в src/ai-offline.js | очередь: src/ai-offline.js:11 | — |
| PW-005 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /safe-area/ в src/mobile-nav.css | safe-area: src/mobile-nav.css:1 | iOS-устройство |
| PW-006 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |

### Мини-аппы (nox-mini)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| MN-001 | P0 | НЕТ | grep /manifest/bridge/postMessage/ в src/components/nox-mini.js | совпадений нет | нет «мост» [src/components/nox-mini.js: /manifest/bridge/postMessage/] / контракт manifest/bridge не определён |
| MN-002 | P0 | НЕТ | grep /sandbox/ в src/components/nox-mini.js; grep /origin/ в src/components/nox-mini.js | совпадений нет | нет «sandbox» [src/components/nox-mini.js: /sandbox/] / нет «проверка origin» [src/components/nox-mini.js: /origin/] |
| MN-003 | P1 | НЕТ | grep /perms/permission/lifecycle/visibilitychange/ в src/components/nox-mini.js | совпадений нет | нет «права/жизненный цикл» [src/components/nox-mini.js: /perms/permission/lifecycle/visibilitychange/] / не реализовано |
| MN-004 | P1 | ЧАСТИЧНО | grep /mini/ в src/market/ecosystem.js | группа mini: src/market/ecosystem.js:8 | карточки мини-аппов со статусом K1 не подтверждены |
| MN-005 | P1 | НЕ_ПРОВЕРЯЕМО_БЕЗ_БРАУЗЕРА | grep /EMBED/ в src/market/market.js; grep /unEmbed/ в src/market/market.js | встроенный вид: src/market/market.js:24; очистка: src/market/market.js:30 | утечки слушателей — в браузере |
| MN-006 | P2 | НЕТ | grep /perms/permission/lifecycle/visibilitychange/ в src/components/nox-mini.js | совпадений нет | нет «права/жизненный цикл» [src/components/nox-mini.js: /perms/permission/lifecycle/visibilitychange/] / не реализовано |
| MN-007 | P2 | НЕТ | grep /perms/permission/lifecycle/visibilitychange/ в src/components/nox-mini.js | совпадений нет | нет «права/жизненный цикл» [src/components/nox-mini.js: /perms/permission/lifecycle/visibilitychange/] / не реализовано |
| MN-008 | P2 | НЕТ | grep /perms/permission/lifecycle/visibilitychange/ в src/components/nox-mini.js | совпадений нет | нет «права/жизненный цикл» [src/components/nox-mini.js: /perms/permission/lifecycle/visibilitychange/] / не реализовано |
| MN-009 | P2 | НЕТ | grep /perms/permission/lifecycle/visibilitychange/ в src/components/nox-mini.js | совпадений нет | нет «права/жизненный цикл» [src/components/nox-mini.js: /perms/permission/lifecycle/visibilitychange/] / не реализовано |
| MN-010 | P0 | ЧАСТИЧНО | проверка наличия файла/ссылки | market: src/market/tiles-data.js:1 | нет теста (tests/*.mjs ~ price/discount) / grep-теста нет (проверка разовая) |

### Решения владельца (DSN-ВЛ)

| ID | P | Вердикт | Что проверено | Факт (файл:строка) | Чего не хватает |
|---|---|---|---|---|---|
| OW-001 | P2 | ТРЕБУЕТ_ВЛАДЕЛЬЦА | проверка наличия файла/ссылки | совпадений нет | — |
