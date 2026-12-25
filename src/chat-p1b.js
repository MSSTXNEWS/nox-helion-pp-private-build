/* NOX · Резонанс P1b (ТЗ DESIGN_DETAIL §6 п.4–7): ветки диалога ‹ n/m ›, версии ответа ‹ vN/M ›, PTT-микрофон, Mermaid → Холст.
   ДОБАВЛЕНИЕ поверх <nox-chat>: ядро не тронуто, публичный API (chat.branch/newThread/switchThread/threads/msgs) + наблюдатель ленты.
   Хранение — только localStorage (nox.p1b.*). Ничего не отправляет само. STT/TTS = HOLD (нужен сервер), текст не имитируется. */
import { marked } from '../vendor/marked.esm.js';
import DOMPurify from '../vendor/purify.es.mjs';
import { enhanceMessage, toast } from './chat-extras.js';
import { icon } from './icons.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const W = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } };
const md = (t) => DOMPurify.sanitize(marked.parse(t || ''), { USE_PROFILES: { html: true } });
let cssDone = false;
const pager = (kind, cur, n, label) => `<span class="p1b-pg" data-k="${kind}" role="group" aria-label="${label}"><button type="button" data-d="-1" aria-label="${label}: назад" ${cur <= 1 ? 'disabled' : ''}>‹</button><span class="mono" aria-live="polite">${kind === 'v' ? 'v' : ''}${cur}/${n}</span><button type="button" data-d="1" aria-label="${label}: вперёд" ${cur >= n ? 'disabled' : ''}>›</button></span>`;

