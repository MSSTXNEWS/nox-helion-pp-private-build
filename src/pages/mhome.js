/* NOX · телефонная главная по ref25 (график, кольца) и ref07 (живые плитки): плитки Tilefolio, кольца glass-kit, стекло src/glass.css + augmented-ui.
   Значки и палитра — свои (nox-kit.js). Только настоящие данные этого браузера. Вызывается из home.js: mountFeed(узел .home, данные). */
import { C, G, glyph } from './nox-kit.js';
import { byId } from '../routes.js';
import { showMenu } from '../canon.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pix = (shot, big) => `./vendor/pics/${big ? '' : 't/'}${shot}.webp`;
// [маршрут, название, размер s 1×1 | m 2×2 | w 4×2, цвет, что внутри, кадры]
const TILES = [
  ['Разум', [['chat', 'Резонанс', 'w', 'basalt', 'Разговор с NOX', ['throne', 'spire_night']], ['voice', 'Голос', 'm', 'blood', 'Говорить и слушать', ['voice', 'gate_night']], ['memory', 'Память', 's', 'graphite'], ['consilium', 'Консилиум', 's', 'ember'], ['dispatcher', 'Диспетчер', 's', 'bronze'], ['status', 'Статус', 's', 'ash']]],
  ['Работа', [['board', 'Доска', 'm', 'amber', 'Задачи по колонкам', ['board', 'canyon_night']], ['notes', 'Заметки', 'm', 'sand', 'Мысли и дела', ['notes', 'wall']], ['projects', 'Проекты', 'w', 'bronze', 'Папки с вашей работой', ['bastion_dusk', 'forge']], ['code', 'Код', 's', 'graphite'], ['editor', 'Редактор', 's', 'ash'], ['journal', 'Журнал', 's', 'blood'], ['training', 'Учёба', 's', 'amber']]],
  ['Творчество', [['services', 'Сервисы', 'm', 'ember', 'Все службы NOX', ['spire', 'city_giedi']], ['studios', 'Студии', 'm', 'bronze', 'Мастерские', ['studios', 'forge_night']], ['music', 'Музыка', 's', 'blood'], ['writer', 'Писатель', 's', 'sand'], ['photo', 'Фото', 's', 'ash'], ['translate', 'Переводы', 's', 'ember'], ['cinema', 'Кинотеатр', 'w', 'graphite', 'Открыть своё видео', ['arena_night', 'bastion_night']]]]
];
const CSS = `.home.nxm-on{display:block!important;padding:0!important;margin:0!important;width:100%!important;min-width:0;max-width:100vw;transform:none!important;background:none!important}.home.nxm-on>:not(.nxm){display:none!important}
/* пейзаж фоном (свой кадр), поверх него стекло src/glass.css; сверху тот же кино-слайдер, что на ПК (apps/home?hero) */
body:has(.home.nxm-on){background:linear-gradient(rgba(10,7,5,.5),rgba(10,7,5,.78)),#0b0807 url(./vendor/pics/spire.webp) 50% 0/cover fixed!important}
body:has(.home.nxm-on) :is(#app,#view,main,.app,.shell){background:transparent!important}
body:has(.home.nxm-on)::before,body:has(.home.nxm-on)::after,body:has(.home.nxm-on) #view::before,body:has(.home.nxm-on) #view::after{display:none!important}
body:has(.home.nxm-on) nox-topbar{background:transparent}
.nxm{position:relative;color:#f6ead6;font-family:var(--nox-font,system-ui),sans-serif;padding:8px 10px 28px;display:flex;flex-direction:column;gap:9px}
.nxm a{color:inherit;text-decoration:none}
.nxm .gl{--aug-tl:18px;--aug-br:18px;--aug-tr:18px;--aug-bl:18px}
.nxm-hero{display:block;width:100%;height:min(520px,60vh);min-height:340px;flex:none;border:0;border-radius:18px;background:#0a0807}
.nxm-bar{display:flex;align-items:center;justify-content:space-between;gap:10px}
.nxm-hi{padding:4px 8px;min-width:0;text-shadow:0 2px 10px #000,0 0 14px #000}
.nxm-hi time{display:block;font:200 40px/1 var(--nox-font,system-ui),sans-serif;letter-spacing:.02em}
.nxm-hi p{margin:2px 0 0;font-size:15px}
.nxm-go{display:flex;gap:8px}.nxm-go :is(button){box-sizing:border-box;cursor:pointer;height:46px;display:flex;align-items:center;justify-content:center;margin:0;padding:0;border:0;font:700 15px var(--nox-font,system-ui),sans-serif;color:#ffe3bd}
.nxm-go button{width:46px;flex:none}.nxm-go svg{width:22px;height:22px}
.nxm-chart{padding:12px 16px 10px}.nxm-chart h2,.nxm-g>h2{margin:0;font:600 11px system-ui;letter-spacing:.22em;text-transform:uppercase;color:#f0cf9c;text-shadow:0 1px 4px #000,0 0 10px #000}
.nxm-u{height:96px;margin-top:6px;min-width:0}.nxm-u .u-wrap{margin:0}.nxm-load{padding:12px 16px 10px}.nxm-load h2{margin:0;font:600 11px system-ui;letter-spacing:.22em;text-transform:uppercase;color:#f0cf9c}.nxm-load small{font-size:12px}
.nxm-chart b{display:block;font:200 34px/1.2 var(--nox-font,system-ui),sans-serif}.nxm-chart small{font-size:12px}
.nxm-duo{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.nxm-duo>*{display:flex;align-items:center;gap:10px;padding:12px;min-width:0}
.nxm-day{display:flex;align-items:center;gap:16px;padding:14px 16px}.nxm .nxm-day .g-ring{--size:96px;--_c:#c8553d;mask:radial-gradient(closest-side,#0000 calc(100% - 10px),#000 calc(100% - 9px));-webkit-mask:radial-gradient(closest-side,#0000 calc(100% - 10px),#000 calc(100% - 9px))}.nxm .nxm-day b{font-size:20px;font-weight:300}
.nxm .g-ring{--size:58px;--w:5px;--_c:#e8a254;background:conic-gradient(var(--_c) calc(var(--v)*1%),#ffffff1c 0);-webkit-mask:radial-gradient(closest-side,#0000 calc(100% - 6px),#000 calc(100% - 5px));mask:radial-gradient(closest-side,#0000 calc(100% - 6px),#000 calc(100% - 5px))}
.nxm .g-ring::before{display:none}.nxm-ringbox{position:relative;flex:none}.nxm-ringbox b{position:absolute;inset:0;display:grid;place-items:center;font-size:13px}
.nxm .g-kpi{gap:2px}.nxm .g-kpi__label{color:#f6ead6;font-size:14px;font-weight:600}.nxm .g-kpi__meta{color:#e0c7a4;font-size:12px}
.nxm-g>h2{margin:8px 4px 8px}
.nxm .tiles-grid{--tile-unit:calc((min(100vw,759px) - 41px)/4);--ease-out:cubic-bezier(.2,.9,.25,1);display:grid;grid-template-columns:repeat(4,minmax(0,1fr));grid-auto-rows:var(--tile-unit);grid-auto-flow:row dense;gap:7px}
.nxm a.tile{display:block}
.nxm .tile-face--back{flex-direction:column;justify-content:flex-end}
.nxm .tile-face>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.nxm .tile-face--back b{position:relative;font:200 30px/1.1 var(--nox-font,system-ui),sans-serif;text-shadow:0 2px 10px #000}.nxm .tile-subtitle{position:relative;font-size:13px;text-shadow:0 1px 6px #000,0 0 10px #000}
.nxm .tile-label{text-shadow:0 1px 4px #000,0 0 8px #000;pointer-events:none}
.nxm .tile--small .tile-label{position:absolute;width:auto;height:auto;left:2px;right:2px;bottom:5px;clip-path:none;justify-content:center;font-size:10px}
.nxm .tile--small .tile-face--front{padding-bottom:12px}
.nxm .st-gl{position:relative;z-index:1;width:46%;height:46%;max-width:56px;max-height:56px;overflow:visible;color:#ffd596;filter:drop-shadow(0 0 8px #e8a254aa) drop-shadow(0 1px 3px #000)}
.nxm .g-spin,.nxm .g-rev{transform-origin:24px 24px;animation:mhSpin 9s linear infinite}.nxm .g-rev{animation-direction:reverse}@keyframes mhSpin{to{rotate:360deg}}
.nxm .g-pulse{transform-origin:24px 24px;animation:mhPulse 2.6s ease-in-out infinite}@keyframes mhPulse{50%{opacity:.45;transform:scale(.86)}}
.nxm .g-dash{stroke-dasharray:14 4;animation:mhDash 2.4s linear infinite}@keyframes mhDash{to{stroke-dashoffset:-36}}
.nxm .g-eq{transform-origin:24px 24px;animation:mhEq 1.1s ease-in-out infinite alternate}@keyframes mhEq{to{transform:scaleY(.55)}}
@media(prefers-reduced-motion:reduce){.nxm *{animation:none!important;transition:none!important}}`;
const SHEETS = ['./vendor/uplot/uPlot.min.css', './vendor/augmented-ui/augmented-ui.min.css', './src/glass.css', './vendor/ready/tilefolio/nox-tiles.css', './vendor/ready/glass-kit/nox-kpi.css'];
const GL = 'data-augmented-ui="tl-round tr-round br-round bl-round border"'; /* ref25: плавные углы */

