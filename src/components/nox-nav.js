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
    // Шапка: чистая основная строка (лого + меню + STOP) и ВЕРХНИЙ РЯД ИКОНОК (система/утилиты/данные) — больше иконок наверх, низ разгружен.
    // Верх: 8 частых иконок + «Ещё» (popover со сгруппированными подписанными разделами) — раньше ~40 иконок в ряд.
    const MAIN = ['search', 'projects', 'memory', 'notes', 'inbox', 'editor', 'favorites', 'history'];
    const MORE = [['Знания', ['books', 'docs', 'tools', 'world', 'atlas', 'research', 'skills', 'inbox']], ['Разум', ['brain', 'persona', 'evidence', 'constructor', 'training']], ['Студии', ['writer', 'photo', 'video', 'translate', 'legal', 'architect']], ['Система', ['journal', 'dispatcher', 'hw', 'status', 'system', 'pc', 'security', 'events', 'scene', 'effects', 'settings']], ['Ещё', ['release', 'install', 'downloads', 'me']]];
    const sBtn = (id) => { const r = ROUTES.find((x) => x.id === id); return r ? `<wa-button class="nx-btn tb-ib" appearance="plain" size="s" href="#/${r.id}" data-route="${r.id}" ${r.action ? `data-action="${r.action}"` : ''} aria-label="${r.title}" title="${r.title}">${icon(r.icon, 18)}</wa-button>` : ''; };
    const mLink = (id) => { const r = ROUTES.find((x) => x.id === id); return r ? `<a class="d2m-l" href="#/${r.id}" data-route="${r.id}" ${r.action ? `data-action="${r.action}"` : ''}>${icon(r.icon, 18)}<span>${r.label || r.title}</span></a>` : ''; };
    const moreHtml = `<button type="button" class="tb-more" id="tbMoreBtn" popovertarget="tbMore" aria-label="Ещё разделы" aria-haspopup="true">${icon('layout-grid', 18)}<span>Ещё</span></button>
        <div id="tbMore" class="d2m-pop" popover role="region" aria-label="Ещё разделы">${MORE.map(([t, ids]) => `<section class="d2m-grp" aria-label="${t}"><h3>${t}</h3><div class="d2m-gl">${ids.map(mLink).join('')}</div></section>`).join('')}</div>`;
    const SECONDARY = MAIN;
    this.innerHTML = `
      <div class="tb-one">
        <a class="tb-logo" href="#/home" title="Главная"><span class="tb-sun" aria-hidden="true"></span><span class="tb-name">NOX</span></a>
        <nav class="tb-sub" role="navigation" aria-label="Разделы">${SECONDARY.map(sBtn).join('')}${moreHtml}</nav>
        <wa-button class="tb-menu" id="menuBtn" appearance="plain" aria-label="Все разделы"><span slot="start">${icon('menu-2', 18)}</span><span class="sr-only">Меню</span></wa-button>
        <wa-button class="tb-stop" id="stopAll" variant="danger" appearance="filled" size="s" aria-label="STOP — остановить всё (квитанция ≤10 с)"><span slot="start">${icon('player-stop', 15)}</span><span class="nx-lb">STOP</span><span id="stopT" class="stop-t" hidden></span></wa-button>
      </div>
      <wa-drawer id="menuDrawer" label="Все разделы" placement="start" light-dismiss>
        <div class="dr-list">${ROUTES.filter((r) => r.area !== 'logo').map((r) => `<wa-button appearance="plain" href="#/${r.id}" data-route="${r.id}" data-close><span slot="start">${icon(r.icon, 18)}</span>${r.title}</wa-button>`).join('')}</div>
      </wa-drawer>`;
    if (!document.getElementById('d2ux-css')) { const l = document.createElement('link'); l.id = 'd2ux-css'; l.rel = 'stylesheet'; l.href = new URL('../d2ux.css', import.meta.url).href; document.head.append(l); }
    const mb = this.querySelector('#tbMoreBtn'), pop = this.querySelector('#tbMore'), syncMore = () => { const on = !!pop.querySelector('[aria-current="page"]'); mb.toggleAttribute('data-has-active', on); };
    pop.addEventListener('click', (e) => { if (e.target.closest('a')) pop.hidePopover?.(); }); window.addEventListener('hashchange', () => setTimeout(syncMore, 0)); setTimeout(syncMore, 500);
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
    document.addEventListener('nox:stop-done', (e) => { clearInterval(tm); t.hidden = false; t.textContent = e.detail?.ok ? 'остановлено' : 'нечего останавливать'; st.removeAttribute('aria-busy'); setTimeout(() => { t.hidden = true; }, 3000); });
  }
}
export class NoxDock extends HTMLElement {
  connectedCallback() {
    /* P0 DEF-004: пилюля из трёх групп — ядро | «Студии ▾» (popover Web Awesome wa-dropdown на floating-ui, список студий) | сервис. Подпись обычным регистром, не режется.
       Источник — routes.js; кнопка либо ведёт (href), либо открывает палитру/popover — «мёртвых» нет. */
    const CORE = ['chat', 'consilium', 'advisors', 'board'], STUDIOS = ['studios', 'cinema', 'atelier', 'music', 'voice', 'code', 'draw', 'studio'], SERVICE = ['widgets'];
    const byId = (id) => ROUTES.find((r) => r.id === id), cap = (t) => { const x = String(t || '').toLowerCase().replace(/-студия/, '-студия'); return x.charAt(0).toUpperCase() + x.slice(1); };
    const btn = (r) => r ? `<wa-button class="nx-btn dk-btn" appearance="plain" size="s" href="#/${r.id}" data-route="${r.id}" aria-label="${r.title}" title="${r.title}"><span slot="start" class="nx-ic">${icon(r.icon, 20)}</span><span class="nx-lb">${cap(r.label)}</span></wa-button>` : '';
    const st = STUDIOS.map(byId).filter(Boolean);
    this.innerHTML = `<nav class="dk-bar dk-pillbar" aria-label="Нижнее меню — основное"><div class="dk-g">${CORE.map((id) => btn(byId(id))).join('')}</div><span class="dk-sep" aria-hidden="true"></span>
      <wa-dropdown class="dk-studios" placement="top" distance="10"><wa-button slot="trigger" class="nx-btn dk-btn dk-stbtn" appearance="plain" size="s" aria-label="Студии — список"><span slot="start" class="nx-ic">${icon('layout-grid', 20)}</span><span class="nx-lb">Студии ▾</span></wa-button>
        ${st.map((r) => `<wa-dropdown-item value="${r.id}" data-route="${r.id}"><span slot="icon">${icon(r.icon, 18)}</span>${r.id === 'studios' ? 'Все студии' : cap(r.label)}</wa-dropdown-item>`).join('')}</wa-dropdown>
      <span class="dk-sep" aria-hidden="true"></span><div class="dk-g">${SERVICE.map((id) => btn(byId(id))).join('')}</div></nav>`;
    this.querySelector('wa-dropdown').addEventListener('wa-select', (e) => { const v = e.detail?.item?.value; if (v) location.hash = '#/' + v; });
    this.addEventListener('click', (e) => { const a = e.target.closest('[data-action="palette"]'); if (a) { e.preventDefault(); document.dispatchEvent(new CustomEvent('nox:palette')); } });
  }
}
/** подсветка активного раздела (aria-current) */
export function markActive(id) {
  for (const el of document.querySelectorAll('[data-route]')) { el.getAttribute('data-route') === id ? el.setAttribute('aria-current', 'page') : el.removeAttribute('aria-current'); }
  document.querySelector('.dk-stbtn')?.toggleAttribute('data-has-active', ['studios', 'cinema', 'atelier', 'music', 'voice', 'code', 'draw', 'studio'].includes(id));
  document.documentElement.dataset.route = id;
}
customElements.define('nox-topbar', NoxTopbar);
customElements.define('nox-dock', NoxDock);
