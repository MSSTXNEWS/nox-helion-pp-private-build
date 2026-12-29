/* Тонкий адаптер: целое готовое приложение из ./apps/<id>/ внутри раздела. Меню остаются у основной страницы. */
import { APPS } from '../apps-map.js';
export async function mount(host, ctx) {
  const { route } = ctx;
  /* Канбан и Доска — одна страница (board.js): маршрут app-kanban открывает её, данные общие (IndexedDB nox-local.boards) */
  if (route.id === 'app-kanban') return (await import('./board.js')).mount(host, ctx);
  /* router.js проверяет APPS[id] без hasOwn: «constructor» есть у любого объекта и попадал сюда (iframe 404) — отдаём своей странице (litegraph) */
  if (!Object.hasOwn(APPS, route.id)) return (await import('./graph.js')).mount(host, ctx);
  const f = document.createElement('iframe');
  f.src = APPS[route.id]; f.title = route.title;
  f.style.cssText = 'display:block;width:100%;height:100%;border:0;background:transparent';
  f.allow = 'microphone; camera; fullscreen; clipboard-write';
  host.append(f);
  if (!document.getElementById('rz-app-css')) {
    const c = document.createElement('style'); c.id = 'rz-app-css';
    /* телефон: кружки тем не висят поверх приложения (темы — в «Цвет сцены»), верхняя строка не закрывает его шапку */
    c.textContent = 'body.rz-app #rzpal{display:none!important}@media (min-width:761px){body.rz-app #view iframe{padding-top:58px;box-sizing:border-box}}@media (max-width:760px){html:not([data-nxk-mob]) body.rz-app #view iframe{padding-top:56px;box-sizing:border-box}}';
    document.head.append(c);
  }
  document.body.classList.add('rz-app');
  return () => { document.body.classList.remove('rz-app'); f.remove(); };
}
