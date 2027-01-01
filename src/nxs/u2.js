/* NOX · UNIVERSE UNV-09..16 */
import { screen, blank, veil, goto, h, btn, xbtn, form, ring, nodata, dot, empty, uid, today, day, pic, script, css, mod, reduced, toast, download, axis, files } from './core.js';
import { core3d } from './fx.js';

const stat = (v, l) => h('div.stat', null, h('b', null, String(v)), h('span', null, l));

/* ---------- UNV-09 Пространство снов: изогнутая фиолетовая панель, горный график-герой, стекло 16–24 px (ref12) ---------- */
async function u09(el) {
  const P = screen(el, { id: 'UNV-09', title: 'Пространство снов', sub: 'Дневник снов: яркость рисует горы, образы собираются в кольца', bg: 'spire', tone: 'violet',
    areas: "'left hero right' 'add add add'", cols: 'minmax(180px,.7fr) minmax(360px,2.6fr) minmax(200px,.8fr)', rows: 'minmax(420px,1fr) auto' });
  const db = P.db, dreams = () => db.get('dreams', []), MOOD = ['тревожный', 'странный', 'спокойный', 'светлый'];
  P.root.append(h('style', null, '.nxs[data-tone=violet] .p{--aug-border-bg:linear-gradient(135deg,#b79cffcc,#7a4fc422 50%,#e8a25488);background:linear-gradient(160deg,rgba(62,38,96,.55),rgba(24,14,40,.72));backdrop-filter:blur(20px) saturate(1.3)}.nxs[data-tone=violet] .p:nth-child(2){transform-origin:center;transform:perspective(1400px) rotateX(4deg)}.nxs[data-tone=violet] h2{color:#cdb8ff}@media(max-width:1000px){.nxs[data-tone=violet] .p:nth-child(2){transform:none}}'));
  const lp = P.panel('left', 'Настроения'), hero = P.panel('hero', 'Горы снов'), rp = P.panel('right', 'Образы'), ap = P.panel('add', 'Записать сон');
  const ch = h('div.chart.fill', { style: 'min-height:260px' }), info = h('ul.list', { style: 'max-height:170px;overflow:auto' }); hero.append(ch, info);
  const chart = await P.chart(ch, { series: [] }); let sel = null;
  const pie = h('div.chart.fill'); lp.append(pie); const pc = await P.chart(pie, { series: [] });
  function draw() {
    const a = [...dreams()].sort((x, y) => x.date.localeCompare(y.date)), last = a.slice(-30);
    chart?.set({ grid: { left: 30, right: 14, top: 24, bottom: 26 }, tooltip: { trigger: 'axis' }, xAxis: axis({ type: 'category', boundaryGap: false, data: last.length ? last.map((d) => d.date.slice(5)) : [''] }), yAxis: axis({ type: 'value', max: 10, min: 0 }),
      graphic: last.length ? [] : [{ type: 'text', left: 'center', top: 'middle', style: { text: 'Нет данных: запишите первый сон', fill: '#cdb8ff', font: '14px Georgia' } }],
      series: [['#b79cff', 1], ['#e8a254', .55]].map(([c, k]) => ({ type: 'line', smooth: .45, symbolSize: k === 1 ? 8 : 0, silent: k !== 1, data: last.map((d) => +(d.vivid * k).toFixed(1)), lineStyle: { width: 2, color: c, shadowColor: c, shadowBlur: 14 }, itemStyle: { color: c }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: c + '99' }, { offset: 1, color: c + '05' }] } } })) });
    veil(hero, !a.length, { p: 'spire', title: 'Горы снов ещё не выросли', text: 'Каждый записанный сон поднимает вершину по своей яркости.', action: 'Записать первый сон', onclick: () => goto(ap, '[name=title]') });
    pc?.set({ series: [{ type: 'pie', radius: ['48%', '72%'], itemStyle: { borderColor: '#1c1030', borderWidth: 2 }, color: ['#b9482f', '#7a4fc4', '#5f86c9', '#f3d9a4'], label: { show: a.length > 0, color: '#e9dccb', fontSize: 10 }, labelLine: { show: a.length > 0 }, data: a.length ? MOOD.map((m) => ({ name: m, value: a.filter((d) => d.mood === m).length })).filter((d) => d.value) : [{ name: 'нет данных', value: 1, itemStyle: { color: '#ffffff14' } }] }] });
    const words = {}; a.forEach((d) => (d.images || '').split(/[,;]+/).map((s) => s.trim().toLowerCase()).filter(Boolean).forEach((w) => { words[w] = (words[w] || 0) + 1; }));
    const top = Object.entries(words).sort((x, y) => y[1] - x[1]).slice(0, 4);
    rp.replaceChildren(...(top.length ? top.map(([w, n]) => ring(n / a.length, w, 82)) : [ring(null, 'образы появятся из записей')]), stat(a.length, 'снов в дневнике'));
    info.replaceChildren(...[...a].reverse().map((d) => h('li.it', { onclick: () => { sel = sel === d.id ? null : d.id; draw(); } }, h('span.chip', null, day(d.date)), h('span.g', { style: sel === d.id ? 'white-space:pre-wrap' : 'white-space:nowrap' }, d.title, sel === d.id ? h('small', null, [d.text, d.images, d.mood].filter(Boolean).join('\n')) : null), xbtn(() => { db.set('dreams', dreams().filter((x) => x.id !== d.id)); draw(); }))));
  }
  ap.append(form([['title', 'Название сна', 'text', true], ['date', 'Дата', 'date', true], ['vivid', 'Яркость 0–10', 'number', true], ['mood', 'Настроение', MOOD], ['images', 'Образы через запятую'], ['text', 'Что снилось', 'area']], 'Записать', (o) => { db.set('dreams', [...dreams(), { id: uid(), ...o, vivid: Math.max(0, Math.min(10, +o.vivid || 0)) }]); draw(); }));
  draw(); return P;
}

