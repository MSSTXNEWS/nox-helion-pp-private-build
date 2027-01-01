/* NOX · UNIVERSE UNV-17..24 */
import { screen, blank, veil, goto, h, btn, xbtn, form, ring, nodata, dot, empty, uid, today, day, pic, url, script, css, mod, reduced, toast, download, axis, files, store } from './core.js';
import { table, delCol, gantt } from './kit.js';

const stat = (v, l) => h('div.stat', null, h('b', null, String(v)), h('span', null, l));
const card = (v, l) => h('div.p', { style: 'flex:1;min-width:130px', 'data-augmented-ui': 'tl-clip br-clip border' }, stat(v, l));
const add = (d, n) => new Date(new Date(d).getTime() + n * 864e5).toLocaleDateString('sv');
const STAT = ['в плане', 'в работе', 'проверка', 'готово'];

/* ---------- UNV-17 Проекты: карточки-метрики сверху, таблица и Гантт ---------- */
async function u17(el) {
  const P = screen(el, { id: 'UNV-17', title: 'Проекты', sub: 'Сводка, таблица и график работ', bg: 'projects', areas: "'m m' 'add tab' 'g g'", cols: 'minmax(230px,.7fr) minmax(0,2.6fr)', rows: 'min-content min-content 1fr' });
  const db = P.db, rows = () => db.get('rows', []);
  const mp = P.panel('m', '', { cls: 'bare', frame: false }), ap = P.panel('add', 'Новая задача'), tp = P.panel('tab', 'Таблица', { extra: btn('Экспорт CSV', () => T?.download('csv', 'projects.csv')) }), gp = P.panel('g', 'Гантт');
  let T = null;
  const draw = async () => {
    const a = rows(), late = a.filter((r) => r.status !== 'готово' && r.end < today());
    mp.replaceChildren(h('div.row', { style: 'align-items:stretch' }, card(new Set(a.map((r) => r.project)).size, 'проектов'), card(a.length, 'задач'), card(a.filter((r) => r.status === 'в работе').length, 'в работе'), card(late.length, 'просрочено'), h('div.p', { 'data-augmented-ui': 'tl-clip br-clip border' }, ring(a.length ? a.filter((r) => r.status === 'готово').length / a.length : null, 'выполнено', 70))));
    await T?.replaceData(a.map((r) => ({ ...r })));
    const first = { action: 'Добавить задачу', onclick: () => goto(ap, '[name=project]') };
    veil(tp, !a.length, { p: 'projects', title: 'Проектов пока нет', text: 'Добавьте задачу — появятся таблица, сводка и график.', ...first });
    await gantt(P, gp, a.map((r) => ({ id: r.id, name: r.project + ' · ' + r.name, start: r.start, end: r.end, progress: r.status === 'готово' ? 100 : STAT.indexOf(r.status) * 33 })), (id, s, e) => { db.set('rows', rows().map((r) => r.id === id ? { ...r, start: s, end: e } : r)); draw(); });
    if (!P.dead) veil(gp, !a.length, { p: 'bridge', title: 'График работ', text: 'Полосы задач с датами появятся здесь.' });
  };
  ap.append(form([['project', 'Проект', 'text', true], ['name', 'Задача', 'text', true], ['start', 'Начало', 'date', true], ['end', 'Конец', 'date', true], ['status', 'Статус', STAT]], 'Добавить', (o) => { if (o.end < o.start) o.end = add(o.start, 3); db.set('rows', [...rows(), { id: 't' + uid(), ...o }]); draw(); }));
  T = await table(P, tp, [{ title: 'Проект', field: 'project', editor: 'input', headerFilter: 'input' }, { title: 'Задача', field: 'name', editor: 'input', widthGrow: 2 }, { title: 'Статус', field: 'status', editor: 'list', editorParams: { values: STAT } }, { title: 'Начало', field: 'start' }, { title: 'Конец', field: 'end' }, delCol((r) => { db.set('rows', rows().filter((x) => x.id !== r.id)); draw(); })], [], { edit: (r) => { db.set('rows', rows().map((x) => x.id === r.id ? { ...r } : x)); draw(); } });
  await draw(); return P;
}

