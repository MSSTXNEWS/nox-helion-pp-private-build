/* РЕЗОНАНС — страница-обёртка над <nox-chat> (шаблон T1). Стили чата грузятся один раз. */
import '../components/nox-chat.js';
let css; 
export function mount(el) {
  if (!css) { css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('../chat.css', import.meta.url).href; document.head.append(css); }
  el.style.overflow = 'hidden'; el.innerHTML = '<nox-chat style="height:100%"></nox-chat>';
  return () => { el.style.overflow = ''; };
}
