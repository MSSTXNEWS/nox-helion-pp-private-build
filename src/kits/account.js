/* W1-06 АККАУНТ-ХАБ (Tabler user-card + datagrid-card + dropdown). Данные — только этот браузер; сервер → HOLD. */
import * as tb from './tb.js';
import { toastUndo } from './toast.js';
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, S = (k, v) => localStorage.setItem(k, JSON.stringify(v)), esc = tb.esc;
export function hub() {
  const name = localStorage.getItem('nox.user.name') || '', t0 = +sessionStorage.getItem('nox.session.t0') || (sessionStorage.setItem('nox.session.t0', Date.now()), Date.now());
  const ua = navigator.userAgentData?.platform || navigator.platform || 'н/д', sess = Math.max(1, Math.round((Date.now() - t0) / 6e4));
  const menu = `<div class="dropdown acc-dd"><button type="button" class="btn btn-sm dropdown-toggle" data-acc-t aria-haspopup="menu" aria-expanded="false" aria-controls="accMenu">Действия</button><div class="dropdown-menu" id="accMenu" role="menu"><button type="button" class="dropdown-item" role="menuitem" data-ren>Сменить имя</button><button type="button" class="dropdown-item" role="menuitem" data-cpdev>Копировать данные устройства</button><div class="dropdown-divider" role="separator"></div><a class="dropdown-item" role="menuitem" href="#/settings">Настройки</a><a class="dropdown-item" role="menuitem" href="#/journal">Журнал действий</a></div></div>`;
  const who = tb.user(name || 'Создатель', 'Владелец устройства', tb.badge('LIVE', 'локально')).replace(/<\/div>\s*<\/div>\s*$/, `<div class="mt-3">${menu}</div></div></div>`);
  const dev = tb.dgrid([['Устройство', ua], ['Экран', `${screen.width}×${screen.height}`], ['Язык', navigator.language], ['Часовой пояс', Intl.DateTimeFormat().resolvedOptions().timeZone], ['Сеть', navigator.onLine ? 'online' : 'offline'], ['Сессия', `${sess} мин (вкладка)`], ['Серверная сессия', 'н/д · HOLD: нет /live-подтверждения', 'srv']]);
  return [tb.card('Создатель', 'имя хранится только в этом браузере', who), tb.card('Устройство и сессия', 'реальные данные браузера', dev)];
}
/* P1a-3: рабочее меню «Действия» (разметка Tabler dropdown; открытие/закрытие, Esc, стрелки, клик снаружи — здесь, без prompt) и инлайн-смена имени. */
export function bindHub(b) {
  const menu = () => b.querySelector('#accMenu'), tog = () => b.querySelector('[data-acc-t]');
  const close = (f) => { menu()?.classList.remove('show'); tog()?.setAttribute('aria-expanded', 'false'); if (f) tog()?.focus(); };
  const open = () => { menu().classList.add('show'); tog().setAttribute('aria-expanded', 'true'); menu().querySelector('.dropdown-item')?.focus(); };
  const rename = () => {
    const h = b.querySelector('#acc h2 a, #acc h2'); if (!h || b.querySelector('.acc-rn')) return; const o = localStorage.getItem('nox.user.name') || '';
    const f = document.createElement('form'); f.className = 'acc-rn'; f.innerHTML = `<input class="form-control form-control-sm" name="n" maxlength="40" autocomplete="off" value="${esc(o)}" placeholder="Создатель" aria-label="Имя Создателя"><button class="btn btn-sm btn-primary" type="submit">Сохранить</button><button class="btn btn-sm" type="button" data-c>Отмена</button>`;
    const host = h.closest('h2') || h, was = host.hidden; host.hidden = true; host.after(f); const i = f.n; i.focus(); i.select();
    const done = (save) => { if (save) { const n = i.value.trim().slice(0, 40); n ? localStorage.setItem('nox.user.name', n) : localStorage.removeItem('nox.user.name'); const a = host.querySelector('a') || host; a.textContent = n || 'Создатель'; const av = b.querySelector('#acc .avatar'); if (av) av.textContent = (n || 'Создатель').slice(0, 1); document.dispatchEvent(new CustomEvent('nox:user', { detail: { name: n } })); toastUndo(n ? 'Имя сохранено.' : 'Имя сброшено.', () => { o ? localStorage.setItem('nox.user.name', o) : localStorage.removeItem('nox.user.name'); const a2 = host.querySelector('a') || host; a2.textContent = o || 'Создатель'; if (av) av.textContent = (o || 'Создатель').slice(0, 1); }); } f.remove(); host.hidden = was; tog()?.focus(); };
    f.addEventListener('submit', (e) => { e.preventDefault(); done(true); }); f.querySelector('[data-c]').onclick = () => done(false); i.addEventListener('keydown', (e) => { if (e.key === 'Escape') { e.preventDefault(); done(false); } });
  };
  b.addEventListener('click', (e) => {
    if (e.target.closest('[data-acc-t]')) { e.preventDefault(); menu()?.classList.contains('show') ? close() : open(); return; }
    if (e.target.closest('[data-ren]')) { e.preventDefault(); close(); rename(); return; }
    if (e.target.closest('[data-cpdev]')) { e.preventDefault(); const t = [...b.querySelectorAll('.datagrid-item')].map((x) => `${x.querySelector('.datagrid-title')?.textContent}: ${x.querySelector('.datagrid-content')?.textContent}`).join('\n'); navigator.clipboard?.writeText(t).then(() => toastUndo('Данные устройства скопированы.', () => {}), () => toastUndo('Буфер обмена недоступен.', () => {})); close(true); return; }
    if (e.target.closest('#accMenu a')) close();
  });
  b.addEventListener('keydown', (e) => { const m = menu(); if (!m?.classList.contains('show')) return; const it = [...m.querySelectorAll('.dropdown-item')], i = it.indexOf(document.activeElement); if (e.key === 'Escape') { e.preventDefault(); close(true); } else if (e.key === 'ArrowDown') { e.preventDefault(); it[(i + 1) % it.length].focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); it[(i - 1 + it.length) % it.length].focus(); } else if (e.key === 'Tab') close(); });
  document.addEventListener('pointerdown', (e) => { if (menu()?.classList.contains('show') && !e.target.closest('.acc-dd')) close(); }, { signal: AbortSignal.timeout(36e5) });
}
