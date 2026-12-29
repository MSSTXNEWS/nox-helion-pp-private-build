# Отчёт: проверка страниц (tools/check/pages.py)

- Прогон: начат 2026-12-27 14:22:41 UTC (17:22:41 MSK), закончен 14:38:11 UTC, длительность 15 мин 30 с.
- Записей в data/sitemap.json: 323. С адресом проверено визитов: 522 (261 адресов × 2 размера).
- Без адреса (поле open пустое, страницу по ссылке не открыть): 62 — не проверены: k-pg01, k-pg02, k-pg03, k-pg04, k-pg05, k-pg06, k-pg07, k-pg08, k-pg09, k-pg10, k-pg11, k-pg12, k-pg13, k-pg14, k-pg15, k-pg16, k-pg17, k-pg18, k-pg19, k-pg20, k-pg21, k-pg22, k-pg23, k-pg24, k-pg25, k-pg26, k-pg27, k-pg28, k-s-art, k-s-dsg, k-s-photo, k-s-vid, k-s-edit, k-s-mus, k-s-wrt, k-s-tr, k-s-law, k-s-web, k-s-app, k-s-game, k-s-res, k-s-arch, k-s-data, k-fam, STD-58, STD-59, STD-60, LIVE-01, LIVE-02, LIVE-03, LIVE-04, LIVE-05, LIVE-06, LIVE-07, LIVE-08, LIVE-09, LIVE-10, LIVE-11, LIVE-12, LIVE-13, LIVE-14, LIVE-15
- Размеры: 1440x900 и 390x844. Одна вкладка, переходы по hash; ожидание отрисовки 1,2 с.
- Отчёт фиксирует состояние кода на момент прогона; другие исполнители меняют файлы параллельно.
- Внешние адреса (сайты, API, шрифты) прогон блокирует сам (route.abort): такие запросы в отчёт не входят. Ошибки «путь без файла» (например `presence/state`, `v7/health`) — это запросы к бэкенду, которого на статике нет; они не означают поломку страницы, но в проде нужно смотреть отдельно.
- Отменённых same-origin запросов (net::ERR_ABORTED, в основном при смене страницы): 250; в замечания не включены.

## Сводка

| Категория | 1440x900 | 390x844 | всего визитов с проблемой |
|---|---|---|---|
| HTTP ≥400 | 1 | 1 | 2 |
| HTTP ≥400: путь без файла (API; сервера в прогоне нет) | 99 | 91 | 98 |
| консоль: ошибка | 103 | 97 | 99 |
| пустые ссылки | 121 | 237 | 358 |
| текст мельче 11px | 116 | 116 | 232 |

Визитов без замечаний: 48 из 522.

Самые частые элементы мельче 11px (выборка до 6 на страницу): `small` ×648, `li.grp` ×368, `kbd` ×359, `h3` ×8, `span.sfb-loc` ×4, `h3.u-mt8` ×4.

## Виновники по файлам (где видна ошибка в источнике)

Файлы, которые меняли другие исполнители, — ими и исправлять. Пустой список здесь означает, что источник ошибки не указан браузером; тогда см. страницы ниже.

| Файл | Количество | Пример |
|---|---|---|
| `presence/state` | 124 | home (1440x900): консоль: ошибка |
| `v7/state/mood_ui` | 70 | home (1440x900): консоль: ошибка |
| `v7/health` | 66 | search (1440x900): консоль: ошибка |
| `v7/state/notify` | 54 | home (1440x900): консоль: ошибка |
| `live/signals` | 20 | search (1440x900): консоль: ошибка |
| `v7/push/vapid` | 8 | home (1440x900): консоль: ошибка |
| `v7/state/self_atlas` | 6 | editor (1440x900): консоль: ошибка |
| `function%20Object()%20%7B%20[native%20code]%20%7D` | 4 | cinema (1440x900): HTTP ≥400: путь без файла (API; сервера в прогоне нет) |
| `v7/state/phase` | 4 | editor (1440x900): консоль: ошибка |
| `api/traits` | 4 | editor (1440x900): консоль: ошибка |
| `package.json` | 4 | code (1440x900): консоль: ошибка |
| `v7/research/status` | 4 | legal (1440x900): HTTP ≥400: путь без файла (API; сервера в прогоне нет) |
| `v7/legal/search` | 4 | translate (1440x900): HTTP ≥400: путь без файла (API; сервера в прогоне нет) |
| `v7/state/act_queue` | 4 | app-calendar (1440x900): консоль: ошибка |
| `api/nox/morning` | 4 | advisors (390x844): консоль: ошибка |
| `apps/whiteboard/entry.js` | 3 | security (1440x900): консоль: ошибка |
| `https://fonts.googleapis.com/css?family=Roboto` | 3 | STD-02 (1440x900): консоль: ошибка |
| `memory/api` | 2 | search (390x844): консоль: ошибка |
| `v7/state/eval_top` | 2 | system (390x844): HTTP ≥400: путь без файла (API; сервера в прогоне нет) |
| `https://www.cbr-xml-daily.ru/daily_json.js` | 1 | app-studios (390x844): консоль: ошибка |
| `https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=30` | 1 | app-studios (390x844): консоль: ошибка |

## Битые ссылки

- Локальных относительных ссылок проверено HEAD-запросом: 0; битых: 0
- Внешние http(s) ссылки не открывались (сеть прогона и внешние сайты не входят в проверку).
- Ссылки `#/маршрут` на id, которых нет в src/routes.js: 0

## Страницы с замечаниями

