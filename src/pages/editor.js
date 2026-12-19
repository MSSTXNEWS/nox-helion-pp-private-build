/* NOX · Редактор (T08): Tiptap 3 (MIT, vendor/tiptap — StarterKit, TaskList, Highlight, Placeholder) + Dexie (документы в IndexedDB) + Turndown (экспорт Markdown).
   V1: список документов, автосохранение, панель форматирования без select (кнопки aria-pressed), счётчик слов, экспорт .md/.html, удаление через <nox-consent> с UNDO.
   V2: колонка «НОКС-правки»: выделенный текст + действие → /api/turn → предложение (принять/отклонить), без сервера — честный OFFLINE. Ничего не меняется в тексте без «Принять». */
import { Editor, StarterKit, Placeholder, TaskList, TaskItem, Highlight } from '../../vendor/tiptap/tiptap.js';
import { marked } from '../../vendor/marked.esm.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import { db, esc, loadScript } from '../lib/db.js';
import { streamTurn } from '../api.js';
import { icon } from '../icons.js';
import { NoxConsent } from '../components/nox-consent.js';
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'd' + Date.now().toString(36));
const ACT = [['fix', 'Исправить', 'Исправь ошибки и опечатки, ничего не меняя по смыслу. Верни только текст.'], ['short', 'Сократить', 'Сократи вдвое, сохранив смысл. Верни только текст.'], ['clear', 'Яснее', 'Перепиши яснее и проще. Верни только текст.'], ['cont', 'Продолжить', 'Продолжи текст в том же стиле, 1–2 абзаца. Верни только продолжение.']];

