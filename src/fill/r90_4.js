// NOX · доводка до референсов, группа 4: студийный каркас ref21 вокруг редакторов и граф ref23.
// Холст показывает НАШУ демонстрационную картину (vendor/pics), это не данные пользователя.
// Инструменты, палитра, кисти и слои настоящие: они рисуют на этом демо-холсте.
const PIC = { editor: 'ziggurat_dusk', writer: 'throne_dusk', docs: 'wall_dusk', notes: 'voice', books: 'spire', studio: 'studio', constructor: 'bastion_dusk', install: 'forge', 'atlas/marketing': 'bridge' };
const LIB = ['spire', 'studio', 'bastion_dusk', 'ziggurat_dusk', 'voice', 'wall_dusk', 'throne_dusk', 'forge'];
const url = (n, t) => new URL(`../../vendor/pics/${t ? 't/' : ''}${n}.webp`, import.meta.url).href;
const route = () => location.hash.replace(/^#\/?/, '').split('?')[0].split('/')[0];
const I = {
  move: 'M10 2v16M2 10h16M10 2 7 5m3-3 3 3M10 18l-3-3m3 3 3-3M2 10l3-3m-3 3 3 3m13-3-3-3m3 3-3 3',
  brush: 'M17 3 9 11m-1 1c-3 0-2 4-5 5 4 1 8 0 7-3z', pencil: 'M3 17l1-4L14 3l3 3L7 16z', eraser: 'M8 16 3 11l8-8 6 6-7 7zM6 8l6 6M8 17h9',
  line: 'M4 16 16 4', rect: 'M3 5h14v10H3z', ellipse: 'M10 4c4 0 7 3 7 6s-3 6-7 6-7-3-7-6 3-6 7-6z',
  fill: 'M4 10 10 4l6 6-6 6zM4 10h12M17 13s2 2 0 4c-2-2 0-4 0-4', grad: 'M3 4h14v12H3zM3 16 17 4', pick: 'M13 3l4 4-2 1-1-1-7 7-4 2 2-4 7-7-1-1z',
  zoomin: 'M9 3a6 6 0 1 0 0 12A6 6 0 0 0 9 3zm4.5 10.5L18 18M6 9h6M9 6v6', zoomout: 'M9 3a6 6 0 1 0 0 12A6 6 0 0 0 9 3zm4.5 10.5L18 18M6 9h6',
  text: 'M4 5V3h12v2M10 3v14M7 17h6', undo: 'M7 5 3 9l4 4M3 9h9a5 5 0 0 1 0 10H9', clear: 'M4 6h12M8 6V3h4v3M6 6l1 11h6l1-11',
  win: 'M3 4h14v12H3zM3 8h14', brushes: 'M4 4h12M4 10h12M4 16h12M7 2v4M13 8v4M9 14v4',
};
const ico = (k) => `<svg viewBox="0 0 20 20" aria-hidden="true"><path d="${I[k]}"/></svg>`;
const SW = ['#f4e2bd', '#e8b465', '#d98b3a', '#b9622a', '#8e3d1c', '#5c2414', '#c8553d', '#8c1f17', '#d9c3a0', '#b09a7c', '#8a7862', '#63574a', '#453d35', '#2b2622', '#191614', '#0b0a09', '#ffd9a0', '#f0a860', '#c97b45', '#a35a34', '#7a4a36', '#5e4a3e', '#c9b06a', '#8f7a3e', '#e9d8c0', '#cdb293', '#a98d72', '#d0773f', '#9c4a22', '#6b3318', '#f7c77a', '#b88a4a'];
const S = { tool: 'brush', color: '#f7c77a', size: 26, hard: 0.35, op: 0.8, zoom: 1, undo: [] };
let box = null, cur = '';

function el(tag, cls, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }

function build(r) {
  const pic = PIC[r];
  const tool = (k, t) => `<button type="button" data-t="${k}" title="${t}" aria-label="${t}">${ico(k)}</button>`;
  const root = el('div'); root.id = 'ps4';
  root.innerHTML = `
  <div class="p4-menu" role="toolbar" aria-label="Меню холста"><b>NOX</b>
    <button type="button" data-a="save">Сохранить PNG</button><button type="button" data-a="undo">Отменить</button><button type="button" data-a="clear">Очистить</button><button type="button" data-a="grid">Сетка</button><button type="button" data-a="fit">Вписать</button><button type="button" data-a="brushes">Кисти</button><button type="button" data-a="win">Панель раздела</button>
    <a href="#/studios">Студии</a><a href="#/photo">Фото</a><a href="#/draw">Рисунок</a></div>
  <div class="p4-opts">${ico('brush')}<label>Размер <input type="range" data-s="size" min="2" max="140" value="${S.size}"><output></output></label>
    <label>Жёсткость <input type="range" data-s="hard" min="0" max="100" value="${S.hard * 100}"><output></output></label>
    <label>Непрозрачность <input type="range" data-s="op" min="5" max="100" value="${S.op * 100}"><output></output></label></div>
  <div class="p4-tools" role="toolbar" aria-label="Инструменты холста">${tool('move', 'Двигать панель раздела')}${tool('brush', 'Кисть')}${tool('pencil', 'Карандаш')}${tool('eraser', 'Ластик')}${tool('line', 'Линия')}${tool('rect', 'Прямоугольник')}${tool('ellipse', 'Эллипс')}${tool('fill', 'Заливка слоя')}${tool('grad', 'Градиент')}${tool('pick', 'Пипетка')}${tool('text', 'Подпись')}${tool('zoomin', 'Ближе')}${tool('zoomout', 'Дальше')}${tool('undo', 'Отменить')}${tool('clear', 'Очистить')}${tool('win', 'Панель раздела')}
    <span class="p4-fg"><input type="color" data-s="color" value="${S.color}" aria-label="Цвет кисти"><i></i></span></div>
  <div class="p4-tab"><span>демо-холст NOX · ${pic}.nox — наша графика, не ваши файлы</span></div>
  <div class="p4-stage"><div class="p4-art"><img alt="" src="${url(pic)}"><i class="p4-haze"></i><i class="p4-ship"></i><i class="p4-ship two"></i><canvas width="1600" height="1000" aria-label="Демонстрационный холст для рисования"></canvas><i class="p4-grid" hidden></i></div></div>
  <div class="p4-brush" role="group" aria-label="Кисти"><header>Кисть<button type="button" data-a="brushes" aria-label="Закрыть">×</button></header><div class="p4-presets"></div><canvas class="p4-prev" width="200" height="56"></canvas></div>
  <div class="p4-strip" aria-label="Свернуть панели"><button type="button" data-a="brushes" title="Кисти" aria-label="Кисти">${ico('brushes')}</button><button type="button" data-a="win" title="Панель раздела" aria-label="Панель раздела">${ico('win')}</button><button type="button" data-a="undo" title="Отменить" aria-label="Отменить">${ico('undo')}</button><button type="button" data-a="clear" title="Очистить" aria-label="Очистить">${ico('clear')}</button></div>
  <aside class="p4-dock">
    <section><h2>Образцы</h2><div class="p4-sw">${SW.map((c) => `<button type="button" style="background:${c}" data-c="${c}" aria-label="Цвет ${c}"></button>`).join('')}</div></section>
    <section><h2>Библиотека картин</h2><div class="p4-lib">${LIB.map((n) => `<button type="button" data-l="${n}" style="background-image:url(${url(n, 1)})" aria-label="Картина ${n}" title="${n}"></button>`).join('')}</div></section>
    <section class="p4-lsec"><h2>Слои</h2><ul class="p4-layers">
      <li class="on"><button type="button" data-v="draw" aria-pressed="true" aria-label="Видимость: штрихи"></button><canvas width="40" height="25" data-th="draw"></canvas><span>Ваши штрихи</span></li>
      <li><button type="button" data-v="grid" aria-pressed="false" aria-label="Видимость: сетка"></button><i class="th g"></i><span>Сетка</span></li>
      <li><button type="button" data-v="ship" aria-pressed="true" aria-label="Видимость: огни"></button><i class="th s"></i><span>Огни</span></li>
      <li><button type="button" data-v="haze" aria-pressed="true" aria-label="Видимость: дымка"></button><i class="th h"></i><span>Дымка</span></li>
      <li><button type="button" data-v="img" aria-pressed="true" aria-label="Видимость: картина"></button><i class="th" data-th="img" style="background-image:url(${url(pic, 1)})"></i><span>Картина</span></li>
    </ul></section></aside>
  <div class="p4-status"><span data-z>100%</span><span>Холст 1600 × 1000 · демо</span></div>`;
  wire(root);
  return root;
}

function wire(root) {
  const $ = (s) => root.querySelector(s), cv = $('.p4-art canvas'), art = $('.p4-art');
  /* без мыла: буферы вдвое плотнее, координаты рисования прежние */
  const hi = (c, w, h) => { c.width = w * 2; c.height = h * 2; const x = c.getContext('2d'); x.setTransform(2, 0, 0, 2, 0, 0); return x; };
  const g = hi(cv, 1600, 1000); hi($('.p4-prev'), 200, 56); hi($('[data-th="draw"]'), 40, 25);
  const thumb = () => { const t = $('[data-th="draw"]').getContext('2d'); t.clearRect(0, 0, 40, 25); t.drawImage(cv, 0, 0, 40, 25); };
  const snap = () => { S.undo.push(g.getImageData(0, 0, cv.width, cv.height)); if (S.undo.length > 8) S.undo.shift(); };
  const dab = (ctx, x, y, r) => {
    const gr = ctx.createRadialGradient(x, y, r * S.hard * 0.98, x, y, r);
    gr.addColorStop(0, S.color); gr.addColorStop(1, S.color + '00');
    ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
  };
  const stroke = (ctx, a, b) => {
    const r = S.tool === 'pencil' ? Math.max(1, S.size / 6) : S.size / 2;
    ctx.save(); ctx.globalCompositeOperation = S.tool === 'eraser' ? 'destination-out' : 'source-over';
    ctx.globalAlpha = S.tool === 'eraser' ? 1 : S.op * (S.tool === 'pencil' ? 1 : 0.35);
    const d = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.ceil(d / Math.max(1, r / 4)));
    for (let i = 0; i <= n; i++) dab(ctx, a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, r);
    ctx.restore();
  };
  const at = (e) => { const b = cv.getBoundingClientRect(); return [(e.clientX - b.left) * 1600 / b.width, (e.clientY - b.top) * 1000 / b.height]; };
  let from = null, last = null, base = null;
  cv.addEventListener('pointerdown', (e) => {
    if (e.button) return;
    const p = at(e);
    if (S.tool === 'pick') {
      const t = document.createElement('canvas'); t.width = 1600; t.height = 1000; const tg = t.getContext('2d'), im = art.querySelector('img');
      tg.drawImage(im, 0, 0, 1600, 1000); tg.drawImage(cv, 0, 0, 1600, 1000);
      const d = tg.getImageData(p[0], p[1], 1, 1).data; setColor('#' + [0, 1, 2].map((i) => d[i].toString(16).padStart(2, '0')).join('')); return;
    }
    if (S.tool === 'move') return;
    snap();
    if (S.tool === 'fill') { g.save(); g.globalAlpha = S.op * 0.45; g.fillStyle = S.color; g.fillRect(0, 0, 1600, 1000); g.restore(); thumb(); return; }
    if (S.tool === 'text') { g.save(); g.globalAlpha = S.op; g.fillStyle = S.color; g.font = `600 ${20 + S.size}px Georgia,serif`; g.fillText('NOX', p[0], p[1]); g.restore(); thumb(); return; }
    cv.setPointerCapture(e.pointerId); from = last = p; base = g.getImageData(0, 0, cv.width, cv.height);
    if (['brush', 'pencil', 'eraser'].includes(S.tool)) stroke(g, p, p);
  });
  cv.addEventListener('pointermove', (e) => {
    if (!from) return;
    const p = at(e);
    if (['brush', 'pencil', 'eraser'].includes(S.tool)) { stroke(g, last, p); last = p; return; }
    g.putImageData(base, 0, 0); g.save(); g.globalAlpha = S.op; g.strokeStyle = S.color; g.lineWidth = Math.max(2, S.size / 4); g.beginPath();
    if (S.tool === 'line') { g.moveTo(...from); g.lineTo(...p); g.stroke(); }
    if (S.tool === 'rect') g.strokeRect(from[0], from[1], p[0] - from[0], p[1] - from[1]);
    if (S.tool === 'ellipse') { g.ellipse((from[0] + p[0]) / 2, (from[1] + p[1]) / 2, Math.abs(p[0] - from[0]) / 2, Math.abs(p[1] - from[1]) / 2, 0, 0, 7); g.stroke(); }
    if (S.tool === 'grad') { const gr = g.createLinearGradient(...from, ...p); gr.addColorStop(0, S.color); gr.addColorStop(1, S.color + '00'); g.fillStyle = gr; g.fillRect(0, 0, 1600, 1000); }
    g.restore();
  });
  const up = () => { if (from) { from = null; thumb(); } };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);

  const prev = () => { const p = $('.p4-prev').getContext('2d'); p.clearRect(0, 0, 200, 56); const k = { ...S }; S.tool = 'brush'; S.size = Math.min(40, S.size); S.op = 1; let a = [16, 34]; for (let x = 24; x <= 184; x += 8) { const b = [x, 28 + Math.sin(x / 26) * 12]; stroke(p, a, b); a = b; } Object.assign(S, k); };
  const sync = () => {
    root.querySelectorAll('.p4-opts input').forEach((i) => { const k = i.dataset.s; const v = k === 'size' ? S.size : Math.round(S[k] * 100); i.value = v; i.nextElementSibling.textContent = k === 'size' ? v + ' px' : v + '%'; });
    root.querySelector('.p4-fg input').value = S.color;
    root.querySelectorAll('[data-t]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.t === S.tool));
    $('[data-z]').textContent = Math.round(S.zoom * 100) + '%'; art.style.setProperty('--z', S.zoom);
    prev();
  };
  const setColor = (c) => { S.color = c; if (S.tool === 'eraser' || S.tool === 'pick') S.tool = 'brush'; sync(); };
  const presets = $('.p4-presets');
  [[8, 1], [18, 1], [30, 1], [14, .1], [30, .1], [60, .1], [4, 1], [46, .6], [90, .05], [120, 0]].forEach(([s, h]) => {
    const b = el('button', '', `<i style="--d:${Math.min(24, 4 + s / 4)}px;--h:${h * 100}%"></i>${s}`); b.type = 'button'; b.setAttribute('aria-label', `Кисть ${s}`);
    b.firstChild.style.setProperty('background-image', `radial-gradient(#fff ${h * 68}%, transparent 72%)`, 'important');
    b.onclick = () => { S.size = s; S.hard = h * 0.98; S.tool = 'brush'; sync(); }; presets.append(b);
  });
  const layer = (k, on) => {
    const b = root.querySelector(`[data-v="${k}"]`); b.setAttribute('aria-pressed', on);
    if (k === 'draw') cv.style.visibility = on ? '' : 'hidden';
    if (k === 'img') art.querySelector('img').style.visibility = on ? '' : 'hidden';
    if (k === 'grid') art.querySelector('.p4-grid').hidden = !on;
    if (k === 'haze') art.querySelector('.p4-haze').hidden = !on;
    if (k === 'ship') art.querySelectorAll('.p4-ship').forEach((s) => { s.hidden = !on; });
  };
  const act = {
    undo: () => { const u = S.undo.pop(); if (u) { g.putImageData(u, 0, 0); thumb(); } },
    clear: () => { snap(); g.clearRect(0, 0, 1600, 1000); thumb(); },
    grid: () => layer('grid', art.querySelector('.p4-grid').hidden),
    fit: () => { S.zoom = 1; sync(); },
    brushes: () => { const b = $('.p4-brush'); b.hidden = !b.hidden; },
    win: () => document.body.classList.toggle('ps4-nowin'),
    save: () => {
      const t = document.createElement('canvas'); t.width = cv.width; t.height = cv.height; const tg = t.getContext('2d'); tg.imageSmoothingQuality = 'high'; tg.drawImage(art.querySelector('img'), 0, 0, t.width, t.height); tg.drawImage(cv, 0, 0);
      const a = el('a'); a.download = 'nox-demo-canvas.png'; a.href = t.toDataURL('image/png'); a.click();
    },
  };
  root.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    const d = b.dataset;
    if (d.a) act[d.a]();
    else if (d.c) setColor(d.c);
    else if (d.l) { art.querySelector('img').src = url(d.l); root.querySelector('[data-th="img"]').style.backgroundImage = `url(${url(d.l, 1)})`; $('.p4-tab span').textContent = `демо-холст NOX · ${d.l}.nox — наша графика, не ваши файлы`; }
    else if (d.v) layer(d.v, b.getAttribute('aria-pressed') !== 'true');
    else if (d.t) {
      if (act[d.t]) act[d.t]();
      else if (d.t === 'zoomin' || d.t === 'zoomout') { S.zoom = Math.min(2.5, Math.max(1, S.zoom + (d.t === 'zoomin' ? .25 : -.25))); sync(); }
      else { S.tool = d.t; if (d.t === 'move') document.body.classList.remove('ps4-nowin'); sync(); }
    }
  });
  root.addEventListener('input', (e) => {
    const k = e.target.dataset.s; if (!k) return;
    if (k === 'color') return setColor(e.target.value);
    S[k] = k === 'size' ? +e.target.value : e.target.value / 100; sync();
  });
  sync();
}