/* ---------- UNV-18 Личные проекты: живые плитки 2×1 с прогрессом + список задач таблицей (Win 8) ---------- */
async function u18(el) {
  const P = screen(el, { id: 'UNV-18', title: 'Личные проекты', sub: 'Живые плитки ваших дел: прогресс считается по задачам', bg: 'forge', areas: "'tiles' 'tasks'", cols: 'minmax(0,1fr)', rows: 'min-content 1fr' });
  const db = P.db, PICS = ['spire', 'rings', 'bridge', 'throne', 'voice', 'code', 'music', 'writer'], projs = () => db.get('p', []), tasks = () => db.get('t', []); let sel = null, frame = 0, T = null;
  const tp = P.panel('tiles', 'Плитки', { cls: 'bare', frame: false }), kp = P.panel('tasks', 'Задачи'), grid = h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));grid-auto-rows:118px;grid-auto-flow:dense;gap:6px' }); tp.append(grid);
  P.root.append(h('style', null, '@media(prefers-reduced-motion:no-preference){.nxs .flip{animation:flip .6s}@keyframes flip{from{transform:perspective(600px) rotateX(-80deg);opacity:.2}}}'));
  function face(t, i) {
    const p = projs()[i], a = tasks().filter((x) => x.p === p.id), done = a.filter((x) => x.done).length, f = (frame + i) % 3;
    const next = a.find((x) => !x.done);
    t.replaceChildren(h('b', null, p.name), f === 0 ? h('small', null, a.length ? `${done} из ${a.length} задач` : 'задач нет') : f === 1 ? h('small', null, next ? 'дальше: ' + next.name : a.length ? 'всё сделано' : 'добавьте первую задачу') : h('small', null, p.goal || 'цель не записана'), h('span', { style: 'height:5px;border-radius:3px;background:#ffffff22;display:block' }, h('i', { style: `display:block;height:100%;width:${a.length ? done / a.length * 100 : 0}%;border-radius:3px;background:linear-gradient(90deg,#b9482f,#f3c77a)` })));
  }
  function draw() {
    grid.replaceChildren(...projs().map((p, i) => { const t = h('button.ntile.wide', { type: 'button', style: `background-image:url(${pic(PICS[i % PICS.length], true)})`, 'aria-current': String(sel === p.id), onclick: () => { sel = sel === p.id ? null : p.id; draw(); } }); face(t, i); return t; }),
      h('div.ntile.wide', { style: 'cursor:default' }, form([['name', 'Новый проект', 'text', true], ['goal', 'Цель']], '+', (o) => { const id = uid(); db.set('p', [...projs(), { id, ...o }]); sel = id; draw(); })));
    const P_ = projs(), a = tasks().filter((x) => !sel || x.p === sel).map((x) => ({ ...x, pname: P_.find((p) => p.id === x.p)?.name || '—' }));
    T?.replaceData(a);
    veil(kp, !P_.length, { p: 'forge', title: 'Заведите первое дело', text: 'Плитка проекта станет живой: прогресс считается по задачам.', action: 'Новый проект', onclick: () => goto(tp, '[name=name]') });
    kp.panel.querySelector('h2').textContent = sel ? 'Задачи: ' + (P_.find((p) => p.id === sel)?.name || '') : 'Задачи всех проектов';
    ctl.replaceChildren(...(sel ? [form([['name', 'Задача в выбранном проекте', 'text', true], ['due', 'Срок', 'date']], 'Добавить', (o) => { db.set('t', [...tasks(), { id: uid(), p: sel, done: false, ...o }]); draw(); }), btn('Удалить проект', () => { if (!confirm('Удалить проект и его задачи?')) return; db.set('p', projs().filter((p) => p.id !== sel)); db.set('t', tasks().filter((x) => x.p !== sel)); sel = null; draw(); })] : [empty('Выберите плитку, чтобы добавить задачу.')]));
  }
  const ctl = h('div'); kp.append(ctl);
  T = await table(P, kp, [{ title: '✓', field: 'done', width: 48, formatter: 'tickCross', cellClick: (_, c) => { const r = c.getRow().getData(); db.set('t', tasks().map((x) => x.id === r.id ? { ...x, done: !x.done } : x)); draw(); } }, { title: 'Задача', field: 'name', editor: 'input', widthGrow: 3 }, { title: 'Проект', field: 'pname' }, { title: 'Срок', field: 'due' }, delCol((r) => { db.set('t', tasks().filter((x) => x.id !== r.id)); draw(); })], [], { edit: (r) => { db.set('t', tasks().map((x) => x.id === r.id ? { ...x, name: r.name } : x)); draw(); } });
  draw(); if (!reduced()) P.every(9000, () => { frame++; [...grid.children].slice(0, projs().length).forEach((t, i) => { face(t, i); t.classList.remove('flip'); void t.offsetWidth; t.classList.add('flip'); }); });
  return P;
}

