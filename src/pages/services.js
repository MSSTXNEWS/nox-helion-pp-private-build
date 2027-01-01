/* NOX · #/services: тот же готовый движок, что и на главной (apps/home: Swiper + vanilla-tilt), вариант ?services — и для ПК, и для телефона. */
export function mount(el) {
  const f = document.createElement('iframe');
  f.src = './apps/home/index.html?services'; f.title = 'Сервисы';
  const desk = !matchMedia('(max-width: 759px)').matches;
  f.style.cssText = (desk ? 'position:fixed;inset:0;z-index:55;' : 'display:block;') + 'width:100%;height:100%;border:0;background:transparent;color-scheme:dark';
  el.append(f);
  return () => f.remove();
}
