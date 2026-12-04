/* NOX mobile: студии Дизайн (Fabric.js), Перевод присяжный (PDF.js + Tesseract + jsdiff), Юр-студия (docxtemplater + MiniSearch). */
import { $, $$, esc, ic, uid, state, licBlock, sheet, closeSheet, toast, route, ACTS, header, tbl, share, download, pickFile } from './core.js';
import { ask, v7 } from './api.js';
import { lib } from './lib.js';
import { studioHead } from './studiokit.js';
import { STUDIOS, makeDocx, docxBlob, docXml, saveDocx } from './studios1.js';

const sh = studioHead;
const needLib = async (v, name) => { try { return await lib(name); } catch (e) { const b = $('#libstate', v); if (b) b.innerHTML = state('OFFLINE', 'движок «' + name + '» не загрузился: ' + e.message); throw e; } };

/* текст из файла: txt/md, PDF (PDF.js, Apache-2.0), изображение (Tesseract.js, Apache-2.0), docx (PizZip). Возвращает [{page, text}] */
export async function readFile(f, v, onStatus = () => {}) {
  const n = f.name.toLowerCase();
  if (/\.(txt|md|csv)$/.test(n) || f.type.startsWith('text/')) return [{ page: 1, text: await f.text() }];
  if (n.endsWith('.docx')) { const PZ = await needLib(v, 'pizzip'); const z = new PZ(await f.arrayBuffer()); const xml = z.file('word/document.xml')?.asText() || ''; return [{ page: 1, text: xml.replace(/<\/w:p>/g, '\n').replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>') }]; }
  const ocr = async (src) => { const T = await needLib(v, 'tesseract'); const r = await T.recognize(src, 'rus+eng'); return r.data.text; };
  if (f.type.startsWith('image/')) { onStatus('OCR (Tesseract)…'); return [{ page: 1, text: await ocr(f) }]; }
  if (n.endsWith('.pdf')) {
    const P = await needLib(v, 'pdfjs'); P.GlobalWorkerOptions.workerSrc = (await import('./lib.js')).LIBS.pdfjs.worker; const pdf = await P.getDocument({ data: await f.arrayBuffer() }).promise; const out = [];
    for (let i = 1; i <= Math.min(pdf.numPages, 40); i++) { onStatus(`PDF: страница ${i}/${pdf.numPages}`); const pg = await pdf.getPage(i); let t = (await pg.getTextContent()).items.map((x) => x.str).join(' ').trim();
      if (t.length < 20) { onStatus(`OCR страницы ${i}…`); const vp = pg.getViewport({ scale: 2 }); const c = document.createElement('canvas'); c.width = vp.width; c.height = vp.height; await pg.render({ canvasContext: c.getContext('2d'), viewport: vp }).promise; t = (await ocr(c)).trim(); }
      out.push({ page: i, text: t }); }
    return out;
  }
  throw new Error('формат не поддерживается: ' + f.name);
}

/* =================== ДИЗАЙН · Fabric.js (MIT) + шаблоны; PNG / PDF (jsPDF, MIT) / PPTX (PptxGenJS, MIT) =================== */
const TPL = {
  post: { n: 'Пост 1:1', w: 1080, h: 1080, bg: '#fff3e0', items: (f) => [['rect', { left: 60, top: 60, width: 960, height: 960, fill: '#ffffff', rx: 48, ry: 48 }], ['text', f.title || 'Заголовок поста', { left: 110, top: 380, width: 860, fontSize: 96, fontWeight: 700, fill: '#14161c' }, 'title'], ['text', f.sub || 'Подзаголовок', { left: 110, top: 760, width: 860, fontSize: 44, fill: '#4b5162' }, 'sub'], ['rect', { left: 110, top: 300, width: 120, height: 12, fill: '#c2570a', rx: 6, ry: 6 }]] },
  card: { n: 'Карточка 4:5', w: 1080, h: 1350, bg: '#14161c', items: (f) => [['text', f.title || 'Название', { left: 90, top: 180, width: 900, fontSize: 110, fontWeight: 700, fill: '#ffffff' }, 'title'], ['rect', { left: 90, top: 560, width: 300, height: 14, fill: '#ff9d3d' }], ['text', f.sub || 'Описание карточки в пару строк', { left: 90, top: 640, width: 900, fontSize: 52, fill: '#d8dbe3' }, 'sub']] },
  cv: { n: 'Резюме A4', w: 794, h: 1123, bg: '#ffffff', items: (f) => [['rect', { left: 0, top: 0, width: 794, height: 180, fill: '#fff3e0' }], ['text', f.title || 'Имя Фамилия', { left: 48, top: 50, width: 700, fontSize: 52, fontWeight: 700, fill: '#14161c' }, 'title'], ['text', f.sub || 'Должность · город · контакты', { left: 48, top: 125, width: 700, fontSize: 22, fill: '#4b5162' }, 'sub'], ['text', 'Опыт\n• Компания, должность, годы\n• Достижения, цифры\n\nОбразование\n• Вуз, специальность\n\nНавыки\n• Навык 1, навык 2', { left: 48, top: 230, width: 700, fontSize: 24, lineHeight: 1.5, fill: '#14161c' }]] }
};
STUDIOS.design = async (v) => {
  v.innerHTML = sh('Дизайн', 'Fabric.js · шаблоны', `<div class="stack"><div id="libstate"></div><div class="row" style="padding:0">${Object.entries(TPL).map(([k, t]) => `<button class="chip" data-k="${k}">${t.n}</button>`).join('')}</div>
  <label class="f">Заголовок<input class="in" id="dt" placeholder="Заголовок"></label><label class="f">Подзаголовок<input class="in" id="ds" placeholder="Подзаголовок"></label>
  <div class="row2"><button class="btn s" data-d="txt">${ic('pen')}Текст</button><button class="btn s" data-d="img">${ic('cam')}Фото</button><button class="btn s" data-d="del">${ic('trash')}Удалить</button><input type="color" id="dc" value="#fff3e0" aria-label="Цвет фона" style="width:56px;height:44px"></div></div>
  <div class="canvas-wrap" id="dw" style="overflow:hidden;touch-action:none"><canvas id="dc1"></canvas></div>
  <div class="stack" style="margin-top:12px"><div class="row2"><button class="btn p" data-d="png">PNG</button><button class="btn" data-d="pdf">PDF</button><button class="btn" data-d="pptx">PPTX</button></div>
  ${licBlock('Polotno / tldraw', 'Платная или source-available лицензия: не подключаем без решения владельца. Свободный холст схем остаётся на десктопе (Excalidraw).')}</div>`);
  let F; try { F = await needLib(v, 'fabric'); } catch { return; }
  let cv = null, tpl = 'post', scale = 1; const f = { title: '', sub: '' }; const named = {};
  const build = () => {
    const t = TPL[tpl]; cv?.dispose(); const w = Math.min($('#dw', v).clientWidth || 340, 560); scale = w / t.w;
    cv = new F.Canvas($('#dc1', v), { width: t.w * scale, height: t.h * scale, backgroundColor: t.bg, preserveObjectStacking: true }); cv.setZoom(scale); $('#dc', v).value = t.bg;
    t.items(f).forEach(([ty, o, extra, key]) => { if (ty === 'rect') cv.add(new F.Rect({ originX: 'left', originY: 'top', ...o })); else { const tx = new F.Textbox(o, { originX: 'left', originY: 'top', fontFamily: 'Inter, sans-serif', ...extra }); cv.add(tx); if (key) named[key] = tx; } });
    cv.requestRenderAll();
  };
  $('.stack', v).addEventListener('click', (e) => { const b = e.target.closest('[data-k]'); if (b) { tpl = b.dataset.k; build(); } });
  $('#dt', v).oninput = (e) => { f.title = e.target.value; if (named.title) { named.title.set('text', f.title || 'Заголовок'); cv.requestRenderAll(); } };
  $('#ds', v).oninput = (e) => { f.sub = e.target.value; if (named.sub) { named.sub.set('text', f.sub || 'Подзаголовок'); cv.requestRenderAll(); } };
  $('#dc', v).oninput = (e) => { cv.set('backgroundColor', e.target.value); cv.requestRenderAll(); };
  const png = () => cv.toDataURL({ format: 'png', multiplier: 1 / scale });
  v.addEventListener('click', async (e) => { const b = e.target.closest('[data-d]'); if (!b) return; const a = b.dataset.d;
    if (a === 'txt') { const tx = new F.Textbox('Новый текст', { left: 80, top: 80, width: 500, fontSize: 64, fontFamily: 'Inter, sans-serif', fill: '#14161c' }); cv.add(tx); cv.setActiveObject(tx); cv.requestRenderAll(); }
    else if (a === 'img') { const file = await pickFile('image/*'); if (!file) return; const u = URL.createObjectURL(file); const im = await F.FabricImage.fromURL(u); const k = Math.min(600 / im.width, 600 / im.height); im.set({ originX: 'left', originY: 'top', left: 100, top: 100, scaleX: k, scaleY: k }); cv.add(im); cv.setActiveObject(im); }
    else if (a === 'del') { cv.getActiveObjects().forEach((o) => cv.remove(o)); cv.discardActiveObject(); cv.requestRenderAll(); }
    else if (a === 'png') { const r = await fetch(png()); download('nox-design.png', await r.blob()); }
    else if (a === 'pdf') { try { const J = await needLib(v, 'jspdf'); const t = TPL[tpl]; const d = new J.jsPDF({ unit: 'px', format: [t.w, t.h], orientation: t.w > t.h ? 'l' : 'p' }); d.addImage(png(), 'PNG', 0, 0, t.w, t.h); d.save('nox-design.pdf'); } catch (er) { toast('PDF: ' + er.message); } }
    else if (a === 'pptx') { try { const P = await needLib(v, 'pptxgen'); const t = TPL[tpl]; const p = new P(); p.defineLayout({ name: 'NOX', width: t.w / 96, height: t.h / 96 }); p.layout = 'NOX'; p.addSlide().addImage({ data: png(), x: 0, y: 0, w: t.w / 96, h: t.h / 96 }); await p.writeFile({ fileName: 'nox-design.pptx' }); } catch (er) { toast('PPTX: ' + er.message); } }
  });
  build();
  return () => cv?.dispose();
};

/* =================== ПЕРЕВОД ПРИСЯЖНЫЙ · 3 слоя =================== */
route('translate', { async render(v) {
  v.innerHTML = sh('Присяжный перевод', 'PDF.js · Tesseract · jsdiff', `<div class="stack"><div id="libstate"></div><div class="seg" id="tdir" style="margin:0"><button class="on" data-d="ru-en">Русский → English</button><button data-d="en-ru">English → Русский</button></div>
  <div class="drop" id="tdrop" role="button" tabindex="0">${ic('clip')}<span>Файл (PDF, фото, DOCX, TXT) или вставьте текст ниже</span></div><textarea class="in" id="ttx" placeholder="Текст оригинала" aria-label="Оригинал"></textarea><button class="btn p" id="tgo">${ic('swap')}Перевести (3 слоя)</button><div id="tst"></div></div>
  <div class="seg" id="tlay" style="margin:0 20px"><button class="on" data-l="0">Оригинал</button><button data-l="1">Дословно</button><button data-l="2">Присяжный</button></div>
  <div class="stack" style="margin-top:12px"><div class="card" style="padding:16px;display:grid;gap:8px" id="tbox"><span class="bdg" id="tbd">СЛОЙ 1 · ОРИГИНАЛ</span><div id="tout" class="diffv" aria-live="polite">Оригинал появится здесь.</div></div>
  <div class="card" style="padding:16px;display:grid;gap:8px" id="tdis" hidden><b>Спорные места</b><div id="tdl"></div></div>
  <div class="row2"><button class="btn" id="tcmp">Сравнить слои</button><button class="btn" id="tdoc">${ic('doc')}DOCX</button><button class="btn" id="ttmx">TMX</button></div>
  <p class="note" style="padding:0">Это черновик ИИ. Заверение выполняет нотариус или присяжный переводчик.</p><button class="btn dis" disabled aria-disabled="true">Отправить на заверение (выполняет человек)</button><div id="tsrv"></div>
  ${licBlock('NLLB / LibreTranslate / Bergamot-локальный MT', 'NLLB (CC-BY-NC) и LibreTranslate (AGPL): решение владельца. Локальный слой 2 на Bergamot/Opus-MT ещё не подключён: сейчас слой 2 строит NOX через /api/turn.')}</div>`);
  let dir = 'ru-en', layers = ['', '', ''], cur = 0, disp = [], src = '';
  const paint = () => { const L = ['СЛОЙ 1 · ОРИГИНАЛ', 'СЛОЙ 2 · ДОСЛОВНО', 'СЛОЙ 3 · ПРИСЯЖНЫЙ ТЕКСТ']; $('#tbd', v).textContent = L[cur] + (cur === 2 && disp.length ? ` · ${disp.length} СПОРНЫХ` : ''); $('#tout', v).textContent = layers[cur] || (cur ? 'Слой ещё не построен.' : 'Оригинал появится здесь.'); $$('#tlay button', v).forEach((b, i) => b.classList.toggle('on', i === cur)); $('#tdis', v).hidden = !(cur === 2 && disp.length); $('#tdl', v).innerHTML = disp.map((d) => `<p style="font-size:14px;line-height:20px">${esc(d)}</p>`).join(''); };
  $('#tdir', v).onclick = (e) => { const b = e.target.closest('[data-d]'); if (!b) return; dir = b.dataset.d; $$('#tdir button', v).forEach((x) => x.classList.toggle('on', x === b)); };
  $('#tlay', v).onclick = (e) => { const b = e.target.closest('[data-l]'); if (b) { cur = +b.dataset.l; paint(); } };
  const pick = async () => { const f = await pickFile('.pdf,.txt,.md,.docx,image/*'); if (!f) return; try { const pgs = await readFile(f, v, (s) => { $('#tst', v).innerHTML = state('NA', s, 'ЧТЕНИЕ'); }); $('#ttx', v).value = pgs.map((p) => p.text).join('\n\n'); $('#tst', v).innerHTML = state('LIVE', `${f.name}: ${pgs.length} стр.`); } catch (e) { $('#tst', v).innerHTML = state('FAIL', e.message); } };
  $('#tdrop', v).onclick = pick; $('#tdrop', v).onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') pick(); };
  const glossary = async () => (await (await tbl('tm')).toArray()).map((g) => `${g.src} = ${g.dst}`).join('; ');
  $('#tgo', v).onclick = async () => {
    src = $('#ttx', v).value.trim(); if (!src) return toast('Нет текста'); layers = [src, '', '']; disp = []; cur = 0; paint(); const st = $('#tst', v); const [a, b] = dir === 'ru-en' ? ['русского', 'английский'] : ['английского', 'русский'];
    const srv = await v7('/v7/translate', { text: src, dir }); $('#tsrv', v).innerHTML = srv.ok ? state('LIVE', 'сервер /v7/translate подключён') : state('HOLD', '/v7/translate не подключён: перевод строит NOX через /api/turn (' + srv.reason + ')');
    try {
      st.innerHTML = state('NA', 'слой 2: дословный…', 'ПЕРЕВОД'); layers[1] = await ask(`Переведи с ${a} на ${b} ДОСЛОВНО, сохраняя структуру, порядок и пунктуацию. Ничего не добавляй и не объясняй. Верни только перевод.\n\n${src}`);
      st.innerHTML = state('NA', 'слой 3: присяжный текст…', 'ПЕРЕВОД'); const g = await glossary();
      const raw = await ask(`Ты готовишь черновик присяжного (заверяемого) перевода с ${a} на ${b}. Используй официальные формулировки документов, сохрани структуру, имена, даты, номера и печати как [печать], [подпись]. ${g ? 'Глоссарий (обязателен): ' + g + '. ' : ''}Верни: сначала сам перевод, затем строку «СПОРНОЕ:» и список спорных терминов в формате «термин → выбранный вариант | альтернатива». Если спорного нет, напиши «СПОРНОЕ: нет».\n\n${src}`);
      const i = raw.indexOf('СПОРНОЕ:'); layers[2] = (i >= 0 ? raw.slice(0, i) : raw).trim(); const d = i >= 0 ? raw.slice(i + 8).trim() : ''; disp = /^нет\b/i.test(d) || !d ? [] : d.split('\n').map((x) => x.replace(/^[-•*\d.\s]+/, '').trim()).filter(Boolean);
      st.innerHTML = state('LIVE', 'готово: черновик ИИ'); cur = 2; paint();
    } catch (e) { st.innerHTML = state('OFFLINE', 'нет ответа от NOX: ' + e.message); paint(); }
  };
  $('#tcmp', v).onclick = async () => { if (!layers[1] || !layers[2]) return toast('Сначала постройте слои'); try { const D = await needLib(v, 'diff'); const parts = D.diffWords(layers[1], layers[2]); $('#tout', v).innerHTML = parts.map((p) => p.added ? `<ins>${esc(p.value)}</ins>` : p.removed ? `<del>${esc(p.value)}</del>` : esc(p.value)).join(''); $('#tbd', v).textContent = 'СРАВНЕНИЕ: слой 2 → слой 3'; } catch (e) { toast('Сравнение: ' + e.message); } };
  $('#tdoc', v).onclick = async () => { if (!layers[2]) return toast('Нет присяжного слоя'); try { await saveDocx('nox-translation-draft.docx', [{ t: 'ЧЕРНОВИК ИИ. Не заверено. Требует проверки и заверения нотариусом или присяжным переводчиком.', b: 1 }, ...layers[2].split(/\n+/).map((t) => ({ t })), ...(disp.length ? [{ t: 'Спорные места:', b: 1 }, ...disp.map((t) => ({ t }))] : [])]); } catch (e) { toast('DOCX: ' + e.message); } };
  $('#ttmx', v).onclick = () => { if (!layers[2]) return toast('Нет перевода'); const [s, t] = dir.split('-'); const tu = src.split(/\n+/).map((x, i) => [x, layers[2].split(/\n+/)[i] || '']).filter((p) => p[0]); const xml = `<?xml version="1.0" encoding="UTF-8"?><tmx version="1.4"><header creationtool="NOX" creationtoolversion="mobile" segtype="paragraph" adminlang="ru" srclang="${s}" datatype="plaintext"/><body>${tu.map(([a, b]) => `<tu><tuv xml:lang="${s}"><seg>${esc(a)}</seg></tuv><tuv xml:lang="${t}"><seg>${esc(b)}</seg></tuv></tu>`).join('')}</body></tmx>`; download('nox-memory.tmx', new Blob([xml], { type: 'application/xml' })); };
  paint();
} });

/* =================== ЮР-СТУДИЯ · docxtemplater (MIT) + MiniSearch (MIT); нормы не выдумываются =================== */
const LEGAL = {
  zayav: { n: 'Заявление', t: ['{doc_title}', 'В {recipient}', 'От: {name}, адрес: {address}', '', 'Прошу: {request}', '', 'Основание: {basis}', 'Приложения: {attachments}', '', '{date}    ______ / {name}'] },
  pret: { n: 'Претензия', t: ['ПРЕТЕНЗИЯ', 'Кому: {recipient}', 'От: {name}, {address}', '', 'Обстоятельства: {basis}', 'Требование: {request}', 'Срок исполнения: {deadline}', 'Приложения: {attachments}', '', '{date}    ______ / {name}'] },
  vozr: { n: 'Возражение на иск', t: ['В {recipient}', 'Дело: {case_no}', 'Ответчик: {name}, {address}', '', 'ВОЗРАЖЕНИЕ НА ИСКОВОЕ ЗАЯВЛЕНИЕ', '', 'Позиция ответчика: {basis}', 'Прошу: {request}', 'Приложения: {attachments}', '', '{date}    ______ / {name}'] },
  dov: { n: 'Доверенность', t: ['ДОВЕРЕННОСТЬ', '{name}, адрес: {address}, доверяет {name2} представлять свои интересы: {request}', 'Срок: {deadline}', '', '{date}    ______ / {name}'] }
};
const LABELS = { doc_title: 'Название документа', recipient: 'Кому (орган/организация)', name: 'Ваше ФИО', name2: 'Представитель (ФИО)', address: 'Адрес', request: 'Просьба / требование', basis: 'Основание / обстоятельства', attachments: 'Приложения', deadline: 'Срок', case_no: 'Номер дела', date: 'Дата' };
const NORM = '[норма: укажите и проверьте ссылку вручную]';
STUDIOS.legal = async (v) => {
  v.innerHTML = sh('Юр-студия', 'docxtemplater · поиск с цитатами', `<div class="stack"><div id="libstate"></div><div class="card" style="padding:12px 16px"><span class="bdg">ТРЕБУЕТ ПРОВЕРКИ ЮРИСТОМ</span><p style="font-size:13px;line-height:18px;margin-top:6px" class="mut">NOX не даёт юридических консультаций и не выдумывает нормы: ссылка на закон есть только если найдена в ваших документах, иначе «не найдено».</p></div>
  <div class="seg" id="ltab" style="margin:0"><button class="on" data-t="draft">Черновик</button><button data-t="ask">Вопрос по документам</button></div></div><div id="lbody"></div>`);
  let tab = 'draft', kind = 'zayav'; const vals = {}; const chunks = [];
  const body = $('#lbody', v);
  const drawDraft = () => { const fields = [...new Set(LEGAL[kind].t.join(' ').match(/\{(\w+)\}/g).map((s) => s.slice(1, -1)))]; body.innerHTML = `<div class="stack"><div class="row" style="padding:0">${Object.entries(LEGAL).map(([k, t]) => `<button class="chip ${k === kind ? 'on' : ''}" data-k="${k}">${t.n}</button>`).join('')}</div>${fields.map((f) => `<label class="f">${LABELS[f] || f}<${['request', 'basis'].includes(f) ? 'textarea' : 'input'} class="in" data-f="${f}" ${f === 'date' ? `value="${vals[f] ?? new Date().toLocaleDateString('ru-RU')}"` : ''}>${vals[f] && f !== 'date' ? esc(vals[f]) : ''}${['request', 'basis'].includes(f) ? '</textarea>' : ''}</label>`).join('')}<label class="f">Нормы права (вставьте сами после проверки)<textarea class="in" data-f="norms" placeholder="${NORM}">${esc(vals.norms || '')}</textarea></label><button class="btn p" id="lgen">${ic('doc')}Скачать черновик DOCX</button></div>`; $$('[data-f]', body).forEach((e) => { if (e.value === '' && vals[e.dataset.f]) e.value = vals[e.dataset.f]; }); };
  const drawAsk = () => { body.innerHTML = `<div class="stack"><div class="drop" id="ldrop" role="button" tabindex="0">${ic('clip')}<span>Загрузить документы (PDF, DOCX, TXT, фото)</span></div><div id="lfiles" class="mut" style="font-size:13px">Загружено фрагментов: ${chunks.length}</div><input class="in" id="lq" placeholder="Вопрос по загруженным документам" aria-label="Вопрос"><button class="btn p" id="lsearch">${ic('search')}Найти с цитатами</button><div id="lres"></div><div id="lsrv"></div></div>`; };
  const draw = () => (tab === 'draft' ? drawDraft() : drawAsk()); draw();
  $('#ltab', v).onclick = (e) => { const b = e.target.closest('[data-t]'); if (!b) return; tab = b.dataset.t; $$('#ltab button', v).forEach((x) => x.classList.toggle('on', x === b)); draw(); };
  body.addEventListener('input', (e) => { if (e.target.dataset.f) vals[e.target.dataset.f] = e.target.value; });
  body.addEventListener('click', async (e) => {
    const k = e.target.closest('[data-k]'); if (k) { kind = k.dataset.k; return drawDraft(); }
    if (e.target.closest('#lgen')) {
      try { const [PZ, DT] = await Promise.all([needLib(v, 'pizzip'), needLib(v, 'docxtemplater')]);
        const tplParas = [{ t: 'ЧЕРНОВИК · требует проверки юристом' }, ...LEGAL[kind].t.map((t) => ({ t })), { t: '{norms_block}' }];
        const z = await makeDocx(tplParas); const doc = new DT(new PZ(await z.generate({ type: 'arraybuffer' })), { delimiters: { start: '{', end: '}' }, paragraphLoop: true, nullGetter: () => '[заполнить]' });
        const data = { ...Object.fromEntries(Object.keys(LABELS).map((k2) => [k2, vals[k2] || (k2 === 'date' ? new Date().toLocaleDateString('ru-RU') : '[заполнить]')])), doc_title: vals.doc_title || LEGAL[kind].n.toUpperCase(), norms_block: vals.norms ? 'Нормы права (указаны пользователем, не проверены): ' + vals.norms : 'Нормы права: ' + NORM };
        doc.render(data); download(`nox-${kind}-draft.docx`, doc.getZip().generate({ type: 'blob', mimeType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' })); toast('Черновик готов: проверьте у юриста');
      } catch (er) { toast('Черновик: ' + (er.message || er)); }
    }
    if (e.target.closest('#ldrop')) { const fs = await pickFile('.pdf,.txt,.md,.docx,image/*', true); if (!fs?.length) return; const st = $('#lfiles', v); for (const f of fs) { try { const pgs = await readFile(f, v, (s) => { st.textContent = s; }); pgs.forEach((p) => { for (let i = 0; i < p.text.length; i += 600) { const t = p.text.slice(Math.max(0, i - 80), i + 600).replace(/\s+/g, ' ').trim(); if (t.length > 30) chunks.push({ id: chunks.length, file: f.name, page: p.page, text: t }); } }); } catch (er) { st.textContent = 'Ошибка: ' + er.message; } } st.textContent = 'Загружено фрагментов: ' + chunks.length; }
    if (e.target.closest('#lsearch')) {
      const q = $('#lq', v).value.trim(); const out = $('#lres', v); if (!q) return; if (!chunks.length) { out.innerHTML = state('NA', 'Нет документов: загрузите файлы. Без источника ответа не будет.'); return; }
      const M = await needLib(v, 'minisearch'); const ms = new M({ fields: ['text'], storeFields: ['file', 'page', 'text'], searchOptions: { prefix: true, fuzzy: 0.2 } }); ms.addAll(chunks); const hits = ms.search(q).slice(0, 4);
      if (!hits.length) { out.innerHTML = state('NA', 'Не найдено в загруженных документах', 'НЕ НАЙДЕНО'); return; }
      out.innerHTML = `<div class="row2" style="margin:8px 0"><span class="bdg">ТРЕБУЕТ ПРОВЕРКИ ЮРИСТОМ</span></div>` + hits.map((h) => `<div class="cite" style="margin-bottom:8px">«${esc(h.text)}»<small>${esc(h.file)} · стр. ${h.page}</small></div>`).join('') + `<button class="btn" id="lans">Сформулировать ответ по цитатам</button><div id="lanst"></div>`;
      $('#lans', v).onclick = async () => { const a = $('#lanst', v); a.innerHTML = state('NA', 'формулирую только по цитатам…', 'ОТВЕТ'); try { const t = await ask(`Ответь на вопрос ТОЛЬКО на основании цитат ниже. Если в цитатах нет ответа, ответь ровно «Не найдено в документах». Не ссылайся ни на какие нормы, которых нет в цитатах. После каждого утверждения укажи [файл, стр.].\n\nВопрос: ${q}\n\nЦитаты:\n${hits.map((h) => `[${h.file}, стр. ${h.page}] ${h.text}`).join('\n')}`); a.innerHTML = `<div class="card" style="padding:12px 16px;margin-top:8px"><span class="bdg">ЧЕРНОВИК ИИ · проверьте у юриста</span><p style="margin-top:6px;white-space:pre-wrap">${esc(t)}</p></div>`; } catch (er) { a.innerHTML = state('OFFLINE', 'нет ответа от NOX: ' + er.message); } };
      const srv = await v7('/v7/legal/ask', { q }); $('#lsrv', v).innerHTML = srv.ok ? '' : state('HOLD', 'серверный индекс /v7/legal (Docling + bge-m3 + LanceDB) не подключён: поиск идёт по файлам на этом устройстве');
    }
  });
};
