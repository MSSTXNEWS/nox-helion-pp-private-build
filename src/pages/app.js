/* Тонкий адаптер: целое готовое приложение из ./apps/<id>/ внутри раздела. Меню остаются у основной страницы. */
import { APPS } from '../apps-map.js';
export async function mount(host, ctx) {
  const { route } = ctx;
  /* Канбан и Доска — одна страница (board.js): маршрут app-kanban открывает её, данные общие (IndexedDB nox-local.boards) */
  if (route.id === 'app-kanban') return (await import('./board.js')).mount(host, ctx);
  /* router.js проверяет APPS[id] без hasOwn: «constructor» есть у любого объекта и попадал сюда (iframe 404) — отдаём своей странице (litegraph) */
  if (!Object.hasOwn(APPS, route.id)) return (await import('./graph.js')).mount(host, ctx);
  /* фото-галерея — тот же раздел «Фото», адрес #/photo/gallery (роутер не меняется) */
  if (route.id === 'photo' && location.hash.startsWith('#/photo/gallery')) return (await import('./gallery.js')).mount(host, ctx);
  const f = document.createElement('iframe');
  f.src = APPS[route.id]; f.title = route.title;
  f.style.cssText = 'display:block;width:100%;height:100%;border:0;background:transparent';
  f.allow = 'microphone; camera; fullscreen; clipboard-write';
  /* Студии — только готовое приложение: поверх прежних самописных панелей */
  if (['studio', 'translate', 'video', 'music', 'writer', 'architect', 'legal'].includes(route.id)) Object.assign(f.style, { position: 'fixed', inset: '0', zIndex: '55', background: '#111', paddingTop: '0' });
  host.append(f);
  let gal = null;
  if (route.id === 'photo') { gal = document.createElement('a'); gal.href = '#/photo/gallery'; gal.textContent = 'Галерея'; gal.style.cssText = 'position:fixed;left:50%;translate:-50% 0;bottom:calc(var(--gal-b,10px));z-index:60;padding:10px 18px;border-radius:20px;background:rgba(20,14,11,.82);border:1px solid rgba(255,210,150,.45);color:#ffe3bd;text-decoration:none;font-size:14px'; if (matchMedia('(max-width: 759px)').matches) Object.assign(gal.style, { left: 'auto', translate: 'none', right: '10px', bottom: 'auto', top: '118px' }); host.append(gal); }
  if (!document.getElementById('rz-app-css')) {
    const c = document.createElement('style'); c.id = 'rz-app-css';
    /* телефон: кружки тем не висят поверх приложения (темы — в «Цвет сцены»), верхняя строка не закрывает его шапку */
    c.textContent = 'body.rz-app #rzpal{display:none!important}@media (min-width:761px){body.rz-app #view iframe{padding-top:58px;box-sizing:border-box}}@media (max-width:760px){html:not([data-nxk-mob]) body.rz-app #view iframe{padding-top:56px;box-sizing:border-box}}@media (max-width:759px){body.rz-app #view iframe[style*="fixed"]{top:60px!important;bottom:auto!important;height:calc(100dvh - 146px)!important;padding-top:0!important}}';
    document.head.append(c);
  }
  document.body.classList.add('rz-app');
  return () => { document.body.classList.remove('rz-app'); f.remove(); gal?.remove(); };
}
