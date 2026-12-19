/* NOX · mobile.js (MOB-103/109/111/112): клавиатура, жесты листа «Ещё», жест «назад», long-press орба, touch-вариант плиток.
   Без зависимостей; ничего не делает на ≥601px кроме маркера клавиатуры. */
const mq = matchMedia('(max-width: 600px)');
const root = document.documentElement;

/* клавиатура: visualViewport уменьшается заметно относительно innerHeight → data-kbd (скрыть нижнюю панель) */
function watchKeyboard() {
  const vv = window.visualViewport; if (!vv) return;
  const upd = () => {
    const open = mq.matches && (window.innerHeight - vv.height) > 140 && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || '');
    if (open) root.dataset.kbd = '1'; else delete root.dataset.kbd;
  };
  vv.addEventListener('resize', upd); document.addEventListener('focusin', upd); document.addEventListener('focusout', () => setTimeout(upd, 50));
}

/* лист «Ещё»: свайп вниз закрывает, системная «назад» закрывает лист, а не уходит со страницы */
function wireSheet({ bar, dlg, more }) {
  let y0 = null, dy = 0, pushed = false;
  const reset = () => { dlg.style.transform = ''; delete dlg.dataset.drag; y0 = null; dy = 0; };
  dlg.addEventListener('touchstart', (e) => { if (dlg.scrollTop <= 0 && e.touches.length === 1) { y0 = e.touches[0].clientY; } }, { passive: true });
  dlg.addEventListener('touchmove', (e) => { if (y0 == null) return; dy = Math.max(0, e.touches[0].clientY - y0); if (dy > 6) { dlg.dataset.drag = '1'; dlg.style.transform = `translateY(${dy}px)`; } }, { passive: true });
  const end = () => { const close = dy > 90; reset(); if (close) dlg.close(); };
  dlg.addEventListener('touchend', end); dlg.addEventListener('touchcancel', reset);
  more.addEventListener('click', () => { if (!pushed) { history.pushState({ nxSheet: 1 }, ''); pushed = true; } });
  dlg.addEventListener('close', () => { if (pushed && history.state?.nxSheet) { pushed = false; history.back(); } else pushed = false; more.focus({ preventScroll: true }); });
  addEventListener('popstate', () => { if (dlg.open && pushed) { pushed = false; dlg.close(); } });
  /* long-press на орбе (≥500 мс) = лист всех разделов; короткое нажатие = переход на #/voice (кнопочная альтернатива — «ЕЩЁ») */
  const orb = bar.querySelector('.nx-mnav__orb'); if (!orb) return;
  let t = null, fired = false;
  const clear = () => { clearTimeout(t); t = null; };
  orb.addEventListener('pointerdown', () => { fired = false; t = setTimeout(() => { fired = true; navigator.vibrate?.(10); more.click(); }, 500); });
  ['pointerup', 'pointercancel', 'pointerleave'].forEach((ev) => orb.addEventListener(ev, clear));
  orb.addEventListener('click', (e) => { if (fired) { e.preventDefault(); fired = false; } });
  orb.addEventListener('contextmenu', (e) => e.preventDefault());
}
document.addEventListener('nox:mnav', (e) => wireSheet(e.detail));

/* плитки: на телефоне/touch без явного выбора пользователя — вариант mobile (touch) */
function tileDefault() {
  let chosen = false;
  try { chosen = !!localStorage.getItem('nox.tiles.variant') || new URLSearchParams(location.search).has('tiles'); } catch { chosen = true; }
  if (chosen || !(mq.matches || matchMedia('(pointer:coarse) and (max-width:1024px)').matches)) return;
  const apply = () => { try { if (localStorage.getItem('nox.tiles.variant')) { mo.disconnect(); return; } } catch { /* ignore */ } document.querySelectorAll('nox-market:not([data-variant="mobile"]),.nz-grid:not([data-variant="mobile"])').forEach((g) => g.setAttribute('data-variant', 'mobile')); };
  const mo = new MutationObserver(apply); apply(); mo.observe(document.body, { childList: true, subtree: true });
}
watchKeyboard(); tileDefault();

/* MOB-131: Save-Data / слабая сеть / энергосбережение → data-save на <html>; mobile.css гасит тяжёлое (сцена, blur) */
function watchSave() {
  const c = navigator.connection;
  const upd = () => { const slow = c && (c.saveData || /(^|-)2g$/.test(c.effectiveType || '') || c.effectiveType === '3g'); if (slow) root.dataset.save = '1'; else delete root.dataset.save; };
  upd(); c?.addEventListener?.('change', upd);
}
watchSave();