/* ---------- UNV-19 Предвидение: линия прогноза-горы по центру, коридор неопределённости (ref03) ---------- */
async function u19(el) {
  const P = screen(el, { id: 'UNV-19', title: 'Предвидение', sub: 'Прогноз строится только из ваших замеров: линейный тренд и коридор 95%. Это расчёт, не гарантия', bg: 'bastion_ash',
    areas: "'data hero hero' 'data scen kpi'", cols: 'minmax(230px,.8fr) minmax(320px,2fr) minmax(220px,.8fr)', rows: 'minmax(360px,1fr) auto' });
  const db = P.db, metrics = () => db.get('m', []), scen = () => db.get('s', []); let cur = db.get('cur', 0), hz = 14;
  const dp = P.panel('data', 'Замеры'), hp = P.panel('hero', 'Прогноз'), sp = P.panel('scen', 'Сценарии 1–3–5 шагов'), kp = P.panel('kpi', 'Надёжность');
  const box = h('div.chart.fill', { style: 'min-height:320px' }); hp.append(box); const chart = await P.chart(box, { series: [] });
  function fit(pts) {
    const n = pts.length; if (n < 3) return null; const t0 = +new Date(pts[0].d), xs = pts.map((p) => (new Date(p.d) - t0) / 864e5), ys = pts.map((p) => p.v), mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n, sxx = xs.reduce((a, x) => a + (x - mx) ** 2, 0); if (!sxx) return null;
    const k = xs.reduce((a, x, i) => a + (x - mx) * (ys[i] - my), 0) / sxx, b = my - k * mx, res = ys.reduce((a, y, i) => a + (y - (k * xs[i] + b)) ** 2, 0), se = Math.sqrt(res / (n - 2)), tot = ys.reduce((a, y) => a + (y - my) ** 2, 0);
    const T = [12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23], q = T[n - 3] ?? 2.05;
    return { k, r2: tot ? 1 - res / tot : 1, at: (x) => [k * x + b, q * se * Math.sqrt(1 + 1 / n + (x - mx) ** 2 / sxx)], last: xs[n - 1], t0 };
  }
  function draw() {
    const M = metrics(); cur = Math.min(cur, Math.max(0, M.length - 1)); const m = M[cur], pts = m ? [...m.pts].sort((a, b) => a.d.localeCompare(b.d)) : [], f = fit(pts);
    const fut = f ? Array.from({ length: hz + 1 }, (_, i) => { const x = f.last + i, [y, w] = f.at(x); return { d: new Date(f.t0 + x * 864e5).toLocaleDateString('sv'), y, lo: y - w, w: 2 * w }; }) : [];
    const band = (name, data, extra) => ({ type: 'line', name, data, showSymbol: false, lineStyle: { opacity: 0 }, stack: 'band', stackStrategy: 'all', silent: true, ...extra });
    chart?.set({ grid: { left: 52, right: 20, top: 30, bottom: 28 }, tooltip: { trigger: 'axis' }, legend: { top: 0, data: ['замеры', 'прогноз'], textStyle: { color: '#bfae97' } }, xAxis: axis({ type: 'time' }), yAxis: axis({ type: 'value', scale: true, name: m?.unit || '' }),
      title: f ? {} : { text: m ? 'Нет прогноза: нужно не меньше 3 замеров в разные дни' : 'Нет данных: заведите показатель', left: 'center', top: 'middle', textStyle: { color: '#b3a28e', fontSize: 13 } },
      series: [{ type: 'line', name: 'замеры', data: pts.map((p) => [p.d, p.v]), smooth: .35, symbolSize: 7, lineStyle: { width: 3, shadowColor: '#e8a254', shadowBlur: 16 }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: '#e8a254aa' }, { offset: 1, color: '#e8a25400' }] } } },
        band('низ', fut.map((p) => [p.d, +p.lo.toFixed(2)])), band('коридор', fut.map((p) => [p.d, +p.w.toFixed(2)]), { areaStyle: { color: '#b9482f55' } }), { type: 'line', name: 'прогноз', data: fut.map((p) => [p.d, +p.y.toFixed(2)]), showSymbol: false, lineStyle: { type: 'dashed', color: '#fff3df', width: 2 } }] });
    veil(hp, !f, m ? { p: 'bastion_ash', title: 'Для прогноза нужны три замера', text: `Сейчас замеров: ${pts.length}. Нужны разные дни.`, action: 'Внести замер', onclick: () => goto(dp, '[name=v]') } : { p: 'bastion_ash', title: 'Что будем предвидеть?', text: 'Заведите показатель и вносите замеры — тренд и коридор посчитаются сами.', action: 'Завести показатель', onclick: () => goto(dp, '[name=name]') });
    dp.replaceChildren(h('div.row', null, M.map((x, i) => h('button.btn', { type: 'button', 'aria-pressed': String(i === cur), onclick: () => { cur = i; db.set('cur', i); draw(); } }, x.name))), form([['name', 'Новый показатель', 'text', true], ['unit', 'Единица']], '+', (o) => { db.set('m', [...metrics(), { name: o.name, unit: o.unit, pts: [] }]); cur = metrics().length - 1; db.set('cur', cur); draw(); }),
      ...(m ? [h('h2', null, 'Замер'), form([['d', 'Дата', 'date', true], ['v', 'Значение', 'number', true]], 'Внести', (o) => { const a = metrics(); a[cur].pts = [...a[cur].pts.filter((p) => p.d !== o.d), { d: o.d, v: +o.v }]; db.set('m', a); draw(); }), h('label.mut', null, 'Горизонт, дней: ' + hz, h('input', { type: 'range', min: 3, max: 90, value: hz, onchange: (e) => { hz = +e.target.value; draw(); } })), ...[...pts].reverse().map((p) => h('div.it', null, h('span.g', null, day(p.d)), h('b', null, p.v), xbtn(() => { const a = metrics(); a[cur].pts = a[cur].pts.filter((x) => x.d !== p.d); db.set('m', a); draw(); }))), btn('Удалить показатель', () => { db.set('m', metrics().filter((_, i) => i !== cur)); cur = 0; draw(); })] : []));
    kp.replaceChildren(h('div.row', null, ring(f ? Math.max(0, f.r2) : null, 'объяснено трендом (R²)'), stat(f ? (f.k >= 0 ? '+' : '') + f.k.toFixed(2) : '—', 'изменение в день'), stat(fut.length ? fut.at(-1).y.toFixed(1) : '—', 'ожидание через ' + hz + ' дн.')), f && f.r2 < .5 ? h('p.mut', null, 'Тренд объясняет меньше половины разброса: прогнозу мало оснований.') : h('p.mut', null, 'Замеры и прогноз показаны разными линиями.'));
    const S = scen();
    sp.replaceChildren(form([['t', 'Если… то…', 'text', true], ['step', 'Шагов вперёд', ['1', '3', '5']], ['ind', 'По какому признаку поймём']], 'Записать', (o) => { db.set('s', [...scen(), { id: uid(), ...o, out: '' }]); draw(); }), h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:6px' }, ['1', '3', '5'].map((k) => h('div', null, h('h2', null, k + (k === '1' ? ' шаг' : k === '3' ? ' шага' : ' шагов')), h('div.list', null, S.filter((s) => s.step === k).map((s) => h('div.it', { style: 'white-space:normal' }, h('span.g', { style: 'white-space:normal' }, s.t, h('small', null, [s.ind, s.out].filter(Boolean).join(' · '))), h('select', { 'aria-label': 'Исход', onchange: (e) => { db.set('s', scen().map((x) => x.id === s.id ? { ...x, out: e.target.value } : x)); draw(); } }, ['', 'сбылось', 'не сбылось'].map((v) => h('option', { value: v, selected: v === s.out }, v || 'ждём'))), xbtn(() => { db.set('s', scen().filter((x) => x.id !== s.id)); draw(); }))))))));
  }
  draw(); return P;
}

