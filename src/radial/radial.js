// Круговое меню (ref04) на готовом ray-menu (MIT). Открывается правой кнопкой по фону или клавишей «`».
import '../../vendor/ray-menu/ray-menu.js';
const items = [['chat', 'Резонанс'], ['studios', 'Студии'], ['memory', 'Память'], ['board', 'Доска'], ['voice', 'Голос'], ['dispatcher', 'Диспетчер'], ['settings', 'Настройки'], ['home', 'Главная']];
const css = document.createElement('style');
css.textContent = `ray-menu{--ray-bg:rgba(20,12,9,.94);--ray-text:#f3d9b8;--ray-accent:#c77b35;--ray-accent-glow:rgba(232,162,84,.4);--ray-border:rgba(232,162,84,.4);--ray-arc-fill:rgba(26,15,10,.86);--ray-arc-fill-hover:rgba(199,123,53,.55);--ray-arc-stroke:rgba(232,162,84,.35);--ray-arc-stroke-hover:#e8a254;--ray-ring-stroke:rgba(232,162,84,.6);--ray-center-fill:rgba(10,6,5,.94);--ray-radius:8px 3px;--ray-enter-duration:260ms}`;
document.head.append(css);
const menu = document.createElement('ray-menu');
menu.setAttribute('radius', '230'); menu.setAttribute('inner-radius', '100');
document.body.append(menu);
menu.items = items.map(([id, label]) => ({ id, label }));
const open = (x, y) => menu.open(Math.min(Math.max(x, 250), innerWidth - 250), Math.min(Math.max(y, 250), innerHeight - 250));
let px = innerWidth / 2, py = innerHeight / 2;
addEventListener('pointermove', (e) => { px = e.clientX; py = e.clientY; }, { passive: true });
addEventListener('contextmenu', (e) => {
  // поля, ссылки, картинки и выделенный текст сохраняют обычное меню браузера
  if (matchMedia('(pointer: coarse)').matches || e.shiftKey || e.defaultPrevented || String(getSelection()) || e.target.closest('input,textarea,a,img,video,canvas,[contenteditable]')) return;
  e.preventDefault(); open(e.clientX, e.clientY);
});
addEventListener('keydown', (e) => {
  if (e.code !== 'Backquote' || e.ctrlKey || e.metaKey || e.altKey || e.composedPath()[0].closest?.('input,textarea,[contenteditable]')) return;
  e.preventDefault(); open(px, py);
});
menu.addEventListener('ray-select', (e) => { const id = e.detail?.id ?? e.detail?.item?.id; if (id) location.hash = '#/' + id; });
