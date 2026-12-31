// r32_2 — ПК 1280–1920: chat, legal, music, okr, finance, decide. Только добавляет декор и меняет плоский SVG на кадры vendor/pics; данные не выдумывает.
import { area, bars, donut, hbars, radar, wave, panel } from './r90_3.js';

const view = document.getElementById('view');
const route = () => location.hash.replace(/^#\/?/, '').split(/[/?]/)[0];
const pic = (n, full = false) => `./vendor/pics/${full ? '' : 't/'}${n}.webp`;
const node = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const img = (n, cls = 'r322-ph', full = false) => `<img class="${cls}" src="${pic(n, full)}" alt="" decoding="async" draggable="false">`;

/* крупный кадр с графиками для пустых зон бизнес-страниц (ref13). Метки area/bars/donut наполняет r32_1 настоящими данными браузера, поэтому и подпись — про браузер */
const stage = (shot, c) => `<section class="r322-stage ${c}" data-noart>${img(shot)}<header><b>Приборы этого браузера</b></header><div class="r322-plot">${area(17, false)}${bars(36, 7)}</div><div class="r322-cells">${panel('Состав файлов', donut())}${panel('Ресурсы', hbars(['a', 'b', 'c', 'd']))}${panel('Обзор', radar())}</div></section>`;

const PAGES = {
  chat() {
    const desk = view.querySelector('.ch-desk'); if (!desk) return;
    const core = desk.querySelector('.q3-core');
    if (core && !core.querySelector('.r322-crest')) core.append(node(`<div class="r322-crest">${panel('Поток', area(23, false))}${panel('Спектр', bars(22, 11))}</div>`));
    if (core && !core.querySelector('.r322-wing')) core.append(node(`<div class="r322-wing r322-wl">${panel('Состав файлов', donut())}${panel('Ресурсы', hbars(['a', 'b', 'c', 'd']))}</div>`), node(`<div class="r322-wing r322-wr">${panel('Обзор', radar())}${panel('Загрузка', area(29, false))}</div>`));
    const mini = desk.querySelector('.cl-right>section:first-child .q3-mini-b');
    if (mini && !mini.parentElement.querySelector(':scope>.r322-gap')) mini.before(node(`<div class="r322-gap" aria-hidden="true">${img('chat')}${wave(7)}${img('gate_night')}</div>`));
  },
  music() {
    const hero = view.querySelector('.q3-mhero');
    if (hero && !hero.querySelector('.r322-ph')) { hero.querySelector(':scope>.q3-land')?.remove(); hero.prepend(node(img('spire', 'r322-ph r322-kb', true))); }
    const sw = view.querySelector('.q3-swatch');
    if (sw && !sw.querySelector('.r322-ph')) ['music', 'bastion_dusk', 'voice', 'forge', 'home', 'ziggurat_dusk'].forEach((n, i) => sw.children[i]?.prepend(node(img(n))));
    const tiles = view.querySelector('.q3-mtiles');
    if (tiles && !tiles.querySelector(':scope>.r322-tail')) tiles.append(node(img('voice', 'r322-ph r322-tail')));
    const list = view.querySelector('.ws-root.q3-music>.ws-s');
    if (list && !list.querySelector(':scope>.r322-covers')) list.append(node(`<div class="r322-covers" data-noart aria-hidden="true">${['spire_night', 'arena_night', 'throne_dusk', 'canyon_night'].map((n, i) => `<i>${img(n)}${wave(i + 2)}</i>`).join('')}</div>`));
  },
  legal() {
    const t = view.querySelector('.q3-ps-thumbs');
    if (t && !t.dataset.r322) {
      t.dataset.r322 = '';
      const set = ['legal', 'projects', 'consilium', 'docs', 'ziggurat_dusk', 'wall', 'parade', 'writer', 'board', 'throne', 'research', 'colonnade_night', 'bastion_ash', 'city_giedi', 'translate', 'memory', 'training', 'spire_giedi'];
      [...t.children].forEach((cell, i) => { const s = cell.querySelector('.q3-s,.q3-land,svg'); if (s) s.replaceWith(node(img(set[i % set.length]))); });
    }
    const nav = view.querySelector('.q3-ps-dock .q3-p .q3-land');
    if (nav) nav.replaceWith(node(img('legal', 'r322-ph r322-nav')));
    const dock = view.querySelector('.q3-ps-dock');
    if (dock && !dock.querySelector(':scope>.r322-dock')) dock.append(node(`<div class="r322-dock">${['docs', 'ziggurat_dusk', 'colonnade_night', 'wall_dusk'].map((n) => img(n)).join('')}</div>`));
  },
  okr() { fill(stage('code', 'r322-okr')); },
  finance() { fill(stage('dispatcher', 'r322-fin')); },
  decide() {
    const page = view.querySelector('.page.nx.r5-3'), table = page?.querySelector('table.nx-t'); if (!table) return;
    let side = page.querySelector(':scope>.r322-side');
    if (!side) { side = node(`<aside class="r322-side" data-noart aria-hidden="true">${img('consilium')}${panel('Обзор', radar())}${panel('Ресурсы', hbars(['a', 'b']))}</aside>`); page.append(side); side.querySelector('svg')?.style.setProperty('max-height', '124px', 'important'); side.querySelector('svg')?.style.setProperty('min-height', '0', 'important'); watchSize.observe(table); }
    const p = page.getBoundingClientRect(), r = table.getBoundingClientRect(), col = page.querySelector(':scope>.r5-col3');
    const left = r.right - p.left + 10, w = (col ? col.getBoundingClientRect().left : p.right) - p.left - left - 10;
    const css = { left: left + 'px', top: (r.top - p.top) + 'px', width: Math.max(0, w) + 'px', height: Math.max(236, r.height + 52) + 'px', display: w < 170 ? 'none' : '' };
    for (const k in css) if (side.style[k] !== css[k]) side.style[k] = css[k];
  },
};
/* okr/finance: вторая колонка nx-crud (под списком) */
function fill(html) {
  const crud = view.querySelector('.page.nx .nx-crud'), col = crud?.querySelector(':scope>:last-child');
  if (!col || col.tagName === 'FORM' || crud.children.length < 2 || col.querySelector(':scope>.r322-stage')) return;
  col.append(node(html));
}

let t = 0;
const run = () => { t = 0; const r = route(); if (Object.hasOwn(PAGES, r)) PAGES[r](); };
const later = () => { if (!t) t = setTimeout(run, 80); };
const watchSize = new ResizeObserver(later);
if (view) {
  new MutationObserver(later).observe(view, { childList: true, subtree: true });
  addEventListener('resize', later); document.addEventListener('nox:route-ready', later); later();
}
