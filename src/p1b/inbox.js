/* W8-40/68: «Входящее» — быстрый захват (текст/ссылка/файл/голос) → Dexie nox-p1b.inbox → разбор: заметка / задача / проект / память.
   Ничего не уходит на сервер без согласия (память — через NoxConsent в remember()). Вкладка «Лента» (W8-68) — заметки, избранное, события, входящее в одной ленте. */
import * as tb from '../kits/tb.js';
import { pdb1, rid, LSj, LSw, undo10, esc, fmtT, sha } from './db.js';
import { mdb, remember } from '../mem/store.js';
import { toTasks } from '../mem/tasks.js';
import { byId } from '../routes.js';
const MAXF = 5 * 1048576, IC = { text: 'текст', link: 'ссылка', file: 'файл', voice: 'голос' };
export async function capture({ text = '', file = null, kind = '' } = {}) {
  text = String(text || '').trim(); if (!text && !file) return null;
  if (file && file.size > MAXF) return { error: 'файл больше 5 МБ — не принят' };
  const k = kind || (file ? 'file' : /^https?:\/\/\S+$/i.test(text) ? 'link' : 'text'), it = { id: rid(), ts: Date.now(), kind: k, text, name: file?.name || '', size: file?.size || 0, blob: file || null, state: 'new', sha: file ? await sha(await file.arrayBuffer()) : '' };
  await pdb1.inbox.put(it); document.dispatchEvent(new CustomEvent('nox:inbox')); return it;
}
export async function mount(el) {
  const ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }); let tab = 'inbox', rec = null;
  el.innerHTML = '<div class="page"><div class="cb"></div></div>'; const cb = el.querySelector('.cb'); await tb.ready(cb);
  const seen = new Set(); const itemText = (i) => i.text || i.name || '(пусто)';
  async function draw(msg = '') {
    const L = await pdb1.inbox.orderBy('ts').reverse().toArray(), news = L.filter((x) => x.state === 'new'), projs = await mdb.projects.toArray();
    let body = '';
    if (tab === 'inbox') {
      body = `<div class="card mb-3"><div class="card-body"><label class="form-label" for="iT">Быстрый захват — текст или ссылка (Enter — сохранить; из любого места: Ctrl+Shift+Space)</label>
        <div class="input-group"><input class="form-control" id="iT" autocomplete="off" placeholder="мысль, ссылка, дело…"><button class="btn btn-primary" id="iAdd">Сохранить</button></div>
        <div class="btn-list mt-2"><label class="btn btn-sm mb-0" for="iF">Файл…</label><input type="file" id="iF" hidden><button class="btn btn-sm" id="iRec" aria-pressed="${!!rec}">${rec ? 'Остановить запись' : 'Голос (запись)'}</button><span class="small text-secondary">файл ≤ 5 МБ · хранится в этом браузере</span></div></div></div>
        ${L.length ? `<div class="list-group mb-3">${L.map((i) => `<div class="list-group-item" data-id="${i.id}"><div class="d-flex gap-2 align-items-start"><span class="badge bg-${i.state === 'new' ? 'warning' : 'secondary'}-lt">${IC[i.kind]}</span>
          <div class="flex-fill min-w-0"><div class="text-truncate">${i.kind === 'link' ? `<a href="${esc(i.text)}" target="_blank" rel="noopener noreferrer">${esc(i.text)}</a>` : esc(itemText(i))}</div><div class="small text-secondary">${fmtT(i.ts)}${i.size ? ' · ' + Math.round(i.size / 1024) + ' КБ' : ''}${i.state !== 'new' ? ' · разобрано → ' + esc(i.dest) : ''}</div>
          ${i.kind === 'voice' && i.blob ? `<audio controls preload="none" data-au="${i.id}" style="width:100%;max-width:320px"></audio>` : ''}</div></div>
          ${i.state === 'new' ? `<div class="btn-list mt-2"><button class="btn btn-sm" data-to="note">В заметку</button><button class="btn btn-sm" data-to="task">В задачу</button><select class="form-select form-select-sm d-inline-block w-auto" data-to="project" aria-label="В проект"><option value="">В проект…</option>${projs.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join('')}</select><button class="btn btn-sm" data-to="mem">В память (сервер)</button><button class="btn btn-sm btn-outline-danger" data-del="1">Удалить</button></div>` : '<div class="btn-list mt-2"><button class="btn btn-sm btn-outline-danger" data-del="1">Удалить</button></div>'}</div>`).join('')}</div>` : tb.empty('Входящее пусто', 'Нажмите Ctrl+Shift+Space на любой странице — захват в два действия.', '')}`;
    } else {
      const notes = LSj('nox.notes', []).map((n) => ({ t: 'заметка', ts: n.ts, x: String(n.t).split('\n')[0].slice(0, 140), go: '#/notes', k: 'n' + n.ts })),
        favs = LSj('nox.fav', []).map((f) => byId(f)).filter(Boolean).map((r) => ({ t: 'избранное', ts: 0, x: r.title, go: '#/' + r.id, k: 'f' + r.id })),
        ev = LSj('nox.journal', []).slice(-15).map((j) => ({ t: 'событие', ts: j.ts, x: j.title || j.action || 'действие', go: '#/events', k: 'e' + j.ts })), inb = L.map((i) => ({ t: 'входящее', ts: i.ts, x: itemText(i).slice(0, 140), go: '#/inbox', k: 'i' + i.id }));
      const all = [...notes, ...favs, ...ev, ...inb].filter((x) => !seen.has(x.k) && seen.add(x.k)).sort((a, b) => b.ts - a.ts); seen.clear();
      body = `<p class="small text-secondary">Единая лента этого браузера: заметки, избранное, журнал событий и входящее. Каждая запись ведёт к своему месту; ничего не дублируется.</p>${all.length ? `<div class="list-group">${all.map((x) => `<a class="list-group-item list-group-item-action d-flex gap-2" href="${x.go}"><span class="badge bg-secondary-lt">${x.t}</span><span class="flex-fill text-truncate">${esc(x.x)}</span><span class="small text-secondary">${x.ts ? fmtT(x.ts) : ''}</span></a>`).join('')}</div>` : tb.empty('Пока нечего показать', 'Добавьте заметку, избранное или захват.', '')}`;
    }
    cb.innerHTML = tb.header('Входящее', `быстрый захват · ${news.length} не разобрано · локально`, `<div class="btn-list"><button class="btn ${tab === 'inbox' ? 'btn-primary' : ''}" data-tab="inbox">Входящее</button><button class="btn ${tab === 'feed' ? 'btn-primary' : ''}" data-tab="feed">Лента</button></div>`) + `<div class="page-body mt-0"><div class="container-xl"><p class="small text-secondary" role="status">${esc(msg)}</p>${body}</div></div>`;
    cb.querySelectorAll('audio[data-au]').forEach(async (a) => { const i = await pdb1.inbox.get(a.dataset.au); if (i?.blob) a.src = URL.createObjectURL(i.blob); });
  }
  const add = async () => { const t = cb.querySelector('#iT'); const r = await capture({ text: t.value }); if (r?.error) return draw(r.error); draw(r ? 'Сохранено.' : 'Пусто.'); setTimeout(() => cb.querySelector('#iT')?.focus(), 30); };
  on(cb, 'keydown', (e) => { if (e.target.id === 'iT' && e.key === 'Enter') add(); });
  on(cb, 'change', async (e) => {
    const row = e.target.closest('[data-id]'), i = row && await pdb1.inbox.get(row.dataset.id);
    if (e.target.id === 'iF' && e.target.files[0]) { const r = await capture({ file: e.target.files[0] }); e.target.value = ''; draw(r?.error || 'Файл сохранён во входящее.'); }
    else if (i && e.target.dataset.to === 'project' && e.target.value) { const p = await mdb.projects.get(e.target.value); const blob = i.blob || new Blob([i.text], { type: 'text/plain' }); await mdb.projects.update(p.id, { files: [...(p.files || []), { name: i.name || ('входящее-' + fmtT(i.ts).replace(/\W+/g, '_') + '.txt'), size: blob.size, blob }], updatedAt: Date.now() }); await pdb1.inbox.update(i.id, { state: 'done', dest: 'проект «' + p.name + '»' }); draw('Добавлено в проект.'); }
  });
  on(cb, 'click', async (e) => {
    const T = (s) => e.target.closest(s), row = T('[data-id]'), i = row && await pdb1.inbox.get(row.dataset.id);
    if (T('[data-tab]')) { tab = T('[data-tab]').dataset.tab; draw(); }
    else if (T('#iAdd')) add();
    else if (T('#iRec')) {
      if (rec) { rec.stop(); return; }
      try { const s = await navigator.mediaDevices.getUserMedia({ audio: true }), m = new MediaRecorder(s), ch = []; m.ondataavailable = (x) => ch.push(x.data); m.onstop = async () => { s.getTracks().forEach((t) => t.stop()); rec = null; const b = new Blob(ch, { type: m.mimeType }); await capture({ file: new File([b], 'голос-' + Date.now() + '.webm', { type: b.type }), kind: 'voice' }); draw('Голос записан (только в этом браузере, без распознавания: STT = HOLD).'); }; m.start(); rec = m; draw('Идёт запись… (индикатор микрофона браузера активен)'); }
      catch (err) { draw('Микрофон недоступен: ' + (err.name || err.message)); }
    }
    else if (i && T('[data-del]')) { await pdb1.inbox.delete(i.id); draw(); undo10('Удалено из входящего', async () => { await pdb1.inbox.put(i); draw(); }); }
    else if (i && T('[data-to="note"]')) { const n = LSj('nox.notes', []); n.unshift({ t: itemText(i), ts: Date.now() }); LSw('nox.notes', n); await pdb1.inbox.update(i.id, { state: 'done', dest: 'заметка' }); draw('Перенесено в заметки.'); }
    else if (i && T('[data-to="task"]')) { const r = await toTasks('- ' + itemText(i).split('\n')[0], 'входящее'); await pdb1.inbox.update(i.id, { state: 'done', dest: 'задача' }); draw(r.added ? 'Задача создана на Доске.' : 'Такая задача уже есть (идемпотентно).'); }
    else if (i && T('[data-to="mem"]')) { const r = await remember({ text: itemText(i), source: 'входящее', target: 'server' }); if (r?.ok) { await pdb1.inbox.update(i.id, { state: 'done', dest: 'память (сервер)' }); draw('Запомнено на сервере.'); } else draw(r?.reason || 'Память: не выполнено (HOLD или отмена) — запись осталась во входящем.'); }
  });
  on(document, 'nox:inbox', () => draw());
  draw(); return () => { ac.abort(); };
}
