/* NOX · Студия писателя. Структура: БРИФ (жанр/тон/аудитория/объём) · ПОЛОТНО (Tiptap) · СТРУКТУРА + МЕТРИКИ + НОКС-предложения.
   Метрики считаются по тексту (слова, предложения, длинные предложения) — это арифметика, не оценка «качества». ИИ — только предложения «принять/отклонить». */
import { Editor, StarterKit, Placeholder, TaskList, TaskItem, Highlight } from '../../vendor/tiptap/tiptap.js';
import { marked } from '../../vendor/marked.esm.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import { db, esc, uid, loadScript } from '../lib/db.js';
import { askBrain, dl, safeName, suggestionCard, stateHtml } from './common.js';

const KINDS = ['Статья', 'Письмо', 'Пост', 'Эссе', 'Описание продукта', 'Сценарий ролика'];
const TONES = ['Нейтральный', 'Деловой', 'Дружелюбный', 'Экспертный', 'Образный'];
export const textStats = (t) => {
  const words = (t.match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) || []).length;
  const sents = t.split(/(?<=[.!?…])\s+|\n+/).map((s) => s.trim()).filter((s) => /[\p{L}\p{N}]/u.test(s));
  const lens = sents.map((s) => (s.match(/[\p{L}\p{N}][\p{L}\p{N}'’-]*/gu) || []).length);
  const long = lens.filter((n) => n > 25).length;
  return { words, chars: t.length, sents: sents.length, avg: lens.length ? +(lens.reduce((a, b) => a + b, 0) / lens.length).toFixed(1) : 0, long, mins: Math.max(words ? 1 : 0, Math.round(words / 180)) };
};

let api = null;
export const chatHooks = () => ({ context: () => api?.ctx() || '', onApply: (c) => api?.insert(c.payload.text) });
export async function mount(el) {
  el.innerHTML = `<div class="st-h"><h2>Писатель</h2>${stateHtml('LIVE', 'документы только в этом браузере (IndexedDB); ИИ-предложения требуют НОКС', 'Tiptap 3')}<span class="sp"></span><span class="st-msg" id="wrSave" role="status"></span></div>
  <div class="st-grid">
   <section class="st-col panel" aria-labelledby="wrB"><h3 id="wrB" style="margin:0;font-size:16px">Бриф</h3>
    <div class="st-field"><label for="wrDoc">Документ</label><select id="wrDoc"></select></div>
    <div class="st-bar"><button class="st-btn pri" id="wrNew" type="button">Новый</button></div>
    <div class="st-field"><label for="wrKind">Жанр</label><select id="wrKind">${KINDS.map((k) => `<option>${k}</option>`).join('')}</select></div>
    <div class="st-field"><label for="wrTone">Тон</label><select id="wrTone">${TONES.map((k) => `<option>${k}</option>`).join('')}</select></div>
    <div class="st-field"><label for="wrAud">Аудитория</label><input id="wrAud" type="text" maxlength="120" placeholder="кому пишем"></div>
    <div class="st-field"><label for="wrGoal">Цель, слов</label><input id="wrGoal" type="number" min="0" max="50000" step="50" value="600"></div>
    <p class="st-note">Бриф уходит в НОКС вместе с запросом; без НОКС он просто хранится с документом.</p></section>
   <section class="st-col" aria-label="Полотно"><input id="wrTitle" type="text" maxlength="160" placeholder="Заголовок" aria-label="Заголовок документа" style="font-size:20px;font-weight:700">
    <div class="st-bar" id="wrBar" role="toolbar" aria-label="Форматирование"></div><div class="st-host" id="wrHost"></div>
    <div class="st-bar"><button class="st-btn" id="wrMd" type="button">Скачать .md</button><button class="st-btn" id="wrHtml" type="button">Скачать .html</button><button class="st-btn" id="wrPrint" type="button">PDF (печать)</button></div></section>
   <aside class="st-col"><section class="panel" aria-labelledby="wrS"><h3 id="wrS" style="margin:0 0 6px;font-size:16px">Структура</h3><ul class="st-outline" id="wrOut"><li class="st-note">Заголовков пока нет</li></ul></section>
    <section class="panel" aria-labelledby="wrM"><h3 id="wrM" style="margin:0 0 6px;font-size:16px">Метрики</h3><progress class="st-prog" id="wrProg" max="100" value="0" aria-label="Прогресс к цели по словам"></progress><dl class="st-meter" id="wrMet"></dl></section>
    <section class="panel" aria-labelledby="wrA"><h3 id="wrA" style="margin:0 0 6px;font-size:16px">НОКС</h3><div class="st-bar" id="wrAct"><button class="st-btn" data-a="plan" type="button">План по брифу</button><button class="st-btn" data-a="cont" type="button">Продолжить</button><button class="st-btn" data-a="fix" type="button">Исправить выделенное</button><button class="st-btn" data-a="short" type="button">Сократить выделенное</button></div><div id="wrSug" class="st-list" style="margin-top:8px"></div></section></aside></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  let cur = null, timer = 0, ai = null, editor;
  const TB = [['bold', 'B', 'Жирный', (c) => c.toggleBold()], ['italic', 'I', 'Курсив', (c) => c.toggleItalic()], ['h2', 'H2', 'Заголовок 2', (c) => c.toggleHeading({ level: 2 })], ['h3', 'H3', 'Заголовок 3', (c) => c.toggleHeading({ level: 3 })], ['bulletList', '•', 'Маркированный список', (c) => c.toggleBulletList()], ['orderedList', '1.', 'Нумерованный список', (c) => c.toggleOrderedList()], ['blockquote', '“', 'Цитата', (c) => c.toggleBlockquote()], ['highlight', '▮', 'Выделение', (c) => c.toggleHighlight()]];
  $('#wrBar').innerHTML = TB.map((t) => `<button class="st-btn" type="button" data-t="${t[0]}" title="${t[2]}" aria-label="${t[2]}" aria-pressed="false"><b>${t[1]}</b></button>`).join('');
  const stat = (t) => { $('#wrSave').textContent = t; };
  const docs = async (sel) => { const L = (await db.docs.orderBy('updatedAt').reverse().toArray()).filter((d) => String(d.id).startsWith('w-')); $('#wrDoc').innerHTML = L.map((d) => `<option value="${d.id}">${esc(d.title || 'Без названия')}</option>`).join(''); if (sel) $('#wrDoc').value = sel; return L; };
  const brief = () => ({ kind: $('#wrKind').value, tone: $('#wrTone').value, aud: $('#wrAud').value.trim(), goal: +$('#wrGoal').value || 0 });
  const metrics = () => {
    const s = textStats(editor.getText({ blockSeparator: '\n' })), g = brief().goal; $('#wrProg').value = g ? Math.min(100, Math.round(s.words / g * 100)) : 0;
    $('#wrMet').innerHTML = `<dt>Слов</dt><dd>${s.words}${g ? ' / ' + g : ''}</dd><dt>Знаков</dt><dd>${s.chars}</dd><dt>Предложений</dt><dd>${s.sents}</dd><dt>Средняя длина, слов</dt><dd>${s.avg}</dd><dt>Длинных (&gt;25 слов)</dt><dd>${s.long}</dd><dt>Чтение</dt><dd>≈ ${s.mins} мин</dd>`;
  };
  const outline = () => {
    const items = []; editor.state.doc.descendants((n, pos) => { if (n.type.name === 'heading') items.push({ l: n.attrs.level, t: n.textContent, pos }); });
    $('#wrOut').innerHTML = items.length ? items.map((h, i) => `<li data-l="${Math.min(3, h.l)}"><button type="button" data-pos="${h.pos}">${esc(h.t || '(пусто)')}</button></li>`).join('') : '<li class="st-note">Заголовков пока нет (H2/H3 в панели)</li>';
  };
  const tb = () => $('#wrBar').querySelectorAll('[data-t]').forEach((b) => { const k = b.dataset.t, a = /^h\d$/.test(k) ? editor.isActive('heading', { level: +k[1] }) : editor.isActive(k); b.setAttribute('aria-pressed', String(a)); });
  const save = () => { clearTimeout(timer); stat('сохраняю…'); timer = setTimeout(async () => { if (!cur) return; Object.assign(cur, { html: editor.getHTML(), title: $('#wrTitle').value, brief: brief(), updatedAt: Date.now() }); await db.docs.put(cur); stat('сохранено ' + new Date().toLocaleTimeString('ru')); }, 500); };
  editor = new Editor({ element: $('#wrHost'), extensions: [StarterKit, Placeholder.configure({ placeholder: 'Пишите здесь. Заголовки H2/H3 образуют структуру справа.' }), TaskList, TaskItem.configure({ nested: true }), Highlight], content: '', editorProps: { attributes: { class: 'ed-prose', role: 'textbox', 'aria-multiline': 'true', 'aria-label': 'Текст документа' } },
    onUpdate: () => { save(); metrics(); outline(); }, onSelectionUpdate: tb, onTransaction: tb });
  const open = async (id) => { const d = await db.docs.get(id); if (!d) return; cur = d; $('#wrTitle').value = d.title || ''; const b = d.brief || {}; $('#wrKind').value = b.kind || KINDS[0]; $('#wrTone').value = b.tone || TONES[0]; $('#wrAud').value = b.aud || ''; $('#wrGoal').value = b.goal ?? 600; editor.commands.setContent(d.html || '', false); metrics(); outline(); stat('открыт'); await docs(id); };
  const create = async () => { const d = { id: 'w-' + uid(), title: '', html: '', brief: { kind: KINDS[0], tone: TONES[0], aud: '', goal: 600 }, updatedAt: Date.now() }; await db.docs.put(d); await open(d.id); $('#wrTitle').focus(); };
  on($('#wrBar'), 'click', (e) => { const b = e.target.closest('[data-t]'); if (b) TB.find((t) => t[0] === b.dataset.t)[3](editor.chain().focus()).run(); });
  on($('#wrOut'), 'click', (e) => { const b = e.target.closest('[data-pos]'); if (!b) return; editor.chain().focus().setTextSelection(+b.dataset.pos + 1).scrollIntoView().run(); });
  on($('#wrNew'), 'click', create); on($('#wrDoc'), 'change', (e) => open(e.target.value));
  for (const id of ['#wrTitle', '#wrKind', '#wrTone', '#wrAud', '#wrGoal']) on($(id), 'input', () => { save(); metrics(); });
  const fname = () => safeName($('#wrTitle').value, 'документ');
  on($('#wrHtml'), 'click', () => dl(fname() + '.html', `<!doctype html><meta charset="utf-8"><title>${esc($('#wrTitle').value)}</title><h1>${esc($('#wrTitle').value)}</h1>${editor.getHTML()}`, 'text/html'));
  on($('#wrMd'), 'click', async () => { await loadScript('./vendor/turndown/turndown.browser.umd.js'); const td = new window.TurndownService({ headingStyle: 'atx', bulletListMarker: '-', codeBlockStyle: 'fenced' }); dl(fname() + '.md', `# ${$('#wrTitle').value}\n\n` + td.turndown(editor.getHTML()), 'text/markdown'); });
  on($('#wrPrint'), 'click', () => { const w = document.createElement('div'); w.id = 'noxPrint'; w.innerHTML = `<h1>${esc($('#wrTitle').value)}</h1>${editor.getHTML()}`; const st = document.createElement('style'); st.textContent = '@media screen{#noxPrint{display:none}}@media print{body>*:not(#noxPrint){display:none!important}#noxPrint{display:block;color:#111;font:12pt/1.5 Georgia,serif}}'; document.body.append(w, st); const done = () => { w.remove(); st.remove(); removeEventListener('afterprint', done); }; addEventListener('afterprint', done); setTimeout(() => print(), 50); });
  on($('#wrAct'), 'click', async (e) => {
    const b = e.target.closest('[data-a]'); if (!b || ai) return; const a = b.dataset.a, { from, to } = editor.state.selection, sel = editor.state.doc.textBetween(from, to, '\n'), br = brief();
    const ctx = `Жанр: ${br.kind}. Тон: ${br.tone}. Аудитория: ${br.aud || 'не указана'}. Тема/заголовок: ${$('#wrTitle').value || 'не указан'}.`;
    const P = { plan: `${ctx}\nСоставь план текста: список заголовков H2/H3 с одной строкой сути под каждым. Только план.`, cont: `${ctx}\nПродолжи текст в том же тоне, 1–3 абзаца, без повторов. Текст:\n${editor.getText().slice(-2500)}`, fix: `Исправь ошибки и опечатки, не меняя смысл. Верни только текст:\n${sel}`, short: `Сократи вдвое, сохранив смысл. Верни только текст:\n${sel}` }[a];
    if ((a === 'fix' || a === 'short') && !sel.trim()) { $('#wrSug').insertAdjacentHTML('afterbegin', '<p class="st-note">Сначала выделите фрагмент текста.</p>'); return; }
    if (a === 'cont' && !editor.getText().trim()) { $('#wrSug').insertAdjacentHTML('afterbegin', '<p class="st-note">Нечего продолжать: документ пуст.</p>'); return; }
    const { card, out, act } = suggestionCard($('#wrSug'), b.textContent); ai = new AbortController(); b.disabled = true;
    const r = await askBrain({ cid: 'wr-' + (cur?.id || 'x'), prompt: P, signal: ai.signal, onDelta: (t) => { out.textContent = t; } }); ai = null; b.disabled = false;
    if (!r.ok) { out.innerHTML = stateHtml(r.state, r.reason, '/api/turn') + `<p class="st-note">НОКС недоступен: текст не изменён, ничего не придумано.</p>`; act.innerHTML = '<button class="st-btn" type="button">Закрыть</button>'; act.firstChild.onclick = () => card.remove(); return; }
    act.innerHTML = '<button class="st-btn pri" data-ok type="button">Принять</button><button class="st-btn" data-no type="button">Отклонить</button>';
    act.querySelector('[data-ok]').onclick = () => { const html = DOMPurify.sanitize(marked.parse(r.text)); if (a === 'fix' || a === 'short') editor.chain().focus().insertContentAt({ from, to }, html).run(); else editor.chain().focus('end').insertContent(html).run(); card.remove(); };
    act.querySelector('[data-no]').onclick = () => card.remove();
  });
  api = { ctx: () => `Жанр: ${brief().kind}; тон: ${brief().tone}; аудитория: ${brief().aud || '—'}; заголовок: ${$('#wrTitle').value || '—'}.\nНачало текста:\n${editor.getText().slice(0, 1500)}`, insert: (t) => { editor.chain().focus('end').insertContent(DOMPurify.sanitize(marked.parse(t))).run(); return 'вставлено в конец документа'; } };
  const L = await docs(); L[0] ? await open(L[0].id) : await create();
  return () => { api = null; ac.abort(); clearTimeout(timer); ai?.abort(); if (cur) { cur.html = editor.getHTML(); cur.title = $('#wrTitle').value; cur.brief = brief(); cur.updatedAt = Date.now(); db.docs.put(cur); } editor.destroy(); };
}