### home · Главная · 1440x900
адрес `#/home`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/push/vapid` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/push/vapid` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### constructor · Конструктор вселенной · 1440x900
адрес `#/constructor`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### cinema · Кинотеатр · 1440x900
адрес `#/cinema`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `function%20Object()%20%7B%20[native%20code]%20%7D` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### atelier · Ателье (графика) · 1440x900
адрес `#/atelier`; группа: Маршрут веба
- **консоль: ошибка** — `function%20Object()%20%7B%20[native%20code]%20%7D` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### advisors · Помощник (советники) · 1440x900
адрес `#/advisors`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### board · Доска · 1440x900
адрес `#/board`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### chat · Резонанс (чат) · 1440x900
адрес `#/chat`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### consilium · Консилиум · 1440x900
адрес `#/consilium`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### music · Музыка · 1440x900
адрес `#/music`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### voice · Голос · 1440x900
адрес `#/voice`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### scene · Цвет сцены · миры · 1440x900
адрес `#/scene`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### effects · Эффекты · 1440x900
адрес `#/effects`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### widgets · Виджеты · 1440x900
адрес `#/widgets`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### dispatcher · Диспетчер · 1440x900
адрес `#/dispatcher`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### downloads · Загрузки · 1440x900
адрес `#/downloads`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### training · Обучение · 1440x900
адрес `#/training`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### memory · Память · 1440x900
адрес `#/memory`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### hw · CPU / GPU / VRAM · 1440x900
адрес `#/hw`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### status · Статус NOX · 1440x900
адрес `#/status`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### me · Я / Устройство · 1440x900
адрес `#/me`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### editor · Редактор · 1440x900
адрес `#/editor`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/self_atlas` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/phase` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `api/traits` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/self_atlas` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/phase` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `api/traits` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### search · Поиск (Ctrl+K) · 1440x900
адрес `#/search`; группа: Маршрут веба
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### favorites · Избранное · 1440x900
адрес `#/favorites`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### events · События · 1440x900
адрес `#/events`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### notes · Заметки · 1440x900
адрес `#/notes`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### system · Система · 1440x900
адрес `#/system`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### projects · Проекты · 1440x900
адрес `#/projects`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### install · Установка · 1440x900
адрес `#/install`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### books · Книги (EPUB/PDF) · 1440x900
адрес `#/books`; группа: Маршрут веба
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### brain · Панели мозга (радар, PAD, сенсориум) · 1440x900
адрес `#/brain`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### journal · Журнал событий · 1440x900
адрес `#/journal`; группа: Маршрут веба
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### draw · Холст схем (Excalidraw) · 1440x900
адрес `#/draw`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### pc · PC CONTROL (7 вкладок) · 1440x900
адрес `#/pc`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### security · Безопасность (права, аудит, согласие) · 1440x900
адрес `#/security`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `apps/whiteboard/entry.js` — Permissions policy violation: unload is not allowed in this document.
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### evidence · Граф доказательств · 1440x900
адрес `#/evidence`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### release · Правда о сборке (Release Truth) · 1440x900
адрес `#/release`; группа: Маршрут веба
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### code · Код-студия (спек → отряд → ревью → выкатка) · 1440x900
адрес `#/code`; группа: Маршрут веба
- **консоль: ошибка** — `package.json` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400** — `package.json` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### tools · Инструменты (калькулятор, единицы, графики) · 1440x900
адрес `#/tools`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### docs · Анализ документа (PDF, локально) · 1440x900
адрес `#/docs`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### history · История, закладки, продолжить просмотр · 1440x900
адрес `#/history`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### studio · Дизайн: свободный холст, из текста, шаблоны и бренд (PPTX/SVG/PNG/PDF) · 1440x900
адрес `#/studio`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### world · Страны и языки (справочник, карта) · 1440x900
адрес `#/world`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### atlas · Атлас разделов (151 экран пакета) · 1440x900
адрес `#/atlas`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### skills · Навыки (SkillCards) · 1440x900
адрес `#/skills`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### inbox · Входящее (быстрый захват) · 1440x900
адрес `#/inbox`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### research · Исследование (каркас, поиск = HOLD) · 1440x900
адрес `#/research`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### legal · Юр-студия (рабочее место «дело») · 1440x900
адрес `#/legal`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/research/status` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### translate · Студия переводов (субтитры, глоссарий) · 1440x900
адрес `#/translate`; группа: Маршрут веба
- **консоль: ошибка** — `v7/research/status` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/legal/search` — 501
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### video · Видео-студия (раскадровка, монтаж = HOLD) · 1440x900
адрес `#/video`; группа: Маршрут веба
- **консоль: ошибка** — `v7/legal/search` — Failed to load resource: the server responded with a status of 501 (Unsupported method ('POST'))
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### studios · Студии (хаб: все рабочие студии) · 1440x900
адрес `#/studios`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### services · Сервисы Release 2 (FUTURE/HOLD) · 1440x900
адрес `#/services`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### writer · Писатель (роли W01–W18, Book Bible, сюжет) · 1440x900
адрес `#/writer`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### photo · Фото-студия (обрезка, фильтры, текст, экспорт) · 1440x900
адрес `#/photo`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### architect · Архитектор · Исполнительный ИИ (ACI): A01–A32, SystemIR, журнал улучшений · 1440x900
адрес `#/architect`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### nexus · Центр ролей и разделов (§13) · 1440x900
адрес `#/nexus`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### roles-registry · Реестр ролей и служб (C01–C08, G0–G5, HF01–HF08) · 1440x900
адрес `#/roles-registry`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### agenda · Повестка дня (топ-3, план, фокус-таймер) · 1440x900
адрес `#/agenda`; группа: Маршрут веба
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### okr · Цели и OKR · 1440x900
адрес `#/okr`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- …ещё 1

### habits · Привычки (серии и тепловая карта) · 1440x900
адрес `#/habits`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### digest · Дайджест (сводка по локальным данным) · 1440x900
адрес `#/digest`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### risks · Реестр рисков (матрица 5×5) · 1440x900
адрес `#/risks`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### wiki · База знаний (вики с [[ссылками]]) · 1440x900
адрес `#/wiki`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### decide · Сравнение решений (взвешенная матрица) · 1440x900
адрес `#/decide`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### cards · Обучающие карточки (FSRS-6) · 1440x900
адрес `#/cards`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### crm · Отношения (CRM лайт) · 1440x900
адрес `#/crm`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### finance · Финзаметки (лайт) · 1440x900
адрес `#/finance`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-sheets · Таблицы · 1440x900
адрес `#/app-sheets`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-kanban · Канбан · 1440x900
адрес `#/app-kanban`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-calendar · Календарь · 1440x900
адрес `#/app-calendar`; группа: Маршрут веба
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/act_queue` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/act_queue` — 404
- …ещё 2

### app-code · Редактор кода · 1440x900
адрес `#/app-code`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-diagrams · Диаграммы · 1440x900
адрес `#/app-diagrams`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-pdf · PDF · 1440x900
адрес `#/app-pdf`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-reader · Читалка · 1440x900
адрес `#/app-reader`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-docs · Документы · 1440x900
адрес `#/app-docs`; группа: Маршрут веба
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-sitebuilder · Конструктор сайтов · 1440x900
адрес `#/app-sitebuilder`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-presentations · Презентации · 1440x900
адрес `#/app-presentations`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-audio · Аудио (BeepBox) · 1440x900
адрес `#/app-audio`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-game2048 · Игра 2048 · 1440x900
адрес `#/app-game2048`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-compare · Сравнение двух текстов · 1440x900
адрес `#/app-compare`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-rates · Курсы валют, криптовалют и нефти · 1440x900
адрес `#/app-rates`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-weather · Погода и карта осадков · 1440x900
адрес `#/app-weather`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### app-studios · Все студии и пространства · 1440x900
адрес `#/app-studios`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### settings · Настройки · 1440x900
адрес `#/settings`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 33 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]

