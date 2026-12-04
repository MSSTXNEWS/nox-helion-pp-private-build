/* <nox-topbar> и <nox-dock> · навигация. Linear-принцип «тише»: пока не наведён/не активен — приглушены, без рамок;
   активный раздел — тонкая линия акцента; подписи у утилит — в tooltip. Всё на Web Awesome (wa-button, wa-tooltip, wa-drawer).
   Верх: 4 + 3 | лого | 5 + 4 (группы L1 L2 · R1 R2 из MAP.md; см. BUILD_LOG «допущения»). Низ: пилюля, 2 ряда (6 + 5).
   Источник правды — routes.js; кнопка либо ведёт (href="#/id"), либо открывает палитру (action) — «мёртвых» кнопок нет. */
import { ROUTES } from '../routes.js';
import { icon } from '../icons.js';

/* группы листа разделов (мобильный: плитки, не россыпь иконок) */
export const SHEET_GROUPS = [
  ['main', 'Главное', ['home', 'chat', 'board', 'worldboard', 'news', 'constructor', 'widgets', 'editor', 'notes']],
  ['ai', 'ИИ', ['consilium', 'advisors', 'brain', 'persona', 'code', 'tools', 'docs', 'studio']],
  ['media', 'Медиа', ['cinema', 'atelier', 'music', 'voice', 'books', 'draw', 'effects']],
  ['svc', 'Сервисы', ['dispatcher', 'hw', 'status', 'system', 'install', 'downloads', 'training', 'memory', 'pc', 'security', 'evidence', 'release']],
  ['me', 'Личное', ['me', 'favorites', 'events', 'journal', 'projects', 'history', 'world', 'atlas', 'scene', 'settings']]
];
const grpOf = (id) => (SHEET_GROUPS.find((g) => g[2].includes(id)) || [])[0];
const link = (r, { label = true, size = 's' } = {}) =>
  `<wa-button class="nx-btn" appearance="plain" size="${size}" href="#/${r.id}" data-route="${r.id}" ${r.action ? `data-action="${r.action}"` : ''}>` +
  `<span slot="start" class="nx-ic" aria-hidden="true">${icon(r.icon, 18)}</span><span class="sr-only">${r.title}</span>${label ? `<span class="nx-lb" aria-hidden="true">${r.label}</span>` : ''}</wa-button>`;
const tipBtn = (r, o) => `<span class="nx-i" id="tt-${r.id}">${link(r, o)}</span><wa-tooltip for="tt-${r.id}" placement="bottom">${r.title}</wa-tooltip>`;

