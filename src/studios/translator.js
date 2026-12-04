/* NOX · Студия переводчика. PDF.js (текстовый слой) + Tesseract.js (OCR rus+eng, офлайн) → абзацы → перевод через НОКС по абзацу.
   Честно: без НОКС абзацы остаются «не переведены» (никакого машинного перевода «из воздуха»); язык оригинала определяется по письменности, не по смыслу. */
import { esc, dl, stateHtml, safeName, askBrain, fmtBytes, sdb, uid } from './common.js';

export const scriptOf = (t) => { const s = String(t).replace(/[^\p{L}]/gu, ''); if (!s) return 'unknown'; const cy = (s.match(/\p{Script=Cyrillic}/gu) || []).length / s.length, la = (s.match(/\p{Script=Latin}/gu) || []).length / s.length, cj = (s.match(/\p{Script=Han}|\p{Script=Hiragana}|\p{Script=Katakana}/gu) || []).length / s.length; return cj > .3 ? 'cjk' : cy > .5 ? 'cyrillic' : la > .5 ? 'latin' : 'mixed'; };
export const paragraphs = (t) => String(t).replace(/\r/g, '').split(/\n{2,}/).map((p) => p.replace(/\s*\n\s*/g, ' ').trim()).filter((p) => p.length > 1);
const LANGS = ['русский', 'английский', 'немецкий', 'французский', 'испанский', 'итальянский', 'китайский', 'турецкий'];
let pdfP; const getPdf = () => (pdfP ||= import('../../vendor/pdfjs/pdf.min.mjs').then((m) => { m.GlobalWorkerOptions.workerSrc = new URL('../../vendor/pdfjs/pdf.worker.min.mjs', import.meta.url).href; return m; }));
let tessW; const ocr = async (canvas) => { if (!window.Tesseract) await new Promise((ok, no) => { const s = document.createElement('script'); s.src = new URL('../../vendor/tesseract/tesseract.min.js', import.meta.url).href; s.onload = ok; s.onerror = () => no(new Error('tesseract не загрузился')); document.head.append(s); }); const base = new URL('../../vendor/tesseract/', import.meta.url).href; tessW ||= await window.Tesseract.createWorker(['rus', 'eng'], 1, { workerPath: base + 'worker.min.js', corePath: base + 'core', langPath: base + 'lang', gzip: true, workerBlobURL: false }); return (await tessW.recognize(canvas)).data.text; };

