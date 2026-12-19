/* Ленивая подгрузка CSS страницы (один <link> на href). Нужна студиям: их стили раньше нигде не подключались. */
const done = new Set();
export function loadCss(href) {
  if (done.has(href)) return;
  done.add(href);
  const l = document.createElement('link');
  l.rel = 'stylesheet'; l.href = href;
  document.head.append(l);
}
