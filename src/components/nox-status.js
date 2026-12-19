/* <nox-status> · честный статус связи с NOX: LIVE / DEGRADED / OFFLINE.
   Опрашивает РЕАЛЬНЫЙ health-эндпоинт через api.js call() (тот же клиент, что у <nox-state>).
   Эндпоинт по умолчанию: /v7/health — найден в /tmp/w9 (src/components/nox-state.js, src/pages/home.js,
   src/pages/section.js: status/hw/dispatcher). Переопределяется атрибутом src.

   Правила (канон §17 R8: LIVE/DEGRADED/OFFLINE только из реальных проб):
   - LIVE      — api.classify() вернул LIVE: HTTP 2xx, тело непустое, не HOLD/FAIL.
   - DEGRADED  — ответ получен, но источник не в норме: HOLD, FAIL, NA (нет данных). Причина — из api.js.
   - OFFLINE   — нет связи, таймаут, 502/504, HTML вместо JSON, исключение. НИКОГДА не зелёный.
   - До первой пробы и при src="" — «не проверялось» (нейтральный). Зелёного по умолчанию нет.
   Значения не выдумываются: ни модели, ни TTFT, ни метрик здесь не рисуется.

   Атрибуты:
     src="/v7/health"   адрес пробы; отсутствует → /v7/health; пустой src="" → не опрашивать (статус «не проверялось»)
     every="15000"      период опроса, мс (минимум 5000)
     timeout="7000"     таймаут одной пробы, мс
     label="Связь"      подпись слева
   События: nox-status-change (detail: {state, reason, source, ts, ms}) на каждую пробу.
   Свойство: el.state — текущее состояние. */
import { call } from '../api.js';

export const DEFAULT_HEALTH_SRC = '/v7/health';
export const STATES = Object.freeze({
  LIVE:     { label: 'LIVE',     hint: 'Эндпоинт ответил, данные получены' },
  DEGRADED: { label: 'DEGRADED', hint: 'Эндпоинт отвечает, но источник не в норме' },
  OFFLINE:  { label: 'OFFLINE',  hint: 'Нет связи или ответ не от NOX' },
  IDLE:     { label: 'не проверялось', hint: 'Проба ещё не выполнялась или эндпоинт не задан' }
});

/** api.classify()-результат (или null) → одно из трёх состояний. Неизвестное и отсутствие ответа = OFFLINE. */
export function toState(cls) {
  if (!cls || typeof cls !== 'object') return 'OFFLINE';
  switch (cls.status) {
    case 'LIVE': return 'LIVE';
    case 'HOLD': case 'FAIL': case 'NA': return 'DEGRADED';
    case 'OFFLINE': return 'OFFLINE';
    default: return 'OFFLINE';
  }
}

/** Одна проба. Исключения не пробрасываются: любой сбой → OFFLINE с причиной. */
export async function probe(src, timeout = 7000) {
  const ts = Date.now();
  try {
    const r = await call(src, { timeout });
    const cls = r.cls || {};
    return { state: toState(cls), reason: cls.reason || '', source: src, ts, ms: r.ms ?? null };
  } catch (e) {
    return { state: 'OFFLINE', reason: 'ошибка пробы: ' + (e && e.message ? e.message : 'неизвестно'), source: src, ts, ms: null };
  }
}

const uid = (() => { let n = 0; return () => 'nst' + (++n); })();

export class NoxStatus extends HTMLElement {
  static get observedAttributes() { return ['src', 'every', 'timeout', 'label']; }
  #root = null; #timer = 0; #seq = 0; #state = 'IDLE'; #reason = 'проба ещё не выполнялась'; #source = ''; #ts = 0; #ms = null; #run = 0;
  #id = uid();

  get state() { return this.#state; }

  connectedCallback() {
    this.#root ??= this.attachShadow({ mode: 'open' });
    this.#buildOnce();
    this.#start();
  }
  disconnectedCallback() { this.#stop(); }
  attributeChangedCallback(name, oldV, newV) {
    if (oldV === newV || !this.isConnected) return;
    if (name === 'src' || name === 'every' || name === 'timeout') this.#start();
    else this.#paint();
  }

  #srcAttr() {
    const a = this.getAttribute('src');
    return a === null ? DEFAULT_HEALTH_SRC : a.trim();
  }
  #every() { return Math.max(5000, parseInt(this.getAttribute('every'), 10) || 15000); }
  #timeout() { return Math.max(1000, parseInt(this.getAttribute('timeout'), 10) || 7000); }

  #start() {
    this.#stop();
    const src = this.#srcAttr();
    if (!src) {
      this.#state = 'IDLE'; this.#reason = 'эндпоинт не задан (src пуст): статус не проверяется';
      this.#source = ''; this.#paint(); return;
    }
    this.#loop(src);
  }
  #stop() { clearTimeout(this.#timer); this.#timer = 0; this.#seq++; }

