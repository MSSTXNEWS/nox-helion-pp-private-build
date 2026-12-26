/* NOX · общий слой 10+10+10: только поведение, разметку разделов не меняет */
const view = document.getElementById('view'), root = document.documentElement;
const SEL = '.card,.panel,.bd-col,.ph-card';
let n = 0, t = 0, st = 0;
function mark(el) { if (el.dataset.w10) return; el.dataset.w10 = '1'; el.style.setProperty('--i', String(Math.min(n++, 8))); el.classList.add('w10-in'); el.addEventListener('animationend', (e) => e.animationName === 'w10in' && el.classList.remove('w10-in'), { once: true }); clearTimeout(t); t = setTimeout(() => { n = 0; }, 300); }
if (view) new MutationObserver((ms) => { for (const m of ms) for (const x of m.addedNodes) if (x.nodeType === 1) { if (x.matches(SEL)) mark(x); x.querySelectorAll(SEL).forEach(mark); } }).observe(view, { childList: true, subtree: true });
const field = (e) => e.target.matches?.('textarea,[contenteditable="true"],input:not([type=range]):not([type=checkbox]):not([type=radio]):not([type=file])');
addEventListener('focusin', (e) => field(e) && root.classList.add('w10-typing'));
addEventListener('focusout', () => root.classList.remove('w10-typing'));
addEventListener('click', (e) => { const b = e.target.closest?.('button'); if (b && b.textContent.trim().replace(/^[□■]\s*/, '') === 'STOP') { root.classList.add('w10-stop'); clearTimeout(st); st = setTimeout(() => root.classList.remove('w10-stop'), 2500); } }, true);