### STD-01 · Музыка и звук 1/6 · 1440x900
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-02 · Музыка и звук 2/6 · 1440x900
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **консоль: ошибка** — `https://fonts.googleapis.com/css?family=Roboto` — Failed to load resource: net::ERR_FAILED
- **пустые ссылки** — `—` — 1 шт.

### STD-03 · Музыка и звук 3/6 · 1440x900
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-04 · Музыка и звук 4/6 · 1440x900
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-05 · Музыка и звук 5/6 · 1440x900
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-06 · Музыка и звук 6/6 · 1440x900
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-07 · Кино и анимация 1/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-08 · Кино и анимация 2/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-09 · Кино и анимация 3/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-10 · Кино и анимация 4/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **консоль: ошибка** — `apps/whiteboard/entry.js` — Permissions policy violation: unload is not allowed in this document.
- **пустые ссылки** — `—` — 1 шт.

### STD-11 · Кино и анимация 5/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-12 · Кино и анимация 6/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-13 · Кино и анимация 7/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-14 · Кино и анимация 8/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-15 · Кино и анимация 9/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-16 · Кино и анимация 10/10 · 1440x900
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-17 · Арт, дизайн, архитектура 1/8 · 1440x900
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-18 · Арт, дизайн, архитектура 2/8 · 1440x900
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-19 · Арт, дизайн, архитектура 3/8 · 1440x900
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-20 · Арт, дизайн, архитектура 4/8 · 1440x900
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-21 · Арт, дизайн, архитектура 5/8 · 1440x900
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-22 · Арт, дизайн, архитектура 6/8 · 1440x900
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-23 · Арт, дизайн, архитектура 7/8 · 1440x900
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-24 · Арт, дизайн, архитектура 8/8 · 1440x900
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-25 · Игры, миры, вайб-кодинг 1/8 · 1440x900
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-26 · Игры, миры, вайб-кодинг 2/8 · 1440x900
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-27 · Игры, миры, вайб-кодинг 3/8 · 1440x900
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-28 · Игры, миры, вайб-кодинг 4/8 · 1440x900
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-29 · Игры, миры, вайб-кодинг 5/8 · 1440x900
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-30 · Игры, миры, вайб-кодинг 6/8 · 1440x900
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-31 · Игры, миры, вайб-кодинг 7/8 · 1440x900
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-32 · Игры, миры, вайб-кодинг 8/8 · 1440x900
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-33 · Литература, комиксы, личная магия, эксперимент 1/4 · 1440x900
адрес `apps/studio/index.html#STD-33–36`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-34 · Литература, комиксы, личная магия, эксперимент 2/4 · 1440x900
адрес `apps/studio/index.html#STD-33–36`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-35 · Литература, комиксы, личная магия, эксперимент 3/4 · 1440x900
адрес `apps/studio/index.html#STD-33–36`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-36 · Литература, комиксы, личная магия, эксперимент 4/4 · 1440x900
адрес `apps/studio/index.html#STD-33–36`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-37 · Фабрика мечты · 1440x900
адрес `apps/studio/index.html#STD-37`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-38 · Роман · 1440x900
адрес `apps/studio/index.html#STD-38`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-39 · Издательство · 1440x900
адрес `apps/studio/index.html#STD-39`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-40 · Аудиокнига · 1440x900
адрес `apps/studio/index.html#STD-40`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-41 · Манга · 1440x900
адрес `apps/studio/index.html#STD-41`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-42 · Вебтун · 1440x900
адрес `apps/studio/index.html#STD-42`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-43 · Комедия · 1440x900
адрес `apps/studio/index.html#STD-43`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-44 · Абсурд · 1440x900
адрес `apps/studio/index.html#STD-44`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-45 · Пародия · 1440x900
адрес `apps/studio/index.html#STD-45`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-46 · Подкаст · 1440x900
адрес `apps/studio/index.html#STD-46`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-47 · Дневник · 1440x900
адрес `apps/studio/index.html#STD-47`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-48 · Медиасеть · 1440x900
адрес `apps/studio/index.html#STD-48`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-49 · Коллекции · 1440x900
адрес `apps/studio/index.html#STD-49`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-50 · Игрушки и настольные игры · 1440x900
адрес `apps/studio/index.html#STD-50`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-51 · Дизайн продуктов · 1440x900
адрес `apps/studio/index.html#STD-51`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-52 · Венчур · 1440x900
адрес `apps/studio/index.html#STD-52`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-53 · Разведка рынка · 1440x900
адрес `apps/studio/index.html#STD-53`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-54 · Интерактивный театр · 1440x900
адрес `apps/studio/index.html#STD-54`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-55 · Культурная лаборатория · 1440x900
адрес `apps/studio/index.html#STD-55`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-56 · Фэнтези-инженерия · 1440x900
адрес `apps/studio/index.html#STD-56`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-57 · Франшиза · 1440x900
адрес `apps/studio/index.html#STD-57`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-61 · Стартап · 1440x900
адрес `apps/studio/index.html#STD-61`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-62 · SaaS · 1440x900
адрес `apps/studio/index.html#STD-62`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-63 · Ценообразование · 1440x900
адрес `apps/studio/index.html#STD-63`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-64 · Рост · 1440x900
адрес `apps/studio/index.html#STD-64`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-65 · Локализация · 1440x900
адрес `apps/studio/index.html#STD-65`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-66 · Юридические документы · 1440x900
адрес `apps/studio/index.html#STD-66`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-67 · Гранты · 1440x900
адрес `apps/studio/index.html#STD-67`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-68 · Закупки · 1440x900
адрес `apps/studio/index.html#STD-68`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-69 · Питч-дек · 1440x900
адрес `apps/studio/index.html#STD-69`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-70 · UX-исследование · 1440x900
адрес `apps/studio/index.html#STD-70`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-71 · Автоматизация · 1440x900
адрес `apps/studio/index.html#STD-71`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-72 · API-продукт · 1440x900
адрес `apps/studio/index.html#STD-72`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-73 · EdTech · 1440x900
адрес `apps/studio/index.html#STD-73`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-74 · Виртуальная лаборатория · 1440x900
адрес `apps/studio/index.html#STD-74`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-75 · Туризм · 1440x900
адрес `apps/studio/index.html#STD-75`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-76 · Гостеприимство · 1440x900
адрес `apps/studio/index.html#STD-76`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-77 · Розничные операции · 1440x900
адрес `apps/studio/index.html#STD-77`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-78 · Анализ данных · 1440x900
адрес `apps/studio/index.html#STD-78`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-79 · Партнёрства · 1440x900
адрес `apps/studio/index.html#STD-79`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-80 · Стратегия портфеля · 1440x900
адрес `apps/studio/index.html#STD-80`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-81 · Математика · 1440x900
адрес `apps/studio/index.html#STD-81`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-82 · Алгоритмы · 1440x900
адрес `apps/studio/index.html#STD-82`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-83 · Символьное право · 1440x900
адрес `apps/studio/index.html#STD-83`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-84 · Доказательство теорем · 1440x900
адрес `apps/studio/index.html#STD-84`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-85 · Причинность · 1440x900
адрес `apps/studio/index.html#STD-85`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-86 · Сложные системы · 1440x900
адрес `apps/studio/index.html#STD-86`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-87 · Астрономия · 1440x900
адрес `apps/studio/index.html#STD-87`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-88 · Земля · 1440x900
адрес `apps/studio/index.html#STD-88`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-89 · Когнитивный ИИ · 1440x900
адрес `apps/studio/index.html#STD-89`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-90 · Сжатие моделей · 1440x900
адрес `apps/studio/index.html#STD-90`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-91 · Наука о графах · 1440x900
адрес `apps/studio/index.html#STD-91`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-92 · Теория информации · 1440x900
адрес `apps/studio/index.html#STD-92`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-93 · Эконометрика · 1440x900
адрес `apps/studio/index.html#STD-93`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-94 · Лингвистика · 1440x900
адрес `apps/studio/index.html#STD-94`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-95 · Акустика · 1440x900
адрес `apps/studio/index.html#STD-95`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-96 · Геометрия зрения · 1440x900
адрес `apps/studio/index.html#STD-96`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-97 · Симуляция роботов · 1440x900
адрес `apps/studio/index.html#STD-97`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-98 · Киберзащита · 1440x900
адрес `apps/studio/index.html#STD-98`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-99 · Научные публикации · 1440x900
адрес `apps/studio/index.html#STD-99`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-100 · Фронтир · 1440x900
адрес `apps/studio/index.html#STD-100`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### ATL-01 · Веб · 1440x900
адрес `apps/studio/index.html#ATL-01`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-02 · Приложения · 1440x900
адрес `apps/studio/index.html#ATL-02`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-03 · Разработка ПО · 1440x900
адрес `apps/studio/index.html#ATL-03`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-04 · Дизайн продуктов · 1440x900
адрес `apps/studio/index.html#ATL-04`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-05 · Графический дизайн · 1440x900
адрес `apps/studio/index.html#ATL-05`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-06 · Кино · 1440x900
адрес `apps/studio/index.html#ATL-06`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-07 · Анимация · 1440x900
адрес `apps/studio/index.html#ATL-07`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-08 · Музыка · 1440x900
адрес `apps/studio/index.html#ATL-08`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-09 · Звуковой дизайн · 1440x900
адрес `apps/studio/index.html#ATL-09`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-10 · Виртуальные миры · 1440x900
адрес `apps/studio/index.html#ATL-10`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-11 · Архитектура · 1440x900
адрес `apps/studio/index.html#ATL-11`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-12 · 3D · 1440x900
адрес `apps/studio/index.html#ATL-12`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-13 · Мода · 1440x900
адрес `apps/studio/index.html#ATL-13`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-14 · Интерьер · 1440x900
адрес `apps/studio/index.html#ATL-14`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-15 · Литература · 1440x900
адрес `apps/studio/index.html#ATL-15`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-16 · Образование · 1440x900
адрес `apps/studio/index.html#ATL-16`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-17 · Научные исследования · 1440x900
адрес `apps/studio/index.html#ATL-17`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-18 · Симуляция роботов · 1440x900
адрес `apps/studio/index.html#ATL-18`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-19 · Анализ данных · 1440x900
адрес `apps/studio/index.html#ATL-19`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-20 · Бизнес-инновации · 1440x900
адрес `apps/studio/index.html#ATL-20`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-21 · Геймдизайн · 1440x900
адрес `apps/studio/index.html#ATL-21`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-22 · Интерактивные впечатления · 1440x900
адрес `apps/studio/index.html#ATL-22`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-23 · Изобретения · 1440x900
адрес `apps/studio/index.html#ATL-23`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-24 · Экспериментальное искусство · 1440x900
адрес `apps/studio/index.html#ATL-24`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### marketing · marketing · 1440x900
адрес `#/atlas/marketing`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/push/vapid` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/push/vapid` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### task-orchestrator · Task Orchestrator · 1440x900
адрес `#/atlas/task-orchestrator`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### team-roles · Team/Roles · 1440x900
адрес `#/atlas/team-roles`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### fact-atlas · fact-atlas · 1440x900
адрес `#/atlas/fact-atlas`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### browser · browser · 1440x900
адрес `#/atlas/browser`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### sources-citations · Sources/Citations · 1440x900
адрес `#/atlas/sources-citations`; группа: Экран атласа
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### cross-check-verification · Cross-check/Verification · 1440x900
адрес `#/atlas/cross-check-verification`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### film-search-movie-source-manager-film-su · film-search, movie-source-manager, film-subtitles · 1440x900
адрес `#/atlas/film-search-movie-source-manager-film-su`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### chat-history · chat-history · 1440x900
адрес `#/atlas/chat-history`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### persona-memory · persona-memory · 1440x900
адрес `#/atlas/persona-memory`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### sources-provenance · Sources/Provenance · 1440x900
адрес `#/atlas/sources-provenance`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### confidence-license · Confidence/License · 1440x900
адрес `#/atlas/confidence-license`; группа: Экран атласа
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### creative · creative · 1440x900
адрес `#/atlas/creative`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### site-factory · site-factory · 1440x900
адрес `#/atlas/site-factory`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### creative-3d-creative-video · creative:3d, creative:video · 1440x900
адрес `#/atlas/creative-3d-creative-video`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### pptx-studio-vector-pdf-studio · PPTX Studio, Vector PDF Studio · 1440x900
адрес `#/atlas/pptx-studio-vector-pdf-studio`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### image-studio · Image Studio · 1440x900
адрес `#/atlas/image-studio`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### style-style-boundaries-style-history · style, style-boundaries, style-history · 1440x900
адрес `#/atlas/style-style-boundaries-style-history`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### mail-hub-messenger-hub-calls-calls-conso · mail-hub, messenger-hub, calls, calls-console · 1440x900
адрес `#/atlas/mail-hub-messenger-hub-calls-calls-conso`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### live-translate · live-translate · 1440x900
адрес `#/atlas/live-translate`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### people-games-people-helion-social-people · people:games, people:helion-social, people:vuneo · 1440x900
адрес `#/atlas/people-games-people-helion-social-people`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### persona-hub-5-profiley-kayren-voss-adria · Persona Hub + 5 профилей (Кайрен Восс, Адриан Мерроу, Леон Ардис, Элина Вейл, Кассиен Вейр) · 1440x900
адрес `#/atlas/persona-hub-5-profiley-kayren-voss-adria`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### contacts-relationships-history-social-hu · Contacts, Relationships/History, Social Hub · 1440x900
адрес `#/atlas/contacts-relationships-history-social-hu`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### social-feed-social-profiles-social-relat · social-feed, social-profiles, social-relationships, social-studio, social-inbox, social-connections, social-permissions · 1440x900
адрес `#/atlas/social-feed-social-profiles-social-relat`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### experience-learning-baseline-evaluation- · Experience Learning, Baseline/Evaluation, Holdout, Replay, Rollback, DAY/NIGHT, Resource Governor, LoRA, Evolution History, Persona Trait Evolution · 1440x900
адрес `#/atlas/experience-learning-baseline-evaluation-`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### spaces · spaces · 1440x900
адрес `#/atlas/spaces`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### smart-home · smart-home · 1440x900
адрес `#/atlas/smart-home`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### world-countries · world:countries · 1440x900
адрес `#/atlas/world-countries`; группа: Экран атласа
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### languages-research-guides-reference · Languages, Research, Guides/Reference · 1440x900
адрес `#/atlas/languages-research-guides-reference`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### device-tv-continuity · Device/TV Continuity · 1440x900
адрес `#/atlas/device-tv-continuity`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### mini · mini · 1440x900
адрес `#/atlas/mini`; группа: Экран атласа
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### connectors-hub · connectors-hub · 1440x900
адрес `#/atlas/connectors-hub`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### presence-orb · Орб присутствия · 1440x900
адрес `#/atlas/presence-orb`; группа: Экран атласа
- **текст мельче 11px** — `—` — 20 эл.; 9px «Писатель» [small]; 9px «Креатив» [small]; 9px «Видео» [small]

