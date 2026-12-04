/* NOX overlay (ops-активация, НЕ в web-live): ```echarts / ```chart в ответах -> интерактивный график на vendor/echarts (локально, без CDN).
   Только JSON.parse (без eval), строки с "function" отбрасываются. Ошибка -> остаётся исходный блок кода. Ничего не ломает, если echarts нет. */
const BASE = new URL('../vendor/echarts/echarts.min.js', import.meta.url).href;
let loading = null; const load = () => loading || (loading = new Promise((ok, no) => { if (window.echarts) return ok(window.echarts); const s = document.createElement('script'); s.src = BASE; s.onload = () => ok(window.echarts); s.onerror = () => { loading = null; no(new Error('echarts недоступен')); }; document.head.append(s); }));
const bad = (o) => JSON.stringify(o, (k, v) => (typeof v === 'string' && /function\s*\(|=>|<script|javascript:/i.test(v)) ? (() => { throw 1; })() : v);
async function render(code) {
  const pre = code.parentElement; if (!pre || pre.dataset.noxDone) return; pre.dataset.noxDone = '1';
  let opt; try { opt = JSON.parse(code.textContent); bad(opt); } catch { return; }
  let ec; try { ec = await load(); } catch { return; }
  const card = document.createElement('figure'); card.className = 'nox-card echarts-card';
  card.innerHTML = '<div class="nox-card-h">График</div><div class="ec-host" style="width:100%;height:320px"></div>';
  try {
    pre.replaceWith(card); const h = card.querySelector('.ec-host'); const ch = ec.init(h, 'dark', { renderer: 'canvas' });
    ch.setOption({ backgroundColor: 'transparent', animation: false, ...opt }); new ResizeObserver(() => ch.resize()).observe(h);
  } catch { card.replaceWith(pre); }
}
const scan = (root) => root.querySelectorAll?.('pre > code.language-echarts, pre > code.language-chart').forEach(render);
new MutationObserver((ms) => { for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1) scan(n); }).observe(document.body, { childList: true, subtree: true });
scan(document);