export async function mount(el) {
  el.innerHTML = `<div class="page ed"><div class="page-h"><h1>Редактор</h1><nox-state status="LIVE" reason="документы хранятся только в этом браузере (IndexedDB)" source="Dexie" compact></nox-state><span id="edSave" class="dim mono" role="status"></span></div>
  <div class="ed-grid"><aside class="panel ed-list"><div class="ed-lh"><b>Документы</b><wa-button id="edNew" size="s" variant="brand"><span slot="start">${icon('plus', 14)}</span>Новый</wa-button></div><div id="edDocs" role="list"></div></aside>
  <section class="ed-main"><div class="panel ed-bar" id="edBar" role="toolbar" aria-label="Форматирование"></div><input id="edTitle" class="ed-title" placeholder="Название документа" aria-label="Название"><div id="edHost" class="panel ed-host"></div><div class="ed-foot dim mono"><span id="edCount"></span><span class="nx-il-flex-1"></span><wa-button id="edMd" size="s" appearance="outlined"><span slot="start">${icon('download', 14)}</span>.md</wa-button><wa-button id="edHtml" size="s" appearance="outlined"><span slot="start">${icon('download', 14)}</span>.html</wa-button><wa-button id="edDel" size="s" appearance="plain"><span slot="start">${icon('x', 14)}</span>Удалить</wa-button></div></section>
  <aside class="panel ed-ai"><b>НОКС-правки</b><p class="dim nx-il-font-size-12px nx-il-margin-4px-0-8px">Выделите фрагмент и выберите действие. Результат — предложение: текст меняется только после «Принять».</p><div class="seg" id="edAct">${ACT.map((a) => `<wa-button size="s" appearance="outlined" data-a="${a[0]}">${a[1]}</wa-button>`).join('')}</div><div id="edSug" class="ed-sug"></div></aside></div></div>`;
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  let cur = null, timer = 0, editor, ai = null;
  const TB = [['bold', 'B', 'Жирный', (c) => c.toggleBold()], ['italic', 'I', 'Курсив', (c) => c.toggleItalic()], ['strike', 'S', 'Зачёркнутый', (c) => c.toggleStrike()], ['highlight', '▮', 'Выделение', (c) => c.toggleHighlight()], ['h1', 'H1', 'Заголовок 1', (c) => c.toggleHeading({ level: 1 })], ['h2', 'H2', 'Заголовок 2', (c) => c.toggleHeading({ level: 2 })], ['h3', 'H3', 'Заголовок 3', (c) => c.toggleHeading({ level: 3 })], ['bulletList', '•', 'Список', (c) => c.toggleBulletList()], ['orderedList', '1.', 'Нумерованный', (c) => c.toggleOrderedList()], ['taskList', '☑', 'Задачи', (c) => c.toggleTaskList()], ['blockquote', '❝', 'Цитата', (c) => c.toggleBlockquote()], ['codeBlock', '</>', 'Код', (c) => c.toggleCodeBlock()], ['undo', '↶', 'Отменить', (c) => c.undo()], ['redo', '↷', 'Повторить', (c) => c.redo()]];
  $('#edBar').innerHTML = TB.map((t) => `<wa-button size="s" appearance="plain" data-t="${t[0]}" title="${t[2]}" aria-label="${t[2]}" aria-pressed="false"><b>${t[1]}</b></wa-button>`).join('');
  const stat = (t) => { $('#edSave').textContent = t; };
  async function list(sel) { const L = await db.docs.orderBy('updatedAt').reverse().toArray(); $('#edDocs').innerHTML = L.length ? L.map((d) => `<button class="ed-doc" role="listitem" data-id="${d.id}" aria-current="${d.id === (sel ?? cur?.id)}"><b>${esc(d.title || 'Без названия')}</b><span class="dim mono">${new Date(d.updatedAt).toLocaleString('ru', { dateStyle: 'short', timeStyle: 'short' })}</span></button>`).join('') : '<p class="dim">Документов нет</p>'; return L; }
  async function open(id) { const d = await db.docs.get(id); if (!d) return; cur = d; $('#edTitle').value = d.title || ''; editor.commands.setContent(d.html || '', false); stat('открыт'); list(id); count(); }
  const count = () => { const t = editor.getText().trim(); $('#edCount').textContent = `${t ? t.split(/\s+/).length : 0} слов · ${t.length} знаков`; };
  const save = () => { clearTimeout(timer); stat('сохраняю…'); timer = setTimeout(async () => { if (!cur) return; cur.html = editor.getHTML(); cur.title = $('#edTitle').value; cur.updatedAt = Date.now(); await db.docs.put(cur); stat('сохранено ' + new Date().toLocaleTimeString('ru')); list(); }, 600); };
  editor = new Editor({ element: $('#edHost'), extensions: [StarterKit, Placeholder.configure({ placeholder: 'Пишите здесь…' }), TaskList, TaskItem.configure({ nested: true }), Highlight], content: '', editorProps: { attributes: { class: 'ed-prose', 'aria-label': 'Текст документа', role: 'textbox', 'aria-multiline': 'true' } },
    onUpdate: () => { save(); count(); document.dispatchEvent(new CustomEvent('nox:typing')); }, onSelectionUpdate: tbState, onTransaction: tbState });
  function tbState() { $('#edBar').querySelectorAll('[data-t]').forEach((b) => { const k = b.dataset.t, on = k.startsWith('h') && /^h\d$/.test(k) ? editor.isActive('heading', { level: +k[1] }) : editor.isActive(k); b.setAttribute('aria-pressed', on); b.setAttribute('appearance', on ? 'filled' : 'plain'); }); }
  on($('#edBar'), 'click', (e) => { const b = e.target.closest('[data-t]'); if (!b) return; TB.find((t) => t[0] === b.dataset.t)[3](editor.chain().focus()).run(); });
  on($('#edTitle'), 'input', save);
  on($('#edNew'), 'click', async () => { const d = { id: uid(), title: '', html: '', updatedAt: Date.now() }; await db.docs.put(d); await open(d.id); $('#edTitle').focus(); });
  on($('#edDocs'), 'click', (e) => { const b = e.target.closest('[data-id]'); if (b) open(b.dataset.id); });
  const dl = (name, text, type) => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
  const fname = () => ((cur?.title || 'документ').replace(/[^\p{L}\p{N}_-]+/gu, '_') || 'doc');
  on($('#edHtml'), 'click', () => dl(fname() + '.html', `<!doctype html><meta charset="utf-8"><title>${esc(cur?.title)}</title>${editor.getHTML()}`, 'text/html'));
  on($('#edMd'), 'click', async () => { await loadScript('./vendor/turndown/turndown.browser.umd.js'); const td = new window.TurndownService({ headingStyle: 'atx', bulletListMarker: '-', codeBlockStyle: 'fenced' }); dl(fname() + '.md', td.turndown(editor.getHTML()), 'text/markdown'); });
  on($('#edDel'), 'click', async () => { if (!cur) return; const d = { ...cur }; const r = await NoxConsent.ask({ category: 'delete', title: 'Удалить документ', preview: `«${d.title || 'Без названия'}» будет удалён из этого браузера.`, execute: async () => { await db.docs.delete(d.id); return { id: d.id }; }, undo: async () => { await db.docs.put(d); } }); if (r?.executed) { cur = null; const L = await list(); L[0] ? open(L[0].id) : newDoc(); } else if (r?.confirmed) list(); });
  async function newDoc() { const d = { id: uid(), title: 'Первый документ', html: '<h2>Первый документ</h2><p>Начните писать. Всё сохраняется автоматически.</p>', updatedAt: Date.now() }; await db.docs.put(d); await open(d.id); }
  /* ---- НОКС-правки (V2) ---- */
  on($('#edAct'), 'click', async (e) => {
    const b = e.target.closest('[data-a]'); if (!b || ai) return; const a = ACT.find((x) => x[0] === b.dataset.a), { from, to } = editor.state.selection; const sel = editor.state.doc.textBetween(from, to, '\n');
    const src = a[0] === 'cont' ? editor.getText().slice(-2000) : sel; if (!src.trim()) { $('#edSug').innerHTML = '<p class="hold-note">Сначала выделите фрагмент' + (a[0] === 'cont' ? '' : ' текста') + '.</p>'; return; }
    const card = document.createElement('div'); card.className = 'ed-card'; card.innerHTML = `<div class="dim mono">${a[1]}</div><div class="ed-out"><span class="dim">…</span></div>`; $('#edSug').prepend(card); const out = card.querySelector('.ed-out'); let acc = ''; ai = new AbortController();
    try { await streamTurn({ cid: 'ed-' + (cur?.id || 'x'), message: `${a[2]}\n\n${src}`, mode: 'auto', signal: ai.signal, onDelta: (t) => { acc += t; out.textContent = acc; } });
      card.insertAdjacentHTML('beforeend', `<div class="seg"><wa-button size="s" variant="brand" data-ok>Принять</wa-button><wa-button size="s" appearance="outlined" data-no>Отклонить</wa-button></div>`);
      card.querySelector('[data-ok]').onclick = () => { const html = DOMPurify.sanitize(marked.parse(acc)); a[0] === 'cont' ? editor.chain().focus('end').insertContent(html).run() : editor.chain().focus().insertContentAt({ from, to }, html).run(); card.remove(); };
      card.querySelector('[data-no]').onclick = () => card.remove();
    } catch (er) { out.innerHTML = `<nox-state status="${[404, 405, 501, 503].includes(er.http) ? 'HOLD' : 'OFFLINE'}" reason="${esc(er.message)}" source="/api/turn" compact></nox-state> НОКС недоступен: ${esc(er.message)}. Текст не изменён.`; }
    ai = null;
  });
  const L = await list(); L[0] ? await open(L[0].id) : await newDoc();
  return () => { ac.abort(); clearTimeout(timer); ai?.abort(); if (cur) { cur.html = editor.getHTML(); cur.title = $('#edTitle').value; cur.updatedAt = Date.now(); db.docs.put(cur); } editor.destroy(); };
}
