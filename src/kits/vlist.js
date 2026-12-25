/* P4 DEF-107: окно DOM для длинных чатов на готовом @tanstack/virtual-core 3.20 (MIT). В DOM — только видимые сообщения; остальное = padding сверху/снизу. */
if (!document.getElementById('vlist-css')) { const st = document.createElement('style'); st.id = 'vlist-css'; st.textContent = '[data-vl]::before{content:"";flex:none;height:var(--vt,0)}[data-vl]::after{content:"";flex:none;height:var(--vb,0)}'; document.head.append(st); }
import { Virtualizer, observeElementRect, observeElementOffset, elementScroll } from '../../vendor/virtual-core/index.js';
export function mountVList(f, { count, make, est = 110, overscan = 6 }) {
  f.dataset.vl = '1'; const gap = parseFloat(getComputedStyle(f).rowGap) || 0; f.style.scrollBehavior = 'auto';
  const v = new Virtualizer({ count, getScrollElement: () => f, estimateSize: () => est, overscan, gap, observeElementRect, observeElementOffset, scrollToFn: elementScroll, onChange: () => paint() });
  let dead = false;
  function paint() {
    if (dead) return; const items = v.getVirtualItems(), want = new Set(items.map((x) => x.index));
    [...f.children].forEach((c) => { if (!want.has(+c.dataset.i)) c.remove(); });
    const have = new Map([...f.children].map((c) => [+c.dataset.i, c])); let prev = null;
    for (const it of items) { const el = have.get(it.index) || make(it.index); el.dataset.index = it.index; el.style.flex = 'none'; const at = prev ? prev.nextSibling : f.firstChild; if (at !== el) f.insertBefore(el, at); prev = el; v.measureElement(el); }
    const a = items[0]?.start ?? 0, b = items.at(-1)?.end ?? 0;
    f.style.setProperty('--vt', a + 'px'); f.style.setProperty('--vb', Math.max(0, v.getTotalSize() - b) + 'px');
  }
  const off = v._didMount(); v._willUpdate(); paint();
  return { v, paint, destroy() { dead = true; off?.(); f.style.removeProperty('--vt'); f.style.removeProperty('--vb'); delete f.dataset.vl; f.style.removeProperty('scroll-behavior'); } };
}
