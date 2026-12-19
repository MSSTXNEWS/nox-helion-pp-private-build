import { mountEndpointPanel } from '../endpoint-panel.js';
/* NOX · ИИ-функции (DSN-201…216): сводная страница. Каждая панель — отдельный модуль src/ai-*.js, сама показывает LIVE/HOLD/OFFLINE. */
const MODS = ['orb','cascade','megactx','sleep','proactive','atelier','council','lexicon','trophies','tests','owner','offline','voice','moderation','scope'];
/* Модули без mount(): тонкие адаптеры. Эндпоинты модерации и AIRGAP не назначены → модули честно показывают «не подключено» (url:null), не «ok». */
const chat = () => document.querySelector('nox-chat');
const ADAPT = {
  moderation: (mod, box) => mod.mountModeration(box, { url: null }),
  scope: (mod, box) => mod.mountScope(box, { url: null }),
  stop: (mod, box) => mod.mountStop(box, { shortcut: false, getCid: () => chat()?.cid ?? null, getTurnId: () => chat()?.turnId ?? null, abortStream: () => chat()?.ctl?.abort() })
};
export async function mount(el) {
  el.innerHTML = '<div class="page ai-page"><div class="page-h"><h1>ИИ-функции</h1></div><div id="aiGrid" class="ai-grid"></div></div>';
  const grid = el.querySelector('#aiGrid'), live = [];
  for (const m of MODS) {
    const box = document.createElement('section'); box.className = 'ai-panel'; box.dataset.ai = m; grid.append(box);
    try {
      if (!document.querySelector('link[data-ai-css="' + m + '"]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = './src/ai-' + m + '.css'; l.dataset.aiCss = m; document.head.append(l); }
      const mod = await import('../ai-' + m + '.js'); const h = ADAPT[m] ? ADAPT[m](mod, box) : mod.mount(box); if (h) live.push(h);
      const hd = box.querySelector('h1,h2,h3,h4,[role=heading]'); box.setAttribute('role', 'region'); box.setAttribute('aria-label', (hd && hd.textContent.trim()) || ('ИИ-панель: ' + m));
    } catch (e) { box.setAttribute('role', 'region'); box.setAttribute('aria-label', 'ИИ-панель: ' + m + ' (не загрузилась)'); box.textContent = 'Панель «' + m + '» не загрузилась: ' + (e.message || e); }
  }
  const vh = document.createElement('div'); el.querySelector('.ai-page').append(vh);
  live.push(mountEndpointPanel(vh, { title: 'Голос: движки и Smart Turn (сервер K1)', items: [{ id: 'vs', label: 'Показать TTS и Smart Turn', url: '/v7/voice/status', render: (d) => { const t = d?.tts ?? d?.tts_engines; const list = Array.isArray(t) ? t.map((x) => typeof x === 'string' ? x : x?.name).filter(Boolean) : []; return (list.length ? 'TTS: ' + list.join(', ') : 'TTS: нет данных') + (d?.smart_turn != null ? ' · Smart Turn: ' + (d.smart_turn ? 'вкл' : 'выкл') : ' · Smart Turn: нет данных'); } }] }));
  return () => live.forEach((h) => { try { (h.destroy || h)?.call?.(h); } catch {} });
}