const ring = (p, label) => `<div class="nxm-ringbox" role="img" aria-label="${label}"><div class="g-ring" style="--v:${p == null ? 0 : Math.max(1, p * 100).toFixed(1)}"></div><b>${p == null ? '—' : p > 0 && p < .01 ? '<1%' : Math.round(p * 100) + '%'}</b></div>`;
const kpi = (label, meta) => `<div class="g-kpi"><span class="g-kpi__label">${label}</span><span class="g-kpi__meta">${meta}</span></div>`;

function chart(days) {
  return `<div class="gl nxm-chart" ${GL}><h2>Две недели</h2>${days ? `<b>${days.reduce((a, b) => a + b, 0)}</b><small>записей за 14 суток</small><div class="nxm-u" data-u="days"></div>` : '<small>Нет данных: диалоги, заметки и записи появятся здесь.</small>'}</div>`;
}
/* настоящее время загрузки файлов этой вкладки (Performance API) — график есть и на пустом браузере */
const loads = () => performance.getEntriesByType('resource').map((e) => Math.round(e.duration)).filter((v) => v > 0).slice(-32);
async function plots(root, days) {
  const { default: U } = await import('../../vendor/uplot/uPlot.esm.js'); if (!root.isConnected) return [];
  const made = [], make = (key, ys, color, fill, bars) => { const host = root.querySelector(`[data-u="${key}"]`); if (!host || !ys.length) return; made.push(new U({ width: host.clientWidth || 320, height: 96, legend: { show: false }, cursor: { show: false }, scales: { x: { time: false }, y: { range: (u, a, b) => [0, b || 1] } }, axes: [{ show: false }, { show: false }], series: [{}, { stroke: color, width: 2, fill, points: { show: false }, paths: bars ? U.paths.bars({ size: [.6, 12], radius: .4 }) : U.paths.spline() }] }, [ys.map((_, i) => i), ys], host)); };
  if (days) make('days', days, '#f3c77a', 'rgba(232,162,84,.28)');
  const L = loads(); make('load', L, '#c8553d', 'rgba(200,85,61,.75)', true); const t = root.querySelector('[data-load]'); if (t) t.textContent = L.length ? `файлов: ${L.length} · самый долгий ${Math.max(...L)} мс` : 'Нет данных';
  return made;
}