### home · Главная · 390x844
адрес `#/home`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/push/vapid` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/push/vapid` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### constructor · Конструктор вселенной · 390x844
адрес `#/constructor`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### cinema · Кинотеатр · 390x844
адрес `#/cinema`; группа: Маршрут веба
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### atelier · Ателье (графика) · 390x844
адрес `#/atelier`; группа: Маршрут веба
- **консоль: ошибка** — `function%20Object()%20%7B%20[native%20code]%20%7D` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `function%20Object()%20%7B%20[native%20code]%20%7D` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### advisors · Помощник (советники) · 390x844
адрес `#/advisors`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `api/nox/morning` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `api/nox/morning` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### board · Доска · 390x844
адрес `#/board`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### chat · Резонанс (чат) · 390x844
адрес `#/chat`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### consilium · Консилиум · 390x844
адрес `#/consilium`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### music · Музыка · 390x844
адрес `#/music`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### voice · Голос · 390x844
адрес `#/voice`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### scene · Цвет сцены · миры · 390x844
адрес `#/scene`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### effects · Эффекты · 390x844
адрес `#/effects`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### widgets · Виджеты · 390x844
адрес `#/widgets`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### dispatcher · Диспетчер · 390x844
адрес `#/dispatcher`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 7 эл.; 10.4px «(удерживайте · Пробел)» [small]; 10px «Главная» [small]; 10px «Сервисы» [small]
- **пустые ссылки** — `—` — 2 шт.

