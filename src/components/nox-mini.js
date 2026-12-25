/* NOX · мини-чат (пакет §2.4): на всех страницах, кроме «Резонанса». Тот же conversation_id, что у большого чата (localStorage nox.wow.cur).
   Протокол — тот же /api/turn (api.js::streamTurn); нет сервера → честный OFFLINE/HOLD в ленте. Готовое: Web Awesome (drawer-подобная панель на wa-card/wa-input/wa-button), marked + DOMPurify. */
import { marked } from '../../vendor/marked.esm.js';
import './nox-suggest.js';
import DOMPurify from '../../vendor/purify.es.mjs';
import { streamTurn, stopTurn } from '../api.js';
import { icon } from '../icons.js';
const md = (t) => DOMPurify.sanitize(marked.parse(t || ''), { USE_PROFILES: { html: true } });
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const cid = () => { try { return localStorage.getItem('nox.wow.cur') || (localStorage.setItem('nox.wow.cur', 'mini-' + Date.now().toString(36)), localStorage.getItem('nox.wow.cur')); } catch { return 'mini-' + Date.now().toString(36); } };

/** Монтирует ленту+ввод в host. opts.toTask(text) — кнопка «в задачу» у ответа (необязательно). Возвращает cleanup. */
export function mountMini(host, opts = {}) {
  host.innerHTML = `<div class="mn-log" aria-live="polite"></div><nox-suggest for=".mn-q" mode="mini"></nox-suggest><div class="mn-in"><wa-input class="mn-q" size="s" placeholder="Спросить НОКС…" style="flex:1" with-clear></wa-input><wa-button class="mn-send" size="s" variant="brand" aria-label="Отправить"><span slot="start">${icon('send', 16)}</span></wa-button><wa-button class="mn-stop" size="s" appearance="outlined" disabled aria-label="Стоп"><span slot="start">${icon('player-stop', 14)}</span></wa-button></div>`;
  const log = host.querySelector('.mn-log'), q = host.querySelector('.mn-q'), stopB = host.querySelector('.mn-stop'); let ac = null, turn = '';
  const msg = (c, h) => { const d = document.createElement('div'); d.className = 'mm ' + c; d.innerHTML = h; log.append(d); log.scrollTop = 1e9; return d; };
  async function send() {
    const v = (q.value || '').trim(); if (!v || ac) return; q.value = ''; msg('u', esc(v)); const b = msg('n', '<span class="dim">…</span>'); let acc = '';
    ac = new AbortController(); stopB.disabled = false; document.dispatchEvent(new CustomEvent('nox:typing'));
    try { await streamTurn({ cid: cid(), message: v, mode: 'auto', signal: ac.signal, onMeta: (f) => { turn = f.turn_id || turn; }, onDelta: (t) => { acc += t; b.innerHTML = md(acc); log.scrollTop = 1e9; } }); b._text = acc; if (acc && opts.toTask) b.insertAdjacentHTML('beforeend', `<wa-button size="s" appearance="plain" data-totask>${icon('wand', 14)} в задачу</wa-button>`); }
    catch (e) { if (e.name !== 'AbortError') b.innerHTML = `<nox-state status="${[404, 405, 501, 503].includes(e.http) ? 'HOLD' : 'OFFLINE'}" reason="${esc(e.message)}" source="/api/turn" compact></nox-state> НОКС недоступен: ${esc(e.message)}`; else b.insertAdjacentHTML('beforeend', ' <span class="dim">· остановлено</span>'); }
    ac = null; stopB.disabled = true;
  }
  host.querySelector('.mn-send').addEventListener('click', send); q.addEventListener('keydown', (e) => { if (e.key === 'Enter') send(); });
  stopB.addEventListener('click', () => { ac?.abort(); stopTurn(cid(), turn); });
  log.addEventListener('click', (e) => { const t = e.target.closest('[data-totask]'); if (t) opts.toTask?.(t.closest('.mm')._text || ''); });
  const onStop = () => ac?.abort(); document.addEventListener('nox:stop', onStop);
  return () => { ac?.abort(); document.removeEventListener('nox:stop', onStop); };
}

/** <nox-mini>: плавающая кнопка + панель; скрыта на странице чата (CSS по data-route) */
export class NoxMini extends HTMLElement {
  connectedCallback() {
    this.setAttribute("role", "complementary"); this.setAttribute("aria-label", "Мини-чат");
    this.innerHTML = `<wa-button class="mn-fab" variant="brand" size="m" aria-label="Мини-чат НОКС" aria-expanded="false" title="Мини-чат НОКС"><span slot="start">${icon('message-chatbot', 20)}</span><span class="mn-fab-t">НОКС</span></wa-button>
      <section class="mn-panel panel" hidden aria-label="Мини-чат НОКС"><header><b>Мини-чат НОКС</b><span class="dim mono">диалог как в «Резонансе»</span><span style="flex:1"></span><wa-button class="mn-x" appearance="plain" size="s" aria-label="Свернуть"><span slot="start">${icon('x', 16)}</span><span class="sr-only">Свернуть</span></wa-button></header><div class="mn-host"></div></section>`;
    const fab = this.querySelector('.mn-fab'), pan = this.querySelector('.mn-panel'); let clean = null;
    const set = (open) => { const was = !pan.hidden; pan.hidden = !open; if (was && !open) setTimeout(() => fab.focus(), 0); fab.setAttribute('aria-expanded', open); if (open && !clean) clean = mountMini(this.querySelector('.mn-host')); if (open) setTimeout(() => pan.querySelector('.mn-q')?.focus(), 80); };
    fab.addEventListener('click', () => set(pan.hidden)); this.querySelector('.mn-x').addEventListener('click', () => set(false));
    addEventListener('keydown', (e) => { if (e.key === 'Escape' && !pan.hidden && pan.contains(document.activeElement)) set(false); });
  }
}
customElements.define('nox-mini', NoxMini);
