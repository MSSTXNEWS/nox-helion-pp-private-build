/* NOX · Слои (Photoshop-класс, локально): готовый движок Konva 10 (MIT, vendor/konva) + тонкий UI.
   Инструменты: выделение/перемещение, кисть, ластик, заливка-прямоугольник, текст; слои (добавить/удалить/видимость/непрозрачность/порядок),
   история undo/redo (снимки JSON), экспорт PNG. Нейро-часть (generative fill, ControlNet, LoRA) — только через Ателье (#/photo → /v7/graphics/submit); здесь HOLD без выдумок. */
import { loadScript, esc } from '../lib/db.js';
import { loadCss } from '../lib/css.js';
loadCss('./src/studio-layers.css');
const W = 960, H = 600, MAX_HIST = 40;
export async function mount(el) {
  el.innerHTML = `<div class="page ly"><div class="page-h"><h1>Слои</h1><nox-state status="LIVE" reason="локальный редактор в браузере (Konva)" source="Konva" compact></nox-state></div>
  <div class="ly-bar" role="toolbar" aria-label="Инструменты">${[['select', 'Выбор'], ['brush', 'Кисть'], ['eraser', 'Ластик'], ['rect', 'Заливка'], ['text', 'Текст']].map(([t, l]) => `<button type="button" class="ly-t" data-t="${t}" aria-pressed="${t === 'brush'}">${l}</button>`).join('')}
    <label class="ly-f">Цвет <input type="color" id="lyC" value="#e9b465"></label><label class="ly-f">Размер <input type="range" id="lyS" min="1" max="80" value="8"></label>
    <button type="button" class="ly-t" id="lyU">Отменить</button><button type="button" class="ly-t" id="lyR">Вернуть</button><button type="button" class="ly-t" id="lyX">Экспорт PNG</button></div>
  <div class="ly-main"><div id="lyStage" class="ly-stage" role="img" aria-label="Холст ${W}×${H}"><span class="dim">загрузка редактора…</span></div>
  <aside class="ly-side"><div class="ly-lh"><b>Слои</b><button type="button" class="ly-t" id="lyAdd">+ Слой</button></div><ul id="lyList" class="ly-list"></ul>
  <p class="hold-note"><nox-state status="HOLD" reason="generative fill, ControlNet, LoRA: Ателье (#/photo), эндпоинт генератора вне веба" source="/v7/graphics/submit" compact></nox-state> Нейро-правки — в разделе «Фото».</p></aside></div></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  try { await loadScript('./vendor/konva/konva.min.js'); } catch { $('#lyStage').textContent = 'Konva не загрузилась'; return () => ac.abort(); }
  const K = window.Konva, stage = new K.Stage({ container: $('#lyStage'), width: W, height: H }); $('#lyStage').querySelector('.dim')?.remove();
  const bg = new K.Layer(); bg.add(new K.Rect({ width: W, height: H, fill: '#101218', listening: false, name: 'bg' })); stage.add(bg);
  let layers = [], cur = null, tool = 'brush', hist = [], redo = [], line = null, n = 0;
  const addLayer = (commit = true) => { const l = new K.Layer({ name: 'Слой ' + (++n) }); stage.add(l); layers.push(l); cur = l; if (commit) snap(); list(); return l; };
  const state = () => layers.map((l) => ({ name: l.name(), vis: l.visible(), op: l.opacity(), json: l.toJSON() }));
  const snap = () => { hist.push(state()); if (hist.length > MAX_HIST) hist.shift(); redo = []; };
  const restore = (s) => { layers.forEach((l) => l.destroy()); layers = s.map((x) => { const l = K.Node.create(x.json); l.name(x.name); l.visible(x.vis); l.opacity(x.op); stage.add(l); return l; }); cur = layers.includes(cur) ? cur : layers[layers.length - 1] || null; list(); };
  function list() { $('#lyList').innerHTML = layers.map((l, i) => `<li class="ly-i" data-i="${i}" ${l === cur ? 'aria-current="true"' : ''}><button type="button" class="ly-n" data-a="sel">${esc(l.name())}</button><button type="button" data-a="vis" aria-pressed="${l.visible()}" aria-label="Видимость">${l.visible() ? '●' : '○'}</button><input type="range" data-a="op" min="0" max="1" step=".05" value="${l.opacity()}" aria-label="Непрозрачность"><button type="button" data-a="up" aria-label="Выше">↑</button><button type="button" data-a="dn" aria-label="Ниже">↓</button><button type="button" data-a="del" aria-label="Удалить">✕</button></li>`).reverse().join(''); }
  on($('#lyList'), 'click', (e) => { const b = e.target.closest('[data-a]'), li = e.target.closest('[data-i]'); if (!b || !li) return; const i = +li.dataset.i, l = layers[i], a = b.dataset.a;
    if (a === 'sel') cur = l; else if (a === 'vis') { l.visible(!l.visible()); snap(); } else if (a === 'up' && i < layers.length - 1) { layers.splice(i, 1); layers.splice(i + 1, 0, l); l.moveUp(); snap(); } else if (a === 'dn' && i > 0) { layers.splice(i, 1); layers.splice(i - 1, 0, l); l.moveDown(); snap(); } else if (a === 'del' && layers.length > 1) { l.destroy(); layers.splice(i, 1); cur = layers[layers.length - 1]; snap(); } list(); });
  on($('#lyList'), 'change', (e) => { const li = e.target.closest('[data-i]'); if (e.target.dataset.a === 'op' && li) { layers[+li.dataset.i].opacity(+e.target.value); snap(); } });
  on($('#lyAdd'), 'click', () => addLayer());
  el.querySelectorAll('.ly-t[data-t]').forEach((b) => on(b, 'click', () => { tool = b.dataset.t; el.querySelectorAll('.ly-t[data-t]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); $('#lyStage').dataset.tool = tool; layers.forEach((l) => l.listening(tool === 'select')); }));
  const pos = () => stage.getPointerPosition();
  stage.on('mousedown touchstart', () => { if (!cur || tool === 'select') return; const p = pos(); if (!p) return; const col = $('#lyC').value, sz = +$('#lyS').value;
    if (tool === 'text') { const t = prompt('Текст'); if (t) { cur.add(new K.Text({ x: p.x, y: p.y, text: t, fontSize: Math.max(12, sz * 2), fill: col, draggable: true })); snap(); } return; }
    if (tool === 'rect') { cur.add(new K.Rect({ x: p.x - sz * 3, y: p.y - sz * 3, width: sz * 6, height: sz * 6, fill: col })); snap(); return; }
    line = new K.Line({ points: [p.x, p.y], stroke: col, strokeWidth: sz, lineCap: 'round', lineJoin: 'round', globalCompositeOperation: tool === 'eraser' ? 'destination-out' : 'source-over' }); cur.add(line); });
  stage.on('mousemove touchmove', () => { if (!line) return; const p = pos(); if (p) { line.points(line.points().concat([p.x, p.y])); cur.batchDraw(); } });
  const end = () => { if (line) { line = null; snap(); } }; stage.on('mouseup touchend mouseleave', end);
  on($('#lyU'), 'click', () => { if (hist.length > 1) { redo.push(hist.pop()); restore(hist[hist.length - 1]); } });
  on($('#lyR'), 'click', () => { const s = redo.pop(); if (s) { hist.push(s); restore(s); } });
  on($('#lyX'), 'click', () => { const a = document.createElement('a'); a.href = stage.toDataURL({ pixelRatio: 1 }); a.download = 'nox-layers.png'; a.click(); });
  on(el, 'keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); (e.shiftKey ? $('#lyR') : $('#lyU')).click(); } });
  addLayer(false); snap();
  return () => { ac.abort(); stage.destroy(); };
}
