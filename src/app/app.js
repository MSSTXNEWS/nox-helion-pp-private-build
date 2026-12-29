/* NOX · слой «приложение»: вкладки как в Android, «Назад», клавиатура, без сети, «Поделиться».
   Работает в APK (window.__NOX_ANDROID из android.js) и на узком экране; десктоп не трогает. */
import { call } from '../api.js';
import { icon } from '../icons.js';
import { openServer } from './server.js';

const root = document.documentElement, ANDROID = !!window.__NOX_ANDROID, phone = matchMedia('(max-width: 759px)');
if (ANDROID) root.dataset.noxApp = '1';
const $ = (s) => document.querySelector(s);
const route = () => location.hash.replace(/^#\/?/, '').split(/[?/]/)[0] || 'home';

export function toast(text) {
  let t = $('.nxa-toast'); if (!t) { t = document.createElement('div'); t.className = 'nxa-toast'; t.setAttribute('role', 'status'); document.body.append(t); }
  t.textContent = text; t.classList.add('on'); clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('on'), 2600);
}
/* команды нативу — переходы на nox-app:*, по очереди, чтобы один не отменял другой */
let chain = Promise.resolve();
export const native = (cmd) => { if (!ANDROID) return; chain = chain.then(() => new Promise((ok) => { location.href = 'nox-app:' + cmd; setTimeout(ok, 60); })); };

/* ---------- история: глубина в history.state, вкладки не копятся ---------- */
let depth = history.state?.nx ?? 0, rootRoute = route(), keep = false;
history.replaceState({ nx: depth }, '');
addEventListener('hashchange', () => {
  const st = history.state?.nx;
  if (st == null) { if (!keep) depth += 1; root.dataset.nav = keep ? 'tab' : 'fwd'; history.replaceState({ nx: depth }, ''); }
  else { root.dataset.nav = st < depth ? 'back' : 'fwd'; depth = st; }
  if (depth === 0) rootRoute = route();
  keep = false;
});
function goTab(href) {
  if (location.hash === href) { const v = $('#view'); v?.querySelector('[class*="vkuiAppRoot"]')?.scrollTo?.({ top: 0, behavior: 'smooth' }); v?.scrollTo({ top: 0, behavior: 'smooth' }); return; }
  if (href === '#/home') { if (depth > 0 && rootRoute === 'home') history.go(-depth); else { keep = true; location.replace(href); } return; }
  if (depth > 0) { keep = true; location.replace(href); } else location.hash = href;
}
document.addEventListener('click', (e) => {
  const a = e.target.closest?.('.nxk-mob a[href^="#/"]'); if (!a || !phone.matches) return;
  e.preventDefault(); navigator.vibrate?.(8); goTab(a.getAttribute('href'));
}, true);

/* ---------- кнопка «Назад»: сначала закрыть открытое, потом назад по истории, потом на Главную; с Главной — свернуть ---------- */
const shown = (el) => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
const esc = (el) => el.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', bubbles: true, composed: true }));
function closeOverlay() {
  const srv = $('.nxa-server'); if (srv) { srv.remove(); return true; }
  const story = $('#zuck-modal'); if (shown(story)) { const b = story.querySelector('.back, .close'); if (b) b.click(); else esc(story); return true; }
  const menu = $('#noxMenu'); if (menu) { menu.querySelector('[data-x]')?.click(); return true; }
  const dlg = [...document.querySelectorAll('wa-dialog[open], wa-drawer[open], dialog[open]')].pop();
  if (dlg) { if (dlg.tagName === 'DIALOG') dlg.close(); else dlg.open = false; return true; }
  const sheet = $('.vkuiModalPage'); if (shown(sheet)) { esc(sheet); return true; }
  if ($('#noxcmd-panel.on')) { $('#noxcmd-btn')?.click(); return true; }
  const mini = $('nox-mini .mn-panel:not([hidden])'); if (mini) { mini.closest('nox-mini').querySelector('.mn-x')?.click(); return true; }
  return false;
}
window.__noxBack = () => {
  if (closeOverlay()) return true;
  if (root.dataset.kb) { document.activeElement?.blur(); return true; }
  if (route() === 'home') return false;
  if (depth > 0) history.back(); else { keep = true; location.replace('#/home'); }
  return true;
};

