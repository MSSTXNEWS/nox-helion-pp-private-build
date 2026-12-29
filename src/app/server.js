/* NOX · экран «Сервер»: адрес, проверка связи (натив, без CORS), сохранение с подтверждением. Только APK. */
import { native } from './app.js';

export function openServer(opt) {
  if (document.querySelector('.nxa-server')) return;
  const first = opt?.first === true, cur = window.NOX_APP?.server || '';
  const s = document.createElement('section'); s.className = 'nxa-server'; s.setAttribute('role', 'dialog'); s.setAttribute('aria-modal', 'true'); s.setAttribute('aria-label', 'Сервер NOX');
  s.innerHTML = `<div class="nxa-sun" aria-hidden="true"></div>
    <h1>Сервер NOX</h1>
    <p>Адрес вашего сервера. С ним работают ответы и живые данные; без него — только то, что хранится на телефоне.</p>
    <form novalidate>
      <label for="nxaUrl">Адрес</label>
      <input id="nxaUrl" type="url" inputmode="url" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="https://адрес-сервера">
      <p class="nxa-res" role="status" aria-live="polite"></p>
      <button type="button" data-a="check">Проверить связь</button>
      <button type="submit" class="go">Сохранить и подключить</button>
      <button type="button" data-a="none">Работать без сервера</button>
      ${first ? '' : '<button type="button" data-a="close">Закрыть</button>'}
    </form>
    <small>http:// передаёт данные без шифрования, микрофон при нём не работает. У каждого адреса своя история на телефоне.</small>`;
  const inp = s.querySelector('input'), res = s.querySelector('.nxa-res');
  inp.value = cur;
  const say = (text, kind = '') => { res.textContent = text; res.dataset.k = kind; };
  window.__noxCheck = (r) => say(r.text, r.ok ? 'ok' : 'bad');
  s.querySelector('form').addEventListener('submit', (e) => { e.preventDefault(); if (!inp.value.trim()) return say('Введите адрес или выберите «Работать без сервера»', 'bad'); native('save?u=' + encodeURIComponent(inp.value.trim())); });
  s.addEventListener('click', (e) => {
    const a = e.target.closest('[data-a]')?.dataset.a;
    if (a === 'check') { if (!inp.value.trim()) return say('Введите адрес', 'bad'); say('Проверяю…'); native('check?u=' + encodeURIComponent(inp.value.trim())); }
    else if (a === 'none') { native('save?u='); if (!cur) s.remove(); }
    else if (a === 'close') s.remove();
  });
  document.body.append(s);
}
