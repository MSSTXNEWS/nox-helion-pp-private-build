/* NOX · веб на компьютере: без мыла и доводка до референсов (подключается последним) */
const PICS = new URL('../../vendor/pics/', import.meta.url).href;

/* миниатюра 720×450 растянута на плотном экране — берём полный кадр той же сцены */
const soft = (w, h) => w > 0 && Math.max(w * devicePixelRatio / 720, h * devicePixelRatio / 450) > 1.1;
const full = (u) => u.replace(/vendor\/pics\/t\/([\w-]+)\.webp/g, 'vendor/pics/$1.webp');
const seen = new WeakSet();
const ro = new ResizeObserver((list) => list.forEach(({ target: el }) => {
  if (!soft(el.offsetWidth, el.offsetHeight)) return;
  if (el.tagName === 'IMG') { el.decoding = 'async'; el.src = full(el.src); }
  else el.style.backgroundImage = full(el.style.backgroundImage || getComputedStyle(el).backgroundImage);
  ro.unobserve(el);
}));
const watch = (el) => { if (!seen.has(el)) { seen.add(el); ro.observe(el); } };
const sharpen = () => {
  const view = document.getElementById('view'); if (!view) return;
  view.querySelectorAll('img[src*="pics/t/"], [style*="pics/t/"]').forEach(watch);
  view.querySelectorAll('#fvA .c1-chip').forEach(watch);
};

/* проекты: пункт боковой панели ведёт к настоящему элементу; нет проекта — к созданию проекта */
const ACT = { 'Инструкции': '#pI', 'Файлы': '#pF', 'Диалоги': '#pL', 'Задачи': '#pTasks', 'Контекст чата': '#/chat', 'Этапы': 'Этапы', 'Экспорт JSON': '#pExpJ', 'Архив ZIP': '#pExpZ' };
function go(sel) {
  if (sel.startsWith('#/')) { location.hash = sel; return; }
  const view = document.getElementById('view');
  let el = sel.startsWith('#') ? view.querySelector(sel) : [...view.querySelectorAll('h2,h3,h4,summary,legend,header')].find((h) => h.textContent.includes(sel));
  if (!el) { el = view.querySelector('#pN') || view.querySelector('.page [data-id], .page a[href]'); }
  if (!el) return;
  el.scrollIntoView({ behavior: 'smooth', block: 'center' });
  if (el.matches('button[id^="pExp"]')) el.click(); else el.focus?.({ preventScroll: true });
}
function chips() {
  document.querySelectorAll('.r9-rail .r9-chips>div:not([data-r31]):not([data-r31-flat])').forEach((d) => {
    const label = d.textContent.trim(), sel = ACT[label];
    if (!sel) { d.dataset.r31Flat = ''; return; }
    const rail = d.closest('.r9-rail'); rail.removeAttribute('aria-hidden');
    d.dataset.r31 = ''; d.tabIndex = 0; d.setAttribute('role', 'button'); d.title = label;
    d.addEventListener('click', () => go(sel));
    d.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(sel); } });
  });
}

/* юр-студия: строка меню и рейка инструментов ведут к настоящим панелям и действиям */
const pane = (name) => [...document.querySelectorAll('#view .q3-ps-pane')].find((x) => x.querySelector('h3')?.textContent.trim() === name);
const show = (el) => { if (!el) return; el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.querySelector('input:not([hidden]):not(:disabled),textarea,select,button')?.focus({ preventScroll: true }); el.classList.remove('r31-hit'); void el.offsetWidth; el.classList.add('r31-hit'); };
const MENU = {
  'Дело': () => show(pane('Дела') || pane('Хронология')), 'Правка': () => show(pane('Заметки') || pane('Дела')),
  'Документ': () => { const f = document.querySelector('#view #dF'); if (f) f.click(); else show(pane('Документы')); },
  'Слой фактов': () => show(pane('Хронология') || pane('Документы')), 'Выделение': () => show(document.querySelector('#view #mFact')?.closest('.q3-ps-pane') || pane('Документы')),
  'Вид': () => document.querySelector('#view .q3-ps')?.classList.toggle('r31-nodock'), 'Окно': () => show(pane('Чек-лист')),
  'Справка': () => show(document.querySelector('#view .alert[role="note"]')),
};
const act = (el, label, fn) => {
  el.dataset.r31 = ''; el.tabIndex = 0; el.setAttribute('role', 'button'); el.setAttribute('aria-label', label); el.title = label;
  el.addEventListener('click', fn); el.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fn(); } });
};
function legal() {
  const ps = document.querySelector('#view .q3-ps:not([data-r31])'); if (!ps) return; ps.dataset.r31 = '';
  const menu = ps.querySelector('.q3-ps-menu'), tools = ps.querySelector('.q3-ps-tools'); if (!menu || !tools) return;
  menu.removeAttribute('aria-hidden'); tools.removeAttribute('aria-hidden');
  menu.querySelectorAll('span').forEach((m) => { const fn = MENU[m.textContent.trim()]; if (fn) act(m, m.textContent.trim(), fn); });
  const panes = [...ps.querySelectorAll('.q3-ps-pane')];
  [...tools.children].forEach((t, i) => { const x = panes[i]; if (x) act(t, x.querySelector('h3').textContent.trim(), () => show(x)); else t.remove(); });
}

let q = 0;
const run = () => { q = 0; sharpen(); chips(); legal(); };
const later = () => { if (!q) q = setTimeout(run, 120); };
new MutationObserver(later).observe(document.body, { childList: true, subtree: true });
addEventListener('hashchange', later); document.addEventListener('nox:route-ready', later); later();
