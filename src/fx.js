/* NOX · тактильная полировка (канон WEB V29.3 №61–66, 74, 75, 77): магнитный свет без сдвига hitbox, запаздывающие блики стекла,
   световая дорожка навигации, живой фокус, FLIP, последовательное появление карточек, подсказки клавиатуре/мыши.
   Правила: никаких transform на самих кнопках (hitbox не двигается — только CSS-переменные света); reduce-motion/ECO — без запаздывания и анимаций. */
const root = document.documentElement;
const reduce = () => matchMedia('(prefers-reduced-motion: reduce)').matches || root.dataset.noxReduce === '1';
const eco = () => root.dataset.noxQEff === 'eco';
const FX_SEL = 'wa-button,.tile,.panel,.hm-card,.hm-b,.mn-i,.act,.cb-btn,nox-dock a,nox-dock button,nox-dock wa-button,.bd-card';

/* ---- 61/62: свет следует за курсором с запаздыванием; координаты hitbox не меняются ---- */
let target = null, cur = { x: 0, y: 0 }, aim = { x: 0, y: 0 }, raf = 0;
const step = () => { raf = 0; if (!target) return; const k = reduce() || eco() ? 1 : .14; cur.x += (aim.x - cur.x) * k; cur.y += (aim.y - cur.y) * k; target.style.setProperty('--gx', cur.x.toFixed(1) + 'px'); target.style.setProperty('--gy', cur.y.toFixed(1) + 'px'); if (Math.abs(aim.x - cur.x) + Math.abs(aim.y - cur.y) > .4) raf = requestAnimationFrame(step); };
addEventListener('pointermove', (e) => {
  const t = e.target.closest?.(FX_SEL); if (!t) { if (target) { target.style.removeProperty('--mx'); target.style.removeProperty('--my'); target = null; } return; }
  const r = t.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  if (t !== target) { target?.style.removeProperty('--mx'); target = t; cur = { x, y }; }
  aim = { x, y }; t.style.setProperty('--mx', x.toFixed(1) + 'px'); t.style.setProperty('--my', y.toFixed(1) + 'px'); if (!raf) raf = requestAnimationFrame(step);
}, { passive: true });
addEventListener('pointerout', (e) => { if (target && !target.contains(e.relatedTarget)) { target.style.removeProperty('--mx'); target.style.removeProperty('--my'); target = null; } }, { passive: true });

/* ---- 63: световая дорожка между разделами — только после состоявшегося перехода (aria-current перешёл) ---- */
let prevEl = null;
new MutationObserver(() => {
  const now = document.querySelector('[data-route][aria-current="page"]');
  if (now && prevEl && now !== prevEl && prevEl.isConnected && !reduce()) {
    const a = prevEl.getBoundingClientRect(), b = now.getBoundingClientRect(); if (a.width && b.width) {
      let tr = document.getElementById('noxTrail'); if (!tr) { tr = document.createElement('div'); tr.id = 'noxTrail'; tr.setAttribute('aria-hidden', 'true'); document.body.append(tr); }
      tr.dataset.to = now.getAttribute('data-route'); tr.dataset.from = prevEl.getAttribute('data-route');
      const ax = a.left + a.width / 2, ay = a.top + a.height / 2, bx = b.left + b.width / 2, by = b.top + b.height / 2, len = Math.hypot(bx - ax, by - ay), ang = Math.atan2(by - ay, bx - ax) * 180 / Math.PI;
      Object.assign(tr.style, { left: ax + 'px', top: ay + 'px', width: len + 'px', transform: `rotate(${ang}deg)` });
      tr.animate([{ opacity: .9, clipPath: 'inset(0 100% 0 0)' }, { opacity: .9, clipPath: 'inset(0 0 0 0)', offset: .5 }, { opacity: 0, clipPath: 'inset(0 0 0 0)' }], { duration: 650, easing: 'ease-out' });
    }
  } else if (now && now !== prevEl) document.getElementById('noxTrail')?.removeAttribute('data-to');
  prevEl = now || prevEl;
}).observe(document.documentElement, { subtree: true, attributes: true, attributeFilter: ['aria-current'] });

