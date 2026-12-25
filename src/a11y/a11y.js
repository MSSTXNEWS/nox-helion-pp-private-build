/* NOX · DB2: доступность поверх разметки. (1) режим клавиатуры; (2) aria-label для интерактивных без подписи (title/иконка/placeholder);
   (3) role=img для декоративных-но-смысловых canvas без подписи. Не меняет видимое поведение. */
const LAB = 'a[href],button,[role=button],[role=tab],[role=switch],[role=checkbox],input:not([type=hidden]),select,textarea,wa-button,wa-switch,wa-icon-button,wa-checkbox';
const name = (e) => (e.textContent || '').trim() || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.getAttribute('label') || (e.id && document.querySelector(`label[for="${CSS.escape(e.id)}"]`)) || e.closest('label');
function fix(root) {
  root.querySelectorAll?.(LAB).forEach((e) => {
    if (e.dataset.a11y || name(e)) return;
    const t = e.getAttribute('title') || e.getAttribute('placeholder') || e.getAttribute('name') || e.dataset.tip || e.querySelector?.('[name],svg title')?.getAttribute?.('name') || e.getAttribute('data-act') || e.getAttribute('data-ins');
    if (t) { e.setAttribute('aria-label', t); e.dataset.a11y = '1'; }
  });
  root.querySelectorAll?.('canvas:not([aria-label]):not([aria-hidden]):not([role])').forEach((c) => { if (c.id !== 'scene') { c.setAttribute('role', 'img'); c.setAttribute('aria-label', c.getAttribute('title') || c.dataset.label || 'График'); } });
}
let t = 0;
export function initA11y() {
  const d = document.documentElement;
  addEventListener('keydown', (e) => { if (e.key === 'Tab') d.dataset.noxKbd = '1'; }, true);
  addEventListener('pointerdown', () => { delete d.dataset.noxKbd; }, true);
  const run = () => { t = 0; fix(document); };
  new MutationObserver(() => { if (!t) t = setTimeout(run, 250); }).observe(document.body, { childList: true, subtree: true });
  run();
}