/* общий лист разделов: wa-drawer снизу, чипы-группы (снап-скролл) + плитки */
function openSheet(group = 'main') {
  let dr = document.getElementById('noxSheet');
  if (!dr) {
    dr = document.createElement('wa-drawer'); dr.id = 'noxSheet'; dr.setAttribute('placement', 'bottom'); dr.setAttribute('label', 'Разделы'); dr.setAttribute('light-dismiss', '');
    dr.innerHTML = `<div class="sh-tabs" role="tablist" aria-label="Группы разделов">${SHEET_GROUPS.map(([k, t]) => `<button type="button" role="tab" class="sh-tab" data-g="${k}" id="shT-${k}" aria-controls="shP">${t}</button>`).join('')}</div><div class="sh-grid" id="shP" role="tabpanel"></div>`;
    document.body.append(dr);
    const draw = (g) => {
      dr.querySelectorAll('.sh-tab').forEach((b) => { const on = b.dataset.g === g; b.setAttribute('aria-selected', String(on)); b.tabIndex = on ? 0 : -1; });
      dr.querySelector('#shP').setAttribute('aria-labelledby', 'shT-' + g);
      dr.querySelector('#shP').innerHTML = (SHEET_GROUPS.find((x) => x[0] === g)?.[2] || []).map((id) => ROUTES.find((r) => r.id === id)).filter(Boolean).map((r) =>
        `<a class="sh-tile" href="#/${r.id}" data-route="${r.id}" data-close><span class="sh-ic">${icon(r.icon, 24)}</span><span class="sh-lb">${r.label.length > 10 ? r.title.split(' (')[0] : r.label}</span></a>`).join('');
    };
    dr.draw = draw;
    dr.addEventListener('click', (e) => { const t = e.target.closest('.sh-tab'); if (t) return draw(t.dataset.g); if (e.target.closest('[data-close]')) dr.open = false; });
    dr.addEventListener('keydown', (e) => { const t = e.target.closest('.sh-tab'); if (!t || !['ArrowRight', 'ArrowLeft'].includes(e.key)) return; const tabs = [...dr.querySelectorAll('.sh-tab')], n = tabs[(tabs.indexOf(t) + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]; n.focus(); draw(n.dataset.g); });
  }
  dr.draw(group); dr.open = true; markActive(document.documentElement.dataset.route);
}
document.addEventListener('nox:sheet', (e) => openSheet(e.detail?.group));

export class NoxTopbar extends HTMLElement {
  connectedCallback() {
    this.setAttribute("role", "banner");
    const g = (k) => ROUTES.filter((r) => r.grp === k);
    this.innerHTML = `
      <div class="tb-side tb-left" role="navigation" aria-label="Верхнее меню, левая часть">
        <div class="tb-grp tb-text">${g('L1').map((r) => tipBtn(r)).join('')}</div>
        <div class="tb-grp tb-ico">${g('L2').map((r) => tipBtn(r, { label: false })).join('')}</div>
      </div>
      <a class="tb-logo" href="#/home" aria-label="NOX HELION — главная">
        <span class="tb-sun" aria-hidden="true"></span><span class="tb-name">NOX&nbsp;HELION</span>
      </a>
      <div class="tb-side tb-right" role="navigation" aria-label="Верхнее меню, правая часть">
        <div class="tb-grp tb-ico">${g('R1').map((r) => tipBtn(r, { label: false })).join('')}</div>
        <div class="tb-grp tb-text">${g('R2').map((r) => tipBtn(r)).join('')}</div>
        <span id="tt-stop"><wa-button class="tb-stop" id="stopAll" variant="danger" appearance="filled" size="s">
          <span slot="start" aria-hidden="true">${icon('player-stop', 16)}</span><span class="sr-only">STOP — остановить всё, квитанция до 10 секунд</span><span class="nx-lb" aria-hidden="true">STOP</span><span id="stopT" class="stop-t" hidden></span></wa-button></span><wa-tooltip for="tt-stop" placement="bottom">Остановить всё · квитанция ≤10 с</wa-tooltip>
      </div>
      <wa-button class="tb-menu" id="menuBtn" appearance="plain"><span slot="start" aria-hidden="true">${icon('menu-2', 22)}</span><span class="sr-only">Меню разделов</span></wa-button>`;
    this.querySelector('#menuBtn').addEventListener('click', () => openSheet(grpOf(document.documentElement.dataset.route) || 'main'));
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
/* Нижняя навигация. ≥900px: одна пилюля (11 разделов, подписи 11px). <900px: 4 вкладки (Пульт · Чат · ИИ · Сервисы) + центральная кнопка «команды». */
export class NoxDock extends HTMLElement {
  connectedCallback() {
    const d = ROUTES.filter((r) => r.area === 'dock');
    const tab = (id, label, ic, extra = '') => `<a class="mb-tab" href="#/${id}" data-route="${id}" aria-label="${label}" ${extra}><span class="mb-ic">${icon(ic, 24)}</span><span class="mb-lb">${label}</span></a>`;
    const sheetTab = (g, label, ic) => `<button type="button" class="mb-tab" data-sheet="${g}" aria-label="${label}" aria-haspopup="dialog"><span class="mb-ic">${icon(ic, 24)}</span><span class="mb-lb">${label}</span></button>`;
    this.innerHTML = `<nav class="dk-pill" aria-label="Нижнее меню"><div class="dk-row">${d.map((r) =>
      `<wa-button class="nx-btn dk-btn" appearance="plain" size="s" href="#/${r.id}" data-route="${r.id}"><span slot="start" class="nx-ic" aria-hidden="true">${icon(r.icon, 20)}</span><span class="sr-only">${r.title}</span><span class="nx-lb" aria-hidden="true">${r.label}</span></wa-button>`).join('')}</div></nav>
      <nav class="mb-bar" aria-label="Основная навигация">${tab('home', 'Пульт', 'sun')}${tab('chat', 'Чат', 'messages')}
        <button type="button" class="mb-fab" data-action="palette" aria-label="Командное меню и поиск"><span class="mb-fab-ic">${icon('command', 26)}</span></button>
        ${sheetTab('ai', 'ИИ', 'brain')}${sheetTab('svc', 'Сервисы', 'layout-dashboard')}</nav>`;
    this.addEventListener('click', (e) => {
      if (e.target.closest('.mb-fab')) return document.dispatchEvent(new CustomEvent('nox:palette'));
      const s = e.target.closest('[data-sheet]'); if (s) openSheet(s.dataset.sheet);
    });
  }
}
/** подсветка активного раздела (aria-current) */
export function markActive(id) {
  for (const el of document.querySelectorAll('[data-route]')) { el.getAttribute('data-route') === id ? el.setAttribute('aria-current', 'page') : el.removeAttribute('aria-current'); }
  const g = grpOf(id); document.querySelectorAll('.mb-tab[data-sheet]').forEach((b) => (b.dataset.sheet === g ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current')));
  document.documentElement.dataset.route = id;
}
customElements.define('nox-topbar', NoxTopbar);
customElements.define('nox-dock', NoxDock);