/* ---------- UNV-20 Галерея: полки по категориям, «ещё N», hover-карточка 320×380 (ref08) ---------- */
async function u20(el) {
  const P = screen(el, { id: 'UNV-20', title: 'Галерея', sub: 'Полки с оригинальной графикой NOX и вашими изображениями', bg: 'studios', areas: "'shelves'", cols: 'minmax(0,1fr)' });
  css('vendor/swiper/swiper-bundle.min.css'); css('vendor/photoswipe/photoswipe.css'); await script('vendor/swiper/swiper-bundle.min.js'); const { default: Lightbox } = await mod('vendor/photoswipe/photoswipe-lightbox.esm.min.js'); if (P.dead) return P;
  const NOX = [['Бастионы и стены', [['bastion_dusk', 'Бастион на закате'], ['bastion_ash', 'Пепельный бастион'], ['bastion_night', 'Ночной бастион'], ['wall', 'Стена'], ['wall_dusk', 'Стена в сумерках'], ['bridge', 'Мост'], ['bridge_ash', 'Пепельный мост'], ['home', 'Врата дома'], ['code', 'Цитадель']]], ['Залы', [['throne', 'Тронный зал'], ['throne_dusk', 'Трон в сумерках'], ['memory', 'Зал памяти'], ['docs', 'Архив'], ['writer', 'Скрипторий'], ['forge', 'Кузница'], ['forge_night', 'Ночная кузница'], ['colonnade_night', 'Колоннада']]], ['Города и шпили', [['city_giedi', 'Чёрный город'], ['studio', 'Квартал мастерских'], ['studios', 'Пепельный квартал'], ['dispatcher', 'Башни'], ['spire', 'Шпиль'], ['spire_giedi', 'Чёрно-белый шпиль'], ['spire_night', 'Ночной шпиль'], ['board', 'Каньон знамён'], ['video', 'Красные знамёна']]], ['Кольца и солнца', [['chat', 'Чёрное солнце'], ['voice', 'Затмение'], ['gate_night', 'Ночные врата'], ['rings', 'Кольцо'], ['translate', 'Портал']]]];
  const sp = P.panel('shelves', '', { cls: 'bare', frame: false });
  P.root.append(h('style', null, '.nxs[data-id=UNV-20] .swiper{width:100%;padding:4px 2px 8px}.nxs[data-id=UNV-20] .swiper-slide{width:230px}.nxs[data-id=UNV-20] .ph{display:block;position:relative;width:230px;height:144px;border-radius:6px;overflow:hidden;border:1px solid #e8a25433}.nxs[data-id=UNV-20] .ph img{width:100%;height:100%;object-fit:cover;transition:transform .5s}.nxs[data-id=UNV-20] .ph:hover img{transform:scale(1.07)}.nxs .hov{position:fixed;z-index:60;width:320px;height:380px;border-radius:12px;overflow:hidden;background:#150e09;border:1px solid #f3c77a;box-shadow:0 24px 60px #000c;pointer-events:none;display:flex;flex-direction:column}.nxs .hov img{height:250px;width:100%;object-fit:cover}.nxs .hov div{padding:12px}@media(prefers-reduced-motion:no-preference){.nxs .hov{animation:nxsin .2s}}'));
  let mine = [], urls = [], hov = null; const all = new Set();
  const free = () => { urls.forEach(URL.revokeObjectURL); urls = []; }; P.off(free);
  const hide = () => { hov?.remove(); hov = null; };
  const showHov = (a, title, sub, src) => { hide(); if (!matchMedia('(hover:hover)').matches) return; const r = a.getBoundingClientRect(); hov = h('div.hov', { style: `left:${Math.max(8, Math.min(innerWidth - 328, r.left - 45))}px;top:${Math.max(8, Math.min(innerHeight - 388, r.top - 110))}px` }, h('img', { src, alt: '' }), h('div', null, h('b', { style: 'font:600 17px Georgia' }, title), h('p.mut', null, sub), h('p.mut', null, 'Нажмите, чтобы открыть во весь экран.'))); P.root.append(hov); };
  const slide = (src, full, w, ht, title, sub, del) => { const a = h('a.ph', { href: full, 'data-pswp-width': w, 'data-pswp-height': ht, target: '_blank' }, h('img', { src, alt: title, loading: 'lazy' })); a.addEventListener('mouseenter', () => showHov(a, title, sub, full)); a.addEventListener('mouseleave', hide); a.addEventListener('click', hide); return h('div.swiper-slide', null, a, h('div.row.between', null, h('span.mut', null, title), del ? xbtn(del) : null)); };
  let swipers = [], lb = null; P.off(() => { swipers.forEach((s) => s.destroy()); lb?.destroy(); });
  const file = h('input', { type: 'file', accept: 'image/*', multiple: true, hidden: true, onchange: async (e) => { for (const f of e.target.files) { const bm = await createImageBitmap(f).catch(() => null); if (!bm) continue; await files.put({ id: uid(), kind: 'img', name: f.name.replace(/\.\w+$/, ''), blob: f, w: bm.width, h: bm.height, at: today() }); } e.target.value = ''; mine = await files.all('img'); draw(); } });
  P.tools.append(btn('+ Мои изображения', () => file.click(), 'pri'), file);
  function draw() {
    hide(); swipers.forEach((s) => s.destroy()); swipers = []; lb?.destroy(); free();
    const own = mine.map((m) => { const u = URL.createObjectURL(m.blob); urls.push(u); return slide(u, u, m.w, m.h, m.name, 'Ваш файл · ' + day(m.at), async () => { await files.del(m.id); mine = await files.all('img'); draw(); }); });
    const shelf = (name, slides, emptyText) => { const show = all.has(name) ? slides : slides.slice(0, 5), rest = slides.length - show.length; if (rest) show.push(h('div.swiper-slide', null, h('button.ntile', { type: 'button', style: 'width:230px;height:144px;align-items:center;justify-content:center', onclick: () => { all.add(name); draw(); } }, h('b', null, 'ещё ' + rest)))); const sw = h('div.swiper', null, h('div.swiper-wrapper', null, show)); return [h('section', null, h('h2', null, name + ' · ' + slides.length), slides.length ? sw : blank({ p: 'studios', title: 'Ваша полка пуста', text: emptyText, action: 'Добавить изображения', onclick: () => file.click() })), slides.length ? sw : null]; };
    const list = [shelf('Мои изображения', own, 'Файлы останутся только в этом браузере.'), ...NOX.map(([n, items]) => shelf(n, items.map(([f, t]) => slide(pic(f, true), pic(f), 1600, 900, t, 'Оригинальная графика NOX · ' + n))))];
    sp.replaceChildren(...list.map((x) => x[0])); swipers = list.map((x) => x[1]).filter(Boolean).map((s) => new window.Swiper(s, { slidesPerView: 'auto', spaceBetween: 8, freeMode: true, mousewheel: { forceToAxis: true } }));
    lb = new Lightbox({ gallery: sp, children: 'a.ph', pswpModule: () => mod('vendor/photoswipe/photoswipe.esm.min.js') }); lb.init();
  }
  mine = await files.all('img'); if (P.dead) return P; draw(); return P;
}

