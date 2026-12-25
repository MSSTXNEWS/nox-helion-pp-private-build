/* P4 DEF-110: ЕДИНЫЙ тост-слой на готовом vanilla-sonner 0.7 (MIT): один контейнер, очередь (макс. 3), Undo, пауза по hover, свайп, reduce-motion. Все старые тосты (wa-toast, nx-toast, Tabler) — тонкие обёртки сюда. */
import { createToaster } from '../../vendor/vanilla-sonner/vanilla-sonner.es.min.mjs';
let T = null;
function api() {
  if (T) return T;
  if (!document.querySelector('link[data-nox-toast]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.dataset.noxToast = '1'; l.href = new URL('../../vendor/vanilla-sonner/vanilla-sonner.min.css', import.meta.url).href; document.head.append(l); const s = document.createElement('style'); s.textContent = '#nox-toaster [data-sonner-toast]{--y-offset:100px;font-family:inherit}@media (max-width:760px){#nox-toaster [data-sonner-toast]{--y-offset:112px}}#nox-toaster{z-index:400;--normal-bg:var(--nox-surface,#16181d);--normal-text:var(--nox-text,#eee);--normal-border:var(--nox-line-strong,#fff3);--border-radius:14px;--action-button-bg:var(--nox-accent,#7aa2ff);--action-button-text:#0b0d12}[data-nox-scheme=day] #nox-toaster{--normal-bg:#fff;--normal-text:#14161b;--action-button-text:#fff;--action-button-bg:#2a4bd7}@media (prefers-reduced-motion:reduce){#nox-toaster *{transition:none!important;animation:none!important}}'; document.head.append(s); }
  const ol = document.createElement('ol'); ol.id = 'nox-toaster'; document.body.append(ol);
  T = createToaster(ol, { position: 'bottom-center', maxToasts: 3, overflow: 'queue', duration: 4500, closeButton: true, dedupe: 'message', theme: document.documentElement.dataset.noxScheme === 'day' ? 'light' : 'dark', ariaLabel: 'Уведомления' });
  return T;
}
const KIND = { success: 'success', danger: 'error', error: 'error', warning: 'warning', primary: 'info', neutral: undefined };
export function toast(text, variant = 'neutral', opt = {}) { const t = api(), k = KIND[variant]; const id = k ? t[k](String(text), opt) : t(String(text), opt); const l = document.getElementById('live'); if (l) l.textContent = String(text); return id; }
export function toastUndo(text, fn, ms = 7000) { return api().info(String(text), { duration: ms, action: { label: 'Отменить', onClick: async () => { try { await fn?.(); } catch (e) { toast('Не удалось отменить: ' + (e.message || e), 'danger'); } } } }); }
export const dismissToasts = () => api().dismiss();
