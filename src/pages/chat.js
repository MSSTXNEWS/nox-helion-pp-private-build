/* РЕЗОНАНС — страница-обёртка над <nox-chat> (шаблон T1). Стили чата грузятся один раз. */
import '../components/nox-chat.js';
let css, css2, css3, css4, css5, css6;
export function mount(el) {
  if (!css) { css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('../chat.css', import.meta.url).href; document.head.append(css); css2 = document.createElement('link'); css2.rel = 'stylesheet'; css2.href = new URL('../cards.css', import.meta.url).href; document.head.append(css2); css3 = document.createElement('link'); css3.rel = 'stylesheet'; css3.href = new URL('../cards2.css', import.meta.url).href; document.head.append(css3); css4 = document.createElement('link'); css4.rel = 'stylesheet'; css4.href = new URL('../r4.css', import.meta.url).href; document.head.append(css4); css5 = document.createElement('link'); css5.rel = 'stylesheet'; css5.href = new URL('../life.css', import.meta.url).href; document.head.append(css5); css6 = document.createElement('link'); css6.rel = 'stylesheet'; css6.href = new URL('../chat-ui.css', import.meta.url).href; document.head.append(css6); }
  el.style.overflow = 'hidden'; el.innerHTML = '<nox-chat style="height:100%"></nox-chat>';
  return () => { el.style.overflow = ''; };
}
