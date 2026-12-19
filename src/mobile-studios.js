/* NOX · мобильные надстройки студий (M1/M3, ≤600px для листа Фото; жесты и зеркала графиков — на любом touch).
   Принцип: готовые движки не трогаем (Konva «Слои», Excalidraw «Холст», WaveSurfer, ECharts, uPlot) — тонкий слой поверх DOM страницы.
   Фото (#/photo): форма-лист снизу, просмотр галереи свайпами, «Поделиться» (Web Share API, файл → ссылка → копирование), переход в «Слои» для маски.
   Видео (cinema): pinch-zoom/pan и двойной тап ±10 с. Музыка: pinch по волне (событие nox:wave-zoom → ws.zoom). Холст: Excalidraw уже понимает pinch/pan — только touch-action.
   Графики: текстовое зеркало (таблица в <details>) для ECharts и uPlot. Всё без выдуманных данных: зеркало строится из того, что уже на графике. */
const mq = matchMedia('(max-width: 600px)');
const say = (t) => { const l = document.getElementById('live'); if (l) l.textContent = t; };
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* ---------- общий жест pinch/pan (pointer events) ---------- */
export function pinchPan(el, { min = 1, max = 4, onChange, onTap, onDoubleTap } = {}) {
  const pts = new Map(); let s = 1, x = 0, y = 0, d0 = 0, s0 = 1, last = 0, moved = false, p0 = null;
  const clamp = () => { s = Math.min(max, Math.max(min, s)); const lim = (s - 1) * 150 * s; x = Math.min(lim, Math.max(-lim, x)); y = Math.min(lim, Math.max(-lim, y)); if (s === 1) { x = 0; y = 0; } };
  const emit = () => { clamp(); onChange?.({ scale: s, x, y }); };
  const dist = () => { const [a, b] = [...pts.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  const down = (e) => { pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); moved = false; p0 = { x: e.clientX, y: e.clientY }; if (pts.size === 2) { d0 = dist(); s0 = s; for (const id of pts.keys()) el.setPointerCapture?.(id); } };
  const move = (e) => {
    const p = pts.get(e.pointerId); if (!p) return;
    if (pts.size === 2) { pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); s = s0 * dist() / Math.max(1, d0); moved = true; emit(); return; }
    if (Math.hypot(e.clientX - p0.x, e.clientY - p0.y) > 8) moved = true;
    if (s > 1) { x += e.clientX - p.x; y += e.clientY - p.y; emit(); }
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  };
  const up = (e) => {
    const had = pts.delete(e.pointerId);
    if (!had || moved || pts.size) return;
    const now = performance.now(), r = el.getBoundingClientRect(), fx = (e.clientX - r.left) / Math.max(1, r.width);
    if (now - last < 300) { last = 0; onDoubleTap?.(fx); } else { last = now; onTap?.(fx); }
  };
  el.addEventListener('pointerdown', down); el.addEventListener('pointermove', move);
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', (e) => pts.delete(e.pointerId));
  return { reset() { s = 1; x = 0; y = 0; emit(); }, destroy() { el.removeEventListener('pointerdown', down); el.removeEventListener('pointermove', move); el.removeEventListener('pointerup', up); } };
}

