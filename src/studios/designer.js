/* NOX · Студия дизайнера. Fabric.js 7.4 (MIT). Структура: ПРЕСЕТЫ + ИНСТРУМЕНТЫ · ХОЛСТ · СЛОИ + СВОЙСТВА.
   Экспорт PNG/SVG/JSON. Автосохранение в IndexedDB (nox-studios.designs). Без сервера. Клавиатура: слои — кнопки, свойства — поля, Delete удаляет выбранное. */
import * as fabric from '../../vendor/fabric/fabric.min.mjs';
import { sdb, esc, dl, stateHtml, fmtBytes } from './common.js';

const PRESETS = { post: ['Пост 1080×1080', 1080, 1080], story: ['Сторис 1080×1920', 1080, 1920], banner: ['Баннер 1200×630', 1200, 630], a4: ['A4 794×1123', 794, 1123] };
const ID = 'fabric-main';
let api = null;
export const chatHooks = () => ({ context: () => api?.ctx() || '', onApply: (c) => api?.add(c.payload.text) });
export async function mount(el) {
  el.innerHTML = `<div class="st-h"><h2>Дизайнер</h2>${stateHtml('LIVE', 'Fabric 7.4 локально; файлы не уходят на сервер', 'Fabric.js 7.4')}<span class="sp"></span><span class="st-msg" id="dzM" role="status"></span></div>
  <div class="st-grid two"><section class="st-col" aria-label="Холст">
   <div class="st-bar" id="dzTools" role="toolbar" aria-label="Инструменты"><label class="sr-only" for="dzPre">Размер холста</label><select id="dzPre">${Object.entries(PRESETS).map(([k, v]) => `<option value="${k}">${v[0]}</option>`).join('')}</select>
    <button class="st-btn" data-add="rect" type="button">Прямоугольник</button><button class="st-btn" data-add="ellipse" type="button">Эллипс</button><button class="st-btn" data-add="text" type="button">Текст</button>
    <span class="file-pick"><input id="dzImg" type="file" accept="image/png,image/jpeg,image/webp,image/svg+xml" class="sr-only"><label class="st-btn" for="dzImg" style="margin:0;color:var(--nox-text);font-size:13px">Изображение</label></span></div>
   <div class="st-bar"><button class="st-btn" id="dzUndo" type="button">Отменить</button><button class="st-btn" id="dzRedo" type="button">Вернуть</button><button class="st-btn" id="dzDup" type="button">Дубль</button><button class="st-btn" id="dzDel" type="button">Удалить</button><button class="st-btn" id="dzFront" type="button">Выше</button><button class="st-btn" id="dzBack" type="button">Ниже</button></div>
   <div class="st-stage" id="dzStage"><canvas id="dzC" aria-label="Холст дизайна" role="img"></canvas></div>
   <div class="st-bar"><button class="st-btn pri" id="dzPng" type="button">PNG</button><button class="st-btn" id="dzSvg" type="button">SVG</button><button class="st-btn" id="dzJson" type="button">JSON</button><span class="file-pick"><input id="dzLoad" type="file" accept="application/json" class="sr-only"><label class="st-btn" for="dzLoad" style="margin:0;color:var(--nox-text);font-size:13px">Открыть JSON</label></span></div></section>
   <aside class="st-col"><section class="panel" aria-labelledby="dzLh"><h3 id="dzLh" style="margin:0 0 6px;font-size:16px">Слои</h3><ul class="st-list" id="dzLay"></ul></section>
    <section class="panel" aria-labelledby="dzPh"><h3 id="dzPh" style="margin:0 0 6px;font-size:16px">Свойства</h3><div id="dzProp" class="st-col"><p class="st-note">Выберите объект на холсте или в слоях.</p></div></section></aside></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }), msg = (t) => ($('#dzM').textContent = t);
  const cv = new fabric.Canvas($('#dzC'), { width: 1080, height: 1080, backgroundColor: '#ffffff', preserveObjectStacking: true });
  let hist = [], hi = -1, lock = false, tm = 0;
  const fit = () => { const w = Math.min($('#dzStage').clientWidth - 16 || 640, cv.getWidth()), k = w / cv.getWidth(); cv.setDimensions({ width: Math.round(cv.getWidth() * k), height: Math.round(cv.getHeight() * k) }, { cssOnly: true }); };
  const snap = () => { if (lock) return; const j = JSON.stringify(cv.toJSON()); if (hist[hi] === j) return; hist = hist.slice(0, hi + 1); hist.push(j); if (hist.length > 60) hist.shift(); hi = hist.length - 1; clearTimeout(tm); tm = setTimeout(() => sdb.designs.put({ id: ID, json: j, w: cv.getWidth(), h: cv.getHeight(), updatedAt: Date.now() }), 600); };
  const restore = async (j) => { lock = true; await cv.loadFromJSON(JSON.parse(j)); lock = false; cv.requestRenderAll(); layers(); props(); };
  const name = (o, i) => o.nname || (o.type === 'textbox' || o.type === 'i-text' || o.type === 'text' ? 'Текст: ' + String(o.text || '').slice(0, 18) : { rect: 'Прямоугольник', ellipse: 'Эллипс', image: 'Изображение' }[o.type] || o.type) + ' ' + (i + 1);
  function layers() { const os = cv.getObjects(); $('#dzLay').innerHTML = os.length ? os.map((o, i) => `<li class="st-bar"><button class="st-btn" style="flex:1;justify-content:flex-start" data-i="${i}" aria-pressed="${cv.getActiveObject() === o}" type="button">${esc(name(o, i))}</button><button class="st-btn" data-v="${i}" aria-pressed="${o.visible !== false}" aria-label="Видимость: ${esc(name(o, i))}" type="button">${o.visible === false ? '○' : '●'}</button></li>`).reverse().join('') : '<li class="st-note">Холст пуст. Добавьте объект.</li>'; }
  function props() {
    const o = cv.getActiveObject(); if (!o) { $('#dzProp').innerHTML = '<p class="st-note">Выберите объект на холсте или в слоях.</p>'; return; }
    const isT = o.type === 'textbox'; $('#dzProp').innerHTML = `<div class="st-field"><label for="dpF">Заливка</label><input id="dpF" type="color" value="${/^#[0-9a-f]{6}$/i.test(o.fill) ? o.fill : '#000000'}"></div>${isT ? `<div class="st-field"><label for="dpT">Текст</label><textarea id="dpT" rows="3">${esc(o.text)}</textarea></div><div class="st-field"><label for="dpS">Размер шрифта</label><input id="dpS" type="number" min="8" max="400" value="${Math.round(o.fontSize)}"></div>` : ''}<div class="st-field"><label for="dpO">Непрозрачность, %</label><input id="dpO" type="range" min="5" max="100" value="${Math.round((o.opacity ?? 1) * 100)}"></div><div class="st-field"><label for="dpA">Угол, °</label><input id="dpA" type="number" min="-360" max="360" value="${Math.round(o.angle || 0)}"></div>`;
  }
  const add = (o) => { cv.add(o); cv.setActiveObject(o); cv.requestRenderAll(); };
  const cx = () => cv.getWidth() / 2, cy = () => cv.getHeight() / 2, A = () => Math.min(cv.getWidth(), cv.getHeight());
  on($('#dzTools'), 'click', (e) => { const b = e.target.closest('[data-add]'); if (!b) return; const k = b.dataset.add, s = A() * .3;
    if (k === 'rect') add(new fabric.Rect({ left: cx() - s / 2, top: cy() - s / 2, width: s, height: s, fill: '#E9B465', rx: 12, ry: 12 }));
    else if (k === 'ellipse') add(new fabric.Ellipse({ left: cx() - s / 2, top: cy() - s / 3, rx: s / 2, ry: s / 3, fill: '#8EC9FA' }));
    else add(new fabric.Textbox('Заголовок', { left: cx() - A() * .3, top: cy() - 40, width: A() * .6, fontSize: Math.round(A() / 10), fontFamily: 'Segoe UI, Arial, sans-serif', fontWeight: '700', fill: '#14161c' })); });
  on($('#dzPre'), 'change', (e) => { const [, w, h] = PRESETS[e.target.value]; cv.setDimensions({ width: w, height: h }); fit(); snap(); msg(`${w}×${h}`); });
  on($('#dzImg'), 'change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; if (f.size > 12 * 1048576) return msg('файл больше 12 МБ — отклонён'); const url = URL.createObjectURL(f); try { const im = await fabric.FabricImage.fromURL(url); const k = Math.min(1, A() * .6 / Math.max(im.width, im.height)); im.set({ left: cx() - im.width * k / 2, top: cy() - im.height * k / 2, scaleX: k, scaleY: k }); add(im); } catch (er) { msg('FAIL изображение: ' + er.message); } finally { URL.revokeObjectURL(url); } });
  on($('#dzLay'), 'click', (e) => { const b = e.target.closest('[data-i],[data-v]'); if (!b) return; const os = cv.getObjects(); if (b.dataset.i != null) { cv.setActiveObject(os[+b.dataset.i]); cv.requestRenderAll(); } else { const o = os[+b.dataset.v]; o.visible = o.visible === false; if (!o.visible) cv.discardActiveObject(); cv.requestRenderAll(); snap(); layers(); } });
  on($('#dzProp'), 'input', (e) => { const o = cv.getActiveObject(); if (!o) return; const v = e.target.value; const m = { dpF: () => o.set('fill', v), dpT: () => o.set('text', v), dpS: () => o.set('fontSize', +v || 8), dpO: () => o.set('opacity', +v / 100), dpA: () => o.rotate(+v || 0) }[e.target.id]; m?.(); cv.requestRenderAll(); });
  on($('#dzProp'), 'change', snap);
  const act = (f) => () => { const o = cv.getActiveObject(); if (o) { f(o); cv.requestRenderAll(); snap(); layers(); } };
  on($('#dzDel'), 'click', act((o) => { cv.remove(o); cv.discardActiveObject(); }));
  on($('#dzDup'), 'click', async () => { const o = cv.getActiveObject(); if (!o) return; const c = await o.clone(); c.set({ left: o.left + 24, top: o.top + 24 }); add(c); });
  on($('#dzFront'), 'click', act((o) => cv.bringObjectForward(o))); on($('#dzBack'), 'click', act((o) => cv.sendObjectBackwards(o)));
  on($('#dzUndo'), 'click', async () => { if (hi > 0) await restore(hist[--hi]); }); on($('#dzRedo'), 'click', async () => { if (hi < hist.length - 1) await restore(hist[++hi]); });
  on(el, 'keydown', (e) => { if (e.key === 'Delete' && !/INPUT|TEXTAREA|SELECT/.test(e.target.tagName) && !cv.getActiveObject()?.isEditing) $('#dzDel').click(); });
  cv.on('object:added', () => { snap(); layers(); }); cv.on('object:removed', () => { snap(); layers(); }); cv.on('object:modified', () => { snap(); layers(); });
  cv.on('selection:created', () => { layers(); props(); }); cv.on('selection:updated', () => { layers(); props(); }); cv.on('selection:cleared', () => { layers(); props(); });
  on($('#dzPng'), 'click', async () => { const b = await (await fetch(cv.toDataURL({ format: 'png', multiplier: 1 }))).blob(); dl('nox-design.png', b); msg('PNG ' + cv.getWidth() + '×' + cv.getHeight() + ', ' + fmtBytes(b.size)); });
  on($('#dzSvg'), 'click', () => { dl('nox-design.svg', cv.toSVG(), 'image/svg+xml'); msg('SVG сохранён (шрифты — системные)'); });
  on($('#dzJson'), 'click', () => dl('nox-design.json', JSON.stringify({ nox_design: 1, w: cv.getWidth(), h: cv.getHeight(), canvas: cv.toJSON() }), 'application/json'));
  on($('#dzLoad'), 'change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; try { const j = JSON.parse(await f.text()); if (j.nox_design !== 1) throw new Error('не файл дизайна NOX'); cv.setDimensions({ width: j.w, height: j.h }); await restore(JSON.stringify(j.canvas)); fit(); snap(); msg('открыто'); } catch (er) { msg('FAIL: ' + er.message); } });
  const ro = new ResizeObserver(fit); ro.observe($('#dzStage'));
  api = { ctx: () => `Холст ${cv.getWidth()}×${cv.getHeight()}, слоёв: ${cv.getObjects().length}: ${cv.getObjects().map((o, i) => name(o, i)).join('; ').slice(0, 600)}`, add: (t) => { add(new fabric.Textbox(t.slice(0, 400), { left: cx() - A() * .3, top: cy() - 40, width: A() * .6, fontSize: Math.round(A() / 22), fontFamily: 'Segoe UI, Arial, sans-serif', fill: '#14161c' })); return 'добавлено на холст текстовым слоем'; } };
  const saved = await sdb.designs.get(ID); if (saved) { cv.setDimensions({ width: saved.w, height: saved.h }); await restore(saved.json); const k = Object.entries(PRESETS).find(([, v]) => v[1] === saved.w && v[2] === saved.h)?.[0]; if (k) $('#dzPre').value = k; } fit(); snap(); layers();
  return () => { api = null; ac.abort(); ro.disconnect(); clearTimeout(tm); cv.dispose(); };
}
