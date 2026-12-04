/* NOX mobile: космо-сцены. Процедурная SVG-графика (без растров и CDN): туманность, планета с кольцом, орбиты, звёзды.
   Детерминирована по seed: один и тот же пост всегда получает ту же сцену. Палитры светлые (ВК+Додо), «ночная» — для белого текста поверх (контраст >= 4.5). */
let _n = 0;
const rng = (seed) => { let s = 2166136261; const str = String(seed); for (let i = 0; i < str.length; i++) { s ^= str.charCodeAt(i); s = Math.imul(s, 16777619); } return () => { s += 0x6D2B79F5; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
export const PALETTES = {
  dawn:   { a: '#fff4e6', b: '#ffd7a8', n1: '#ffb36b', n2: '#ff8a3d', p1: '#ffd08a', p2: '#e5731d', star: '#c2570a', ring: '#fff2dc', dark: false },
  violet: { a: '#f3eeff', b: '#cdbfff', n1: '#a78bfa', n2: '#7a5af8', p1: '#d8ccff', p2: '#5b3fd1', star: '#5b3fd1', ring: '#f1ecff', dark: false },
  lagoon: { a: '#e8f8f6', b: '#b3e5df', n1: '#5fcfc4', n2: '#2aa198', p1: '#bff0ea', p2: '#12766e', star: '#12766e', ring: '#e9faf8', dark: false },
  rose:   { a: '#fff0f3', b: '#ffc2d1', n1: '#ff8fab', n2: '#e5446d', p1: '#ffd0dc', p2: '#b82a50', star: '#b82a50', ring: '#fff1f5', dark: false },
  night:  { a: '#15123a', b: '#2b2166', n1: '#5b3fd1', n2: '#ff8a3d', p1: '#ffb36b', p2: '#c4571a', star: '#ffffff', ring: '#ffd9b0', dark: true }
};
const ORDER = ['dawn', 'violet', 'lagoon', 'rose'];
export const paletteFor = (seed) => ORDER[Math.floor(rng('p' + seed)() * ORDER.length)];
/* kind: 'nebula' (по умолчанию), 'planet', 'orbit', 'dawn' (горизонт-восход) */
export function scene(seed, opts = {}) {
  const r = rng(seed), id = 'sc' + (++_n), P = PALETTES[opts.palette || paletteFor(seed)], kind = opts.kind || ['nebula', 'planet', 'orbit', 'dawn'][Math.floor(r() * 4)];
  const W = 320, H = opts.h || 200; let g = '';
  g += `<defs><linearGradient id="${id}b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${P.a}"/><stop offset="1" stop-color="${P.b}"/></linearGradient>
  <radialGradient id="${id}n1"><stop offset="0" stop-color="${P.n1}" stop-opacity=".85"/><stop offset="1" stop-color="${P.n1}" stop-opacity="0"/></radialGradient>
  <radialGradient id="${id}n2"><stop offset="0" stop-color="${P.n2}" stop-opacity=".6"/><stop offset="1" stop-color="${P.n2}" stop-opacity="0"/></radialGradient>
  <radialGradient id="${id}p" cx=".34" cy=".3" r=".8"><stop offset="0" stop-color="${P.p1}"/><stop offset=".6" stop-color="${P.p2}"/><stop offset="1" stop-color="${P.p2}" stop-opacity=".9"/></radialGradient>
  <radialGradient id="${id}sh" cx=".7" cy=".7" r=".7"><stop offset=".5" stop-color="#0b0b1a" stop-opacity="0"/><stop offset="1" stop-color="#0b0b1a" stop-opacity=".38"/></radialGradient></defs>`;
  g += `<rect width="${W}" height="${H}" fill="url(#${id}b)"/>`;
  /* туманности */
  const nb = 2 + Math.floor(r() * 2);
  for (let i = 0; i < nb; i++) { const cx = r() * W, cy = r() * H, rr = 90 + r() * 110; g += `<ellipse cx="${cx.toFixed(0)}" cy="${cy.toFixed(0)}" rx="${rr.toFixed(0)}" ry="${(rr * (.5 + r() * .5)).toFixed(0)}" transform="rotate(${(r() * 90 - 45).toFixed(0)} ${cx.toFixed(0)} ${cy.toFixed(0)})" fill="url(#${id}${i % 2 ? 'n2' : 'n1'})"/>`; }
  /* звёзды */
  const ns = P.dark ? 46 : 26;
  for (let i = 0; i < ns; i++) { const x = r() * W, y = r() * H, s = .5 + r() * 1.5, o = P.dark ? .45 + r() * .55 : .25 + r() * .4; g += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${s.toFixed(1)}" fill="${P.star}" opacity="${o.toFixed(2)}"/>`; }
  for (let i = 0; i < 3; i++) { const x = r() * W, y = r() * H, s = 3 + r() * 3; g += `<path d="M${x.toFixed(0)} ${(y - s * 2).toFixed(0)}L${(x + s * .5).toFixed(0)} ${(y - s * .5).toFixed(0)}L${(x + s * 2).toFixed(0)} ${y.toFixed(0)}L${(x + s * .5).toFixed(0)} ${(y + s * .5).toFixed(0)}L${x.toFixed(0)} ${(y + s * 2).toFixed(0)}L${(x - s * .5).toFixed(0)} ${(y + s * .5).toFixed(0)}L${(x - s * 2).toFixed(0)} ${y.toFixed(0)}L${(x - s * .5).toFixed(0)} ${(y - s * .5).toFixed(0)}Z" fill="${P.star}" opacity="${P.dark ? .9 : .5}"/>`; }
  const planet = (cx, cy, pr, ring) => {
    let s = '';
    if (ring) s += `<ellipse cx="${cx}" cy="${cy}" rx="${pr * 1.9}" ry="${pr * .42}" transform="rotate(-18 ${cx} ${cy})" fill="none" stroke="${P.ring}" stroke-width="${Math.max(3, pr * .12)}" opacity=".55"/>`;
    s += `<circle cx="${cx}" cy="${cy}" r="${pr}" fill="url(#${id}p)"/><circle cx="${cx}" cy="${cy}" r="${pr}" fill="url(#${id}sh)"/>`;
    s += `<ellipse cx="${cx - pr * .3}" cy="${cy - pr * .38}" rx="${pr * .28}" ry="${pr * .14}" fill="#fff" opacity=".35" transform="rotate(-25 ${cx - pr * .3} ${cy - pr * .38})"/>`;
    if (ring) s += `<path d="M${cx - pr * 1.9} ${cy + pr * .2}A${pr * 1.9} ${pr * .42} -18 0 0 ${cx + pr * 1.9} ${cy - pr * .2}" transform="rotate(0)" fill="none" stroke="${P.ring}" stroke-width="${Math.max(3, pr * .12)}" opacity=".8" clip-path="inset(50% 0 0 0)"/>`;
    return s;
  };
  if (kind === 'planet') { const pr = 38 + r() * 26; g += planet(Math.round(W * (.58 + r() * .26)), Math.round(H * (.42 + r() * .2)), Math.round(pr), r() > .4); const mr = 8 + r() * 8; g += `<circle cx="${Math.round(W * .2)}" cy="${Math.round(H * .3)}" r="${mr.toFixed(0)}" fill="url(#${id}p)" opacity=".85"/>`; }
  else if (kind === 'orbit') { const cx = W * .5, cy = H * .55; for (let i = 1; i <= 3; i++) g += `<ellipse cx="${cx}" cy="${cy}" rx="${40 + i * 38}" ry="${14 + i * 15}" transform="rotate(${-14 + i * 4} ${cx} ${cy})" fill="none" stroke="${P.star}" stroke-width="1" stroke-dasharray="${i === 2 ? '' : '3 5'}" opacity=".35"/>`; g += `<circle cx="${cx}" cy="${cy}" r="26" fill="url(#${id}p)"/><circle cx="${cx}" cy="${cy}" r="26" fill="url(#${id}sh)"/>`; for (let i = 0; i < 3; i++) { const a = r() * 6.28, k = 1 + (i % 3); g += `<circle cx="${(cx + Math.cos(a) * (40 + k * 38)).toFixed(0)}" cy="${(cy + Math.sin(a) * (14 + k * 15)).toFixed(0)}" r="${4 + i * 2}" fill="${P.p2}"/>`; } }
  else if (kind === 'dawn') { const cx = W * (.3 + r() * .4), pr = 70 + r() * 20; g += `<circle cx="${cx.toFixed(0)}" cy="${(H + 10).toFixed(0)}" r="${(pr * 2.1).toFixed(0)}" fill="url(#${id}n1)"/><circle cx="${cx.toFixed(0)}" cy="${(H + 26).toFixed(0)}" r="${pr.toFixed(0)}" fill="url(#${id}p)"/><circle cx="${cx.toFixed(0)}" cy="${(H + 26).toFixed(0)}" r="${pr.toFixed(0)}" fill="url(#${id}sh)"/><circle cx="${(W * .82).toFixed(0)}" cy="${(H * .24).toFixed(0)}" r="14" fill="url(#${id}p)"/>`; }
  else { g += planet(Math.round(W * (.18 + r() * .2)), Math.round(H * (.62 + r() * .2)), 22 + Math.round(r() * 10), false); }
  const cls = opts.cls ? ' ' + opts.cls : '';
  return `<svg class="scn${cls}" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">${g}</svg>`;
}
/* круглая сцена для историй/аватаров */
export const scenePip = (seed, palette) => scene(seed, { kind: 'planet', h: 200, palette, cls: 'pip' });
