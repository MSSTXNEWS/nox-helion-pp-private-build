/* NOX · A11Y-страховка (Дизайн-B): точечные исправления, которые нельзя сделать в чужих страницах/сторонних библиотеках.
   1) wa-button[aria-label] → скрытый текст внутри кнопки (aria-label на хосте-веб-компоненте запрещён axe, имя ссылки/кнопки внутри оставалось пустым);
   2) tabindex>0 → 0 (litegraph ставит 1); 3) прокручиваемые области получают tabindex=0 (клавиатурный скролл);
   4) role=listitem на кнопках убираем (не разрешён) ; 5) aside без имени получает aria-label из заголовка. Идемпотентно, debounce, только #view и диалоги. */
const fix = (root) => {
  for (const b of root.querySelectorAll('wa-button[aria-label]')) { const t = b.getAttribute('aria-label'); if (!t) continue; const has = (b.textContent || '').trim(); if (!has || has.length < 2 || !has.toLowerCase().includes(t.toLowerCase().slice(0, 4))) { const s = document.createElement('span'); s.className = 'sr-only'; s.textContent = t; b.append(s); } b.removeAttribute('aria-label'); }
  for (const e of root.querySelectorAll('[tabindex]')) if (+e.getAttribute('tabindex') > 0) e.setAttribute('tabindex', '0');
  for (const e of root.querySelectorAll('button[role=listitem],a[role=listitem]')) e.removeAttribute('role');
  for (const i of root.querySelectorAll('wa-input:not([label]),wa-textarea:not([label])')) { const t = i.getAttribute('placeholder') || i.getAttribute('title'); if (t) { i.setAttribute('label', t); i.classList.add('sr-label'); } }
  for (const l of root.querySelectorAll('[role=list]')) if (!l.querySelector('[role=listitem],li')) l.removeAttribute('role');
  for (const l of root.querySelectorAll('[role=tablist]')) if (!l.querySelector('[role=tab]')) l.removeAttribute('role');
  for (const a of root.querySelectorAll('aside:not([aria-label]):not([aria-labelledby])')) a.setAttribute('aria-label', (a.querySelector('b,h2,h3')?.textContent || 'Панель').trim().slice(0, 40));
  for (const e of root.querySelectorAll('div,pre,section,table,ul')) {
    if (e.hasAttribute('tabindex') || e.scrollHeight <= e.clientHeight + 2 && e.scrollWidth <= e.clientWidth + 2) continue;
    const o = getComputedStyle(e); if (!/(auto|scroll)/.test(o.overflowY + o.overflowX) || e.clientHeight === 0) continue;
    if (e.querySelector('a[href],button,input,select,textarea,wa-button,[tabindex]')) continue; // внутри уже есть фокусируемое
    e.setAttribute('tabindex', '0'); if (!e.hasAttribute('role') && !e.hasAttribute('aria-label')) { e.setAttribute('role', 'region'); e.setAttribute('aria-label', e.getAttribute('data-k') || e.id || 'Прокручиваемая область'); }
  }
};
let t = 0; const run = () => { clearTimeout(t); t = setTimeout(() => { for (const r of [document.getElementById('view'), document.querySelector('nox-palette'), document.querySelector('nox-dock'), document.querySelector('nox-topbar'), document.querySelector('nox-mini')]) r && fix(r); }, 350); };
new MutationObserver(run).observe(document.body, { childList: true, subtree: true });
new MutationObserver(run).observe(document.body, { attributes: true, subtree: true, attributeFilter: ['tabindex'] });
addEventListener('hashchange', run); run();