/* ---------- M1 · Фото ---------- */
let phCleanup = null;
function enhancePhoto(ph) {
  if (!ph.querySelector('.ph-form')) return; /* .ph есть и у Persona */
  if (ph.dataset.mobEnh) return; if (phCleanup) { phCleanup(); phCleanup = null; } ph.dataset.mobEnh = '1';
  const form = ph.querySelector('.ph-form'); if (!form) return;
  const ac = new AbortController(), sig = { signal: ac.signal };
  const fab = document.createElement('button'); fab.type = 'button'; fab.className = 'ph-fab'; fab.textContent = '＋ Новая генерация'; fab.setAttribute('aria-haspopup', 'dialog');
  const scrim = document.createElement('div'); scrim.className = 'ph-scrim'; scrim.hidden = true;
  const bar = document.createElement('div'); bar.className = 'ph-sheet-bar';
  bar.innerHTML = '<span class="ph-grip" aria-hidden="true"></span><button type="button" class="ph-sheet-x" aria-label="Закрыть форму">×</button>';
  form.prepend(bar);
  const note = document.createElement('p'); note.className = 'ph-dim';
  note.innerHTML = 'Steps / CFG / sampler / размер — необязательные, пустые не отправляются. LoRA: контракта нет (HOLD). Маска пальцем: <a href="#/layers">открыть «Слои»</a> (кисть работает на touch); передача маски в Ателье — HOLD, пока поля mask в submit нет (подключу, когда веб добавит).';
  form.querySelector('form')?.append(note);
  const mst = document.createElement('p'); mst.className = 'ph-dim'; mst.id = 'ph-mask-st'; mst.setAttribute('role', 'status'); form.querySelector('form')?.append(mst);
  const maskState = () => { let has = false; try { has = !!sessionStorage.getItem('nox.photo.mask'); } catch { /* нет хранилища */ } const edit = form.querySelector('input[name=mode]:checked')?.value === 'edit'; mst.textContent = has ? (edit ? 'Маска из «Слоёв» будет отправлена вместе с запросом.' : 'Маска из «Слоёв» сохранена; переключите режим на «Правка фото», чтобы отправить.') : 'Маска не задана (рисуется в «Слоях»).'; };
  form.addEventListener('change', maskState, sig); maskState();
  ph.append(fab, scrim);
  let openSt = false, pushed = false, opener = null;
  const set = (v) => {
    if (openSt === v) return; openSt = v; form.dataset.sheet = v ? 'open' : 'closed'; scrim.hidden = !v; fab.hidden = v;
    if (v) { opener = document.activeElement; form.setAttribute('role', 'dialog'); form.setAttribute('aria-modal', 'true'); form.setAttribute('aria-label', 'Новая генерация'); history.pushState({ nxPh: 1 }, ''); pushed = true; setTimeout(() => form.querySelector('textarea')?.focus(), 50); }
    else { form.removeAttribute('role'); form.removeAttribute('aria-modal'); form.removeAttribute('aria-label'); if (pushed) { pushed = false; if (history.state?.nxPh) history.back(); } (opener || fab).focus?.({ preventScroll: true }); }
  };
  const apply = () => { if (mq.matches) { if (!form.dataset.sheet) form.dataset.sheet = 'closed'; fab.hidden = openSt; } else { delete form.dataset.sheet; fab.hidden = true; scrim.hidden = true; openSt = false; } };
  apply(); mq.addEventListener('change', apply, sig);
  let want = null; try { want = sessionStorage.getItem('nox.photo.sheet'); sessionStorage.removeItem('nox.photo.sheet'); } catch { /* нет хранилища */ }
  if (want === 'edit') { const r = form.querySelector('input[name=mode][value=edit]'); if (r) { r.checked = true; r.dispatchEvent(new Event('change', { bubbles: true })); } maskState(); if (mq.matches) setTimeout(() => set(true), 30); }
  fab.addEventListener('click', () => set(true), sig); scrim.addEventListener('click', () => set(false), sig);
  bar.querySelector('.ph-sheet-x').addEventListener('click', () => set(false), sig);
  addEventListener('popstate', () => { if (openSt && pushed) { pushed = false; set(false); } }, sig);
  form.addEventListener('keydown', (e) => {
    if (!openSt) return;
    if (e.key === 'Escape') { e.preventDefault(); set(false); return; }
    if (e.key === 'Tab') { const f = [...form.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),textarea,select')].filter((n) => n.offsetParent); if (!f.length) return; const a = f[0], z = f[f.length - 1]; if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); } }
  }, sig);
  /* свайп вниз по планке закрывает */
  let y0 = null; bar.addEventListener('pointerdown', (e) => { y0 = e.clientY; bar.setPointerCapture?.(e.pointerId); }, sig);
  bar.addEventListener('pointerup', (e) => { if (y0 != null && e.clientY - y0 > 60) set(false); y0 = null; }, sig);
  /* после успешной постановки (поле ошибки пусто) лист закрывается */
  form.addEventListener('submit', () => setTimeout(() => { if (openSt && !ph.querySelector('#ph-err')?.textContent) set(false); }, 120), sig);
  /* галерея */
  ph.addEventListener('click', (e) => { const img = e.target.closest('img[data-ph="img"]'); if (!img) return; const all = [...ph.querySelectorAll('img[data-ph="img"]')].filter((n) => !n.hidden); openViewer(all, all.indexOf(img)); }, sig);
  phCleanup = () => { ac.abort(); fab.remove(); scrim.remove(); bar.remove(); note.remove(); delete form.dataset.sheet; delete ph.dataset.mobEnh; };
}
async function shareImage(src, text) {
  const url = new URL(src, location.href).href;
  try {
    if (navigator.canShare) { const r = await fetch(url); const b = await r.blob(); const f = new File([b], 'nox-photo.' + ((b.type || 'image/png').split('/')[1] || 'png'), { type: b.type || 'image/png' }); if (navigator.canShare({ files: [f] })) { await navigator.share({ files: [f], text }); return 'Отправлено'; } }
  } catch (e) { if (e.name === 'AbortError') return ''; }
  try { if (navigator.share) { await navigator.share({ title: 'NOX · Фото', text, url }); return 'Отправлено'; } } catch (e) { if (e.name === 'AbortError') return ''; }
  try { await navigator.clipboard.writeText(url); return 'Ссылка скопирована (Web Share недоступен в этом браузере)'; } catch { return 'Поделиться недоступно: откройте изображение и сохраните вручную'; }
}
function openViewer(imgs, i0) {
  if (!imgs.length || i0 < 0) return;
  let i = i0; const dlg = document.createElement('dialog'); dlg.className = 'ph-viewer'; dlg.setAttribute('aria-label', 'Просмотр изображения');
  dlg.innerHTML = '<div class="pv-top"><span class="pv-n" aria-live="polite"></span><button type="button" data-a="share">Поделиться</button><button type="button" data-a="x" aria-label="Закрыть">×</button></div><div class="pv-stage"><img alt=""><button type="button" class="pv-nav pv-p" data-a="p" aria-label="Предыдущее">‹</button><button type="button" class="pv-nav pv-nx" data-a="n" aria-label="Следующее">›</button></div><p class="pv-cap"></p><p class="pv-msg" role="status"></p>';
  const im = dlg.querySelector('img'), st = dlg.querySelector('.pv-stage');
  im.addEventListener('error', () => { dlg.querySelector('.pv-msg').textContent = 'Изображение не загрузилось: ссылка Ателье недоступна.'; });
  const show = (k) => { i = (k + imgs.length) % imgs.length; const s = imgs[i]; im.src = s.currentSrc || s.src; im.alt = s.alt; dlg.querySelector('.pv-n').textContent = (i + 1) + ' / ' + imgs.length; dlg.querySelector('.pv-cap').textContent = s.closest('figure')?.querySelector('figcaption')?.textContent?.trim() || ''; dlg.querySelector('.pv-msg').textContent = ''; pp.reset(); };
  const pp = pinchPan(st, { max: 4, onChange: ({ scale, x, y }) => { im.style.setProperty('--pv-s', scale); im.style.setProperty('--pv-x', x + 'px'); im.style.setProperty('--pv-y', y + 'px'); st.dataset.zoom = scale > 1 ? '1' : '0'; }, onDoubleTap: () => pp.reset() });
  let sx = null; st.addEventListener('pointerdown', (e) => { sx = e.clientX; }); st.addEventListener('pointerup', (e) => { if (sx != null && st.dataset.zoom !== '1' && Math.abs(e.clientX - sx) > 50) show(i + (e.clientX < sx ? 1 : -1)); sx = null; });
  dlg.addEventListener('click', async (e) => { const a = e.target.closest('[data-a]')?.dataset.a; if (a === 'x') dlg.close(); else if (a === 'p') show(i - 1); else if (a === 'n') show(i + 1); else if (a === 'share') { const m = await shareImage(im.src, dlg.querySelector('.pv-cap').textContent.slice(0, 200)); dlg.querySelector('.pv-msg').textContent = m; if (m) say(m); } });
  dlg.addEventListener('keydown', (e) => { if (e.key === 'ArrowLeft') show(i - 1); else if (e.key === 'ArrowRight') show(i + 1); });
  dlg.addEventListener('close', () => { pp.destroy(); dlg.remove(); imgs[i]?.focus?.(); });
  document.body.append(dlg); show(i); dlg.showModal();
}

/* ---------- M3 · Видео / Музыка ---------- */
function enhanceVideo(v) {
  if (v.dataset.mobEnh) return; v.dataset.mobEnh = '1';
  const pp = pinchPan(v, { max: 4, onChange: ({ scale, x, y }) => { v.style.setProperty('--vz-s', scale); v.style.setProperty('--vz-x', x + 'px'); v.style.setProperty('--vz-y', y + 'px'); v.dataset.zoom = scale > 1 ? '1' : '0'; },
    onDoubleTap: (fx) => { if (fx < .33) { v.currentTime = Math.max(0, v.currentTime - 10); say('−10 с'); } else if (fx > .67) { v.currentTime = Math.min(v.duration || 1e9, v.currentTime + 10); say('+10 с'); } else pp.reset(); } });
}
function enhanceWave(w) {
  if (w.dataset.mobEnh) return; w.dataset.mobEnh = '1'; let z = 0;
  const pts = new Map(); let d0 = 0, z0 = 0;
  w.addEventListener('pointerdown', (e) => { pts.set(e.pointerId, e.clientX); if (pts.size === 2) { const [a, b] = [...pts.values()]; d0 = Math.abs(a - b); z0 = z; } });
  w.addEventListener('pointermove', (e) => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, e.clientX); if (pts.size === 2 && d0 > 0) { const [a, b] = [...pts.values()]; z = Math.min(400, Math.max(0, z0 + (Math.abs(a - b) - d0) / 2)); w.dispatchEvent(new CustomEvent('nox:wave-zoom', { detail: Math.round(z) })); } });
  const rm = (e) => pts.delete(e.pointerId); w.addEventListener('pointerup', rm); w.addEventListener('pointercancel', rm);
}

