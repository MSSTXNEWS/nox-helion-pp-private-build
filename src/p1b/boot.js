/* NOX · D-B P1: точка входа добавок (подключается одной строкой из shell.js). Стили, добавки к страницам по nox:route-ready, быстрый захват,
   share_target → Входящее, журнал файлов (перехват скачиваний blob), панель модальностей (W8-75). Ничего не уходит в сеть. */
import { A } from './addons.js';
import { pdb1, rid, sha, esc } from './db.js';
const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = new URL('./p1b.css', import.meta.url).href; document.head.append(css);
const css2 = document.createElement('link'); css2.rel = 'stylesheet'; css2.href = new URL('./polish.css', import.meta.url).href; document.head.append(css2);
/* F2: микро-анимация входа страницы на готовом Motion (vendor/motion), без него — CSS .p1-enter; reduced-motion уважается */
document.addEventListener('nox:route-ready', () => { if (matchMedia('(prefers-reduced-motion:reduce)').matches) return; setTimeout(async () => { const ns = [...document.querySelectorAll('.page .card, .page .ws-empty, .page .empty, .page .alert')].filter((n) => !n.dataset.p1); if (!ns.length) return; ns.forEach((n) => { n.dataset.p1 = 1; });
  const M = await import('../lib/db.js').then((m) => m.motion()).catch(() => null);
  if (M?.animate) M.animate(ns.slice(0, 12), { opacity: [0, 1], transform: ['translateY(10px)', 'translateY(0px)'] }, { duration: 0.4, delay: M.stagger ? M.stagger(0.045) : 0, ease: [0.2, 0.7, 0.2, 1] }); else ns.forEach((n, i) => { n.style.setProperty('--p1-i', Math.min(i, 8)); n.classList.add('p1-enter'); }); }, 60); });
/* К2: единый guard — одна добавка на один экземпляр страницы (WeakSet по #view .page), догоняющий вызов не задваивает */
const DONE = new WeakMap();
function run(k) { if (!k || typeof A[k] !== 'function') return; const v = document.querySelector('#view'), pg = v && (v.querySelector('.page') || v.firstElementChild); if (!pg) return; const s = DONE.get(pg) || new Set(); if (s.has(k)) return; s.add(k); DONE.set(pg, s); A[k]().catch(() => {}); }
const MAP = { persona: 'persona', docs: 'docs', install: 'install', downloads: 'downloads', advisors: 'advisors', atlas: 'atlas', security: 'security', settings: 'settings' };
document.addEventListener('nox:route-ready', (e) => { window.__p1bRan = e.detail; const k = Object.hasOwn(MAP, e.detail) ? MAP[e.detail] : null; run(k); if (e.detail === 'chat') { modal(); setTimeout(() => { try { sessionStorage.setItem('nox.p1b.slash', JSON.stringify(document.querySelector('nox-chat')?.slashList?.() || [])); } catch { /* ок */ } }, 1500); } });

/* ---- W8-40: быстрый захват Ctrl+Shift+Space ---- */
let dlg = null;
async function openCapture() {
  if (!dlg) { dlg = document.createElement('wa-dialog'); dlg.label = 'Быстрый захват → Входящее'; dlg.setAttribute('light-dismiss', ''); dlg.id = 'p1bCap';
    dlg.innerHTML = '<label for="p1bCapT" class="visually-hidden">Текст или ссылка</label><wa-input id="p1bCapT" placeholder="мысль, ссылка, дело… Enter — сохранить" autocomplete="off"></wa-input><p class="p1b-cap-m" id="p1bCapM" role="status" aria-live="polite">Сохранится в этом браузере. Разбор — на странице «Входящее».</p><div slot="footer" style="display:flex;gap:8px"><wa-button id="p1bCapO" appearance="outlined">Открыть Входящее</wa-button><wa-button id="p1bCapS" variant="brand">Сохранить</wa-button></div>';
    document.body.append(dlg); const inp = dlg.querySelector('#p1bCapT');
    const save = async () => { const { capture } = await import('./inbox.js'); const r = await capture({ text: inp.value }); if (!r) { dlg.querySelector('#p1bCapM').textContent = 'Пусто — нечего сохранять.'; return; } inp.value = ''; dlg.open = false; import('../kits/toast.js').then((m) => m.toastUndo?.('Сохранено во входящее', async () => { await pdb1.inbox.delete(r.id); document.dispatchEvent(new CustomEvent('nox:inbox')); }, 6000)); };
    inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); save(); } }); dlg.querySelector('#p1bCapS').addEventListener('click', save);
    dlg.querySelector('#p1bCapO').addEventListener('click', () => { dlg.open = false; location.hash = '#/inbox'; });
    dlg.addEventListener('wa-after-show', () => inp.focus()); }
  dlg.open = true; setTimeout(() => dlg.querySelector('#p1bCapT')?.focus(), 80);
}
addEventListener('keydown', (e) => { if (e.ctrlKey && e.shiftKey && e.code === 'Space') { e.preventDefault(); openCapture(); } });
document.addEventListener('nox:capture', openCapture);

