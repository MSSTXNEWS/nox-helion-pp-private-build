/* NOX mobile: уведомления. Локальные (Notification API через сервис-воркер) работают без сервера; серверный Web Push требует VAPID-эндпоинта,
   которого на сервере нет в документах: показываем HOLD и не притворяемся. Ничего не отправляем без явного согласия пользователя. */
import { $, esc, state, ACTS, toast, LS } from './core.js';
import { call } from './api.js';

const supported = () => 'Notification' in window && 'serviceWorker' in navigator;
const perm = () => (supported() ? Notification.permission : 'unsupported');
const LABEL = { granted: ['LIVE', 'разрешены'], denied: ['FAIL', 'запрещены в браузере: разрешите в настройках сайта'], default: ['NA', 'не включены'], unsupported: ['NA', 'браузер не поддерживает'] };

export async function notify(title, body, url = './#/world', tag = 'nox') {
  if (perm() !== 'granted' || !LS.get('nox.push.on', false)) return false;
  try { const reg = await navigator.serviceWorker.ready; await reg.showNotification(title, { body, icon: 'icon.svg', badge: 'icon.svg', tag, data: { url } }); return true; } catch { return false; }
}
/* Сводка дня изменилась с прошлого раза: локальное уведомление + точка на колоколе. Текст берётся только из ответа сервера. */
export async function checkMorning() {
  const m = await call('/api/nox/morning'); const t = m.data && (m.data.text || m.data.summary); if (!t) return;
  const h = String(t).length + ':' + String(t).slice(0, 80);
  if (LS.get('nox.morning.seen', '') !== h) { LS.set('nox.morning.seen', h); LS.set('nox.unread', true); { const b = document.querySelector('[data-act=events]'); if (b && !b.querySelector('em')) b.insertAdjacentHTML('beforeend', '<em></em>'); } await notify('Сводка дня', String(t).slice(0, 120), './#/world', 'morning'); }
}
export function pushCard(el) {
  const draw = () => {
    const p = perm(), [st, why] = LABEL[p] || LABEL.default, on = LS.get('nox.push.on', false) && p === 'granted';
    el.innerHTML = `<b>Уведомления</b><small class="mut">Сводка дня и напоминания. Работают, пока приложение установлено или открыто; решает браузер.</small>${state(st, why)}
    <div class="row2">${p === 'granted' ? `<button class="btn ${on ? 's' : 'p'}" data-act="push-toggle">${on ? 'Выключить' : 'Включить'}</button><button class="btn" data-act="push-test">Проверить</button>` : p === 'default' ? `<button class="btn p" data-act="push-ask">Разрешить уведомления</button>` : ''}</div>
    <div id="pushsrv">${state('NA', 'серверный пуш: проверяю /v7/push/vapid…', 'ПРОВЕРКА')}</div>`;
    call('/v7/push/vapid').then((r) => { const b = $('#pushsrv', el); if (b) b.innerHTML = r.cls.status === 'LIVE' ? state('LIVE', 'серверный пуш доступен') : state(r.cls.status, 'серверный пуш (когда приложение закрыто): ' + r.cls.reason); });
  };
  ACTS['push-ask'] = async () => { try { const r = await Notification.requestPermission(); if (r === 'granted') LS.set('nox.push.on', true); } catch { toast('Не удалось запросить разрешение'); } draw(); };
  ACTS['push-toggle'] = () => { LS.set('nox.push.on', !LS.get('nox.push.on', false)); draw(); };
  ACTS['push-test'] = async () => { const ok = await notify('NOX', 'Проверка уведомлений: это тест, а не новость.', './#/home', 'test'); toast(ok ? 'Отправлено' : 'Не удалось: включите уведомления'); };
  draw();
}
