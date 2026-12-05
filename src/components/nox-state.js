/* <nox-state> · честный статус источника данных: LIVE / HOLD / OFFLINE / FAIL / н/д.
   Тонкая обёртка над Web Awesome (wa-badge + wa-tooltip). Никакого «зелёного по умолчанию»:
   без валидного status показывается «н/д». Статус берётся из тела ответа через api.classify (см. api.js).
   Использование:
     <nox-state status="HOLD" reason="нет бэкенда" source="/v7/state/mood_ui"></nox-state>
     <nox-state src="/v7/health" every="15000"></nox-state>     — сам опрашивает и классифицирует ответ
     el.apply(result)  — принять результат api.call()/classify(). */
import { STATUS, poll } from '../api.js';
import { human } from '../humanize.js';
// shadow DOM не сканируется автозагрузчиком Web Awesome → подключаем нужные компоненты явно
import '../../vendor/webawesome/components/badge/badge.js';
import '../../vendor/webawesome/components/tooltip/tooltip.js';

const META = {
  LIVE:    { label: 'LIVE',    variant: 'success', hint: 'Источник отвечает, данные получены' },
  HOLD:    { label: 'НЕТ ДАННЫХ', code: 'HOLD', variant: 'neutral', nodata: 1, hint: 'Источник отключён или данных ещё нет (статус HOLD)' },
  OFFLINE: { label: 'OFFLINE', variant: 'neutral', hint: 'Нет связи с источником' },
  FAIL:    { label: 'FAIL',    variant: 'danger',  hint: 'Источник вернул ошибку' },
  NA:      { label: 'НЕТ ДАННЫХ', code: 'н/д', variant: 'neutral', nodata: 1, hint: 'Нет данных' }
};
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let uid = 0;

export class NoxState extends HTMLElement {
  static observedAttributes = ['status', 'reason', 'source', 'ts', 'ms', 'label', 'src', 'every', 'compact'];
  #stop = null; #id = 'ns' + (++uid); #r;
  connectedCallback() { this.#r ??= this.attachShadow({ mode: 'open' }); this.#render(); this.#bindSrc(); }
  disconnectedCallback() { this.#stop?.(); this.#stop = null; }
  attributeChangedCallback(n) { if (!this.#r) return; if (n === 'src' || n === 'every') this.#bindSrc(); this.#render(); }
  /** принять результат api.call() либо объект classify() */
  apply(res) {
    const c = res.cls || res;
    this.setAttribute('status', c.status); this.setAttribute('reason', c.reason || '');
    if (c.source) this.setAttribute('source', c.source);
    this.setAttribute('ts', String(c.ts || Date.now())); if (c.ms != null) this.setAttribute('ms', String(c.ms));
    this.dispatchEvent(new CustomEvent('nox-state-change', { detail: c, bubbles: true, composed: true }));
  }
  get status() { const s = (this.getAttribute('status') || '').toUpperCase(); return META[s] ? s : 'NA'; }
  #bindSrc() {
    this.#stop?.(); this.#stop = null; const src = this.getAttribute('src'); if (!src) return;
    this.#stop = poll(src, (r) => this.apply(r), parseInt(this.getAttribute('every'), 10) || 15000);
  }
  #render() {
    const s = this.status, m = META[s], reason = this.getAttribute('reason') || '', source = this.getAttribute('source') || this.getAttribute('src') || '';
    const ts = +this.getAttribute('ts') || 0, ms = this.getAttribute('ms'), label = this.getAttribute('label');
    const when = ts ? new Date(ts).toLocaleTimeString('ru-RU') : 'ещё не проверялось';
    const tip = `<b>${m.code ? esc(m.code) + ' · ' : ''}${m.label}</b> — ${m.hint}` + (reason ? `<br>причина: ${esc(human(reason))}<br><small>техн.: ${esc(reason)}</small>` : '') + `<br>источник: ${esc(source) || 'не указан'}<br>проверено: ${when}` + (ms ? ` · ${esc(ms)} мс` : '');
    this.setAttribute('role', 'status'); this.setAttribute('aria-label', `${label ? label + ': ' : ''}${m.label}${reason ? ', ' + human(reason) : ''}`);
    this.#r.innerHTML = `<style>:host{display:inline-flex;align-items:center;gap:.4em;vertical-align:middle;font:600 11px/1 var(--nox-font-mono,monospace);letter-spacing:.06em}
      wa-badge{--pulse-color:currentColor}.l{color:var(--nox-text-dim,#aaa);font-weight:500;letter-spacing:0;font-family:var(--nox-font-body,sans-serif);font-size:12px}
      wa-tooltip{--max-width:280px}
      wa-badge.nd{--background-color:transparent;color:var(--nox-text-dim-ink,var(--nox-text-dim,#aaa));border:1px dashed var(--nox-line-strong,#777);font-weight:600;letter-spacing:.05em;font-size:10.5px;gap:.35em}.nd-i{flex:none;opacity:.9}
      ${label && !this.hasAttribute('compact') ? `<span class="l">${esc(label)}</span>` : ''}
      <wa-badge id="${this.#id}" variant="${m.variant}" appearance="outlined" pill tabindex="0" class="${m.nodata ? 'nd' : ''}">${m.nodata ? '<svg class="nd-i" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16.5v.01"/></svg>' : ''}${m.label}</wa-badge>
      <wa-tooltip for="${this.#id}">${tip}</wa-tooltip>`;
  }
}
customElements.define('nox-state', NoxState);
export { STATUS };
