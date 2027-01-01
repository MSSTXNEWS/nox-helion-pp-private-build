/* NOX · Хаб студий #/studios по ref28 (чёрный бастион, луч, линии меню сходятся к центру) + полки/плитки ref08–11 (LAYER-016, I.4): все рабочие студии ссылками (локальные, без имитаций). Серверные ограничения (HOLD) — в одном
   сворачиваемом блоке «Что ждёт сервера», а не россыпью по плиткам. Каждая плитка = реальный маршрут. */
import { root, shelves, enter, flipper, glyph, pic, AUG } from './nox-shelf.js';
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
  ['effects', 'Эффекты', 'sparkles', 'Живые шейдеры (paper-design), режимы ECO/BALANCED/MAX', '—'],
  ['app-slides', 'Слайды PPTX', 'layout-grid', 'LibreSlides: редактор презентаций в этом браузере', '—'],
  ['app-bitmappery', 'Графика со слоями', 'layout-grid', 'BitMappery: слои, кисти, маски', '—'],
  ['app-mindmap', 'Майндмап', 'layout-grid', 'Drawnix: доска, схемы и майндмапы', '—'],
  ['app-montage', 'Видеомонтаж', 'layout-grid', 'OpenReel: таймлайн и монтаж', '—']
];
const G_OF = { 'app-slides': 'docs', 'app-bitmappery': 'editor', 'app-mindmap': 'brain', 'app-montage': 'cinema', studio: 'editor', legal: 'decide', architect: 'brain', draw: 'editor', docs: 'docs', world: 'advisors', tools: 'settings', atelier: 'favorites', constructor: 'projects', effects: 'services', cinema: 'cinema' };
const PIC_OF = { 'app-slides': 'docs', 'app-bitmappery': 'photo', 'app-mindmap': 'projects', 'app-montage': 'video', writer: 'writer', photo: 'photo', video: 'video', music: 'music', studio: 'studio', translate: 'translate', legal: 'legal', architect: 'forge', code: 'code', draw: 'notes', editor: 'memory', docs: 'docs', books: 'colonnade_night', world: 'research', tools: 'forge_night', atelier: 'city_giedi', cinema: 'throne_dusk', voice: 'voice', constructor: 'ziggurat_dusk', effects: 'rings' };
const href = (id) => '#/' + (['writer', 'photo', 'video', 'music', 'translate', 'legal'].includes(id) ? 'studio/' + id : id === 'studio' ? 'studio/design' : id);
const SEC13 = NX13.filter((x) => x.kind === 'sec');
const NXG = ['projects', 'memory', 'board', 'training', 'finance', 'notes', 'decide', 'journal', 'advisors', 'status', 'books', 'dispatcher', 'favorites'];
const CSS = `.stage{position:relative;height:100%;min-height:720px;overflow:hidden}
.beam{position:absolute;left:50%;top:0;width:2px;margin-left:-1px;background:linear-gradient(transparent,#f4dcae 70%,#fff);box-shadow:0 0 18px 5px rgba(224,163,82,.45);animation:beam 5s ease-in-out infinite}
@keyframes beam{50%{opacity:.55;box-shadow:0 0 34px 10px rgba(224,163,82,.3)}}
svg.rails{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.rails path{fill:none;stroke:#ffe2b4;stroke-width:1;opacity:.5;transition:opacity .3s,stroke-width .3s}.rails path.run{stroke-dasharray:3 90;stroke-width:2.4;opacity:.95;animation:run 3.2s linear infinite}.rails path.hot{opacity:1;stroke:#ffcf87;stroke-width:2}
.rails circle{fill:#ffcf87}
@keyframes run{from{stroke-dashoffset:93}to{stroke-dashoffset:0}}
.stage>header{position:absolute;left:40px;right:130px;top:14px;height:66px;display:flex;align-items:center;justify-content:space-between;padding:0 20px}header h1{font-size:40px}
.bank{position:absolute;top:96px;bottom:202px;width:clamp(230px,21vw,340px);display:grid;grid-template-rows:repeat(4,1fr);gap:8px}.bank.l{left:40px}.bank.r{right:40px}
.t{display:block;min-height:0;grid-column:auto;grid-row:auto}.bank .t{animation:none}
.bank.l .t:nth-child(2),.bank.l .t:nth-child(3){translate:34px}.bank.r .t:nth-child(2),.bank.r .t:nth-child(3){translate:-34px}
.t:hover,.t:focus-visible{z-index:2}
.t .tile-face{height:100%}
.t .tile-face--front{flex-direction:column;align-items:flex-start;justify-content:center;gap:2px;padding:8px 58px 8px 18px}
.t .tile-face--front b{font-weight:500;font-size:18px}.t .tile-face--front small{font-size:12px;color:#ecdcc0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.t .tile-face--front .st-gl{position:absolute;right:14px;top:50%;margin-top:-20px;width:40px;height:40px;filter:drop-shadow(0 1px 6px #000)}
.t .tile-face--back{padding:6px}.t .tile-face--back img{width:100%;height:100%;object-fit:cover}
.stage>.core{position:absolute;left:50%;transform:translateX(-50%);top:96px;width:min(440px,30vw);text-align:center;pointer-events:none;padding:8px 20px 12px}
.core h2{font-size:34px;font-weight:200;letter-spacing:.06em}.core p{font-size:14px;margin-top:4px}
.shelf{position:absolute;left:40px;right:40px;bottom:10px;height:180px}
.shelf h2{font-size:18px;display:inline-block;padding:4px 18px;margin-bottom:8px}.sec h2{margin:0}
.shelf .t{height:136px;width:100%}
.shelf .tile-face--front{padding:0;gap:0;justify-content:flex-end}
.shelf .tile-face--front img{position:absolute;left:8px;right:8px;top:8px;width:calc(100% - 16px);height:84px;object-fit:cover}
.shelf .tile-face--front b{font-size:14px;padding:0 10px 14px}.shelf .tile-face--front .st-gl{right:auto;left:16px;top:16px;margin:0;width:28px;height:28px}
.shelf .tile-face--back{align-items:center;padding:10px 12px;font-size:12px}
.shelf .swiper{overflow:hidden}.shelf .swiper-slide{padding-top:4px}
.sec{padding:10px 40px}.sec .hd{display:flex;align-items:baseline;gap:18px;flex-wrap:wrap;padding:12px 18px;margin-bottom:10px}.sec .hd a{color:#ffc579}
.tiles{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));grid-auto-rows:118px;grid-auto-flow:dense;gap:8px}
.lv{padding:12px 14px;display:flex;flex-direction:column;justify-content:space-between;overflow:hidden}
.lv .st-gl{width:38px;height:38px}.lv b{font-weight:500}.lv span{font-size:12px;color:#ecdcc0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.lv.w{grid-column:span 2}.lv.big{grid-column:span 2;grid-row:span 2}.lv.big .st-gl{width:84px;height:84px}.lv.big b{font-size:22px;font-weight:300}
.lv img{position:absolute;inset:8px;width:calc(100% - 16px);height:calc(100% - 16px);object-fit:cover;opacity:.8}.lv>:not(img){position:relative}
details{margin:16px 40px 40px;padding:0 18px}summary{padding:14px 0;cursor:pointer}details ul{columns:2;column-gap:40px;list-style:none;font-size:13px;color:#ecdcc0;padding-bottom:14px}details li{break-inside:avoid;padding:3px 0}details b{color:#fff3dc;font-weight:500}
@media (max-width:900px){.stage{height:auto;min-height:0;display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:84px 10px 10px}.bank,.shelf,.stage>.core{position:static;transform:none;width:auto}.bank{display:contents}.bank .t{height:120px;translate:none!important}.rails,.beam,.core{display:none}.stage>header{left:14px;right:14px}header .q{display:none}.shelf{grid-column:1/-1;height:auto}.tiles{grid-template-columns:repeat(2,1fr)}details ul{columns:1}.sec{padding-left:12px;padding-right:12px}details{margin-left:12px;margin-right:12px}}`;
const face = (cls, body) => `<span class="tile-face tile-face--${cls} gl" ${AUG}>${body}</span>`;
const tile = ([id, n, , d], shelf) => `<a class="t tile has-back" href="${href(id)}" data-studio-tile="${id}" data-d="${d}" data-n="${n}"><span class="tile-faces">${face('front', shelf === true ? `<img src="${pic(PIC_OF[id])}" alt="" decoding="async">${glyph(G_OF[id] || id)}<b>${n}</b>` : `<b>${n}</b><small>${d}</small>${glyph(G_OF[id] || id)}`)}${face('back', shelf === true ? d : `<img src="${pic(PIC_OF[id])}" alt="" decoding="async">`)}</span></a>`;
/* ПК: каталог студий в той же готовой библиотеке; холодная гамма и свет за курсором — в адаптере (ref28) */
const library = (el) => {
  const it = (id, title) => ({ id: href(id).slice(2), title, pic: PIC_OF[id] || 'studios' });
  window.__noxShelves = { banner: { id: 'nexus', pic: 'bastion_night', title: 'Студии', text: 'Мастерские NOX; данные остаются в этом браузере. Центр ролей и разделов →' }, shelves: [
    { title: 'Основные студии', items: [...STUDIOS_7, SYS].map((x) => it(x[0], x[1])) },
    { title: 'Инструменты, документы и медиа', items: MORE_STUDIOS.map((x) => it(x[0], x[1])) },
    { title: 'Планирование, знания и жизнь', items: SEC13.map((x, i) => ({ id: x.id, title: x.label, pic: ['projects', 'memory', 'board', 'training', 'research', 'notes', 'throne', 'docs', 'consilium', 'dispatcher', 'wall', 'code', 'bridge'][i % 13] })) }
  ], notes: { title: 'Что ждёт сервера', items: [...[...STUDIOS_7, SYS].map((x) => [x[1], x[5]]), ...MORE_STUDIOS.map((x) => [x[1], x[4]]), ...SEC13.map((x) => [x.label, x.hold])].filter((r) => r[1] && r[1] !== '—') } };
  const f = document.createElement('iframe');
  f.src = './apps/home/index.html?studios'; f.title = 'Студии';
  f.style.cssText = (matchMedia('(max-width: 759px)').matches ? 'display:block;' : 'position:fixed;inset:0;z-index:55;') + 'width:100%;height:100%;border:0;background:transparent;color-scheme:dark';
  el.append(f);
  return () => f.remove();
};
export function mount(el) {
  return library(el);   // тот же движок apps/home и на телефоне
  const main = [...STUDIOS_7, SYS], holds = [...main.map((x) => [x[1], x[5]]), ...MORE_STUDIOS.map((x) => [x[1], x[4]]), ...SEC13.map((x) => [x.label, x.hold])].filter((r) => r[1] && r[1] !== '—');
  const def = ['Ядро NOX', `${main.length + MORE_STUDIOS.length} рабочих мастерских. Все линии ведут к одному ядру; данные остаются в этом браузере.`];
  const sh = root(el, CSS, `<section class="stage" aria-label="Основные студии"><i class="beam"></i><svg class="rails" aria-hidden="true"></svg>
    <header class="gl" ${AUG}><div><h1>Студии</h1></div><input type="search" class="q" placeholder="Найти студию" aria-label="Найти студию"></header>
    <div class="bank l">${main.slice(0, 4).map((x) => tile(x)).join('')}</div><div class="bank r">${main.slice(4).map((x) => tile(x)).join('')}</div>
    <div class="core gl" ${AUG} aria-live="polite"><h2></h2><p></p></div>
    <div class="shelf"><h2 class="gl" ${AUG}>Инструменты, документы и медиа</h2><div class="swiper"><div class="swiper-wrapper">${MORE_STUDIOS.map(([id, n, ic, d]) => `<div class="swiper-slide">${tile([id, n, ic, d], true)}</div>`).join('')}</div></div></div></section>
  <section class="sec" aria-label="Планирование, знания и жизнь"><div class="hd gl" ${AUG}><h2>Планирование, знания и жизнь</h2><a href="#/nexus" data-nx="nexus">Центр ролей и разделов →</a></div>
    <div class="tiles">${SEC13.map((x, i) => { const big = i === 0 || i === 6, w = !big && i % 3 === 1; return `<a class="lv gl gl-hot${big ? ' big' : w ? ' w' : ''}" ${AUG} href="#/${x.id}" data-nx="${x.id}">${big ? `<img src="${pic(i ? 'arena_night' : 'projects')}" alt="">` : ''}${glyph(NXG[i % NXG.length])}<div><b>${x.label}</b>${big || w ? `<span>${x.d}</span>` : ''}</div></a>`; }).join('')}<a class="lv w gl gl-hot" ${AUG} href="#/services">${glyph('services')}<div><b>Сервисы Release 2</b><span>пять планов без имитации результатов</span></div></a><a class="lv gl gl-hot" ${AUG} href="#/app-studios">${glyph('studios')}<div><b>Все пространства</b></div></a></div></section>
  <details class="gl" ${AUG}><summary>Что ждёт сервера · ${holds.length}</summary><ul>${holds.map(([n, h]) => `<li><b>${n}</b> — ${h}</li>`).join('')}</ul></details>`, 'bastion_dusk');
  const stage = sh.querySelector('.stage'), svg = sh.querySelector('.rails'), core = sh.querySelector('.core'), beam = sh.querySelector('.beam');
  const say = (n, d) => { core.firstElementChild.textContent = n; core.lastElementChild.textContent = d; }; say(...def);
  /* линии от каждой плитки сходятся к воротам бастиона (точка кадра 50% × 66%, кадр 16:10 в режиме cover) */
  const draw = () => {
    const R = stage.getBoundingClientRect(), W = R.width, H = R.height; if (W < 900) { svg.innerHTML = ''; return; }
    const ih = Math.max(H, W / 1.6), cx = W / 2, cy = (H - ih) / 2 + ih * .66; beam.style.height = Math.max(0, (H - ih) / 2 + ih * .6) + 'px';
    svg.innerHTML = [...sh.querySelectorAll('.bank .t')].map((t, i) => { const r = t.getBoundingClientRect(), left = t.parentElement.classList.contains('l'), x = (left ? r.right : r.left) - R.left, y = r.top + r.height / 2 - R.top, d = `M${x} ${y}H${x + (left ? 40 : -40)}L${cx + (left ? -14 : 14)} ${cy}`; return `<path data-r="${t.dataset.studioTile}" d="${d}"/><path class="run" style="animation-delay:${-i * .41}s" d="${d}"/><circle cx="${x}" cy="${y}" r="2.5"/>`; }).join('') + `<circle cx="${cx}" cy="${cy}" r="4"/>`;
  };
  const ro = new ResizeObserver(() => requestAnimationFrame(draw)); ro.observe(stage); const late = setTimeout(draw, 900);
  const over = (e) => { const t = e.target.closest?.('[data-studio-tile]'); sh.querySelectorAll('.rails .hot').forEach((p) => p.classList.remove('hot')); if (!t) return say(...def); say(t.dataset.n, t.dataset.d); sh.querySelector(`[data-r="${t.dataset.studioTile}"]`)?.classList.add('hot'); };
  sh.addEventListener('pointerover', over); sh.addEventListener('focusin', over);
  sh.querySelector('.q').addEventListener('input', (e) => { const q = e.target.value.trim().toLowerCase(); let first = null; sh.querySelectorAll('[data-studio-tile]').forEach((t) => { const ok = (t.dataset.n + ' ' + t.dataset.d).toLowerCase().includes(q); t.style.opacity = ok ? '' : '.15'; if (ok && q && !first) first = t; }); first ? say(first.dataset.n, first.dataset.d) : say(...def); });
  const off = [shelves(sh, '.shelf .swiper', { slidesPerView: 2.3, spaceBetween: 10, freeMode: true, mousewheel: { forceToAxis: true }, breakpoints: { 900: { slidesPerView: 6.4 }, 1700: { slidesPerView: 8.4 } } }), flipper(sh, '.t', 2300)];
  enter(sh, '.lv');
  return () => { off.forEach((f) => f()); ro.disconnect(); clearTimeout(late); };
}
