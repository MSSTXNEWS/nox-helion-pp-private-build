/* NOX · Книги: полка (Dexie) + читалка EPUB (epub.js 0.3.93, BSD-2) + PDF (PDF.js 6, Apache-2.0). Файлы читаются только в браузере.
   V1: полка, drag-drop/выбор файла, sha-квитанция, прогресс/закладки в Dexie, оглавление, размер шрифта, клавиатура ←/→, тема мира.
   V2 (лёгкая): полка с CSS-3D корешками (наклон при наведении, Motion-появление); «в задачу консилиума» = держатель контекста для чтения. */
import { emptyHtml } from '../kits/empty.js';
import { studioSkin } from '../lib/studio-skin.js';
import { db, sha256, fmtBytes, esc, loadScript } from '../lib/db.js';
import { icon } from '../icons.js';
import { NoxConsent } from '../components/nox-consent.js';
import { sfbSkin, dlText } from '../lib/sfb-skin.js';
import DOMPurify from '../../vendor/purify.es.mjs';
let pdfjs;
const getPdf = async () => (pdfjs ||= await import('../../vendor/pdfjs/pdf.min.mjs').then((m) => { m.GlobalWorkerOptions.workerSrc = new URL('../../vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href; return m; }));
const getEpub = async () => { await loadScript('./vendor/jszip/jszip.min.js'); await loadScript('./vendor/epubjs/epub.min.js'); return window.ePub; };
const GL = 'data-augmented-ui="tl-clip br-clip border"';
const ring = (p) => `<div class="bkx-ring" role="img" aria-label="${p == null ? 'Прогресс: нет данных' : 'Прочитано ' + Math.round(p * 100) + '%'}"><div class="g-ring" style="--v:${p == null ? 0 : (p * 100).toFixed(1)}"></div><b>${p == null ? '—' : Math.round(p * 100) + '%'}</b></div>`;
const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const hueOf = (s) => [...s].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);

export async function mount(el) { sfbSkin(el);
  for (const href of ['./vendor/augmented-ui/augmented-ui.min.css', './src/glass.css', './vendor/ready/glass-kit/nox-kpi.css', './src/consilium/consilium.css', './src/pages/books.css']) if (!document.querySelector(`link[href="${href}"]`)) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; document.head.append(l); }
  el.innerHTML = `<div class="bkx" data-noart><header class="bkx-h"><h1>Книги</h1><nox-state status="LIVE" reason="локальная библиотека (IndexedDB), без сервера" source="Dexie" compact></nox-state><span>EPUB и PDF читаются только в браузере</span></header>
  <div id="shelfV"><aside class="bkx-side gl" ${GL}><div id="bkCont"></div></aside>
    <main><div class="bk-bar gl" ${GL}><wa-button id="bkAdd" variant="brand" size="s"><span slot="start">${icon('plus', 16)}</span>Добавить книгу</wa-button><input id="bkFile" type="file" accept=".epub,.pdf,.docx,.txt,.md,.html,application/epub+zip,application/pdf" multiple style="display:none"><input id="bkQ" type="search" placeholder="Поиск по полке…" aria-label="Поиск по полке"><span id="bkMsg" role="status"></span></div>
    <div id="bkDrop" class="bk-drop gl" ${GL} tabindex="0"></div><div id="shelf" class="bk-shelf"></div></main></div><div id="readV" hidden></div></div>`;
  /* без случайных кадров на плашках (fill/art.js) */
  const noart = () => el.querySelectorAll('div,aside,main,header,section,article,button').forEach((e) => e.setAttribute('data-noart', ''));
  const nm = new MutationObserver(noart); nm.observe(el, { childList: true, subtree: true }); noart();
  const $ = (s) => el.querySelector(s), ac = new AbortController(), sig = ac.signal, on = (n, e, f, o) => n.addEventListener(e, f, { signal: sig, ...o });
  let cleanups = [], urls = [];
  const msg = (t) => { $('#bkMsg').textContent = t; };

  async function shelf() {
    const q = ($('#bkQ').value || '').toLowerCase(), ALL = await db.books.orderBy('addedAt').reverse().toArray(), L = ALL.filter((b) => !q || b.title.toLowerCase().includes(q)), last = ALL.filter((b) => b.lastAt).sort((a, b) => b.lastAt - a.lastAt)[0];
    $('#bkCont').innerHTML = `<h2>Сейчас читаю</h2>${ring(last ? last.progress || 0 : null)}${last ? `<b class="bkx-t">${esc(last.title)}</b><small>${new Date(last.lastAt).toLocaleString('ru', { dateStyle: 'short', timeStyle: 'short' })}</small><button class="sfb-btn pri" data-id="${last.id}">Читать дальше</button>` : '<small>Нет данных: откройте книгу с полки.</small>'}<h2>Закладки</h2>${ALL.some((b) => b.marks?.length) ? ALL.flatMap((b) => (b.marks || []).map((m) => `<button type="button" class="bkx-mk" data-id="${b.id}"><b>${esc(b.title)}</b><small>${esc(m.label || 'позиция')}</small></button>`)).slice(0, 12).join('') : '<small>Нет данных</small>'}`;
    urls.forEach(URL.revokeObjectURL); urls = [];
    $('#shelf').innerHTML = L.length ? L.map((b) => { const cv = b.cover ? URL.createObjectURL(b.cover) : ''; if (cv) urls.push(cv); const pr = Math.round((b.progress || 0) * 100);
      return `<article class="bk-card" style="--bh:${hueOf(b.title)}"><button class="bk-open" data-id="${b.id}" aria-label="Читать: ${esc(b.title)}"><span class="bk-cover">${cv ? `<img src="${cv}" alt="">` : `<span class="bk-ph"><b>${esc(b.title.slice(0, 60))}</b><i>${b.kind.toUpperCase()}</i></span>`}</span></button>
      <div class="bk-meta"><b title="${esc(b.title)}">${esc(b.title)}</b><span class="dim mono">${b.kind.toUpperCase()} · ${fmtBytes(b.size)} · sha ${b.sha.slice(0, 8)}</span><div class="bk-pr"><i style="width:${pr}%"></i></div><span class="dim mono">${pr ? pr + '% прочитано' : 'не открывалась'}${b.marks?.length ? ' · закладок ' + b.marks.length : ''}</span>
      <wa-button size="s" appearance="plain" data-del="${b.id}" aria-label="Удалить ${esc(b.title)}"><span slot="start">${icon('x', 14)}</span>Удалить</wa-button></div></article>`; }).join('') : emptyHtml('book', 'Полка пуста', 'Добавьте EPUB или PDF — книга останется только в этом браузере.');
    const m = window.Motion; if (m?.animate && !matchMedia('(prefers-reduced-motion: reduce)').matches) m.animate($('#shelf').children, { opacity: [0, 1], y: [14, 0] }, { delay: m.stagger?.(.04) ?? 0, duration: .4 });
  }
  /* .docx/.txt/.md/.html → EPUB 3 в браузере (mammoth BSD-2 + marked + DOMPurify + JSZip); главы — по заголовкам h1/h2 */
  async function toEpub(f) { const n = f.name, ttl = n.replace(/\.\w+$/, ''); let html;
    if (/\.docx$/i.test(n)) { await loadScript('./vendor/mammoth/mammoth.browser.min.js'); html = (await window.mammoth.convertToHtml({ arrayBuffer: await f.arrayBuffer() })).value; }
    else { const t = await f.text(); html = /\.html?$/i.test(n) ? t : /\.(md|markdown)$/i.test(n) ? (await import('../../vendor/marked.esm.js')).marked.parse(t) : t.split(/\n{2,}/).map((p) => '<p>' + esc(p) + '</p>').join(''); }
    await loadScript('./vendor/jszip/jszip.min.js'); const body = new DOMParser().parseFromString(DOMPurify.sanitize(html), 'text/html').body, ch = [{ t: ttl, n: [] }];
    [...body.childNodes].forEach((x) => { if (/^H[12]$/.test(x.nodeName) && ch.at(-1).n.length) ch.push({ t: x.textContent.trim() || ttl, n: [] }); else if (/^H[12]$/.test(x.nodeName)) ch.at(-1).t = x.textContent.trim() || ttl; ch.at(-1).n.push(x); });
    const X = (t, nodes) => `<?xml version="1.0" encoding="UTF-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head><meta charset="utf-8"/><title>${esc(t)}</title></head><body>${nodes.map((x) => new XMLSerializer().serializeToString(x).replace(/ xmlns="http:\/\/www\.w3\.org\/1999\/xhtml"/g, '')).join('')}</body></html>`, z = new window.JSZip();
    z.file('mimetype', 'application/epub+zip', { compression: 'STORE' }); z.file('META-INF/container.xml', '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>');
    ch.forEach((c, i) => z.file(`OEBPS/c${i}.xhtml`, X(c.t, c.n)));
    z.file('OEBPS/nav.xhtml', `<?xml version="1.0" encoding="UTF-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>${esc(ttl)}</title></head><body><nav epub:type="toc"><ol>${ch.map((c, i) => `<li><a href="c${i}.xhtml">${esc(c.t)}</a></li>`).join('')}</ol></nav></body></html>`);
    z.file('OEBPS/content.opf', `<?xml version="1.0" encoding="UTF-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">nox-${Date.now()}</dc:identifier><dc:title>${esc(ttl)}</dc:title><dc:language>ru</dc:language><meta property="dcterms:modified">${new Date().toISOString().slice(0, 19)}Z</meta></metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>${ch.map((c, i) => `<item id="c${i}" href="c${i}.xhtml" media-type="application/xhtml+xml"/>`).join('')}</manifest><spine>${ch.map((c, i) => `<itemref idref="c${i}"/>`).join('')}</spine></package>`);
    return new File([await z.generateAsync({ type: 'blob', mimeType: 'application/epub+zip' })], ttl + '.epub', { type: 'application/epub+zip' }); }
  async function addFiles(files) {
    for (let f of files) {
      if (/\.(docx|txt|md|markdown|html?)$/i.test(f.name)) { try { msg('конвертирую «' + f.name + '» в EPUB…'); f = await toEpub(f); } catch (e) { msg('FAIL конвертация «' + f.name + '»: ' + e.message); continue; } }
      const ext = (f.name.split('.').pop() || '').toLowerCase(); if (!['epub', 'pdf'].includes(ext)) { msg(`«${f.name}»: поддерживаются EPUB, PDF (читалка) и .docx/.txt/.md/.html (конвертируются в EPUB)`); continue; }
      msg('читаю ' + f.name + '…'); const buf = await f.arrayBuffer(); const sha = await sha256(buf);
      if (await db.books.where('title').equals(f.name.replace(/\.\w+$/, '')).and((b) => b.sha === sha).count()) { msg('«' + f.name + '» уже на полке (sha совпал)'); continue; }
      let title = f.name.replace(/\.\w+$/, ''), cover = null, author = '';
      try {
        if (ext === 'epub') { const ePub = await getEpub(), bk = ePub(buf.slice(0)); const md = await bk.loaded.metadata; title = md.title || title; author = md.creator || ''; const u = await bk.coverUrl(); if (u) cover = await (await fetch(u)).blob(); try { await bk.ready; } catch { /* */ } setTimeout(() => { try { bk.destroy(); } catch { /* */ } }, 1500); }
        else { const P = await getPdf(), lt = P.getDocument({ data: new Uint8Array(buf.slice(0)) }), doc = await lt.promise, pg = await doc.getPage(1), vp = pg.getViewport({ scale: .8 }), c = document.createElement('canvas'); c.width = vp.width; c.height = vp.height; await pg.render({ canvasContext: c.getContext('2d'), viewport: vp }).promise; cover = await new Promise((r) => c.toBlob(r, 'image/jpeg', .8)); const info = await doc.getMetadata().catch(() => null); title = info?.info?.Title || title; author = info?.info?.Author || ''; lt.destroy().catch(() => {}); }
      } catch (e) { msg('метаданные не прочитаны (' + e.message + '), книга добавлена без обложки'); }
      await db.books.add({ title, author, kind: ext, size: f.size, sha, addedAt: Date.now(), blob: new Blob([buf], { type: f.type }), cover, progress: 0, marks: [] });
      msg(`добавлено: «${title}» · sha-256 ${sha.slice(0, 12)}…`);
    } await shelf();
  }
  on($('#bkAdd'), 'click', () => $('#bkFile').click()); on($('#bkFile'), 'change', (e) => addFiles([...e.target.files]).then(() => { e.target.value = ''; }));
  const drop = $('#bkDrop'); on(drop, 'dragover', (e) => { e.preventDefault(); drop.dataset.over = '1'; }); on(drop, 'dragleave', () => delete drop.dataset.over); on(drop, 'drop', (e) => { e.preventDefault(); delete drop.dataset.over; addFiles([...e.dataTransfer.files]); });
  on(drop, 'keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') $('#bkFile').click(); }); on(drop, 'click', () => $('#bkFile').click());
  drop.setAttribute('role', 'button'); drop.setAttribute('aria-label', 'Добавить книгу: перетащите EPUB или PDF сюда или нажмите'); drop.innerHTML = '<b>Перетащите EPUB, PDF, DOCX, TXT или MD сюда или нажмите</b><span class="dim"> · файлы остаются в браузере</span>';
  /* экспорт: закладки всех книг → Markdown; опись полки → JSON (без самих файлов) */
  $('#bkQ').insertAdjacentHTML('afterend', '<wa-button id="bkExM" size="s" appearance="outlined">Закладки .md</wa-button><wa-button id="bkExJ" size="s" appearance="outlined">Опись .json</wa-button>');
  on($('#bkExM'), 'click', async () => { const A = await db.books.toArray(), t = A.filter((b) => (b.marks || []).length).map((b) => `## ${b.title}${b.author ? ' — ' + b.author : ''}\n\n` + b.marks.map((m) => `- ${m.label || 'позиция'} (${new Date(m.at).toLocaleDateString('ru')})`).join('\n')).join('\n\n'); if (!t) return msg('закладок нет — нечего экспортировать'); dlText('nox-books-bookmarks.md', '# Закладки\n\n' + t + '\n', 'text/markdown;charset=utf-8'); });
  on($('#bkExJ'), 'click', async () => { const A = await db.books.toArray(); if (!A.length) return msg('полка пуста'); dlText('nox-books-index.json', JSON.stringify(A.map((b) => ({ title: b.title, author: b.author, kind: b.kind, size: b.size, sha256: b.sha, progress: b.progress, marks: (b.marks || []).length })), null, 1), 'application/json'); });
  on($('#bkQ'), 'input', shelf);
  on($('#bkCont'), 'click', (e) => { const o = e.target.closest('[data-id]'); if (o) read(+o.dataset.id); });
  on($('#shelf'), 'click', async (e) => {
    const o = e.target.closest('[data-id]'); if (o) return read(+o.dataset.id);
    const d = e.target.closest('[data-del]'); if (d) { const b = await db.books.get(+d.dataset.del); const r = await NoxConsent.ask({ category: 'delete', title: 'Удалить книгу с полки', preview: `«${b.title}» (${fmtBytes(b.size)}, sha ${b.sha.slice(0, 12)}…) будет удалена из этого браузера. Исходный файл на диске не затрагивается.`, execute: async () => { await db.books.delete(b.id); return { id: b.id, sha: b.sha }; }, undo: async () => { await db.books.add(b); } }); if (r?.executed || r?.confirmed) shelf(); }
  });

  /* ---------- читалка ---------- */
  async function read(id) {
    const b = await db.books.get(id); if (!b) return; $('#shelfV').hidden = true; const R = $('#readV'); R.hidden = false;
    R.innerHTML = `<div class="bk-r"><aside id="rDr" class="bkx-side gl" ${GL} aria-label="Оглавление и поиск"><button type="button" id="rDrX" class="bkx-x" aria-label="Закрыть оглавление">×</button><div class="bk-sr"><input id="rSq" type="search" placeholder="Поиск по тексту книги…" aria-label="Поиск по книге"><div id="rSr" class="sfb-note" role="status"></div><ol id="rSl" class="sfb-list"></ol></div><div id="rTocL"></div></aside>
      <main class="gl" ${GL}><header class="bk-rh"><wa-button id="rBack" size="s" appearance="outlined">‹ К полке</wa-button><b class="bk-rt">${esc(b.title)}</b><span class="dim">${esc(b.author || '')}</span></header>
      <div class="bk-body"><button id="rPrev" class="bk-nav" aria-label="Назад">‹</button><div id="rView" class="bk-view" tabindex="0"></div><button id="rNext" class="bk-nav" aria-label="Вперёд">›</button></div>
      <footer class="bk-rf"><span id="rPos" class="mono"></span><div class="bk-pr bk-prw"><i id="rBar"></i></div></footer></main>
      <aside class="bkx-tools gl" ${GL}><div id="rRing">${ring(null)}</div><div class="bkx-btns"><wa-button id="rToc" size="s" appearance="outlined"><span slot="start">${icon('list-check', 16)}</span>Оглавление</wa-button><wa-button id="rMark" size="s" appearance="outlined"><span slot="start">${icon('star', 16)}</span>Закладка</wa-button>
      <wa-button id="rSm" size="s" appearance="outlined" aria-label="Меньше">A−</wa-button><wa-button id="rLg" size="s" appearance="outlined" aria-label="Больше">A+</wa-button><wa-button id="rCtx" size="s" appearance="outlined" title="Передать выделенное/страницу консилиуму как задачу"><span slot="start">${icon('users-group', 16)}</span>В консилиум</wa-button></div><div id="rMarks"></div></aside></div>`;
    const Q = (s) => R.querySelector(s); let api;
    const drOpen = (v) => Q('#rDr').classList.toggle('open', v);
    const bar = Q('#rBar'); new MutationObserver(() => { Q('#rRing').innerHTML = ring((parseFloat(bar.style.width) || 0) / 100); }).observe(bar, { attributes: true, attributeFilter: ['style'] });
    Q('#rDrX').addEventListener('click', () => drOpen(false));
    const save = (p) => db.books.update(id, { ...p, lastAt: Date.now() });
    const back = () => { api?.destroy?.(); cleanups.forEach((f) => f()); cleanups = []; R.hidden = true; R.innerHTML = ''; $('#shelfV').hidden = false; shelf(); };
    Q('#rBack').addEventListener('click', back);
    const fresh = await db.books.get(id); let fs = +localStorage.getItem('nox.books.fs') || 100;
    if (b.kind === 'epub') api = await epub(Q, b, fresh, save, fs); else api = await pdf(Q, b, fresh, save);
    cleanups.push(() => api?.cleanup?.());
    Q('#rPrev').addEventListener('click', () => api.prev()); Q('#rNext').addEventListener('click', () => api.next());
    const key = (e) => { if (R.hidden || e.target.closest('input,textarea,wa-input')) return; if (e.key === 'ArrowRight' || e.key === 'PageDown') { api.next(); e.preventDefault(); } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { api.prev(); e.preventDefault(); } else if (e.key === 'Escape') back(); };
    document.addEventListener('keydown', key, { signal: sig });
    Q('#rSm').addEventListener('click', () => { fs = Math.max(70, fs - 10); localStorage.setItem('nox.books.fs', fs); api.zoom?.(fs); }); Q('#rLg').addEventListener('click', () => { fs = Math.min(220, fs + 10); localStorage.setItem('nox.books.fs', fs); api.zoom?.(fs); });
    Q('#rToc').addEventListener('click', () => { drOpen(true); setTimeout(() => Q('#rSq')?.focus(), 250); });
    let sqT = 0; Q('#rSq').addEventListener('input', () => { clearTimeout(sqT); sqT = setTimeout(async () => { const qv = Q('#rSq').value.trim(), L = Q('#rSl'); if (qv.length < 2) { L.innerHTML = ''; Q('#rSr').textContent = ''; return; } if (!api.search) { Q('#rSr').textContent = 'поиск для этого формата недоступен'; return; } Q('#rSr').textContent = 'ищу…'; const res = await api.search(qv); Q('#rSr').textContent = res.length ? `найдено: ${res.length}${res.length >= 60 ? '+' : ''}` : 'ничего не найдено'; L.innerHTML = res.map((r, i) => `<li><button class="sfb-row" style="width:100%;cursor:pointer;color:inherit;font:inherit;text-align:start" data-sr="${i}"><span>${esc(r.label)}</span><span class="dim mono">${esc(r.where || '')}</span></button></li>`).join(''); L.onclick = (e) => { const g = e.target.closest('[data-sr]'); if (g) { res[+g.dataset.sr].go(); drOpen(false); } }; }, 350); });
    document.addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f' && !R.hidden) { e.preventDefault(); drOpen(true); setTimeout(() => Q('#rSq')?.focus(), 250); } }, { signal: sig }); 
    Q('#rMark').addEventListener('click', async () => { const m = api.here(); const cur = (await db.books.get(id)).marks || []; cur.push({ ...m, at: Date.now() }); await save({ marks: cur }); drawMarks(); Q('#rPos').textContent = 'закладка добавлена'; });
    Q('#rCtx').addEventListener('click', () => { const t = api.selection?.() || api.pageText?.() || ''; if (!t) { Q('#rPos').textContent = 'нечего передавать: выделите текст'; return; } localStorage.setItem('nox.consilium.draft', `Из книги «${b.title}»:\n\n${t.slice(0, 4000)}\n\nЗадача: `); location.hash = '#/consilium'; });
    async function drawMarks() { const f = await db.books.get(id), box = Q('#rMarks'); const marks = f.marks || []; const mk = box.querySelector('.mk') || document.createElement('div'); mk.className = 'mk'; mk.innerHTML = `<h3>Закладки</h3>` + (marks.length ? marks.map((m, i) => `<div class="bk-mk"><wa-button size="s" appearance="plain" data-go="${i}">${esc(m.label || 'позиция')} <span class="dim mono">${new Date(m.at).toLocaleDateString('ru')}</span></wa-button><wa-button size="s" appearance="plain" data-rm="${i}" aria-label="Удалить закладку">${icon('x', 12)}</wa-button></div>`).join('') : '<p class="dim">нет закладок</p>'); box.append(mk);
      mk.onclick = async (e) => { const g = e.target.closest('[data-go]'), r = e.target.closest('[data-rm]'); if (g) { api.goto(marks[+g.dataset.go]); drOpen(false); } if (r) { marks.splice(+r.dataset.rm, 1); await save({ marks }); drawMarks(); } }; }
    api.onToc?.(drawMarks); drawMarks();
    Q('#rView').focus();
  }
  async function epub(Q, b, fresh, save, fs) {
    const ePub = await getEpub(), book = ePub(await b.blob.arrayBuffer()), rend = book.renderTo(Q('#rView'), { width: '100%', height: '100%', flow: 'paginated', spread: 'auto', allowScriptedContent: false });
    const theme = () => ({ body: { color: css('--nox-text') || '#eee', background: 'transparent', 'font-family': css('--nox-font-body') || 'serif', 'line-height': '1.7' }, 'a, a:link': { color: css('--nox-accent') || '#fa0' }, '::selection': { background: 'rgba(255,160,64,.35)' } });
    const T = theme(); let FS = fs; rend.hooks.content.register((c) => { try { c.addStylesheetRules({ html: { 'color-scheme': 'dark' }, body: T.body, 'a, a:link': T['a, a:link'], '::selection': T['::selection'] }); c.css('font-size', FS + '%'); } catch { /* контент закрыт */ } });
    await rend.display(fresh.cfi || undefined); await book.ready; const nav = await book.loaded.navigation;
    try { await book.locations.generate(1200); } catch { /* без расчёта позиций */ }
    let sel = '', here = null, dead = false;
    rend.on('relocated', (loc) => { if (dead) return; here = loc; const p = book.locations.length() ? book.locations.percentageFromCfi(loc.start.cfi) : 0; Q('#rBar').style.width = Math.round(p * 100) + '%'; Q('#rPos').textContent = `${Math.round(p * 100)}% · ${loc.start.displayed?.page ?? ''}${loc.start.displayed?.total ? '/' + loc.start.displayed.total : ''} гл.`; save({ cfi: loc.start.cfi, progress: p }); });
    rend.on('selected', (cfi, c) => { sel = c.window.getSelection().toString(); });
    rend.reportLocation(); /* первое relocated проходит до подписки — без этого кольцо и позиция пустые */
    rend.on('keydown', (e) => { if (e.key === 'ArrowRight') rend.next(); if (e.key === 'ArrowLeft') rend.prev(); });
    const toc = (items, d = 0) => items.map((i) => `<div style="padding-left:${d * 14}px"><wa-button size="s" appearance="plain" data-href="${esc(i.href)}">${esc((i.label || '').trim())}</wa-button></div>${i.subitems?.length ? toc(i.subitems, d + 1) : ''}`).join('');
    const drawToc = () => { let t = Q('#rTocL').querySelector('.tc'); if (!t) { t = document.createElement('div'); t.className = 'tc'; Q('#rTocL').prepend(t); } t.innerHTML = '<h3 style="font-size:13px;margin:0 0 6px">Оглавление</h3>' + (nav.toc.length ? toc(nav.toc) : '<p class="dim">в книге нет оглавления</p>'); t.onclick = (e) => { const h = e.target.closest('[data-href]'); if (h) { rend.display(h.dataset.href); drOpen(false); } }; };
    return { prev: () => rend.prev(), next: () => rend.next(), zoom: (v) => { FS = v; try { rend.getContents().forEach((c) => c.css('font-size', v + '%')); } catch { /* закрыто */ } }, search: async (q) => { const out = []; for (const item of book.spine.spineItems) { try { await item.load(book.load.bind(book)); const r = item.find(q) || []; const lab = nav.toc.find((t) => t.href && item.href && t.href.split('#')[0].endsWith(item.href))?.label?.trim() || ''; r.slice(0, 6).forEach((x) => out.push({ label: x.excerpt, where: lab, go: () => rend.display(x.cfi) })); item.unload(); } catch { /* раздел не читается */ } if (out.length >= 60) break; } return out; }, selection: () => sel, here: () => ({ cfi: here?.start.cfi, label: nav.toc.find((t) => here && t.href && here.start.href.endsWith(t.href.split('#')[0]))?.label?.trim() || `поз. ${Q('#rPos').textContent}` }), goto: (m) => rend.display(m.cfi), onToc: (cb) => { drawToc(); const o = cb; api2.cb = o; }, cleanup: () => { dead = true; try { book.ready.then(() => setTimeout(() => { try { book.destroy(); } catch { /* */ } }, 300), () => {}); } catch { /* уже закрыта */ } } };
  }
  const api2 = {};
  async function pdf(Q, b, fresh, save) {
    const P = await getPdf(), lt = P.getDocument({ data: new Uint8Array(await b.blob.arrayBuffer()) }), doc = await lt.promise; let dead = false, page = fresh.page || 1, scale = 1.3, task = null, text = '';
    const cv = document.createElement('canvas'), im = document.createElement('img'); im.alt = 'Страница книги'; im.style.cssText = 'max-width:100%;height:auto;display:block;margin:0 auto;background:#fff'; Q('#rView').append(im); Q('#rView').classList.add('bk-pdf'); let imU = '';
    async function draw() {
      if (dead) return; page = Math.min(Math.max(1, page), doc.numPages); const pg = await doc.getPage(page), vp = pg.getViewport({ scale: scale * (devicePixelRatio > 1 ? 1 : 1) }), dpr = Math.min(devicePixelRatio || 1, 3);
      cv.width = vp.width * dpr; cv.height = vp.height * dpr; task?.cancel?.(); task = pg.render({ canvasContext: cv.getContext('2d'), viewport: vp, transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : null }); try { await task.promise; } catch { return; } /* отсоединённый canvas → <img>: лишних canvas в DOM нет */ await new Promise((ok) => cv.toBlob((bl) => { if (imU) URL.revokeObjectURL(imU); imU = URL.createObjectURL(bl); im.src = imU; im.style.width = vp.width + 'px'; ok(); }, 'image/jpeg', .92));
      const tc = await pg.getTextContent(); text = tc.items.map((i) => i.str).join(' ');
      const pr = page / doc.numPages; Q('#rBar').style.width = Math.round(pr * 100) + '%'; Q('#rPos').textContent = `стр. ${page} из ${doc.numPages}`; save({ page, progress: pr });
    }
    await draw();
    return { prev: () => { page--; draw(); }, next: () => { page++; draw(); }, zoom: (v) => { scale = 1.3 * v / 100; draw(); }, search: async (q) => { const out = [], ql = q.toLowerCase(); for (let n = 1; n <= doc.numPages && out.length < 60; n++) { const t = (await (await doc.getPage(n)).getTextContent()).items.map((i) => i.str).join(' '), j = t.toLowerCase().indexOf(ql); if (j >= 0) out.push({ label: '…' + t.slice(Math.max(0, j - 30), j + 70) + '…', where: 'стр. ' + n, go: () => { page = n; draw(); } }); } return out; }, onToc: async () => { let ol = null; try { ol = await doc.getOutline(); } catch { /* */ } const box = Q('#rTocL'); let t = box.querySelector('.tc'); if (!t) { t = document.createElement('div'); t.className = 'tc'; box.prepend(t); } if (!ol?.length) { t.innerHTML = '<h3 style="font-size:13px;margin:0 0 6px">Оглавление</h3><p class="dim">в PDF нет встроенного оглавления</p>'; return; } const flat = []; (function w(a, d) { for (const o of a) { if (flat.length < 300) flat.push([o, d]); if (o.items?.length && d < 3) w(o.items, d + 1); } })(ol, 0); const rows = []; for (const [o, d] of flat) { let pn = 0; try { const dest = typeof o.dest === 'string' ? await doc.getDestination(o.dest) : o.dest; pn = dest ? (await doc.getPageIndex(dest[0])) + 1 : 0; } catch { /* */ } rows.push(`<div style="padding-left:${d * 14}px">${pn ? `<wa-button size="s" appearance="plain" data-pg="${pn}">${esc((o.title || '').trim())} <span class="dim mono">${pn}</span></wa-button>` : esc(o.title || '')}</div>`); } t.innerHTML = '<h3 style="font-size:13px;margin:0 0 6px">Оглавление</h3>' + rows.join(''); t.onclick = (e) => { const g = e.target.closest('[data-pg]'); if (g) { page = +g.dataset.pg; draw(); drOpen(false); } }; }, selection: () => getSelection().toString(), pageText: () => text, here: () => ({ page, label: 'стр. ' + page }), goto: (m) => { page = m.page || 1; draw(); }, cleanup: () => { dead = true; if (imU) URL.revokeObjectURL(imU); try { task?.cancel?.(); } catch { /* */ } lt.destroy().catch(() => {}); } };
  }
  await shelf();
  return () => { nm.disconnect(); ac.abort(); cleanups.forEach((f) => f()); urls.forEach(URL.revokeObjectURL); };
}
