/* NOX · mobile/heavy.js (D-B, §9.3 М12): политика тяжёлых движков на мобайле — НЕ грузить всё сразу. Раздел с движком ≥1 МБ открывается только после явной кнопки с размером;
   при navigator.connection.saveData / 2g — отказ с причиной (без кнопки). Перехват — Navigation API (ловит ссылки, вкладки, палитру); прямая ссылка/перезагрузка на таком разделе — вне перехвата (честное ограничение).
   Размеры — факт файлов vendor/ на 2026-12-10. Одобрение действует до закрытия вкладки (sessionStorage). */
import '../components/nox-sheet.js';
const _H = {
  draw: ['Excalidraw (холст)', 8.7], docs: ['PDF.js (анализ документа)', 1.7], books: ['epub.js + PDF.js (книги)', 1.9], cinema: ['Shaka Player + Media Chrome (кинотеатр)', 1.1]
};
export const HEAVY = Object.assign(Object.create(null), _H);   // без прототипа: id 'constructor'/'toString' не должен давать функцию
const SS = { g: (k) => { try { return sessionStorage.getItem(k); } catch { return null; } }, s: (k) => { try { sessionStorage.setItem(k, '1'); } catch { /* */ } } };
export const weakNet = () => { const c = navigator.connection; return !c ? '' : c.saveData ? 'Включена экономия трафика (Save-Data)' : /(^|-)2g$/.test(c.effectiveType || '') ? 'Медленная сеть (' + c.effectiveType + ')' : ''; };
const idOf = (url) => { const h = new URL(url).hash.replace(/^#\/?/, ''); return h.split(/[?/]/)[0]; };
let sh = null;
function gate(id, go) {
  const [name, mb] = HEAVY[id], why = weakNet();
  sh ||= Object.assign(document.createElement('nox-sheet'), { id: 'sh-heavy' }); if (!sh.isConnected) document.body.append(sh);
  sh.setAttribute('label', 'Тяжёлый движок'); sh.setAttribute('snap', 'half'); sh.snap = 'half';
  sh.body.innerHTML = `<div class="sv-in"><p><b>${name}</b> — около ${mb} МБ. На телефоне он грузится только по вашей кнопке.</p>${why ? `<p class="sv-note" role="alert">${why}: загрузка отложена. Включите Wi-Fi или снимите экономию трафика в браузере и повторите.</p>` : ''}
    <div class="sv-row">${why ? '' : `<button type="button" class="sv-btn sv-go" data-do="go">Загрузить ${mb} МБ и открыть</button>`}<button type="button" class="sv-btn" data-do="no">Не сейчас</button></div></div>`;
  sh.onclick = (e) => { const d = e.target.closest('[data-do]')?.dataset.do; if (!d) return; sh.hide(); if (d === 'go') { SS.s('nox.heavy.' + id); go(); } };
  sh.show();
}
export function initHeavy() {
  const mob = () => document.documentElement.dataset.mobile === '1';
  const need = (id) => mob() && HEAVY[id] && !SS.g('nox.heavy.' + id);
  if (window.navigation?.addEventListener) {
    navigation.addEventListener('navigate', (e) => {
      if (!e.cancelable || e.navigationType === 'traverse' || e.navigationType === 'reload') return;
      const u = new URL(e.destination.url); if (u.origin !== location.origin || u.pathname !== location.pathname) return;
      const id = idOf(e.destination.url); if (!need(id)) { if (sh?.isConnected && !HEAVY[id]) sh.hide?.(); return; }
      e.preventDefault(); gate(id, () => { location.hash = '#/' + id; });
    });
  } else document.addEventListener('click', (e) => {
    const a = e.composedPath().find((n) => n.getAttribute?.('href')?.startsWith('#/')); if (!a) return; const id = a.getAttribute('href').slice(2).split(/[?/]/)[0];
    if (need(id)) { e.preventDefault(); e.stopPropagation(); gate(id, () => { location.hash = '#/' + id; }); }
  }, true);
}