### downloads · Загрузки · 390x844
адрес `#/downloads`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### training · Обучение · 390x844
адрес `#/training`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### memory · Память · 390x844
адрес `#/memory`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### hw · CPU / GPU / VRAM · 390x844
адрес `#/hw`; группа: Маршрут веба
- **консоль: ошибка** — `api/nox/morning` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `api/nox/morning` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### status · Статус NOX · 390x844
адрес `#/status`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### me · Я / Устройство · 390x844
адрес `#/me`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### editor · Редактор · 390x844
адрес `#/editor`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### search · Поиск (Ctrl+K) · 390x844
адрес `#/search`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/phase` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/self_atlas` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `api/traits` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `memory/api` — Failed to load resource: the server responded with a status of 501 (Unsupported method ('POST'))
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- …ещё 12

### favorites · Избранное · 390x844
адрес `#/favorites`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### events · События · 390x844
адрес `#/events`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### notes · Заметки · 390x844
адрес `#/notes`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### system · Система · 390x844
адрес `#/system`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/eval_top` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### projects · Проекты · 390x844
адрес `#/projects`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/eval_top` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/self_atlas` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/self_atlas` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### install · Установка · 390x844
адрес `#/install`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### books · Книги (EPUB/PDF) · 390x844
адрес `#/books`; группа: Маршрут веба
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### brain · Панели мозга (радар, PAD, сенсориум) · 390x844
адрес `#/brain`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### journal · Журнал событий · 390x844
адрес `#/journal`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### draw · Холст схем (Excalidraw) · 390x844
адрес `#/draw`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### pc · PC CONTROL (7 вкладок) · 390x844
адрес `#/pc`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### security · Безопасность (права, аудит, согласие) · 390x844
адрес `#/security`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### evidence · Граф доказательств · 390x844
адрес `#/evidence`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### release · Правда о сборке (Release Truth) · 390x844
адрес `#/release`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### code · Код-студия (спек → отряд → ревью → выкатка) · 390x844
адрес `#/code`; группа: Маршрут веба
- **консоль: ошибка** — `package.json` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400** — `package.json` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### tools · Инструменты (калькулятор, единицы, графики) · 390x844
адрес `#/tools`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### docs · Анализ документа (PDF, локально) · 390x844
адрес `#/docs`; группа: Маршрут веба
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **текст мельче 11px** — `—` — 23 эл.; 10px «локально» [span.sfb-loc]; 10.5px «Выражение» [h3]; 10.5px «Журнал» [h3]
- **пустые ссылки** — `—` — 2 шт.

### history · История, закладки, продолжить просмотр · 390x844
адрес `#/history`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 23 эл.; 10px «локально» [span.sfb-loc]; 10.5px «Выражение» [h3]; 10.5px «Журнал» [h3]
- **пустые ссылки** — `—` — 2 шт.

### studio · Дизайн: свободный холст, из текста, шаблоны и бренд (PPTX/SVG/PNG/PDF) · 390x844
адрес `#/studio`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 23 эл.; 10px «локально» [span.sfb-loc]; 10.5px «Выражение» [h3]; 10.5px «Журнал» [h3]
- **пустые ссылки** — `—` — 2 шт.

### world · Страны и языки (справочник, карта) · 390x844
адрес `#/world`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 23 эл.; 10px «локально» [span.sfb-loc]; 10.5px «Выражение» [h3]; 10.5px «Журнал» [h3]
- **пустые ссылки** — `—` — 2 шт.

### atlas · Атлас разделов (151 экран пакета) · 390x844
адрес `#/atlas`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### skills · Навыки (SkillCards) · 390x844
адрес `#/skills`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### inbox · Входящее (быстрый захват) · 390x844
адрес `#/inbox`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### research · Исследование (каркас, поиск = HOLD) · 390x844
адрес `#/research`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- …ещё 2