/* ---- W8-42: share_target (GET) → Входящее ---- */
(async () => { const q = new URLSearchParams(location.search); const t = [q.get('title'), q.get('text'), q.get('url')].filter(Boolean).join('\n'); if (!t) return;
  const { capture } = await import('./inbox.js'); await capture({ text: t.slice(0, 4000) }); history.replaceState(null, '', location.pathname + '#/inbox'); location.hash = '#/inbox'; })();

/* ---- W8-66: журнал файлов — перехват скачивания blob-ссылок (экспорты студий). Копия ≤ 25 МБ остаётся в браузере ---- */
const clk = HTMLAnchorElement.prototype.click;
HTMLAnchorElement.prototype.click = function () {
  const a = this; if (a.download && /^blob:/.test(a.href) && !a.dataset.noxSkip) fetch(a.href).then((r) => r.blob()).then(async (b) => {
    const small = b.size <= 25 * 1048576, h = small ? await sha(await b.arrayBuffer()) : '';
    const last = (await pdb1.files.orderBy('ts').reverse().limit(1).toArray())[0]; if (last && last.name === a.download && last.sha === h && Date.now() - last.ts < 2500) return;
    await pdb1.files.put({ id: rid(), name: a.download, size: b.size, sha: h, ts: Date.now(), blob: small ? b : null, type: b.type });
    const n = await pdb1.files.count(); if (n > 100) { const old = await pdb1.files.orderBy('ts').limit(n - 100).primaryKeys(); await pdb1.files.bulkDelete(old); }
    document.dispatchEvent(new CustomEvent('nox:file-logged')); }).catch(() => {});
  return clk.call(a);
};

/* ---- W8-75: панель модальностей над композером (только состояния; ничего не включает) ---- */
function modal() {
  let n = 0; const t = setInterval(() => { const c = document.querySelector('nox-chat .composer'); if (++n > 40) clearInterval(t); if (!c || document.getElementById('p1bMod')) return; clearInterval(t);
    const mic = !!navigator.mediaDevices?.getUserMedia, M = [['текст', 'локально', 1, ''], ['файл', 'извлечение локально · отправка HOLD', 1, ''], ['картинка', 'OCR локально · зрение HOLD', 1, ''], ['экран', 'HOLD', 0, 'захват экрана в чат не реализован'], ['камера', 'HOLD', 0, 'зрение: нет серверной модели'], ['голос', mic ? 'запись локально · STT HOLD' : 'нет микрофона', mic ? 1 : 0, mic ? '' : 'браузер не дал доступ к микрофону']];
    const d = document.createElement('div'); d.id = 'p1bMod'; d.className = 'p1b-mod'; d.setAttribute('role', 'group'); d.setAttribute('aria-label', 'Модальности ввода');
    d.innerHTML = M.map(([k, s, ok, why]) => `<span class="p1b-chip" data-ok="${ok}" ${ok ? '' : `aria-disabled="true" title="${esc(why)}"`}><b>${k}</b> · ${esc(s)}</span>`).join(''); c.before(d); }, 250);
}

/* Каскад 1: гонка «страница смонтирована раньше, чем boot.js подписался на nox:route-ready» (прямой заход по ссылке) — добавка пропускалась (напр. реестр коннекторов в «Безопасности»). Догоняем один раз. */
setTimeout(() => { if (window.__p1bRan) return; const id = location.hash.replace(/^#\/?/, '').split('?')[0].split('/')[0]; if (Object.hasOwn(MAP, id) && document.querySelector('#view')?.firstElementChild) run(MAP[id]); }, 0);
