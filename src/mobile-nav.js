/* NOX · навигация C (мобильная): нижний tab-bar из 4 основных разделов + лист «Ещё» (все маршруты). Только ≤600px (MOB-104/105: 4 пункта + центр-орб + «Ещё» = 6 слотов); на планшете/десктопе не создаётся. */
import { ROUTES } from './routes.js';
const MAIN = ['home', 'chat', 'photo', 'ai'];
const mq = matchMedia('(max-width: 600px)');
let bar = null, dlg = null;
const cur = () => (location.hash.replace(/^#\/?/, '').split(/[?/]/)[0] || 'home').replace(/^atelier$/, 'photo');
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function mark() { if (!bar) return; const c = cur(); bar.querySelectorAll('a[data-id]').forEach((a) => { if (a.dataset.id === c) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); }); }
function build() {
  if (bar) return;
  const by = (id) => ROUTES.find((r) => r.id === id);
  bar = document.createElement('nav'); bar.className = 'nx-mnav'; bar.setAttribute('aria-label', 'Основная навигация');
  const items = MAIN.map(by).filter(Boolean).map((r) => `<a href="#/${esc(r.id)}" data-id="${esc(r.id)}"><span>${esc(r.label)}</span></a>`);
  const orb = '<a href="#/voice" data-id="voice" class="nx-mnav__orb" aria-label="Голос (удерживайте — все разделы)"><i aria-hidden="true"></i></a>';
  items.splice(2, 0, orb);
  bar.innerHTML = items.join('') + '<button type="button" class="nx-mnav__more" aria-haspopup="dialog" aria-expanded="false">ЕЩЁ</button>';
  dlg = document.createElement('dialog'); dlg.className = 'nx-mnav__sheet'; dlg.setAttribute('aria-label', 'Все разделы');
  dlg.innerHTML = '<form method="dialog"><button class="nx-mnav__close" aria-label="Закрыть">×</button></form><ul>' + ROUTES.filter((r) => !r.alias).map((r) => `<li><a href="#/${esc(r.id)}">${esc(r.label)}<small>${esc(r.title || '')}</small></a></li>`).join('') + '</ul>';
  const more = bar.querySelector('.nx-mnav__more'); const exp = (v) => more.setAttribute('aria-expanded', v ? 'true' : 'false');
  more.addEventListener('click', () => { dlg.showModal(); exp(true); }); dlg.addEventListener('close', () => exp(false)); dlg.addEventListener('cancel', () => exp(false));
  dlg.addEventListener('click', (e) => { if (e.target === dlg || e.target.closest('a')) dlg.close(); });
  document.body.append(bar, dlg); document.documentElement.dataset.mnav = '1'; mark(); document.dispatchEvent(new CustomEvent('nox:mnav', { detail: { bar, dlg, more } }));
}
function drop() { bar?.remove(); dlg?.remove(); bar = dlg = null; delete document.documentElement.dataset.mnav; }
const sync = () => (mq.matches ? build() : drop());
mq.addEventListener('change', sync); addEventListener('hashchange', mark); sync();