### legal · Юр-студия (рабочее место «дело») · 390x844
адрес `#/legal`; группа: Маршрут веба
- **консоль: ошибка** — `v7/research/status` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/research/status` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### translate · Студия переводов (субтитры, глоссарий) · 390x844
адрес `#/translate`; группа: Маршрут веба
- **консоль: ошибка** — `v7/legal/search` — Failed to load resource: the server responded with a status of 501 (Unsupported method ('POST'))
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/legal/search` — 501
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### video · Видео-студия (раскадровка, монтаж = HOLD) · 390x844
адрес `#/video`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### studios · Студии (хаб: все рабочие студии) · 390x844
адрес `#/studios`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### services · Сервисы Release 2 (FUTURE/HOLD) · 390x844
адрес `#/services`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### writer · Писатель (роли W01–W18, Book Bible, сюжет) · 390x844
адрес `#/writer`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### photo · Фото-студия (обрезка, фильтры, текст, экспорт) · 390x844
адрес `#/photo`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### architect · Архитектор · Исполнительный ИИ (ACI): A01–A32, SystemIR, журнал улучшений · 390x844
адрес `#/architect`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### nexus · Центр ролей и разделов (§13) · 390x844
адрес `#/nexus`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### roles-registry · Реестр ролей и служб (C01–C08, G0–G5, HF01–HF08) · 390x844
адрес `#/roles-registry`; группа: Маршрут веба
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### agenda · Повестка дня (топ-3, план, фокус-таймер) · 390x844
адрес `#/agenda`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### okr · Цели и OKR · 390x844
адрес `#/okr`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **текст мельче 11px** — `—` — 20 эл.; 8px «0%» [text]; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### habits · Привычки (серии и тепловая карта) · 390x844
адрес `#/habits`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### digest · Дайджест (сводка по локальным данным) · 390x844
адрес `#/digest`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### risks · Реестр рисков (матрица 5×5) · 390x844
адрес `#/risks`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### wiki · База знаний (вики с [[ссылками]]) · 390x844
адрес `#/wiki`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### decide · Сравнение решений (взвешенная матрица) · 390x844
адрес `#/decide`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### cards · Обучающие карточки (FSRS-6) · 390x844
адрес `#/cards`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### crm · Отношения (CRM лайт) · 390x844
адрес `#/crm`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### finance · Финзаметки (лайт) · 390x844
адрес `#/finance`; группа: Маршрут веба
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-sheets · Таблицы · 390x844
адрес `#/app-sheets`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-kanban · Канбан · 390x844
адрес `#/app-kanban`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-calendar · Календарь · 390x844
адрес `#/app-calendar`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/act_queue` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/act_queue` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-code · Редактор кода · 390x844
адрес `#/app-code`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-diagrams · Диаграммы · 390x844
адрес `#/app-diagrams`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-pdf · PDF · 390x844
адрес `#/app-pdf`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-reader · Читалка · 390x844
адрес `#/app-reader`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-docs · Документы · 390x844
адрес `#/app-docs`; группа: Маршрут веба
- **консоль: ошибка** — `live/signals` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `live/signals` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-sitebuilder · Конструктор сайтов · 390x844
адрес `#/app-sitebuilder`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-presentations · Презентации · 390x844
адрес `#/app-presentations`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-audio · Аудио (BeepBox) · 390x844
адрес `#/app-audio`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-game2048 · Игра 2048 · 390x844
адрес `#/app-game2048`; группа: Маршрут веба
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `https://fonts.googleapis.com/css?family=Roboto` — Failed to load resource: net::ERR_FAILED
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-compare · Сравнение двух текстов · 390x844
адрес `#/app-compare`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-rates · Курсы валют, криптовалют и нефти · 390x844
адрес `#/app-rates`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-weather · Погода и карта осадков · 390x844
адрес `#/app-weather`; группа: Маршрут веба
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### app-studios · Все студии и пространства · 390x844
адрес `#/app-studios`; группа: Маршрут веба
- **консоль: ошибка** — `https://www.cbr-xml-daily.ru/daily_json.js` — Failed to load resource: net::ERR_FAILED
- **консоль: ошибка** — `https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=30` — Failed to load resource: net::ERR_FAILED
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### settings · Настройки · 390x844
адрес `#/settings`; группа: Маршрут веба
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/health` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/health` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 19 эл.; 10px «Недавнее» [li.grp]; 10px «Команды» [li.grp]; 10px «Разделы» [li.grp]
- **пустые ссылки** — `—` — 2 шт.

### STD-01 · Музыка и звук 1/6 · 390x844
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **пустые ссылки** — `—` — 1 шт.

### STD-02 · Музыка и звук 2/6 · 390x844
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-03 · Музыка и звук 3/6 · 390x844
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **консоль: ошибка** — `https://fonts.googleapis.com/css?family=Roboto` — Failed to load resource: net::ERR_FAILED
- **пустые ссылки** — `—` — 1 шт.

### STD-04 · Музыка и звук 4/6 · 390x844
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-05 · Музыка и звук 5/6 · 390x844
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-06 · Музыка и звук 6/6 · 390x844
адрес `apps/studio/index.html#STD-01–06`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-07 · Кино и анимация 1/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-08 · Кино и анимация 2/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-09 · Кино и анимация 3/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-10 · Кино и анимация 4/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **консоль: ошибка** — `apps/whiteboard/entry.js` — Permissions policy violation: unload is not allowed in this document.
- **пустые ссылки** — `—` — 1 шт.

