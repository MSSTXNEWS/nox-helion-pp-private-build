/* NOX · единая кожа студий (Дизайнер-2, ключ «минимализм + бронза/янтарь + стекло»).
   studioSkin(el): подключает src/studios.css (@layer d2) и помечает корневой .page класса «st». Только добавление; ядро/токены не трогает. */
let done = false;
export function studioSkin(el) {
  if (!done) { done = true; const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('../studios.css', import.meta.url).href; document.head.append(l); }
  const mark = () => { const p = el.querySelector('.page'); if (p) { p.classList.add('st'); return true; } return false; };
  if (!mark()) { const mo = new MutationObserver(() => { if (mark()) mo.disconnect(); }); mo.observe(el, { childList: true }); setTimeout(() => mo.disconnect(), 4000); }
}
