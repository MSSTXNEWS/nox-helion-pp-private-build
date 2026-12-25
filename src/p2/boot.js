/* NOX · P2-фикс: тонкий адаптер поверх готовых страниц (один MutationObserver на #view). Не имитирует данные: «призраки» — только структура, помечены aria-hidden.
   DEF-021 «Удалить» отдельно от экспорта · DEF-022 ghost холста Фото / таймлайна Видео · DEF-016 ghost-волна Музыки · DEF-026 одна «⋯» вместо пар HOLD-кнопок. */
const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('../p2fix.css', import.meta.url).href; document.head.append(l);
const view = document.querySelector('#view'); const $$ = (r, s) => [...r.querySelectorAll(s)];
const route = () => location.hash.replace(/^#\/?/, '').split(/[?/]/)[0] || 'home';
const EXPORT = /(\.(md|txt|html|docx|pdf)\b|экспорт|json|png)/i, DEL = /^[\s×✕x]*удалить/i, BT = 'button, wa-button';
function danger(v) { $$(v, BT).forEach((b) => { if (b.dataset.p2d || !DEL.test(b.textContent) || b.id === 'gxDel') return; const P = b.parentElement; if (!P || P.querySelectorAll(BT).length < 3 || !EXPORT.test(P.textContent)) return;
  b.dataset.p2d = '1'; b.title ||= 'Необратимое действие: отдельно от экспорта'; }); }
function ghosts(v, r) {
  if (r === 'photo') { const h = $$(v, 'p, div, span').find((e) => !e.children.length && /^Откройте изображение слева/.test(e.textContent.trim()));
    if (h && !h.closest('[data-p2g]')) { h.dataset.p2g = '1'; h.insertAdjacentHTML('beforebegin', '<div class="p2-photo" aria-hidden="true"><i class="c1"></i><i class="c2"></i><i class="c3"></i><i class="c4"></i><span>холст</span></div>'); } }
  if (r === 'music') { const t = v.querySelector('#msT'), w = v.querySelector('#msW'); if (t && w) w.toggleAttribute('data-p2-ghost', /не выбран/i.test(t.textContent)); }
}
function pairs(v, r) { if (r !== 'consilium') return;   // пара HOLD-кнопок на советника → одна «⋯» (оригиналы остаются в DOM: при LIVE их включит страница)
  $$(v, '#roster [role=listitem]').forEach((row) => { const bs = $$(row, ':scope > button:not(.p2-more)'); let m = row.querySelector('.p2-more'); const off = bs.length > 1 && bs.every((b) => b.disabled);
    if (!off) { if (m) { m.remove(); bs.forEach((b) => (b.hidden = false)); } return; } if (m) return; bs.forEach((b) => (b.hidden = true));
    m = document.createElement('button'); m.type = 'button'; m.className = 'p2-more'; m.textContent = '⋯'; m.setAttribute('aria-haspopup', 'menu'); m.setAttribute('aria-expanded', 'false'); m.setAttribute('aria-label', 'Действия советника: закрепить, сменить модель — HOLD'); m.title = 'Закрепить / сменить модель — HOLD (серверные функции)';
    m.addEventListener('click', () => { const o = row.toggleAttribute('data-p2-open'); m.setAttribute('aria-expanded', String(o)); let n = row.querySelector('.p2-menu'); if (!n) { n = document.createElement('div'); n.className = 'p2-menu'; n.setAttribute('role', 'menu'); n.innerHTML = '<span role="menuitem" aria-disabled="true">Закрепить в ходе</span><span role="menuitem" aria-disabled="true">Сменить модель</span><small>HOLD: нужен сервер (CR-043); имя модели — решение владельца</small>'; row.append(n); } });
    bs[0].before(m); }); }
if (view) { let t = 0; const run = () => { cancelAnimationFrame(t); t = requestAnimationFrame(() => { try { const r = route(); view.dataset.p2r = r; danger(view); ghosts(view, r); pairs(view, r); } catch (e) { console.warn('p2', e); } }); };
  new MutationObserver(run).observe(view, { childList: true, subtree: true, characterData: true }); addEventListener('hashchange', run); run(); }
