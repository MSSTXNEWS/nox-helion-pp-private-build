/* NOX · Заметки (T12): Tiptap 3 (vendor/tiptap, MIT) как редактор быстрого захвата + локальное хранилище nox.notes ({t,ts} совместимо с presence/Входящим; h — HTML, pin, id).
   Функции: Ctrl+Enter — сохранить, правка существующей, закрепление, #теги-фильтры, поиск, экспорт .md (Turndown) и импорт .md/.txt, удаление с UNDO. Сервер не нужен; ничего не отправляется.
   Слияние (решение владельца): «Входящее» открывается вкладкой этой же страницы. Записи входящего лежат в IndexedDB nox-p1b.inbox и не переносятся — здесь они только разбираются (в заметку / в задачу / удалить с UNDO).
   Миграция: текст старого EasyMDE-редактора (localStorage smde_nox-notes) один раз добавляется заметкой; сам ключ не удаляется. */
import { Editor, StarterKit, Placeholder, TaskList, TaskItem } from '../../vendor/tiptap/tiptap.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import { loadScript, esc, uid } from '../lib/db.js';
import { pdb1, rid, fmtT } from '../p1b/db.js';
import { toTasks } from '../mem/tasks.js';
import { useC1, dl } from './c1.js';
const LS = { g(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const tagsOf = (t) => [...new Set((String(t).match(/(^|\s)#([\p{L}\p{N}_-]{2,30})/gu) || []).map((x) => x.trim().slice(1).toLowerCase()))];
const toH = (n) => n.h || '<p>' + esc(n.t).replace(/\n/g, '<br>') + '</p>';
const KIND = { text: 'текст', link: 'ссылка', file: 'файл', voice: 'голос' };
/* одноразовая миграция текста старого редактора (EasyMDE, autosave uniqueId nox-notes): ключ не трогаем */
function migrateOld() {
  const K = 'nox.notes.migrated.smde';
  try {
    if (localStorage.getItem(K)) return;
    const raw = localStorage.getItem('smde_nox-notes');
    if (raw && raw.trim()) { const a = LS.g('nox.notes', []); a.unshift({ id: uid(), t: raw.trim(), ts: Date.now(), from: 'smde_nox-notes' }); LS.s('nox.notes', a); }
    localStorage.setItem(K, '1');
  } catch { /* нет хранилища */ }
}
export function mount(b, sig, tb, title, opts = {}) {
  useC1();
  migrateOld();
  let edit = null, q = '', tag = '', ed = null, tab = opts.tab === 'inbox' ? 'inbox' : 'notes', inbox = [];
  const get = () => LS.g('nox.notes', []), put = (a) => LS.s('nox.notes', a);
  b.innerHTML = tb.header(title, 'T12 · локально (nox.notes + входящее)') + `<div class="page-body mt-0"><div class="container-xl"><div class="c1-root">
    <div class="c1-bar" role="tablist" aria-label="Заметки и входящее" style="margin-bottom:12px"><button type="button" class="c1-btn" role="tab" data-tab="notes" id="ntTabN">Заметки</button><button type="button" class="c1-btn" role="tab" data-tab="inbox" id="ntTabI">Входящее</button></div>
    <div id="ntPaneN">
    <section class="c1-sec"><p class="c1-dim" style="margin:0 0 8px">Быстрые заметки: хранятся только в этом браузере и на сервер не отправляются. Теги — словами с #. Ctrl+Enter — сохранить.</p>
      <div id="ntEd" class="c1-in" style="padding:8px 14px;min-height:96px;display:block" aria-label="Текст заметки"></div>
      <div class="c1-bar" style="margin-top:10px"><button type="button" class="c1-btn" data-v="brand" id="ntSave">Сохранить</button><button type="button" class="c1-btn" id="ntCancel" hidden>Отмена правки</button><span class="grow"></span><button type="button" class="c1-btn" id="ntTask" title="Список задач">☑ Задачи</button><button type="button" class="c1-btn" id="ntB" title="Жирный" aria-label="Жирный"><b>Ж</b></button></div></section>
    <div class="c1-bar"><input id="ntQ" class="c1-in grow" type="search" placeholder="Поиск по заметкам" aria-label="Поиск по заметкам"><span id="ntTags" class="c1-bar" role="group" aria-label="Теги"></span><span class="c1-file"><span class="c1-btn" aria-hidden="true">Импорт .md/.txt</span><input id="ntImp" type="file" accept=".md,.txt,text/markdown,text/plain" multiple aria-label="Импорт заметок из .md или .txt"></span><button type="button" class="c1-btn" id="ntExp">Экспорт .md</button></div>
    <ul class="c1-list" id="ntL"></ul></div>
    <div id="ntPaneI" hidden>
    <section class="c1-sec"><label class="c1-dim" for="inT" style="display:block;margin:0 0 6px">Быстрый захват — текст или ссылка (Enter — сохранить во входящее)</label>
      <div class="c1-bar"><input id="inT" class="c1-in grow" autocomplete="off" placeholder="мысль, ссылка, дело…"><button type="button" class="c1-btn" data-v="brand" id="inAdd">Сохранить</button></div></section>
    <ul class="c1-list" id="inL"></ul></div>
    <p id="ntM" class="c1-dim" role="status" aria-live="polite"></p></div></div></div>`;
  const $ = (s) => b.querySelector(s), msg = (t) => { $('#ntM').textContent = t; };
  ed = new Editor({ element: $('#ntEd'), extensions: [StarterKit, Placeholder.configure({ placeholder: 'Мысль, дело, ссылка… #тег' }), TaskList, TaskItem.configure({ nested: true })], content: '', editorProps: { attributes: { class: 'c1-tt', 'aria-label': 'Текст заметки', role: 'textbox' } } });
  const save = () => { const t = ed.getText({ blockSeparator: '\n' }).trim(); if (!t) return msg('пусто: напишите текст заметки'); const a = get(), h = ed.getHTML();
    if (edit) { const n = a.find((x) => x.id === edit); if (n) { n.t = t; n.h = h; n.ed = Date.now(); } } else a.unshift({ id: uid(), t, h, ts: Date.now() });
    put(a); ed.commands.clearContent(); edit = null; $('#ntCancel').hidden = true; $('#ntSave').textContent = 'Сохранить'; draw(); msg('сохранено'); };
  const draw = () => { const all = get(), ts = {}; all.forEach((n) => tagsOf(n.t).forEach((g) => { ts[g] = (ts[g] || 0) + 1; })); if (tag && !ts[tag]) tag = '';
    $('#ntTags').innerHTML = Object.keys(ts).sort().slice(0, 12).map((g) => `<button type="button" class="c1-chip" data-tag="${esc(g)}" aria-pressed="${g === tag}">#${esc(g)} · ${ts[g]}</button>`).join('');
    const rows = all.map((n, i) => ({ n, i })).filter(({ n }) => (!q || n.t.toLowerCase().includes(q)) && (!tag || tagsOf(n.t).includes(tag))).sort((x, y) => (y.n.pin ? 1 : 0) - (x.n.pin ? 1 : 0) || y.n.ts - x.n.ts);
    $('#ntL').innerHTML = rows.map(({ n, i }) => `<li class="c1-item" data-pin="${!!n.pin}" data-i="${i}"><div class="c1-pre">${DOMPurify.sanitize(toH(n))}</div><div class="c1-bar" style="margin-top:6px"><small class="c1-dim">${new Date(n.ts).toLocaleString('ru-RU')}${n.ed ? ' · изм.' : ''}</small><span class="grow"></span><button type="button" class="c1-btn" data-act="pin" aria-pressed="${!!n.pin}">${n.pin ? 'Открепить' : 'Закрепить'}</button><button type="button" class="c1-btn" data-act="edit">Править</button><button type="button" class="c1-btn" data-act="md">.md</button><button type="button" class="c1-btn" data-act="del">Удалить</button></div></li>`).join('') || `<li class="c1-dim">${all.length ? 'ничего не найдено' : 'заметок нет — напишите первую выше'}</li>`; };
  /* входящее: записи из IndexedDB nox-p1b.inbox; разбор не переносит их, а помечает state/dest (как во «Входящем») */
  const drawI = async () => {
    inbox = (await pdb1.inbox.orderBy('ts').reverse().toArray()).filter((x) => x.state === 'new');
    $('#inL').innerHTML = inbox.map((i) => `<li class="c1-item" data-id="${esc(i.id)}"><div class="c1-bar"><span class="c1-chip">${KIND[i.kind] || 'текст'}</span><small class="c1-dim">${esc(fmtT(i.ts))}</small></div><div class="c1-pre" style="margin-top:6px">${esc(i.text || i.name || '(пусто)')}</div><div class="c1-bar" style="margin-top:6px"><button type="button" class="c1-btn" data-to="note">В заметку</button><button type="button" class="c1-btn" data-to="task">В задачу</button><button type="button" class="c1-btn" data-to="del">Удалить</button></div></li>`).join('') || `<li class="c1-dim">входящее пусто — всё разобрано или ещё ничего не сохранено</li>`;
    $('#inT').closest('section')?.setAttribute('data-n', String(inbox.length));
    $('#ntTabI').textContent = `Входящее · ${inbox.length}`;
  };
  const setTab = (t) => { tab = t; $('#ntPaneN').hidden = t !== 'notes'; $('#ntPaneI').hidden = t !== 'inbox'; ['notes', 'inbox'].forEach((k) => { const bt = $(`#ntTab${k === 'notes' ? 'N' : 'I'}`); bt.setAttribute('aria-selected', String(k === t)); bt.dataset.v = k === t ? 'brand' : ''; bt.setAttribute('aria-pressed', String(k === t)); }); if (t === 'inbox') drawI(); else draw(); };
  const toMd = async (list) => { await loadScript('./vendor/turndown/turndown.browser.umd.js'); const td = new window.TurndownService({ headingStyle: 'atx', bulletListMarker: '-' }); return list.map((n) => `<!-- ${new Date(n.ts).toISOString()} -->\n` + td.turndown(DOMPurify.sanitize(toH(n)))).join('\n\n---\n\n') + '\n'; };
  const on = (n, e, f) => n.addEventListener(e, f, { signal: sig });
  on($('#ntSave'), 'click', save); on($('#ntEd'), 'keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); save(); } });
  on($('#ntTask'), 'click', () => ed.chain().focus().toggleTaskList().run()); on($('#ntB'), 'click', () => ed.chain().focus().toggleBold().run());
  on($('#ntCancel'), 'click', () => { edit = null; ed.commands.clearContent(); $('#ntCancel').hidden = true; $('#ntSave').textContent = 'Сохранить'; });
  on($('#ntQ'), 'input', (e) => { q = e.target.value.trim().toLowerCase(); draw(); });
  on($('#ntTags'), 'click', (e) => { const t = e.target.closest('[data-tag]'); if (t) { tag = tag === t.dataset.tag ? '' : t.dataset.tag; draw(); } });
  on($('#ntL'), 'click', async (e) => { const bt = e.target.closest('[data-act]'); if (!bt) return; const i = +bt.closest('[data-i]').dataset.i, a = get(), n = a[i]; if (!n) return;
    if (bt.dataset.act === 'pin') { n.pin = !n.pin; put(a); draw(); }
    else if (bt.dataset.act === 'edit') { n.id ||= uid(); put(a); edit = n.id; ed.commands.setContent(toH(n)); ed.commands.focus('end'); $('#ntCancel').hidden = false; $('#ntSave').textContent = 'Сохранить правку'; msg('режим правки'); window.scrollTo?.({ top: 0 }); }
    else if (bt.dataset.act === 'md') dl('nox-note.md', await toMd([n]), 'text/markdown');
    else if (bt.dataset.act === 'del') { const [x] = a.splice(i, 1); put(a); draw(); import('../kits/toast.js').then((m) => m.toastUndo('Заметка удалена', () => { const c = get(); c.splice(Math.min(i, c.length), 0, x); put(c); draw(); })); } });
  on($('#ntExp'), 'click', async () => { const a = get(); if (!a.length) return msg('экспортировать нечего'); dl('nox-notes.md', await toMd(a), 'text/markdown'); msg(`выгружено заметок: ${a.length}`); });
  on($('#ntImp'), 'change', async (e) => { const fs = [...e.target.files]; e.target.value = ''; let n = 0; const a = get(); for (const f of fs) { if (f.size > 2e6) { msg(`«${f.name}» больше 2 МБ — пропущено`); continue; } const t = (await f.text()).trim(); if (t) { a.unshift({ id: uid(), t, ts: Date.now() }); n++; } } put(a); draw(); msg(n ? `импортировано заметок: ${n}` : 'нечего импортировать'); });
  /* вкладка «Входящее» */
  on($('#ntTabN'), 'click', () => setTab('notes')); on($('#ntTabI'), 'click', () => setTab('inbox'));
  const capture = async () => { const t = $('#inT'), text = t.value.trim(); if (!text) return msg('пусто: напишите мысль или ссылку'); const kind = /^https?:\/\/\S+$/i.test(text) ? 'link' : 'text'; await pdb1.inbox.put({ id: rid(), ts: Date.now(), kind, text, name: '', size: 0, blob: null, state: 'new', sha: '' }); t.value = ''; msg('сохранено во входящее'); drawI(); };
  on($('#inAdd'), 'click', capture); on($('#inT'), 'keydown', (e) => { if (e.key === 'Enter') capture(); });
  on($('#inL'), 'click', async (e) => { const bt = e.target.closest('[data-to]'); if (!bt) return; const row = bt.closest('[data-id]'), i = await pdb1.inbox.get(row.dataset.id); if (!i) return; const txt = i.text || i.name || '';
    if (bt.dataset.to === 'note') { const a = get(); a.unshift({ id: uid(), t: txt, ts: Date.now() }); put(a); await pdb1.inbox.update(i.id, { state: 'done', dest: 'заметка' }); msg('перенесено в заметки'); drawI(); }
    else if (bt.dataset.to === 'task') { const r = await toTasks('- ' + txt.split('\n')[0], 'входящее'); await pdb1.inbox.update(i.id, { state: 'done', dest: 'задача' }); msg(r.added ? 'задача создана на доске' : 'такая задача уже есть'); drawI(); }
    else if (bt.dataset.to === 'del') { await pdb1.inbox.delete(i.id); drawI(); import('../kits/toast.js').then((m) => m.toastUndo('Удалено из входящего', async () => { await pdb1.inbox.put(i); drawI(); })); } });
  setTab(tab);
  sig.addEventListener('abort', () => ed?.destroy());
}