/* ---------- клавиатура: нижняя панель уходит, поле остаётся на виду ---------- */
const vv = window.visualViewport;
let full = 0, width = 0;
const editable = (el) => !!el && (el.isContentEditable || /^(TEXTAREA|WA-INPUT|WA-TEXTAREA|DEEP-CHAT)$/.test(el.tagName) || (el.tagName === 'INPUT' && !/^(range|checkbox|radio|button|file|color)$/.test(el.type)) || (!!el.shadowRoot && editable(el.shadowRoot.activeElement)));
function kb() {
  const h = vv ? vv.height : innerHeight;
  if (innerWidth !== width) { width = innerWidth; full = h; }
  full = Math.max(full, h);
  const up = phone.matches && editable(document.activeElement) && full - h > 150;
  if (up === !!root.dataset.kb) return;
  if (up) { root.dataset.kb = '1'; setTimeout(() => document.activeElement?.scrollIntoView?.({ block: 'nearest' }), 80); } else delete root.dataset.kb;
}
(vv || window).addEventListener('resize', kb);
document.addEventListener('focusin', () => setTimeout(kb, 250)); document.addEventListener('focusout', () => setTimeout(kb, 100));

/* ---------- без сети и без сервера ---------- */
let bar = null, down = false;
function banner() {
  const msg = !navigator.onLine ? 'Нет сети. Локальные разделы работают, ответы NOX — нет.' : down ? 'Сервер NOX не отвечает.' : '';
  if (!msg) { bar?.remove(); bar = null; delete root.dataset.noxNet; return; }
  if (!bar) { bar = document.createElement('div'); bar.className = 'nxa-net'; bar.setAttribute('role', 'alert'); document.body.append(bar); }
  root.dataset.noxNet = '1';
  bar.innerHTML = '<span></span>'; bar.firstChild.textContent = msg;
  if (ANDROID && navigator.onLine) { const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Настроить'; b.onclick = openServer; bar.append(b); }
}
async function probe() {
  if (ANDROID && window.NOX_APP?.server && navigator.onLine && !document.hidden) { const r = await call('/v7/health', { timeout: 6000 }); down = r.cls.status === 'OFFLINE'; }
  else if (!navigator.onLine) down = false;
  banner();
}
addEventListener('online', probe); addEventListener('offline', probe); document.addEventListener('visibilitychange', probe);
setInterval(probe, 30000); probe();

/* ---------- «Поделиться»: наружу — ответ из чата; внутрь — во «Входящее» ---------- */
async function shareAnswer() {
  const chat = $('#view nox-chat'), sel = String(getSelection() || '').trim();
  const text = sel || (chat?.msgs || []).filter((m) => m.role === 'assistant' && m.content).at(-1)?.content;
  if (!text) return toast('Пока нечего отправить: ответа в этом диалоге нет');
  try { if (navigator.share) await navigator.share({ title: 'NOX', text: String(text) }); else { await navigator.clipboard.writeText(String(text)); toast('Ответ скопирован'); } } catch { /* отмена */ }
}
function chatTools() {
  const box = $('#view nox-chat .chat-st'); if (!box || !phone.matches || box.querySelector('.nxa-share')) return;
  const b = document.createElement('button'); b.type = 'button'; b.className = 'cb-btn nxa-share'; b.innerHTML = icon('arrow-up-right', 20); b.title = 'Поделиться ответом'; b.setAttribute('aria-label', 'Поделиться ответом'); b.onclick = shareAnswer; box.append(b);
}
window.__noxShared = async (text) => {
  const { capture } = await import('../p1b/inbox.js');
  if (await capture({ text: String(text).slice(0, 20000) })) { toast('Добавлено во «Входящее»'); location.hash = '#/inbox'; }
};

/* ---------- строка сервера на странице настроек ---------- */
function settingsRow() {
  if (!ANDROID || route() !== 'settings' || $('.nxa-row')) return;
  const host = $('#view'); if (!host) return;
  const b = document.createElement('button'); b.type = 'button'; b.className = 'nxa-row';
  b.innerHTML = '<b>Сервер NOX</b><small></small>'; b.lastChild.textContent = window.NOX_APP?.server || 'не задан — ответов и живых данных нет';
  b.onclick = openServer; host.prepend(b); host.scrollTop = 0;
}
document.addEventListener('nox:server', openServer);

let ready = false;
function onReady() {
  settingsRow(); chatTools(); setTimeout(() => { settingsRow(); chatTools(); }, 700);
  if (route() === 'settings') for (const ms of [300, 900, 1800]) setTimeout(() => { if (route() === 'settings') $('#view').scrollTop = 0; }, ms);
  if (ready) return; ready = true; native('ready');
  if (ANDROID && window.NOX_APP && !window.NOX_APP.setup) openServer({ first: true });
}
document.addEventListener('nox:route-ready', onReady);
if ($('#view')?.childElementCount) onReady();
