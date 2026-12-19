/* NOX · Холст (схемы): Excalidraw 0.18 (MIT, vendor/excalidraw, React 18 внутри бандла esbuild — локально, без CDN-шрифтов) + Dexie (холсты в IndexedDB).
   V1: список холстов, автосохранение, новый/удалить (через <nox-consent> + UNDO), экспорт .excalidraw и SVG, импорт файла. V2: связь с редактором/консилиумом — «вставить схему как SVG в документ» и «отправить сцену консилиуму как задачу» (список подписей элементов). */
import { db, esc, loadScript } from '../lib/db.js';
import { icon } from '../icons.js';
import { NoxConsent } from '../components/nox-consent.js';
import { loadCss } from '../lib/css.js';
loadCss('./src/studios-h20.css');
loadCss('./src/studio-canvas.css');
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'c' + Date.now().toString(36));
let cssDone = false;
export async function mount(el) {
  if (!cssDone) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = './vendor/excalidraw/excalidraw.css'; document.head.append(l); cssDone = true; }
  el.innerHTML = `<div class="page dr nx-studio"><div class="page-h"><h1>Холст</h1><nox-state status="LIVE" reason="схемы хранятся только в этом браузере (IndexedDB)" source="Dexie" compact></nox-state><span id="drSave" class="dim mono" role="status"></span></div>
   <div class="dr-grid"><aside class="panel dr-list"><div class="ed-lh"><b>Холсты</b><wa-button id="drNew" size="s" variant="brand"><span slot="start">${icon('plus', 14)}</span>Новый</wa-button></div><div id="drDocs"></div>
    <div class="seg nx-il-margin-top-10px"><wa-button id="drImp" size="s" appearance="outlined">Импорт</wa-button><input id="drFile" type="file" accept=".excalidraw,.json" class="nx-il-display-none"></div></aside>
   <section class="dr-main"><div class="dr-bar"><input id="drTitle" class="ed-title nx-il-flex-1 nx-il-min-width-140px" placeholder="Название схемы" aria-label="Название"><wa-button id="drJson" size="s" appearance="outlined"><span slot="start">${icon('download', 14)}</span>.excalidraw</wa-button><wa-button id="drSvg" size="s" appearance="outlined"><span slot="start">${icon('download', 14)}</span>SVG</wa-button><wa-button id="drPng" size="s" appearance="outlined"><span slot="start">${icon('download', 14)}</span>PNG</wa-button><wa-button id="drMer" size="s" appearance="outlined" title="Текст mermaid → диаграмма на холсте">Диаграмма из текста</wa-button><wa-button id="drLib" size="s" appearance="outlined" title="Библиотека фигур .excalidrawlib">Библиотека фигур</wa-button><input id="drLibF" type="file" accept=".excalidrawlib,.json" class="nx-il-display-none"><wa-button id="drTask" size="s" appearance="outlined" title="Подписи элементов схемы → задача консилиуму"><span slot="start">${icon('users-group', 14)}</span>В консилиум</wa-button><wa-button id="drDel" size="s" appearance="plain"><span slot="start">${icon('x', 14)}</span>Удалить</wa-button></div>
    <div id="drHost" class="dr-host" role="region" aria-label="Холст Excalidraw" aria-busy="true"><span class="dim">загрузка редактора…</span></div></section></div></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  try { await loadScript('./vendor/excalidraw/excalidraw.js'); $('#drHost').removeAttribute('aria-busy'); } catch { const h = $('#drHost'); h.removeAttribute('aria-busy'); h.dataset.state = 'error'; h.textContent = 'Редактор Excalidraw не загрузился'; return; } let cur = null, inst = null, timer = 0, latest = null, loading = false;
  const stat = (t) => { $('#drSave').textContent = t; };
  async function list() { const L = await db.canvases.orderBy('updatedAt').reverse().toArray(); $('#drDocs').innerHTML = L.length ? L.map((d) => `<button class="ed-doc" data-id="${d.id}" aria-current="${d.id === cur?.id}"><b>${esc(d.title || 'Без названия')}</b><span class="dim mono">${new Date(d.updatedAt).toLocaleString('ru', { dateStyle: 'short', timeStyle: 'short' })} · ${(d.scene?.elements || []).filter((x) => !x.isDeleted).length} эл.</span></button>`).join('') : '<p class="dim">Холстов нет</p>'; return L; }
  async function open(id) { const d = await db.canvases.get(id); if (!d) return; flush(); cur = d; $('#drTitle').value = d.title || ''; inst?.destroy(); $('#drHost').innerHTML = ''; loading = true; latest = null;
    inst = window.NoxExcalidraw.mount($('#drHost'), { initial: d.scene ? { elements: d.scene.elements, appState: { ...(d.scene.appState || {}), collaborators: [] }, files: d.scene.files } : null, onChange: (els, app, files) => { if (loading) { loading = false; return; } latest = { elements: els, appState: { viewBackgroundColor: app.viewBackgroundColor, theme: app.theme }, files }; stat('изменено…'); clearTimeout(timer); timer = setTimeout(flush, 900); } }); stat('открыт'); list(); }
  async function flush() { clearTimeout(timer); if (!cur || !latest) return; cur.scene = latest; cur.title = $('#drTitle').value; cur.updatedAt = Date.now(); latest = null; await db.canvases.put(cur); stat('сохранено ' + new Date().toLocaleTimeString('ru')); list(); }
  const create = async (scene, title = '') => { const d = { id: uid(), title, scene: scene || null, updatedAt: Date.now() }; await db.canvases.put(d); await open(d.id); };
  on($('#drNew'), 'click', () => create(null, 'Новая схема')); on($('#drDocs'), 'click', (e) => { const b = e.target.closest('[data-id]'); if (b) open(b.dataset.id); }); on($('#drTitle'), 'input', () => { latest ||= cur?.scene; clearTimeout(timer); timer = setTimeout(flush, 600); });
  const dl = (name, text, type) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
  const nm = () => ((cur?.title || 'схема').replace(/[^\p{L}\p{N}_-]+/gu, '_') || 'scene');
  const scene = () => { const a = inst?.api(); return a ? { elements: a.getSceneElements(), appState: a.getAppState(), files: a.getFiles() } : null; };
  on($('#drJson'), 'click', () => { const s = scene(); if (s) dl(nm() + '.excalidraw', window.NoxExcalidraw.serializeAsJSON(s.elements, s.appState, s.files, 'local'), 'application/json'); });
  /* Текст → диаграмма: готовый @excalidraw/mermaid-to-excalidraw 3.6 + mermaid (vendor), грузится лениво при первом нажатии */
  on($('#drMer'), 'click', async () => {
    const a = inst?.api(); if (!a) { stat('редактор не готов'); return; }
    const src = prompt('Код mermaid (например: graph TD; A[Старт] --> B[Финиш])'); if (!src || !src.trim()) return;
    stat('строю диаграмму…');
    try {
      await loadScript('./vendor/mermaid/mermaid.min.js'); window.mermaid.initialize({ startOnLoad: false, securityLevel: 'strict' });
      const m = await import('../../vendor/excalidraw/mermaid-to-excalidraw.lazy.js');
      const { elements, files } = await m.parseMermaidToExcalidraw(src.trim().slice(0, 8000));
      const els = m.convertToExcalidrawElements(elements);
      if (files && Object.keys(files).length) a.addFiles(Object.values(files));
      a.updateScene({ elements: [...a.getSceneElements(), ...els] }); a.scrollToContent(els, { fitToViewport: true });
      stat('диаграмма добавлена: элементов ' + els.length);
    } catch (e) { stat('Не удалось построить диаграмму: ' + String(e && e.message || e).slice(0, 120)); }
  });
  /* Библиотеки фигур: готовый формат .excalidrawlib (excalidraw.com/libraries); импорт через API Excalidraw updateLibrary, без самописного хранилища */
  on($('#drLib'), 'click', () => $('#drLibF').click());
  on($('#drLibF'), 'change', async (e) => { const f = e.target.files[0]; e.target.value = ''; const a = inst?.api(); if (!f || !a) return;
    try { const j = JSON.parse(await f.text()); const items = Array.isArray(j.libraryItems) ? j.libraryItems : Array.isArray(j.library) ? j.library.map((els, n) => ({ id: 'lib' + n, status: 'published', elements: els, created: Date.now() })) : null;
      if (!items || !items.length) { stat('В файле нет фигур (нужен .excalidrawlib)'); return; }
      await a.updateLibrary({ libraryItems: items, merge: true, openLibraryMenu: true }); stat('Фигур добавлено: ' + items.length); }
    catch (err) { stat('Библиотека не загружена: ' + String(err && err.message || err).slice(0, 100)); } });
  on($('#drPng'), 'click', async () => { const s = scene(); if (!s || !s.elements.length) { stat('холст пуст'); return; }
    const svg = await window.NoxExcalidraw.exportToSvg({ elements: s.elements, appState: { ...s.appState, exportWithDarkMode: true, exportBackground: true }, files: s.files });
    const w = Math.max(1, Math.ceil(+svg.getAttribute('width') || 1)), h = Math.max(1, Math.ceil(+svg.getAttribute('height') || 1)), sc = Math.min(2, 4096 / Math.max(w, h));
    const u = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)], { type: 'image/svg+xml' })), img = new Image();
    img.onload = () => { const c = document.createElement('canvas'); c.width = Math.round(w * sc); c.height = Math.round(h * sc); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(u); c.toBlob((b) => { if (!b) { stat('PNG не получился (слишком большой холст)'); return; } const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = nm() + '.png'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }, 'image/png'); };
    img.onerror = () => { URL.revokeObjectURL(u); stat('PNG не получился: браузер не смог растрировать SVG (внешние шрифты/картинки)'); }; img.src = u; });
  on($('#drSvg'), 'click', async () => { const s = scene(); if (!s || !s.elements.length) { stat('холст пуст'); return; } const svg = await window.NoxExcalidraw.exportToSvg({ elements: s.elements, appState: { ...s.appState, exportWithDarkMode: true, exportBackground: true }, files: s.files }); dl(nm() + '.svg', new XMLSerializer().serializeToString(svg), 'image/svg+xml'); });
  on($('#drTask'), 'click', () => { const s = scene(); const t = (s?.elements || []).filter((x) => !x.isDeleted && x.text).map((x) => x.text.replace(/\s+/g, ' ')).filter(Boolean); if (!t.length) { stat('на холсте нет подписей'); return; } localStorage.setItem('nox.consilium.draft', `Схема «${cur?.title || ''}» содержит блоки:\n- ${t.join('\n- ')}\n\nЗадача: `); location.hash = '#/consilium'; });
  on($('#drImp'), 'click', () => $('#drFile').click()); on($('#drFile'), 'change', async (e) => { const f = e.target.files[0]; if (!f) return; try { const j = JSON.parse(await f.text()); if (!Array.isArray(j.elements)) throw new Error('нет elements'); await create({ elements: j.elements, appState: j.appState || {}, files: j.files || {} }, f.name.replace(/\.\w+$/, '')); } catch (er) { stat('импорт не удался: ' + er.message); } e.target.value = ''; });
  on($('#drDel'), 'click', async () => { if (!cur) return; await flush(); const d = { ...cur }; const r = await NoxConsent.ask({ category: 'delete', title: 'Удалить холст', preview: `«${d.title || 'Без названия'}» будет удалён из этого браузера.`, execute: async () => { await db.canvases.delete(d.id); return { id: d.id }; }, undo: async () => { await db.canvases.put(d); } }); if (r?.executed) { cur = null; const L = await list(); L[0] ? open(L[0].id) : create(null, 'Новая схема'); } });
  const L = await list(); L[0] ? await open(L[0].id) : await create(null, 'Первая схема');
  return () => { ac.abort(); flush(); inst?.destroy(); };
}