/* ---------- UNV-10 Ателье: левая рейка, холст, правый док; стекло и spotlight-кромка (ref21) ---------- */
async function u10(el) {
  const P = screen(el, { id: 'UNV-10', title: 'Ателье', sub: 'Композиции из форм, текста и изображений с точной правкой', bg: 'studio',
    areas: "'rail canvas dock' 'strip strip strip'", cols: '92px minmax(360px,1fr) minmax(230px,280px)', rows: 'minmax(460px,calc(100vh - 290px)) auto' });
  const rail = P.panel('rail', 'Добавить'), cv = P.panel('canvas', 'Холст 1000 × 700'), dock = P.panel('dock', 'Свойства'), strip = P.panel('strip', 'Сохранённые версии');
  P.root.append(h('style', null, '.nxs[data-id=UNV-10] .p{background-image:radial-gradient(260px circle at var(--mx,50%) var(--my,0),#f3c77a26,transparent 70%),linear-gradient(160deg,rgba(38,26,18,.78),rgba(16,11,8,.85))}'));
  P.on(P.root, 'pointermove', (e) => { for (const p of P.grid.children) { const r = p.getBoundingClientRect(); p.style.setProperty('--mx', e.clientX - r.left + 'px'); p.style.setProperty('--my', e.clientY - r.top + 'px'); } });
  await script('vendor/konva/konva.min.js'); if (P.dead) return P; const K = window.Konva, db = P.db, W = 1000, H = 700;
  const box = h('div.fill', { style: 'display:grid;place-items:center;overflow:hidden' }), host = h('div', { style: 'box-shadow:0 14px 44px #000;touch-action:none' }); box.append(host); cv.append(box);
  const stage = new K.Stage({ container: host, width: W, height: H }); P.off(() => stage.destroy());
  const layer = new K.Layer(), ui = new K.Layer(); stage.add(layer, ui); const tr = new K.Transformer({ borderStroke: '#f3c77a', anchorStroke: '#f3c77a', anchorFill: '#1a120c' }); ui.add(tr); let sel = null;
  const paper = () => new K.Rect({ width: W, height: H, fill: '#e9ddc8', name: 'paper', listening: false });
  cv.style.position = 'relative';
  const hint = () => { cv.querySelector(':scope > .nblank')?.remove(); if (layer.getChildren().length <= 1) cv.append(blank({ p: 'spire', cls: 'float', title: 'Чистый лист', text: 'Добавьте форму слева или начните со сцены.', action: 'Поставить сцену', onclick: () => imgNode('bastion_dusk') })); };
  const save = () => { db.set('doc', layer.getChildren().filter((n) => n.name() !== 'paper').map((n) => ({ ...n.toObject(), src: n.getAttr('src') }))); hint(); };
  const wire = (n) => { n.draggable(true); n.on('dragend transformend', () => { save(); drawDock(); }); n.on('pointerdown', () => select(n)); };
  const restore = (list) => { layer.destroyChildren(); layer.add(paper()); for (const o of list) { const n = K.Node.create(JSON.stringify(o)); if (o.src) { const i = new Image(); i.onload = () => { if (!P.dead) { n.image(i); } }; i.src = o.src.startsWith('data:') ? o.src : pic(o.src); n.setAttr('src', o.src); } layer.add(n); wire(n); } select(null); };
  const select = (n) => { sel = n; tr.nodes(n ? [n] : []); drawDock(); };
  stage.on('pointerdown', (e) => { if (e.target === stage) select(null); });
  const place = (n) => { layer.add(n); wire(n); select(n); save(); };
  const C = { x: W / 2, y: H / 2 };
  const ADD = [['Блок', () => new K.Rect({ x: 380, y: 280, width: 240, height: 140, fill: '#8f4a1f' })], ['Круг', () => new K.Circle({ ...C, radius: 90, fill: '#120b07' })], ['Ромб', () => new K.RegularPolygon({ ...C, sides: 4, radius: 100, fill: '#b9482f' })], ['Звезда', () => new K.Star({ ...C, numPoints: 12, innerRadius: 60, outerRadius: 110, fill: '#e8a254' })], ['Линия', () => new K.Line({ points: [250, 350, 750, 350], stroke: '#120b07', strokeWidth: 6, hitStrokeWidth: 20 })], ['Текст', () => new K.Text({ x: 330, y: 320, text: 'NOX HELION', fontSize: 56, fontFamily: 'Georgia', fill: '#120b07' })]];
  const imgNode = (src) => { const n = new K.Image({ x: 250, y: 150, width: 500, height: 320 }); n.setAttr('src', src); const i = new Image(); i.onload = () => { n.image(i); n.height(500 * i.height / i.width); }; i.src = src.startsWith('data:') ? src : pic(src); place(n); };
  const file = h('input', { type: 'file', accept: 'image/*', hidden: true, onchange: (e) => { const f = e.target.files[0]; if (!f) return; const r = new FileReader(); r.onload = () => imgNode(r.result); r.readAsDataURL(f); e.target.value = ''; } });
  rail.append(...ADD.map(([n, f]) => btn(n, () => place(f()))), btn('Фото', () => file.click()), btn('Сцена', () => imgNode(['bastion_dusk', 'spire', 'rings', 'forge'][Math.random() * 4 | 0])), file);
  function drawDock() {
    if (!sel) { dock.replaceChildren(empty('Выберите объект на холсте.'), stat(layer.getChildren().length - 1, 'объектов'), btn('Экспорт PNG', png, 'pri'), btn('Очистить холст', () => { restore([]); save(); })); return; }
    const n = sel, set = (f) => { f(); save(); };
    dock.replaceChildren(h('b', null, n.className), n.className !== 'Image' ? h('label.mut', null, n.className === 'Line' ? 'Цвет линии ' : 'Заливка ', h('input', { type: 'color', value: n.className === 'Line' ? n.stroke() : n.fill(), oninput: (e) => set(() => (n.className === 'Line' ? n.stroke(e.target.value) : n.fill(e.target.value))) })) : null,
      n.className === 'Text' ? h('textarea', { rows: 3, 'aria-label': 'Текст', oninput: (e) => set(() => n.text(e.target.value)) }, n.text()) : null,
      n.className === 'Text' ? h('label.mut', null, 'Кегль', h('input', { type: 'range', min: 12, max: 160, value: n.fontSize(), oninput: (e) => set(() => n.fontSize(+e.target.value)) })) : null,
      h('label.mut', null, 'Непрозрачность', h('input', { type: 'range', min: 5, max: 100, value: n.opacity() * 100, oninput: (e) => set(() => n.opacity(e.target.value / 100)) })),
      h('label.mut', null, 'Свечение', h('input', { type: 'range', min: 0, max: 80, value: n.shadowBlur() || 0, oninput: (e) => set(() => n.setAttrs({ shadowColor: '#e8a254', shadowBlur: +e.target.value })) })),
      h('div.row', null, btn('Выше', () => set(() => n.moveUp())), btn('Ниже', () => set(() => { if (n.zIndex() > 1) n.moveDown(); })), btn('Копия', () => { const c = n.clone({ x: n.x() + 24, y: n.y() + 24 }); c.off(); place(c); }), btn('Удалить', () => { n.destroy(); select(null); save(); })), btn('Экспорт PNG', png, 'pri'));
  }
  function png() { tr.visible(false); const u = stage.toDataURL({ pixelRatio: 1 / stage.scaleX() }); tr.visible(true); download('atelier.png', u); }
  const versions = () => db.get('ver', []);
  const drawStrip = () => strip.replaceChildren(h('div.row', null, btn('Сохранить версию', () => { tr.visible(false); const thumb = stage.toDataURL({ pixelRatio: 140 / stage.width(), mimeType: 'image/jpeg', quality: .6 }); tr.visible(true); db.set('ver', [{ id: uid(), at: new Date().toLocaleString('ru'), thumb, doc: db.get('doc', []) }, ...versions()].slice(0, 12)); drawStrip(); }, 'pri'), ...versions().map((v) => h('span', { style: 'position:relative' }, h('button.ntile', { type: 'button', title: v.at, 'aria-label': 'Открыть версию ' + v.at, style: `width:120px;min-height:72px;background-image:url(${v.thumb})`, onclick: () => { restore(v.doc); save(); } }), xbtn(() => { db.set('ver', versions().filter((x) => x.id !== v.id)); drawStrip(); }))), versions().length ? null : empty('Версий нет.')));
  const fit = () => { const s = Math.min((box.clientWidth - 8) / W, (box.clientHeight - 8) / H); if (s > 0) { stage.scale({ x: s, y: s }); stage.size({ width: W * s, height: H * s }); } };
  const ro = new ResizeObserver(fit); ro.observe(box); P.off(() => ro.disconnect());
  restore(db.get('doc', [])); drawStrip(); fit(); hint(); return P;
}

