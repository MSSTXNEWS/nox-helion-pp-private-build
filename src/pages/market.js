/* Страница «Маркет» для роутера (адаптер). Новый файл; подключение — по патчу docs/web9plus/patches/market-routes.patch (нужно слово владельца). */
export async function mount(el) {
  if (!document.getElementById('mk-css')) { const l = document.createElement('link'); l.id = 'mk-css'; l.rel = 'stylesheet'; l.href = new URL('../market/market.css', import.meta.url).href; document.head.appendChild(l); }
  await import('../market/market.js');
  el.innerHTML = '';
  const m = document.createElement('nox-market'); m.classList.add('nx-il-height-100'); el.appendChild(m);
  return () => m.remove();
}