### STD-11 · Кино и анимация 5/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-12 · Кино и анимация 6/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-13 · Кино и анимация 7/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-14 · Кино и анимация 8/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-15 · Кино и анимация 9/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-16 · Кино и анимация 10/10 · 390x844
адрес `apps/studio/index.html#STD-07–16`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-17 · Арт, дизайн, архитектура 1/8 · 390x844
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-18 · Арт, дизайн, архитектура 2/8 · 390x844
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-19 · Арт, дизайн, архитектура 3/8 · 390x844
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-20 · Арт, дизайн, архитектура 4/8 · 390x844
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-21 · Арт, дизайн, архитектура 5/8 · 390x844
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-22 · Арт, дизайн, архитектура 6/8 · 390x844
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-23 · Арт, дизайн, архитектура 7/8 · 390x844
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-24 · Арт, дизайн, архитектура 8/8 · 390x844
адрес `apps/studio/index.html#STD-17–24`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-25 · Игры, миры, вайб-кодинг 1/8 · 390x844
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-26 · Игры, миры, вайб-кодинг 2/8 · 390x844
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-27 · Игры, миры, вайб-кодинг 3/8 · 390x844
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-28 · Игры, миры, вайб-кодинг 4/8 · 390x844
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-29 · Игры, миры, вайб-кодинг 5/8 · 390x844
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-30 · Игры, миры, вайб-кодинг 6/8 · 390x844
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-31 · Игры, миры, вайб-кодинг 7/8 · 390x844
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-32 · Игры, миры, вайб-кодинг 8/8 · 390x844
адрес `apps/studio/index.html#STD-25–32`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-33 · Литература, комиксы, личная магия, эксперимент 1/4 · 390x844
адрес `apps/studio/index.html#STD-33–36`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-34 · Литература, комиксы, личная магия, эксперимент 2/4 · 390x844
адрес `apps/studio/index.html#STD-33–36`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-35 · Литература, комиксы, личная магия, эксперимент 3/4 · 390x844
адрес `apps/studio/index.html#STD-33–36`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-36 · Литература, комиксы, личная магия, эксперимент 4/4 · 390x844
адрес `apps/studio/index.html#STD-33–36`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-37 · Фабрика мечты · 390x844
адрес `apps/studio/index.html#STD-37`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-38 · Роман · 390x844
адрес `apps/studio/index.html#STD-38`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-39 · Издательство · 390x844
адрес `apps/studio/index.html#STD-39`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-40 · Аудиокнига · 390x844
адрес `apps/studio/index.html#STD-40`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-41 · Манга · 390x844
адрес `apps/studio/index.html#STD-41`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-42 · Вебтун · 390x844
адрес `apps/studio/index.html#STD-42`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-43 · Комедия · 390x844
адрес `apps/studio/index.html#STD-43`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-44 · Абсурд · 390x844
адрес `apps/studio/index.html#STD-44`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-45 · Пародия · 390x844
адрес `apps/studio/index.html#STD-45`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-46 · Подкаст · 390x844
адрес `apps/studio/index.html#STD-46`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-47 · Дневник · 390x844
адрес `apps/studio/index.html#STD-47`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-48 · Медиасеть · 390x844
адрес `apps/studio/index.html#STD-48`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-49 · Коллекции · 390x844
адрес `apps/studio/index.html#STD-49`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-50 · Игрушки и настольные игры · 390x844
адрес `apps/studio/index.html#STD-50`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-51 · Дизайн продуктов · 390x844
адрес `apps/studio/index.html#STD-51`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-52 · Венчур · 390x844
адрес `apps/studio/index.html#STD-52`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-53 · Разведка рынка · 390x844
адрес `apps/studio/index.html#STD-53`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-54 · Интерактивный театр · 390x844
адрес `apps/studio/index.html#STD-54`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-55 · Культурная лаборатория · 390x844
адрес `apps/studio/index.html#STD-55`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-56 · Фэнтези-инженерия · 390x844
адрес `apps/studio/index.html#STD-56`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-57 · Франшиза · 390x844
адрес `apps/studio/index.html#STD-57`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-61 · Стартап · 390x844
адрес `apps/studio/index.html#STD-61`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-62 · SaaS · 390x844
адрес `apps/studio/index.html#STD-62`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-63 · Ценообразование · 390x844
адрес `apps/studio/index.html#STD-63`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-64 · Рост · 390x844
адрес `apps/studio/index.html#STD-64`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-65 · Локализация · 390x844
адрес `apps/studio/index.html#STD-65`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-66 · Юридические документы · 390x844
адрес `apps/studio/index.html#STD-66`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-67 · Гранты · 390x844
адрес `apps/studio/index.html#STD-67`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-68 · Закупки · 390x844
адрес `apps/studio/index.html#STD-68`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-69 · Питч-дек · 390x844
адрес `apps/studio/index.html#STD-69`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-70 · UX-исследование · 390x844
адрес `apps/studio/index.html#STD-70`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-71 · Автоматизация · 390x844
адрес `apps/studio/index.html#STD-71`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-72 · API-продукт · 390x844
адрес `apps/studio/index.html#STD-72`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-73 · EdTech · 390x844
адрес `apps/studio/index.html#STD-73`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-74 · Виртуальная лаборатория · 390x844
адрес `apps/studio/index.html#STD-74`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-75 · Туризм · 390x844
адрес `apps/studio/index.html#STD-75`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-76 · Гостеприимство · 390x844
адрес `apps/studio/index.html#STD-76`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-77 · Розничные операции · 390x844
адрес `apps/studio/index.html#STD-77`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-78 · Анализ данных · 390x844
адрес `apps/studio/index.html#STD-78`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-79 · Партнёрства · 390x844
адрес `apps/studio/index.html#STD-79`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-80 · Стратегия портфеля · 390x844
адрес `apps/studio/index.html#STD-80`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-81 · Математика · 390x844
адрес `apps/studio/index.html#STD-81`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-82 · Алгоритмы · 390x844
адрес `apps/studio/index.html#STD-82`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-83 · Символьное право · 390x844
адрес `apps/studio/index.html#STD-83`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-84 · Доказательство теорем · 390x844
адрес `apps/studio/index.html#STD-84`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-85 · Причинность · 390x844
адрес `apps/studio/index.html#STD-85`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-86 · Сложные системы · 390x844
адрес `apps/studio/index.html#STD-86`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-87 · Астрономия · 390x844
адрес `apps/studio/index.html#STD-87`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-88 · Земля · 390x844
адрес `apps/studio/index.html#STD-88`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-89 · Когнитивный ИИ · 390x844
адрес `apps/studio/index.html#STD-89`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-90 · Сжатие моделей · 390x844
адрес `apps/studio/index.html#STD-90`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-91 · Наука о графах · 390x844
адрес `apps/studio/index.html#STD-91`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-92 · Теория информации · 390x844
адрес `apps/studio/index.html#STD-92`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-93 · Эконометрика · 390x844
адрес `apps/studio/index.html#STD-93`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-94 · Лингвистика · 390x844
адрес `apps/studio/index.html#STD-94`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-95 · Акустика · 390x844
адрес `apps/studio/index.html#STD-95`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-96 · Геометрия зрения · 390x844
адрес `apps/studio/index.html#STD-96`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-97 · Симуляция роботов · 390x844
адрес `apps/studio/index.html#STD-97`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-98 · Киберзащита · 390x844
адрес `apps/studio/index.html#STD-98`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-99 · Научные публикации · 390x844
адрес `apps/studio/index.html#STD-99`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### STD-100 · Фронтир · 390x844
адрес `apps/studio/index.html#STD-100`; группа: Студия STD
- **пустые ссылки** — `—` — 1 шт.