  async #loop(src) {
    const my = ++this.#seq;
    const tick = async () => {
      if (my !== this.#seq || !this.isConnected) return;
      if (!document.hidden) {
        const r = await probe(src, this.#timeout());
        if (my !== this.#seq || !this.isConnected) return;
        this.#apply(r);
      }
      if (my === this.#seq && this.isConnected) this.#timer = setTimeout(tick, this.#every());
    };
    await tick();
  }

  #apply(r) {
    const changed = r.state !== this.#state;
    this.#state = r.state; this.#reason = r.reason; this.#source = r.source; this.#ts = r.ts; this.#ms = r.ms;
    this.#paint(changed);
    this.dispatchEvent(new CustomEvent('nox-status-change', { detail: { ...r }, bubbles: true, composed: true }));
  }

  #buildOnce() {
    if (this.#root.firstChild) return;
    const st = document.createElement('style');
    st.textContent = `:host{display:inline-flex;align-items:center;gap:.4em;font:600 11px/1 var(--nox-font-mono,monospace);letter-spacing:.06em;vertical-align:middle}
      .l{color:var(--nox-text-dim,#aaa);font:500 12px/1.2 var(--nox-font-body,sans-serif);letter-spacing:0}
      .b{display:inline-flex;align-items:center;gap:.35em;padding:.3em .6em;border:1px solid currentColor;border-radius:999px}
      .b::before{content:"";width:.6em;height:.6em;border-radius:50%;background:currentColor}
      .b[data-s="LIVE"]{color:var(--nox-ok,#2e7d32)}
      .b[data-s="DEGRADED"]{color:var(--nox-warn,#b26a00)}
      .b[data-s="OFFLINE"]{color:var(--nox-bad,#b3261e)}
      .b[data-s="OFFLINE"]::before{background:transparent;border:2px solid currentColor}
      .b[data-s="IDLE"]{color:var(--nox-text-dim,#8a8a8a)}
      .b[data-s="IDLE"]::before{background:transparent;border:1px dashed currentColor}
      .m{color:var(--nox-text-dim,#8a8a8a);font:500 11px/1.2 var(--nox-font-body,sans-serif);letter-spacing:0}
      @media (forced-colors:active){.b{border-color:CanvasText;color:CanvasText}.b::before{background:CanvasText}}`;
    const wrap = document.createElement('span');
    wrap.className = 'w';
    const lab = document.createElement('span'); lab.className = 'l'; lab.hidden = true;
    const badge = document.createElement('span'); badge.className = 'b'; badge.id = this.#id; badge.setAttribute('role', 'status');
    const meta = document.createElement('span'); meta.className = 'm';
    wrap.append(lab, badge);
    this.#root.append(st, wrap, meta);
  }

  #paint(announce = false) {
    if (!this.#root) return;
    const q = (s) => this.#root.querySelector(s);
    const lab = q('.l'), badge = q('.b'), meta = q('.m');
    const label = this.getAttribute('label') || '';
    lab.hidden = !label; lab.textContent = label;
    const info = STATES[this.#state] || STATES.OFFLINE;
    const text = info.label;
    if (badge.dataset.s !== this.#state) badge.dataset.s = this.#state;
    if (badge.textContent !== text) badge.textContent = text;
    const when = this.#ts ? new Date(this.#ts).toLocaleTimeString('ru-RU') : '—';
    const parts = [info.hint];
    if (this.#reason) parts.push('причина: ' + this.#reason);
    if (this.#source) parts.push('источник: ' + this.#source);
    if (this.#ts) parts.push('проверено: ' + when + (this.#ms != null ? ' · ' + this.#ms + ' мс' : ''));
    const full = parts.join(' · ');
    this.setAttribute('aria-label', (label ? label + ': ' : '') + text + (this.#reason ? ', ' + this.#reason : ''));
    this.title = full;
    meta.textContent = this.#state === 'IDLE' ? info.hint : this.#reason;
    if (announce) badge.setAttribute('aria-live', 'polite'); else badge.removeAttribute('aria-live');
  }
}

if (!customElements.get('nox-status')) customElements.define('nox-status', NoxStatus);
