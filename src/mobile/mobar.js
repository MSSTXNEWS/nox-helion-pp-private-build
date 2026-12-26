/* Мобильный низ по W-08: 6 кнопок-картинок и низкий полукруг «Резонанс» без слова над 3-й и 4-й, с волнами.
   Накладка поверх mobile/shell.js: прежний .mb-tabs скрывается стилем kit.css, файл веба не меняется. */
import { openServices } from './services.js';

const pic = (n) => new URL(`../../vendor/pics/${n}.webp`, import.meta.url).href;
const ITEMS = [['Главная', 'home', '#/home'], ['Студии', 'studios', '#/studios'], ['Поиск', 'research', '#/search'], ['Голос', 'voice', '#/voice'], ['Заметки', 'notes', '#/notes'], ['Меню', 'projects', null]];

function h(tag, a = {}, ...kids) { const e = document.createElement(tag); for (const [k, v] of Object.entries(a)) k === 'onclick' ? e.addEventListener('click', () => v()) : e.setAttribute(k, v); e.append(...kids); return e; }

export function mountMobar() {
  if (!document.getElementById('nxk-mob-css')) { const l = document.createElement('link'); l.id = 'nxk-mob-css'; l.rel = 'stylesheet'; l.href = new URL('./mobar.css', import.meta.url).href; document.head.append(l); }
  const mq = matchMedia('(max-width: 759px)'); let nav = null;
  const sync = () => { const cur = location.hash.split('?')[0]; nav?.querySelectorAll('a[href]').forEach((a) => a.toggleAttribute('aria-current', a.getAttribute('href') === cur)); };
  const apply = () => {
    document.documentElement.toggleAttribute('data-nxk-mob', mq.matches);
    if (!mq.matches) { nav?.remove(); nav = null; return; }
    if (nav) return;
    nav = h('nav', { class: 'nxk-mob', 'aria-label': 'Нижняя навигация' },
      h('a', { class: 'nxk-mob-core', href: '#/chat', 'aria-label': 'Резонанс' }, h('i'), h('i'), h('i')),
      ...ITEMS.map(([name, img, href]) => {
        const kids = [h('span', { class: 'nxk-mob-pic', style: `background-image:url("${pic(img)}")` }), h('small', {}, name)];
        return href ? h('a', { class: 'nxk-mob-b', href }, ...kids) : h('button', { type: 'button', class: 'nxk-mob-b', onclick: openServices }, ...kids);
      }));
    document.body.append(nav); sync();
  };
  mq.addEventListener('change', apply); addEventListener('hashchange', sync); apply();
}
