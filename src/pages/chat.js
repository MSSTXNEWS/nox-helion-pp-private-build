/* РЕЗОНАНС — страница-обёртка над <nox-chat> (шаблон T1). Стили чата грузятся один раз. */
import '../components/nox-chat.js';
let css, css2;
export function mount(el) {
  if (!css) { css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('../chat.css', import.meta.url).href; document.head.append(css); css2 = document.createElement('link'); css2.rel = 'stylesheet'; css2.href = new URL('../cards.css', import.meta.url).href; document.head.append(css2); const css3 = document.createElement('link'); css3.rel = 'stylesheet'; css3.href = new URL('../wow-fx.css', import.meta.url).href; document.head.append(css3); }
  el.style.overflow = 'hidden'; el.innerHTML = '<nox-chat style="height:100%"></nox-chat>';
  return () => { el.style.overflow = ''; };
}
