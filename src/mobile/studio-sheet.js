/* NOX · mobile/studio-sheet.js (D-B, §9.3 М5/М6/М10): боковые панели студий (aside: Свойства, Список, Промпт, Спек/Тесты/Критик…) на ≤1180 px уезжали под холст.
   Теперь каждая панель — <nox-sheet> (wa-drawer bottom) НА ТОМ ЖЕ МЕСТЕ DOM (узел переезжает внутрь листа, лист остаётся потомком корня студии → делегирование событий и поиск по хосту работают).
   Холст остаётся сверху; снизу — пилюли «Промпт / Свойства…». При >1180 px панели возвращаются на место. Страницы студий не правятся. */
import '../components/nox-sheet.js';
const MQ = matchMedia('(max-width: 1180px)'), ROOTS = '.ws-root, #atRoot, .cd-grid';
let nPan = 0;
const title = (a) => { const t = (a.querySelector('.ws-t, h2, h3')?.textContent || a.getAttribute('aria-label') || '').trim(); return (t.length > 1 ? t : 'Панель ' + (++nPan)).slice(0, 22); };
let bar = null;
function wrap(root) {
  [...root.children].filter((a) => a.tagName === 'ASIDE').forEach((a) => {
    const s = document.createElement('nox-sheet'); s.dataset.studio = '1'; s.setAttribute('label', title(a)); a.replaceWith(s); s.body.append(a); a.classList.add('ns-aside');
  });
}
function unwrap(root) { root.querySelectorAll(':scope > nox-sheet[data-studio]').forEach((s) => { const a = s.body.firstElementChild; if (a) { a.classList.remove('ns-aside'); s.replaceWith(a); } else s.remove(); }); }
function pills() {
  const list = [...document.querySelectorAll('#view nox-sheet[data-studio]')];
  if (!list.length || !MQ.matches) { bar?.remove(); bar = null; delete document.documentElement.dataset.mpills; return; }
  document.documentElement.dataset.mpills = '1';
  if (!bar) { bar = document.createElement('div'); bar.className = 'ns-pills'; bar.setAttribute('role', 'toolbar'); bar.setAttribute('aria-label', 'Инструменты студии'); document.body.append(bar);
    bar.addEventListener('click', (e) => { const b = e.target.closest('[data-i]'); if (b) bar._l[+b.dataset.i].show(); }); }
  bar._l = list; bar.innerHTML = list.map((s, i) => `<button type="button" data-i="${i}" class="ns-pill">${s.getAttribute('label')}</button>`).join('');
}
let t = 0;
export function scan() {
  document.querySelectorAll('#view ' + ROOTS.split(', ').join(', #view ')).forEach((r) => { if (MQ.matches) wrap(r); else unwrap(r); });
  pills();
}
export function initStudioSheets() {
  const view = document.getElementById('view'); if (!view) return;
  new MutationObserver(() => { clearTimeout(t); t = setTimeout(scan, 120); }).observe(view, { childList: true, subtree: true });
  MQ.addEventListener('change', scan); addEventListener('hashchange', () => { document.querySelectorAll('nox-sheet[data-studio]').forEach((s) => s.hide()); }); scan();
}