/* ---------- UNV-11 Лаборатория: эксперименты слева, холст, параметры справа (mathjs + tweakpane) ---------- */
async function u11(el) {
  const P = screen(el, { id: 'UNV-11', title: 'Лаборатория', sub: 'Эксперименты с формулами: меняйте параметры и смотрите результат', bg: 'forge',
    areas: "'exp canvas params' 'exp cells params'", cols: 'minmax(170px,.7fr) minmax(380px,2.4fr) minmax(250px,.9fr)', rows: 'minmax(360px,1fr) auto' });
  const ex = P.panel('exp', 'Эксперименты'), cv = P.panel('canvas', 'Результат'), pr = P.panel('params', 'Параметры'), cl = P.panel('cells', 'Тетрадь вычислений');
  const m = await mod('vendor/mathjs/mathjs.bundle.js'), math = m.create(m.all), { Pane } = await mod('vendor/tweakpane/tweakpane.js'); if (P.dead) return P;
  const limited = math.evaluate.bind(math); math.import({ import: () => { throw new Error('запрещено'); }, createUnit: () => { throw new Error('запрещено'); } }, { override: true });
  const EXP = [['Волна', 'a*sin(b*x + c)'], ['Затухание', 'a*exp(-x/b)*cos(c*x)'], ['Интерференция', 'sin(a*x) + sin(b*x + c)'], ['Рост', 'a/(1+exp(-b*(x-c)))'], ['Парабола', 'a*x^2 + b*x + c'], ['Резонанс', 'a/sqrt((b^2-x^2)^2+(c*x)^2+0.1)']];
  const db = P.db; let cur = db.get('cur', 0); const PAR = db.get('par', { a: 2, b: 1.5, c: 1, from: 0, to: 12, formula: EXP[cur][1] });
  const box = h('div.chart.fill', { style: 'min-height:340px' }), err = h('p.mut'); cv.append(box, err);
  const chart = await P.chart(box, { series: [] });
  const paint = () => { db.set('par', PAR); try { const f = math.compile(PAR.formula), n = 300, pts = []; for (let i = 0; i <= n; i++) { const x = PAR.from + (PAR.to - PAR.from) * i / n, y = f.evaluate({ x, a: PAR.a, b: PAR.b, c: PAR.c }); if (typeof y === 'number' && isFinite(y)) pts.push([+x.toFixed(4), +y.toFixed(5)]); } err.textContent = `y = ${PAR.formula} · точек ${pts.length}`; chart?.set({ grid: { left: 46, right: 16, top: 16, bottom: 44 }, tooltip: { trigger: 'axis' }, dataZoom: [{ type: 'slider', height: 16, bottom: 6, borderColor: '#e8a25440', textStyle: { color: '#bfae97' } }], xAxis: axis({ type: 'value', min: PAR.from, max: PAR.to }), yAxis: axis({ type: 'value', scale: true }), series: [{ type: 'line', showSymbol: false, data: pts, lineStyle: { width: 2.5, shadowColor: '#e8a254', shadowBlur: 12 }, areaStyle: { opacity: .12 } }] }); } catch (e) { err.textContent = 'Ошибка формулы: ' + e.message; } };
  const host = h('div', { style: '--tp-base-background-color:#140d08;--tp-input-background-color:#2a1b10;--tp-label-foreground-color:#e9dccb;--tp-input-foreground-color:#fff3df;--tp-button-background-color:#8f4a1f;--tp-button-foreground-color:#fff3df' }); pr.append(host);
  let pane; const mk = () => { pane?.dispose(); pane = new Pane({ container: host }); pane.addBinding(PAR, 'formula', { label: 'y =' }); for (const k of ['a', 'b', 'c']) pane.addBinding(PAR, k, { min: -10, max: 10, step: .1 }); pane.addBinding(PAR, 'from', { label: 'x от', step: 1 }); pane.addBinding(PAR, 'to', { label: 'x до', step: 1 }); pane.on('change', paint); }; P.off(() => pane?.dispose());
  const drawEx = () => ex.replaceChildren(...EXP.map(([n, f], i) => h('button.it', { type: 'button', 'aria-current': String(i === cur), onclick: () => { cur = i; db.set('cur', i); PAR.formula = f; drawEx(); mk(); paint(); } }, h('i.orb', null, n[0]), h('span.g', null, n, h('small', null, f)))), btn('Экспорт CSV', () => { const o = chart?.raw.getOption().series[0].data || []; download('experiment.csv', 'x,y\n' + o.map((p) => p.join(',')).join('\n'), 'text/csv'); }));
  const cells = () => db.get('cells', []); const out = h('ul.list');
  const drawCells = () => { const scope = {}; out.replaceChildren(...cells().map((c, i) => { let r; try { r = math.format(limited(c.src, scope), { precision: 10 }); } catch (e) { r = '⚠ ' + e.message; } return h('li.it', null, h('span.chip', null, '[' + (i + 1) + ']'), h('span.g', null, h('code', null, c.src), h('small', null, '→ ' + r)), xbtn(() => { db.set('cells', cells().filter((x) => x.id !== c.id)); drawCells(); })); })); };
  cl.append(form([['src', 'Выражение: m = 12 kg; 5 inch to cm; det([1,2;3,4])', 'text', true]], 'Вычислить', (o) => { db.set('cells', [...cells(), { id: uid(), src: o.src }]); drawCells(); }), out, cells().length ? '' : h('p.mut', null, 'Переменные сохраняются между ячейками по порядку.'));
  drawEx(); mk(); paint(); drawCells(); return P;
}

