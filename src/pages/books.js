import { applyCssVars } from '../lib/cssvars.js';
/* NOX · Книги: полка (Dexie) + читалка EPUB (epub.js 0.3.93, BSD-2) + PDF (PDF.js 6, Apache-2.0). Файлы читаются только в браузере.
   V1: полка, drag-drop/выбор файла, sha-квитанция, прогресс/закладки в Dexie, оглавление, размер шрифта, клавиатура ←/→, тема мира.
   V2 (лёгкая): полка с CSS-3D корешками (наклон при наведении, Motion-появление); «в задачу консилиума» = держатель контекста для чтения. */
import { db, sha256, fmtBytes, esc, loadScript } from '../lib/db.js';
import { icon } from '../icons.js';
import { NoxConsent } from '../components/nox-consent.js';
let pdfjs;
const getPdf = async () => (pdfjs ||= await import('../../vendor/pdfjs/pdf.min.mjs').then((m) => { m.GlobalWorkerOptions.workerSrc = new URL('../../vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href; return m; }));
const getEpub = async () => { await loadScript('./vendor/jszip/jszip.min.js'); await loadScript('./vendor/epubjs/epub.min.js'); return window.ePub; };
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const hueOf = (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);

export async function mount(el) {
  el.innerHTML = `<div class="page bk"><div class="page-h"><h1>Книги</h1><nox-state status="LIVE" reason="локальная библиотека (IndexedDB), без сервера" source="Dexie" compact></nox-state><span class="dim">EPUB и PDF читаются только в браузере</span></div>
  <div id="shelfV"><div class="bk-bar"><wa-button id="bkAdd" variant="brand" size="s"><span slot="start">${icon('plus', 16)}</span>Добавить книгу</wa-button><input id="bkFile" type="file" accept=".epub,.pdf,application/epub+zip,application/pdf" multiple class="nx-il-display-none"><wa-input id="bkQ" size="s" placeholder="Поиск по полке…" with-clear class="nx-il-max-width-320px"></wa-input><span id="bkMsg" class="dim" role="status"></span></div>
  <div id="bkDrop" class="bk-drop" tabindex="0">Перетащите EPUB или PDF сюда</div><div id="shelf" class="bk-shelf"></div></div>
  <div id="readV" hidden></div></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), sig = ac.signal, on = (n, e, f, o) => n.addEventListener(e, f, { signal: sig, ...o });
  let cleanups = [], urls = [];
  const msg = (t) => { $('#bkMsg').textContent = t; };

  async function shelf() {
    const q = ($('#bkQ').value || '').toLowerCase(); const L = (await db.books.orderBy('addedAt').reverse().toArray()).filter((b) => !q || b.title.toLowerCase().includes(q));
    urls.forEach(URL.revokeObjectURL); urls = [];
    $('#shelf').innerHTML = L.length ? L.map((b) => { const cv = b.cover ? URL.createObjectURL(b.cover) : ''; if (cv) urls.push(cv); const pr = Math.round((b.progress || 0) * 100);
      return `<article class="bk-card" data-cv-bh="${hueOf(b.title)}"><button class="bk-open" data-id="${b.id}" aria-label="Читать: ${esc(b.title)}"><span class="bk-cover">${cv ? `<img src="${cv}" alt="">` : `<span class="bk-ph"><b>${esc(b.title.slice(0, 60))}</b><i>${b.kind.toUpperCase()}</i></span>`}</span></button>
      <div class="bk-meta"><b title="${esc(b.title)}">${esc(b.title)}</b><span class="dim mono">${b.kind.toUpperCase()} · ${fmtBytes(b.size)} · sha ${b.sha.slice(0, 8)}</span><div class="bk-pr"><i class="nx-il-bar-fill" data-cv-pr="${pr}%"></i></div><span class="dim mono">${pr ? pr + '% прочитано' : 'не открывалась'}${b.marks?.length ? ' · закладок ' + b.marks.length : ''}</span>
      <wa-button size="s" appearance="plain" data-del="${b.id}" aria-label="Удалить ${esc(b.title)}"><span slot="start">${icon('x', 14)}</span>Удалить</wa-button></div></article>`; }).join('') : `<p class="dim bk-empty">Полка пуста. Добавьте книгу — она останется только в этом браузере.</p>`;
    applyCssVars($('#shelf'));
    const m = window.Motion; if (m?.animate && !matchMedia('(prefers-reduced-motion: reduce)').matches) m.animate($('#shelf').children, { opacity: [0, 1], y: [14, 0] }, { delay: m.stagger?.(.04) ?? 0, duration: .4 });
  }
  async function addFiles(files) {
    for (const f of files) {
      const ext = (f.name.split('.').pop() || '').toLowerCase(); if (!['epub', 'pdf'].includes(ext)) { msg(`«${f.name}»: поддерживаются только EPUB и PDF`); continue; }
      msg('читаю ' + f.name + '…'); const buf = await f.arrayBuffer(); const sha = await sha256(buf);
      if (await db.books.where('title').equals(f.name.replace(/\.\w+$/, '')).and((b) => b.sha === sha).count()) { msg('«' + f.name + '» уже на полке (sha совпал)'); continue; }
      let title = f.name.replace(/\.\w+$/, ''), cover = null, author = '';
      try {
        if (ext === 'epub') { const ePub = await getEpub(), bk = ePub(buf.slice(0)); const md = await bk.loaded.metadata; title = md.title || title; author = md.creator || ''; const u = await bk.coverUrl(); if (u) cover = await (await fetch(u)).blob(); try { await bk.ready; } catch { /* */ } setTimeout(() => { try { bk.destroy(); } catch { /* */ } }, 1500); }
        else { const P = await getPdf(), lt = P.getDocument({ data: new Uint8Array(buf.slice(0)) }), doc = await lt.promise, pg = await doc.getPage(1), vp = pg.getViewport({ scale: .5 }), c = document.createElement('canvas'); c.width = vp.width; c.height = vp.height; await pg.render({ canvasContext: c.getContext('2d'), viewport: vp }).promise; cover = await new Promise((r) => c.toBlob(r, 'image/jpeg', .8)); const info = await doc.getMetadata().catch(() => null); title = info?.info?.Title || title; author = info?.info?.Author || ''; lt.destroy().catch(() => {}); }
      } catch (e) { msg('метаданные не прочитаны (' + e.message + '), книга добавлена без обложки'); }
      await db.books.add({ title, author, kind: ext, size: f.size, sha, addedAt: Date.now(), blob: new Blob([buf], { type: f.type }), cover, progress: 0, marks: [] });
      msg(`добавлено: «${title}» · sha-256 ${sha.slice(0, 12)}…`);
    } await shelf();
  }
  on($('#bkAdd'), 'click', () => $('#bkFile').click()); on($('#bkFile'), 'change', (e) => addFiles([...e.target.files]).then(() => { e.target.value = ''; }));
  const drop = $('#bkDrop'); on(drop, 'dragover', (e) => { e.preventDefault(); drop.dataset.over = '1'; }); on(drop, 'dragleave', () => delete drop.dataset.over); on(drop, 'drop', (e) => { e.preventDefault(); delete drop.dataset.over; addFiles([...e.dataTransfer.files]); });
  on(drop, 'keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') $('#bkFile').click(); }); on(drop, 'click', () => $('#bkFile').click());
  on($('#bkQ'), 'input', shelf);
  on($('#shelf'), 'click', async (e) => {
    const o = e.target.closest('[data-id]'); if (o) return read(+o.dataset.id);
    const d = e.target.closest('[data-del]'); if (d) { const b = await db.books.get(+d.dataset.del); const r = await NoxConsent.ask({ category: 'delete', title: 'Удалить книгу с полки', preview: `«${b.title}» (${fmtBytes(b.size)}, sha ${b.sha.slice(0, 12)}…) будет удалена из этого браузера. Исходный файл на диске не затрагивается.`, execute: async () => { await db.books.delete(b.id); return { id: b.id, sha: b.sha }; }, undo: async () => { await db.books.add(b); } }); if (r?.executed || r?.confirmed) shelf(); }
  });

  /* ---------- читалка ---------- */
  async function read(id) {
    const b = await db.books.get(id); if (!b) return; $('#shelfV').hidden = true; const R = $('#readV'); R.hidden = false;
    R.innerHTML = `<div class="bk-r"><header class="bk-rh"><wa-button id="rBack" size="s" appearance="outlined"><span slot="start">${icon('x', 16)}</span>К полке</wa-button><b class="bk-rt">${esc(b.title)}</b><span class="dim">${esc(b.author || '')}</span><span class="nx-il-flex-1"></span>
      <wa-button id="rToc" size="s" appearance="plain" ${b.kind === 'pdf' ? 'hidden' : ''}><span slot="start">${icon('list-check', 16)}</span>Оглавление</wa-button><wa-button id="rMark" size="s" appearance="plain"><span slot="start">${icon('star', 16)}</span>Закладка</wa-button>
      <wa-button id="rSm" size="s" appearance="plain" aria-label="Меньше">A−</wa-button><wa-button id="rLg" size="s" appearance="plain" aria-label="Больше">A+</wa-button><wa-button id="rCtx" size="s" appearance="plain" title="Передать выделенное/страницу консилиуму как задачу"><span slot="start">${icon('users-group', 16)}</span>В консилиум</wa-button></header>
      <div class="bk-body"><button id="rPrev" class="bk-nav" aria-label="Назад">‹</button><div id="rView" class="bk-view" tabindex="0"></div><button id="rNext" class="bk-nav" aria-label="Вперёд">›</button></div>
      <footer class="bk-rf"><span id="rPos" class="mono dim"></span><div class="bk-pr bk-prw"><i id="rBar"></i></div></footer>
      <wa-drawer id="rDr" label="Оглавление и закладки" placement="end"><div id="rTocL"></div></wa-drawer></div>`;
    const Q = (s) => R.querySelector(s); let api;
    const save = (p) => db.books.update(id, p);
    const back = () => { api?.destroy?.(); cleanups.forEach((f) => f()); cleanups = []; R.hidden = true; R.innerHTML = ''; $('#shelfV').hidden = false; shelf(); };
    Q('#rBack').addEventListener('click', back);
    const fresh = await db.books.get(id); let fs = +localStorage.getItem('nox.books.fs') || 100;
    if (b.kind === 'epub') api = await epub(Q, b, fresh, save, fs); else api = await pdf(Q, b, fresh, save);
    cleanups.push(() => api?.cleanup?.());
    Q('#rPrev').addEventListener('click', () => api.prev()); Q('#rNext').addEventListener('click', () => api.next());
    const key = (e) => { if (R.hidden || e.target.closest('input,textarea,wa-input')) return; if (e.key === 'ArrowRight' || e.key === 'PageDown') { api.next(); e.preventDefault(); } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { api.prev(); e.preventDefault(); } else if (e.key === 'Escape') back(); };
    document.addEventListener('keydown', key, { signal: sig });
    Q('#rSm').addEventListener('click', () => { fs = Math.max(70, fs - 10); localStorage.setItem('nox.books.fs', fs); api.zoom?.(fs); }); Q('#rLg').addEventListener('click', () => { fs = Math.min(220, fs + 10); localStorage.setItem('nox.books.fs', fs); api.zoom?.(fs); });
    Q('#rToc').addEventListener('click', () => { Q('#rDr').open = true; }); 
    Q('#rMark').addEventListener('click', async () => { const m = api.here(); const cur = (await db.books.get(id)).marks || []; cur.push({ ...m, at: Date.now() }); await save({ marks: cur }); drawMarks(); Q('#rPos').textContent = 'закладка добавлена'; });
    Q('#rCtx').addEventListener('click', () => { const t = api.selection?.() || api.pageText?.() || ''; if (!t) { Q('#rPos').textContent = 'нечего передавать: выделите текст'; return; } localStorage.setItem('nox.consilium.draft', `Из книги «${b.title}»:\n\n${t.slice(0, 4000)}\n\nЗадача: `); location.hash = '#/consilium'; });
    async function drawMarks() { const f = await db.books.get(id), box = Q('#rTocL'); const marks = f.marks || []; const mk = box.querySelector('.mk') || document.createElement('div'); mk.className = 'mk'; mk.innerHTML = `<h3 class="nx-il-font-size-13px nx-il-margin-12px-0-6px">Закладки</h3>` + (marks.length ? marks.map((m, i) => `<div class="bk-mk"><wa-button size="s" appearance="plain" data-go="${i}">${esc(m.label || 'позиция')} <span class="dim mono">${new Date(m.at).toLocaleDateString('ru')}</span></wa-button><wa-button size="s" appearance="plain" data-rm="${i}" aria-label="Удалить закладку">${icon('x', 12)}</wa-button></div>`).join('') : '<p class="dim">нет закладок</p>'); box.append(mk);
      mk.onclick = async (e) => { const g = e.target.closest('[data-go]'), r = e.target.closest('[data-rm]'); if (g) { api.goto(marks[+g.dataset.go]); Q('#rDr').open = false; } if (r) { marks.splice(+r.dataset.rm, 1); await save({ marks }); drawMarks(); } }; }
    api.onToc?.(drawMarks); drawMarks();
    Q('#rView').focus();
  }
  async function epub(Q, b, fresh, save, fs) {
    const ePub = await getEpub(), book = ePub(await b.blob.arrayBuffer()), rend = book.renderTo(Q('#rView'), { width: '100%', height: '100%', flow: 'paginated', spread: 'auto', allowScriptedContent: false });
    const theme = () => ({ body: { color: css('--nox-text') || '#eee', background: 'transparent', 'font-family': css('--nox-font-body') || 'serif', 'line-height': '1.7' }, 'a, a:link': { color: css('--nox-accent') || '#fa0' }, '::selection': { background: 'rgba(255,160,64,.35)' } });
    const T = theme(); let FS = fs; rend.hooks.content.register((c) => { try { c.addStylesheetRules({ body: T.body, 'a, a:link': T['a, a:link'], '::selection': T['::selection'] }); c.css('font-size', FS + '%'); } catch { /* контент закрыт */ } });
    await rend.display(fresh.cfi || undefined); await book.ready; const nav = await book.loaded.navigation;
    try { await book.locations.generate(1200); } catch { /* без расчёта позиций */ }
    let sel = '', here = null, dead = false;
    rend.on('relocated', (loc) => { if (dead) return; here = loc; const p = book.locations.length() ? book.locations.percentageFromCfi(loc.start.cfi) : 0; Q('#rBar').style.setProperty('width', Math.round(p * 100) + '%'); Q('#rPos').textContent = `${Math.round(p * 100)}% · ${loc.start.displayed?.page ?? ''}${loc.start.displayed?.total ? '/' + loc.start.displayed.total : ''} гл.`; save({ cfi: loc.start.cfi, progress: p }); });
    rend.on('selected', (cfi, c) => { sel = c.window.getSelection().toString(); });
    rend.on('keydown', (e) => { if (e.key === 'ArrowRight') rend.next(); if (e.key === 'ArrowLeft') rend.prev(); });
    const toc = (items, d = 0) => items.map((i) => `<div class="nx-il-pad-left-var" data-cv-pl="${d * 14}px"><wa-button size="s" appearance="plain" data-href="${esc(i.href)}">${esc((i.label || '').trim())}</wa-button></div>${i.subitems?.length ? toc(i.subitems, d + 1) : ''}`).join('');
    const drawToc = () => { let t = Q('#rTocL').querySelector('.tc'); if (!t) { t = document.createElement('div'); t.className = 'tc'; Q('#rTocL').prepend(t); } t.innerHTML = '<h3 class="nx-il-font-size-13px nx-il-margin-0-0-6px">Оглавление</h3>' + (nav.toc.length ? toc(nav.toc) : '<p class="dim">в книге нет оглавления</p>'); applyCssVars(t); t.onclick = (e) => { const h = e.target.closest('[data-href]'); if (h) { rend.display(h.dataset.href); Q('#rDr').open = false; } }; };
    return { prev: () => rend.prev(), next: () => rend.next(), zoom: (v) => { FS = v; try { rend.getContents().forEach((c) => c.css('font-size', v + '%')); } catch { /* закрыто */ } }, selection: () => sel, here: () => ({ cfi: here?.start.cfi, label: nav.toc.find((t) => here && t.href && here.start.href.endsWith(t.href.split('#')[0]))?.label?.trim() || `поз. ${Q('#rPos').textContent}` }), goto: (m) => rend.display(m.cfi), onToc: (cb) => { drawToc(); const o = cb; api2.cb = o; }, cleanup: () => { dead = true; try { book.ready.then(() => setTimeout(() => { try { book.destroy(); } catch { /* */ } }, 300), () => {}); } catch { /* уже закрыта */ } } };
  }
  const api2 = {};
  async function pdf(Q, b, fresh, save) {
    const P = await getPdf(), lt = P.getDocument({ data: new Uint8Array(await b.blob.arrayBuffer()) }), doc = await lt.promise; let dead = false, page = fresh.page || 1, scale = 1.3, task = null, text = '';
    const cv = document.createElement('canvas'), tl = document.createElement('div'); tl.className = 'textLayer'; Q('#rView').append(cv); Q('#rView').classList.add('bk-pdf');
    async function draw() {
      if (dead) return; page = Math.min(Math.max(1, page), doc.numPages); const pg = await doc.getPage(page), vp = pg.getViewport({ scale: scale * (devicePixelRatio > 1 ? 1 : 1) }), dpr = Math.min(devicePixelRatio || 1, 2);
      cv.width = vp.width * dpr; cv.height = vp.height * dpr; cv.style.setProperty('width', vp.width + 'px'); cv.style.setProperty('height', vp.height + 'px'); task?.cancel?.(); task = pg.render({ canvasContext: cv.getContext('2d'), viewport: vp, transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : null }); try { await task.promise; } catch { return; }
      const tc = await pg.getTextContent(); text = tc.items.map((i) => i.str).join(' ');
      const pr = page / doc.numPages; Q('#rBar').style.setProperty('width', Math.round(pr * 100) + '%'); Q('#rPos').textContent = `стр. ${page} из ${doc.numPages}`; save({ page, progress: pr });
    }
    await draw();
    return { prev: () => { page--; draw(); }, next: () => { page++; draw(); }, zoom: (v) => { scale = 1.3 * v / 100; draw(); }, selection: () => getSelection().toString(), pageText: () => text, here: () => ({ page, label: 'стр. ' + page }), goto: (m) => { page = m.page || 1; draw(); }, cleanup: () => { dead = true; try { task?.cancel?.(); } catch { /* */ } lt.destroy().catch(() => {}); } };
  }
  await shelf();
  return () => { ac.abort(); cleanups.forEach((f) => f()); urls.forEach(URL.revokeObjectURL); };
}
