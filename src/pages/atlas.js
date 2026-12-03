/* NOX · Атлас разделов: ВСЕ позиции пакета (NOX_WEB_PACKAGE_FULL §1 + §3) в одном месте — orphan check = 0.
   Список: фильтры плитками (без select), поиск, статус «есть/частично/нет» из пакета, ссылка на готовую страницу сборки либо карточка с V1/V2/референсом/приёмкой.
   #/atlas — список; #/atlas/<slug> — карточка раздела. Данные: data/inventory.json (сгенерировано из пакета, не выдумано). */
import { call } from '../api.js';
import { byId } from '../routes.js';
import { icon } from '../icons.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const code = (s) => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>');
const ST = { 'есть': { c: 'LIVE', t: 'есть в сборке' }, 'частично': { c: 'HOLD', t: 'частично' }, 'нет': { c: 'NA', t: 'нет (HOLD)' } };
let cache; export const inventory = () => (cache ||= call('./data/inventory.json').then((r) => r.data));

export async function mount(el) {
  const inv = await inventory();
  const slug = decodeURIComponent((location.hash.replace(/^#\/?/, '').split('?')[0].split('/')[1]) || '');
  if (!inv?.items) { el.innerHTML = '<div class="page"><p class="hold-note">data/inventory.json недоступен — атлас не может быть показан.</p></div>'; return; }
  return slug ? detail(el, inv, slug) : list(el, inv);
}

function list(el, inv) {
  const groups = [...new Set(inv.items.map((i) => i.group))], F = { g: '', s: '', q: '' };
  const cnt = (s) => inv.items.filter((i) => i.status === s).length;
  el.innerHTML = `<div class="page"><div class="page-h"><h1>Атлас разделов</h1><span class="dim">${inv.items.length} позиций пакета (≈151 экран: строки объединяют несколько ID) · статус из пакета, а не из прогона</span></div>
   <div class="at-stats">${['есть', 'частично', 'нет'].map((s) => `<div class="panel at-st"><span class="dim">${ST[s].t}</span><b><wa-number-ticker value="${cnt(s)}" duration="700"></wa-number-ticker></b></div>`).join('')}</div>
   <div class="at-f"><wa-input id="aq" placeholder="Поиск по разделам…" with-clear size="s"></wa-input>
     <div class="seg" id="ag"><wa-button size="s" appearance="filled" variant="brand" data-g="">Все</wa-button>${groups.map((g) => `<wa-button size="s" appearance="outlined" data-g="${esc(g)}" aria-pressed="false">${esc(g)}</wa-button>`).join('')}</div>
     <div class="seg" id="as">${['', 'есть', 'частично', 'нет'].map((s) => `<wa-button size="s" appearance="${s ? 'outlined' : 'filled'}" variant="${s ? 'neutral' : 'brand'}" data-s="${s}">${s || 'любой статус'}</wa-button>`).join('')}</div></div>
   <div id="at-g" class="at-grid"></div></div>`;
  const grid = el.querySelector('#at-g');
  const draw = () => {
    const q = F.q.toLowerCase(), L = inv.items.filter((i) => (!F.g || i.group === F.g) && (!F.s || i.status === F.s) && (!q || (i.name + ' ' + i.where + ' ' + i.group).toLowerCase().includes(q)));
    grid.innerHTML = L.map((i) => { const live = i.route && byId(i.route); const href = live && i.status !== 'нет' && i.route !== 'events' ? '#/' + i.route : live && i.route === 'events' ? '#/journal' : '#/atlas/' + i.slug;
      return `<a class="panel at-card" href="${href}" data-st="${i.status}"><div class="at-h"><b>${esc(i.name)}</b><span class="at-t mono">${esc(i.type)}</span></div><div class="at-s"><nox-state status="${ST[i.status].c}" reason="${esc(i.where)}" source="NOX_WEB_PACKAGE_FULL §1" compact></nox-state> <span>${ST[i.status].t}</span></div><div class="dim at-w">${esc(i.group)} · ${esc(i.where)}</div>${i.v1 ? `<span class="mono dim">V1 ${i.v1 === 'done' ? '✓' : i.v1} · V2 ${i.v2 === 'done' ? '✓' : i.v2 || '—'}</span>` : ''}<span class="at-go">${live ? 'открыть страницу' : 'карточка V1/V2'} →</span></a>`; }).join('') || '<p class="dim">ничего не найдено</p>';
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) (window.Motion?.animate && window.Motion.animate(grid.children, { opacity: [0, 1], y: [10, 0] }, { delay: window.Motion.stagger?.(.015) ?? 0, duration: .35 }));
  };
  el.querySelector('#aq').addEventListener('input', (e) => { F.q = e.target.value; draw(); });
  const pick = (box, key) => box.addEventListener('click', (e) => { const b = e.target.closest('wa-button'); if (!b) return; F[key] = b.dataset[key] ?? ''; box.querySelectorAll('wa-button').forEach((x) => { const on = x === b; x.setAttribute('appearance', on ? 'filled' : 'outlined'); x.setAttribute('variant', on ? 'brand' : 'neutral'); x.setAttribute('aria-pressed', on); }); draw(); });
  pick(el.querySelector('#ag'), 'g'); pick(el.querySelector('#as'), 's'); draw();
}

function detail(el, inv, slug) {
  const it = inv.items.find((i) => i.slug === slug), b = it?.no ? inv.blocks[it.no] : null;
  if (!it) { el.innerHTML = `<div class="page"><p class="hold-note">Нет позиции «${esc(slug)}». <a href="#/atlas">К атласу</a></p></div>`; return; }
  const live = it.route && byId(it.route);
  const sec = (t, v) => v ? `<section class="panel at-sec"><h2>${t}</h2><p>${code(v)}</p></section>` : '';
  el.innerHTML = `<div class="page"><p><a href="#/atlas">← Атлас разделов</a></p>
    <div class="page-h"><h1>${esc(it.name)}</h1><nox-state status="${ST[it.status].c}" reason="${esc(it.where)}" source="NOX_WEB_PACKAGE_FULL §1" ></nox-state><span class="dim">${esc(it.group)} · тип ${esc(it.type)}</span></div>
    <p class="hold-note">${it.status === 'нет' ? 'В сборке этого раздела нет — честный HOLD: ничего не имитируется.' : 'В сборке есть родственная страница или часть функции.'} Где: ${esc(it.where)}.${live ? ` <a href="#/${it.route}">Открыть родственную страницу сборки (${esc(live.title)})</a>.` : ''}</p>
    ${b ? `<div class="at-secs">${sec('Данные / точка подключения', b.data)}${sec('V1 — ship-fast', b.v1)}${sec('V2 — wow-max', b.v2)}${sec('Референс отрасли', b.ref)}${sec('Приёмка', b.accept)}</div>${it.note ? `<p class="dim">Статус исполнителя: ${esc(it.note)}${it.v1 ? ' · V1: ' + esc(it.v1) + ' · V2: ' + esc(it.v2 || '—') : ''}</p>` : ''}<p class="dim mono">пакет §${esc(b.no)} ${esc(b.title)} · ${esc(b.status)}</p>` : '<p class="dim">Детальная запись V1/V2 для этой позиции в пакете не выделена (сгруппирована с соседними по §3).</p>'}</div>`;
}
