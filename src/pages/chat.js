/* РЕЗОНАНС — страница-обёртка над <nox-chat> (шаблон T1). Стили чата грузятся один раз. */
import '../components/nox-chat.js';
let css; 
export function mount(el) {
  if (!css) { css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('../chat.css', import.meta.url).href; document.head.append(css); }
  el.classList.add('nx-il-overflow-hidden'); el.innerHTML = '<nox-chat class="nx-il-height-100"></nox-chat>';
  return () => { el.classList.remove('nx-il-overflow-hidden'); };
}