export function chatP1b(el, chat, sig) {
  if (!cssDone) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./p1b.css', import.meta.url).href; document.head.append(l); cssDone = true; }
  const feed = chat.querySelector('#feed'); if (!feed) return;
  const $br = () => J('nox.p1b.br', {}), VK = 'nox.p1b.ver';
  let pend = J('nox.p1b.pend', null);

  /* ---------- ветки: родитель/точка расхождения ---------- */
  const msgsOf = (id) => id === chat.cid ? chat.msgs : J('nox.chat.msgs.' + id, []);
  const diverge = (a, b) => { let i = 0; while (i < a.length && i < b.length && a[i].content === b[i].content && a[i].role === b[i].role) i++; return i; };
  function groupFor(idx) { /* вернуть {list, pos} для сообщения idx текущего диалога или null */
    const T = chat.threads || [], br = $br(), me = T.find((t) => t.id === chat.cid); if (!me) return null;
    const parentOf = (t) => br[t.id]?.p || t.from;
    const cands = [];
    const p = parentOf(me); if (p && T.find((t) => t.id === p)) { const at = br[me.id]?.at ?? diverge(msgsOf(me.id), msgsOf(p)); cands.push({ parent: p, at }); }
    cands.push({ parent: me.id, at: null });
    for (const c of cands) {
      const kids = T.filter((t) => parentOf(t) === c.parent && t.id !== c.parent).map((t) => ({ t, at: br[t.id]?.at ?? diverge(msgsOf(t.id), msgsOf(c.parent)) }));
      const byAt = {}; kids.forEach((k) => { (byAt[k.at] ||= []).push(k.t); });
      for (const at of Object.keys(byAt)) {
        const mem = [c.parent, ...byAt[at].sort((a, b) => a.ts - b.ts).map((t) => t.id)]; if (!mem.includes(chat.cid)) continue;
        const len = msgsOf(chat.cid).length, anchor = +at < len ? +at : len - 1;
        if (anchor === idx) return { list: mem, pos: mem.indexOf(chat.cid) };
      }
    }
    return null;
  }
  async function fork(userIdx, text) { /* новая ветка перед сообщением пользователя userIdx; текст — в ввод, НЕ отправляется */
    if (chat.busy) { toast('Сначала дождитесь конца ответа'); return; }
    const parent = chat.cid; let id;
    if (userIdx > 0) id = chat.branch(userIdx - 1); else { chat.newThread(); id = chat.cid; }
    if (!id) return; const br = $br(); br[id] = { p: parent, at: userIdx }; W('nox.p1b.br', br);
    if (userIdx === 0) { const t = chat.threads.find((x) => x.id === id); if (t) { t.from = parent; t.title = 'Ветка: ' + (chat.threads.find((x) => x.id === parent)?.title || 'диалог').slice(0, 36); localStorage.setItem('nox.chat.threads', JSON.stringify(chat.threads.slice(0, 300))); } }
    setTimeout(() => { const i = chat.querySelector('#inp'); if (i) { i.value = text; i.dispatchEvent(new Event('input')); i.focus(); } toast('Новая ветка: правьте текст и нажмите «Отправить»'); }, 60);
  }

  /* ---------- версии ---------- */
  const vkey = (m) => chat.cid + ':' + m.ts;
  const vers = (m) => J(VK, {})[vkey(m)];
  function applyVer(n, m) { const v = vers(m); if (!v || v.cur === 0) return; const it = v.vs[v.cur - 1]; if (!it) return; const bub = n.querySelector('.bub'); if (!bub) return; bub.innerHTML = md(it.content); enhanceMessage(n, { ...m, content: it.content }).catch(() => {}); }
  function setVer(n, m, d) { const all = J(VK, {}), v = all[vkey(m)]; if (!v) return; v.cur = Math.min(v.vs.length + 1, Math.max(1, v.cur + d)); all[vkey(m)] = v; W(VK, all);
    const bub = n.querySelector('.bub'); if (v.cur === 1) { bub.innerHTML = md(m.content); enhanceMessage(n, m).catch(() => {}); } else { bub.innerHTML = md(v.vs[v.cur - 2].content); enhanceMessage(n, { ...m, content: v.vs[v.cur - 2].content }).catch(() => {}); } paintRow(n, m); }
  /* v.vs — версии 2..N (v1 = исходный m.content), v.cur — 1..N */
  function paintRow(n, m) { n.querySelector('.p1b-row')?.remove(); const i = +n.dataset.i, idx = i; const row = document.createElement('div'); row.className = 'p1b-row'; const v = vers(m), tot = v ? v.vs.length + 1 : 1;
    const g = groupFor(idx);
    let h = `<button type="button" class="p1b-b" data-a="regen" title="Перегенерировать: текст вопроса вернётся в ввод, новый ответ станет следующей версией (сам ничего не отправляется)">${icon('route', 14)}<span>Новая версия</span></button>`;
    h += `<button type="button" class="p1b-b" data-a="fork" title="Другой ответ в новой ветке диалога">${icon('route', 14)}<span>В ветку</span></button>`;
    if (tot > 1) h += pager('v', v.cur, tot, 'Версии ответа');
    if (g && g.list.length > 1) h += pager('b', g.pos + 1, g.list.length, 'Ветки диалога');
    if (pend && pend.cid === chat.cid && pend.key === vkey(m)) h += '<span class="p1b-wait mono" role="status">ждёт отправки нового вопроса…</span>';
    row.innerHTML = h; (n.querySelector('.acts') || n).before(row);
  }
  function paintUser(n, m) { n.querySelector('.p1b-row')?.remove(); const i = +n.dataset.i, g = groupFor(i); const row = document.createElement('div'); row.className = 'p1b-row';
    row.innerHTML = `<button type="button" class="p1b-b" data-a="edit" title="Изменить сообщение в новой ветке (оригинал сохранится)">${icon('notes', 14)}<span>Изменить → ветка</span></button>` + (g && g.list.length > 1 ? pager('b', g.pos + 1, g.list.length, 'Ветки диалога') : '');
    (n.querySelector('.acts') || n).before(row); }
  feed.addEventListener('click', (e) => {
    const n = e.target.closest('article.msg[data-i]'); if (!n) return; const i = +n.dataset.i, m = chat.msgs[i]; if (!m) return;
    const pg = e.target.closest('.p1b-pg button'); if (pg) { const d = +pg.dataset.d, k = pg.parentElement.dataset.k;
      if (k === 'v') setVer(n, m, d); else { const g = groupFor(i); if (g) chat.switchThread(g.list[g.pos + d]); } return; }
    const b = e.target.closest('.p1b-b'); if (!b) return; const a = b.dataset.a;
    if (a === 'edit') fork(i, m.content);
    else { let u = i - 1; while (u >= 0 && chat.msgs[u].role !== 'user') u--; if (u < 0) return;
      if (a === 'fork') fork(u, chat.msgs[u].content);
      else { if (chat.busy) { toast('Сначала дождитесь конца ответа'); return; } pend = { cid: chat.cid, key: vkey(m), n: chat.msgs.length }; W('nox.p1b.pend', pend); const inp = chat.querySelector('#inp'); inp.value = chat.msgs[u].content; inp.dispatchEvent(new Event('input')); inp.focus(); paintRow(n, m); toast('Нажмите «Отправить»: новый ответ добавится как следующая версия'); } }
  }, { signal: sig });

  /* новый ответ после «Новая версия» → версия исходного сообщения */
  function harvest() { if (!pend || pend.cid !== chat.cid || chat.msgs.length <= pend.n) return; const last = chat.msgs[chat.msgs.length - 1]; if (last.role !== 'assistant' || last.pending || !last.content) return;
    const all = J(VK, {}), v = all[pend.key] || { vs: [], cur: 1 }; v.vs.push({ content: last.content, via: last.via || '', ts: Date.now() }); v.cur = v.vs.length + 1; all[pend.key] = v; W(VK, all); const key = pend.key; pend = null; localStorage.removeItem('nox.p1b.pend');
    feed.querySelectorAll('.msg.assistant[data-i]').forEach((n) => { const m = chat.msgs[+n.dataset.i]; if (m && vkey(m) === key) { n.dataset.p1b = ''; scan(); } }); }
  const brBar = document.createElement('div'); brBar.className = 'p1b-chip p1b-brbar'; brBar.hidden = true; chat.querySelector('.inwrap')?.before(brBar); sig.addEventListener('abort', () => brBar.remove());
  function barUpdate() { const g = chat.msgs.length ? null : groupFor(-1); brBar.hidden = !g; if (g) brBar.innerHTML = pager('b', g.pos + 1, g.list.length, 'Ветки диалога') + '<span class="p1b-i">пустая ветка: введите изменённое сообщение и отправьте</span>'; }
  brBar.addEventListener('click', (e) => { const pg = e.target.closest('.p1b-pg button'); if (!pg) return; const g = groupFor(-1); if (g) chat.switchThread(g.list[g.pos + +pg.dataset.d]); });
  function scan() { harvest(); barUpdate(); feed.querySelectorAll('article.msg[data-i]').forEach((n) => { const m = chat.msgs[+n.dataset.i]; if (!m || m.pending || n.dataset.p1b === (m.content || '').length + ':' + chat.cid + ':' + (vers(m)?.cur || 0)) return;
    n.dataset.p1b = (m.content || '').length + ':' + chat.cid + ':' + (vers(m)?.cur || 0); if (m.role === 'user') paintUser(n, m); else { const v = vers(m); if (v && v.cur > 1) { n.querySelector('.bub').innerHTML = md(v.vs[v.cur - 2].content); enhanceMessage(n, { ...m, content: v.vs[v.cur - 2].content }).catch(() => {}); } paintRow(n, m); } }); mermaidBtns(); }
  new MutationObserver(() => requestAnimationFrame(scan)).observe(feed, { childList: true });

  /* ---------- Mermaid → Холст ---------- */
  function mermaidBtns() { feed.querySelectorAll('.mermaid-host:not(.mm-fail) .mm-cap:not([data-p1b])').forEach((cap) => { const host = cap.closest('.mermaid-host'); if (!host.querySelector('.mm-svg svg')) return; cap.dataset.p1b = '1';
    const b = document.createElement('button'); b.type = 'button'; b.className = 'cb-btn'; b.textContent = 'В Холст'; b.title = 'Открыть схему в Холсте (Excalidraw) — картинкой SVG, исходник сохраняется в элементе';
    b.addEventListener('click', () => { const s = host.querySelector('.mm-svg svg'); if (!s) return; const c = s.cloneNode(true); const vb = (c.getAttribute('viewBox') || '').split(/[\s,]+/).map(Number), w = vb[2] || s.getBoundingClientRect().width || 600, h = vb[3] || s.getBoundingClientRect().height || 400;
      c.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); c.setAttribute('width', w); c.setAttribute('height', h); c.style.maxWidth = ''; c.style.height = '';
      const svg = new XMLSerializer().serializeToString(c); const src = host.querySelector('.mm-src code')?.textContent || '';
      const title = (src.split('\n').find((l) => l.trim()) || 'Mermaid').trim().slice(0, 40);
      try { localStorage.setItem('nox.draw.import', JSON.stringify({ title: 'Mermaid · ' + title, svg, w, h, src, ts: Date.now() })); } catch { toast('Схема слишком велика для передачи', 'warning'); return; }
      location.hash = '#/draw'; }); cap.insertBefore(b, cap.querySelector('.mm-st')); }); }

  let mq = 0; new MutationObserver(() => { cancelAnimationFrame(mq); mq = requestAnimationFrame(mermaidBtns); }).observe(feed, { childList: true, subtree: true });

  /* ---------- PTT: удерживайте микрофон ---------- */
  const wrap = chat.querySelector('.inwrap'); if (wrap && !wrap.querySelector('#p1bMic')) {
    const mic = document.createElement('button'); mic.type = 'button'; mic.id = 'p1bMic'; mic.className = 'p1b-mic'; mic.setAttribute('aria-label', 'Удерживайте и говорите'); mic.title = 'Удерживайте и говорите (или Пробел/Enter на кнопке). Распознавание речи — на сервере: HOLD'; mic.innerHTML = icon('microphone', 18);
    const bar = document.createElement('div'); bar.className = 'p1b-rec'; bar.hidden = true; bar.innerHTML = '<canvas width="240" height="32" aria-hidden="true"></canvas><span class="mono p1b-t" role="timer">0:00</span><span class="p1b-hint">Отпустите — запись остановится</span>';
    const chip = document.createElement('div'); chip.className = 'p1b-chip'; chip.hidden = true; chip.innerHTML = '<audio controls></audio><span class="mono p1b-i"></span><nox-state status="HOLD" reason="распознавание речи (STT) работает на сервере, который не подключён; текст не имитируется, запись остаётся только в этом окне" source="STT /api/stt (сервер)" compact></nox-state><button type="button" class="p1b-b" data-x>Отбросить</button>';
    wrap.querySelector('#send').before(mic); wrap.after(bar, chip);
    let rec = null, stream = null, ac = null, an = null, raf = 0, t0 = 0, chunks = [], url = '';
    const cv = bar.querySelector('canvas'), cx = cv.getContext('2d'), tm = bar.querySelector('.p1b-t');
    const draw = () => { const d = new Uint8Array(an.fftSize); an.getByteTimeDomainData(d); cx.clearRect(0, 0, cv.width, cv.height); cx.fillStyle = getComputedStyle(chat).getPropertyValue('--nox-accent') || '#ff7a3a'; const n = 40, st = Math.floor(d.length / n); for (let k = 0; k < n; k++) { let mx = 0; for (let j = 0; j < st; j++) mx = Math.max(mx, Math.abs(d[k * st + j] - 128)); const h = Math.max(2, mx / 128 * cv.height * 1.4); cx.fillRect(k * 6 + 1, (cv.height - h) / 2, 4, h); } const s = (Date.now() - t0) / 1000; tm.textContent = Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0'); raf = requestAnimationFrame(draw); };
    const clean = () => { cancelAnimationFrame(raf); stream?.getTracks().forEach((t) => t.stop()); ac?.close?.(); stream = ac = an = null; mic.setAttribute('aria-pressed', 'false'); bar.hidden = true; };
    let starting = false, wantStop = false;
    async function start() { if (rec || starting) return; if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { toast('Микрофон недоступен в этом браузере', 'warning'); return; }
      starting = true; wantStop = false; try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); } catch (e) { starting = false; toast('Нет доступа к микрофону: ' + (e.name || e.message) + '. Разрешите его в браузере', 'warning'); return; }
      starting = false; chunks = []; rec = new MediaRecorder(stream); rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      rec.onstop = () => { const dur = (Date.now() - t0) / 1000, blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' }); rec = null; clean(); if (dur < .4) return; if (url) URL.revokeObjectURL(url); url = URL.createObjectURL(blob); chip.querySelector('audio').src = url; chip.querySelector('.p1b-i').textContent = 'запись ' + dur.toFixed(1) + ' с'; chip.hidden = false; };
      try { ac = new (window.AudioContext || window.webkitAudioContext)(); an = ac.createAnalyser(); an.fftSize = 512; ac.createMediaStreamSource(stream).connect(an); } catch { /* без визуализации */ }
      t0 = Date.now(); rec.start(); mic.setAttribute('aria-pressed', 'true'); bar.hidden = false; chip.hidden = true; if (an) draw(); if (wantStop) stop(); }
    const stop = () => { wantStop = true; if (rec && rec.state === 'recording') rec.stop(); };
    mic.addEventListener('pointerdown', (e) => { e.preventDefault(); mic.setPointerCapture?.(e.pointerId); start(); }); ['pointerup', 'pointercancel'].forEach((ev) => mic.addEventListener(ev, stop));
    mic.addEventListener('contextmenu', (e) => e.preventDefault());
    mic.addEventListener('keydown', (e) => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); start(); } }); mic.addEventListener('keyup', (e) => { if (e.key === ' ' || e.key === 'Enter') stop(); }); mic.addEventListener('blur', stop);
    chip.querySelector('[data-x]').addEventListener('click', () => { chip.hidden = true; chip.querySelector('audio').removeAttribute('src'); if (url) URL.revokeObjectURL(url); url = ''; });
    sig.addEventListener('abort', () => { stop(); clean(); bar.remove(); chip.remove(); mic.remove(); if (url) URL.revokeObjectURL(url); });
  }
  scan();
}
