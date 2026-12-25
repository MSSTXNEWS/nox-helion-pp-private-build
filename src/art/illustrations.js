/* NOX · генеративные SVG-иллюстрации пустых состояний и узоры шапок. Только токены темы (currentColor/--accent), без фото и внешних ассетов. */
const H = (s) => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
const rnd = (seed) => () => ((seed = Math.imul(seed ^ (seed >>> 15), 2246822507) >>> 0) / 4294967296);
/* P1 (DEF-008): вместо одной общей картинки — крупная иконка Tabler (MIT, icons.js) по смыслу раздела, в кольце акцента; «HOLD» — иконка часов. */
import { icon } from '../icons.js';
const EMP = [[/project|projects/, 'folders'], [/skill/, 'bolt'], [/inbox|notif/, 'bell'], [/journal|history/, 'history'], [/book/, 'book'], [/evidence/, 'shield-check'], [/legal|law/, 'scale'], [/graph|atlas/, 'tree-structure'], [/note|doc|editor/, 'notes'], [/music/, 'music'], [/cinema|video/, 'movie'], [/photo|design|draw|atelier/, 'photo'], [/memory|brain/, 'brain'], [/board/, 'layout-kanban'], [/task|okr|habit/, 'list-check'], [/risk|decide/, 'flag'], [/finance|crm/, 'chart-line'], [/chat|advisor|consilium/, 'messages'], [/sched|agenda|remind|calendar/, 'clock']];
export function emptyArt(key = 'x', hold = false) {
  const k = String(key).toLowerCase(), ic = hold ? 'clock-countdown' : (EMP.find(([re]) => re.test(k)) || [0, 'sparkles'])[1];
  return `<span class="art-ill art-ico" aria-hidden="true">${icon(ic, 28)}</span>`;
}
export function headerArt(key = 'x') {
  return '';   /* P1 (DEF-009): размытые градиентные баннеры убраны — один тип шапки */
  const r = rnd(H(key)); const p = Array.from({ length: 5 }, (_, i) => `<circle cx="${(r() * 100) | 0}%" cy="${(r() * 100) | 0}%" r="${(60 + r() * 90) | 0}" fill="var(--accent)" opacity="${(.10 + r() * .14).toFixed(3)}"/>`).join('');
  return `<svg class="art-hd" width="100%" height="100%" preserveAspectRatio="none" aria-hidden="true" focusable="false"><defs><filter id="b${H(key)}"><feGaussianBlur stdDeviation="30"/></filter></defs><g filter="url(#b${H(key)})">${p}</g></svg>`;
}
