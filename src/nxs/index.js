/* NOX · nxs — диспетчер своих экранов: 24 пространства UNIVERSE и 16 экранов атласа (код групп грузится по требованию) */
export const ATLAS = ['marketing', 'task-orchestrator', 'team-roles', 'fact-atlas', 'browser', 'cross-check-verification', 'confidence-license', 'site-factory', 'creative-3d-creative-video', 'mail-hub-messenger-hub-calls-calls-conso', 'live-translate', 'people-games-people-helion-social-people', 'contacts-relationships-history-social-hu', 'social-feed-social-profiles-social-relat', 'smart-home', 'device-tv-continuity'];
const GROUP = (id) => { if (id.startsWith('UNV-')) { const n = +id.slice(4); return n <= 8 ? () => import('./u1.js') : n <= 16 ? () => import('./u2.js') : () => import('./u3.js'); } return ATLAS.indexOf(id) < 8 ? () => import('./a1.js') : () => import('./a2.js'); };
export const screenId = (hash) => { const p = hash.replace(/^#\/?/, '').split('?')[0].split('/'); if (p[0] === 'p' && /^UNV-(0[1-9]|1\d|2[0-4])$/.test(p[1])) return p[1]; return p[0] === 'atlas' && ATLAS.includes(p[1]) ? p[1] : null; };

export async function mount(el) {
  const id = screenId(location.hash); if (!id) return null;
  let dead = false, P = null;
  const { default: pages } = await GROUP(id)();
  try { P = await pages[id](el); } catch (e) { console.error('nxs ' + id, e); el.insertAdjacentHTML('beforeend', `<p class="hold-note">Экран не открылся: ${String(e.message || e).replace(/</g, '&lt;')}</p>`); }
  if (P) { document.title = P.root.getAttribute('aria-label') + ' · NOX HELION'; if (dead) P.dispose(); }
  return () => { dead = true; P?.dispose(); };
}
