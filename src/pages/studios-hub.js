/* NOX · Хаб студий #/studios (LAYER-016, I.4): все рабочие студии ссылками (локальные, без имитаций). Серверные ограничения (HOLD) — в одном
   сворачиваемом блоке «Что ждёт сервера», а не россыпью по плиткам. Каждая плитка = реальный маршрут. */
import { icon } from '../icons.js';
import { NX13 } from '../nx13/catalog.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const STUDIOS_7 = [
  ['writer', 'Писатель', 'pencil', 'Книги и главы, Book Bible, сюжет, роли W01–W18', 'ЛОКАЛЬНО', 'выполнение ролей — через сервер (без него HOLD); названия ролей рабочие'],
  ['photo', 'Фото', 'photo', 'Обрезка, поворот, фильтры, текст, экспорт PNG/JPEG', 'ЛОКАЛЬНО', 'удаление фона и ИИ-апскейл — HOLD (нужны веса моделей, ⛔OWNER)'],
  ['video', 'Видео', 'movie', 'Клипы, обрезка, склейка, кадры, экспорт WebM', 'ЛОКАЛЬНО', 'MP4 и быстрый рендер — HOLD (ffmpeg, ⛔OWNER)'],
  ['music', 'Музыка', 'music', 'Плеер, плейлисты, волна, спектр, петли', 'ЛОКАЛЬНО', 'сочинение и стемы — HOLD (сервер)'],
  ['studio', 'Дизайн', 'palette', 'Свободный холст, из текста, шаблоны, бренд, PPTX/SVG/PNG/PDF', 'ЛОКАЛЬНО', 'ИИ-генерация макетов — HOLD'],
  ['translate', 'Перевод', 'language', 'Субтитры .srt/.vtt, глоссарий', 'ЛОКАЛЬНО', 'машинный перевод — HOLD до сервера'],
  ['legal', 'Юр', 'scale', 'Рабочее место «дело»: хронология, документы, чек-лист', 'ЛОКАЛЬНО', 'нормы BOE/EUR-Lex (RAG) — HOLD, без корпуса нормы не показываем']
];
export const SYS = ['architect', 'Архитектор · ACI', 'topology-star-ring-3', 'Исполнительный ИИ: карта способностей A01–A32, конструктор SystemIR, ступени эволюции, журнал улучшений', 'ЛОКАЛЬНО', 'исполнение, самодеплой, живые метрики — HOLD (⛔OWNER)'];
/* ещё работающие студии и инструменты (каждая — реальный маршрут, проверено Playwright) */
export const MORE_STUDIOS = [
  ['code', 'Код-студия', 'terminal', 'CodeMirror + diff, тесты в песочнице, zip, спецификация → критик', 'серверный запуск кода и CI — HOLD'],
  ['draw', 'Холст', 'palette', 'Excalidraw: рисование, автосохранение, экспорт, mermaid из чата', 'совместная работа — HOLD (сервер)'],
  ['editor', 'Редактор', 'edit', 'Tiptap + CodeMirror, слэш-блоки, версии, экспорт', 'ИИ-правка — HOLD (сервер)'],
  ['docs', 'Анализ документа', 'file-text', 'PDF.js: текст, поиск, OCR, sha-256, таблицы, аннотации', 'извлечение фактов (Docling) — HOLD'],
  ['books', 'Книги', 'book', 'EPUB/PDF-ридер, закладки, «продолжить», поиск по тексту', 'библиотека на сервере — HOLD'],
  ['world', 'Страны и языки', 'language', 'Карта, 250 стран, карточка страны, языки', 'население и валюты — HOLD (нет источника)'],
  ['tools', 'Инструменты', 'wand', 'Калькулятор math.js, единицы, 9 пресетов графиков, CSV', 'PPTX/PDF-шаблоны — HOLD'],
  ['atelier', 'Ателье', 'color-swatch', 'Промпт из 3 полей, словарь стилей, варианты, до/после, мудборд', 'генерация (ComfyUI) — HOLD (⛔OWNER)'],
  ['cinema', 'Кинотеатр', 'movie', 'Shaka + Media Chrome, ambilight, кино-режим, «продолжить»', 'серверная библиотека фильмов — HOLD'],
  ['voice', 'Голос', 'microphone', 'Устройства, запись, озвучка системным голосом', 'распознавание речи (STT) — HOLD (сервер)'],
  ['constructor', 'Конструктор вселенной', 'topology-star-ring-3', 'Граф litegraph + 3D-вид, JSON, «в консилиум»', 'исполнение графа — HOLD (сервер)'],
  ['effects', 'Эффекты', 'sparkles', 'Живые шейдеры (paper-design), режимы ECO/BALANCED/MAX', '—']
];
const CSS = `.sh-grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(240px,100%),1fr));margin-top:10px}
.sh-tile{margin:0!important;display:flex;flex-direction:column;gap:6px;text-decoration:none;color:inherit;min-height:44px;min-width:0}.sh-tile:focus-visible{outline:2px solid var(--nox-accent);outline-offset:2px}
.sh-tile>span:first-child{display:flex;gap:8px;align-items:center}.sh-tile b{font-size:16px}.sh-tile small.mono{margin-left:auto}.sh-hd{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.sh-hd h2,.sh-h2{font-size:16px;margin:0}
.sh-sp{margin-top:14px}.sh-b{margin-left:auto;display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:14px;border:1px solid var(--nox-line-strong);color:var(--nox-text);text-decoration:none;font:600 13px var(--nox-font-body,system-ui)}.sh-b:hover{border-color:var(--nox-accent)}.sh-b:focus-visible{outline:2px solid var(--nox-accent);outline-offset:2px}.sh-fut{opacity:.75;display:flex;flex-direction:column;gap:6px}.sh-fut>span:first-child{display:flex;gap:8px;align-items:center}.sh-fut small{margin-left:auto}
details.sh-hold{margin-top:12px}details.sh-hold summary{min-height:44px;display:flex;align-items:center;cursor:pointer;font-weight:600}details.sh-hold ul{margin:6px 0 0;padding-left:18px;display:grid;gap:4px;font-size:13px}.sh-n{margin-left:auto}
@media (max-width:759px){.sh-grid{grid-template-columns:1fr}.sh-tile{min-height:64px;padding:14px}}`;
const cssOnce = () => { if (!document.getElementById('sh-css')) { const s = document.createElement('style'); s.id = 'sh-css'; s.textContent = CSS; document.head.append(s); } };
const SEC13 = NX13.filter((x) => x.kind === 'sec');
const tile = (href, ic, n, d, st, id) => `<a class="panel sh-tile" href="${href}" data-studio-tile="${id}"><span><span aria-hidden="true">${icon(ic, 22)}</span><b>${esc(n)}</b><small class="mono">${st}</small></span><span class="dim">${esc(d)}</span></a>`;
const holdList = (rows) => rows.filter((r) => r[1] && r[1] !== '—').map(([n, h]) => `<li><b>${esc(n)}</b> — ${esc(h)}</li>`).join('');
export function mount(el) {
  cssOnce();
  const main = [...STUDIOS_7, SYS], holds = [...main.map((x) => [x[1], x[5]]), ...MORE_STUDIOS.map((x) => [x[1], x[4]])], nHold = holds.filter((r) => r[1] && r[1] !== '—').length;
  el.innerHTML = `<div class="page" role="region" aria-labelledby="shH"><div class="page-h"><h1 id="shH">Студии</h1><span class="dim">${main.length + MORE_STUDIOS.length} рабочих студий · ${SEC13.length} разделов планирования</span></div>
    <section class="panel" aria-label="Основные студии"><h2 class="sh-h2">Основные студии</h2><div class="sh-grid">${main.map(([id, n, ic, d, st]) => tile('#/studio/' + (id === 'studio' ? 'design' : id), ic, n, d, st, id)).join('')}</div></section>
    <section class="panel sh-sp" aria-label="Инструменты и медиа"><h2 class="sh-h2">Инструменты, документы и медиа</h2><div class="sh-grid">${MORE_STUDIOS.map(([id, n, ic, d]) => tile('#/' + id, ic, n, d, 'ЛОКАЛЬНО', id)).join('')}</div></section>
    <section class="panel sh-sp" aria-labelledby="shN"><div class="sh-hd"><h2 id="shN">Планирование, знания и жизнь</h2><a class="sh-b" href="#/nexus" data-nx="nexus">Центр ролей и разделов</a></div><p class="dim">Данные остаются в этом браузере.</p>
      <div class="sh-grid">${SEC13.map((x) => tile('#/' + x.id, x.icon, x.label, x.d, 'ЛОКАЛЬНО', x.id).replace('data-studio-tile', 'data-nx')).join('')}</div></section>
    <section class="panel sh-sp" aria-label="Сервисы Release 2"><div class="sh-hd"><h2>Сервисы Release 2</h2><a class="sh-b" href="#/services">Открыть (5 плиток FUTURE/HOLD)</a></div><p class="dim">Genesis Discovery Lab, Opportunity Invention Engine, VUNEO, ИИ-юрист, Impact Factory — планы без имитации результатов.</p></section>
    <details class="panel sh-hold"><summary>Что ждёт сервера · ${nHold + SEC13.length}<nox-state status="HOLD" label="HOLD" reason="серверные функции не подделываются: до подключения /v7/* кнопки показывают причину" source="WEBC-003" compact class="sh-n"></nox-state></summary>
      <ul>${holdList(holds)}${SEC13.map((x) => `<li><b>${esc(x.label)}</b> — ${esc(x.hold)}</li>`).join('')}</ul></details></div>`;
}
