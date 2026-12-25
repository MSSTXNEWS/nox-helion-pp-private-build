/* NOX · ds2/ui.js (Дизайнер-1): <nox-seal> печать доверия · <nox-empty> · <nox-daily> «Итоги дня» · loadDs2() (подгрузка corona.css без правки index.html).
   Свой код ≤ тонкого слоя: источник статуса — api.classify (тот же, что у <nox-state>). Ничего не имитирует (PRIN-007). */
import { poll } from '../api.js';

export function loadDs2() {
  if (document.getElementById('ds2-css')) return;
  const l = document.createElement('link'); l.id = 'ds2-css'; l.rel = 'stylesheet'; l.href = new URL('./corona.css', import.meta.url).href; document.head.append(l);
  if (!document.getElementById('ds2-glass-css')) { const g = document.createElement('link'); g.id = 'ds2-glass-css'; g.rel = 'stylesheet'; g.href = new URL('./glass.css', import.meta.url).href; document.head.append(g); }  /* премиум-стекло экранов (после corona.css) */
  document.documentElement.dataset.ds = '2026';
}
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* ---- <nox-seal> SIG-05: ◉ подтверждено (LIVE) · ◎ выведено/ждёт (HOLD) · ◍ частично/сбой (FAIL) · ○ не измерено (OFFLINE, н/д, пунктир) ---- */
const SEAL = {
  LIVE: { g: 'confirmed', c: 'oklch(.62 .16 150)', t: 'подтверждено' }, HOLD: { g: 'derived', c: 'oklch(.54 .14 85)', t: 'ожидает источник (HOLD)' },
  FAIL: { g: 'partial', c: 'oklch(.66 .21 25)', t: 'сбой источника' }, OFFLINE: { g: 'none', c: 'oklch(.6 .01 260)', t: 'нет связи' }, NA: { g: 'none', c: 'oklch(.6 .01 260)', t: 'не измерено (н/д)' } };
