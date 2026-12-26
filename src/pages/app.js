/* Тонкий адаптер: целое готовое приложение из ./apps/<id>/ внутри раздела. Меню остаются у основной страницы. */
import { APPS } from '../apps-map.js';
export async function mount(host, { route }) {
  const f = document.createElement('iframe');
  f.src = APPS[route.id]; f.title = route.title;
  f.style.cssText = 'display:block;width:100%;height:100%;border:0;background:transparent';
  f.allow = 'microphone; camera; fullscreen; clipboard-write';
  host.append(f);
  return () => f.remove();
}
