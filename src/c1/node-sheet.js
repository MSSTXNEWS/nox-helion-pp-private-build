/* NOX · Каскад 2: мобильный bottom-sheet узла Конструктора (≤600 px). Выбор узла на холсте litegraph → шторка снизу с полями ЕГО виджетов
   (те же значения, что на холсте; колбэки виджетов сохраняют properties) + «Удалить узел». Без нового состояния; десктоп не затрагивается. */
import { esc } from '../lib/db.js';
export function nodeSheet(gc, graph, host, changed) {
  const mq = matchMedia('(max-width:600px)'); let sh = null, cur = null;
  const close = () => { sh?.remove(); sh = null; cur = null; };
  const open = (n) => { if (!mq.matches || !n?.widgets?.length && !n?.inputs) return; close(); cur = n;
    sh = document.createElement('div'); sh.className = 'c1-sheet'; sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-label', 'Узел: ' + (n.title || n.type));
    sh.innerHTML = `<div class="c1-bar"><b class="grow">${esc(n.title || n.type)} #${n.id}</b><button type="button" class="c1-btn" data-x="del">Удалить узел</button><button type="button" class="c1-btn" data-x="ok">Готово</button></div>` +
      (n.widgets || []).map((w, i) => `<label class="c1-dim">${esc(w.name)}${w.type === 'combo' ? `<select class="c1-in" data-w="${i}" style="width:100%">${(w.options?.values || []).map((v) => `<option${v === w.value ? ' selected' : ''}>${esc(v)}</option>`).join('')}</select>` : `<input class="c1-in" data-w="${i}" style="width:100%" value="${esc(String(w.value ?? ''))}">`}</label>`).join('') || '<p class="c1-dim">У этого узла нет полей — связи правятся в «Текстовом зеркале» ниже.</p>';
    host.append(sh);
    sh.addEventListener('input', (e) => { const i = e.target.dataset.w; if (i == null || !cur) return; const w = cur.widgets[+i]; w.value = e.target.value; w.callback?.(w.value, gc, cur); gc.setDirty(true, true); changed(); });
    sh.addEventListener('click', (e) => { const x = e.target.closest('[data-x]')?.dataset.x; if (x === 'ok') close(); else if (x === 'del' && cur) { const n0 = cur; close(); graph.remove(n0); gc.setDirty(true, true); changed(); } }); };
  const prevS = gc.onNodeSelected, prevD = gc.onNodeDeselected;
  gc.onNodeSelected = (n) => { prevS?.call(gc, n); open(n); }; gc.onNodeDeselected = (n) => { prevD?.call(gc, n); if (cur === n) close(); };
  return close;
}
