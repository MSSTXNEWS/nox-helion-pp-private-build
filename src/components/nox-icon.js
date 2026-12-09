/* NOX · иконки Phosphor (MIT) — <nox-icon name="chat-circle" weight="thin|duotone" size="24">.
   Контур: currentColor; duotone: второй тон = var(--nox-icon-tone, currentColor) с opacity .2. Активная иконка — цвет задаёт CSS (янтарь + свечение: filter drop-shadow).
   Наборы грузятся лениво ОДНИМ чанком на вес (thin ~ <10 КБ gz, duotone отдельно), только при первой иконке этого веса. Нет имени в наборе -> пустой квадрат не рисуем (честно: data-missing).
   Добавить иконку: tools/build-icons.mjs (список ICONS) -> node tools/build-icons.mjs. JS-API: iconSvg(name, weight) -> строка <svg>. */
const sets = {}, loaders = { thin: () => import('../lib/phosphor-thin.js'), duotone: () => import('../lib/phosphor-duotone.js') };
const load = (w) => (sets[w] ||= loaders[w]().then((m) => m.default));
export async function iconSvg(name, weight = 'thin', size = 24) {
  const w = weight === 'duotone' ? 'duotone' : 'thin', s = (await load(w))[name]; if (!s) return '';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="${size}" height="${size}" fill="currentColor" aria-hidden="true" focusable="false">${s}</svg>`;
}
class NoxIcon extends HTMLElement {
  static observedAttributes = ['name', 'weight', 'size'];
  connectedCallback() { this.setAttribute('aria-hidden', this.hasAttribute('aria-label') || this.hasAttribute('title') ? 'false' : 'true'); this.render(); }
  attributeChangedCallback() { if (this.isConnected) this.render(); }
  async render() {
    const n = this.getAttribute('name'), sz = this.getAttribute('size') || '1.5em', tok = ++this._t;
    const svg = await iconSvg(n, this.getAttribute('weight') || 'thin', sz); if (tok !== this._t) return;
    this.dataset.missing = svg ? '' : n || ''; this.innerHTML = svg;
  }
  _t = 0;
}
if (!customElements.get('nox-icon')) customElements.define('nox-icon', NoxIcon);
export const noxIconCss = 'nox-icon{display:inline-grid;place-items:center;line-height:0;color:inherit;vertical-align:middle}nox-icon svg{width:var(--nox-icon-size,1.5em);height:var(--nox-icon-size,1.5em);display:block}nox-icon svg path[opacity]{fill:var(--nox-icon-tone,currentColor)}';
