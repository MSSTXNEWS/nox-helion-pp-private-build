/* NOX · визуальные реакции ядра на состояние (без scene.js). Только классы на <body>:
   core-idle ← nox:idle, снимается на nox:active; core-think ← nox-chat.busy (реальный ход). Ничего не имитирует. */
const b = document.body, set = (c, on) => b.classList.toggle(c, !!on);
addEventListener('nox:idle', () => set('core-idle', true));
addEventListener('nox:active', () => set('core-idle', false));
document.addEventListener('nox:idle', () => set('core-idle', true));
document.addEventListener('nox:active', () => set('core-idle', false));
const watch = () => { const c = document.querySelector('nox-chat'); if (!c) return false; const f = () => set('core-think', c.classList.contains('busy')); f(); new MutationObserver(f).observe(c, { attributes: true, attributeFilter: ['class'] }); return true; };
if (!watch()) { const mo = new MutationObserver(() => { if (watch()) mo.disconnect(); }); mo.observe(document.body, { childList: true, subtree: true }); }
