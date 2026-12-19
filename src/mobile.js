/* NOX · mobile.js (MOB-111/131): touch-вариант плиток по умолчанию, Save-Data. Навигация/CORE8/клавиатура — mobile-nav.js (H-M1).
   Без зависимостей; ничего не делает на ≥601px кроме маркера клавиатуры. */
const mq = matchMedia('(max-width: 600px)');
const root = document.documentElement;

/* плитки: на телефоне/touch без явного выбора пользователя — вариант mobile (touch) */
function tileDefault() {
  let chosen = false;
  try { chosen = !!localStorage.getItem('nox.tiles.variant') || new URLSearchParams(location.search).has('tiles'); } catch { chosen = true; }
  if (chosen || !(mq.matches || matchMedia('(pointer:coarse) and (max-width:1024px)').matches)) return;
  const apply = () => { try { if (localStorage.getItem('nox.tiles.variant')) { mo.disconnect(); return; } } catch { /* ignore */ } document.querySelectorAll('nox-market:not([data-variant="mobile"]),.nz-grid:not([data-variant="mobile"])').forEach((g) => g.setAttribute('data-variant', 'mobile')); };
  const mo = new MutationObserver(apply); apply(); mo.observe(document.body, { childList: true, subtree: true });
}
tileDefault();

/* MOB-131: Save-Data / слабая сеть / энергосбережение → data-save на <html>; mobile.css гасит тяжёлое (сцена, blur) */
function watchSave() {
  const c = navigator.connection;
  const upd = () => { const slow = c && (c.saveData || /(^|-)2g$/.test(c.effectiveType || '') || c.effectiveType === '3g'); if (slow) root.dataset.save = '1'; else delete root.dataset.save; };
  upd(); c?.addEventListener?.('change', upd);
}
watchSave();
