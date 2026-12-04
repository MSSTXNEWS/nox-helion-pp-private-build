/* NOX · правая панель «Заметки» в РЕЗОНАНСЕ. Сворачиваемая колонка справа от чата: быстро записать мысль рядом с диалогом.
   Хранилище и серверная синхронизация — lib/notes-store.js (общие с разделом «Заметки»; сервер: /api/notes). Весь пользовательский текст вставляется через textContent.
   Доступность: region с aria-label, кнопка-переключатель с aria-expanded, Ctrl+Enter — сохранить, Esc в поле — вернуть фокус в ввод чата, список — role=list. */
import { add, update, remove, restore, list, onChange, sync, syncState } from './notes-store.js';
import { icon } from '../icons.js';

const el = (tag, cls, attrs = {}) => { const e = document.createElement(tag); if (cls) e.className = cls; for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); return e; };
const when = (ts) => { const d = new Date(ts), t = new Date(); return d.toDateString() === t.toDateString() ? d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }) : d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' }); };
const SYNC_RU = { LOCAL: 'только этот браузер', LIVE: 'синхронизировано с сервером', HOLD: 'сервер: заметок нет (эндпоинт не подключён)', OFFLINE: 'сервер недоступен', FAIL: 'ошибка синхронизации' };

/** chat — <nox-chat> (нужны chat.cid, chat.quote(text), chat.notify(text)). Возвращает {el, focus, destroy}. */
export function createNotesPanel(chat, { onToggle } = {}) {
  const sec = el('section', 'col col-notes', { 'data-col': 'notes', 'aria-label': 'Заметки' });
  sec.innerHTML = `<header class="col-h nt-h"><span class="col-t">Заметки</span><nox-state id="ntSync" compact status="NA" label="sync"></nox-state>
    <button type="button" class="hd-btn nt-fold" aria-expanded="true" aria-controls="ntBody" title="Свернуть заметки (Alt+N)" aria-label="Свернуть заметки"></button></header>
    <div class="col-b nt-b" id="ntBody">
      <div class="nt-new"><textarea class="nt-in" id="ntIn" rows="3" maxlength="4000" placeholder="Мысль, факт, TODO… (Ctrl+Enter — сохранить)" aria-label="Новая заметка"></textarea>
        <div class="nt-row"><button type="button" class="nt-btn nt-primary" id="ntAdd">${icon('plus', 15)}<span>Сохранить</span></button>
          <button type="button" class="nt-btn" id="ntSel" title="Сохранить выделенный в ленте текст" aria-label="Сохранить выделенный в ленте текст">${icon('pin', 15)}<span>Из выделения</span></button></div></div>
      <div class="nt-flt"><div class="nt-seg" role="group" aria-label="Какие заметки показывать"><button type="button" data-sc="cid" aria-pressed="false">Этот диалог</button><button type="button" data-sc="all" aria-pressed="true">Все</button></div>
        <input class="nt-q" id="ntQ" type="search" placeholder="Поиск" aria-label="Поиск по заметкам"></div>
      <ul class="nt-list" id="ntList" aria-label="Заметки"></ul>
      <p class="nt-foot dim" id="ntFoot"></p>
    </div>`;
  const $ = (s) => sec.querySelector(s), body = $('#ntBody'), fold = $('.nt-fold'), listEl = $('#ntList'), inp = $('#ntIn'), st = $('#ntSync');
  let scope = 'all', q = '', editing = '';

  const setOpen = (on) => {
    sec.dataset.open = on ? '1' : '0'; body.hidden = !on; fold.setAttribute('aria-expanded', String(on));
    fold.setAttribute('aria-label', on ? 'Свернуть заметки' : 'Развернуть заметки'); fold.title = (on ? 'Свернуть' : 'Развернуть') + ' заметки (Alt+N)';
    fold.innerHTML = icon(on ? 'layout-sidebar-right-collapse' : 'layout-sidebar-right', 16); onToggle?.(on);
  };
  const paintSync = () => {
    st.apply?.({ status: syncState.status === 'LOCAL' ? 'NA' : syncState.status, reason: SYNC_RU[syncState.status] + (syncState.reason && syncState.status !== 'LIVE' ? ': ' + syncState.reason : ''), source: '/api/notes', ts: syncState.at || undefined });
    $('#ntFoot').textContent = SYNC_RU[syncState.status] + (syncState.status === 'LIVE' ? ` · ${syncState.count ?? ''} шт.` : syncState.status === 'LOCAL' ? '' : ' — заметки сохранены локально');
  };
  const render = () => {
    const all = list(), cid = chat.cid; let a = scope === 'cid' ? all.filter((n) => n.cid === cid || (n.src || '').startsWith('chat:' + cid.slice(0, 6))) : all;
    if (q) { const s = q.toLowerCase(); a = a.filter((n) => n.t.toLowerCase().includes(s)); }
    listEl.replaceChildren();
    if (!a.length) { const li = el('li', 'nt-empty dim'); li.textContent = all.length ? 'Ничего не найдено по фильтру' : 'Заметок пока нет. Запишите первую — она останется здесь, рядом с диалогом.'; listEl.append(li); return; }
    for (const n of a) {
      const li = el('li', 'nt-item', { 'data-id': n.id });
      if (editing === n.id) {
        const ta = el('textarea', 'nt-in', { rows: '4', maxlength: '4000', 'aria-label': 'Правка заметки' }); ta.value = n.t;
        const row = el('div', 'nt-row'), ok = el('button', 'nt-btn nt-primary', { type: 'button' }), no = el('button', 'nt-btn', { type: 'button' }); ok.textContent = 'Готово'; no.textContent = 'Отмена';
        const done = (save) => { if (save && ta.value.trim()) update(n.id, ta.value.trim()); editing = ''; render(); };
        ok.onclick = () => done(true); no.onclick = () => done(false); ta.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); done(true); } else if (e.key === 'Escape') { e.stopPropagation(); done(false); } });
        row.append(ok, no); li.append(ta, row); listEl.append(li); queueMicrotask(() => ta.focus()); continue;
      }
      const t = el('div', 'nt-t'); t.textContent = n.t;
      const m = el('div', 'nt-m dim'); const ts = el('time'); ts.dateTime = new Date(n.ts).toISOString(); ts.textContent = when(n.ts); m.append(ts);
      if (n.src && n.src !== 'panel') { const s = el('span', 'nt-src'); s.textContent = n.src.startsWith('chat:') ? 'из чата' : n.src; m.append(' · ', s); }
      const acts = el('div', 'nt-acts');
      const mk = (label, ic, fn) => { const b = el('button', 'nt-ic', { type: 'button', title: label, 'aria-label': label }); b.innerHTML = icon(ic, 14); b.addEventListener('click', fn); return b; };
      acts.append(
        mk('Вставить в ввод чата как цитату', 'send', () => { chat.quote(n.t); }),
        mk('Копировать', 'copy', async () => { try { await navigator.clipboard.writeText(n.t); chat.notify('Скопировано'); } catch { chat.notify('Копирование не разрешено браузером'); } }),
        mk('Править', 'edit', () => { editing = n.id; render(); }),
        mk('Удалить', 'eraser', () => { const r = remove(n.id); if (!r) return; chat.notify?.('Заметка удалена'); showUndo(r); }));
      li.append(t, m, acts); listEl.append(li);
    }
  };
  let undoT = 0; const showUndo = (r) => {
    $('.nt-undo')?.remove(); const u = el('div', 'nt-undo', { role: 'status' }); u.append('Удалено. '); const b = el('button', 'nt-btn', { type: 'button' }); b.textContent = 'Отменить'; b.onclick = () => { restore(r); u.remove(); }; u.append(b);
    body.insertBefore(u, listEl); clearTimeout(undoT); undoT = setTimeout(() => u.remove(), 7000);
  };
  const save = () => { const n = add({ t: inp.value, src: 'panel', cid: chat.cid }); if (n) { inp.value = ''; inp.focus(); } };
  $('#ntAdd').onclick = save;
  inp.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); save(); } else if (e.key === 'Escape') { e.stopPropagation(); chat.querySelector('#inp')?.focus(); } });
  let lastSel = ''; document.addEventListener('selectionchange', () => { const s = getSelection(), t = s ? String(s).trim() : ''; if (t && s.anchorNode && chat.contains(s.anchorNode) && !sec.contains(s.anchorNode)) lastSel = t; });
  $('#ntSel').onclick = () => { const s = getSelection(), txt = (s && String(s).trim()) || lastSel; if (!txt) { chat.notify('Сначала выделите текст в ленте'); return; } add({ t: txt, src: 'chat:' + chat.cid.slice(0, 6), cid: chat.cid }); chat.notify('Сохранено в заметки'); lastSel = ''; };
  sec.querySelectorAll('[data-sc]').forEach((b) => b.addEventListener('click', () => { scope = b.dataset.sc; sec.querySelectorAll('[data-sc]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); render(); }));
  $('#ntQ').addEventListener('input', (e) => { q = e.target.value.trim(); render(); });
  fold.addEventListener('click', () => api.toggle());

  const off = onChange(() => { paintSync(); if (!editing) render(); });
  const api = {
    el: sec,
    get open() { return sec.dataset.open === '1'; },
    toggle(force) { const on = force ?? !api.open; setOpen(on); try { localStorage.setItem('nox.chat.notes', on ? '1' : '0'); } catch { /* нет хранилища */ } if (on) { api.focus(); sync(); } return on; },
    show(on) { setOpen(on); },
    focus() { requestAnimationFrame(() => inp.focus({ preventScroll: true })); },
    refresh() { render(); },
    destroy() { off(); clearTimeout(undoT); }
  };
  let was = '1'; try { was = localStorage.getItem('nox.chat.notes') ?? '1'; } catch { /* */ }
  setOpen(was !== '0'); paintSync(); render(); sync();
  return api;
}
