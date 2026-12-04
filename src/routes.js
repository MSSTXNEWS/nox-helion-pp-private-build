/* NOX · реестр разделов (единый источник для Dock, верхнего меню, роутера и Ctrl+K).
   Каждый route достижим (orphan = 0). page: 'home'|'chat'|'settings'|'hold' — hold = честная страница-заглушка по шаблону T1–T8
   с перечнем того, что туда переносится из пакета (pkg = ID функций в NOX_WEB_REBUILD_PACKAGE.md). */
export const ROUTES = [
  { id: 'home', label: 'ГЛАВНАЯ', title: 'Главная', area: 'logo', icon: 'sun', cue: 'home', tpl: 'T2', page: 'home', pkg: 'S01' },

  /* --- нижняя пилюля, 2 ряда (B01–B11) --- */
  { id: 'constructor', label: 'КОНСТРУКТОР', title: 'Конструктор вселенной', area: 'dock', row: 1, icon: 'topology-star-ring-3', cue: 'work', tpl: 'T4', page: 'graph', pkg: 'B01,W04', next: 'litegraph (схема) + 3d-force-graph (3D-вид); исполнение графа — HOLD' },
  { id: 'cinema', label: 'КИНОТЕАТР', title: 'Кинотеатр', area: 'dock', row: 1, icon: 'movie', cue: 'media', tpl: 'T5', page: 'section', pkg: 'B02,K04', next: 'Shaka + Media Chrome, кино-режим (сцена гаснет)' },
  { id: 'atelier', label: 'АТЕЛЬЕ', title: 'Ателье (графика)', area: 'dock', row: 1, icon: 'palette', cue: 'media', tpl: 'T6', page: 'section', pkg: 'B03,A01', next: 'ComfyUI API, 3 поля промпта, варианты 2–3' },
  { id: 'advisors', label: 'ПОМОЩНИК', title: 'Помощник (советники)', area: 'dock', row: 1, icon: 'message-chatbot', cue: 'work', tpl: 'T8', page: 'section', pkg: 'B04', next: 'карточки советников + волны + журнал' },
  { id: 'board', label: 'ДОСКА', title: 'Доска', area: 'dock', row: 1, icon: 'layout-kanban', cue: 'work', tpl: 'T3', page: 'board', pkg: 'B05,W01', next: 'pragmatic-drag-and-drop; серверный move — HOLD (квитанция)' },
  { id: 'worldboard', label: 'ДОСКА МИРА', title: 'Доска мира', area: 'dock', row: 1, icon: 'topology-star-ring-3', cue: 'work', tpl: 'T4', page: 'worldboard', pkg: 'I38', next: 'объекты и связи с постоянными id, группы сворачиваются; серверное хранилище — HOLD (нужен эндпоинт)' },
  { id: 'chat', label: 'РЕЗОНАНС', title: 'Резонанс (чат)', area: 'dock', row: 1, icon: 'messages', cue: 'chat', tpl: 'T1', page: 'chat', pkg: 'B06,C01-C16' },
  { id: 'consilium', label: 'КОНСИЛИУМ', title: 'Консилиум', area: 'dock', row: 2, icon: 'users-group', cue: 'work', tpl: 'T1', page: 'consilium', pkg: 'B04,CONSILIUM', next: 'панель 2+4, живой монитор SSE, читалка справа' },
  { id: 'music', label: 'МУЗЫКА', title: 'Музыка', area: 'dock', row: 2, icon: 'music', cue: 'media', tpl: 'T5', page: 'music', pkg: 'B07,K06', next: 'WaveSurfer 8, плейлисты Dexie, спектрограмма, петли' },
  { id: 'voice', label: 'ГОЛОС', title: 'Голос', area: 'dock', row: 2, icon: 'microphone', cue: 'chat', tpl: 'T8', page: 'section', pkg: 'B08,P01', next: 'устройства плитками, push-to-talk, орб' },
  { id: 'news', label: 'НОВОСТИ', title: 'Новости (ваши источники)', area: 'dock', row: 2, icon: 'file-text', cue: 'data', tpl: 'T8', page: 'news', pkg: 'I49,W44', next: 'RSS/Atom только из источников владельца; серверный прокси /v7/feed — HOLD' },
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
  { id: 'events', label: 'СОБЫТИЯ', title: 'События', area: 'top', grp: 'R1', icon: 'bell', cue: 'data', action: 'notify', tpl: 'T7', page: 'section', pkg: 'T11,S09', next: 'лента с причиной и «отменить»', compact: true },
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
  { id: 'life', label: 'ЛИЧНОСТЬ И ПАМЯТЬ', title: 'Личность и память НОКС', area: 'palette', icon: 'user', cue: 'data', tpl: 'T4', page: 'life', pkg: 'L1,DES-LIFE', next: 'стиль, память M0-M7, состояния, инициатива, выбор специалистов; без заявлений о сознании' },
  { id: 'persona', label: 'PERSONA HUB', title: 'Persona Hub (5 профилей)', area: 'palette', icon: 'users-group', cue: 'data', tpl: 'T8', page: 'persona', pkg: '3.5.3,K1', next: 'карточки профилей; паспорта и лица — только с Диска (PERSONAS_LOCKED), HOLD' },
  { id: 'tools', label: 'ИНСТРУМЕНТЫ', title: 'Инструменты (калькулятор, единицы, графики)', area: 'palette', icon: 'scale', cue: 'work', tpl: 'T6', page: 'tools', pkg: '3.1.6,3.4.3', next: 'math.js + ECharts; PPTX/PDF-шаблоны — HOLD' },
  { id: 'docs', label: 'АНАЛИЗ ДОКУМЕНТА', title: 'Анализ документа (PDF, локально)', area: 'palette', icon: 'notes', cue: 'data', tpl: 'T6', page: 'docs', pkg: '3.2.6', next: 'PDF.js: sha, текст, поиск; факты (Docling) — HOLD' },
  { id: 'history', label: 'ИСТОРИЯ', title: 'История, закладки, продолжить просмотр', area: 'palette', icon: 'star', cue: 'data', tpl: 'T8', page: 'history', pkg: '3.3.7', next: 'Dexie + Fuse; чужие архивы — HOLD' },
  { id: 'studios', label: 'СТУДИИ', title: 'Студии (писатель, дизайнер, юрист, фото, видео, музыка, переводчик)', area: 'palette', icon: 'wand', cue: 'work', tpl: 'T6', page: 'studios', pkg: 'DES-STUDIO', next: '7 студий на готовых движках' },
  { id: 'studio-writer', label: 'ПИСАТЕЛЬ', title: 'Студия писателя (Tiptap)', area: 'palette', icon: 'edit', cue: 'work', tpl: 'T6', page: 'studios', studio: 'writer', pkg: 'DES-STUDIO-writer' },
  { id: 'studio-designer', label: 'ДИЗАЙНЕР', title: 'Студия дизайнера (Fabric)', area: 'palette', icon: 'palette', cue: 'work', tpl: 'T6', page: 'studios', studio: 'designer', pkg: 'DES-STUDIO-designer' },
  { id: 'studio-legal', label: 'ЮРИСТ', title: 'Студия юриста (поиск по источникам, .docx)', area: 'palette', icon: 'scale', cue: 'work', tpl: 'T6', page: 'studios', studio: 'legal', pkg: 'DES-STUDIO-legal' },
  { id: 'studio-photo', label: 'ФОТО-СТУДИЯ', title: 'Студия фото (Cropper)', area: 'palette', icon: 'sparkles', cue: 'work', tpl: 'T6', page: 'studios', studio: 'photo', pkg: 'DES-STUDIO-photo' },
  { id: 'studio-video', label: 'ВИДЕО-СТУДИЯ', title: 'Студия видео (WebCodecs)', area: 'palette', icon: 'movie', cue: 'work', tpl: 'T6', page: 'studios', studio: 'video', pkg: 'DES-STUDIO-video' },
  { id: 'studio-music', label: 'МУЗЫКА-СТУДИЯ', title: 'Студия музыки (WaveSurfer)', area: 'palette', icon: 'music', cue: 'work', tpl: 'T6', page: 'studios', studio: 'music', pkg: 'DES-STUDIO-music' },
  { id: 'studio-translator', label: 'ПЕРЕВОДЧИК', title: 'Студия переводчика (PDF.js + OCR)', area: 'palette', icon: 'notes', cue: 'work', tpl: 'T6', page: 'studios', studio: 'translator', pkg: 'DES-STUDIO-translator' },
  { id: 'studio', label: 'ШАБЛОНЫ', title: 'Шаблоны и бренд (резюме, карточка, пост; PPTX/SVG/PNG/PDF)', area: 'palette', icon: 'color-swatch', cue: 'work', tpl: 'T6', page: 'studio', pkg: '3.4.3', next: 'PptxGenJS + qrcode-generator; векторный PDF-студио — HOLD' },
  { id: 'world', label: 'СТРАНЫ И ЯЗЫКИ', title: 'Страны и языки (справочник, карта)', area: 'palette', icon: 'star', cue: 'data', tpl: 'T8', page: 'world', pkg: '3.7.1,3.2.4', next: 'world-atlas + ECharts + Intl; население/валюты — HOLD' },
  { id: 'atlas', label: 'АТЛАС РАЗДЕЛОВ', title: 'Атлас разделов (151 экран пакета)', area: 'palette', icon: 'list-check', cue: 'data', tpl: 'T8', page: 'atlas', pkg: 'G,ORPHAN', next: 'все разделы пакета со статусом, V1/V2, подключением' },
  { id: 'settings', label: 'НАСТРОЙКИ', title: 'Настройки', area: 'top', grp: 'R2', icon: 'settings', cue: 'settings', tpl: 'T8', page: 'settings', pkg: 'T16,S03' }
];
export const byId = (id) => ROUTES.find((r) => r.id === id);
export const TEMPLATES = {
  T1: 'Командный пункт (многоколоночный чат)', T2: 'Дашборд-сетка', T3: 'Канбан / таймлайн', T4: 'Граф / холст',
  T5: 'Медиа-плеер / полка', T6: 'Студия (полотно + инструменты)', T7: 'Консоль согласия / журнал', T8: 'Каталог карточек состояний'
};
