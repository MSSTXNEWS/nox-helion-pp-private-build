/* NOX · P0-фикс: адаптер оболочки (≤40 строк). Тема↔wa-dark, «Сцена» из угла в шапку (DEF-005), speed-dial мобайла (DEF-006), блок «Это устройство» на сервисных страницах (DEF-003). */
import { deviceMetrics } from './kits/device-metrics.js';
const root = document.documentElement, $ = (s) => document.querySelector(s);
const sync = () => { const s = root.dataset.noxScheme, dark = s && s !== 'day' && s !== 'light'; root.classList.toggle('wa-dark', !!dark); };   // ВО-19: светлая база; wa-dark — только тёмные схемы
document.addEventListener('nox:scheme', sync); sync();
const until = (fn, ms = 8000) => new Promise((ok) => { const t0 = performance.now(), f = () => { const v = fn(); if (v || performance.now() - t0 > ms) ok(v); else setTimeout(f, 150); }; f(); });
until(() => $('.tb-one #stopAll') && $('#sceneChip')).then((st) => { if (st) $('.tb-one').insertBefore($('#sceneChip'), $('.tb-menu') || $('#stopAll')); });
until(() => $('.mb-fabs')).then((fabs) => {   // 3 круглые FAB → один speed-dial «+»
  if (!fabs || fabs.querySelector('.mb-fab-main')) return; const main = document.createElement('button'); main.type = 'button'; main.className = 'mb-fab mb-fab-main'; main.setAttribute('aria-label', 'Быстрые действия'); main.setAttribute('aria-expanded', 'false'); main.textContent = '+'; main.style.fontSize = '24px';
  fabs.append(main); const set = (o) => { fabs.toggleAttribute('data-open', o); main.setAttribute('aria-expanded', String(o)); };
  main.addEventListener('click', () => set(!fabs.hasAttribute('data-open'))); fabs.addEventListener('click', (e) => { if (e.target.closest('.mb-fab:not(.mb-fab-main)')) set(false); }); document.addEventListener('click', (e) => { if (!fabs.contains(e.target)) set(false); });
});
/* локальные метрики на сервисных страницах: вместо «стены н/д» первым идёт живой блок этого устройства */
const DEV = /^(status|system|hw|dispatcher|memory|brain|me|journal|evidence)$/; let off = null, tmr = 0;
const mountDev = () => { off?.(); off = null; clearInterval(tmr); const cur = () => (location.hash.replace(/^#\/?/, '').split(/[?/]/)[0]) || 'home';
  if (!DEV.test(cur())) return; let n = 0;   // страницы дорисовываются асинхронно и могут стереть блок → до 8 с проверяем, что он на месте
  tmr = setInterval(() => { const v = $('#view'); if (++n > 14 || !DEV.test(cur())) return clearInterval(tmr); if (!v || v.querySelector('.p0-dev')) return; const host = v.querySelector('.page > .kit-t') || (n > 5 ? v.querySelector('.page') : null) || (v.firstElementChild && v.querySelector('.panel, .card') ? v : null); if (!host) return;
    const box = document.createElement('section'); box.className = 'panel p0-dev'; box.setAttribute('aria-label', 'Это устройство'); box.innerHTML = '<h2 style="font-size:16px;margin:0 0 6px">Это устройство <span class="dim" style="font-weight:400;font-size:12px">· живые данные браузера, в сеть не уходят</span></h2><div class="dm"></div>';
    const h = host.firstElementChild; h ? h.after(box) : host.append(box); off?.(); off = deviceMetrics(box.querySelector('.dm')); }, 600); };
addEventListener('hashchange', () => setTimeout(mountDev, 60)); mountDev();
