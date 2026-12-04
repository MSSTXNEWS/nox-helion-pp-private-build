/* NOX · Студия юриста. MiniSearch 7.2 + docxtemplater 3.71 (+PizZip) + PDF.js. ГЛАВНОЕ ПРАВИЛО: студия НЕ выдумывает нормы и практику.
   Все цитаты — только из источников, которые загрузил сам пользователь, с указанием файла и номера абзаца. Нет совпадения → «не найдено».
   Это инструмент работы с текстами, не юридическая консультация. */
import { sdb, esc, dl, stateHtml, safeName, uid } from './common.js';
import { loadScript } from '../lib/db.js';

/* лёгкий русский «стемминг»: нижний регистр, ё→е, срез до 5 знаков (приставочный стемминг для поиска, не лингвистика) */
export const stem = (w) => { const t = String(w).toLowerCase().replace(/ё/g, 'е'); return t.length > 5 ? t.slice(0, 5) : t; };
export const splitParas = (text) => {
  const raw = String(text).replace(/\r/g, '').split(/\n{2,}|\n(?=\s*(?:статья|ст\.|глава|раздел|\d+[.)])\s)/i).map((p) => p.replace(/\s+/g, ' ').trim()).filter(Boolean), out = [];
  for (let i = 0; i < raw.length; i++) { let p = raw[i]; if (/^(?:статья|ст\.)\s*\d/i.test(p) && p.length < 120 && raw[i + 1] && !/^(?:статья|ст\.)\s*\d/i.test(raw[i + 1])) p += ' ' + raw[++i]; if (p.length > 20) out.push(p); }
  return out;
};
/** ссылка на статью в запросе: «ст. 222», «статья 222.1» → строгий поиск по номеру */
export const artRef = (q) => { const m = /(?:ст(?:атья|атьи|\.)?)\s*(\d+(?:\.\d+)?)/i.exec(q); return m ? m[1] : null; };
export const hl = (text, terms) => { let h = esc(text); for (const t of terms) { if (!t) continue; h = h.replace(new RegExp(`(${t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}[\\p{L}\\p{N}]*)`, 'giu'), '<mark>$1</mark>'); } return h; };

