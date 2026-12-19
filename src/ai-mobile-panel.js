// H23 · мобильная AI-панель: нижний лист с тремя высотами (peek / half / full).
// Закрытие: кнопка, Esc, системное «назад» (history), свайп вниз по ручке/шапке (только при scrollTop=0 у тела).
// Фокус уходит внутрь листа и возвращается на триггер; фон помечен inert; role=dialog + aria-modal.
// Модуль не трогает DOM при импорте — чистые функции тестируются в node.

export const SHEET = Object.freeze(['closed', 'peek', 'half', 'full']);
export const SWIPE_PX = 60;
export const SWIPE_VPX = 0.5;   // px/мс
const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),textarea:not([disabled]),select:not([disabled]),[tabindex]:not([tabindex="-1"])';

/** Следующее состояние листа после жеста. dy>0 — вниз, vy — px/мс. */
export function snapSheet(state, { dy = 0, vy = 0, canClose = true } = {}) {
  const i = SHEET.indexOf(state);
  if (i < 0) return 'closed';
  const down = dy > SWIPE_PX || vy > SWIPE_VPX;
  const up = dy < -SWIPE_PX || vy < -SWIPE_VPX;
  if (down && !up) {
    if (i === 1 && !canClose) return 'peek';
    return SHEET[Math.max(0, i - 1)];
  }
  if (up) return SHEET[Math.min(SHEET.length - 1, i + 1)];
  return state;
}

/** Следующее состояние при нажатии кнопки размера: peek → half → full → peek. */
export function cycleSize(state) {
  if (state === 'closed') return 'half';
  if (state === 'peek') return 'half';
  if (state === 'half') return 'full';
  return 'peek';
}

/** Циклический индекс для фокус-ловушки. n=0 → -1. */
export function trapIndex(i, n, backwards = false) {
  if (n <= 0) return -1;
  return (i + (backwards ? -1 : 1) + n) % n;
}

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/**
 * Монтирует лист (создаёт элемент, не вставляет его до open()).
 * opts: title, win (window), onState(state).
 * Возвращает { element, open(state?), close(), setState(s), setContent(node), destroy() }.
 */
export function mountAiPanel(doc = globalThis.document, opts = {}) {
  const win = opts.win ?? globalThis;
  const title = opts.title ?? 'ИИ';
  const uid = 'aip' + Math.random().toString(36).slice(2, 8);
  const host = doc.createElement('section');
  host.className = 'aip';
  host.setAttribute('role', 'dialog');
  host.setAttribute('aria-modal', 'true');
  host.setAttribute('aria-labelledby', uid + 't');
  host.dataset.state = 'closed';
  host.innerHTML = `
    <div class="aip__handle" aria-hidden="true"></div>
    <header class="aip__head">
      <h2 id="${uid}t" class="aip__title">${esc(title)}</h2>
      <div class="aip__ctl">
        <button type="button" class="aip__size" aria-label="Развернуть панель">Развернуть</button>
        <button type="button" class="aip__close" aria-label="Закрыть панель">×</button>
      </div>
    </header>
    <div class="aip__body"></div>`;
  const body = host.querySelector('.aip__body');
  const sizeBtn = host.querySelector('.aip__size');
  const closeBtn = host.querySelector('.aip__close');
  const handle = host.querySelector('.aip__handle');
  const head = host.querySelector('.aip__head');

  let state = 'closed';
  let trigger = null;
  let inerted = [];
  let pushed = false;
  let drag = null;

  const applyState = (next) => {
    state = next;
    host.dataset.state = next;
    const big = next === 'half' || next === 'full';
    sizeBtn.textContent = next === 'full' ? 'Свернуть' : big ? 'Развернуть' : 'Открыть';
    sizeBtn.setAttribute('aria-label', next === 'full' ? 'Свернуть панель' : 'Развернуть панель');
    opts.onState?.(next);
  };

  const setInert = (on) => {
    if (on) {
      inerted = [];
      for (const el of Array.from(doc.body.children)) {
        if (el === host || el.tagName === 'SCRIPT' || el.inert) continue;
        el.inert = true; inerted.push(el);
      }
    } else { inerted.forEach((el) => { el.inert = false; }); inerted = []; }
  };

  const focusables = () => Array.from(host.querySelectorAll(FOCUSABLE)).filter((el) => !el.hidden && el.offsetParent !== null || el === closeBtn);

  function onPop() { if (state !== 'closed') close(true); }

  function onKey(e) {
    if (e.key === 'Escape') { e.preventDefault(); close(); return; }
    if (e.key !== 'Tab') return;
    const list = focusables();
    if (!list.length) return;
    const cur = list.indexOf(doc.activeElement);
    const last = list.length - 1;
    if (e.shiftKey && (cur <= 0)) { e.preventDefault(); list[last].focus(); }
    else if (!e.shiftKey && (cur === last || cur === -1)) { e.preventDefault(); list[0].focus(); }
  }

  function open(next = 'half') {
    trigger = doc.activeElement;
    if (!host.isConnected) doc.body.append(host);
    setInert(true);
    applyState(SHEET.includes(next) && next !== 'closed' ? next : 'half');
    if (!pushed && win.history?.state?.aipOpen !== true) {
      win.history?.pushState({ aipOpen: true }, '', win.location.href);
      pushed = true;
    }
    win.addEventListener('popstate', onPop);
    host.addEventListener('keydown', onKey);
    (focusables()[0] ?? closeBtn).focus();
  }

  function close(fromPop = false) {
    if (state === 'closed') return;
    applyState('closed');
    setInert(false);
    host.removeEventListener('keydown', onKey);
    win.removeEventListener('popstate', onPop);
    if (!fromPop && pushed && win.history?.state?.aipOpen === true) win.history.back();
    pushed = false;
    if (trigger?.isConnected) trigger.focus();
    trigger = null;
  }

  // Жесты: тянем за ручку или шапку. Тело не перехватываем — скролл содержимого не конфликтует.
  const onDown = (e) => {
    if (e.button !== undefined && e.button !== 0) return;
    drag = { y: e.clientY, t: performance.now(), dy: 0, id: e.pointerId };
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };
  const onMove = (e) => {
    if (!drag) return;
    drag.dy = e.clientY - drag.y;
    host.style.setProperty('--aip-drag', Math.max(0, drag.dy) + 'px');
  };
  const onUp = () => {
    if (!drag) return;
    const dt = Math.max(1, performance.now() - drag.t);
    const vy = drag.dy / dt;
    const canClose = body.scrollTop === 0;
    const next = snapSheet(state, { dy: drag.dy, vy, canClose });
    drag = null;
    host.style.removeProperty('--aip-drag');
    if (next === 'closed') close(); else applyState(next);
  };
  for (const el of [handle, head]) {
    el.addEventListener('pointerdown', onDown);
    el.addEventListener('pointermove', onMove);
    el.addEventListener('pointerup', onUp);
    el.addEventListener('pointercancel', () => { drag = null; host.style.removeProperty('--aip-drag'); });
  }
  sizeBtn.addEventListener('click', () => applyState(cycleSize(state)));
  closeBtn.addEventListener('click', () => close());

  return {
    element: host,
    open,
    close,
    setState(s) { if (s === 'closed') close(); else if (state === 'closed') open(s); else applyState(s); },
    setContent(node) { body.replaceChildren(node); },
    destroy() { close(true); host.remove(); win.removeEventListener('popstate', onPop); },
  };
}
