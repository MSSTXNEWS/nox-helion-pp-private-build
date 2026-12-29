/* NOX · mobile/shell.js (Дизайнер-1, E-12): tab-bar <760px — Пульт / Чат / орб-центр / ИИ / Сервисы. Десктоп не затрагивается (MZ-05): панель в DOM только на узком экране.
   Орб-центр: тап = чат, long-press 460 мс = радиальное CORE8 (видимая альтернатива — кнопка «Сервисы» и клавиша M). Орб-состояние — из <nox-orb> шапки, не имитируется. */
import { showMenu } from '../canon.js';
import { icon } from '../icons.js';
import { openServices, openAI, installNox } from './services.js';
import { initHeavy } from './heavy.js';
import { initStudioSheets } from './studio-sheet.js';

const TABS = [['home', 'Пульт', 'layout-dashboard', '#/home'], ['chat', 'Чат', 'messages', '#/chat'], null, ['ai', 'ИИ', 'users-group', null], ['menu', 'Сервисы', 'folders', null]];
const V = new URL('../../vendor/', import.meta.url).href, PTR_ROUTES = /^(home|journal|events|dispatcher|status|downloads|history|training)$/;
/* pull-to-refresh (pulltorefreshjs, MIT, vendor/pulltorefresh) — только журнал/события/статус; уважает prefers-reduced-motion */
let ptr = null;
const ptrSync = () => { const id = (location.hash.replace(/^#\/?/, '').split(/[?/]/)[0]) || 'home', on = document.documentElement.dataset.mobile && PTR_ROUTES.test(id) && !matchMedia('(prefers-reduced-motion: reduce)').matches; if (!on) { ptr?.destroy(); ptr = null; return; } if (ptr) return;
  const init = () => { ptr = window.PullToRefresh.init({ mainElement: '#view', triggerElement: '#view', distThreshold: 70, instructionsPullToRefresh: 'Потяните, чтобы обновить', instructionsReleaseToRefresh: 'Отпустите — обновить', instructionsRefreshing: 'Обновляю…', shouldPullToRefresh: () => (document.getElementById('view')?.scrollTop || 0) === 0 && !document.querySelector('nox-sheet wa-drawer[open]'), onRefresh: () => { location.reload(); } }); };
  if (window.PullToRefresh) init(); else { const sc = document.createElement('script'); sc.src = V + 'pulltorefresh/pulltorefresh.min.js'; sc.onload = () => { if (!ptr && document.documentElement.dataset.mobile) init(); }; document.head.append(sc); } };
export function initMobile() {
  initStudioSheets(); initHeavy();
  if (!document.getElementById('mb-css')) { const l = document.createElement('link'); l.id = 'mb-css'; l.rel = 'stylesheet'; l.href = new URL('./mobile.css', import.meta.url).href; document.head.append(l); }
  const mq = matchMedia('(max-width: 759px)'); let bar = null, fabs = null;
  const instSync = () => { const b = fabs?.querySelector('[data-fab="install"]'); if (b) b.hidden = !window.__noxInstall; };
  document.addEventListener('nox:installable', instSync);
  /* ☰ в шапке на мобайле = тот же лист «Сервисы» (группы + поиск), а не плоский список ~55 пунктов (М2) */
  document.addEventListener('click', (e) => { if (bar && e.target.closest?.('#menuBtn')) { e.preventDefault(); e.stopImmediatePropagation(); openServices(); } }, true);
  const mount = () => {
    if (bar) return;
    bar = document.createElement('nav'); bar.className = 'mb-tabs'; bar.setAttribute('aria-label', 'Нижняя навигация');
    bar.innerHTML = TABS.map((t) => t ? `<a class="mb-t" data-tab="${t[0]}" ${t[3] ? `href="${t[3]}"` : 'href="#" role="button"'}><span class="mb-i">${icon(t[2], 22)}</span><span class="mb-l">${t[1]}</span></a>`
      : `<button type="button" class="mb-orb" aria-label="Чат. Удерживайте — меню разделов (CORE8)"><span class="mb-sun" aria-hidden="true"></span></button>`).join('');
    document.body.append(bar); document.documentElement.dataset.mobile = '1';
    const orb = bar.querySelector('.mb-orb'); let tm = 0, long = false;
    orb.addEventListener('pointerdown', () => { long = false; tm = setTimeout(() => { long = true; navigator.vibrate?.(12); showMenu('radial'); }, 460); });
    const end = () => clearTimeout(tm); orb.addEventListener('pointerup', end); orb.addEventListener('pointerleave', end); orb.addEventListener('pointercancel', end);
    orb.addEventListener('click', () => { if (!long) location.hash = '#/chat'; });
    orb.addEventListener('contextmenu', (e) => e.preventDefault());
    bar.querySelector('[data-tab="menu"]').addEventListener('click', (e) => { e.preventDefault(); openServices(); });
    bar.querySelector('[data-tab="ai"]').addEventListener('click', (e) => { e.preventDefault(); openAI(); });
    fabs = document.createElement('div'); fabs.className = 'mb-fabs'; fabs.setAttribute('role', 'group'); fabs.setAttribute('aria-label', 'Быстрые действия');
    fabs.innerHTML = `<button type="button" class="mb-fab" data-fab="palette" aria-label="Палитра команд (поиск)">${icon('search', 22)}</button><button type="button" class="mb-fab" data-fab="capture" aria-label="Входящее — быстрый захват">${icon('plus', 22)}</button><button type="button" class="mb-fab mb-fab-i" data-fab="install" aria-label="Установить NOX" hidden>${icon('package', 22)}</button>`;
    fabs.addEventListener('click', (e) => { const k = e.target.closest('[data-fab]')?.dataset.fab; if (k === 'palette') document.dispatchEvent(new CustomEvent('nox:palette')); else if (k === 'capture') document.dispatchEvent(new CustomEvent('nox:capture')); else if (k === 'install') installNox(); });
    document.body.append(fabs); instSync(); sync(); ptrSync();
  };
  const unmount = () => { bar?.remove(); fabs?.remove(); bar = null; fabs = null; delete document.documentElement.dataset.mobile; delete document.documentElement.dataset.mroute; ptrSync(); };
  const sync = () => { if (!bar) return; const id = (location.hash.replace(/^#\/?/, '').split(/[?/]/)[0]) || 'home'; document.documentElement.dataset.mroute = id; ptrSync(); bar.querySelectorAll('[data-tab]').forEach((a) => a.dataset.tab === id ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')); };
  const ch = () => mq.matches ? mount() : unmount();
  mq.addEventListener('change', ch); addEventListener('hashchange', sync); ch();
}
