/* NOX · Атлас разделов: ВСЕ позиции пакета (NOX_WEB_PACKAGE_FULL §1 + §3) в одном месте — orphan check = 0.
   Список: фильтры плитками (без select), поиск, статус «есть/частично/нет» из пакета, ссылка на готовую страницу сборки либо карточка с V1/V2/референсом/приёмкой.
   #/atlas — список; #/atlas/<slug> — карточка раздела. Данные: data/inventory.json (сгенерировано из пакета, не выдумано). */
import { call } from '../api.js';
import { byId } from '../routes.js';
import { icon } from '../icons.js';
import * as tb from '../kits/tb.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const code = (s) => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>');
const ST = { 'есть': { c: 'LIVE', t: 'есть в сборке' }, 'частично': { c: 'HOLD', t: 'частично' }, 'нет': { c: 'NA', t: 'нет (HOLD)' } };
let cache; export const inventory = () => (cache ||= call('./data/inventory.json').then((r) => r.data));

export async function mount(el) {
  const inv = await inventory();
  const slug = decodeURIComponent((location.hash.replace(/^#\/?/, '').split('?')[0].split('/')[1]) || '');
  if (!inv?.items) { el.innerHTML = '<div class="page"><p class="hold-note">data/inventory.json недоступен — атлас не может быть показан.</p></div>'; return; }
  el.innerHTML = '<div class="page"><div class="cb"></div></div>'; const cb = el.firstElementChild.firstElementChild; await tb.ready(cb);
  return slug ? detail(cb, inv, slug) : list(cb, inv);
}

function list(el, inv) {
  const groups = [...new Set(inv.items.map((i) => i.group))], F = { g: '', s: '', q: '' };
  const cnt = (s) => inv.items.filter((i) => i.status === s).length;
  const IC = { 'есть': icon('circle-check', 22), 'частично': icon('chart-line', 22), 'нет': icon('help-circle', 22) };
  el.innerHTML = tb.header('Атлас разделов', `${inv.items.length} позиций пакета`) + `<div class="page-body mt-0"><div class="container-xl"><div class="row row-cards row-deck">${['есть', 'частично', 'нет'].map((s) => `<div class="col-sm-4">${tb.tile(s, cnt(s), ST[s].t, IC[s])}</div>`).join('')}
   <div class="col-12">${tb.card('Разделы', 'статус «есть/частично/нет» из пакета; ссылка на готовую страницу сборки', `<wa-input id="aq" placeholder="Поиск по разделам…" with-clear size="s"></wa-input>
     <div class="seg mt-2" id="ag"><wa-button size="s" appearance="filled" variant="brand" data-g="">Все</wa-button>${groups.map((g) => `<wa-button size="s" appearance="outlined" data-g="${esc(g)}" aria-pressed="false">${esc(g)}</wa-button>`).join('')}</div>
     <div class="seg mt-2" id="as">${['', 'есть', 'частично', 'нет'].map((s) => `<wa-button size="s" appearance="${s ? 'outlined' : 'filled'}" variant="${s ? 'neutral' : 'brand'}" data-s="${s}">${s || 'любой статус'}</wa-button>`).join('')}</div><div id="at-g" class="table-responsive mt-3"></div>`)}</div></div></div></div>`;
  const grid = el.querySelector('#at-g');
  const draw = () => {
    const q = F.q.toLowerCase(), L = inv.items.filter((i) => (!F.g || i.group === F.g) && (!F.s || i.status === F.s) && (!q || (i.name + ' ' + i.where + ' ' + i.group).toLowerCase().includes(q)));
    grid.innerHTML = tb.table(['Раздел', 'Группа', 'Статус', 'Где', ''], L.map((i) => { const live = i.route && byId(i.route); const href = live && i.status !== 'нет' && i.route !== 'events' ? '#/' + i.route : live && i.route === 'events' ? '#/journal' : '#/atlas/' + i.slug;
      return [`<b>${esc(i.name)}</b> <span class="text-secondary mono small">${esc(i.type)}</span>`, esc(i.group), tb.badge(ST[i.status].c, ST[i.status].t), `<span class="text-secondary small">${esc(i.where)}</span>`, `<a href="${href}">${live ? 'открыть' : 'карточка'} →</a>`]; })).replace(/^<div class="table-responsive"[^>]*>|<\/div>$/g, '');
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) (false && window.Motion.animate(grid.children, { opacity: [0, 1], y: [10, 0] }, { delay: window.Motion.stagger?.(.015) ?? 0, duration: .35 }));
  };
  el.querySelector('#aq').addEventListener('input', (e) => { F.q = e.target.value; draw(); });
  const pick = (box, key) => box.addEventListener('click', (e) => { const b = e.target.closest('wa-button'); if (!b) return; F[key] = b.dataset[key] ?? ''; box.querySelectorAll('wa-button').forEach((x) => { const on = x === b; x.setAttribute('appearance', on ? 'filled' : 'outlined'); x.setAttribute('variant', on ? 'brand' : 'neutral'); x.setAttribute('aria-pressed', on); }); draw(); });
  pick(el.querySelector('#ag'), 'g'); pick(el.querySelector('#as'), 's'); draw();
}

function detail(el, inv, slug) {
  const it = inv.items.find((i) => i.slug === slug), b = it?.no ? inv.blocks[it.no] : null;
  if (!it) { el.innerHTML = `<div class="page"><p class="hold-note">Нет позиции «${esc(slug)}». <a href="#/atlas">К атласу</a></p></div>`; return; }
  const live = it.route && byId(it.route);
  const sec = (t, v) => v ? `<div class="col-md-6">${tb.card(t, '', `<p class="mb-0">${code(v)}</p>`)}</div>` : '';
  el.innerHTML = tb.header(it.name, `Атлас · ${it.group} · тип ${it.type}`, `<nox-state status="${ST[it.status].c}" reason="${esc(it.where)}" source="NOX_WEB_PACKAGE_FULL §1"></nox-state> <a class="btn" href="#/atlas">← Атлас</a>`) + `<div class="page-body mt-0"><div class="container-xl">
    <p class="text-secondary">${it.status === 'нет' ? 'В сборке этого раздела нет — честный HOLD: ничего не имитируется.' : 'В сборке есть родственная страница или часть функции.'} Где: ${esc(it.where)}.${live ? ` <a href="#/${it.route}">Открыть родственную страницу сборки (${esc(live.title)})</a>.` : ''}</p>
    ${b ? `<div class="row row-cards">${sec('Данные / точка подключения', b.data)}${sec('V1 — ship-fast', b.v1)}${sec('V2 — wow-max', b.v2)}${sec('Референс отрасли', b.ref)}${sec('Приёмка', b.accept)}</div>${it.note ? `<p class="dim">Статус исполнителя: ${esc(it.note)}${it.v1 ? ' · V1: ' + esc(it.v1) + ' · V2: ' + esc(it.v2 || '—') : ''}</p>` : ''}<p class="dim mono">пакет §${esc(b.no)} ${esc(b.title)} · ${esc(b.status)}</p>` : '<p class="dim">Детальная запись V1/V2 для этой позиции в пакете не выделена (сгруппирована с соседними по §3).</p>'}</div></div>`;
}