/* ---------- UNV-12 Академия: колонка-документ, карточки, прогресс-кольца, нижняя навигация; повторение ts-fsrs ---------- */
async function u12(el) {
  const P = screen(el, { id: 'UNV-12', title: 'Академия', sub: 'Карточки с интервальным повторением: ваши знания по расписанию памяти', bg: 'legal',
    areas: "'side doc rings' 'nav nav nav'", cols: 'minmax(200px,.8fr) minmax(360px,2fr) minmax(190px,.7fr)', rows: 'minmax(460px,1fr) auto' });
  const F = await mod('vendor/fsrs/ts-fsrs.mjs'); if (P.dead) return P;
  const sch = F.fsrs({ enable_fuzz: true }), db = P.db, cards = () => db.get('cards', []), log = () => db.get('log', []);
  const side = P.panel('side', 'Колоды'), doc = P.panel('doc', 'Занятие'), rg = P.panel('rings', 'Прогресс'), nav = P.panel('nav', '');
  let tab = 'rep', deck = null, shown = false;
  const decks = () => [...new Set(cards().map((c) => c.deck))];
  const due = () => cards().filter((c) => (!deck || c.deck === deck) && new Date(c.fsrs.due) <= new Date()).sort((a, b) => a.fsrs.due.localeCompare(b.fsrs.due));
  const rate = (c, r) => { const res = sch.next({ ...c.fsrs, due: new Date(c.fsrs.due), last_review: c.fsrs.last_review ? new Date(c.fsrs.last_review) : undefined }, new Date(), r); db.set('cards', cards().map((x) => x.id === c.id ? { ...x, fsrs: JSON.parse(JSON.stringify(res.card)) } : x)); db.set('log', [...log(), { d: today(), r }].slice(-3000)); shown = false; draw(); };
  function draw() {
    const all = cards(), q = due();
    side.replaceChildren(h('button.it', { type: 'button', 'aria-current': String(!deck), onclick: () => { deck = null; draw(); } }, h('span.g', null, 'Все колоды'), h('span.chip', null, all.length)), ...decks().map((d) => h('button.it', { type: 'button', 'aria-current': String(deck === d), onclick: () => { deck = d; draw(); } }, h('i.orb', null, d[0]), h('span.g', null, d), h('span.chip', null, all.filter((c) => c.deck === d).length))), h('h2', null, 'Новая карточка'), form([['deck', 'Колода', 'text', true], ['q', 'Вопрос', 'area'], ['a', 'Ответ', 'area']], 'Добавить', (o, f) => { if (!o.q.trim()) return toast('Пустой вопрос'); db.set('cards', [...cards(), { id: uid(), deck: o.deck.trim(), q: o.q, a: o.a, fsrs: JSON.parse(JSON.stringify(F.createEmptyCard())) }]); draw(); }));
    if (tab === 'rep') { const c = q[0]; doc.replaceChildren(...(c ? [h('div.mut', null, `${c.deck} · в очереди ${q.length}`), h('article', { style: 'padding:26px;border-radius:14px;background:#ffffff0a;border:1px solid #e8a25440;font:19px/1.5 Georgia,serif;white-space:pre-wrap;min-height:170px' }, c.q), shown ? h('article', { style: 'padding:20px;border-radius:14px;background:#e8a25416;white-space:pre-wrap;font-size:15px' }, c.a || '—') : btn('Показать ответ', () => { shown = true; draw(); }, 'pri'), shown ? h('div.row', null, [['Забыл', F.Rating.Again], ['Трудно', F.Rating.Hard], ['Хорошо', F.Rating.Good], ['Легко', F.Rating.Easy]].map(([n, r]) => btn(n, () => rate(c, r)))) : null] : [all.length ? empty('Сейчас повторять нечего.') : blank({ p: 'training', title: 'Колода пуста', text: 'Первая карточка запустит расписание повторений.', action: 'Создать карточку', onclick: () => goto(P.root, 'form input') }), all.length ? stat(new Date(all.map((x) => x.fsrs.due).sort()[0]).toLocaleString('ru'), 'следующее повторение') : h('div')])); }
    else if (tab === 'list') doc.replaceChildren(...(all.filter((c) => !deck || c.deck === deck).map((c) => h('div.it', null, h('span.g', null, c.q, h('small', null, c.a)), h('span.chip', null, day(c.fsrs.due)), xbtn(() => { db.set('cards', cards().filter((x) => x.id !== c.id)); draw(); })))), all.length ? btn('Экспорт', () => download('academy.json', JSON.stringify(all))) : empty('Карточек нет.'));
    else { const box = h('div.chart.fill', { style: 'min-height:300px' }); doc.replaceChildren(h('h2', null, 'Повторения за 14 дней'), box); const ds = Array.from({ length: 14 }, (_, i) => new Date(Date.now() - (13 - i) * 864e5).toLocaleDateString('sv')), L = log(); P.chart(box, { grid: { left: 30, right: 10, top: 10, bottom: 24 }, xAxis: axis({ type: 'category', data: ds.map((d) => d.slice(8)) }), yAxis: axis({ type: 'value', minInterval: 1 }), series: [{ type: 'bar', stack: 's', name: 'вспомнил', data: ds.map((d) => L.filter((x) => x.d === d && x.r > 1).length) }, { type: 'bar', stack: 's', name: 'забыл', data: ds.map((d) => L.filter((x) => x.d === d && x.r === 1).length) }] }); }
    const L = log(), tl = L.filter((x) => x.d === today());
    rg.replaceChildren(ring(all.length ? 1 - all.filter((c) => new Date(c.fsrs.due) <= new Date()).length / all.length : null, 'не в долгу'), ring(L.length ? L.filter((x) => x.r > 1).length / L.length : null, 'вспоминаете'), ring(all.length ? all.filter((c) => c.fsrs.state === 2).length / all.length : null, 'закреплено'), stat(tl.length, 'повторений сегодня'), h('div.row', null, tl.slice(-40).map((x) => h('span', { style: `color:${x.r > 1 ? '#f3c77a' : '#b9482f'}` }, x.r > 1 ? '✓' : '✕'))));
    nav.replaceChildren(h('div.row', { style: 'justify-content:center' }, [['rep', 'Повторение'], ['list', 'Карточки'], ['stat', 'Статистика']].map(([k, n]) => h('button.btn', { type: 'button', 'aria-selected': String(tab === k), onclick: () => { tab = k; draw(); } }, n))));
  }
  draw(); return P;
}

