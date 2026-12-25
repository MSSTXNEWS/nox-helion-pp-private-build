/* NOX · P5 DEF-120: сквозные a11y-исправления, найденные axe-core 4.x (Playwright, 1440/390): безымянные wa-slider/wa-switch, прокручиваемые области без фокуса,
   страницы без <h1>. Идемпотентно, один проход после смены маршрута/мутаций (debounce). Ничего не меняет визуально. */
const view = document.querySelector('#view');
const hasFocusable = (el) => !!el.querySelector('a[href],button:not([disabled]):not([tabindex="-1"]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),summary,[tabindex]:not([tabindex="-1"]),wa-button:not([disabled]),wa-input,wa-switch,wa-slider');
export function fix() {
  if (!view) return;
  view.querySelectorAll('wa-slider:not([label])').forEach((s) => { const t = s.getAttribute('aria-label'); if (t) s.setAttribute('label', t); });
  view.querySelectorAll('wa-switch:not([data-p5n])').forEach((s) => { s.dataset.p5n = '1'; if (s.textContent.trim() || s.getAttribute('label')) return; const t = s.getAttribute('aria-label') || s.closest('label')?.textContent.trim() || s.title || 'Переключатель'; const sp = document.createElement('span'); sp.className = 'sr-only'; sp.textContent = t; s.append(sp); });
  /* прокручиваемые области: фокус с клавиатуры (WCAG 2.1.1) */
  let n = 0; for (const el of document.body.querySelectorAll('div,pre,section,ul,ol,table,aside')) { if (++n > 4000) break; if (el.closest('.excalidraw,.cm-editor,media-controller')) continue; if (el.hasAttribute('tabindex') || el.dataset.p5s || el.scrollHeight <= el.clientHeight + 2 && el.scrollWidth <= el.clientWidth + 2) continue;
    const o = getComputedStyle(el); if (!/(auto|scroll)/.test(o.overflowY + o.overflowX) || hasFocusable(el)) continue;
    el.dataset.p5s = '1'; el.tabIndex = 0; if (!el.getAttribute('role') && !el.matches('pre,table,ul,ol')) el.setAttribute('role', 'group'); if (!el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby')) el.setAttribute('aria-label', (el.closest('[aria-label]')?.getAttribute('aria-label') || document.querySelector('#view h1, #view .page-title')?.textContent || 'Прокручиваемая область').trim().slice(0, 60)); }

  /* названия: иконочные wa-button, поля без видимой подписи, aria-label на нейтральных элементах, пустые th */
  document.querySelectorAll('wa-button[aria-label]:not([data-p5n])').forEach((b) => { b.dataset.p5n = '1'; if (b.textContent.trim()) return; const sp = document.createElement('span'); sp.className = 'sr-only'; sp.textContent = b.getAttribute('aria-label'); b.append(sp); });
  document.querySelectorAll('wa-input:not([label]):not([data-p5n]),wa-textarea:not([label]):not([data-p5n]),wa-select:not([label]):not([data-p5n])').forEach((i) => { i.dataset.p5n = '1'; const t = i.getAttribute('aria-label') || i.getAttribute('placeholder'); if (t) { i.setAttribute('label', t); i.classList.add('sr-label'); } });
  document.querySelectorAll('div[aria-label]:not([role]),span[aria-label]:not([role]),pre[aria-label]:not([role]),p[aria-label]:not([role])').forEach((e) => { e.setAttribute('role', e.textContent.trim() || e.querySelector('[contenteditable],input,button,a,textarea,select,[tabindex],canvas,svg') ? 'group' : 'img'); });
  view.querySelectorAll('th:empty').forEach((th) => { th.innerHTML = '<span class="sr-only">Действия</span>'; });
  /* роли: button[role=listitem] недопустим; tablist/list без дочерних ролей и интерактивные карточки с вложенными кнопками */
  view.querySelectorAll('button[role=listitem]').forEach((b) => b.removeAttribute('role'));
  view.querySelectorAll('[role=list]').forEach((l) => { if (l.children.length && !l.querySelector('[role=listitem],li')) l.removeAttribute('role'); });
  view.querySelectorAll('[role=tablist]').forEach((l) => { if (l.children.length && [...l.children].some((c) => !c.matches('[role=tab],[hidden]'))) { l.setAttribute('role', 'group'); l.querySelectorAll('[role=tab]').forEach((t) => { t.setAttribute('aria-pressed', t.getAttribute('aria-selected') || 'false'); t.removeAttribute('role'); t.removeAttribute('aria-selected'); }); } });
  view.querySelectorAll('[role=button]:not(button):not(a)').forEach((c) => { if (c.querySelector('button,a[href],wa-button,input,select')) c.setAttribute('role', 'group'); });
  view.querySelectorAll('button[aria-selected]:not([role]),a[aria-selected]:not([role])').forEach((t) => { t.setAttribute('aria-pressed', t.getAttribute('aria-selected')); t.removeAttribute('aria-selected'); });   /* вкладки, которым пришлось снять role=tab, остаются переключателями */
  document.querySelectorAll('.mb-fabs:not([role=region]),.ns-pills:not([role=region])').forEach((f) => f.setAttribute('role', 'region'));
  /* Excalidraw (vendor): безымянная кнопка меню, метка масштаба без видимого текста */
  document.querySelectorAll('.main-menu-trigger:not([aria-label])').forEach((b) => b.setAttribute('aria-label', 'Главное меню холста'));
  document.querySelectorAll('.reset-zoom-button:not([data-p5l])').forEach((b) => { b.dataset.p5l = '1'; const v = b.textContent.trim(); b.setAttribute('aria-label', (v ? v + ' — ' : '') + 'сбросить масштаб'); });
  /* метка должна содержать видимый текст (WCAG 2.5.3) */
  view.querySelectorAll('[role=button][aria-label]:not([data-p5l])').forEach((c) => { c.dataset.p5l = '1'; const v = c.textContent.replace(/\s+/g, ' ').trim(), a = c.getAttribute('aria-label'); if (v && v.length <= 400 && !a.toLowerCase().includes(v.toLowerCase())) c.setAttribute('aria-label', v); });
  /* порядок заголовков: пропуск уровня выравниваем через aria-level (внешний вид не меняется) */
  let prev = 1; view.querySelectorAll('h1,h2,h3,h4,h5,h6,[role=heading]').forEach((h) => { const l = +(h.getAttribute('aria-level') || h.tagName[1] || 2); if (l > prev + 1) { h.setAttribute('aria-level', String(prev + 1)); prev = prev + 1; } else prev = l; });
  /* у каждой страницы один <h1> (скрытый визуально, если своего нет) */
  if (!document.querySelector('h1')) { const h = document.createElement('h1'); h.className = 'sr-only'; h.id = 'p5h1'; h.textContent = (document.title || 'NOX').replace(/\s*[·|—-]\s*NOX.*$/i, '') || 'NOX'; view.prepend(h); }
  else document.querySelectorAll('#p5h1').forEach((h, i) => { if (i || document.querySelectorAll('h1').length > 1) h.remove(); });
}
let t = 0; const run = () => { if (t) return; t = setTimeout(() => { t = 0; try { fix(); } catch (e) { console.warn('p5a11y', e); } }, 600); };   /* throttle: живые счётчики в шапке мутируют DOM постоянно */
if (view) { new MutationObserver(run).observe(view, { childList: true, subtree: true }); addEventListener('hashchange', run); addEventListener('resize', run); run(); }
