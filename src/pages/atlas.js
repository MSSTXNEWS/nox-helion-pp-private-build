/* NOX · Атлас разделов: ВСЕ позиции пакета (NOX_WEB_PACKAGE_FULL §1 + §3) в одном месте — orphan check = 0.
   Список: фильтры плитками (без select), поиск, статус «есть/частично/нет» из пакета, ссылка на готовую страницу сборки либо карточка с V1/V2/референсом/приёмкой.
   #/atlas — список; #/atlas/<slug> — карточка раздела. Данные: data/inventory.json (сгенерировано из пакета, не выдумано). */
import { call } from '../api.js';
import { byId } from '../routes.js';
import { icon } from '../icons.js';
import * as tb from '../kits/tb.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const code = (s) => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>');
const ST = { 'есть': { c: 'LIVE', t: 'есть в сборке' }, 'частично': { c: 'HOLD', t: 'частично' }, 'нет': { c: 'NA', t: 'нет данных' } };
let cache; export const inventory = () => (cache ||= call('./data/inventory.json').then((r) => r.data));
/* кадры: все 27 из vendor/pics; кадр по slug, соседние позиции списка получают разные кадры (как в skel.jsx) */
const PICS = ['bridge', 'throne', 'spire', 'wall', 'rings', 'forge', 'dispatcher', 'consilium', 'memory', 'research', 'projects', 'legal', 'training', 'translate', 'voice', 'chat', 'studios', 'home', 'docs', 'code', 'photo', 'writer', 'video', 'music', 'notes', 'board', 'studio'];
const hashS = (s) => [...String(s)].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
const picMap = (items) => { const m = new Map(); let prev = -1; for (const it of items) { let i = hashS(it.slug) % PICS.length; if (i === prev) i = (i + 1) % PICS.length; m.set(it.slug, i); prev = i; } return m; };
const picUrl = (i) => `url('vendor/pics/${PICS[((i % PICS.length) + PICS.length) % PICS.length]}.webp')`;
/* движение без размытия: медленный проход по кадру; при reduce-motion отключается */
const CSS = `.at-th{display:inline-block;width:64px;height:44px;margin-right:10px;vertical-align:middle;border-radius:8px;border:1px solid rgba(232,162,84,.34);background-size:auto 135%;background-repeat:no-repeat;animation:atth 16s ease-in-out infinite alternate}
.at-cimg{display:block;height:128px;border-radius:12px;margin:0 0 12px;border:1px solid rgba(232,162,84,.3);background-size:cover;background-position:center 40%;animation:atcim 22s ease-in-out infinite alternate}
.at-top{margin-bottom:6px}.at-sec h2{font-size:18px;font-weight:500;margin:18px 0 8px;padding-bottom:4px;border-bottom:1px solid rgba(232,162,84,.28)}.at-sec h2 small{opacity:.6;font-size:13px}
.at-row{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}
@media (max-width:1100px){.at-row{grid-template-columns:repeat(4,minmax(0,1fr))}}@media (max-width:760px){.at-row{grid-template-columns:repeat(3,minmax(0,1fr))}}
.at-t{position:relative;display:flex;flex-direction:column;justify-content:flex-end;aspect-ratio:4/3;min-width:0;padding:8px;border:1px solid rgba(232,162,84,.22);background-size:cover;background-position:center;color:#fbf2e4!important;text-decoration:none!important;overflow:hidden}
.at-t:hover,.at-t:focus-visible{border-color:#f3c77a;outline:2px solid #e0a04a;outline-offset:1px}
.at-t b{font:600 13px/1.2 system-ui;overflow-wrap:anywhere}.at-t small{font-size:11px;color:#c9ab82}
.at-d{position:absolute;top:8px;left:8px;width:9px;height:9px;transform:rotate(45deg);border:1px solid #e0a04a}
.at-t[data-st="есть"] .at-d{background:#e0a04a}.at-t[data-st="частично"] .at-d{background:linear-gradient(90deg,#e0a04a 50%,transparent 50%)}.at-t[data-st="нет"]{filter:saturate(.4)}.at-t[data-st="нет"] .at-d{border-color:#c2543a}
@keyframes atth{from{background-position:0% 40%}to{background-position:100% 60%}}
@keyframes atcim{from{background-position:center 25%}to{background-position:center 75%}}
@media (prefers-reduced-motion:reduce){.at-th,.at-cimg{animation:none!important}}`;
if (!document.getElementById('at-css')) { const st = document.createElement('style'); st.id = 'at-css'; st.textContent = CSS; document.head.append(st); }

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
  const pm = picMap(inv.items);
  // ref29: строгие ряды плиток по категориям, знак-ромб на плитке, поиск сверху
  el.innerHTML = '<div class="at-arena" role="img" aria-label="Плац: ряды, знамёна с ромбом, дорога к монолиту"></div>' + tb.header('Атлас разделов', `${inv.items.length} позиций пакета · ${['есть', 'частично', 'нет'].map((s) => `${ST[s].t}: ${cnt(s)}`).join(' · ')}`) + `<div class="page-body mt-0"><div class="container-xl">
     <div class="at-top"><wa-input id="aq" placeholder="Поиск по разделам…" with-clear size="s"></wa-input>
     <div class="seg mt-2" id="ag"><wa-button size="s" appearance="filled" variant="brand" data-g="">Все</wa-button>${groups.map((g) => `<wa-button size="s" appearance="outlined" data-g="${esc(g)}" aria-pressed="false">${esc(g)}</wa-button>`).join('')}</div>
     <div class="seg mt-2" id="as">${['', 'есть', 'частично', 'нет'].map((s) => `<wa-button size="s" appearance="${s ? 'outlined' : 'filled'}" variant="${s ? 'neutral' : 'brand'}" data-s="${s}">${s || 'любой статус'}</wa-button>`).join('')}</div></div><div id="at-g"></div></div></div>`;
  const grid = el.querySelector('#at-g');
  const draw = () => {
    const q = F.q.toLowerCase(), L = inv.items.filter((i) => (!F.g || i.group === F.g) && (!F.s || i.status === F.s) && (!q || (i.name + ' ' + i.where + ' ' + i.group).toLowerCase().includes(q)));
    const tile = (i) => { const live = i.route && byId(i.route); const href = live && i.status !== 'нет' && i.route !== 'events' ? '#/' + i.route : live && i.route === 'events' ? '#/journal' : '#/atlas/' + i.slug;
      return `<a class="at-t" href="${href}" data-st="${i.status}" title="${esc(i.where)}" style="background-image:linear-gradient(180deg,rgba(12,9,7,.05) 30%,rgba(12,9,7,.94)),url('vendor/pics/t/${PICS[pm.get(i.slug)]}.webp')"><i class="at-d" aria-hidden="true"></i><b>${esc(i.name)}</b><small>${ST[i.status].t}</small></a>`; };
    grid.innerHTML = groups.map((g) => { const list = L.filter((i) => i.group === g); return list.length ? `<section class="at-sec"><h2>${esc(g)} <small>${list.length}</small></h2><div class="at-row">${list.map(tile).join('')}</div></section>` : ''; }).join('') || '<p class="hold-note">Ничего не найдено.</p>';
  };
  el.querySelector('#aq').addEventListener('input', (e) => { F.q = e.target.value; draw(); });
  const pick = (box, key) => box.addEventListener('click', (e) => { const b = e.target.closest('wa-button'); if (!b) return; F[key] = b.dataset[key] ?? ''; box.querySelectorAll('wa-button').forEach((x) => { const on = x === b; x.setAttribute('appearance', on ? 'filled' : 'outlined'); x.setAttribute('variant', on ? 'brand' : 'neutral'); x.setAttribute('aria-pressed', on); }); draw(); });
  pick(el.querySelector('#ag'), 'g'); pick(el.querySelector('#as'), 's'); draw();
}

