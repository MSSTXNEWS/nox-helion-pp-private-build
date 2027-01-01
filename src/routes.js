/* NOX · реестр разделов (единый источник для Dock, верхнего меню, роутера и Ctrl+K).
   Каждый route достижим (orphan = 0). page: 'home'|'chat'|'settings'|'hold' — hold = честная страница-заглушка по шаблону T1–T8
   с перечнем того, что туда переносится из пакета (pkg = ID функций в NOX_WEB_REBUILD_PACKAGE.md). */
import { NX13_ROUTES } from './nx13/catalog.js';
export const ROUTES = [
  { id: 'map', label: 'ВСЕ СТРАНИЦЫ', title: 'Все страницы (карта)', area: 'palette', icon: 'list-check', cue: 'data', tpl: 'T8', page: 'skel', pkg: 'MAP' },
  { id: 'p', label: 'СТРАНИЦА', title: 'Страница реестра', area: 'logo', icon: 'list-check', cue: 'data', tpl: 'T8', page: 'skel', pkg: 'MAP' },
  { id: 'home', label: 'ГЛАВНАЯ', title: 'Главная', area: 'logo', icon: 'sun', cue: 'home', tpl: 'T2', page: 'home', pkg: 'S01' },

  /* --- нижняя пилюля, 2 ряда (B01–B11) --- */
  { id: 'constructor', label: 'КОНСТРУКТОР', title: 'Конструктор вселенной', area: 'dock', row: 1, icon: 'topology-star-ring-3', cue: 'work', tpl: 'T4', page: 'graph', pkg: 'B01,W04', next: 'litegraph (схема) + 3d-force-graph (3D-вид); исполнение графа — HOLD' },
  { id: 'cinema', label: 'КИНОТЕАТР', title: 'Кинотеатр', area: 'dock', row: 1, icon: 'movie', cue: 'media', tpl: 'T5', page: 'section', pkg: 'B02,K04', next: 'Shaka + Media Chrome, кино-режим (сцена гаснет)' },
  { id: 'atelier', label: 'АТЕЛЬЕ', title: 'Ателье (графика)', area: 'dock', row: 1, icon: 'palette', cue: 'media', tpl: 'T6', page: 'section', pkg: 'B03,A01', next: 'ComfyUI API, 3 поля промпта, варианты 2–3' },
  { id: 'advisors', label: 'ПОМОЩНИК', title: 'Помощник (советники)', area: 'dock', row: 1, icon: 'message-chatbot', cue: 'work', tpl: 'T8', page: 'section', pkg: 'B04', next: 'карточки советников + волны + журнал' },
  { id: 'board', label: 'ДОСКА', title: 'Доска', area: 'dock', row: 1, icon: 'layout-kanban', cue: 'work', tpl: 'T3', page: 'board', pkg: 'B05,W01', next: 'pragmatic-drag-and-drop; серверный move — HOLD (квитанция)' },
  { id: 'chat', label: 'РЕЗОНАНС', title: 'Резонанс (чат)', area: 'dock', row: 1, icon: 'messages', cue: 'chat', tpl: 'T1', page: 'chat', pkg: 'B06,C01-C16' },
  { id: 'consilium', label: 'КОНСИЛИУМ', title: 'Консилиум', area: 'dock', row: 2, icon: 'users-group', cue: 'work', tpl: 'T1', page: 'consilium', pkg: 'B04,CONSILIUM', next: 'панель 2+4, живой монитор SSE, читалка справа' },
  { id: 'music', label: 'МУЗЫКА', title: 'Музыка', area: 'dock', row: 2, icon: 'music', cue: 'media', tpl: 'T5', page: 'music', pkg: 'B07,K06', next: 'WaveSurfer 8, плейлисты Dexie, спектрограмма, петли' },
  { id: 'voice', label: 'ГОЛОС', title: 'Голос', area: 'dock', row: 2, icon: 'microphone', cue: 'chat', tpl: 'T8', page: 'section', pkg: 'B08,P01', next: 'устройства плитками, push-to-talk, орб' },
  { id: 'scene', label: 'ЦВЕТ СЦЕНЫ', title: 'Цвет сцены · миры', area: 'dock', row: 2, icon: 'color-swatch', cue: 'settings', tpl: 'T8', page: 'settings', pkg: 'B09,G05,G06' },
  { id: 'effects', label: 'ЭФФЕКТЫ', title: 'Эффекты', area: 'dock', row: 2, icon: 'sparkles', cue: 'settings', tpl: 'T8', page: 'section', pkg: 'B10,G18', next: 'каталог cue, ECO/BALANCED/MAX плитками' },
  { id: 'widgets', label: 'ВИДЖЕТЫ', title: 'Виджеты', area: 'dock', row: 2, icon: 'layout-dashboard', cue: 'work', tpl: 'T2', page: 'widgets', pkg: 'B11', next: 'GridStack 14 подключён' },

  /* --- верхнее меню (T01–T16): слева 4 + 3, справа 5 + 4 --- */
  { id: 'dispatcher', label: 'ДИСПЕТЧЕР', title: 'Диспетчер', area: 'top', grp: 'L1', icon: 'route', cue: 'system', tpl: 'T8', page: 'section', pkg: 'T01,W05', next: 'таблица служб + <nox-state>, Cytoscape' },
  { id: 'downloads', label: 'ЗАГРУЗКИ', title: 'Загрузки', area: 'top', grp: 'L1', icon: 'download', cue: 'data', tpl: 'T7', page: 'section', pkg: 'T02,W08', next: 'карточки файлов + sha-квитанции' },
  { id: 'training', label: 'ОБУЧЕНИЕ', title: 'Обучение', area: 'top', grp: 'L1', icon: 'school', cue: 'data', tpl: 'T3', page: 'section', pkg: 'T03,E02,E03', next: 'лента событий, обучение на паузе (честно)' },
  { id: 'memory', label: 'ПАМЯТЬ', title: 'Память', area: 'top', grp: 'L1', icon: 'database', cue: 'data', tpl: 'T4', page: 'section', pkg: 'T04,K01', next: 'таблица фактов + provenance' },
  { id: 'hw', label: 'CPU/GPU/VRAM', title: 'CPU / GPU / VRAM', area: 'top', grp: 'L2', icon: 'cpu', cue: 'system', tpl: 'T2', page: 'section', pkg: 'T05,S02', next: 'uPlot/ECharts по реальной телеметрии, «н/д»', compact: true },
  { id: 'status', label: 'СТАТУС NOX', title: 'Статус NOX', area: 'top', grp: 'L2', icon: 'heart-rate-monitor', cue: 'system', tpl: 'T2', page: 'section', pkg: 'T06,S01', next: 'STATUS-секции вкладками', compact: true },
  { id: 'me', label: 'Я / УСТРОЙСТВО', title: 'Я / Устройство', area: 'top', grp: 'L2', icon: 'user', cue: 'data', tpl: 'T4', page: 'section', pkg: 'T07', next: '«Я сейчас», атлас, граф', compact: true },
  { id: 'editor', label: 'РЕДАКТОР', title: 'Редактор', area: 'top', grp: 'R1', icon: 'edit', cue: 'work', tpl: 'T6', page: 'editor', pkg: 'T08,A02', next: 'Tiptap + CodeMirror', compact: true },
  { id: 'search', label: 'ПОИСК', title: 'Поиск (Ctrl+K)', area: 'top', grp: 'R1', icon: 'search', cue: 'data', tpl: 'T8', pkg: 'T09,I03', action: 'palette', compact: true },
  { id: 'favorites', label: 'ИЗБРАННОЕ', title: 'Избранное', area: 'top', grp: 'R1', icon: 'star', cue: 'data', tpl: 'T8', page: 'section', pkg: 'T10', next: 'закрепление, drag-сортировка', compact: true },
  { id: 'events', label: 'СОБЫТИЯ', title: 'События', area: 'top', grp: 'R1', icon: 'bell', cue: 'data', tpl: 'T7', page: 'section', pkg: 'T11,S09', next: 'лента с причиной и «отменить»', compact: true },
  { id: 'notes', label: 'ЗАМЕТКИ', title: 'Заметки', area: 'top', grp: 'R1', icon: 'notes', cue: 'work', tpl: 'T6', page: 'section', pkg: 'T12', next: 'Tiptap quick-capture', compact: true },
  { id: 'system', label: 'СИСТЕМА', title: 'Система', area: 'top', grp: 'R2', icon: 'bolt', cue: 'system', tpl: 'T2', page: 'section', pkg: 'T13,S02' },
  { id: 'projects', label: 'ПРОЕКТЫ', title: 'Проекты', area: 'top', grp: 'R2', icon: 'folders', cue: 'work', tpl: 'T3', page: 'section', pkg: 'T14,W01' },
  { id: 'install', label: 'УСТАНОВКА', title: 'Установка', area: 'top', grp: 'R2', icon: 'package', cue: 'system', tpl: 'T7', page: 'section', pkg: 'T15,S06', next: 'версия, sha, откат через <nox-consent>' },
  { id: 'books', label: 'КНИГИ', title: 'Книги (EPUB/PDF)', area: 'palette', icon: 'book', cue: 'data', tpl: 'T5', page: 'books', pkg: '3.3.5', next: 'epub.js + PDF.js + Dexie' },
  { id: 'brain', label: 'ПАНЕЛИ МОЗГА', title: 'Панели мозга (радар, PAD, сенсориум)', area: 'palette', icon: 'brain', cue: 'data', tpl: 'T2', page: 'brain', pkg: '3.5.2,3.5.4,3.8.2', next: 'ECharts, только от данных' },
  { id: 'journal', label: 'ЖУРНАЛ СОБЫТИЙ', title: 'Журнал событий', area: 'palette', icon: 'bell', cue: 'data', tpl: 'T7', page: 'section', pkg: 'T11,S09', next: 'лента с причиной и «отменить»' },
  { id: 'draw', label: 'ХОЛСТ', title: 'Холст схем (Excalidraw)', area: 'palette', icon: 'wand', cue: 'work', tpl: 'T6', page: 'draw', pkg: '3.4.2', next: 'Excalidraw + Dexie' },
  { id: 'pc', hub: 'pc', label: 'PC CONTROL', title: 'PC CONTROL (7 вкладок)', area: 'palette', icon: 'terminal', cue: 'system', tpl: 'T7', page: 'hubs', pkg: '3.8.4', next: 'NOX Companion (HOLD, честно)' },
  { id: 'security', hub: 'security', label: 'БЕЗОПАСНОСТЬ', title: 'Безопасность (права, аудит, согласие)', area: 'palette', icon: 'lock', cue: 'system', tpl: 'T7', page: 'hubs', pkg: '3.8.5', next: 'локальный журнал согласий + HOLD серверных частей' },
  { id: 'evidence', hub: 'evidence', label: 'ДОКАЗАТЕЛЬСТВА', title: 'Граф доказательств', area: 'palette', icon: 'topology-star-ring-3', cue: 'data', tpl: 'T4', page: 'hubs', pkg: '3.3.3', next: 'Cytoscape только от данных' },
  { id: 'release', hub: 'release', label: 'ПРАВДА О СБОРКЕ', title: 'Правда о сборке (Release Truth)', area: 'palette', icon: 'scale', cue: 'system', tpl: 'T7', page: 'hubs', pkg: '3.8.8', next: 'sha, проверено/не проверено, матрица 10+10+10' },
  { id: 'code', label: 'КОД-СТУДИЯ', title: 'Код-студия (спек → отряд → ревью → выкатка)', area: 'palette', icon: 'terminal', cue: 'work', tpl: 'T6', page: 'code', pkg: 'CODE,A02', next: 'CodeMirror 6 + merge; спек/отряд/критик/тесты/vibe-ship' },
  { id: 'persona', label: 'PERSONA HUB', title: 'Persona Hub (5 профилей)', area: 'palette', icon: 'users-group', cue: 'data', tpl: 'T8', page: 'persona', pkg: '3.5.3,K1', next: 'карточки профилей; паспорта и лица — только с Диска (PERSONAS_LOCKED), HOLD' },
  { id: 'tools', label: 'ИНСТРУМЕНТЫ', title: 'Инструменты (калькулятор, единицы, графики)', area: 'palette', icon: 'scale', cue: 'work', tpl: 'T6', page: 'tools', pkg: '3.1.6,3.4.3', next: 'math.js + ECharts; PPTX/PDF-шаблоны — HOLD' },
  { id: 'docs', label: 'АНАЛИЗ ДОКУМЕНТА', title: 'Анализ документа (PDF, локально)', area: 'palette', icon: 'notes', cue: 'data', tpl: 'T6', page: 'docs', pkg: '3.2.6', next: 'PDF.js: sha, текст, поиск; факты (Docling) — HOLD' },
  { id: 'history', label: 'ИСТОРИЯ', title: 'История, закладки, продолжить просмотр', area: 'palette', icon: 'star', cue: 'data', tpl: 'T8', page: 'history', pkg: '3.3.7', next: 'Dexie + Fuse; чужие архивы — HOLD' },
  { id: 'studio', label: 'ДИЗАЙН', title: 'Дизайн: свободный холст, из текста, шаблоны и бренд (PPTX/SVG/PNG/PDF)', area: 'palette', icon: 'color-swatch', cue: 'work', tpl: 'T6', page: 'studio', pkg: '3.4.3', next: 'PptxGenJS + qrcode-generator; векторный PDF-студио — HOLD' },
  { id: 'world', label: 'СТРАНЫ И ЯЗЫКИ', title: 'Страны и языки (справочник, карта)', area: 'palette', icon: 'star', cue: 'data', tpl: 'T8', page: 'world', pkg: '3.7.1,3.2.4', next: 'world-atlas + ECharts + Intl; население/валюты — HOLD' },
  { id: 'atlas', label: 'АТЛАС РАЗДЕЛОВ', title: 'Атлас разделов (151 экран пакета)', area: 'palette', icon: 'list-check', cue: 'data', tpl: 'T8', page: 'atlas', pkg: 'G,ORPHAN', next: 'все разделы пакета со статусом, V1/V2, подключением' },
  { id: 'skills', label: 'НАВЫКИ', title: 'Навыки (SkillCards)', area: 'palette', icon: 'list-check', cue: 'work', tpl: 'T8', page: 'section', pkg: 'W8-19', next: 'реестр навыков: вход · шаги · критерий · провенанс' },
  { id: 'inbox', label: 'ВХОДЯЩЕЕ', title: 'Входящее (быстрый захват)', area: 'palette', icon: 'notes', cue: 'work', tpl: 'T3', page: 'section', pkg: 'W8-40,W8-68', next: 'Ctrl+Shift+Space: захват → заметка / задача / проект / память' },
  { id: 'research', label: 'ИССЛЕДОВАНИЕ', title: 'Исследование (каркас, поиск = HOLD)', area: 'palette', icon: 'search', cue: 'data', tpl: 'T6', page: 'section', pkg: 'W8-20', next: 'план вопросов, проверка опоры [S#]; серверный поиск — HOLD' },
  { id: 'legal', label: 'ЮР-СТУДИЯ', title: 'Юр-студия (рабочее место «дело»)', area: 'palette', icon: 'scale', cue: 'work', tpl: 'T6', page: 'section', pkg: 'W8-46', next: 'хронология, документы, чек-лист; нормы — только из корпуса (HOLD)' },
  { id: 'translate', label: 'ПЕРЕВОДЫ', title: 'Студия переводов (субтитры, глоссарий)', area: 'palette', icon: 'language', cue: 'work', tpl: 'T6', page: 'translate', pkg: 'LAYER-016', next: 'перевод субтитров .srt/.vtt; машинный перевод — HOLD до сервера' },
  { id: 'video', label: 'ВИДЕО', title: 'Видео-студия (раскадровка, монтаж = HOLD)', area: 'palette', icon: 'movie', cue: 'work', tpl: 'T6', page: 'video', pkg: 'LAYER-016', next: 'просмотр и кадры локально; рендер/монтаж (ffmpeg) — HOLD, решение владельца' },
  /* --- D-A g1: хаб студий и студии (§9.2.1); пути ТЗ #/studio/<x> → алиасы в router.js --- */
  { id: 'studios', label: 'СТУДИИ', title: 'Студии (хаб: все рабочие студии)', area: 'dock', row: 1, icon: 'layout-grid', cue: 'work', tpl: 'T8', page: 'studios-hub', pkg: 'LAYER-016,ST22', next: '7 плиток студий + 5 плиток Release 2 (FUTURE/HOLD, без имитации)' },
  { id: 'services', label: 'СЕРВИСЫ R2', title: 'Сервисы Release 2 (FUTURE/HOLD)', area: 'palette', icon: 'sparkles', cue: 'work', tpl: 'T8', page: 'services', pkg: 'WEBC-003,9.2.1', next: '5 плиток: Genesis, Opportunity, VUNEO, ИИ-юрист, Impact Factory; условия снятия HOLD' },
  { id: 'writer', label: 'ПИСАТЕЛЬ', title: 'Писатель (роли W01–W18, Book Bible, сюжет)', area: 'palette', icon: 'pencil', cue: 'work', tpl: 'T6', page: 'editor', pkg: 'ST22-WRI', next: 'режим Писатель Редактора; роли W01–W18 (рабочие названия)' },
  { id: 'photo', label: 'ФОТО', title: 'Фото-студия (обрезка, фильтры, текст, экспорт)', area: 'palette', icon: 'photo', cue: 'media', tpl: 'T6', page: 'photo', pkg: 'ST22-PHO', next: 'Cropper.js + Konva + pica (MIT); удаление фона/апскейл ИИ — HOLD' },
  { id: 'architect', label: 'АРХИТЕКТОР', title: 'Архитектор · Исполнительный ИИ (ACI): A01–A32, SystemIR, журнал улучшений', area: 'palette', icon: 'topology-star-ring-3', cue: 'work', tpl: 'T6', page: 'architect', pkg: 'CAN-ACI,OPUS-ACI-01..05', next: 'карта A01–A32, конструктор SystemIR, ступени, журнал; исполнение/самодеплой — HOLD ⛔OWNER' },
  /* §13: новые роли и разделы (ROLE-NEW-xx / SEC-NEW-xx), каталог — src/nx13/catalog.js */
  ...NX13_ROUTES,
  /* встроенные готовые приложения из ./apps/<id>/ (открываются из каталога «Студии»; адаптер pages/app.js) */
  { id: 'app-sheets', label: 'ТАБЛИЦЫ', title: 'Таблицы', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'x-data-spreadsheet 1.1.9 (MIT)' },
  { id: 'app-kanban', label: 'КАНБАН', title: 'Канбан', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'jkanban 1.3.1 (Apache-2.0)' },
  { id: 'app-calendar', label: 'КАЛЕНДАРЬ', title: 'Календарь', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'FullCalendar 6 (MIT)' },
  { id: 'app-code', label: 'РЕДАКТОР КОДА', title: 'Редактор кода', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'monaco-editor 0.58.0 (MIT)' },
  { id: 'app-diagrams', label: 'ДИАГРАММЫ', title: 'Диаграммы', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'mermaid (MIT), версия не зафиксирована' },
  { id: 'app-pdf', label: 'PDF', title: 'PDF', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'pdf.js 6.5.438 (Apache-2.0)' },
  { id: 'app-reader', label: 'ЧИТАЛКА', title: 'Читалка', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'epub.js (BSD-2-Clause, LICENSE в копии нет)' },
  { id: 'app-docs', label: 'ДОКУМЕНТЫ', title: 'Документы', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'tiptap (MIT), версия не зафиксирована' },
  { id: 'app-sitebuilder', label: 'САЙТЫ', title: 'Конструктор сайтов', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'GrapesJS 0.23.9 (BSD-3-Clause)' },
  { id: 'app-presentations', label: 'ПРЕЗЕНТАЦИИ', title: 'Презентации', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'reveal.js 6.0.2 (MIT)' },
  { id: 'app-slides', label: 'СЛАЙДЫ', title: 'Слайды (PPTX)', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'LibreSlides (MIT)' },
  { id: 'app-bitmappery', label: 'ГРАФИКА', title: 'Графика со слоями', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'BitMappery (MIT)' },
  { id: 'app-mindmap', label: 'МАЙНДМАП', title: 'Доска и майндмап', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'Drawnix (MIT)' },
  { id: 'app-montage', label: 'МОНТАЖ', title: 'Видеомонтаж', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'OpenReel (MIT)' },
  { id: 'app-audio', label: 'АУДИО', title: 'Аудио (BeepBox)', area: 'apps', icon: 'layout-grid', cue: 'media', page: 'app', next: 'BeepBox 3.0.13 (MIT)' },
  { id: 'app-game2048', label: '2048', title: 'Игра 2048', area: 'apps', icon: 'layout-grid', cue: 'media', page: 'app', next: '2048 (MIT), статика' },
  { id: 'app-anchors', label: 'ЦИТАТЫ', title: 'Документ и цитаты', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'pdf.js + якоря TextQuote/TextPosition' },
  { id: 'app-compare', label: 'СРАВНЕНИЕ', title: 'Сравнение двух текстов', area: 'apps', icon: 'layout-grid', cue: 'work', page: 'app', next: 'jsdiff + diff2html' },
  { id: 'app-rates', label: 'КУРСЫ', title: 'Курсы валют, криптовалют и нефти', area: 'apps', icon: 'layout-grid', cue: 'data', page: 'app', next: 'lightweight-charts' },
  { id: 'app-news', label: 'НОВОСТИ', title: 'Новости из своих лент', area: 'apps', icon: 'layout-grid', cue: 'data', page: 'app', next: 'rss-parser' },
  { id: 'app-translate', label: 'ПЕРЕВОД', title: 'Перевод текста (русский и английский на устройстве)', area: 'apps', icon: 'language', cue: 'work', page: 'app', next: 'Bergamot, модели Mozilla' },
  { id: 'app-weather', label: 'ПОГОДА', title: 'Погода и карта осадков', area: 'apps', icon: 'layout-grid', cue: 'data', page: 'app', next: 'Leaflet + Open-Meteo + RainViewer' },
  { id: 'app-studios', label: 'ВСЕ СТУДИИ', title: 'Все студии и пространства', area: 'apps', icon: 'layout-grid', cue: 'data', page: 'app', next: 'редакторы NOX' },
  { id: 'settings', label: 'НАСТРОЙКИ', title: 'Настройки', area: 'top', grp: 'R2', icon: 'settings', cue: 'settings', tpl: 'T8', page: 'settings', pkg: 'T16,S03' }
];
/* личности на паузе и в интерфейсе не показываются */
ROUTES.splice(ROUTES.findIndex((r) => r.id === 'persona'), 1);
export const byId = (id) => ROUTES.find((r) => r.id === id);
export const TEMPLATES = {
  T1: 'Командный пункт (многоколоночный чат)', T2: 'Дашборд-сетка', T3: 'Канбан / таймлайн', T4: 'Граф / холст',
  T5: 'Медиа-плеер / полка', T6: 'Студия (полотно + инструменты)', T7: 'Консоль согласия / журнал', T8: 'Каталог карточек состояний'
};
