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
    /* Порядок по ТЗ И-1.1: назад · домой · лупа · 10 разделов · мини-чат · события · STOP · настройки · профиль. Кружки цветов убраны (владелец 27.12) — темы в настройках. */
    const svg = (d) => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
    const SEC = [['work', 'Работа', 'layout-kanban'], ['mind', 'Интеллект', 'brain'], ['know', 'Знания', 'database'], ['study', 'Обучение', 'school'], ['fun', 'Развлечения', 'movie'], ['people', 'Общение', 'messages'], ['create', 'Творчество', 'palette'], ['biz', 'Бизнес', 'scale'], ['world', 'Мир', 'sun'], ['pc', 'ПК · NOX', 'cpu']];
    const ic = (href, title, inner, cls = '') => `<a class="tb-b ${cls}" href="${href}" title="${title}" aria-label="${title}">${inner}</a>`;
    this.innerHTML = `
      <div class="tb-one">
        <a class="tb-logo" href="#/home" title="Главная"><span class="tb-sun" aria-hidden="true"></span><span class="tb-name">NOX</span></a>
        <button type="button" class="tb-b" data-back title="Назад" aria-label="Назад">${svg('<path d="M19 12H5M11 6l-6 6 6 6"/>')}</button>
        ${ic('#/home', 'Домой', svg('<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>'))}
        <button type="button" class="tb-b" data-action="palette" title="Поиск (Ctrl+K)" aria-label="Поиск">${icon('search', 18)}</button>
        <nav class="tb-sub" aria-label="Разделы">${SEC.map(([k, t, i]) => `<a class="tb-sec" href="#/map/${k}" data-sec="${k}">${icon(i, 17)}<span>${t}</span></a>`).join('')}</nav>
        ${ic('#/map', 'Все страницы', icon('layout-grid', 18))}
        ${ic('#/chat', 'Чат NOX', icon('message-chatbot', 18))}
        <button type="button" class="tb-b" data-notify title="События" aria-label="События">${icon('bell', 18)}</button>
        <button type="button" class="tb-stop" id="stopAll" aria-label="STOP — остановить всё (квитанция ≤10 с)"><i aria-hidden="true"></i><span class="nx-lb">STOP</span><span id="stopT" class="stop-t" hidden></span></button>
        ${ic('#/settings', 'Настройки и темы', icon('settings', 18))}
        ${ic('#/me', 'Профиль', icon('user', 18))}
        <wa-button class="tb-menu" id="menuBtn" appearance="plain" aria-label="Все разделы"><span slot="start">${icon('menu-2', 18)}</span><span class="sr-only">Меню</span></wa-button>
      </div>
      <wa-drawer id="menuDrawer" label="Все разделы" placement="start" light-dismiss>
        <div class="dr-list">${ROUTES.filter((r) => r.area !== 'logo').map((r) => `<wa-button appearance="plain" href="#/${r.id}" data-route="${r.id}" data-close><span slot="start">${icon(r.icon, 18)}</span>${r.title}</wa-button>`).join('')}</div>
      </wa-drawer>`;
    if (!document.getElementById('d2ux-css')) { const l = document.createElement('link'); l.id = 'd2ux-css'; l.rel = 'stylesheet'; l.href = new URL('../d2ux.css', import.meta.url).href; document.head.append(l); }
    this.querySelector('[data-back]').addEventListener('click', () => history.back());
    this.querySelector('[data-notify]').addEventListener('click', () => document.dispatchEvent(new CustomEvent('nox:notify')));
    const secSync = () => { const k = location.hash.startsWith('#/map/') ? location.hash.slice(6) : ''; this.querySelectorAll('[data-sec]').forEach((x) => x.toggleAttribute('data-on', x.dataset.sec === k)); }; addEventListener('hashchange', secSync); secSync();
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
    addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.code === 'Period') { e.preventDefault(); st.click(); } });
    /* состояние кнопки видно и на плавающей копии (.nxs-stop) через атрибут на html */
    new MutationObserver(() => { const m = document.querySelector('.nxs-stop'); if (!m) return; if (t.hidden) delete m.dataset.msg; else m.dataset.msg = t.textContent; }).observe(t, { childList: true, characterData: true, subtree: true, attributes: true });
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
