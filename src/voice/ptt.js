/* NOX · голосовой слой · push-to-talk: удержание кнопки, свайп влево = отмена, клавиатура (Space/Enter). */
import { pttKeyAction, shouldCancelBySwipe } from './pure.js';
import { VOICE_CFG } from './config.js';

/* Возвращает функцию отписки. Вызовы: onPress() — синхронно в жесте; onRelease(); onCancel() — при свайпе или pointercancel. */
export function bindPtt(el, { onPress, onRelease, onCancel, swipePx = VOICE_CFG.SWIPE_CANCEL_PX } = {}) {
  let pid = null;
  let startX = 0;
  let down = false;
  let cancelled = false;

  const onDown = (e) => {
    if (e.button !== undefined && e.button !== 0) return;
    if (down) return;
    down = true;
    cancelled = false;
    pid = e.pointerId;
    startX = e.clientX;
    try { el.setPointerCapture(pid); } catch { /* */ }
    e.preventDefault();
    onPress?.();
  };

  const onMove = (e) => {
    if (!down || e.pointerId !== pid || cancelled) return;
    if (shouldCancelBySwipe(e.clientX - startX, swipePx)) {
      cancelled = true;
      onCancel?.();
    }
  };

  const onUp = (e) => {
    if (!down || e.pointerId !== pid) return;
    down = false;
    pid = null;
    if (!cancelled) onRelease?.();
  };

  const onPointerCancel = (e) => {
    if (!down || e.pointerId !== pid) return;
    down = false;
    pid = null;
    cancelled = true;
    onCancel?.();
  };

  // OS забрала указатель (системный жест, звонок) — считаем отпусканием
  const onLost = () => {
    if (!down) return;
    down = false;
    pid = null;
    if (!cancelled) onRelease?.();
  };

  const onKeyDown = (e) => {
    const a = pttKeyAction(e);
    if (a !== 'press') return;
    e.preventDefault();
    if (down) return;
    down = true;
    cancelled = false;
    onPress?.();
  };

  const onKeyUp = (e) => {
    const a = pttKeyAction(e);
    if (a !== 'release') return;
    e.preventDefault();
    if (!down) return;
    down = false;
    if (!cancelled) onRelease?.();
  };

  const onContext = (e) => e.preventDefault();   // долгое нажатие не открывает меню на iOS/Android

  el.addEventListener('pointerdown', onDown);
  el.addEventListener('pointermove', onMove);
  el.addEventListener('pointerup', onUp);
  el.addEventListener('pointercancel', onPointerCancel);
  el.addEventListener('lostpointercapture', onLost);
  el.addEventListener('keydown', onKeyDown);
  el.addEventListener('keyup', onKeyUp);
  el.addEventListener('contextmenu', onContext);

  return function unbind() {
    el.removeEventListener('pointerdown', onDown);
    el.removeEventListener('pointermove', onMove);
    el.removeEventListener('pointerup', onUp);
    el.removeEventListener('pointercancel', onPointerCancel);
    el.removeEventListener('lostpointercapture', onLost);
    el.removeEventListener('keydown', onKeyDown);
    el.removeEventListener('keyup', onKeyUp);
    el.removeEventListener('contextmenu', onContext);
  };
}