let api = null;
export const chatHooks = () => ({ context: () => api?.ctx() || '', onApply: (c) => api?.apply(c) });
export async function mount(el) {
  el.innerHTML = `<div class="st-h"><h2>Переводчик</h2>${stateHtml('LIVE', 'разбор PDF/OCR локально; сам перевод — через НОКС (иначе честно «не переведено»)', 'PDF.js 6.5 · Tesseract.js 7')}<span class="sp"></span><span class="st-msg" id="trM" role="status"></span></div>
  <div class="st-grid two"><section class="st-col"><div class="panel st-col"><h3 style="margin:0;font-size:16px">Источник</h3><div class="st-bar"><span class="file-pick"><input id="trFile" type="file" accept="application/pdf,image/png,image/jpeg,text/plain,.txt,.md" class="sr-only"><label class="st-btn pri" for="trFile" style="margin:0">PDF / скан / текст</label></span><span class="st-note" id="trInfo">файл не выбран</span></div>
   <div class="st-field"><label for="trPaste">…или вставьте текст</label><textarea id="trPaste" rows="3" maxlength="100000"></textarea></div><button class="st-btn" id="trUse" type="button">Разбить на абзацы</button></div>
   <div class="panel"><div class="st-bar" style="margin-bottom:6px"><h3 style="margin:0;font-size:16px;flex:1">Оригинал ⇄ перевод</h3><button class="st-btn" id="trExp" type="button" disabled>Скачать .md</button></div><div id="trList" aria-live="polite"><p class="st-note">Загрузите документ — абзацы появятся здесь рядом с переводом.</p></div></div></section>
   <aside class="st-col"><section class="panel st-col"><h3 style="margin:0;font-size:16px">Перевод</h3><div class="st-field"><label for="trTo">На язык</label><select id="trTo">${LANGS.map((l) => `<option>${l}</option>`).join('')}</select></div><div class="st-field"><label for="trSt">Стиль</label><select id="trSt"><option>нейтральный</option><option>деловой</option><option>юридически точный</option><option>разговорный</option></select></div>
    <div class="st-field"><label for="trGl">Глоссарий (строка: термин = перевод)</label><textarea id="trGl" rows="4" maxlength="4000" placeholder="иск = claim"></textarea></div><div class="st-bar"><button class="st-btn pri" id="trGo" type="button" disabled>Перевести всё</button><button class="st-btn" id="trStop" type="button" hidden>Остановить</button></div><progress class="st-prog" id="trP" max="100" value="0" hidden aria-label="Прогресс перевода"></progress><p class="st-note" id="trScript"></p></section></aside></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }), msg = (t) => ($('#trM').textContent = t);
  let P = [], T = [], run = null, fname = 'document';
  const gl = (await sdb.glossary.get('main'))?.text || ''; $('#trGl').value = gl; on($('#trGl'), 'change', () => sdb.glossary.put({ id: 'main', text: $('#trGl').value, ts: Date.now() }));
  const draw = () => { $('#trList').innerHTML = P.length ? P.map((p, i) => `<div class="st-par"><p lang="und">${esc(p)}</p><p class="tr" data-s="${T[i] ? 'ok' : 'none'}" data-i="${i}">${T[i] ? esc(T[i]) : 'не переведено'}</p></div>`).join('') : '<p class="st-note">Абзацев нет.</p>'; $('#trGo').disabled = !P.length; $('#trExp').disabled = !T.some(Boolean); $('#trScript').textContent = P.length ? `Письменность оригинала: ${{ cyrillic: 'кириллица', latin: 'латиница', cjk: 'CJK', mixed: 'смешанная', unknown: '—' }[scriptOf(P.join(' '))]} (по знакам, не по смыслу). Абзацев: ${P.length}.` : ''; };
  const setText = (t, info) => { P = paragraphs(t).slice(0, 400); T = []; $('#trInfo').textContent = info + (P.length === 400 ? ' · показаны первые 400 абзацев' : ''); draw(); msg(P.length ? 'готово к переводу' : 'текст не найден'); };
  on($('#trUse'), 'click', () => { fname = 'text'; setText($('#trPaste').value, 'вставленный текст'); });
  on($('#trFile'), 'change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; if (f.size > 60 * 1048576) return msg('больше 60 МБ — отклонено'); fname = safeName(f.name.replace(/\.[^.]+$/, ''), 'document'); const info = `${f.name} · ${fmtBytes(f.size)}`;
    try {
      if (/^text\/|\.(txt|md)$/i.test(f.type + f.name)) return setText(await f.text(), info);
      if (f.type.startsWith('image/')) { msg('OCR…'); const im = await createImageBitmap(f), c = document.createElement('canvas'); c.width = im.width; c.height = im.height; c.getContext('2d').drawImage(im, 0, 0); return setText(await ocr(c), info + ' · OCR'); }
      const pdf = await (await getPdf()).getDocument({ data: await f.arrayBuffer() }).promise; let all = '', ocrN = 0;
      for (let i = 1; i <= Math.min(pdf.numPages, 60); i++) { msg(`стр. ${i}/${pdf.numPages}…`); const pg = await pdf.getPage(i), tc = await pg.getTextContent(); let t = tc.items.map((x) => x.str + (x.hasEOL ? '\n' : '')).join('');
        if (t.replace(/\s/g, '').length < 20) { const vp = pg.getViewport({ scale: 2 }), c = document.createElement('canvas'); c.width = vp.width; c.height = vp.height; await pg.render({ canvasContext: c.getContext('2d'), viewport: vp }).promise; t = await ocr(c); ocrN++; }
        all += t.replace(/(?<![.!?:;»"”])\n(?=[a-zа-яё])/g, ' ') + '\n\n'; }
      setText(all, info + ` · ${pdf.numPages} стр.` + (ocrN ? ` · OCR: ${ocrN}` : '') + (pdf.numPages > 60 ? ' · взяты первые 60' : ''));
    } catch (er) { msg('FAIL: ' + (er.message || er)); } });
  on($('#trStop'), 'click', () => run?.abort());
  on($('#trGo'), 'click', async () => {
    run = new AbortController(); $('#trGo').disabled = true; $('#trStop').hidden = $('#trP').hidden = false; const to = $('#trTo').value, st = $('#trSt').value, g = $('#trGl').value.trim(); let fail = null;
    for (let i = 0; i < P.length && !run.signal.aborted; i++) { if (T[i]) continue; $('#trP').value = Math.round(i / P.length * 100);
      const r = await askBrain({ cid: 'tr-' + fname, signal: run.signal, prompt: `Переведи на ${to} язык, стиль: ${st}.${g ? ` Глоссарий (строго соблюдай):\n${g}\n` : ''} Верни только перевод абзаца, без пояснений, ничего не добавляй и не пропускай.\n\n${P[i]}` });
      if (!r.ok) { fail = r; break; } T[i] = r.text.trim(); const n = $('#trList').querySelector(`[data-i="${i}"]`); if (n) { n.textContent = T[i]; n.dataset.s = 'ok'; } }
    $('#trStop').hidden = $('#trP').hidden = true; $('#trGo').disabled = !P.length; draw(); run = null;
    msg(fail ? (fail.state === 'ABORT' ? 'остановлено' : `${fail.state}: ${fail.reason} — переведено ${T.filter(Boolean).length} из ${P.length}, остальное не тронуто`) : `переведено ${T.filter(Boolean).length} из ${P.length}`);
  });
  on($('#trExp'), 'click', () => dl(fname + '_bilingual.md', P.map((p, i) => `${p}\n\n> ${T[i] || '_не переведено_'}\n`).join('\n'), 'text/markdown'));
  api = { ctx: () => (P.length ? `Абзацев: ${P.length}; письменность: ${scriptOf(P.join(' '))}. Начало:\n${P.slice(0, 3).join('\n').slice(0, 1200)}` : ''), apply: (c) => { if (c.type !== 'term') return 'карточка остаётся заметкой'; const g = $('#trGl'); g.value = (g.value.trim() ? g.value.trim() + '\n' : '') + c.payload.text.trim(); g.dispatchEvent(new Event('change')); return 'термин добавлен в глоссарий'; } };
  draw();
  return () => { api = null; ac.abort(); run?.abort(); };
}