/* перетаскивание панели раздела инструментом «Двигать» */
let drag = null;
addEventListener('pointerdown', (e) => {
  if (!box || S.tool !== 'move' || !e.target.closest?.('#view') || e.target.closest('button,a,input,textarea,select,[contenteditable],wa-button')) return;
  const v = document.querySelector('#view'), r = v.getBoundingClientRect();
  drag = [e.clientX - r.left, e.clientY - r.top, v];
});
addEventListener('pointermove', (e) => { if (drag) { drag[2].style.setProperty('--p4x', Math.max(46, Math.min(innerWidth - 200, e.clientX - drag[0])) + 'px'); drag[2].style.setProperty('--p4y', Math.max(86, Math.min(innerHeight - 100, e.clientY - drag[1])) + 'px'); } });
addEventListener('pointerup', () => { drag = null; });

function drop() {
  box?.remove(); box = null; cur = ''; S.undo = []; S.zoom = 1;
  document.body.classList.remove('ps4', 'ps4-nowin');
  const v = document.querySelector('#view'); v?.style.removeProperty('--p4x'); v?.style.removeProperty('--p4y');
}
const wide = matchMedia('(min-width:1000px) and (min-height:600px)');
function apply() {
  const r = location.hash.startsWith('#/atlas/marketing') ? 'atlas/marketing' : route();
  if (!Object.hasOwn(PIC, r) || !wide.matches) return drop();
  if (r === cur) return;
  drop(); cur = r; box = build(r); document.body.append(box); document.body.classList.add('ps4');
  document.body.dataset.ps4 = r;
}
addEventListener('hashchange', apply); wide.addEventListener('change', apply); apply();