/* ---------- UNV-13 Эволюция: стеклянные метрики, радар 7 осей, прогресс-кольца, поток навыков ---------- */
async function u13(el) {
  const P = screen(el, { id: 'UNV-13', title: 'Эволюция', sub: 'Что растёт: ваши замеры по семи осям; оценки ядра — только с сервера', bg: 'board',
    areas: "'m m m' 'radar flow srv' 'add hist goals'", cols: 'minmax(280px,1.1fr) minmax(320px,1.4fr) minmax(220px,.8fr)', rows: 'auto minmax(330px,1fr) auto' });
  const AX = ['Знания', 'Мышление', 'Речь', 'Код', 'Творчество', 'Память', 'Самостоятельность'], db = P.db, marks = () => db.get('marks', []), skills = () => db.get('skills', []), goals = () => db.get('goals', []);
  const mp = P.panel('m', '', { cls: 'bare', frame: false }), rp = P.panel('radar', 'Радар развития'), fp = P.panel('flow', 'Поток: источник → навык'), ap = P.panel('add', 'Замер и навык'), gp = P.panel('goals', 'Цели'), sp = P.panel('srv', 'Оценка ядра'), hsp = P.panel('hist', 'Часы по навыкам');
  const a = h('div'); sp.append(a); P.server(a, '/v7/state/eval_top');
  const rb = h('div.chart.fill', { style: 'min-height:300px' }), fb = h('div.chart.fill', { style: 'min-height:300px' }); rp.append(rb); fp.append(fb);
  const rc = await P.chart(rb, { series: [] }), fc = await P.chart(fb, { series: [] });
  const hb = h('div.chart.fill', { style: 'min-height:230px' }); hsp.append(hb); const hc = await P.chart(hb, { series: [] });
  function draw() {
    const M = marks(), last = M.at(-1), prev = M.at(-2), S = skills(), G = goals();
    const avg = (x) => x ? x.v.reduce((s, y) => s + y, 0) / x.v.length : null;
    mp.replaceChildren(h('div.row', { style: 'align-items:stretch' }, ...[[last ? avg(last).toFixed(1) : '—', 'средний балл'], [last && prev ? (avg(last) - avg(prev) >= 0 ? '+' : '') + (avg(last) - avg(prev)).toFixed(1) : '—', 'к прошлому замеру'], [M.length, 'замеров'], [S.length, 'навыков'], [G.filter((g) => g.done).length + ' / ' + G.length, 'целей взято']].map(([v, l]) => h('div.p', { style: 'flex:1;min-width:110px', 'data-augmented-ui': 'tl-clip br-clip border' }, stat(v, l)))));
    rc?.set({ radar: { indicator: AX.map((n) => ({ name: n, max: 10 })), radius: '64%', axisName: { color: '#e9dccb', fontSize: 11 }, splitArea: { areaStyle: { color: ['#ffffff05', '#e8a25410'] } }, splitLine: { lineStyle: { color: '#e8a25440' } }, axisLine: { lineStyle: { color: '#e8a25440' } } }, title: M.length ? {} : { text: 'Нет данных: внесите замер', left: 'center', bottom: 4, textStyle: { color: '#b3a28e', fontSize: 12 } }, legend: { bottom: 0, textStyle: { color: '#bfae97' } }, series: [{ type: 'radar', data: [last && { name: 'сейчас', value: last.v, areaStyle: { opacity: .3 } }, prev && { name: 'раньше', value: prev.v, lineStyle: { type: 'dashed' } }].filter(Boolean) }] });
    veil(rp, !M.length, { p: 'board', title: 'Радар ещё пуст', text: 'Оцените семь осей ползунками — это будет первый замер.', action: 'Оценить себя', onclick: () => goto(ap, 'input[type=range]') });
    veil(fp, !S.length, { p: 'rings', title: 'Поток навыков', text: 'Укажите, откуда пришёл навык и сколько часов заняло.', action: 'Добавить навык', onclick: () => goto(ap, '[name=name]') });
    veil(hsp, !S.length, { p: 'forge', title: 'Гистограмма часов', text: 'Появится вместе с первым навыком.' });
    const hrs = {}; S.forEach((s) => { hrs[s.name] = (hrs[s.name] || 0) + (+s.hours || 0); });
    hc?.set({ grid: { left: 36, right: 8, top: 16, bottom: 28 }, tooltip: {}, xAxis: axis({ type: 'category', data: Object.keys(hrs) }), yAxis: axis({ type: 'value', name: 'ч' }), series: [{ type: 'bar', barMaxWidth: 34, data: Object.values(hrs), itemStyle: { borderRadius: [6, 6, 0, 0], color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: '#f3c77a' }, { offset: 1, color: '#8f4a1f' }] } } }] });
    const names = [...new Set(S.flatMap((s) => ['↘ ' + s.from, s.name]))];
    fc?.set(S.length ? { series: [{ type: 'sankey', left: 8, right: 110, data: names.map((name) => ({ name })), links: S.map((s) => ({ source: '↘ ' + s.from, target: s.name, value: s.hours || 1 })), label: { color: '#e9dccb', fontSize: 11 }, lineStyle: { color: 'gradient', opacity: .45 }, nodeWidth: 10 }] } : { title: { text: 'Нет данных: добавьте навык', left: 'center', top: 'middle', textStyle: { color: '#b3a28e', fontSize: 13 } }, series: [] });
    gp.replaceChildren(form([['t', 'Новая цель', 'text', true]], '+', (o) => { db.set('goals', [...goals(), { id: uid(), t: o.t, done: false }]); draw(); }), ring(G.length ? G.filter((g) => g.done).length / G.length : null, 'цели'), ...G.map((g) => h('label.it', null, h('input', { type: 'checkbox', checked: g.done, onchange: (e) => { db.set('goals', goals().map((x) => x.id === g.id ? { ...x, done: e.target.checked } : x)); draw(); } }), h('span.g', { style: g.done ? 'text-decoration:line-through;opacity:.6' : '' }, g.t), xbtn(() => { db.set('goals', goals().filter((x) => x.id !== g.id)); draw(); }))));
  }
  const sliders = AX.map((n) => h('input', { type: 'range', min: 0, max: 10, value: 5, 'aria-label': n }));
  ap.append(...AX.map((n, i) => h('label.row', { style: 'flex-wrap:nowrap' }, h('span', { style: 'width:120px' }, n), sliders[i])), btn('Сохранить замер', () => { db.set('marks', [...marks(), { at: today(), v: sliders.map((s) => +s.value) }].slice(-100)); draw(); }, 'pri'), h('h2', null, 'Навык'), form([['name', 'Навык', 'text', true], ['from', 'Откуда (книга, практика…)', 'text', true], ['hours', 'Часы', 'number']], 'Добавить', (o) => { db.set('skills', [...skills(), { id: uid(), name: o.name, from: o.from, hours: +o.hours || 1 }]); draw(); }));
  if (marks().length) marks().at(-1).v.forEach((v, i) => { sliders[i].value = v; });
  draw(); return P;
}

