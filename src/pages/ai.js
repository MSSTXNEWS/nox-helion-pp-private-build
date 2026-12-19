/* NOX · ИИ-функции (DSN-201…216): сводная страница. Каждая панель — отдельный модуль src/ai-*.js, сама показывает LIVE/HOLD/OFFLINE. */
const MODS = ['orb','cascade','megactx','sleep','proactive','atelier','council','lexicon','trophies','tests','owner','offline','voice'];
export async function mount(el) {
  el.innerHTML = '<div class="page ai-page"><div class="page-h"><h1>ИИ-функции</h1></div><div id="aiGrid" class="ai-grid"></div></div>';
  const grid = el.querySelector('#aiGrid'), live = [];
  for (const m of MODS) {
    const box = document.createElement('section'); box.className = 'ai-panel'; box.dataset.ai = m; grid.append(box);
    try {
      if (!document.querySelector('link[data-ai-css="' + m + '"]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = './src/ai-' + m + '.css'; l.dataset.aiCss = m; document.head.append(l); }
      const mod = await import('../ai-' + m + '.js'); const h = mod.mount(box); if (h) live.push(h);
      const hd = box.querySelector('h1,h2,h3,h4,[role=heading]'); box.setAttribute('role', 'region'); box.setAttribute('aria-label', (hd && hd.textContent.trim()) || ('ИИ-панель: ' + m));
    } catch (e) { box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'ИИ-панель: ' + m + ' (не загрузилась)'); box.textContent = 'Панель «' + m + '» не загрузилась: ' + (e.message || e); }
  }
  return () => live.forEach((h) => { try { (h.destroy || h)?.call?.(h); } catch {} });
}
