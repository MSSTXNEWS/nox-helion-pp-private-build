/* NOX · готовая библиотека RomM (apps/library, AGPL-3.0, vendor/licenses/romm.LICENSE) в #view. */
export function omni(el, page, data) {
  window.__noxShelves = { user: localStorage.getItem('nox.user.name') || 'Создатель', ...data };
  const f = document.createElement('iframe');
  f.src = './apps/library/index.html' + ({ home: '#/', services: '#/platform/3', studios: '#/platform/1' }[page] || '#/');
  f.title = 'Разделы NOX'; f.allow = 'geolocation';
  f.style.cssText = 'display:block;width:100%;height:100%;min-height:100dvh;border:0;background:#0f1010';
  window.noxScene?.setActive?.(false);   // сцена всё равно закрыта оболочкой: не тратим на неё кадры
  el.append(f);
  return () => { f.remove(); window.noxScene?.setActive?.(true); };
}
