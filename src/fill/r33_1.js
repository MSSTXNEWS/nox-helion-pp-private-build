// r33_1 — ПК: finance, decide, events, legal. Только перекладывает и дорисовывает по настоящим данным; нет данных — «Нет данных».
import { donut, rowsTable } from './r90_3.js';
import { pdb1 } from '../p1b/db.js';

const view = document.getElementById('view');
const route = () => location.hash.replace(/^#\/?/, '').split(/[/?]/)[0];
const pc = matchMedia('(min-width:1200px)');
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const node = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const pic = (n, cls = '') => `<img class="r331-ph ${cls}" src="./vendor/pics/${n}.webp" alt="" decoding="async" draggable="false">`;
const set = (el, html) => { if (el.__r331 !== html) { el.__r331 = html; el.innerHTML = html; } };
const place = (el, css) => { for (const k in css) if (el.style[k] !== css[k]) el.style[k] = css[k]; };

/* правая рейка дотягивается до низа рабочей области кадром из vendor/pics и списком файлов */
function rail(page, target, shot) {
  const col = page.querySelector(':scope>.r5-col3'); if (!col || !target) return;
  let s = col.querySelector(':scope>.r331-fill');
  const own = s ? s.offsetHeight + 8 : 0;
  const gap = Math.round(target.getBoundingClientRect().bottom - (col.getBoundingClientRect().bottom - own) - 8);
  if (gap < 100) { s?.remove(); return; }
  if (!s) col.append((s = node(`<section class="r5-c r331-fill" data-noart aria-hidden="true">${pic(shot)}${rowsTable(4)}</section>`)));
  place(s, { height: gap + 'px' });
}

const num = (el) => (el && el.value !== '' && Number.isFinite(+el.value) ? +el.value : null);
/* decide: радар и веса строятся только из того, что стоит в самой таблице */
function matrix(table) {
  const vars = [...table.querySelectorAll('thead [data-o]')].map((i) => i.value);
  const crit = [...table.querySelectorAll('tbody tr')].map((tr, ci) => ({
    name: tr.querySelector('[data-cn]')?.value || `Критерий ${ci + 1}`,
    w: num(tr.querySelector('[data-cw]')) || 0,
    s: vars.map((_, oi) => num(tr.querySelector(`[data-s="${oi}:${ci}"]`))),
  }));
  return { vars, crit };
}
const COL = ['#ff9d4a', '#e8d2a8', '#d9482f', '#a8805a'];
function radarSvg({ vars, crit }) {
  const n = crit.length, R = 92, has = crit.some((c) => c.s.some((v) => v != null));
  const pt = (r, i) => { const a = i / n * Math.PI * 2 - Math.PI / 2; return [180 + Math.cos(a) * r, 130 + Math.sin(a) * r]; };
  const poly = (f) => crit.map((c, i) => pt(f(c, i), i).map((v) => v.toFixed(1)).join(',')).join(' ');
  if (n < 3) return '<p class="r331-nd">Нет данных: для радара нужно три критерия</p>';
  const grid = [.25, .5, .75, 1].map((k) => `<polygon points="${poly(() => R * k)}" fill="none" stroke="#d9bd93" stroke-opacity="${k === 1 ? .5 : .2}"/>`).join('');
  const axes = crit.map((c, i) => { const [x, y] = pt(R, i), [tx, ty] = pt(R + 14, i); return `<path d="M180 130L${x.toFixed(1)} ${y.toFixed(1)}" stroke="#d9bd93" stroke-opacity=".22"/><text x="${tx.toFixed(1)}" y="${(ty + 4).toFixed(1)}" text-anchor="${Math.abs(tx - 180) < 8 ? 'middle' : tx > 180 ? 'start' : 'end'}">${esc(c.name.slice(0, 12))}</text>`; }).join('');
  const data = has ? vars.map((_, oi) => `<polygon points="${poly((c) => R * (c.s[oi] || 0) / 10)}" fill="${COL[oi % 4]}" fill-opacity=".16" stroke="${COL[oi % 4]}" stroke-width="2"/>`).join('') : '';
  return `<svg viewBox="0 0 360 260">${grid}${axes}${data}</svg>${has ? `<p class="r331-leg">${vars.map((v, i) => `<span><u style="background:${COL[i % 4]}"></u>${esc(v)}</span>`).join('')}</p>` : '<p class="r331-nd">Нет данных: поставьте оценки 0–10</p>'}`;
}
const barRows = (list, max) => list.map(([l, v], i) => `<span class="r331-row"><span>${esc(l)}</span><b>${v}</b><u><s style="width:${max ? v / max * 100 : 0}%;background:${COL[i % 4]}"></s></u></span>`).join('');

/* legal: сведения дела; на списке — по всем делам этого браузера */
async function legal() {
  const dock = view.querySelector('.q3-ps-dock'); if (!dock) return;
  const panel = (t) => [...dock.querySelectorAll('.q3-p')].find((p) => p.querySelector(':scope>header>b')?.textContent.trim() === t);
  const open = !!view.querySelector('#lBack');
  let dates, layers, props;
  if (open) {
    const pane = (n) => [...view.querySelectorAll('.q3-ps-pane')].find((p) => p.querySelector('h3')?.textContent.trim() === n);
    const facts = [...(pane('Хронология')?.querySelectorAll('ol>li') || [])];
    dates = facts.map((li) => li.querySelector('b')?.textContent || '');
    const ck = [...view.querySelectorAll('[data-ck]')];
    layers = [['Факты', facts.length], ['Документы', view.querySelectorAll('[data-doc]').length], ['Чек-лист, закрыто', ck.filter((c) => c.checked).length], ['Пунктов всего', ck.length]];
    const sub = view.querySelector('.page-header')?.textContent || '';
    props = [['Юрисдикция', ['РФ', 'Испания', 'Иное'].find((j) => sub.includes(j)) || 'Нет данных'], ['Фактов без даты', dates.filter((d) => !/^\d{4}-/.test(d)).length]];
  } else {
    const [cs, ev, docs] = await Promise.all([pdb1.cases.toArray(), pdb1.cevents.toArray(), pdb1.cdocs.count()]);
    dates = ev.map((e) => e.date || '');
    layers = [['Дела', cs.length], ['Факты', ev.length], ['Документы', docs]];
    props = ['РФ', 'Испания', 'Иное'].map((j) => [j, cs.filter((c) => c.juris === j).length]).filter((x) => x[1]);
  }
  const months = {}; for (const d of dates) if (/^\d{4}-\d\d/.test(d)) months[d.slice(0, 7)] = (months[d.slice(0, 7)] || 0) + 1;
  const m = Object.entries(months).sort().slice(-12), top = Math.max(1, ...m.map((x) => x[1]));
  const body = {
    'Гистограмма': m.length ? `<svg viewBox="0 0 240 56" preserveAspectRatio="none">${m.map(([, v], i) => `<rect x="${i * 20 + 3}" y="${54 - v / top * 50}" width="14" height="${v / top * 50}" fill="#ff9d4a"/>`).join('')}</svg><p class="r331-cap"><span>${m[0][0]}</span><span>фактов по месяцам</span><span>${m.at(-1)[0]}</span></p>` : '',
    'Слои дела': barRows(layers, Math.max(1, ...layers.map((x) => x[1]))),
    'Свойства': props.map(([k, v]) => `<p class="r331-kv"><span>${k}</span><b>${esc(v)}</b></p>`).join(''),
  };
  for (const [t, html] of Object.entries(body)) {
    const p = panel(t); if (!p) continue;
    let box = p.querySelector(':scope>.r331-lg'); if (!box) p.append((box = node('<div class="r331-lg"></div>')));
    set(box, html);
    const em = p.querySelector(':scope>header>em'); if (em) em.hidden = !!html; /* метка остаётся в DOM: посторонние графики скрыты */
  }
}

const PAGES = {
  finance() {
    const page = view.querySelector('.page.nx.r5-3'); if (!page) return;
    page.classList.add('r331-fin');
    /* «Обзор» с нарисованными точками заменён списком настоящих файлов */
    const cell = page.querySelector('.r322-cells>:nth-child(3)');
    if (cell && !cell.querySelector(':scope>.r331-files')) { const h = cell.querySelector('b,h3'); if (h) h.textContent = 'Файлы'; cell.append(node(`<div class="r331-files">${rowsTable(6)}</div>`)); }
    rail(page, page.querySelector('.nx-crud'), 'dispatcher');
  },
  decide() {
    const page = view.querySelector('.page.nx.r5-3'), table = page?.querySelector('#dm table.nx-t'), col = page?.querySelector(':scope>.r5-col3'); if (!table || !col) return;
    page.classList.add('r331-dec');
    let s = page.querySelector(':scope>.r331-side');
    if (!s) page.append((s = node(`<aside class="r331-side" data-noart><section><h4>Оценки по критериям</h4><div data-k="radar"></div></section><section><h4>Веса критериев, 0–5</h4><div data-k="w"></div></section><section class="r331-shot" aria-hidden="true">${pic('consilium')}${donut()}</section></aside>`)));
    const m = matrix(table);
    set(s.querySelector('[data-k=radar]'), radarSvg(m));
    set(s.querySelector('[data-k=w]'), barRows(m.crit.map((c) => [c.name, c.w]), 5));
    const p = page.getBoundingClientRect(), t = table.parentElement.getBoundingClientRect(), c = col.getBoundingClientRect(), hold = page.querySelector('.nx-hold'), bot = page.querySelector(':scope>.r5-bot');
    const left = t.right - p.left + 10, bottom = bot ? bot.getBoundingClientRect().top - 10 : hold.getBoundingClientRect().bottom;
    place(s, { left: left + 'px', top: (t.top - p.top) + 'px', width: Math.max(0, c.left - p.left - left - 10) + 'px', height: Math.round(bottom - t.top) + 'px' });
    rail(page, s, 'research');
  },
  events() {
    const dock = view.querySelector('.tz-ev>.tz-dock'); if (!dock || dock.querySelector(':scope>.r331-feed')) return;
    dock.append(node(`<div class="r331-feed" data-noart aria-hidden="true">${pic('bastion_night')}${pic('canyon_night')}${pic('arena_night')}</div>`));
  },
  legal,
};

let t = 0;
const run = () => { t = 0; const r = route(); if (pc.matches && Object.hasOwn(PAGES, r)) PAGES[r](); };
const later = () => { if (!t) t = setTimeout(run, 160); };
if (view) {
  new MutationObserver(later).observe(view, { childList: true, subtree: true });
  view.addEventListener('change', later);
  addEventListener('resize', later); document.addEventListener('nox:route-ready', later); later();
}
