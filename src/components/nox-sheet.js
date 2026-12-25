/* NOX · <nox-sheet> — общий bottom-sheet (§9.3 М5). Тонкая обёртка над Web Awesome <wa-drawer placement="bottom"> (MIT, vendor/webawesome): адаптер, не самопис.
   Атрибуты: label, snap="half|full" (50 / 92 dvh). Методы: show(), hide(). События: sheet-show, sheet-hide.
   Ручка: тап — half↔full, свайп вверх — full, свайп вниз — half→закрыть. Модальный (top-layer): «peek 96 px» из ТЗ заменён кнопкой-пилюлей на странице (ограничение wa-drawer).
   Контент (дети) переносится в тело листа как есть — обработчики, привязанные к узлам, сохраняются (так инспекторы студий переезжают в лист без перерисовки). */
const SNAP = { half: '52dvh', full: '92dvh' };
export class NoxSheet extends HTMLElement {
  connectedCallback() {
    if (this._d) return;
    const kids = [...this.childNodes], d = this._d = document.createElement('wa-drawer');
    d.setAttribute('placement', 'bottom'); d.setAttribute('without-header', ''); d.setAttribute('light-dismiss', ''); d.className = 'ns-d';
    d.innerHTML = `<div class="ns-head"><button type="button" class="ns-grip" aria-label="Размер листа: тап — шире/уже, свайп вниз — закрыть"><i></i></button><b class="ns-t"></b><button type="button" class="ns-x" aria-label="Закрыть">✕</button></div><div class="ns-body"></div>`;
    this._b = d.querySelector('.ns-body'); this._b.append(...kids); this.append(d);
    this.snap = this.getAttribute('snap') || 'half'; this._lab();
    const g = d.querySelector('.ns-grip'); let y0 = null;
    g.addEventListener('pointerdown', (e) => { y0 = e.clientY; g.setPointerCapture(e.pointerId); });
    g.addEventListener('pointerup', (e) => { if (y0 === null) return; const dy = e.clientY - y0; y0 = null;
      if (Math.abs(dy) < 8) this.snap = this.snap === 'half' ? 'full' : 'half'; else if (dy < 0) this.snap = 'full'; else if (this.snap === 'full') this.snap = 'half'; else return this.hide(); });
    d.querySelector('.ns-x').addEventListener('click', () => this.hide());
    d.addEventListener('wa-hide', (e) => { if (e.target === d) this.dispatchEvent(new CustomEvent('sheet-hide')); });
    d.addEventListener('wa-show', (e) => { if (e.target === d) this.dispatchEvent(new CustomEvent('sheet-show')); });
  }
  static get observedAttributes() { return ['label']; }
  attributeChangedCallback() { this._lab(); }
  _lab() { const t = this.querySelector('.ns-t'); if (t) t.textContent = this.getAttribute('label') || ''; }
  get body() { return this._b; }
  get snap() { return this._s; } set snap(v) { this._s = SNAP[v] ? v : 'half'; this._d?.style.setProperty('--size', SNAP[this._s]); this._d?.setAttribute('data-snap', this._s); }
  get open() { return !!this._d?.open; }
  show() { this.connectedCallback(); this._d.open = true; }
  hide() { if (this._d) this._d.open = false; }
}
if (!customElements.get('nox-sheet')) customElements.define('nox-sheet', NoxSheet);