/* ---------- UNV-14 Инновации: карточки идей с источниками и кольцом зрелости; лента тем справа ---------- */
function u14(el) {
  const P = screen(el, { id: 'UNV-14', title: 'Инновации', sub: 'Идеи с источниками и степенью зрелости', bg: 'chat',
    areas: "'add cards trend'", cols: 'minmax(230px,.8fr) minmax(360px,2.4fr) minmax(210px,.8fr)' });
  const STAGE = ['искра', 'проверка', 'прототип', 'в деле'], db = P.db, ideas = () => db.get('ideas', []); let q = '', tag = '';
  P.tools.append(h('input', { type: 'search', placeholder: 'Поиск идей', 'aria-label': 'Поиск идей', oninput: (e) => { q = e.target.value.toLowerCase(); draw(); } }), btn('Экспорт', () => download('ideas.json', JSON.stringify(ideas(), null, 1))));
  const ap = P.panel('add', 'Новая идея'), cp = P.panel('cards', 'Идеи'), tp = P.panel('trend', 'Темы и тренды'), grid = h('div', { style: 'display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:8px' }); cp.append(grid);
  ap.append(form([['title', 'Идея одной строкой', 'text', true], ['text', 'В чём суть', 'area'], ['src', 'Источники (ссылки через пробел)', 'area'], ['tags', 'Темы через запятую']], 'Добавить', (o) => { db.set('ideas', [{ id: uid(), ...o, stage: 0, at: today() }, ...ideas()]); draw(); }));
  const feed = h('div'), upd = (id, p) => { db.set('ideas', ideas().map((x) => x.id === id ? { ...x, ...p } : x)); draw(); };
  const tagsOf = (i) => (i.tags || '').split(',').map((s) => s.trim()).filter(Boolean);
  function draw() {
    const a = ideas(), L = a.filter((i) => (i.title + i.text + i.tags).toLowerCase().includes(q) && (!tag || tagsOf(i).includes(tag)));
    grid.replaceChildren(...(L.length ? L.map((i) => h('article', { style: 'display:flex;flex-direction:column;gap:6px;padding:10px;border-radius:12px;border:1px solid #e8a25440;background:linear-gradient(180deg,#ffffff0d,#0000)' }, h('div.row.between', { style: 'flex-wrap:nowrap;align-items:flex-start' }, h('b', { style: 'font:600 15px Georgia' }, i.title), ring((i.stage + 1) / 4, STAGE[i.stage], 58)), h('p', { style: 'margin:0;white-space:pre-wrap' }, i.text), h('div.row', null, (i.src || '').split(/\s+/).filter(Boolean).map((u, k) => /^https?:\/\//.test(u) ? h('a.chip', { href: u, target: '_blank', rel: 'noopener noreferrer' }, '↗ ' + u.replace(/^https?:\/\/(www\.)?/, '').split('/')[0]) : h('span.chip', null, u)), i.src ? null : h('span.mut', null, 'без источников')), h('div.row', null, btn('Созрела →', () => upd(i.id, { stage: Math.min(3, i.stage + 1) })), btn('← назад', () => upd(i.id, { stage: Math.max(0, i.stage - 1) })), xbtn(() => { db.set('ideas', ideas().filter((x) => x.id !== i.id)); draw(); })))) : [a.length ? empty('Ничего не найдено.') : h('div', { style: 'grid-column:1/-1;display:flex;flex-direction:column' }, blank({ p: 'chat', title: 'Первая искра', text: 'Идея одной строкой — дальше ведите её от искры до дела.', action: 'Записать идею', onclick: () => goto(ap, '[name=title]') }))]));
    const cnt = {}; a.forEach((i) => tagsOf(i).forEach((t) => { cnt[t] = (cnt[t] || 0) + 1; }));
    const top = Object.entries(cnt).sort((x, y) => y[1] - x[1]);
    tp.replaceChildren(h('div.row', null, top.length ? top.map(([t, n]) => h('button.btn', { type: 'button', 'aria-pressed': String(tag === t), onclick: () => { tag = tag === t ? '' : t; draw(); } }, `${t} · ${n}`)) : empty('Темы появятся из ваших идей.')), h('h2', null, 'Этапы'), ...STAGE.map((s, k) => h('div.it', null, h('span.g', null, s), h('span.chip', null, a.filter((i) => i.stage === k).length))), h('h2', null, 'Внешние тренды'), feed);
  }
  draw(); P.server(feed, '/api/trends'); return P;
}

/* ---------- UNV-15 Цивилизация: осевая симметрия, знамёна, колосс в конце оси; план города на three (ref27). Без планет (ТЗ: запрет владельца) ---------- */
async function u15(el) {
  const P = screen(el, { id: 'UNV-15', title: 'Цивилизация', sub: 'Ваш город вдоль оси: поселения, цитадели, стройки, порты. Нажмите на землю, чтобы поставить знак', bg: 'video',
    areas: "'lb map rb'", cols: 'minmax(210px,.75fr) minmax(380px,2.6fr) minmax(220px,.75fr)', rows: 'minmax(540px,calc(100vh - 190px))' });
  const lp = P.panel('lb', 'Знамёна'), gp = P.panel('map', 'Ось города'), rp = P.panel('rb', 'Поселения');
  P.root.append(h('style', null, '.nxs[data-id=UNV-15] .flag{height:130px;clip-path:polygon(0 0,100% 0,100% 100%,50% 82%,0 100%);background:linear-gradient(#b42a1c,#6a1209);display:grid;place-items:center;flex:1}.nxs[data-id=UNV-15] .flag i{width:30px;height:30px;transform:rotate(45deg);background:#0a0705;box-shadow:0 0 0 2px #f3c77a}.nxs[data-id=UNV-15] .hint{position:absolute;left:50%;bottom:10px;translate:-50% 0;display:flex;gap:10px;align-items:center;background:#0e0906e0;border:1px solid #f3c77a88;border-radius:30px;padding:6px 8px 6px 16px;white-space:nowrap;font-size:12px}@media(max-width:600px){.nxs[data-id=UNV-15] .hint{white-space:normal;width:94%}}@media(prefers-reduced-motion:no-preference){.nxs[data-id=UNV-15] .flag{animation:flag 5s ease-in-out infinite alternate;transform-origin:top}@keyframes flag{to{transform:skewX(2.4deg) scaleY(1.03)}}}'));
  const db = P.db, KIND = ['город', 'цитадель', 'стройка', 'порт'], pts = () => db.get('pts', []).filter((p) => Number.isFinite(p.x)); let kind = KIND[0], sel = null;
  const nameIn = h('input', { placeholder: 'Название (необязательно)', 'aria-label': 'Название знака' });
  lp.append(h('div.row', { style: 'flex-wrap:nowrap' }, h('div.flag', null, h('i')), h('div.flag', null, h('i'))), h('h2', null, 'Что ставить'), h('div.row', null, KIND.map((k) => h('button.btn', { type: 'button', 'aria-pressed': String(k === kind), onclick: (e) => { kind = k; for (const b of e.target.parentElement.children) b.setAttribute('aria-pressed', String(b === e.target)); } }, k))), nameIn, h('div.ntile', { style: `background-image:url(${pic('spire', true)});min-height:170px;cursor:default` }, h('b', null, 'Колосс оси'), h('small', null, 'центр вашего мира')));
  const T = await import('../../vendor/three/three.module.js'); if (P.dead) return P;
  const box = h('div.fill', { style: 'position:relative;min-height:480px;overflow:hidden;border-radius:10px;touch-action:pan-y;cursor:crosshair' }); gp.append(box);
  let R; try { R = new T.WebGLRenderer({ antialias: true }); } catch { box.append(nodata('WebGL недоступен — список поселений справа')); }
  const sc = new T.Scene(); sc.background = new T.Color(0x6b4527); sc.fog = new T.Fog(0x8a5c34, 20, 52);
  const cam = new T.PerspectiveCamera(46, 1, .1, 120);
  sc.add(new T.HemisphereLight(0xffe0b0, 0x2a160a, 1.7)); const sun = new T.DirectionalLight(0xffd29a, 2.4); sun.position.set(-8, 12, 6); sc.add(sun);
  const M = (c, e = 0) => new T.MeshStandardMaterial({ color: c, roughness: .85, emissive: e });
  const stone = M(0x3a281b), dark = M(0x1c120c), lit = new T.MeshBasicMaterial({ color: 0xffe3ad }), red = new T.MeshStandardMaterial({ color: 0xa8271a, side: T.DoubleSide, emissive: 0x2a0602 });
  const cube = (w, ht, d, m, x, y, z, parent = sc) => { const o = new T.Mesh(new T.BoxGeometry(w, ht, d), m); o.position.set(x, y, z); parent.add(o); return o; };
  const ground = new T.Mesh(new T.PlaneGeometry(60, 60), M(0x8a6038)); ground.rotation.x = -Math.PI / 2; sc.add(ground);
  const grid3 = new T.GridHelper(40, 40, 0xc99a62, 0xa27648); grid3.position.y = .01; sc.add(grid3);
  cube(1.6, .04, 30, M(0x241509), 0, .03, 0); for (let z = -13; z <= 12; z += 1.1) for (const s of [-.9, .9]) cube(.08, .12, .08, lit, s, .1, z);
  for (let k = 0; k < 7; k++) cube(3.4 - k * .44, 1.1, 3.4 - k * .44, k % 2 ? dark : stone, 0, .55 + k * 1.1, -15);
  cube(.12, 3, .12, lit, 0, 8.8, -15); cube(.5, 1.2, .08, lit, 0, .7, -13.28);
  const halo = new T.Mesh(new T.TorusGeometry(2.6, .09, 10, 72), lit); halo.position.set(0, 7, -15.6); sc.add(halo);
  const disc = new T.Mesh(new T.CircleGeometry(2.25, 64), new T.MeshBasicMaterial({ color: 0x050302, fog: false })); disc.position.set(0, 7, -15.7); sc.add(disc);
  const flags = [];
  for (let i = 0; i < 6; i++) for (const s of [-1, 1]) { const z = -10 + i * 3.6; cube(.35, 3.6, .35, dark, s * 2.3, 1.8, z); cube(.45, .2, .45, lit, s * 2.3, 3.7, z); const g = new T.PlaneGeometry(.75, 2.2, 6, 10), f = new T.Mesh(g, red); f.position.set(s * 2.3, 2.2, z + .22); sc.add(f); flags.push({ g, base: g.attributes.position.array.slice(), ph: i + s }); }
  for (let i = 0; i < 60; i++) { const s = i % 2 ? 1 : -1, j = Math.floor(i / 2), ht = 1 + ((j * 37) % 23) / 6; cube(1.1, ht, 1.1, j % 3 ? stone : dark, s * (9 + (j % 3) * 1.7), ht / 2, -16 + Math.floor(j / 3) * 3); }
  const town = new T.Group(); sc.add(town);
  const label = (text) => { const c = document.createElement('canvas'); c.width = 320; c.height = 64; const g = c.getContext('2d'); g.fillStyle = 'rgba(14,9,6,.85)'; g.roundRect(0, 6, 320, 52, 14); g.fill(); g.fillStyle = '#fff3df'; g.font = '30px Georgia'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text.slice(0, 18), 160, 33); const s = new T.Sprite(new T.SpriteMaterial({ map: new T.CanvasTexture(c), depthTest: false })); s.scale.set(2.6, .52, 1); return s; };
  const SHAPE = {
    'город': (g) => { for (const [x, z, ht] of [[0, 0, 1.3], [.55, .2, .8], [-.5, .35, .9], [.15, -.55, .65], [-.45, -.4, .5]]) { cube(.42, ht, .42, stone, x, ht / 2, z, g); cube(.1, .1, .02, lit, x, ht * .7, z + .22, g); } return 1.3; },
    'цитадель': (g) => { cube(1.3, .5, 1.3, dark, 0, .25, 0, g); cube(.8, 1.8, .8, stone, 0, 1.4, 0, g); cube(.9, .18, .9, red, 0, 2.4, 0, g); cube(.08, .9, .08, lit, 0, 2.9, 0, g); return 3.3; },
    'стройка': (g) => { const w = new T.LineSegments(new T.EdgesGeometry(new T.BoxGeometry(1, 1.4, 1)), new T.LineBasicMaterial({ color: 0xffe3ad })); w.position.y = .7; g.add(w); cube(1, .45, 1, stone, 0, .22, 0, g); cube(.08, 2, .08, dark, .6, 1, 0, g); cube(1, .06, .06, dark, .15, 2, 0, g); return 2; },
    'порт': (g) => { cube(1.7, .18, 1.1, dark, 0, .09, 0, g); for (const x of [-.6, 0, .6]) cube(.12, 1.2, .12, stone, x, .6, -.3, g); cube(1.4, .08, .08, lit, 0, 1.2, -.3, g); return 1.3; },
  };
  let look = 0; const paint = (t) => { if (!R) return; flags.forEach((f) => { const a = f.g.attributes.position.array; for (let i = 0; i < a.length; i += 3) a[i + 2] = Math.sin(t * 2.2 + f.base[i + 1] * 3 + f.ph) * .11 * (1.1 - f.base[i + 1]) ; f.g.attributes.position.needsUpdate = true; }); halo.rotation.z = t * .1; const far = cam.aspect < 1 ? 1.5 : 1; cam.position.set(Math.sin(look) * 20 * far, 10 * far, Math.cos(look) * 17 * far); cam.lookAt(0, 1.6, -3); R.render(sc, cam); };
  const hint = h('div.hint'); box.append(hint);
  function draw() {
    const a = pts();
    town.traverse((o) => { o.geometry?.dispose(); o.material?.map?.dispose(); }); town.clear();
    for (const p of a) { const g = new T.Group(); g.position.set(p.x, 0, p.z); g.userData.id = p.id; const top = SHAPE[p.kind](g); const l = label(p.name); l.position.y = top + .55; g.add(l); const ring = new T.Mesh(new T.RingGeometry(.95, p.id === sel ? 1.35 : 1.05, 40), lit); ring.rotation.x = -Math.PI / 2; ring.position.y = .05; g.add(ring); town.add(g); }
    hint.replaceChildren(...(a.length ? [h('span', null, `Знаков: ${a.length}. Нажмите на землю, чтобы добавить «${kind}».`)] : [h('span', null, 'Карта чиста. Нажмите на землю у оси.'), h('button.btn.pri', { type: 'button', onclick: (e) => { e.stopPropagation(); put(-4.5, 3); } }, 'Заложить первый')]));
    rp.replaceChildren(stat(a.length, 'знаков на карте'), ...KIND.map((k) => h('div.it', null, h('span.g', null, k), h('span.chip', null, a.filter((p) => p.kind === k).length))), h('h2', null, 'Список'), ...(a.length ? a.map((p) => h('div.it', { 'aria-current': String(p.id === sel) }, h('button.it', { type: 'button', style: 'border:0;padding:0;background:none', onclick: () => { sel = p.id; draw(); } }, h('span.g', null, p.name, h('small', null, p.kind))), xbtn(() => { db.set('pts', pts().filter((x) => x.id !== p.id)); draw(); }))) : [empty('Здесь появятся ваши поселения.')]), h('div.row', null, btn('Экспорт JSON', () => download('civilizaciya.json', JSON.stringify(pts(), null, 1))), btn('Снимок PNG', () => { if (!R) return; paint(0); download('civilizaciya.png', R.domElement.toDataURL('image/png')); })));
    paint(0);
  }
  const put = (x, z) => { const n = { id: uid(), name: nameIn.value.trim() || `${kind[0].toUpperCase()}${kind.slice(1)} ${pts().filter((p) => p.kind === kind).length + 1}`, kind, x: Math.round(x * 10) / 10, z: Math.round(z * 10) / 10 }; nameIn.value = ''; sel = n.id; db.set('pts', [...pts(), n]); draw(); };
  if (R) {
    R.setPixelRatio(Math.min(devicePixelRatio, 1.5)); R.domElement.style.cssText = 'position:absolute;inset:0;width:100%;height:100%'; box.prepend(R.domElement);
    const size = () => { const w = box.clientWidth, ht = box.clientHeight; if (!w || !ht) return; R.setSize(w, ht, false); cam.aspect = w / ht; cam.updateProjectionMatrix(); paint(0); };
    const ro = new ResizeObserver(size); ro.observe(box); P.off(() => { ro.disconnect(); sc.traverse((o) => o.geometry?.dispose()); R.dispose(); R.forceContextLoss(); });
    let drag = null; const ray = new T.Raycaster();
    P.on(R.domElement, 'pointerdown', (e) => { drag = { x: e.clientX, l: look, moved: false }; });
    P.on(window, 'pointermove', (e) => { if (!drag) return; if (Math.abs(e.clientX - drag.x) > 4) drag.moved = true; look = Math.max(-1.1, Math.min(1.1, drag.l + (e.clientX - drag.x) / 300)); if (reduced()) paint(0); });
    P.on(window, 'pointerup', (e) => { if (drag && !drag.moved && e.target === R.domElement) { const r = R.domElement.getBoundingClientRect(); ray.setFromCamera({ x: (e.clientX - r.left) / r.width * 2 - 1, y: -(e.clientY - r.top) / r.height * 2 + 1 }, cam); const hit = ray.intersectObject(ground)[0]; if (hit) put(hit.point.x, hit.point.z); } drag = null; });
    P.raf(paint);
  }
  draw(); return P;
}

/* ---------- UNV-16 Рой: облако точек-узлов (ref05), связи по ролям (sigma) ---------- */
async function u16(el) {
  const P = screen(el, { id: 'UNV-16', title: 'Рой', sub: 'Агенты и связи по ролям: состав задаёте вы, живое состояние — с сервера', bg: 'dispatcher',
    areas: "'roles cloud side'", cols: 'minmax(200px,.7fr) minmax(400px,2.8fr) minmax(220px,.8fr)', rows: 'minmax(540px,calc(100vh - 190px))' });
  const db = P.db, agents = () => db.get('agents', []), ROLES = ['координатор', 'исследователь', 'строитель', 'критик', 'хранитель'], COL = ['#fff3df', '#e8a254', '#d9702c', '#b9482f', '#8a9ec2'];
  const rp = P.panel('roles', 'Роли'), cp = P.panel('cloud', 'Облако'), sp = P.panel('side', 'Состояние роя');
  const wrap = h('div.fill', { style: 'position:relative;min-height:480px' }), cloud = h('canvas', { style: 'position:absolute;inset:0;width:100%;height:100%', 'aria-hidden': 'true' }), gbox = h('div', { style: 'position:absolute;inset:0' }); wrap.append(cloud, gbox); cp.append(wrap);
  const lobes = [[-.6, -.25, .38], [.55, -.4, .3], [.15, .35, .5], [-.45, .5, .26], [.75, .3, .24]], gs = () => (Math.random() + Math.random() + Math.random() - 1.5) / 1.5;
  const dots = Array.from({ length: 900 }, (_, i) => { const l = lobes[i % 5]; return [l[0] + gs() * l[2] * 1.4, l[1] + gs() * l[2], Math.random() * 6.283, i % 5]; });
  const cx = cloud.getContext('2d');
  P.raf((t) => { const w = cloud.width = wrap.clientWidth, ht = cloud.height = wrap.clientHeight; cx.globalCompositeOperation = 'lighter'; for (const [x, y, ph, k] of dots) { cx.fillStyle = COL[k]; cx.globalAlpha = .3 + .35 * (1 + Math.sin(t * .9 + ph)) / 2; cx.fillRect(w / 2 + (x + Math.sin(t * .25 + ph) * .025) * w * .46, ht / 2 + (y + Math.cos(t * .2 + ph) * .025) * ht * .5, 2.3, 2.3); } });
  const { Graph, Sigma } = await mod('vendor/sigma/sigma.bundle.js'); if (P.dead) return P;
  const graph = new Graph(); let S = null, sel = null;
  function layout() {
    const a = agents(); graph.clear();
    ROLES.forEach((r, i) => { const ang = i / ROLES.length * 6.283; graph.addNode('r' + i, { x: Math.cos(ang) * 160, y: Math.sin(ang) * 160, size: 13, label: r, color: COL[i], labelColor: '#f3e9dc' }); });
    ROLES.forEach((_, i) => graph.addEdge('r' + i, 'r' + ((i + 1) % ROLES.length), { color: '#5a4028', size: 1 }));
    a.forEach((g) => { const i = ROLES.indexOf(g.role), n = a.filter((x) => x.role === g.role).indexOf(g), ang = i / ROLES.length * 6.283 + Math.sin(n * 2.4) * .55; const rad = 240 + (n % 4) * 44; graph.addNode(g.id, { x: Math.cos(ang) * rad, y: Math.sin(ang) * rad, size: 7, label: g.name, labelColor: '#f3e9dc', color: g.id === sel ? '#ffffff' : COL[i] }); graph.addEdge('r' + i, g.id, { color: '#c98f52', size: 1.5 }); });
    S?.refresh();
  }
  function draw() {
    const a = agents(); layout();
    rp.replaceChildren(...ROLES.map((r, i) => h('div.it', null, h('i.orb', { style: `background:${COL[i]};color:#000` }, ''), h('span.g', null, r), h('span.chip', null, a.filter((g) => g.role === r).length))), h('h2', null, 'Новый агент'), form([['name', 'Имя', 'text', true], ['role', 'Роль', ROLES], ['task', 'Задача']], 'Добавить', (o) => { db.set('agents', [...agents(), { id: uid(), ...o }]); draw(); }));
    const srv = h('div');
    sp.replaceChildren(stat(a.length, 'агентов в составе'), ring(a.length ? new Set(a.map((g) => g.role)).size / ROLES.length : null, 'ролей закрыто'), ...a.map((g) => h('div.it', { 'aria-current': String(g.id === sel), onclick: () => { sel = g.id; layout(); } }, h('span.g', null, g.name, h('small', null, g.role + (g.task ? ' · ' + g.task : ''))), xbtn(() => { db.set('agents', agents().filter((x) => x.id !== g.id)); draw(); }))), h('h2', null, 'Диспетчер ядра'), srv); P.server(srv, '/v7/state/dsp_state');
  }
  draw();
  try { S = new Sigma(graph, gbox, { styles: { nodes: [{ x: { attribute: 'x' }, y: { attribute: 'y' }, size: { attribute: 'size' }, color: { attribute: 'color' }, label: { attribute: 'label' }, labelColor: '#f3e9dc', labelFont: 'Georgia', labelSize: 12, labelVisibility: 'visible' }], edges: [{ color: { attribute: 'color' }, size: { attribute: 'size' } }] }, labelSize: 12, labelFont: 'Georgia', allowInvalidContainer: true, renderLabels: true, labelRenderedSizeThreshold: 0, defaultDrawNodeHover: undefined }); S.on('clickNode', ({ node }) => { if (!/^r\d$/.test(node)) { sel = node; draw(); } }); P.off(() => S.kill()); const ro = new ResizeObserver(() => S.refresh()); ro.observe(wrap); P.off(() => ro.disconnect()); } catch (e) { gbox.append(nodata('WebGL недоступен: ' + e.message)); }
  return P;
}

export default { 'UNV-09': u09, 'UNV-10': u10, 'UNV-11': u11, 'UNV-12': u12, 'UNV-13': u13, 'UNV-14': u14, 'UNV-15': u15, 'UNV-16': u16 };
