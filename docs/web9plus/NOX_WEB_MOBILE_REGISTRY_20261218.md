# NOX — реестр ТЗ и наработок: веб «Резонанс» + мобайл (2026-12-18)
Ветка: claude/web-9plus-20261218 (от web-live 41e9746). Только документ; код не менялся.

## 1. ТЗ на Google Диске (приоритет владельца)
| id | дата | файл | статус |
|---|---|---|---|
| 1uG-pHZ91QPvOxQgdGM8N7MJuw9tS8s2k | 12-09 | NOX_FINAL_WEB_TZ (ФИНАЛ-3, +Архитектор VIII.9) | основной веб-ТЗ, актуален |
| 1GlCFSRi7jcoMOk8hNkeH72pUVWwWNls0mHTMwtn8_hc | 12-09 | Фирменный стиль + арт-директивы веб/мобилка v2 | актуален (v1 1xAKKtP4… устарел) |
| 1RkzgfvFR1a8BbznVZhwrsxTjtdEPfz-dCGucjWMl4ZQ | 12-09 | +300 фишек веба | бэклог |
| 1XftQaaA9Wamdc9EThADZVqj96SLF518fR16wQt1SadQ | 12-09 | мега-список доработок веба 10+10+10 | бэклог |
| 1jrlk01SHq0TO856GBWaf9zDCjtd_mucGKJtx1AqaxUY | 12-09 | Приложение D: дизайн + ВАУ-референсы | эталон |
| 1FU46F-iiEhEsGLaYprLngNQcNwaZqC_clNf3IjeXBZA | 12-09 | единый исполнительный реестр ТЗ (таблица) | свод |
| 1TdPqwLOhQURLyVu-zwzLmN_g7t9RWbNT | 12-04 | NOX_MOBILE_SPEC.md | мобайл-ТЗ |
| 1JJ61BWK6wBCRnR5-O27RQNXg8ZoTy-Xa | 12-04 | NOX_MOBILE_CONCEPT.md | мобайл-концепция |
| 1BkAOwRAN1Q3agUcqEPXVuf9IYpCic_HncI4xpYtBUoM | 12-04 | NOX_SECTIONS_AUDIT | аудит разделов |
| 1y44PVf8x1Dq9cBoJPmaC213JtVnkds5deoRIh_Uku_M | 12-04 | NOX_WOW_INTEGRATION | WOW-слой |
| 12_21W_7SxDpj0fVZVx7ruyrYaqJUnMi10Pd8ziYJlec | 12-17 | Единый исполнительный лист 17.12 | сверху всех |
| 1PWjclBzZKMUr49h3_8sNcZJuvXLeq-CIoCqbams7LfU | 12-17 | MASTER BODY & INTELLIGENCE SPEC 17.12 | тело/разум |
| 1TVfs2l33FNqOUSICVXi3DyDi07HwYGpD | 12-08 | папка 08_WEB_INTERFACE_UI | содержимое не разобрано |
| 06_NOX_WEB_WOW_v29 (README 1q3zBAz_37XbKFn80mgNDxwf26zqdFGhm, part00–05) | 12-09 | WOW v29 архив | исходник эталона |
Не прочитано по существу в этом заходе: папка 08_WEB_INTERFACE_UI, WOW v29 части, исполнит. листы (читалось только по заголовкам).

## 2. Локальные ТЗ/наработки (/home/claude, облачное рабочее место)
- ТЗ: NOX_FINAL_WEB_TZ.md (6.7 МБ), NOX_TZ_DESIGN_DETAIL.md (§7–§13), NOX_TZ_UNIFIED.md, NOX_TZ_FINAL_DORABOTKI.md, NOX_TZ_3_INTERFACE.md, NOX_TZ_ARTDIRECTION.md, NOX_TASKS_DESKTOP.md, NOX_TASKS_MOBILE.md, NOX_TASKS_PROGRAMMER.md, NOX_DEEP_TZ_WEBLIVE.md, NOX_WEB_FINAL_300.md.
- Реестры: NOX_MEGA_REESTR.md, NOX_REESTR_ACTUAL.md, NOX_DRIVE_INVENTORY.md.
- Оценка: NOX_SCORECARD.md (после P5: десктоп 7.01 / мобайл 6.55; К8=8.8 измерен axe+Lighthouse), NOX_WOW_DEFECTS.md (46 дефектов, P0–P5 закрыты кроме остатка ниже).
- Код: /home/claude/web_etalon_work (НЕ git; 137 расхождений с веткой web-live — api.js, index.html, src/p0fix…p5, nx13, ds2).
## 3. GitHub
MSSTXNEWS/nox-helion-pp-private-build (ветки: web-live 41e9746 — старый срез веба, web-live-redesign, main, ops-activate эталон, printcode-activation, k1-inbox), nox-helion-windows-build, nox, nox-helion-release1-windows. gh CLI: GH_TOKEN недействителен; push через git-прокси работает. Notion: не опрашивался. K1: запрос ниже.

## 4. Остаток до 9+ (по Парето; из SCORECARD/DEFECTS)
1. К9/К10 (6.0): нет замера против ВК/Сбер и топ-10 — нужен сравнительный замер (разрешение владельца: «без новых бенчмарков»).
2. К7 (7.0): FPS на реальном GPU не измерен.
3. К6 дес. (6.1) / мобайл 6.55: студии «стопкой», FAB-стопка, клавиатура.
4. К2 (6.4): 1399 `!important` в CSS (chat2.css 518, d2.css 221, sfb.css 171, glass.css 108), corona.css 63; inline-style 5.
5. К1 (6.7): остаток «не вау» после P0–P5.
6. К8: остаток axe — Кинотеатр (media-chrome), Код 390 (.cm-scroller), Голос 390 heading-order.
## 5. Блокеры (нужно OK владельца)
- Правки в api.js, index.html, tokens.css, scene.js, nox-nav.js, server/, deploy/ — запрещены; DEF-104 (/live nox:task_done), DEF-112 формат «Передать в», DEF-114 реестр CS V5 W01–W18, ffmpeg/MP4, серверная авторизация.
- Синхронизация web_etalon_work → ветка требует решения: в нём изменены api.js/index.html.
- Запрос к K1 (в канал, делает главный агент): текущий git-хеш и версия веб-сборки на K1; uptime; вывод `nox_core_guard` — чтобы сверить эталон с работающим.