/* ── ref23: редактор узлов (code, draw, architect). Узлы = настоящие части раздела; клик ведёт к ним. ── */
const P = {
  bolt: 'M11 2 4 11h5l-1 7 7-10h-5z', split: 'M3 10h5l4-5h5M8 10l4 5h5M15 3l2 2-2 2M15 13l2 2-2 2', edit: 'M3 17l1-4L14 3l3 3L7 16z', test: 'M7 2h6M8 2v6l-5 8c-1 1 0 2 1 2h12c1 0 2-1 1-2l-5-8V2M6 13h8',
  eye: 'M2 10s3-5 8-5 8 5 8 5-3 5-8 5-8-5-8-5zM10 8a2 2 0 1 0 0 4 2 2 0 0 0 0-4', diff: 'M6 3v10M3 10l3 3 3-3M14 17V7M11 10l3-3 3 3', box: 'M3 6l7-3 7 3v8l-7 3-7-3zM3 6l7 3 7-3M10 9v8',
  bot: 'M4 7h12v9H4zM10 7V3M7 11h.1M13 11h.1M8 14h4M1 10v3M19 10v3', db: 'M4 5c0-4 12-4 12 0s-12 4-12 0v10c0 4 12 4 12 0V5M4 10c0 4 12 4 12 0', calc: 'M4 2h12v16H4zM7 5h6M7 9h.1M10 9h.1M13 9h.1M7 13h.1M10 13h.1M13 13h.1', flag: 'M5 18V3h10l-2 3 2 4H5', shapes: 'M3 3h7v7H3zM14 11a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7', out: 'M10 3v10M6 9l4 4 4-4M3 17h14',
};
const G = {
  architect: { title: 'Архитектор', sub: 'Исполнительный ИИ', tabs: ['Редактор', 'Разбор A01–A32'], nodes: [
    ['goal', 30, 190, 't', 'bolt', 'Цель', 'фаза 1', 'цель'], ['dec', 165, 190, 's', 'split', 'Декомпозиция', 'фаза 2', 'декомпозиция'], ['prj', 300, 80, 's', 'box', 'Проект', 'фаза 3', 'проект'], ['inv', 420, 80, 's', 'eye', 'Исследование', 'A01 · A06', 'исследование'], ['pln', 320, 290, 's', 'edit', 'План', 'фаза 4', 'план'],
    ['ai', 560, 170, 'a', 'bot', 'АРХИТЕКТОР ACI', 'исполнение · фаза 5', 'Контур деятеля'], ['chk', 860, 190, 's', 'flag', 'Проверка', 'фаза 6', 'проверка'],
    ['a1', 420, 390, 'r', 'db', 'Цели', 'A02–A04', 'цель'], ['a2', 525, 420, 'r', 'box', 'Проектные', 'A05–A15', 'проект'], ['a3', 625, 370, 'r', 'bolt', 'Выполнение', 'A24–A26', 'выполнение'], ['a4', 725, 420, 'r', 'eye', 'Контроль', 'A18–A28', 'контроль'], ['a5', 830, 360, 'r', 'calc', 'Развитие', 'A16 · A29–A32', 'развитие']],
    edges: [['goal', 'dec'], ['dec', 'prj'], ['dec', 'pln'], ['prj', 'inv'], ['inv', 'ai'], ['pln', 'ai'], ['ai', 'chk']], tools: ['a1', 'a2', 'a3', 'a4', 'a5'] },
  code: { title: 'Код-студия', sub: 'конвейер spec → ship', tabs: ['Редактор', 'Код и проверки'], nodes: [
    ['spec', 30, 190, 't', 'bolt', 'Спек', 'задача и цели', 'СПЕК'], ['sw', 165, 190, 's', 'split', 'Ворота', 'критерии приёмки', 'ворота'], ['test', 300, 80, 's', 'test', 'Тесты', 'test-first', 'ТЕСТЫ'], ['run', 420, 80, 's', 'box', 'Песочница', 'iframe sandbox', 'Песочница'], ['ed', 320, 290, 's', 'edit', 'Редактор', 'CodeMirror 6', 'РЕДАКТОР'],
    ['ai', 550, 170, 'a', 'bot', 'КРИТИК', 'адверсарное ревью', 'КРИТИК'], ['diff', 800, 100, 's', 'diff', 'Diff', 'сравнение с базой', 'Diff'], ['zip', 900, 260, 's', 'out', 'Пакет .zip', 'выкатка', 'ФИНАЛ'],
    ['m1', 420, 400, 'r', 'db', 'Файлы', 'локально', 'файл'], ['m2', 530, 420, 'r', 'calc', 'Эвристики', 'по тексту', 'эвристики'], ['m3', 640, 380, 'r', 'eye', 'Планировщик', ':8777', 'планировщик'], ['m4', 745, 420, 'r', 'bot', 'Каскад', 'нет данных', 'Каскад']],
    edges: [['spec', 'sw'], ['sw', 'test'], ['sw', 'ed'], ['test', 'run'], ['run', 'ai'], ['ed', 'ai'], ['ai', 'diff'], ['diff', 'zip']], tools: ['m1', 'm2', 'm3', 'm4'] },
  draw: { title: 'Рисунок', sub: 'демо-схема NOX', tabs: ['Узлы', 'Холст Excalidraw'], nodes: [
    ['new', 30, 190, 't', 'bolt', 'Новый эскиз', 'пустой лист'], ['sw', 165, 190, 's', 'split', 'Приём', 'чем начать'], ['pen', 300, 80, 's', 'edit', 'Перо', 'свободная линия'], ['txt', 420, 80, 's', 'calc', 'Подписи', 'текст'], ['shp', 320, 290, 's', 'shapes', 'Фигуры', 'рамка · эллипс'],
    ['ai', 560, 170, 'a', 'shapes', 'ХОЛСТ', 'Excalidraw', 'canvas'], ['exp', 860, 190, 's', 'out', 'Экспорт', 'PNG · SVG · файл'],
    ['t1', 420, 390, 'r', 'db', 'Библиотека', 'фигуры'], ['t2', 530, 420, 'r', 'diff', 'Стрелки', 'связи'], ['t3', 640, 370, 'r', 'box', 'Картинка', 'вставка'], ['t4', 750, 420, 'r', 'eye', 'Рука', 'панорама']],
    edges: [['new', 'sw'], ['sw', 'pen'], ['sw', 'shp'], ['pen', 'txt'], ['txt', 'ai'], ['shp', 'ai'], ['ai', 'exp']], tools: ['t1', 't2', 't3', 't4'] },
};
const NS = 'http://www.w3.org/2000/svg';
let nbox = null, ncur = '';
function n8nBuild(r) {
  const cfg = G[r], N = Object.fromEntries(cfg.nodes.map((n) => [n[0], { id: n[0], x: n[1], y: n[2], k: n[3], i: n[4], t: n[5], s: n[6], q: n[7] }]));
  const W = { t: 62, s: 62, a: 170, r: 48 }, H = { t: 62, s: 62, a: 64, r: 48 };
  const root = el('div'); root.id = 'n8n4';
  const links = [['#/home', 'Обзор'], ['#/architect', 'Архитектор'], ['#/code', 'Код'], ['#/draw', 'Рисунок'], ['#/diagrams', 'Диаграммы'], ['#/constructor', 'Конструктор']];
  root.innerHTML = `<aside class="n4-side"><div class="n4-logo"><svg viewBox="0 0 34 18" aria-hidden="true"><path d="M5 9h6m6 0 5-5h6M17 9l5 5h6"/><circle cx="4" cy="9" r="3"/><circle cx="14" cy="9" r="3"/><circle cx="29" cy="4" r="3"/><circle cx="29" cy="14" r="3"/></svg>NOX<button type="button" data-a="add" aria-label="Добавить заметку на схему">+</button></div>
    <wa-tree selection="leaf"><wa-tree-item data-h="#/home">Обзор</wa-tree-item><wa-tree-item expanded>Разделы${links.slice(1).map(([h, t]) => `<wa-tree-item data-h="${h}" ${h === '#/' + r ? 'selected' : ''}>${t}</wa-tree-item>`).join('')}</wa-tree-item><wa-tree-item expanded>Узлы${cfg.nodes.filter((n) => n[3] !== 'r').map((n) => `<wa-tree-item data-n="${n[0]}">${n[5]}</wa-tree-item>`).join('')}</wa-tree-item></wa-tree>
    <nav><a href="#/studios">Шаблоны</a><a href="#/settings">Настройки</a></nav></aside>
    <header class="n4-top"><span class="n4-crumb">NOX / ${cfg.title}<em>${cfg.sub}</em></span><div class="n4-tabs" role="tablist">${cfg.tabs.map((t, i) => `<button type="button" role="tab" data-tab="${i}">${t}</button>`).join('')}</div>
      <label class="n4-sw">Поток<input type="checkbox" data-a="flow" checked><i></i></label><button type="button" data-a="png" class="n4-btn">Сохранить SVG</button></header>
    <main class="n4-canvas"><svg class="n4-svg" viewBox="0 0 1000 520" preserveAspectRatio="xMidYMid meet" role="group" aria-label="Граф узлов раздела ${cfg.title}"></svg>
      <button type="button" class="n4-plus" data-a="add" aria-label="Добавить заметку">+</button>
      <div class="n4-zoom"><button type="button" data-a="fit" aria-label="Вписать">⛶</button><button type="button" data-a="in" aria-label="Ближе">＋</button><button type="button" data-a="out" aria-label="Дальше">－</button></div>
      <div class="n4-info" hidden><b></b><p></p><button type="button" data-a="go" class="n4-btn">Открыть в разделе</button></div></main>`;
  const svg = root.querySelector('.n4-svg');
  const mk = (tag, a, p) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); p && p.append(e); return e; };
  const wires = mk('g', {}, svg), nodes = mk('g', {}, svg);
  const paths = [];
  const bez = (a, b, tool) => {
    if (tool) { const x1 = a.x + 85 + (b.i2 - 2) * 16, y1 = a.y + 64, x2 = b.x + 24, y2 = b.y; return `M${x1} ${y1}C${x1} ${y1 + 90} ${x2} ${y2 - 90} ${x2} ${y2}`; }
    const x1 = a.x + W[a.k], y1 = a.y + H[a.k] / 2, x2 = b.x, y2 = b.y + H[b.k] / 2, d = Math.max(30, (x2 - x1) / 2);
    return `M${x1} ${y1}C${x1 + d} ${y1} ${x2 - d} ${y2} ${x2} ${y2}`;
  };
  const link = (a, b, tool) => { const p = mk('path', { class: tool ? 'n4-w tool' : 'n4-w' }, wires); paths.push([p, a, b, tool]); if (!tool) mk('path', { class: 'n4-flow' }, wires).dataset.of = paths.length - 1; p.setAttribute('d', bez(a, b, tool)); };
  cfg.edges.forEach(([a, b]) => link(N[a], N[b]));
  cfg.tools.forEach((id, i) => { N[id].i2 = i; link(N.ai, N[id], true); });
  const redraw = () => { paths.forEach(([p, a, b, t]) => p.setAttribute('d', bez(a, b, t))); wires.querySelectorAll('.n4-flow').forEach((f) => f.setAttribute('d', paths[f.dataset.of][0].getAttribute('d'))); };
  const draw = (n) => {
    const g = mk('g', { class: 'n4-n ' + n.k, transform: `translate(${n.x} ${n.y})`, tabindex: 0, role: 'button', 'aria-label': `${n.t}, ${n.s}` }, nodes);
    const w = W[n.k], h = H[n.k];
    if (n.k === 'r') mk('circle', { cx: 24, cy: 24, r: 24, class: 'b' }, g);
    else mk('path', { class: 'b', d: n.k === 't' ? `M31 0H${w - 8}q8 0 8 8V${h - 8}q0 8-8 8H31a31 31 0 0 1 0-62z` : `M8 0H${w - 8}q8 0 8 8V${h - 8}q0 8-8 8H8q-8 0-8-8V8q0-8 8-8z` }, g);
    const ix = n.k === 'a' ? 16 : w / 2 - 14, iy = h / 2 - 14;
    mk('path', { d: P[n.i], class: 'ic', transform: `translate(${ix} ${iy}) scale(1.4)` }, g);
    const tx = n.k === 'a' ? 104 : w / 2;
    mk('text', { x: tx, y: n.k === 'a' ? 30 : h + 16, class: 'tt' }, g).textContent = n.t;
    mk('text', { x: tx, y: n.k === 'a' ? 46 : h + 29, class: 'ts' }, g).textContent = n.s;
    if (n.k === 'r') mk('rect', { x: 20, y: -4, width: 8, height: 8, class: 'dia' }, g);
    else { if (n.k !== 't') mk('rect', { x: -3, y: h / 2 - 7, width: 6, height: 14, class: 'port' }, g); mk('circle', { cx: w, cy: h / 2, r: 5, class: 'port' }, g); }
    if (n.k === 'a') cfg.tools.forEach((_, i) => mk('rect', { x: 85 + (i - 2) * 16 - 4, y: h - 4, width: 8, height: 8, class: 'dia' }, g));
    if (n.k === 't') mk('path', { d: 'M-12 22l-6 10h5l-1 9 8-12h-5l2-7z', class: 'spark' }, g);
    n.g = g;
    let d = null, moved = false;
    g.addEventListener('pointerdown', (e) => { const p = pt(e); d = [p.x - n.x, p.y - n.y, p.x, p.y]; moved = false; g.setPointerCapture(e.pointerId); });
    g.addEventListener('pointermove', (e) => { if (!d) return; const p = pt(e); if (Math.hypot(p.x - d[2], p.y - d[3]) > 4) moved = true; if (!moved) return; n.x = p.x - d[0]; n.y = p.y - d[1]; g.setAttribute('transform', `translate(${n.x} ${n.y})`); redraw(); });
    g.addEventListener('pointerup', () => { d = null; if (!moved) select(n); });
    g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(n); } });
  };
  const pt = (e) => { const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; return p.matrixTransform(svg.getScreenCTM().inverse()); };
  let sel = null, z = 1;
  const info = root.querySelector('.n4-info');
  const select = (n) => { sel?.g.classList.remove('sel'); sel = n; n.g.classList.add('sel'); info.hidden = false; info.querySelector('b').textContent = n.t; info.querySelector('p').textContent = n.s; };
  cfg.nodes.forEach((n) => draw(N[n[0]]));
  redraw();
  const zoom = () => svg.setAttribute('viewBox', `${500 - 500 / z} ${260 - 260 / z} ${1000 / z} ${520 / z}`);
  const key = 'nox.r90.tab.' + r;
  const tab = (i) => {
    root.querySelectorAll('[data-tab]').forEach((b) => b.setAttribute('aria-selected', +b.dataset.tab === i));
    document.body.classList.toggle('n4-page', i === 1); try { localStorage.setItem(key, i); } catch (e) { /* без памяти */ }
  };
  let notes = 0;
  const act = {
    add: () => { tab(0); const n = { id: 'note' + notes, x: 40 + notes * 76, y: 440, k: 's', i: 'edit', t: 'Заметка', s: 'ваша ' + (++notes) }; draw(n); select(n); },
    fit: () => { z = 1; zoom(); }, in: () => { z = Math.min(2.4, z * 1.2); zoom(); }, out: () => { z = Math.max(.6, z / 1.2); zoom(); },
    go: () => {
      tab(1);
      const q = sel?.q; if (!q) return;
      const hit = [...document.querySelectorAll('#view h1,#view h2,#view h3,#view h4,#view legend,#view summary,#view button,#view span,#view b')].find((e) => e.textContent.toLowerCase().includes(q.toLowerCase()));
      hit?.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    },
    png: () => {
      const c = svg.cloneNode(true); c.setAttribute('xmlns', NS);
      const st = document.createElementNS(NS, 'style'); st.textContent = '.b{fill:#3b3733;stroke:#b9b0a4}.n4-w{fill:none;stroke:#b9b0a4}.ic,.port,.dia{fill:none;stroke:#e8b465}text{fill:#e9e0d2;font:12px sans-serif;text-anchor:middle}'; c.prepend(st);
      const a = el('a'); a.download = `nox-${r}-graph.svg`; a.href = URL.createObjectURL(new Blob([c.outerHTML], { type: 'image/svg+xml' })); a.click(); URL.revokeObjectURL(a.href);
    },
  };
  root.addEventListener('click', (e) => {
    const t = e.target.closest('wa-tree-item');
    if (t) { if (t.dataset.h) location.hash = t.dataset.h; else if (t.dataset.n) { tab(0); select(N[t.dataset.n]); } return; }
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.tab) tab(+b.dataset.tab); else if (b.dataset.a) act[b.dataset.a]?.();
  });
  root.querySelector('[data-a="flow"]').addEventListener('change', (e) => root.classList.toggle('still', !e.target.checked));
  let saved = 0; try { saved = +localStorage.getItem(key) || 0; } catch (e) { /* по умолчанию граф */ }
  tab(saved);
  return root;
}
function n8nApply() {
  const r = route(), on = Object.hasOwn(G, r) && wide.matches;
  if (on && r === ncur) return;
  nbox?.remove(); nbox = null; ncur = '';
  document.body.classList.remove('n8n4', 'n4-page');
  if (!on) return;
  ncur = r; nbox = n8nBuild(r); document.body.append(nbox); document.body.classList.add('n8n4');
}
addEventListener('hashchange', n8nApply); wide.addEventListener('change', n8nApply); n8nApply();
