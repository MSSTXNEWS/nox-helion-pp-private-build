/* H6 · студия «Видео»: не подключён к section.js (нужен вызов из cinema(), строка play()).
   Использует только существующие элементы cinema(): root = .cb, #v, #m. Без внешних API. */
const MEDIA_ERR = { 1: 'загрузка прервана', 2: 'сетевая ошибка', 3: 'файл не декодируется', 4: 'формат или адрес не поддержаны' };

/** Показывает ошибку воспроизведения в #m (раньше ошибка <video> не отображалась: play() печатал «источник: …» сразу). */
export function bindVideoErrors(root, signal) {
  const v = root.querySelector('#v'), m = root.querySelector('#m');
  if (!v || !m) return () => {};
  const show = (text, state) => { m.textContent = text; m.dataset.state = state; };
  const onErr = () => { const c = v.error?.code; show('ошибка видео: ' + (MEDIA_ERR[c] || 'неизвестно') + (c ? ' (код ' + c + ')' : ''), 'error'); };
  const onOk = () => { if (v.error) return; show('готово к просмотру', 'ok'); };
  v.addEventListener('error', onErr, { signal });
  v.addEventListener('loadedmetadata', onOk, { signal });
  return () => { m.removeAttribute('data-state'); };
}
