/* NOX · Резонанс: ДОБАВЛЕНИЯ поверх <nox-chat> (ядро чата не тронуто): источники под ответом (только если сервер их передал),
   слэш-меню в композере, панель Артефакта справа (код/документ из ответа → библиотека / Редактор). Без данных ничего не рисуется. */
import { artifacts } from './lib/artifacts.js';
import { sendToStudio, routeFor } from './lib/studio-in.js';
import { db, esc, uid } from './lib/db.js';
const host = (u) => { try { const x = new URL(u); return /^https?:$/.test(x.protocol) ? x : null; } catch { return null; } };
export function chatWow(el, chat, sig) {
  const feed = chat.querySelector('#feed'), inp = chat.querySelector('#inp'), pop = document.createElement('div'), pan = document.createElement('aside'); let hit = [], at = 0, art = null;
  pop.className = 'ws-pop ws-slash'; pop.hidden = true; pop.setAttribute('role', 'listbox'); document.body.append(pop); sig.addEventListener('abort', () => pop.remove());
  pan.className = 'rz-art'; pan.hidden = true; pan.setAttribute('aria-label', 'Артефакт'); pan.innerHTML = '<header><b id="raT">Артефакт</b><span class="mono" id="raK"></span><button type="button" data-a="x" aria-label="Закрыть">✕</button></header><textarea id="raB" spellcheck="false" aria-label="Содержимое артефакта"></textarea><footer><button data-a="cp">Копировать</button><button data-a="lib">В библиотеку</button><span class="rz-st" role="group" aria-label="Открыть в студии"><button data-a="st-code" title="Код-студия">⇱ Код</button><button data-a="st-draw" title="Холст (схема, SVG, mermaid)">⇱ Холст</button><button data-a="st-editor" title="Редактор (текст, markdown)">⇱ Редактор</button></span><span class="mono" id="raM" role="status"></span></footer>'; el.append(pan);
  const open = (a) => { art = a; pan.querySelector('#raT').textContent = a.title; pan.querySelector('#raK').textContent = a.kind === 'code' ? 'код' : 'текст'; pan.querySelector('#raB').value = a.body; pan.querySelectorAll('[data-a^=st-]').forEach((b) => { b.dataset.rec = b.dataset.a === 'st-' + routeFor(a) ? '1' : '0'; }); pan.hidden = false; el.dataset.art = '1'; };
  pan.addEventListener('click', async (e) => { const a = e.target.closest('[data-a]')?.dataset.a, b = pan.querySelector('#raB').value, m = pan.querySelector('#raM'); if (!a) return;
    if (a === 'x') { pan.hidden = true; delete el.dataset.art; } if (a === 'cp') { await navigator.clipboard?.writeText(b).catch(() => {}); m.textContent = 'скопировано'; }
    if (a === 'lib') m.textContent = artifacts.add({ kind: art.kind, title: art.title, body: b, src: 'Резонанс' }) ? 'в библиотеке' : 'хранилище недоступно';
    if (a.startsWith('st-')) m.textContent = sendToStudio({ ...art, body: b }, a.slice(3)) ? '' : 'не удалось передать (хранилище недоступно)'; }, { signal: sig });
  /* источники + кнопки артефакта под ответом */
  const enrich = (n) => { if (n.dataset.rw) return; const m = chat.msgs?.[+n.dataset.i]; if (!m || m.pending) return; n.dataset.rw = '1'; const t = m.turn || {}, raw = [t.done, t.meta].flatMap((x) => x?.sources || x?.citations || []);
    const src = raw.map((s) => (typeof s === 'string' ? { url: s } : s)).map((s) => ({ ...s, u: host(s.url || s.href) })).filter((s) => s.u).slice(0, 6);
    if (src.length) n.querySelector('.meta')?.insertAdjacentHTML('afterend', `<div class="rz-src" aria-label="Источники">${src.map((s, i) => `<a class="rz-sc" href="${esc(s.u.href)}" target="_blank" rel="noopener noreferrer"><b class="mono">${i + 1}</b><span>${esc(s.title || s.u.hostname)}</span><i class="mono">${esc(s.u.hostname)}</i></a>`).join('')}</div>`);
    const codes = [...n.querySelectorAll('.bub pre')].filter((p) => p.textContent.trim().length > 20), row = document.createElement('div'); row.className = 'rz-ab';
    codes.slice(0, 4).forEach((p, i) => { const lang = (p.querySelector('code')?.className.match(/language-(\w+)/) || [])[1] || 'код'; row.insertAdjacentHTML('beforeend', `<button type="button" data-c="${i}">⧉ ${esc(lang)} → панель</button>`); });
    if (!codes.length && (m.content || '').length > 400) row.insertAdjacentHTML('beforeend', '<button type="button" data-d="1">⧉ документ → панель</button>');
    if (row.children.length) { row.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; const p = codes[b.dataset.c]; open(p ? { kind: 'code', title: 'Код из ответа', lang: (p.querySelector('code')?.className.match(/language-([\w-]+)/) || [])[1] || '', body: p.textContent } : { kind: 'doc', title: (m.content.match(/^#+\s*(.+)$/m) || [])[1] || 'Ответ NOX', body: m.content }); }); (n.querySelector('.meta') || n).after(row); } };
  const scan = () => feed.querySelectorAll('.msg.assistant[data-i]').forEach(enrich); new MutationObserver(scan).observe(feed, { childList: true, subtree: true }); sig.addEventListener('abort', () => pop.remove());
  /* слэш-меню команд */
  const paint = () => { pop.innerHTML = hit.map((c, i) => `<div role="option" class="ws-opt" data-s="${i}" aria-selected="${i === at}"><b class="mono">${esc(c[0])}</b> <span class="dim">${esc(c[1])}</span></div>`).join(''); };
  const show = () => { const v = inp.value, m = /^\/(\S*)$/.exec(v); if (!m) { pop.hidden = true; return; } hit = chat.slashList().filter((c) => c[0].includes(m[1].toLowerCase()) || c[1].toLowerCase().includes(m[1].toLowerCase())).slice(0, 8); if (!hit.length) { pop.hidden = true; return; } at = Math.min(at, hit.length - 1); paint(); pop.hidden = false; const r = inp.getBoundingClientRect(); pop.style.left = r.left + 'px'; pop.style.top = r.top - pop.offsetHeight - 6 + 'px'; };
  const pick = (i) => { inp.value = hit[i][0] + ' '; pop.hidden = true; inp.dispatchEvent(new Event('input')); inp.focus(); };
  inp.addEventListener('input', show, { signal: sig }); inp.addEventListener('blur', () => setTimeout(() => { pop.hidden = true; }, 150), { signal: sig });
  pop.addEventListener('mousedown', (e) => { e.preventDefault(); const o = e.target.closest('[data-s]'); if (o) pick(+o.dataset.s); });
  inp.addEventListener('keydown', (e) => { if (pop.hidden) return; const k = e.key; if (k === 'ArrowDown' || k === 'ArrowUp') at = (at + (k === 'ArrowDown' ? 1 : hit.length - 1)) % hit.length, paint(); else if (k === 'Tab' || (k === 'Enter' && !e.shiftKey)) pick(at); else if (k === 'Escape') pop.hidden = true; else return; e.preventDefault(); e.stopImmediatePropagation(); }, { capture: true, signal: sig });
  scan();
  import('./chat-p1b.js').then((m) => m.chatP1b(el, chat, sig)).catch(() => {});
  import('./chat-d1.js').then((m) => m.chatD1(el, chat, sig)).catch((e) => console.warn('chat-d1', e)); /* D-A: Совет в чате, вложения, вспомнить, артефакты 2.0 */
}
