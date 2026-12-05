/* <nox-topbar> и <nox-dock> · навигация. Linear-принцип «тише»: пока не наведён/не активен — приглушены, без рамок;
   активный раздел — тонкая линия акцента; подписи у утилит — в tooltip. Всё на Web Awesome (wa-button, wa-tooltip, wa-drawer).
   Верх: 4 + 3 | лого | 5 + 4 (группы L1 L2 · R1 R2 из MAP.md; см. BUILD_LOG «допущения»). Низ: пилюля, 2 ряда (6 + 5).
   Источник правды — routes.js; кнопка либо ведёт (href="#/id"), либо открывает палитру (action) — «мёртвых» кнопок нет. */
import { ROUTES } from '../routes.js';
import { icon } from '../icons.js';

const link = (r, { label = true, size = 's' } = {}) =>
  `<wa-button class="nx-btn" appearance="plain" size="${size}" href="#/${r.id}" data-route="${r.id}" ${r.action ? `data-action="${r.action}"` : ''} aria-label="${r.title}" title="${r.title}">` +
  `<span slot="start" class="nx-ic">${icon(r.icon, 18)}</span>${label ? `<span class="nx-lb">${r.label}</span>` : ''}</wa-button>`;
const tip = (r) => `<wa-tooltip for="tt-${r.id}" placement="bottom">${r.title}</wa-tooltip>`;

export class NoxTopbar extends HTMLElement {
  connectedCallback() {
    this.setAttribute("role", "banner");
    const g = (k) => ROUTES.filter((r) => r.grp === k);
    const iconBtn = (r) => `<span class="nx-i" id="tt-${r.id}">${link(r, { label: false })}</span>${tip(r)}`;
    this.innerHTML = `
      <div class="tb-side tb-left" role="navigation" aria-label="Верхнее меню, левая часть">
        <div class="tb-grp tb-text">${g('L1').map((r) => link(r)).join('')}</div>
        <div class="tb-grp tb-ico">${g('L2').map(iconBtn).join('')}</div>
      </div>
      <a class="tb-logo" href="#/home" title="Главная">
        <span class="tb-sun" aria-hidden="true"></span><span class="tb-name">NOX&nbsp;HELION</span>
      </a>
      <div class="tb-side tb-right" role="navigation" aria-label="Верхнее меню, правая часть">
        <div class="tb-grp tb-ico">${g('R1').map(iconBtn).join('')}</div>
        <div class="tb-grp tb-text">${g('R2').map((r) => link(r)).join('')}</div>
        <wa-button class="tb-stop" id="stopAll" variant="danger" appearance="filled" size="s" aria-label="STOP — остановить всё (квитанция ≤10 с)">
          <span slot="start">${icon('player-stop', 16)}</span><span class="nx-lb">STOP</span><span id="stopT" class="stop-t" hidden></span></wa-button>
      </div>
      <wa-button class="tb-menu" id="menuBtn" appearance="plain" aria-label="Меню"><span slot="start">${icon('menu-2', 22)}</span><span class="sr-only">Меню</span></wa-button>
      <wa-drawer id="menuDrawer" label="Разделы" placement="start" light-dismiss>
        <div class="dr-list">${ROUTES.filter((r) => r.area === 'top').map((r) => `<wa-button appearance="plain" href="#/${r.id}" data-route="${r.id}" data-close><span slot="start">${icon(r.icon, 18)}</span>${r.title}</wa-button>`).join('')}</div>
      </wa-drawer>`;
    const dr = this.querySelector('#menuDrawer');
    this.querySelector('#menuBtn').addEventListener('click', () => { dr.open = true; });
    dr.addEventListener('click', (e) => { if (e.target.closest('[data-close]')) dr.open = false; });
    this.addEventListener('click', (e) => { const a = e.target.closest('[data-action="palette"]'); if (a) { e.preventDefault(); document.dispatchEvent(new CustomEvent('nox:palette')); } });
    // глобальный STOP: событие для чата и др.; видимый обратный отсчёт ≤10 с (канон §2, фишка 18). Квитанцию подтверждает исполнитель (чат) через nox:stop-done.
    const st = this.querySelector('#stopAll'), t = this.querySelector('#stopT'); let tm = null, left = 0;
    st.addEventListener('click', () => {
      left = 10; t.hidden = false; t.textContent = left + ' с'; st.setAttribute('aria-busy', 'true');
      document.dispatchEvent(new CustomEvent('nox:stop'));
      clearInterval(tm); tm = setInterval(() => { left--; t.textContent = left + ' с'; if (left <= 0) { clearInterval(tm); t.textContent = 'нет квитанции'; st.removeAttribute('aria-busy'); document.dispatchEvent(new CustomEvent('nox:stop-timeout')); setTimeout(() => { t.hidden = true; }, 4000); } }, 1000);
    });
    document.addEventListener('nox:stop-done', (e) => { clearInterval(tm); t.hidden = false; t.textContent = e.detail?.ok ? 'остановлено' : (e.detail?.reason || 'нет подтверждения остановки'); st.removeAttribute('aria-busy'); setTimeout(() => { t.hidden = true; }, 3000); });
  }
}
export class NoxDock extends HTMLElement {
  connectedCallback() {
    const rows = [1, 2].map((n) => `<div class="dk-row">${ROUTES.filter((r) => r.area === 'dock' && r.row === n).map((r) =>
      `<wa-button class="nx-btn dk-btn" appearance="plain" size="s" href="#/${r.id}" data-route="${r.id}" aria-label="${r.title}"><span slot="start" class="nx-ic">${icon(r.icon, 20)}</span><span class="nx-lb">${r.label}</span></wa-button>`).join('')}</div>`).join('');
    this.innerHTML = `<nav class="dk-pill" aria-label="Нижнее меню">${rows}</nav>`;
  }
}
/** подсветка активного раздела (aria-current) */
export function markActive(id) {
  for (const el of document.querySelectorAll('[data-route]')) { el.getAttribute('data-route') === id ? el.setAttribute('aria-current', 'page') : el.removeAttribute('aria-current'); }
  document.documentElement.dataset.route = id;
}
customElements.define('nox-topbar', NoxTopbar);
customElements.define('nox-dock', NoxDock);