const TEMPLATE_XML = (paras) => `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>${paras.map((p) => `<w:p><w:pPr>${p.c ? '<w:jc w:val="center"/>' : ''}</w:pPr><w:r><w:rPr>${p.b ? '<w:b/>' : ''}<w:sz w:val="${p.s || 24}"/></w:rPr><w:t xml:space="preserve">${p.t}</w:t></w:r></w:p>`).join('')}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="850" w:bottom="1134" w:left="1701" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>`;
const TPL = {
  objection: { name: 'Возражения на иск (каркас)', f: [['court', 'Суд'], ['case', 'Номер дела'], ['plaintiff', 'Истец'], ['defendant', 'Ответчик'], ['claim', 'Суть требований истца', 1], ['position', 'Позиция ответчика (ваши слова)', 1], ['asks', 'Прошу суд', 1]],
    paras: [{ t: 'В {court}', c: 1 }, { t: 'Дело № {case}', c: 1 }, { t: 'Истец: {plaintiff}' }, { t: 'Ответчик: {defendant}' }, { t: 'ВОЗРАЖЕНИЯ НА ИСКОВОЕ ЗАЯВЛЕНИЕ', c: 1, b: 1, s: 28 }, { t: 'Требования истца: {claim}' }, { t: 'Позиция ответчика: {position}' }, { t: 'Источники, приведённые ответчиком (дословные выписки из загруженных материалов):', b: 1 }, { t: '{#quotes}[{n}] {src}, абз. {para}: «{text}»{/quotes}' }, { t: '{^quotes}Выписки не приложены.{/quotes}' }, { t: 'Прошу: {asks}' }, { t: 'Приложения: {#quotes}{src}; {/quotes}' }] },
  letter: { name: 'Претензия / письмо (каркас)', f: [['to', 'Кому'], ['from', 'От кого'], ['subject', 'Тема'], ['body', 'Изложение (ваши слова)', 1], ['asks', 'Требование', 1]],
    paras: [{ t: 'Кому: {to}' }, { t: 'От: {from}' }, { t: '{subject}', c: 1, b: 1, s: 28 }, { t: '{body}' }, { t: 'Основания (дословные выписки из загруженных материалов):', b: 1 }, { t: '{#quotes}[{n}] {src}, абз. {para}: «{text}»{/quotes}' }, { t: '{^quotes}Выписки не приложены.{/quotes}' }, { t: 'Требую: {asks}' }] }
};
const getPdf = (() => { let p; return () => (p ||= import('../../vendor/pdfjs/pdf.min.mjs').then((m) => { m.GlobalWorkerOptions.workerSrc = new URL('../../vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href; return m; })); })();
let MS; const getMS = async () => { if (!MS) { await loadScript('./vendor/minisearch/minisearch.umd.js'); MS = window.MiniSearch; } return MS; };

export async function mount(el) {
  await getMS();
  el.innerHTML = `<div class="st-h"><h2>Юрист</h2>${stateHtml('LIVE', 'поиск и сборка документов локально; нормы берутся ТОЛЬКО из ваших загруженных источников', 'MiniSearch 7.2 · docxtemplater 3.71')}<span class="sp"></span><span class="st-msg" id="lgM" role="status"></span></div>
  <p class="st-hold" style="margin:0 0 10px"><b>Не выдумывает нормы</b>Студия не знает законов и практики сама. Загрузите тексты (закон, договор, судебный акт, свои документы) — поиск и выписки идут только по ним, с указанием файла и абзаца. Нет совпадения — так и сказано: «не найдено». Это не юридическая консультация.</p>
  <div class="st-grid two"><section class="st-col" aria-label="Поиск по источникам"><div class="panel st-col"><h3 style="margin:0;font-size:16px">Источники</h3>
   <div class="st-drop" id="lgDrop"><span>.txt · .md · .pdf (текстовый слой) или вставьте текст</span><span class="file-pick"><input id="lgFile" type="file" multiple accept=".txt,.md,text/plain,text/markdown,application/pdf" class="sr-only"><label class="st-btn" for="lgFile" style="margin:0;color:var(--nox-text)">Загрузить файлы</label></span></div>
   <div class="st-field"><label for="lgPaste">Вставить текст как источник</label><textarea id="lgPaste" rows="3" maxlength="200000"></textarea></div><div class="st-bar"><label class="sr-only" for="lgPN">Название вставленного источника</label><input id="lgPN" type="text" placeholder="Название источника" maxlength="80"><button class="st-btn" id="lgPA" type="button">Добавить</button></div>
   <ul class="st-list" id="lgSrc" aria-label="Загруженные источники"></ul></div>
   <div class="panel st-col"><h3 style="margin:0;font-size:16px">Поиск</h3><form class="st-bar" id="lgF" role="search"><label class="sr-only" for="lgQ">Запрос</label><input id="lgQ" type="search" style="flex:1;min-width:200px" placeholder="например: ст. 222 или срок исковой давности"><button class="st-btn pri" type="submit">Найти</button></form><div id="lgRes" class="st-list" aria-live="polite"></div></div></section>
   <aside class="st-col"><section class="panel st-col"><h3 style="margin:0;font-size:16px">Документ (.docx)</h3><div class="st-field"><label for="lgT">Шаблон</label><select id="lgT">${Object.entries(TPL).map(([k, t]) => `<option value="${k}">${t.name}</option>`).join('')}</select></div><div id="lgFields" class="st-col"></div>
    <h4 style="margin:6px 0 0;font-size:14px">Выписки в документе</h4><ol class="st-list" id="lgQuotes" style="padding-inline-start:18px"><li class="st-note">Пока нет. Добавьте из результатов поиска.</li></ol><button class="st-btn pri" id="lgGen" type="button">Собрать .docx</button><p class="st-note">Текст полей и выписки — только ваши. Автогенерации норм нет.</p></section></aside></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }), msg = (t) => ($('#lgM').textContent = t);
  let srcs = await sdb.legal.toArray(), mini = null, quotes = []; const vals = {};
  const build = () => { mini = new window.MiniSearch({ fields: ['text'], storeFields: ['doc', 'para', 'text'], processTerm: (t) => stem(t), searchOptions: { prefix: true, fuzzy: 0.1, combineWith: 'AND', processTerm: (t) => stem(t) } }); const rows = []; for (const s of srcs) s.paras.forEach((t, i) => rows.push({ id: s.id + ':' + i, doc: s.name, para: i + 1, text: t })); mini.addAll(rows); };
  const listSrc = () => { $('#lgSrc').innerHTML = srcs.length ? srcs.map((s) => `<li class="st-bar"><span style="flex:1;min-width:0"><b>${esc(s.name)}</b> <span class="dim">· ${s.paras.length} абз.</span></span><button class="st-btn" data-rm="${s.id}" aria-label="Убрать источник ${esc(s.name)}" type="button">Убрать</button></li>`).join('') : '<li class="st-note">Источников нет — поиск вернёт «не найдено».</li>'; build(); };
  const addSrc = async (name, text) => { const paras = splitParas(text); if (!paras.length) return msg(`«${name}»: нет текста (скан? используйте студию «Переводчик» с OCR)`); const s = { id: uid(), name, paras, ts: Date.now() }; srcs.push(s); await sdb.legal.put(s); listSrc(); msg(`добавлено: ${name}, ${paras.length} абз.`); };
  const readFile = async (f) => { if (f.size > 30 * 1048576) return msg(f.name + ': больше 30 МБ'); if (/pdf$/i.test(f.type) || /\.pdf$/i.test(f.name)) { const pdf = await (await getPdf()).getDocument({ data: await f.arrayBuffer() }).promise; let t = ''; for (let i = 1; i <= pdf.numPages; i++) { const tc = await (await pdf.getPage(i)).getTextContent(); t += tc.items.map((x) => x.str + (x.hasEOL ? '\n' : '')).join('') + '\n\n'; } await addSrc(f.name, t); } else await addSrc(f.name, await f.text()); };
  on($('#lgFile'), 'change', async (e) => { const fs = [...e.target.files]; e.target.value = ''; for (const f of fs) { try { await readFile(f); } catch (er) { msg('FAIL ' + f.name + ': ' + er.message); } } });
  const drop = $('#lgDrop'); on(drop, 'dragover', (e) => { e.preventDefault(); drop.dataset.over = '1'; }); on(drop, 'dragleave', () => { drop.dataset.over = ''; }); on(drop, 'drop', async (e) => { e.preventDefault(); drop.dataset.over = ''; for (const f of e.dataTransfer.files) { try { await readFile(f); } catch (er) { msg('FAIL ' + f.name + ': ' + er.message); } } });
  on($('#lgPA'), 'click', () => { const t = $('#lgPaste').value; if (t.trim()) { addSrc($('#lgPN').value.trim() || 'Вставленный текст', t); $('#lgPaste').value = ''; } });
  on($('#lgSrc'), 'click', async (e) => { const b = e.target.closest('[data-rm]'); if (!b) return; srcs = srcs.filter((s) => s.id !== b.dataset.rm); await sdb.legal.delete(b.dataset.rm); listSrc(); });
  on($('#lgF'), 'submit', (e) => {
    e.preventDefault(); const q = $('#lgQ').value.trim(), out = $('#lgRes'); if (!q) return; let hits = [], terms = q.split(/\s+/).filter((w) => w.length > 2).map(stem);
    const ar = artRef(q); if (ar) { const re = new RegExp(`(?:^|\\s)(?:статья|ст\\.)\\s*${ar.replace('.', '\\.')}(?![\\d.]*\\d)`, 'i'); for (const s of srcs) s.paras.forEach((t, i) => { if (re.test(t)) hits.push({ doc: s.name, para: i + 1, text: t, score: 99 }); }); terms = [`ст`, ar]; }
    if (!hits.length) hits = mini.search(q).slice(0, 12).map((r) => ({ doc: r.doc, para: r.para, text: r.text, score: r.score }));
    if (!hits.length) { out.innerHTML = `<div class="st-hit"><b>Не найдено</b><p class="st-note" style="font-size:13px">В загруженных источниках (${srcs.length}) нет совпадений с «${esc(q)}». Студия не подставляет нормы и практику «от себя». Загрузите нужный текст или уточните запрос.</p></div>`; return; }
    out.innerHTML = hits.map((h, i) => `<article class="st-hit"><div class="src">${esc(h.doc)} · абз. ${h.para}</div><p style="margin:6px 0">${hl(h.text.slice(0, 900), terms)}${h.text.length > 900 ? '…' : ''}</p><button class="st-btn" data-q="${i}" type="button">В документ как выписку</button></article>`).join(''); out._hits = hits;
  });
  on($('#lgRes'), 'click', (e) => { const b = e.target.closest('[data-q]'); if (!b) return; const h = $('#lgRes')._hits[+b.dataset.q]; if (quotes.some((x) => x.src === h.doc && x.para === h.para)) return; quotes.push({ src: h.doc, para: h.para, text: h.text }); lq(); });
  const lq = () => { $('#lgQuotes').innerHTML = quotes.length ? quotes.map((q, i) => `<li><span class="src">${esc(q.src)} · абз. ${q.para}</span><br>${esc(q.text.slice(0, 140))}${q.text.length > 140 ? '…' : ''} <button class="st-btn" data-d="${i}" aria-label="Убрать выписку ${i + 1}" type="button">×</button></li>`).join('') : '<li class="st-note">Пока нет. Добавьте из результатов поиска.</li>'; };
  on($('#lgQuotes'), 'click', (e) => { const b = e.target.closest('[data-d]'); if (b) { quotes.splice(+b.dataset.d, 1); lq(); } });
  const fields = () => { const t = TPL[$('#lgT').value]; $('#lgFields').innerHTML = t.f.map(([k, l, m]) => `<div class="st-field"><label for="lf_${k}">${l}</label>${m ? `<textarea id="lf_${k}" data-k="${k}" rows="3" maxlength="4000"></textarea>` : `<input id="lf_${k}" data-k="${k}" type="text" maxlength="200">`}</div>`).join(''); el.querySelectorAll('#lgFields [data-k]').forEach((n) => (n.value = vals[n.dataset.k] || '')); };
  on($('#lgT'), 'change', fields); on($('#lgFields'), 'input', (e) => { if (e.target.dataset.k) vals[e.target.dataset.k] = e.target.value; });
  on($('#lgGen'), 'click', async () => { try {
    await loadScript('./vendor/docxtemplater/pizzip.min.js'); await loadScript('./vendor/docxtemplater/docxtemplater.min.js'); const t = TPL[$('#lgT').value], Z = new window.PizZip();
    Z.file('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>');
    Z.file('_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>');
    Z.file('word/document.xml', TEMPLATE_XML(t.paras)); const d = new window.docxtemplater(Z, { paragraphLoop: true, linebreaks: true, nullGetter: () => '' });
    d.render({ ...Object.fromEntries(t.f.map(([k]) => [k, vals[k] || ''])), quotes: quotes.map((q, i) => ({ n: i + 1, ...q })) });
    dl(safeName(t.name) + '.docx', d.getZip().generate({ type: 'blob', mimeType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' })); msg(`.docx собран · выписок: ${quotes.length}`);
  } catch (er) { msg('FAIL сборка: ' + (er.properties?.errors?.[0]?.message || er.message)); } });
  listSrc(); fields();
  return () => ac.abort();
}