/* Видео-монтаж (vedit): скраб по дорожкам пальцем (перемотка по доле ширины), метки in/out остаются на range ≥44 px */
function enhanceTimeline(tl) {
  if (tl.dataset.mobEnh) return; tl.dataset.mobEnh = '1';
  const v = () => document.getElementById('veV'); let on = false;
  const seek = (lane, e) => { const vid = v(); if (!vid || !isFinite(vid.duration) || !vid.duration) return; const r = lane.getBoundingClientRect(); const f = Math.min(1, Math.max(0, (e.clientX - r.left) / Math.max(1, r.width))); vid.currentTime = f * vid.duration; say(Math.round(vid.currentTime) + ' с'); };
  tl.addEventListener('pointerdown', (e) => { const l = e.target.closest('.ve-lane'); if (!l) return; on = true; l.setPointerCapture?.(e.pointerId); seek(l, e); });
  tl.addEventListener('pointermove', (e) => { if (!on) return; const l = e.target.closest('.ve-lane'); if (l) seek(l, e); });
  const off = () => { on = false; }; tl.addEventListener('pointerup', off); tl.addEventListener('pointercancel', off);
}

/* Граф-нод (litegraph): подгонка под ширину, pinch → масштаб */
function enhanceFlow(cv) {
  if (cv.dataset.mobEnh) return; cv.dataset.mobEnh = '1';
  const stage = cv.parentElement, fit = () => { const w = Math.max(280, Math.floor(stage.clientWidth)); if (w !== cv.width) cv.dispatchEvent(new CustomEvent('nox:graph-resize', { detail: { w, h: mq.matches ? Math.min(560, Math.round(innerHeight * .6)) : cv.height } })); };
  if (mq.matches) fit(); addEventListener('resize', () => { if (mq.matches) fit(); });
  const pts = new Map(); let d0 = 0;
  const dist = () => { const [a, b] = [...pts.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  cv.addEventListener('pointerdown', (e) => { pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (pts.size === 2) d0 = dist(); });
  cv.addEventListener('pointermove', (e) => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (pts.size === 2 && d0 > 0) { const d = dist(); cv.dispatchEvent(new CustomEvent('nox:graph-zoom', { detail: { factor: d / d0 } })); d0 = d; } });
  const rm = (e) => pts.delete(e.pointerId); cv.addEventListener('pointerup', rm); cv.addEventListener('pointercancel', rm);
}
/* Слои (Konva): вписать сцену в ширину, pinch → масштаб, второй палец отменяет штрих */
function enhanceLayers(st) {
  if (st.dataset.mobEnh) return; st.dataset.mobEnh = '1'; let sc = 1;
  const apply = (v) => { sc = Math.min(3, Math.max(.3, v)); st.dispatchEvent(new CustomEvent('nox:stage-scale', { detail: sc })); };
  const fit = () => { if (mq.matches && st.parentElement) apply(Math.min(1, (st.parentElement.clientWidth - 4) / 960)); }; fit();
  const m = document.getElementById('lyM');
  if (m && !document.getElementById('lyMP')) {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'ly-t'; b.id = 'lyMP'; b.textContent = 'Маска → Фото'; m.after(b);
    b.addEventListener('click', () => { m.click(); setTimeout(() => { let ok = false; try { ok = !!sessionStorage.getItem('nox.photo.mask'); } catch { /* нет хранилища */ } if (!ok) { say('Маска не сохранена: нарисуйте на слое и повторите'); return; } try { sessionStorage.setItem('nox.photo.sheet', 'edit'); } catch { /* нет хранилища */ } location.hash = '#/photo'; }, 60); });
  }
  const pts = new Map(); let d0 = 0, s0 = 1;
  const dist = () => { const [a, b] = [...pts.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  st.addEventListener('pointerdown', (e) => { pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (pts.size === 2) { d0 = dist(); s0 = sc; st.dispatchEvent(new CustomEvent('nox:stroke-cancel')); } }, true);
  st.addEventListener('pointermove', (e) => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (pts.size === 2 && d0 > 0) apply(s0 * dist() / d0); }, true);
  const rm = (e) => pts.delete(e.pointerId); st.addEventListener('pointerup', rm, true); st.addEventListener('pointercancel', rm, true);
}

/* ---------- текстовые зеркала графиков ---------- */
function tableHtml(head, rows) { return '<table><thead><tr>' + head.map((h) => `<th scope="col">${esc(h)}</th>`).join('') + '</tr></thead><tbody>' + rows.map((r) => '<tr>' + r.map((c, k) => (k === 0 ? `<th scope="row">${esc(c)}</th>` : `<td>${esc(c)}</td>`)).join('') + '</tr>').join('') + '</tbody></table>'; }
function mirror(host, title, head, rows) {
  let d = host.nextElementSibling; if (!d || !d.classList?.contains('nx-chart-mirror')) { d = document.createElement('details'); d.className = 'nx-chart-mirror'; host.after(d); }
  const open = d.open; d.innerHTML = `<summary>Данные графика в тексте${title ? ': ' + esc(title) : ''}</summary>` + (rows.length ? tableHtml(head, rows) : '<p>Нет данных (график пуст).</p>'); d.open = open;
  host.setAttribute('role', 'img'); if (!host.getAttribute('aria-label')) host.setAttribute('aria-label', 'График' + (title ? ': ' + title : '') + '; данные ниже в тексте');
}
function mirrorEcharts(host) {
  const ec = window.echarts; const inst = ec?.getInstanceByDom?.(host); if (!inst) return;
  const build = () => {
    const o = inst.getOption?.(); if (!o) return; const series = (o.series || []).filter((s) => s.data);
    if (!series.length) { mirror(host, o.title?.[0]?.text || '', ['—'], []); return; }
    const cats = o.xAxis?.[0]?.data; const rows = [];
    if (series[0].type === 'pie') series[0].data.forEach((p) => rows.push([p.name, p.value]));
    else if (cats) { const head = ['Категория', ...series.map((s, k) => s.name || 'Ряд ' + (k + 1))]; cats.forEach((c, k) => rows.push([c?.value ?? c, ...series.map((s) => { const p = s.data[k]; return Array.isArray(p) ? p.join(' / ') : (p?.value ?? p); })])); mirror(host, o.title?.[0]?.text || '', head, rows); return; }
    else series[0].data.forEach((p, k) => rows.push([p?.name ?? k + 1, Array.isArray(p) ? p.join(' / ') : (p?.value ?? p)]));
    mirror(host, o.title?.[0]?.text || '', ['Элемент', 'Значение'], rows);
  };
  if (!host.dataset.mirrorOn) { host.dataset.mirrorOn = '1'; inst.on('finished', build); } build();
}

/* ---------- слежение за DOM страницы ---------- */
function scan() {
  const view = document.getElementById('view'); if (!view) return;
  const ph = view.querySelector('.ph:has(.ph-form)'); if (ph) enhancePhoto(ph); else if (phCleanup) { phCleanup(); phCleanup = null; }
  view.querySelectorAll('video#v, video#veV').forEach(enhanceVideo);
  const tl = view.querySelector('#veTl'); if (tl) enhanceTimeline(tl);
  const pc = view.querySelector('.ph-cards'); if (pc) pc.dataset.mobEnh = '1';
  const w = view.querySelector('#msW'); if (w) enhanceWave(w);
  const fx = view.querySelector('#fxCv'); if (fx) enhanceFlow(fx);
  const ly = view.querySelector('#lyStage'); if (ly) enhanceLayers(ly);
  /* зеркало ECharts строит веб-компонент <nox-chart-mirror> (brain/tools); запасное — только там, где его нет (иначе дубль таблиц) */
  if (!view.querySelector('nox-chart-mirror')) view.querySelectorAll('[_echarts_instance_]').forEach(mirrorEcharts);
}
document.addEventListener('nox:chart-data', (e) => { const { host, title, head, rows } = e.detail || {}; if (host) mirror(host, title || '', head || [], rows || []); });
let t = 0; new MutationObserver(() => { clearTimeout(t); t = setTimeout(scan, 80); }).observe(document.documentElement, { childList: true, subtree: true });
scan();