export function mountFeed(home, { data, extra = Promise.resolve({}), greet = 'Здравствуйте', name = 'Создатель' } = {}) {
  if (!home) return;
  if (!document.getElementById('nxm-css')) {
    for (const href of SHEETS) if (!document.querySelector(`link[href="${href}"]`)) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; document.head.append(l); }
    const s = document.createElement('style'); s.id = 'nxm-css'; s.textContent = CSS; document.head.append(s);
  }
  const d = data || { recent: [], days: null };
  let i = 0;
  const count = { chat: [d.threads, d.lastThread || 'диалогов'], notes: [d.notes, d.lastNote || 'заметок'], dispatcher: [d.journal, 'записей журнала'] };
  const CLS = { s: 'tile--small', m: 'tile--medium', w: 'tile--wide' };
  const tile = ([id, t, size, c, text, shots]) => {
    if (!byId(id)) return '';
    const n = i++, big = size !== 's';
    const front = `<span class="tile-face tile-face--front">${big && n % 2 === 0 ? `<img src="${pix(shots[0], size === 'w')}" alt="" decoding="async">` : ''}${glyph(id)}</span>`;
    const back = big ? `<span class="tile-face tile-face--back"><img src="${pix(shots[n % 2 ? 0 : 1], size === 'w')}" alt="" decoding="async"><b data-n="${id}">${count[id]?.[0] || ''}</b><span class="tile-subtitle">${esc(count[id]?.[0] ? count[id][1] : text)}</span></span>` : '';
    return `<a data-noart class="gl gl-hot tile ${CLS[size]}${big ? ' has-back' : ''}" ${GL} style="--i:${n}" href="#/${id}" data-tile="${id}" aria-label="${t}"><span class="tile-faces">${front}${back}</span><span class="tile-label"><span class="tile-title">${t}</span></span></a>`;
  };
  const last = d.recent[0];
  const root = document.createElement('div'); root.className = 'nxm'; root.setAttribute('data-noart', '');
  root.innerHTML = `<iframe class="nxm-hero" src="./apps/home/index.html?hero" title="Разделы NOX"></iframe><div class="nxm-bar"><div class="nxm-hi"><time></time><p>${esc(greet)}, ${esc(name)}</p></div><div class="nxm-go"><button class="gl gl-hot" ${GL} type="button" data-do="search" aria-label="Поиск"><svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="20" cy="20" r="12" fill="none" stroke="currentColor" stroke-width="3.4"/><path d="M29 29l12 12" stroke="currentColor" stroke-width="4"/></svg></button><button class="gl gl-hot" ${GL} type="button" data-do="menu" aria-label="Все разделы"><svg viewBox="0 0 48 48" aria-hidden="true">${G.widgets}</svg></button></div></div>
  ${chart(d.days)}
  <div class="gl nxm-day" ${GL}><div class="nxm-ringbox" role="img" aria-label="Прошло суток"><div class="g-ring" data-day></div><b data-dayp></b></div><div class="g-kpi"><span class="g-kpi__label">Сутки</span><span class="g-kpi__meta" data-dayt></span></div></div>
  <div class="nxm-duo"><div class="gl" ${GL} data-box="st">${ring(null, 'Хранилище: нет данных')}${kpi('Хранилище', 'Нет данных')}</div>
  <a class="gl gl-hot" ${GL} href="#/${last ? last.id : 'history'}">${ring(last ? 1 : null, 'Последний раздел')}${kpi(last ? esc(last.title) : 'Продолжить', last ? last.ago : 'история пуста')}</a></div>
  <div class="gl nxm-load" ${GL}><h2>Загрузка файлов</h2><small data-load></small><div class="nxm-u" data-u="load"></div></div>
  ${TILES.map(([g, list]) => `<div class="nxm-g" role="group" aria-label="${g}"><h2>${g}</h2><div class="tiles-grid">${list.map(tile).join('')}</div></div>`).join('')}`;
  root.querySelectorAll('section,div,a,button').forEach((e) => e.setAttribute('data-noart', ''));
  home.classList.add('nxm-on'); home.prepend(root);
  const tick = () => { const n = new Date(), t = root.querySelector('time'); t.textContent = n.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
    const m = n.getHours() * 60 + n.getMinutes(), left = 1440 - m, p = m / 14.4; root.querySelector('[data-day]').style.setProperty('--v', Math.max(1, p).toFixed(1)); root.querySelector('[data-dayp]').textContent = Math.floor(p) + '%'; root.querySelector('[data-dayt]').textContent = `до полуночи ${Math.floor(left / 60)} ч ${left % 60} мин · ${n.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' })}`; };
  let graphs = []; plots(root, d.days).then((g) => (graphs = g)).catch(() => {});
  tick();
  navigator.storage?.estimate?.().then((e) => { const b = root.querySelector('[data-box=st]'); if (e?.quota && b) b.innerHTML = `${ring(e.usage / e.quota, 'Занято хранилища браузера')}${kpi('Хранилище', `занято ${(e.usage / 1048576).toFixed(1)} МБ`)}`; }).catch(() => {});
  extra.then((a) => {
    if (!root.isConnected || !a) return;
    for (const [id, v, text] of [['board', a.tasks, 'задач в работе'], ['projects', a.projects, 'проектов']]) if (v) { const b = root.querySelector(`[data-n="${id}"]`); if (b) { b.textContent = v; b.nextElementSibling.textContent = text; } }
  }).catch(() => {});
  root.addEventListener('click', (e) => { const b = e.target.closest('[data-do]'); if (!b) return; if (b.dataset.do === 'menu') showMenu(); else document.dispatchEvent(new CustomEvent('nox:palette')); });
  // живой стол: раз в две секунды одна плитка переворачивается; таймер сам гаснет, когда экран закрыт
  const tiles = [...root.querySelectorAll('.tile.has-back')]; let q = [];
  const timer = setInterval(() => { if (!root.isConnected) { graphs.forEach((g) => g.destroy()); return clearInterval(timer); } tick(); if (document.hidden || matchMedia('(prefers-reduced-motion: reduce)').matches) return; if (!q.length) q = [...tiles].sort(() => Math.random() - .5); q.pop()?.classList.toggle('is-flipped'); }, 1900);
}
