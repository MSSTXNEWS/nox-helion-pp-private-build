/* DSN-032 · схема интерфейса: ночная (по умолчанию, D02) или дневная. Выбор — localStorage nox.scheme.
   Атрибут html[data-nox-scheme] и классы Web Awesome wa-dark / wa-light согласованы. Ошибки хранилища не ломают старт. */
const KEY = 'nox.scheme';
const root = document.documentElement;

export function getScheme() {
  try { return localStorage.getItem(KEY) === 'day' ? 'day' : 'night'; } catch { return 'night'; }
}

export function applyScheme(s) {
  const v = s === 'day' ? 'day' : 'night';
  root.dataset.noxScheme = v;
  root.classList.toggle('wa-dark', v === 'night');
  root.classList.toggle('wa-light', v === 'day');
  try { localStorage.setItem(KEY, v); } catch { /* хранилище недоступно: схема действует до перезагрузки */ }
  document.dispatchEvent(new CustomEvent('nox:scheme', { detail: v }));
  return v;
}

/** кнопка-переключатель; aria-pressed = дневная схема включена */
export function mountSchemeToggle(host) {
  const b = document.createElement('button');
  b.type = 'button';
  b.className = 'nox-scheme-btn';
  const paint = () => {
    const day = root.dataset.noxScheme === 'day';
    b.textContent = day ? 'Дневная' : 'Ночная';
    b.setAttribute('aria-pressed', String(day));
    b.setAttribute('aria-label', `Схема интерфейса: ${day ? 'дневная' : 'ночная'}. Нажмите, чтобы переключить`);
  };
  b.addEventListener('click', () => applyScheme(root.dataset.noxScheme === 'day' ? 'night' : 'day'));
  document.addEventListener('nox:scheme', paint);
  paint();
  host.append(b);
  return b;
}