/* ---------- UNV-21 Достижения: инвентарь значков с прогрессом, неоновые рамки; лента по датам (ref19) ---------- */
async function u21(el) {
  const P = screen(el, { id: 'UNV-21', title: 'Достижения', sub: 'Значки открываются по вашим настоящим действиям в пространствах NOX', bg: 'home', areas: "'inv feed'", cols: 'minmax(0,2.6fr) minmax(240px,1fr)' });
  const n = (id, k) => (store(id).get(k, []) || []).length;
  const B = [['✦', 'Первая мысль', 'Узел в «Разуме»', () => n('UNV-04', 'nodes'), 1], ['✺', 'Созвездие мыслей', '10 узлов в «Разуме»', () => n('UNV-04', 'nodes'), 10], ['⌛', 'Летописец', '5 событий в «Биографии»', () => n('UNV-06', 'ev'), 5], ['⌂', 'Смотритель дворца', '10 записей во «Дворце памяти»', () => n('UNV-07', 'mem'), 10], ['☾', 'Сновидец', '7 снов в дневнике', () => n('UNV-09', 'dreams'), 7], ['❖', 'Мастер ателье', '3 версии в «Ателье»', () => n('UNV-10', 'ver'), 3], ['∑', 'Экспериментатор', '5 ячеек в «Лаборатории»', () => n('UNV-11', 'cells'), 5], ['✎', 'Ученик', '50 повторений в «Академии»', () => n('UNV-12', 'log'), 50], ['▲', 'Рост', '4 замера эволюции', () => n('UNV-13', 'marks'), 4], ['✹', 'Изобретатель', '5 идей в «Инновациях»', () => n('UNV-14', 'ideas'), 5], ['♜', 'Зодчий', '5 знаков на карте «Цивилизации»', () => n('UNV-15', 'pts'), 5], ['❂', 'Вожак роя', '6 агентов в «Рое»', () => n('UNV-16', 'agents'), 6], ['▣', 'Прораб', '10 задач в «Проектах»', () => n('UNV-17', 'rows'), 10], ['◔', 'Провидец', '3 сценария в «Предвидении»', () => n('UNV-19', 's'), 3], ['♪', 'Собеседник', '3 нити в «Разговоре»', () => n('UNV-02', 'threads'), 3], ['⚑', 'Долгая вахта', '7 дней с визитом в «Присутствии»', () => Object.keys(store('UNV-01').get('visits', {})).length, 7]];
  const db = P.db, got = db.get('got', {}), fresh = [];
  B.forEach(([, name, , f, need]) => { if (f() >= need && !got[name]) { got[name] = today(); fresh.push(name); } }); db.set('got', got);
  const ip = P.panel('inv', 'Инвентарь'), fp = P.panel('feed', 'Лента по датам');
  P.root.append(h('style', null, '.nxs .bdg{display:flex;flex-direction:column;align-items:center;gap:4px;padding:12px 8px;text-align:center;border:1px solid #ffffff1c;background:#0f0a07aa;clip-path:polygon(12px 0,100% 0,100% calc(100% - 12px),calc(100% - 12px) 100%,0 100%,0 12px)}.nxs .bdg i{font-style:normal;font-size:30px;width:56px;height:56px;display:grid;place-items:center;border-radius:50%;background:#050302;color:#6d6055}.nxs .bdg.on{border-color:#ff9d4a;box-shadow:inset 0 0 18px #ff7a2a66,inset 0 0 2px #ffd9a0;background:#2a1609cc}.nxs .bdg.on i{color:#ffe2b0;box-shadow:0 0 18px #ff8a30aa,0 0 0 1px #ffb060}@media(prefers-reduced-motion:no-preference){.nxs .bdg.on i{animation:nxsorb 5s ease-in-out infinite alternate}}'));
  ip.append(h('div.row', null, ring(Object.keys(got).length / B.length, `открыто ${Object.keys(got).length} из ${B.length}`)), h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px' }, B.map(([g, name, how, f, need]) => { const v = Math.min(f(), need); return h('div.bdg' + (got[name] ? '.on' : ''), null, h('i', { 'aria-hidden': 'true' }, g), h('b', null, name), h('span.mut', null, how), h('span', { style: 'width:100%;height:4px;background:#ffffff18;border-radius:2px' }, h('u', { style: `display:block;height:100%;width:${v / need * 100}%;background:#ff9d4a` })), h('small', null, got[name] ? 'открыт ' + day(got[name]) : `${v} / ${need}`)); })));
  const feed = Object.entries(got).sort((a, b) => b[1].localeCompare(a[1]));
  fp.append(...(feed.length ? feed.map(([name, d]) => h('div.it', null, h('span.chip', null, day(d)), h('span.g', null, name))) : [empty('Пока ни одного значка. Сделайте что-нибудь в любом пространстве UNIVERSE.')]), h('a.btn', { href: '#/p/UNV-04', style: 'text-decoration:none;text-align:center' }, 'Начать с «Разума»'));
  if (fresh.length && !reduced()) { const c = await mod('vendor/confetti/confetti.module.mjs'); if (!P.dead) c.default({ particleCount: 90, spread: 75, origin: { y: .35 }, colors: ['#f3c77a', '#e8a254', '#b9482f'], disableForReducedMotion: true }); }
  return P;
}

/* ---------- UNV-22 Премьера: Media Chrome по центру, карточки-кадры снизу, герой-кадр (ref06) ---------- */
async function u22(el) {
  const P = screen(el, { id: 'UNV-22', title: 'Премьера', sub: 'Показ ваших роликов: плеер, кадры и обложка. Файлы не покидают браузер', bg: 'forge', areas: "'list player' 'list frames'", cols: 'minmax(210px,.7fr) minmax(0,2.8fr)', rows: 'auto auto' });
  await script('vendor/media-chrome/iife/all.js'); if (P.dead) return P;
  const lp = P.panel('list', 'Афиша'), pp = P.panel('player', 'Зал'), fp = P.panel('frames', 'Кадры');
  const video = h('video', { slot: 'media', playsinline: true, preload: 'metadata', crossorigin: 'anonymous', poster: pic('throne'), style: 'width:100%;height:100%;object-fit:contain' });
  const mc = h('media-controller', { style: 'width:100%;aspect-ratio:16/9;max-height:62vh;background:#000;--media-primary-color:#f3e9dc;--media-secondary-color:#1a120ccc;--media-accent-color:#e8a254;--media-control-hover-background:#e8a25433', defaultsubtitles: true });
  mc.append(video, Object.assign(document.createElement('media-control-bar'), {})); const bar = mc.lastChild; for (const t of ['media-play-button', 'media-seek-backward-button', 'media-seek-forward-button', 'media-mute-button', 'media-volume-range', 'media-time-range', 'media-time-display', 'media-playback-rate-button', 'media-pip-button', 'media-fullscreen-button']) bar.append(document.createElement(t));
  pp.append(mc); pp.style.position = 'relative';
  let items = [], cur = null, objUrl = null; P.off(() => { video.pause(); video.removeAttribute('src'); video.load(); if (objUrl) URL.revokeObjectURL(objUrl); });
  const file = h('input', { type: 'file', accept: 'video/*', hidden: true, onchange: async (e) => { const f = e.target.files[0]; if (!f) return; const id = uid(); try { await files.put({ id, kind: 'vid', name: f.name, blob: f, at: today(), frames: [] }); } catch { toast('Файл слишком велик для памяти браузера'); } e.target.value = ''; items = await files.all('vid'); play(id); } });
  const play = (id) => { cur = items.find((x) => x.id === id) || null; if (objUrl) URL.revokeObjectURL(objUrl); objUrl = null; if (cur) { objUrl = URL.createObjectURL(cur.blob); video.src = objUrl; video.poster = cur.hero || ''; } else { video.removeAttribute('src'); video.poster = pic('throne'); video.load(); } draw(); };
  const grab = async (hero) => { if (!cur || !video.videoWidth) return toast('Сначала откройте видео'); const c = h('canvas', { width: 640, height: Math.round(640 * video.videoHeight / video.videoWidth) }); c.getContext('2d').drawImage(video, 0, 0, c.width, c.height); const u = c.toDataURL('image/jpeg', .82); if (hero) { cur.hero = u; video.poster = u; } else cur.frames = [...(cur.frames || []), { t: video.currentTime, u }]; await files.put(cur); draw(); };
  function draw() {
    lp.replaceChildren(btn('+ Добавить ролик', () => file.click(), 'pri'), file, ...(items.length ? items.map((x) => h('div.row', { style: 'flex-wrap:nowrap' }, h('button.ntile', { type: 'button', 'aria-current': String(x.id === cur?.id), style: `flex:1;min-height:80px;${x.hero ? `background-image:url(${x.hero})` : ''}`, onclick: () => play(x.id) }, h('b', { style: 'font-size:12px;overflow-wrap:anywhere' }, x.name), h('small', null, day(x.at))), xbtn(async () => { await files.del(x.id); items = await files.all('vid'); play(cur?.id === x.id ? items[0]?.id : cur?.id); }))) : [empty('Афиша пуста. Добавьте видеофайл со своего устройства.')]));
    pp.panel.querySelector('h2').textContent = cur ? cur.name : 'Зал';
    const fr = cur?.frames || [];
    pp.querySelector(':scope > .nblank')?.remove();
    if (!cur) pp.append(blank({ p: 'video', cls: 'float', title: 'Зал ждёт премьеры', text: 'Ваш ролик не покидает этот браузер.', action: 'Добавить ролик', onclick: () => file.click() }));
    fp.replaceChildren(h('div.row', null, btn('Снять кадр', () => grab(false)), btn('Сделать обложкой', () => grab(true))), h('div.row', { style: 'flex-wrap:nowrap;overflow-x:auto;padding-bottom:4px' }, fr.length ? fr.map((f, i) => h('span', { style: 'position:relative;flex:none' }, h('button.ntile', { type: 'button', style: `width:180px;min-height:100px;background-image:url(${f.u})`, onclick: () => { video.currentTime = f.t; } }, h('small', null, Math.floor(f.t / 60) + ':' + String(Math.floor(f.t % 60)).padStart(2, '0'))), xbtn(async () => { cur.frames = fr.filter((_, k) => k !== i); await files.put(cur); draw(); }))) : empty('Кадры появятся после кнопки «Снять кадр».')));
  }
  items = await files.all('vid'); if (P.dead) return P; draw(); if (items[0]) play(items[0].id); return P;
}

/* ---------- UNV-23 Управление: карточки-метрики, алерты, карта подразделений, кольцо выполнения (ref14) ---------- */
async function u23(el) {
  const P = screen(el, { id: 'UNV-23', title: 'Управление', sub: 'Подразделения и поручения; тревоги считаются по вашим данным и ответам ядра', bg: 'consilium', areas: "'m m m' 'al map ring' 'form map srv'", cols: 'minmax(240px,.9fr) minmax(320px,1.8fr) minmax(220px,.8fr)', rows: 'auto minmax(240px,1fr) auto' });
  const db = P.db, units = () => db.get('u', []), jobs = () => db.get('j', []);
  const mp = P.panel('m', '', { cls: 'bare', frame: false }), al = P.panel('al', 'Тревоги'), mapP = P.panel('map', 'Карта подразделений'), rg = P.panel('ring', 'Выполнение'), fp = P.panel('form', 'Поручения'), sp = P.panel('srv', 'Ядро');
  const box = h('div.chart.fill', { style: 'min-height:360px' }); mapP.append(box); const chart = await P.chart(box, { series: [] });
  const s = h('div'); sp.append(s); P.server(s, '/v7/state/act_queue');
  function draw() {
    const U = units(), J = jobs(), late = J.filter((j) => !j.done && j.due && j.due < today()), idle = U.filter((u) => !J.some((j) => j.u === u && !j.done));
    mp.replaceChildren(h('div.row', { style: 'align-items:stretch' }, card(U.length, 'подразделений'), card(J.filter((j) => !j.done).length, 'открытых поручений'), card(late.length, 'просрочено'), card(J.filter((j) => j.done).length, 'закрыто')));
    const alerts = [...late.map((j) => ['HOLD', `Просрочено: ${j.t}`, j.u]), ...idle.map((u) => ['LOCAL', 'Нет открытых поручений', u]), ...(navigator.onLine ? [] : [['HOLD', 'Нет сети', 'устройство']])];
    al.replaceChildren(...(alerts.length ? alerts.map(([st, t, w]) => h('div.it', null, dot(st), h('span.g', { style: 'white-space:normal' }, t, h('small', null, w)))) : [empty(U.length ? 'Тревог нет.' : 'Добавьте подразделение.')]));
    chart?.set(U.length ? { series: [{ type: 'treemap', roam: false, nodeClick: false, breadcrumb: { show: false }, width: '100%', height: '100%', data: U.map((u) => { const a = J.filter((j) => j.u === u), d = a.filter((j) => j.done).length; return { name: u, value: a.length + 1, itemStyle: { color: a.some((j) => late.includes(j)) ? '#8e2a1a' : a.length && d === a.length ? '#a8742f' : '#3d2816' }, children: a.map((j) => ({ name: j.t, value: 1, itemStyle: { color: j.done ? '#a8742f' : late.includes(j) ? '#b9482f' : '#5a3a20' } })) }; }), upperLabel: { show: true, height: 20, color: '#fff3df' }, label: { color: '#f3e9dc' }, itemStyle: { borderColor: '#0f0a07', borderWidth: 2, gapWidth: 2 } }] } : { title: { text: 'Нет данных: структура не задана', left: 'center', top: 'middle', textStyle: { color: '#b3a28e', fontSize: 13 } }, series: [] });
    veil(mapP, !U.length, { p: 'consilium', title: 'Структура не задана', text: 'Первое подразделение появится на карте.', action: 'Добавить подразделение', onclick: () => goto(fp, '[name=u]') });
    rg.replaceChildren(ring(J.length ? J.filter((j) => j.done).length / J.length : null, 'все поручения', 120), h('div.row', null, U.map((u) => { const a = J.filter((j) => j.u === u); return ring(a.length ? a.filter((j) => j.done).length / a.length : null, u, 62); })));
    fp.replaceChildren(form([['u', 'Новое подразделение', 'text', true]], '+', (o) => { if (!units().includes(o.u)) db.set('u', [...units(), o.u]); draw(); }), ...(U.length ? [form([['t', 'Поручение', 'text', true], ['u', 'Кому', U], ['due', 'Срок', 'date']], 'Выдать', (o) => { db.set('j', [...jobs(), { id: uid(), done: false, ...o }]); draw(); })] : []), ...J.map((j) => h('label.it', null, h('input', { type: 'checkbox', checked: j.done, onchange: (e) => { db.set('j', jobs().map((x) => x.id === j.id ? { ...x, done: e.target.checked } : x)); draw(); } }), h('span.g', null, j.t, h('small', null, j.u + (j.due ? ' · до ' + day(j.due) : ''))), xbtn(() => { db.set('j', jobs().filter((x) => x.id !== j.id)); draw(); }))), U.length ? btn('Очистить структуру', () => { if (confirm('Удалить все подразделения и поручения?')) { db.set('u', []); db.set('j', []); draw(); } }) : '');
  }
  P.on(window, 'online', draw); P.on(window, 'offline', draw); draw(); return P;
}

/* ---------- UNV-24 Убежище: плитки-пространства на фоне пейзажа, мягкое свечение, настройки tweakpane ---------- */
async function u24(el) {
  const P = screen(el, { id: 'UNV-24', title: 'Убежище', sub: 'Тихое место: пейзаж, дыхание, ветер и переходы в пространства', bg: 'bastion_dusk', areas: "'tiles set' 'breath set'", cols: 'minmax(0,3fr) minmax(240px,1fr)', rows: 'auto minmax(220px,1fr)' });
  const { Pane } = await mod('vendor/tweakpane/tweakpane.js'); if (P.dead) return P;
  const db = P.db, SC = { 'Бастион': 'bastion_dusk', 'Кольца': 'rings', 'Зал': 'memory', 'Каньон': 'board', 'Кварталы': 'studio' };
  const S = { scene: 'bastion_dusk', glow: .5, dim: .2, wind: 0, breath: 11, drift: true, ...db.get('set', {}) };
  const tp = P.panel('tiles', 'Пространства', { cls: 'bare', frame: false }), bp = P.panel('breath', 'Дыхание'), sp = P.panel('set', 'Настройки убежища');
  const bg = P.root.querySelector('.nxs-bg'), veil = h('style'); P.root.append(veil);
  tp.append(h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px' }, [['UNV-07', 'Дворец памяти', 'memory'], ['UNV-09', 'Сны', 'spire_night'], ['UNV-08', 'Воображарий', 'translate'], ['UNV-02', 'Разговор', 'chat'], ['UNV-12', 'Академия', 'legal'], ['UNV-20', 'Галерея', 'gate_night'], ['UNV-04', 'Разум', 'code'], ['UNV-01', 'Присутствие', 'voice']].map(([id, n, p]) => h('a.ntile', { href: '#/p/' + id, style: `background-image:url(${pic(p, true)});min-height:130px;border-radius:14px;box-shadow:0 0 24px rgba(232,162,84,var(--glow,.3))` }, h('b', null, n)))));
  const orb = h('div', { style: 'width:120px;height:120px;border-radius:50%;background:radial-gradient(circle,#050302 55%,#f3c77a 58%,#e8a25455 66%,transparent 72%)', 'aria-hidden': 'true' }), cue = h('b', { style: 'font:600 18px Georgia' }, 'Нажмите «Начать»'); let on = false, t0 = 0;
  const start = btn('Начать', () => { on = !on; t0 = performance.now() / 1000; start.textContent = on ? 'Остановить' : 'Начать'; if (!on) { cue.textContent = 'Нажмите «Начать»'; orb.style.transform = ''; } }, 'pri');
  bp.append(h('div', { style: 'display:flex;flex-direction:column;align-items:center;gap:14px;padding:14px' }, orb, cue, start));
  const breathe = () => { if (!on) return; const ph = ((performance.now() / 1000 - t0) % S.breath) / S.breath, inh = ph < .45; const k = inh ? ph / .45 : 1 - (ph - .45) / .55; cue.textContent = inh ? 'Вдох' : 'Выдох'; if (!reduced()) orb.style.transform = `scale(${.75 + k * .6})`; };
  P.every(60, breathe);
  let ac = null, gain = null;
  const wind = () => { if (S.wind > 0 && !ac) { ac = new AudioContext(); const len = ac.sampleRate * 4, b = ac.createBuffer(1, len, ac.sampleRate), d = b.getChannelData(0); let last = 0; for (let i = 0; i < len; i++) { last = (last + .02 * (Math.random() * 2 - 1)) / 1.02; d[i] = last * 3.2; } const src = ac.createBufferSource(); src.buffer = b; src.loop = true; const f = ac.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 520; const lfo = ac.createOscillator(), lg = ac.createGain(); lfo.frequency.value = .07; lg.gain.value = 260; lfo.connect(lg).connect(f.frequency); gain = ac.createGain(); src.connect(f).connect(gain).connect(ac.destination); src.start(); lfo.start(); } if (gain) gain.gain.value = S.wind * .5; };
  P.off(() => ac?.close());
  const apply = () => { bg.style.backgroundImage = `url(${pic(S.scene)})`; bg.style.animationPlayState = S.drift ? 'running' : 'paused'; P.root.style.setProperty('--glow', S.glow); veil.textContent = `.nxs[data-id=UNV-24] .nxs-bg::after{background:rgba(10,7,5,${S.dim})}`; db.set('set', S); };
  const host = h('div', { style: '--tp-base-background-color:#140d08;--tp-input-background-color:#2a1b10;--tp-label-foreground-color:#e9dccb;--tp-input-foreground-color:#fff3df;--tp-button-background-color:#8f4a1f;--tp-button-foreground-color:#fff3df' }); sp.append(host);
  const pane = new Pane({ container: host }); P.off(() => pane.dispose());
  pane.addBinding(S, 'scene', { label: 'пейзаж', options: SC }); pane.addBinding(S, 'glow', { label: 'свечение', min: 0, max: 1 }); pane.addBinding(S, 'dim', { label: 'полумрак', min: 0, max: .85 }); pane.addBinding(S, 'wind', { label: 'ветер', min: 0, max: 1 }); pane.addBinding(S, 'breath', { label: 'цикл, с', min: 6, max: 18, step: 1 }); pane.addBinding(S, 'drift', { label: 'течение' });
  pane.on('change', () => { apply(); wind(); });
  S.wind = 0; pane.refresh(); apply(); return P;
}

export default { 'UNV-17': u17, 'UNV-18': u18, 'UNV-19': u19, 'UNV-20': u20, 'UNV-21': u21, 'UNV-22': u22, 'UNV-23': u23, 'UNV-24': u24 };