function detail(el, inv, slug) {
  const it = inv.items.find((i) => i.slug === slug), b = it?.no ? inv.blocks[it.no] : null;
  if (!it) { el.innerHTML = `<div class="page"><p class="hold-note">Нет позиции «${esc(slug)}». <a href="#/atlas">К атласу</a></p></div>`; return; }
  const live = it.route && byId(it.route);
  const hi = picMap(inv.items).get(it.slug); let k = 0;
  const sec = (t, v) => v ? `<div class="col-md-6">${tb.card(t, '', `<i class="at-cimg" style="background-image:${picUrl(hi + 1 + k++)}" aria-hidden="true"></i><p class="mb-0">${code(v)}</p>`)}</div>` : '';
  el.innerHTML = `<div class="at-hero" style="background-image:${picUrl(hi)}" role="img" aria-label="${esc(it.group)}"></div>` + tb.header(it.name, `Атлас · ${it.group} · тип ${it.type}`, `<nox-state status="${ST[it.status].c}" reason="${esc(it.where)}" source="NOX_WEB_PACKAGE_FULL §1"></nox-state> <a class="btn" href="#/atlas">← Атлас</a>`) + `<div class="page-body mt-0"><div class="container-xl">
    <p class="text-secondary">${it.status === 'нет' ? 'В сборке этого раздела нет — ничего не имитируется.' : 'В сборке есть родственная страница или часть функции.'} Где: ${esc(it.where)}.${live ? ` <a href="#/${it.route}">Открыть родственную страницу сборки (${esc(live.title)})</a>.` : ''}</p>
    ${b ? `<div class="row row-cards">${sec('Данные / точка подключения', b.data)}${sec('Первая версия', b.v1)}${sec('Расширенная версия', b.v2)}${sec('Референс отрасли', b.ref)}${sec('Приёмка', b.accept)}</div>${it.note ? `<p class="dim">Статус исполнителя: ${esc(it.note)}${it.v1 ? ' · первая версия: ' + esc(it.v1) + ' · расширенная: ' + esc(it.v2 || '—') : ''}</p>` : ''}<p class="dim mono">пакет §${esc(b.no)} ${esc(b.title)} · ${esc(b.status)}</p>` : `<div class="row row-cards">${sec('Где в сборке', it.where)}</div><p class="dim">Детальная запись V1/V2 для этой позиции в пакете не выделена (сгруппирована с соседними по §3).</p>`}</div></div>`;
}