const glyph = (g, c, sz) => {
  const r = sz / 2 - 1.2, m = sz / 2;
  if (g === 'confirmed') return `<circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${c}" stroke-width="1.5"/><circle cx="${m}" cy="${m}" r="${r * .5}" fill="${c}"/>`;
  if (g === 'derived') return `<circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${c}" stroke-width="1.5"/><circle cx="${m}" cy="${m}" r="${r * .5}" fill="none" stroke="${c}" stroke-width="1.5"/>`;
  if (g === 'partial') return `<circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${c}" stroke-width="1.5"/><path d="M${m} ${m - r * .55}a${r * .55} ${r * .55} 0 0 1 0 ${r * 1.1}z" fill="${c}"/>`;
  return `<circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${c}" stroke-width="1.5" stroke-dasharray="2.2 2.2"/>`;
};
export class NoxSeal extends HTMLElement {
  static observedAttributes = ['status', 'reason', 'label', 'src', 'every', 'size', 'source', 'text'];
  #stop = null; #r;
  connectedCallback() { this.#r ??= this.attachShadow({ mode: 'open' }); this.#bind(); this.#draw(); }
  disconnectedCallback() { this.#stop?.(); this.#stop = null; }
  attributeChangedCallback(n) { if (!this.#r) return; if (n === 'src' || n === 'every') this.#bind(); this.#draw(); }
  apply(res) { const c = res.cls || res; this.setAttribute('status', c.status); this.setAttribute('reason', c.reason || ''); if (c.source) this.setAttribute('source', c.source); this.setAttribute('ts', String(c.ts || Date.now())); }
  #bind() { this.#stop?.(); this.#stop = null; const s = this.getAttribute('src'); if (s) this.#stop = poll(s, (r) => this.apply(r), parseInt(this.getAttribute('every'), 10) || 20000); }
  #draw() {
    const st = (this.getAttribute('status') || 'NA').toUpperCase(), m = SEAL[st] || SEAL.NA, sz = +this.getAttribute('size') || 16, label = this.getAttribute('label') || '', reason = this.getAttribute('reason') || '', source = this.getAttribute('source') || this.getAttribute('src') || 'источник не указан';
    this.setAttribute('role', 'img'); this.setAttribute('aria-label', `${label ? label + ': ' : ''}${m.t}${reason ? ', ' + reason : ''}; источник ${source}`); this.title = `${m.t}${reason ? ' — ' + reason : ''} · ${source}`;
    this.#r.innerHTML = `<style>:host{display:inline-flex;align-items:center;gap:6px;vertical-align:middle;font:500 12px var(--nox-font-body,sans-serif);color:var(--nox-text-dim,#aaa)}svg{flex:none;transition:filter .24s}:host([status="LIVE"]) svg{filter:drop-shadow(0 0 3px ${SEAL.LIVE.c})}</style><svg width="${sz}" height="${sz}" viewBox="0 0 ${sz} ${sz}" aria-hidden="true">${glyph(m.g, m.c, sz)}</svg>${label ? `<span>${esc(label)}</span>` : ''}${this.hasAttribute('text') ? `<span style="font:600 11px var(--nox-font-mono,monospace);letter-spacing:.08em;color:${m.c}">${st === 'NA' ? 'н/д' : st}</span>` : ''}`;
  }
}
if (!customElements.get('nox-seal')) customElements.define('nox-seal', NoxSeal);

/* ---- <nox-empty title hint cta href> SIG-09 ---- */
export class NoxEmpty extends HTMLElement {
  connectedCallback() {
    const t = this.getAttribute('title') || 'Здесь пока пусто', h = (this.getAttribute('hint') || '').slice(0, 80), cta = this.getAttribute('cta'), href = this.getAttribute('href');
    this.innerHTML = `<span class="em-o" aria-hidden="true"></span><b>${esc(t)}</b>${h ? `<span>${esc(h)}</span>` : ''}${cta ? `<a class="em-b hm-b" href="${esc(href || '#/chat')}">${esc(cta)}</a>` : ''}`;
  }
}
if (!customElements.get('nox-empty')) customElements.define('nox-empty', NoxEmpty);

/* ---- <nox-daily> «Итоги дня» SIG-07: только локальные факты этого браузера за сегодня; пусто = ОДНА карточка. Серверный ledger_tail — HOLD (карточка-пометка). ---- */
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const today0 = () => { const d = new Date(); d.setHours(0, 0, 0, 0); return d.getTime(); };
const tsOf = (o) => +(o && (o.ts ?? o.updated ?? o.t ?? o.created ?? o.at)) || 0;
export function dayFacts() {
  const t0 = today0(), out = [];
  const th = J('nox.chat.threads', []).filter((t) => tsOf(t) >= t0 && t.title !== 'Новый диалог').length; if (th) out.push([th, 'диалогов сегодня', '#/chat']);
  const nt = J('nox.notes', []).filter((n) => tsOf(n) >= t0).length; if (nt) out.push([nt, 'заметок сегодня', '#/notes']);
  const jr = J('nox.journal', []).filter((e) => tsOf(e) >= t0).length; if (jr) out.push([jr, 'записей журнала', '#/journal']);
  return out;
}
export class NoxDaily extends HTMLElement {
  #io;
  connectedCallback() {
    const f = dayFacts();
    const cards = f.length ? f.map(([n, t, h]) => `<a class="dl-c" href="${h}" style="text-decoration:none;color:inherit"><span class="hud-l">сегодня · локально</span><span><span class="dl-n">${n}</span><br><span class="dl-t">${t}</span></span></a>`).join('')
      : `<div class="dl-c empty"><span class="hud-l">сегодня</span><span><span class="dl-n">—</span><br><span class="dl-t">ничего значимого за сегодня</span></span></div>`;
    this.innerHTML = `<div class="dl-row" role="list" aria-label="Итоги дня">${cards}</div>`;
    this.querySelectorAll('.dl-c').forEach((c) => c.setAttribute('role', 'listitem'));
    this.#io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.dataset.in = ''; this.#io.unobserve(e.target); } }), { threshold: .9 });
    this.querySelectorAll('.dl-c').forEach((c) => this.#io.observe(c));
  }
  disconnectedCallback() { this.#io?.disconnect(); }
}
if (!customElements.get('nox-daily')) customElements.define('nox-daily', NoxDaily);