### ATL-01 · Веб · 390x844
адрес `apps/studio/index.html#ATL-01`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-02 · Приложения · 390x844
адрес `apps/studio/index.html#ATL-02`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-03 · Разработка ПО · 390x844
адрес `apps/studio/index.html#ATL-03`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-04 · Дизайн продуктов · 390x844
адрес `apps/studio/index.html#ATL-04`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-05 · Графический дизайн · 390x844
адрес `apps/studio/index.html#ATL-05`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-06 · Кино · 390x844
адрес `apps/studio/index.html#ATL-06`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-07 · Анимация · 390x844
адрес `apps/studio/index.html#ATL-07`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-08 · Музыка · 390x844
адрес `apps/studio/index.html#ATL-08`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-09 · Звуковой дизайн · 390x844
адрес `apps/studio/index.html#ATL-09`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-10 · Виртуальные миры · 390x844
адрес `apps/studio/index.html#ATL-10`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-11 · Архитектура · 390x844
адрес `apps/studio/index.html#ATL-11`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-12 · 3D · 390x844
адрес `apps/studio/index.html#ATL-12`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-13 · Мода · 390x844
адрес `apps/studio/index.html#ATL-13`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-14 · Интерьер · 390x844
адрес `apps/studio/index.html#ATL-14`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-15 · Литература · 390x844
адрес `apps/studio/index.html#ATL-15`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-16 · Образование · 390x844
адрес `apps/studio/index.html#ATL-16`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-17 · Научные исследования · 390x844
адрес `apps/studio/index.html#ATL-17`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-18 · Симуляция роботов · 390x844
адрес `apps/studio/index.html#ATL-18`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-19 · Анализ данных · 390x844
адрес `apps/studio/index.html#ATL-19`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-20 · Бизнес-инновации · 390x844
адрес `apps/studio/index.html#ATL-20`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-21 · Геймдизайн · 390x844
адрес `apps/studio/index.html#ATL-21`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-22 · Интерактивные впечатления · 390x844
адрес `apps/studio/index.html#ATL-22`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-23 · Изобретения · 390x844
адрес `apps/studio/index.html#ATL-23`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### ATL-24 · Экспериментальное искусство · 390x844
адрес `apps/studio/index.html#ATL-24`; группа: Студия ATELIER
- **пустые ссылки** — `—` — 1 шт.

### marketing · marketing · 390x844
адрес `#/atlas/marketing`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **консоль: ошибка** — `v7/push/vapid` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/push/vapid` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### task-orchestrator · Task Orchestrator · 390x844
адрес `#/atlas/task-orchestrator`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### team-roles · Team/Roles · 390x844
адрес `#/atlas/team-roles`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### fact-atlas · fact-atlas · 390x844
адрес `#/atlas/fact-atlas`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### browser · browser · 390x844
адрес `#/atlas/browser`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### sources-citations · Sources/Citations · 390x844
адрес `#/atlas/sources-citations`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### cross-check-verification · Cross-check/Verification · 390x844
адрес `#/atlas/cross-check-verification`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### film-search-movie-source-manager-film-su · film-search, movie-source-manager, film-subtitles · 390x844
адрес `#/atlas/film-search-movie-source-manager-film-su`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### chat-history · chat-history · 390x844
адрес `#/atlas/chat-history`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### persona-memory · persona-memory · 390x844
адрес `#/atlas/persona-memory`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### sources-provenance · Sources/Provenance · 390x844
адрес `#/atlas/sources-provenance`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### confidence-license · Confidence/License · 390x844
адрес `#/atlas/confidence-license`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### creative · creative · 390x844
адрес `#/atlas/creative`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### site-factory · site-factory · 390x844
адрес `#/atlas/site-factory`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### creative-3d-creative-video · creative:3d, creative:video · 390x844
адрес `#/atlas/creative-3d-creative-video`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### pptx-studio-vector-pdf-studio · PPTX Studio, Vector PDF Studio · 390x844
адрес `#/atlas/pptx-studio-vector-pdf-studio`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### image-studio · Image Studio · 390x844
адрес `#/atlas/image-studio`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### style-style-boundaries-style-history · style, style-boundaries, style-history · 390x844
адрес `#/atlas/style-style-boundaries-style-history`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/mood_ui` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/mood_ui` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### mail-hub-messenger-hub-calls-calls-conso · mail-hub, messenger-hub, calls, calls-console · 390x844
адрес `#/atlas/mail-hub-messenger-hub-calls-calls-conso`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### live-translate · live-translate · 390x844
адрес `#/atlas/live-translate`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### people-games-people-helion-social-people · people:games, people:helion-social, people:vuneo · 390x844
адрес `#/atlas/people-games-people-helion-social-people`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### persona-hub-5-profiley-kayren-voss-adria · Persona Hub + 5 профилей (Кайрен Восс, Адриан Мерроу, Леон Ардис, Элина Вейл, Кассиен Вейр) · 390x844
адрес `#/atlas/persona-hub-5-profiley-kayren-voss-adria`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### contacts-relationships-history-social-hu · Contacts, Relationships/History, Social Hub · 390x844
адрес `#/atlas/contacts-relationships-history-social-hu`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### social-feed-social-profiles-social-relat · social-feed, social-profiles, social-relationships, social-studio, social-inbox, social-connections, social-permissions · 390x844
адрес `#/atlas/social-feed-social-profiles-social-relat`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### experience-learning-baseline-evaluation- · Experience Learning, Baseline/Evaluation, Holdout, Replay, Rollback, DAY/NIGHT, Resource Governor, LoRA, Evolution History, Persona Trait Evolution · 390x844
адрес `#/atlas/experience-learning-baseline-evaluation-`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### spaces · spaces · 390x844
адрес `#/atlas/spaces`; группа: Экран атласа
- **консоль: ошибка** — `v7/state/notify` — Failed to load resource: the server responded with a status of 404 (File not found)
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `v7/state/notify` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### smart-home · smart-home · 390x844
адрес `#/atlas/smart-home`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### world-countries · world:countries · 390x844
адрес `#/atlas/world-countries`; группа: Экран атласа
- **HTTP ≥400: путь без файла (API; сервера в прогоне нет)** — `presence/state` — 404
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### languages-research-guides-reference · Languages, Research, Guides/Reference · 390x844
адрес `#/atlas/languages-research-guides-reference`; группа: Экран атласа
- **консоль: ошибка** — `presence/state` — Failed to load resource: the server responded with a status of 404 (File not found)
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### device-tv-continuity · Device/TV Continuity · 390x844
адрес `#/atlas/device-tv-continuity`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### mini · mini · 390x844
адрес `#/atlas/mini`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### connectors-hub · connectors-hub · 390x844
адрес `#/atlas/connectors-hub`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

### presence-orb · Орб присутствия · 390x844
адрес `#/atlas/presence-orb`; группа: Экран атласа
- **текст мельче 11px** — `—` — 6 эл.; 10px «Главная» [small]; 10px «Сервисы» [small]; 10px «Чат» [small]
- **пустые ссылки** — `—` — 2 шт.