/* ---- 64: живой фокус — подсвечен ровно один объект (фокус клавиатурой или указателем) ---- */
const OBJ = '.panel,.hm-card,.tile,.bd-card,.msg,.th,.cmd,.tpl,[data-obj]';
let act = null; const setAct = (el) => { if (act === el) return; act?.classList.remove('fx-active'); act = el; act?.classList.add('fx-active'); root.dataset.noxActive = el ? (el.dataset.id || el.id || el.className.split(' ')[0]) : ''; };
addEventListener('focusin', (e) => setAct(e.target.closest?.(OBJ) || null), true);
addEventListener('pointerdown', (e) => setAct(e.target.closest?.(OBJ) || null), true);

/* ---- 75: последовательное появление карточек (порядок = порядок DOM; reduce → без анимации) ---- */
export function stagger(scope = document) {
  scope.querySelectorAll('.tiles,.hm-grid,.th-list,.mat-grid').forEach((p) => { [...p.children].slice(0, 24).forEach((c, i) => { c.style.setProperty('--i', i); c.classList.add('fx-in'); }); });
}
document.addEventListener('nox:route-ready', () => stagger(document.getElementById('view') || document));

/* ---- 65: FLIP — перестановка блоков без потери порядка модели данных и фокуса ---- */
export function flip(container, mutate, key = (el) => el.dataset.flip) {
  const first = new Map([...container.querySelectorAll('[data-flip]')].map((el) => [key(el), el.getBoundingClientRect()])); const fid = document.activeElement?.getAttribute?.('data-flip-focus');
  mutate();
  if (!reduce()) container.querySelectorAll('[data-flip]').forEach((el) => { const a = first.get(key(el)); if (!a) return; const b = el.getBoundingClientRect(), dx = a.left - b.left, dy = a.top - b.top; if (dx || dy) el.animate([{ transform: `translate(${dx}px,${dy}px)` }, { transform: 'none' }], { duration: 260, easing: 'cubic-bezier(.2,.8,.2,1)' }); });
  if (fid) container.querySelector(`[data-flip-focus="${CSS.escape(fid)}"]`)?.focus();
}
window.noxFx = { flip, stagger };

/* ---- 77: подсказка называет доступное действие (клавиатура и мышь), исчезает без выполнения команды ---- */
let hint = null, hT = 0;
const hintEl = () => hint ||= Object.assign(document.body.appendChild(document.createElement('div')), { id: 'noxHint', role: 'tooltip', hidden: true });
function showHint(el, how) {
  const label = el.getAttribute('data-hint') || el.getAttribute('aria-label') || el.getAttribute('data-title') || el.title || ''; if (!label) return;
  const h = hintEl(), tag = el.tagName.toLowerCase(); const verb = how === 'key' ? (el.getAttribute('role') === 'checkbox' || el.getAttribute('aria-pressed') != null ? 'Enter или Пробел — переключить' : 'Enter — выполнить') : 'Клик — выполнить';
  h.innerHTML = `<b></b><span></span>`; h.firstChild.textContent = label; h.lastChild.textContent = verb; h.hidden = false;
  const r = el.getBoundingClientRect(); h.classList.add('nx-il-hint-pos'); h.style.setProperty('--hint-x', Math.max(6, Math.min(innerWidth - 230, r.left)) + 'px'); h.style.setProperty('--hint-y', Math.max(6, r.top - 44) + 'px'); el.setAttribute('aria-describedby', 'noxHint'); h._for = el;
}
const hideHint = () => { clearTimeout(hT); if (hint && !hint.hidden) { hint._for?.removeAttribute('aria-describedby'); hint.hidden = true; } };
const HSEL = '.act,[data-hint],.cb-btn';
addEventListener('focusin', (e) => { const el = e.target.closest?.(HSEL); if (el && e.target.matches?.(':focus-visible')) showHint(el, 'key'); else hideHint(); }, true);
addEventListener('focusout', hideHint, true);
addEventListener('pointerover', (e) => { const el = e.target.closest?.(HSEL); if (!el || e.pointerType === 'touch') return; clearTimeout(hT); hT = setTimeout(() => showHint(el, 'mouse'), 450); }, { passive: true });
addEventListener('pointerout', (e) => { if (e.target.closest?.(HSEL)) hideHint(); }, { passive: true });
addEventListener('keydown', (e) => { if (e.key === 'Escape') hideHint(); }, true);
addEventListener('pointerdown', hideHint, true);
