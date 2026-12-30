// NOX · доводка до референсов, группа 1 (ref05/14/15/16/20/22): приборная композиция вокруг рабочих страниц.
// Всё здесь — декор (aria-hidden, без цифр и значений): рейки по краям, сцена над контентом, полоса под контентом.
// Рабочая разметка страниц не трогается: узлы добавляются прямо в #view и body.
const PI2 = Math.PI * 2, REDUCE = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const C = { a: '#ff9d4a', s: '#d9bd93', r: '#d8402f', d: '#b0764a', g: '#2a1f18', k: '#0b0807' };
const COL = [C.a, C.s, C.r, C.d];
let R = Math.random;
const seed = (n) => { let s = n * 9301 + 49297; R = () => ((s = (s * 16807) % 2147483647) / 2147483647); };
const rnd = (a, b) => a + R() * (b - a), ri = (a, b) => Math.floor(rnd(a, b + 1)), pick = (a) => a[ri(0, a.length - 1)];
const f = (n) => Math.round(n * 10) / 10;
const rep = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join('');
const svg = (w, h, body, cls = '', fit = 'xMidYMid meet') => `<svg class="${cls}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="${fit}">${body}</svg>`;
const pol = (cx, cy, r, a) => [f(cx + r * Math.cos(a)), f(cy + r * Math.sin(a))];
const arc = (cx, cy, r, a, b) => `M${pol(cx, cy, r, a)}A${r} ${r} 0 ${b - a > Math.PI ? 1 : 0} 1 ${pol(cx, cy, r, b)}`;
const path = (d, c = C.a, w = 1, extra = '') => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" ${extra}/>`;
const circ = (x, y, r, c = C.a, w = 1, fill = 'none', extra = '') => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${c}" stroke-width="${w}" ${extra}/>`;
const box = (x, y, w, h, fill = 'none', c = 'none', extra = '') => `<rect x="${f(x)}" y="${f(y)}" width="${f(w)}" height="${f(h)}" fill="${fill}" stroke="${c}" ${extra}/>`;

/* вместо подписей — тонкие штрихи-строки и деления; настоящие подписи только короткими словами */
const glyphPath = (x, y, n, s) => { if (s >= 14) return `M${f(x)} ${f(y)}h${f(n * s * .8)}` + rep(n * 2 + 1, (i) => `M${f(x + i * n * s * .4 / n)} ${f(y)}v${i % 2 ? -3 : -7}`); let X = x, d = ''; const end = x + n * s * .8; while (X < end - 2) { const w = Math.min(end - X, rnd(s * .7, s * 2.4)); d += `M${f(X)} ${f(y - s / 2)}h${f(w)}`; X += w + s * .5; } return d; };
const gl = (n = 8, s = 7, c = C.s) => `<svg class="r9-gl" width="${f(n * s * .85)}" height="${s + 2}" viewBox="0 0 ${f(n * s * .85)} ${s + 2}">${path(glyphPath(.5, s + 1, n, s), c, 1)}</svg>`;
const word = (t, cls = '') => `<span class="r9-w ${cls}">${t}</span>`;
const HEADS = ['Сигнал', 'Контур', 'Обзор', 'Канал', 'Шкала', 'Поток', 'Поле', 'Связи', 'Ритм', 'Сектор'];
let hn = 0;
const lines = (n, lo = 6, hi = 16, c = C.d) => `<div class="r9-lines">${rep(n, () => gl(ri(lo, hi), 6, c))}</div>`;

/* ---------- приборы ---------- */
const panel = (body, cls = '', head = true) => `<div class="r9-p ${cls}">${head ? `<div class="r9-h">${word(HEADS[hn++ % HEADS.length], 'r9-cap')}<i></i><b></b></div>` : ''}${body}</div>`;
function dial(size = 200, o = {}) {
  const c = size / 2, q = c - 4;
  let b = circ(c, c, q, C.d, 1, 'none', 'opacity=".5"');
  b += `<g class="r9-spin">${rep(36, (i) => { const a = i / 36 * PI2; return R() < .22 ? '' : path(arc(c, c, q - 7, a, a + .11), R() < .12 ? C.r : C.a, 8, 'opacity=".75"'); })}</g>`;
  b += `<g class="r9-spin r9-rev">${path(rep(72, (i) => { const a = i / 72 * PI2; return `M${pol(c, c, q - 17, a)}L${pol(c, c, q - (i % 6 ? 21 : 26), a)}`; }), C.s, 1)}${path(arc(c, c, q - 31, .3, 2.4), C.a, 3)}${path(arc(c, c, q - 31, 3.2, 5.5), C.d, 3)}</g>`;
  if (o.dots) b += `<g class="r9-spin r9-slow">${rep(4, (k) => { const rr = (q - 40) * (1 - k * .2), n = Math.max(6, Math.round(rr / 4.6)); return rep(n, (i) => { const a = i / n * PI2 + k; const [x, y] = pol(c, c, rr, a); return circ(x, y, Math.max(2, rr / 16), C.a, 1, R() < .45 ? C.a : 'none', 'opacity=".85"'); }); })}</g>`;
  else b += rep(3, (k) => circ(c, c, (q - 42) * (1 - k * .28), k === 1 ? C.a : C.d, 1, 'none', k === 1 ? 'stroke-dasharray="3 6"' : ''));
  b += `<g class="r9-spin r9-fast">${path(`M${c} ${c}L${pol(c, c, q - 34, -1)}`, C.s, 2)}</g>` + circ(c, c, size * .09, C.a, 3, C.k) + circ(c, c, size * .03, C.s, 1, C.s);
  return svg(size, size, b, 'r9-dial');
}
function radar(size = 110) {
  const c = size / 2, q = c - 6, n = 6, P = (r, i) => pol(c, c, r, i / n * PI2 - 1.57).join(' ');
  let b = rep(4, (k) => path('M' + Array.from({ length: n }, (_, i) => P(q * (k + 1) / 4, i)).join('L') + 'Z', C.d, .8));
  b += rep(n, (i) => path(`M${c} ${c}L${P(q, i)}`, C.d, .8));
  b += `<g class="r9-breathe"><path d="M${Array.from({ length: n }, (_, i) => P(q * rnd(.3, .95), i)).join('L')}Z" fill="${C.a}" fill-opacity=".3" stroke="${C.a}" stroke-width="1.5"/><path d="M${Array.from({ length: n }, (_, i) => P(q * rnd(.15, .7), i)).join('L')}Z" fill="${C.r}" fill-opacity=".35" stroke="${C.r}"/></g>`;
  b += path(arc(c, c, c - 2, rnd(0, 2), rnd(3.5, 6)), C.s, 2);
  return svg(size, size, b, 'r9-radar');
}
const wave = (w = 160, h = 34, n = 46) => svg(w, h, rep(n, (i) => { const v = Math.max(2, Math.abs(Math.sin(i * .7) * rnd(.3, 1)) * h); return `<rect class="r9-eq" style="animation-delay:${f(-R() * 2)}s" x="${f(i * w / n)}" y="${f((h - v) / 2)}" width="${f(w / n * .55)}" height="${f(v)}" fill="${R() < .1 ? C.r : C.s}"/>`; }), 'r9-wave', 'none');
const hist = (w = 260, h = 90, n = 34, c = C.a) => { let v = .5; return svg(w, h, rep(5, (i) => path(`M0 ${f(h * i / 5)}H${w}`, C.g, 1)) + rep(n, (i) => { v = Math.min(1, Math.max(.12, v + rnd(-.25, .25))); return `<rect class="r9-grow" style="animation-delay:${f(-R() * 5)}s" x="${f(i * w / n)}" y="${f(h - v * h * .92)}" width="${f(w / n * .7)}" height="${f(v * h * .92)}" fill="${c}" opacity="${f(rnd(.55, 1))}"/>`; }) + path(`M0 ${h - .5}H${w}`, C.s, 1), 'r9-hist', 'none'); };
function curve(w = 280, h = 100, c = C.a, dots = true) {
  const n = 7, pts = Array.from({ length: n }, (_, i) => [f(6 + i * (w - 12) / (n - 1)), f(h - 12 - (i / n * .5 + rnd(.05, .45)) * (h - 24))]), d = 'M' + pts.map((p) => p.join(' ')).join('L');
  return svg(w, h, rep(5, (i) => path(`M0 ${f(8 + i * (h - 12) / 4)}H${w}`, C.g, 1)) + `<path d="${d}L${w - 6} ${h}L6 ${h}Z" fill="${c}" opacity=".16"/>` + path(d, c, 2.2, 'class="r9-draw" pathLength="100"') + (dots ? pts.map(([x, y]) => circ(x, y, 3, c, 1.5, C.s)).join('') : ''), 'r9-curve', 'none');
}
const spark = (c = C.a, w = 90, h = 30) => { let y = h * .6; const d = 'M' + Array.from({ length: 12 }, (_, i) => { y = Math.min(h - 2, Math.max(2, y + rnd(-9, 8))); return `${f(i * w / 11)} ${f(y)}`; }).join('L'); return svg(w, h, path(d, c, 1.8, 'class="r9-draw" pathLength="100"'), 'r9-spark', 'none'); };
function donut(size = 110, th = 13) {
  const c = size / 2, q = c - th / 2 - 2; let a = -1.57, b = circ(c, c, q, C.g, th);
  [C.a, C.s, C.r, C.d].forEach((col, i) => { const l = [2.6, 1.7, .7, .9][i]; b += path(arc(c, c, q, a, a + l), col, th); a += l + .09; });
  return svg(size, size, `<g class="r9-spin r9-slow">${b}</g>` + circ(c, c, q - th, C.d, 1, 'none', 'stroke-dasharray="2 5"') + path(glyphPath(c - 17, c + 5, 4, 10), C.s, 1.4), 'r9-donut');
}
const bars = (n = 4) => `<div class="r9-bars">${rep(n, (i) => `<div>${gl(ri(7, 14), 7)}<span><i style="width:${ri(28, 88)}%;background:${COL[i % 3]}"></i></span></div>`)}</div>`;
const tiles = (cols, rows, hot = []) => `<div class="r9-tiles" style="grid-template-columns:repeat(${cols},1fr)">${rep(cols * rows, (i) => `<i class="${hot.includes(i) ? 'h' : i === cols * rows - 1 ? 'e' : ''}" style="animation-delay:${f(-R() * 9)}s">${i === cols * rows - 1 ? '' : svg(44, 30, box(4, 6, 12, 9, C.k) + path('M17 10.500l5-4v9z', C.k, 1.500) + path(glyphPath(25, 15, 3, 8), C.k, 1.8) + path(glyphPath(5, 24, 8, 5), C.k, 1), '', 'none')}</i>`)}</div>`;
const mixer = (n = 9) => svg(n * 16, 70, rep(n, (i) => { const x = i * 16 + 8, y = rnd(8, 52); return box(x - 5, 2, 10, 64, C.k, C.d) + box(x - 3, y, 6, 66 - y - 2, i % 4 === 1 ? C.r : C.a, 'none', `class="r9-grow" style="animation-delay:${f(-R() * 4)}s" opacity=".8"`) + box(x - 6, y - 2, 12, 3, C.s); }), 'r9-mix', 'none');
const sliders = (n = 3) => svg(150, n * 22, rep(n, (i) => { const y = i * 22 + 14, x = rnd(30, 120); return path(glyphPath(2, y - 6, 7, 6), C.s, 1) + path(`M2 ${y}H148`, C.d, 2) + path(`M2 ${y}H${f(x)}`, i === 1 ? C.r : C.a, 2) + box(x - 3, y - 5, 6, 10, C.s); }), 'r9-sl');
const wheels = (n = 4) => `<div class="r9-wheels">${rep(n, (i) => `<div>${gl(6, 7, C.k)}<span>${svg(70, 70, circ(35, 35, 30, [C.a, C.s, C.r, C.d][i % 4], 7) + `<g class="r9-spin ${i % 2 ? 'r9-rev' : ''}">${path(arc(35, 35, 22, 0, 2.2), C.s, 3)}${path(arc(35, 35, 22, 3, 5), C.a, 3)}</g>` + circ(35, 35, 14, C.d, 1, C.k) + path('M29 35h12M35 29v12', C.s, 1) + circ(35, 35, 4, C.r, 1, C.r))}${mixer(3)}</span></div>`)}</div>`;
const branch = () => { const n = 8; return svg(220, 180, rep(5, (i) => path(glyphPath(8, 22 + i * 14, 8, 7), C.s, 1) + path(`M62 ${18 + i * 14}C120 ${18 + i * 14} 100 ${120 + i * 9} 180 ${120 + i * 9}`, i === 3 ? C.r : C.s, 1.5, 'class="r9-flow"')) + rep(n - 3, (i) => path(glyphPath(8, 110 + i * 14, 9, 7), C.d, 1)) + box(184, 114, 10, 48, C.s) + path(glyphPath(6, 12, 6, 11), C.a, 1.8), 'r9-branch'); };
const rotor = () => svg(120, 120, `<g class="r9-spin r9-slow">${rep(3, (i) => { const [x, y] = pol(60, 60, 34, i * 2.094 - 1.57); return path(`M60 60L${x} ${y}`, C.s, 22, 'stroke-linecap="round" opacity=".35"') + circ(x, y, 13, C.s, 2, C.k) + circ(x, y, 5, C.a, 2); })}</g>` + circ(60, 60, 17, C.a, 4, C.k) + circ(60, 60, 8, C.s, 1, 'none', 'stroke-dasharray="3 3"'), 'r9-rotor');
const lens = (hot = C.r) => svg(160, 160, circ(80, 80, 74, C.s, 2) + `<g class="r9-spin">${rep(60, (i) => { const a = i / 60 * PI2; return path(`M${pol(80, 80, 44, a)}L${pol(80, 80, rnd(52, 70), a)}`, i % 9 ? C.a : hot, 2); })}</g>` + circ(80, 80, 40, hot, 1.5) + path('M58 62q22-18 44 0v36q-22 18-44 0zM66 80h28M80 60v40', C.s, 1.5) + path('M80 2v24M80 134v24M2 80h24M134 80h24', C.s, 1.5), 'r9-lens');
const scopeGrid = (w = 130, h = 120) => svg(w, h, rep(9, (i) => path(`M${f(i * w / 8)} 0V${h}`, C.g, 1) + path(`M0 ${f(i * h / 8)}H${w}`, C.g, 1)) + rep(12, () => box(ri(1, 7) * w / 8 - 2.5, ri(1, 7) * h / 8 - 2.5, 5, 5, 'none', C.s)) + circ(w * .5, h * .46, 12, 'none', 0, C.r, 'opacity=".45" class="r9-pulse"') + circ(w * .5, h * .46, 3, C.s, 1) + `<path class="r9-scan" d="M0 0H${w}" stroke="${C.a}" stroke-width="1.5"/>`, 'r9-grid', 'none');
const contour = () => svg(100, 66, box(.5, .5, 99, 65, C.k, C.d) + rep(6, (i) => { let y = 8 + i * 10; return path('M0 ' + f(y) + rep(5, (k) => { const x = (k + 1) * 20; y += rnd(-7, 7); return `S${x - 10} ${f(y + rnd(-6, 6))} ${x} ${f(y)}`; }), i === 3 ? C.a : C.d, i === 3 ? 1.400 : .8); }) + rep(4, () => circ(ri(12, 88), ri(10, 56), 2.5, C.a, 1.2)), 'r9-map');
const fan = () => svg(100, 56, rep(3, (i) => path(arc(50, 54, 22 + i * 13, 3.14, 6.28), i === 2 ? C.s : C.d, i === 2 ? 1.5 : 5)) + `<g class="r9-sweep">${path('M50 54L50 8', C.a, 2)}</g>` + rep(5, (i) => { const [x, y] = pol(50, 54, 46, 3.5 + i * .55); return box(x - 3, y - 3, 6, 5, i === 1 ? C.r : C.s); }), 'r9-fan');
const toggles = () => `<div class="r9-toggles">${rep(2, (i) => `<div>${gl(6, 7, i ? C.a : C.d)}<span>${svg(30, 30, circ(15, 15, 11, C.s, 3, 'none', 'stroke-dasharray="4 3"') + circ(15, 15, 5, i ? C.a : C.d, 2, i ? C.a : 'none'))}${gl(3, 13, i ? C.a : C.d)}</span></div>`)}</div>`;
const sun = (s = 58) => svg(s, s, `<g class="r9-spin r9-slow">${rep(40, (i) => { const a = i / 40 * PI2; return path(`M${pol(s / 2, s / 2, s * .36, a)}L${pol(s / 2, s / 2, s * rnd(.4, .5), a)}`, i % 5 ? C.a : C.s, 1); })}</g>` + circ(s / 2, s / 2, s * .32, C.a, 2.5, '#000'), 'r9-sun');
const badge = () => `<div class="r9-badge">${sun()}<div>${word('Обзор', 'r9-b')}${gl(12, 6, C.d)}</div></div>`;
const module = (ico) => `<div class="r9-mod"><div>${gl(ri(6, 9), 8)}${gl(ri(9, 13), 5, C.d)}</div>${ico}</div>`;
const icoDots = () => svg(34, 34, path('M5 17h24M17 5l8 12-8 12', C.s, 1.5) + [[5, 17], [17, 5], [29, 17], [17, 29]].map(([x, y]) => circ(x, y, 3.500, C.s, 1.5, C.k)).join(''));
const icoDrops = () => svg(34, 34, [C.a, C.s, C.r].map((c, i) => `<path d="M4 ${6 + i * 11}q8-5 16 0l-4 5h-12z" fill="${c}"/>`).join(''));
const icoShip = () => svg(40, 34, path('M2 18l18-11 18 11-18 6z', C.s, 1.5) + `<path d="M2 18l18-11 18 11z" fill="${C.a}" opacity=".5"/>` + path('M12 27v5M20 27v6M28 27v5', C.a, 1.5));
const icoWarn = () => svg(34, 34, circ(17, 17, 14, C.s, 1.5) + `<g class="r9-spin r9-slow">${rep(3, (i) => path(arc(17, 17, 8, i * 2.094, i * 2.094 + 1.1), C.a, 8))}</g>` + circ(17, 17, 2.500, C.s, 1, C.k));
const ruler = () => `<div class="r9-ruler">${svg(600, 16, path('M0 8H600', C.d, 1) + rep(100, (i) => path(`M${i * 6} 8v${i % 10 ? 3 : -6}`, C.d, 1)) + rep(9, () => box(ri(2, 590), 5, 5, 5, pick(COL))), '', 'none')}</div>`;
const code = (rows = 9, cols = 3) => `<div class="r9-code">${rep(cols, () => `<div>${rep(rows, () => gl(ri(3, 7), 6, R() < .12 ? C.a : C.d))}</div>`)}</div>`;
const listCards = (n = 4) => `<div class="r9-cards">${rep(n, (i) => `<div style="border-left-color:${COL[i % 3]}">${gl(ri(6, 8), 8, COL[i % 3])}<p>${svg(34, 34, circ(17, 17, 15, C.d, 1, C.g) + circ(17, 13, 5, C.s, 1.5) + path('M7 28q10-14 20 0', C.s, 1.5))}<span>${gl(ri(10, 14), 7)}${gl(ri(8, 12), 6, C.d)}${gl(ri(8, 13), 6, C.d)}</span></p></div>`)}<em>${gl(10, 8, C.s)}</em></div>`;
const alerts = (n = 3) => `<div class="r9-alerts">${rep(n, (i) => `<div><b style="background:${[C.r, C.a, C.d][i % 3]}"></b><span>${gl(ri(10, 15), 7)}${gl(ri(12, 18), 5, C.d)}${gl(ri(8, 14), 5, C.d)}</span></div>`)}<em>${gl(9, 8, C.s)}</em></div>`;
const legend = (n = 4) => `<div class="r9-legend">${rep(n, (i) => `<div><i style="background:${COL[i % 4]}"></i>${gl(ri(8, 13), 7)}</div>`)}</div>`;
const chips = (n = 5, names) => `<div class="r9-chips">${rep(n, (i) => `<div>${svg(20, 20, [circ(10, 10, 7, C.a, 1.5) + circ(10, 10, 2.500, C.a, 1, C.a), path('M10 2l8 8-8 8-8-8z', C.a, 1.5), path('M10 2l2 6h6l-5 4 2 6-5-4-5 4 2-6-5-4h6z', C.a, 1.2), box(3, 4, 14, 10, 'none', C.a) + path('M7 18h6', C.a, 1.5), path('M3 9l7-6 7 6v8H3z', C.a, 1.5)][i % 5])}${names ? word(names[i]) : gl(ri(9, 15), 7)}</div>`)}</div>`;
const worldMap = () => { const blobs = [[60, 34, 34, 18], [88, 76, 17, 26], [160, 32, 22, 13], [166, 66, 22, 24], [222, 36, 46, 22], [258, 84, 18, 11]]; let b = ''; blobs.forEach(([x, y, a, c]) => { for (let i = -a; i <= a; i += 5) for (let j = -c; j <= c; j += 5) if ((i / a) ** 2 + (j / c) ** 2 < rnd(.6, 1.25)) b += circ(x + i, y + j, 1.4, 'none', 0, C.d); }); return svg(300, 104, b + [[58, 34], [92, 72], [162, 30], [224, 40], [256, 84]].map(([x, y], i) => circ(x, y, 7, C.a, 1.2, 'none', `class="r9-pulse" style="animation-delay:${-i * .6}s"`) + circ(x, y, 2.5, C.s, 1, C.a)).join(''), 'r9-world'); };
const person = () => svg(150, 62, box(.5, .5, 149, 61, C.k, C.d) + circ(30, 25, 13, C.s, 1.5) + path('M10 58q4-22 20-22t20 22M20 24h20', C.s, 1.5) + rep(26, (i) => { const h = rnd(3, 30); return box(62 + i * 3.2, 31 - h / 2, 1.600, h, C.d, 'none', `class="r9-eq" style="animation-delay:${f(-R() * 2)}s"`); }), 'r9-person');
const transport = () => `<div class="r9-transport"><div>${gl(6, 12)}${gl(11, 6, C.d)}</div>${svg(360, 56, rep(26, (i) => box(8 + i * 13.5, rnd(8, 40), 5, 5, 'none', i % 7 === 3 ? C.a : C.d)) + path('M0 30H360M60 30v26M200 30v26M300 30v26', C.g, 1), 'r9-track', 'none')}<span>${['M30 6L16 18L30 30zM16 6L2 18L16 30z', 'M24 4L6 18L24 32z', 'M8 4L26 18L8 32z', 'M2 6L16 18L2 30zM16 6L30 18L16 30z'].map((d) => svg(34, 36, path(d, C.s, 1.5))).join('')}</span></div>`;
const timeline = () => `<div class="r9-timeline">${svg(600, 34, path('M0 9H600M0 25H600', C.d, 1) + rep(80, (i) => path(`M${i * 7.5} 25v${i % 8 ? 3 : 7}`, C.d, 1)) + `<g class="r9-cursor">${box(0, 1, 7, 32, C.r)}</g>`, '', 'none')}</div>`;
const metric = (i) => `<div class="r9-p r9-metric">${gl(ri(9, 13), 8)}${gl(ri(3, 4), 24, C.s)}<div>${gl(ri(10, 14), 6, [C.a, C.d][i % 2])}${spark(i % 2 ? C.r : C.a)}</div></div>`;
const WORDS = ['Инструкции', 'Файлы', 'Диалоги', 'Задачи', 'Этапы'];
const iconStat = (i) => `<div class="r9-istat">${svg(30, 30, [circ(11, 10, 5, C.a, 1.5) + circ(21, 12, 4, C.a, 1.5) + path('M2 27q9-14 18 0M18 22q7-5 11 5', C.a, 1.5), path('M2 15q13-17 26 0q-13 17-26 0z', C.a, 1.5) + circ(15, 15, 4, C.a, 1.5, C.a), circ(15, 12, 9, C.a, 1.5) + path('M9 19l-3 9 9-4 9 4-3-9', C.a, 1.5), path('M4 26V18M12 26V12M20 26V15M27 26V5M3 14l9-8 7 4 8-8', C.a, 1.8)][i % 4])}${word(WORDS[i % 4])}${gl(ri(6, 9), 6, C.d)}${gl(ri(6, 10), 6, C.d)}</div>`;
const corners = '<b class="r9-c"></b>';

/* ---------- холсты: нейрооблако (ref05), сеть-глобус (ref15), своя «кинокартина» Гьеди Прайм (ref22), карта-город (ref14) ---------- */
function cv(el, w, h) { const k = Math.min(devicePixelRatio || 1, 1.5); el.width = w * k; el.height = h * k; const g = el.getContext('2d'); g.setTransform(k, 0, 0, k, 0, 0); return g; }
function cloud(el, size) {
  const g = cv(el, size, size), c = size / 2; g.globalCompositeOperation = 'lighter';
  const hubs = Array.from({ length: 13 }, (_, i) => ({ a: i / 13 * PI2 + rnd(-.2, .2), r: rnd(.16, .34) * size, col: i % 5 === 2 ? '216,64,47' : i % 3 === 1 ? '226,200,160' : '255,150,64' }));
  hubs.forEach((h) => {
    const hx = c + Math.cos(h.a) * h.r, hy = c + Math.sin(h.a) * h.r;
    for (let k = 0; k < 5; k++) { g.strokeStyle = `rgba(${h.col},.35)`; g.lineWidth = 1.3; g.beginPath(); g.moveTo(c + rnd(-8, 8), c + rnd(-8, 8)); g.quadraticCurveTo(c + rnd(-50, 50), c + rnd(-50, 50), hx, hy); g.stroke(); }
    for (let k = 0; k < 85; k++) { const a = h.a + rnd(-.34, .34), r = Math.min(size * .485, h.r + rnd(.04, .24) * size), x = c + Math.cos(a) * r, y = c + Math.sin(a) * r; g.strokeStyle = `rgba(${h.col},${rnd(.08, .34)})`; g.lineWidth = .8; g.beginPath(); g.moveTo(hx, hy); g.quadraticCurveTo(c + Math.cos(h.a) * (r * .86), c + Math.sin(h.a) * (r * .86), x, y); g.stroke(); g.fillStyle = `rgba(${h.col},.9)`; g.fillRect(x - 1, y - 1, 2, 2); }
    g.fillStyle = `rgba(${h.col},1)`; g.beginPath(); g.arc(hx, hy, 3, 0, PI2); g.fill();
  });
  for (let i = 0; i < 240; i++) { g.fillStyle = `rgba(255,200,150,${rnd(.1, .7)})`; const a = rnd(0, PI2), r = Math.sqrt(R()) * size * .47; g.fillRect(c + Math.cos(a) * r, c + Math.sin(a) * r, 1.4, 1.4); }
}
function globe(el, size) {
  const g = cv(el, size, size), c = size / 2, q = size * .47;
  const sph = g.createRadialGradient(c * .7, c * .6, 4, c, c, q); sph.addColorStop(0, '#3a2414'); sph.addColorStop(1, '#0b0705'); g.fillStyle = sph; g.beginPath(); g.arc(c, c, q, 0, PI2); g.fill();
  g.strokeStyle = 'rgba(255,157,74,.28)'; for (let i = 1; i < 6; i++) { g.beginPath(); g.ellipse(c, c, q * Math.abs(Math.cos(i * Math.PI / 6)) + 1, q, 0, 0, PI2); g.stroke(); g.beginPath(); g.ellipse(c, c - q + i * q / 3, Math.sqrt(Math.max(1, q * q - (i * q / 3 - q) ** 2)), q * .06, 0, 0, PI2); g.stroke(); }
  const P = Array.from({ length: 46 }, () => { const a = rnd(0, PI2), r = Math.sqrt(R()) * q * .95; return [c + Math.cos(a) * r, c + Math.sin(a) * r]; });
  P.forEach(([x, y], i) => { P.slice(i + 1).forEach(([u, v]) => { if (Math.hypot(u - x, v - y) < q * .42) { g.strokeStyle = 'rgba(226,200,160,.3)'; g.beginPath(); g.moveTo(x, y); g.lineTo(u, v); g.stroke(); } }); });
  P.forEach(([x, y], i) => { const hot = i % 7 === 0; g.fillStyle = hot ? C.r : i % 3 ? C.a : C.s; g.beginPath(); g.arc(x, y, hot ? 6 : rnd(1.5, 3.5), 0, PI2); g.fill(); if (hot) { g.strokeStyle = 'rgba(216,64,47,.6)'; g.beginPath(); g.arc(x, y, 11, 0, PI2); g.stroke(); } });
}
function vista(el, w, h) {
  const g = cv(el, w, h), sky = g.createLinearGradient(0, 0, 0, h); sky.addColorStop(0, '#171210'); sky.addColorStop(.45, '#54402f'); sky.addColorStop(.66, '#b08456'); sky.addColorStop(.67, '#3a281c'); sky.addColorStop(1, '#0a0605'); g.fillStyle = sky; g.fillRect(0, 0, w, h);
  const sx = w * .74, sy = h * .36, sr = h * .17;
  const halo = g.createRadialGradient(sx, sy, sr * .9, sx, sy, sr * 3.4); halo.addColorStop(0, 'rgba(255,214,160,.95)'); halo.addColorStop(.12, 'rgba(255,150,70,.55)'); halo.addColorStop(1, 'rgba(255,120,50,0)'); g.fillStyle = halo; g.fillRect(0, 0, w, h);
  g.fillStyle = '#030201'; g.beginPath(); g.arc(sx, sy, sr, 0, PI2); g.fill();
  for (let i = 0; i < 46; i++) { g.strokeStyle = `rgba(${R() < .5 ? '12,8,6' : '200,160,120'},${rnd(.04, .2)})`; g.lineWidth = rnd(2, 9); const y = rnd(0, h * .5), x = rnd(-80, w); g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + 90, y - rnd(-8, 12), x + rnd(120, 260), y + rnd(-6, 6)); g.stroke(); }
  const ridge = (base, amp, col, step) => { g.fillStyle = col; g.beginPath(); g.moveTo(0, h); let y = base; for (let x = 0; x <= w + step; x += step) { y += rnd(-amp, amp); y += (base - y) * .25; g.lineTo(x, y); } g.lineTo(w, h); g.fill(); };
  ridge(h * .66, 14, '#4a3425', 17);
  const tower = (x, base, tw, th, col) => { g.fillStyle = col; g.beginPath(); g.moveTo(x - tw, base); g.lineTo(x - tw * .55, base - th * .55); g.lineTo(x - tw * .4, base - th); g.lineTo(x - tw * .1, base - th * .92); g.lineTo(x + tw * .35, base - th * .98); g.lineTo(x + tw * .5, base - th * .5); g.lineTo(x + tw, base); g.fill(); };
  tower(w * .3, h * .72, w * .06, h * .56, '#1d130e'); tower(w * .36, h * .7, w * .022, h * .28, '#241811'); tower(w * .24, h * .7, w * .028, h * .2, '#2a1c13');
  for (let i = 0; i < 70; i++) { g.fillStyle = `rgba(255,170,90,${rnd(.3, .9)})`; g.fillRect(w * .3 + rnd(-w * .03, w * .03), h * .72 - rnd(2, h * .4), 1.4, 1.4); }
  ridge(h * .77, 17, '#21160f', 13);
  g.lineCap = 'round'; for (let i = 0; i < 6; i++) { let x = rnd(w * .1, w * .7), y = rnd(h * .8, h * .9); g.strokeStyle = 'rgba(216,64,47,.75)'; g.lineWidth = rnd(1, 2.4); g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 7; k++) { x += rnd(8, 24); y += rnd(-3, 4); g.lineTo(x, y); } g.stroke(); }
  ridge(h * .91, 15, '#0c0806', 11);
  for (let i = 0; i < 1400; i++) { g.fillStyle = `rgba(${R() < .5 ? '0,0,0' : '230,190,140'},${rnd(.04, .14)})`; g.fillRect(rnd(0, w), rnd(0, h), 1.5, 1.5); }
}
function city(el, w, h) {
  const g = cv(el, w, h), cx = w / 2, cy = h * .5, u = Math.max(10, w / 46);
  const iso = (i, j, z = 0) => [cx + (i - j) * u * .9, cy + (i + j) * u * .42 - z];
  const blob = () => { g.beginPath(); const P = [[-.46, -.18], [-.2, -.44], [.08, -.34], [.4, -.42], [.47, -.02], [.34, .36], [.02, .44], [-.3, .34], [-.48, .12]]; P.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](cx + x * w, cy + y * h)); g.closePath(); };
  g.save(); blob(); g.clip(); g.fillStyle = '#140d09'; g.fillRect(0, 0, w, h);
  const face = (p, col) => { g.fillStyle = col; g.beginPath(); p.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x, y)); g.fill(); };
  for (let s = -34; s <= 34; s++) for (let i = -18; i <= 18; i++) { const j = s - i; if (j < -18 || j > 18 || i % 4 === 0 || j % 5 === 0) continue; const z = rnd(2, 13) + (R() < .05 ? 18 : 0); face([iso(i, j, z), iso(i + .8, j, z), iso(i + .8, j + .8, z), iso(i, j + .8, z)], `rgb(${58 + z * 2 | 0},${38 + z | 0},26)`); face([iso(i, j + .8, z), iso(i + .8, j + .8, z), iso(i + .8, j + .8), iso(i, j + .8)], '#22160f'); face([iso(i + .8, j, z), iso(i + .8, j + .8, z), iso(i + .8, j + .8), iso(i + .8, j)], '#170f0a'); }
  g.restore(); g.lineJoin = 'round';
  g.strokeStyle = 'rgba(255,157,74,.25)'; g.lineWidth = 7; blob(); g.stroke(); g.strokeStyle = C.a; g.lineWidth = 1.5; blob(); g.stroke();
}
const pins = () => { const P = [[22, 40], [34, 60], [45, 30], [55, 72], [66, 48], [78, 26], [84, 58]]; return svg(100, 100, path(`M${P[0]}L${P[1]}L${P[3]}L${P[4]}L${P[6]}`, C.a, 2, 'class="r9-flow" vector-effect="non-scaling-stroke"') + path(`M${P[2]}L${P[4]}L${P[5]}M${P[2]}L${P[0]}`, C.r, 2, 'class="r9-flow" vector-effect="non-scaling-stroke"'), 'r9-routes', 'none') + P.map(([x, y], i) => `<i class="r9-pin" style="left:${x}%;top:${y}%;--c:${i % 3 === 2 ? C.r : i % 2 ? C.s : C.a};animation-delay:${-i * .4}s">${svg(26, 34, `<path d="M13 33C6 22 2 18 2 12a11 11 0 0122 0c0 6-4 10-11 21z" fill="var(--c)"/>` + circ(13, 12, 7, C.k, 1, C.k) + path(glyphPath(9, 16, 2, 7), 'var(--c)', 1.2))}</i>`).join(''); };
const canvas = (kind, cls = '') => `<canvas class="r9-cv ${cls}" data-r9="${kind}"></canvas>`;
const neuro = () => `<div class="r9-neuro">${svg(400, 400, `<g class="r9-spin r9-slow">${path(arc(200, 200, 190, .15, 1.7), C.s, 7)}${path(arc(200, 200, 190, 2.1, 3.2), C.a, 3)}${path(arc(200, 200, 190, 3.6, 5.9), C.d, 9)}</g><g class="r9-spin r9-rev r9-slow">${path(arc(200, 200, 177, 0, 6.27), C.d, 1, 'stroke-dasharray="1 7"')}${path(arc(200, 200, 198, 4, 5.2), C.r, 2)}</g>` + rep(4, (i) => { const a = i * 1.57 + .5; return path(`M${pol(200, 200, 186, a)}L${pol(200, 200, 199, a)}`, C.s, 8); }), 'r9-ring')}${canvas('cloud', 'r9-spin r9-vslow')}</div>`;
const flows = () => `<div class="r9-flows">${rep(4, (i) => `<div>${gl(8, 7)}${svg(160, 44, rep(7, (k) => { const a = rnd(6, 20); return path(`M0 22C30 ${f(22 - a)} 50 ${f(22 + a)} 80 22S130 ${f(22 - a + k * 2)} 160 ${22 + (k - 3) * 2}`, [C.a, C.s, C.r, C.a][i], .7, `opacity="${f(.3 + k * .09)}" class="r9-flow"`); }), '', 'none')}</div>`)}</div>`;
const graph = () => { const P = Array.from({ length: 11 }, (_, i) => [8 + i * 15 + rnd(-4, 4), rnd(12, 92)]); return svg(180, 110, rep(5, (i) => path(`M0 ${i * 26 + 4}H180`, C.g, 1)) + P.map((p, i) => P.slice(i + 1, i + 4).map((q) => path(`M${f(p[0])} ${f(p[1])}L${f(q[0])} ${f(q[1])}`, C.d, .9)).join('')).join('') + path('M' + P.map((p) => p.map(f).join(' ')).join('L'), C.s, 1.3, 'class="r9-draw" pathLength="100"') + P.map(([x, y], i) => circ(f(x), f(y), 3.2, i % 4 ? C.s : C.a, 1.5, C.k)).join(''), 'r9-graph'); };
const tree = () => svg(180, 170, rep(120, () => { const a = -1.57 + rnd(-1, 1), r = rnd(55, 140), x = 90 + Math.cos(a) * r * .8, y = 168 + Math.sin(a) * r; return path(`M90 168C90 ${f(120 - rnd(0, 20))} ${f(x)} ${f(y + 46)} ${f(x)} ${f(y)}`, R() < .1 ? C.r : C.s, .5, 'opacity=".55"') + circ(f(x), f(y), 1.3, 'none', 0, R() < .3 ? C.a : C.s); }), 'r9-tree r9-breathe');
const pillar = () => svg(46, 120, rep(17, (i) => { const n = ri(1, 4); return rep(n, (k) => circ(23 + (k - n / 2) * 9 + Math.sin(i * .7) * 7, 6 + i * 6.6, 3.2, 'none', 0, k % 3 ? C.a : C.s)); }), 'r9-pillar r9-breathe');

/* ---------- композиции: l/l2/r — рейки, top — сцена над контентом, bot — полоса под контентом ---------- */
const L = {
  feed: { /* ref22 */
    w: [178, 146, 132],
    l: () => `<div class="r9-badge">${sun(44)}<div>${word('Дозор', 'r9-b')}${gl(10, 6, C.d)}</div></div>${timeline()}${person()}<div class="r9-tag">${gl(6, 8, C.k)}${gl(14, 8)}</div>${module(icoDots())}${module(icoDrops())}${module(icoShip())}${module(icoWarn())}<div class="r9-tag">${gl(9, 8, C.k)}${gl(8, 8, C.a)}</div>${wave(160, 26, 40)}${toggles()}`,
    l2: () => `<div class="r9-badge">${word('Канал', 'r9-b')}${sun(28)}</div>${panel(`${gl(9, 6, C.d)}<div class="r9-pos">${gl(6, 17)}${gl(2, 15, C.s)}</div>`, '', false)}${panel(`${gl(8, 6, C.d)}<div class="r9-pos">${gl(6, 17)}${gl(2, 15, C.s)}</div>`, '', false)}<div class="r9-tag">${gl(7, 8, C.k)}${gl(8, 10)}</div>${scopeGrid()}${panel(svg(130, 120, rep(6, (i) => { const x = ri(20, 110), y = 12 + i * 19; return path(`M6 ${y}H${x}`, C.d, 1) + box(x, y - 3, 6, 6, 'none', C.s) + path(glyphPath(x + 9, y + 3, 4, 5), C.d, 1); }) + path('M100 2v116M6 2v116', C.d, 1), '', 'none'), 'r9-grow1', false)}${code(5, 2)}`,
    r: () => `${word('Потоки', 'r9-b')}${gl(11, 6, C.d)}<div class="r9-tag">${gl(8, 8, C.k)}${gl(4, 8)}</div>${contour()}<div class="r9-tag">${gl(7, 8, C.k)}${gl(4, 8)}</div>${fan()}<div class="r9-tag">${gl(8, 8, C.k)}${gl(4, 8)}</div>${svg(100, 100, circ(46, 50, 34, C.d, 9) + `<g class="r9-spin">${path(arc(46, 50, 34, 0, 4), C.s, 3)}</g>` + circ(46, 50, 17, C.s, 2) + circ(46, 50, 6, C.a, 1, C.a) + rep(3, (i) => box(84, 22 + i * 22, 14, 14, 'none', C.s) + box(88, 26 + i * 22, 6, 6, i === 2 ? C.r : C.s)), 'r9-knob')}<div class="r9-tag">${gl(8, 8, C.k)}${gl(3, 8)}</div>${svg(110, 90, path(arc(55, 45, 40, 3.6, 5.8), C.s, 1) + path(arc(55, 45, 40, .5, 2.6), C.s, 1) + box(12, 26, 86, 38, C.k, C.s) + box(22, 34, 26, 22, 'none', C.d) + circ(76, 45, 10, C.a, 2) + path('M50 45h16M76 39v12M70 45h12', C.s, 1.5), '')}<div class="r9-lr">${gl(1, 20, C.a)}${gl(1, 20, C.s)}${gl(8, 7, C.d)}</div>${code(4, 2)}`,
    top: () => `<div class="r9-bar">${word('Прямой обзор', 'r9-cap')}<i></i>${word('Пустыня')}</div><div class="r9-frame">${canvas('vista')}<i class="r9-dust"></i>${corners}</div>${timeline()}${transport()}`,
    bot: () => `<div class="r9-row r9-flat">${panel(hist(300, 70, 48, C.d), 'r9-f2')}${panel(wave(220, 56, 60), 'r9-f1')}</div><div class="r9-row r9-flat">${panel(`<div class="r9-btns">${rep(9, () => '<i></i>')}</div>`, '', false)}</div>${ruler()}`,
  },
  modules: { /* ref16 */
    w: [222, 0, 226],
    l: () => `${panel(`${gl(9, 7, C.s)}${tiles(4, 2, [5])}${gl(8, 7, C.s)}${tiles(4, 3, [6])}`, 'r9-tq')}${panel(`<div class="r9-duo">${mixer(9)}</div>${sliders(3)}`)}${panel(`<div class="r9-scope">${lens(C.r)}<div>${gl(8, 9)}${lines(5, 7, 12)}</div></div>${wave(200, 34, 52)}<div class="r9-btns">${rep(6, () => '<i></i>')}</div>${code(5, 3)}`)}`,
    r: () => `${panel(`${gl(9, 7, C.s)}${tiles(4, 2, [5])}${gl(8, 7, C.s)}${tiles(4, 1)}`, 'r9-tq')}${panel(`<div class="r9-duo">${branch()}${rotor()}</div>`)}${panel(`<div class="r9-nums">${rep(4, (i) => `<i class="${i === 2 ? 'h' : ''}">${gl(1, 17, i === 2 ? C.r : C.s)}</i>`)}</div>${bars(2)}`, '', false)}${panel(`<div class="r9-scope"><div>${lines(6, 6, 10)}</div>${lens(C.a)}</div>${bars(2)}${toggles()}${code(4, 3)}`)}`,
    top: () => `<div class="r9-row r9-jog">${panel(`<div class="r9-jogbox"><div class="r9-v">${mixer(2)}</div>${dial(200, { dots: true })}<div class="r9-v">${mixer(2)}</div></div><div class="r9-btns">${rep(6, () => '<i></i>')}</div>`)}${panel(`${code(5, 2)}${bars(3)}${wave(150, 26, 34)}`, 'r9-side', false)}</div><div class="r9-row">${panel(wheels(4), 'r9-f2 r9-teal', false)}</div>`,
    bot: () => `<div class="r9-row">${panel(`${timeline()}${svg(400, 70, rep(3, (i) => path(`M20 ${14 + i * 22}H400`, C.d, 8, 'opacity=".4"')) + rep(14, () => { const x = ri(30, 380), y = ri(0, 2); return path(`M150 2C150 30 ${x} 30 ${x} ${14 + y * 22}`, C.a, 1); }) + rep(3, (i) => path(glyphPath(2, 18 + i * 22, 2, 8), C.s, 1.3)), '', 'none')}`, 'r9-f2')}${panel(`<div class="r9-btns r9-col">${rep(12, (i) => `<i class="${i === 4 ? 'h' : ''}"></i>`)}</div>`, 'r9-f1')}</div>${ruler()}`,
  },
  neuro: { /* ref05 */
    w: [228, 0, 236],
    l: () => `${badge()}<div class="r9-duo2">${radar(104)}${radar(104)}</div>${panel(dial(190), 'r9-bare', false)}${panel(`<div class="r9-pill">${rep(3, () => `<i>${gl(3, 9, C.k)}</i>`)}</div>${sliders(3)}${code(5, 3)}`)}${ruler()}`,
    r: () => `${panel(`${tree()}${legend(4)}`)}${panel(`<div class="r9-scope">${code(9, 2)}${graph()}</div>`)}${panel(`${wave(200, 40, 58)}${bars(3)}`)}${panel(hist(200, 54, 26, C.a))}`,
    top: () => `<div class="r9-core">${neuro()}<div class="r9-side-l">${gl(4, 8, C.d)}${lines(5, 4, 6)}<div class="r9-btns r9-col2">${rep(2, () => '<i></i>')}</div></div><div class="r9-side-r">${pillar()}${lines(3, 4, 7, C.a)}</div></div><div class="r9-row">${panel(flows(), 'r9-f1')}</div>`,
    bot: () => `<div class="r9-row">${panel(hist(400, 60, 60, C.d), 'r9-f2')}${panel(wave(220, 56, 60), 'r9-f1')}</div>${ruler()}`,
  },
  flow: { /* ref14 */
    w: [236, 0, 250],
    l: () => `${badge()}${panel(`<div class="r9-nav">${rep(6, (i) => `<div class="${i ? '' : 'on'}">${svg(16, 16, [path('M2 8l6-6 6 6v6H2z', C.s, 1.4), box(3, 2, 10, 12, 'none', C.s), circ(8, 5, 3, C.s, 1.4) + path('M2 15q6-9 12 0', C.s, 1.4), box(2, 3, 12, 11, 'none', C.s) + path('M2 7h12', C.s, 1.4), path('M2 14V8M7 14V3M12 14V6', C.s, 2)][i % 5])}${gl(ri(8, 13), 8)}</div>`)}</div>`, '', false)}${panel(listCards(4), 'r9-grow1')}`,
    r: () => `${panel(`<div class="r9-center">${donut(150, 9)}</div>${bars(3)}<em class="r9-btn">${gl(9, 8)}</em>`)}${panel(alerts(3))}${panel(`${curve(220, 74, C.r, false)}${legend(3)}`, 'r9-grow1')}`,
    top: () => `<div class="r9-row r9-metrics">${rep(4, metric)}</div><div class="r9-map3">${canvas('city')}${pins()}<div class="r9-tip">${gl(9, 9, C.s)}${gl(13, 7)}${gl(8, 7, C.a)}</div><div class="r9-maph">${word('Карта контуров', 'r9-b')}${gl(22, 6, C.d)}</div><div class="r9-tools">${rep(4, () => '<i></i>')}</div></div><div class="r9-row r9-ana">${panel(`<div class="r9-scope">${donut(94, 14)}${legend(4)}</div>`, 'r9-f1')}${panel(curve(300, 90), 'r9-f1')}${panel(bars(4), 'r9-f1')}</div>`,
    bot: () => `<div class="r9-row">${panel(timeline(), 'r9-f2')}${panel(wave(220, 40, 60), 'r9-f1')}</div><div class="r9-dock">${rep(5, (i) => `<i class="${i ? '' : 'on'}"></i>`)}</div>`,
  },
  info: { /* ref15 */
    w: [236, 0, 236],
    l: () => `${panel(`${lines(4, 10, 24)}<div class="r9-stats">${rep(4, (i) => `<div>${gl(4, 13, i % 2 ? C.a : C.s)}${gl(8, 5, C.d)}</div>`)}</div>`)}${panel(`${lines(3, 12, 22)}<div class="r9-spk">${rep(8, (i) => spark(i % 3 ? C.a : C.r, 66, 24))}</div>`)}${panel(`<div class="r9-scope">${donut(84, 9)}${legend(4)}</div>${bars(3)}`)}${panel(alerts(4), 'r9-grow1')}`,
    r: () => `${panel(`<div class="r9-scope">${donut(96, 8)}<div>${gl(4, 15)}${lines(3, 6, 10)}</div></div><div class="r9-stats">${rep(4, (i) => `<div>${gl(3, 13, i % 2 ? C.r : C.s)}${gl(8, 5, C.d)}</div>`)}</div>`)}${panel(`${bars(4)}${curve(200, 56, C.a, false)}`)}${panel(`<div class="r9-duo2">${radar(96)}${radar(96)}</div>${lines(3, 14, 24)}`)}${panel(`${code(8, 3)}`, 'r9-grow1')}`,
    top: () => `<div class="r9-globe">${canvas('globe')}${svg(300, 300, `<g class="r9-spin r9-slow">${path(arc(150, 150, 146, 0, 1.3), C.a, 2)}${path(arc(150, 150, 146, 2.5, 4.6), C.d, 2)}${path(arc(150, 150, 139, 0, 6.27), C.d, 1, 'stroke-dasharray="1 6"')}</g>`, 'r9-ring')}<div class="r9-gl-l">${lines(7, 8, 16)}${dial(92)}</div><div class="r9-gl-r">${dial(92)}${lines(7, 8, 16)}</div></div><div class="r9-row r9-hists">${panel(hist(300, 82, 36, C.r), 'r9-f1')}${panel(hist(300, 82, 36, C.a), 'r9-f1')}</div>`,
    bot: () => `<div class="r9-row">${panel(`${lines(4, 8, 18)}${sliders(2)}`, 'r9-f1')}${panel(`<div class="r9-center">${dial(96)}${dial(96)}</div>`, 'r9-f1')}${panel(`<div class="r9-center">${donut(100, 22)}</div>`, 'r9-f1')}</div><div class="r9-row">${panel(timeline() + wave(500, 30, 110), 'r9-f1')}</div>${ruler()}`,
  },
  card: { /* ref20 */
    w: [262, 0, 250],
    l: () => `<div class="r9-title">${word('ПРОЕКТЫ', 'r9-h1')}${word('NOX', 'r9-h1 r9-a')}${word('Контекст в одном месте')}${lines(4, 18, 30)}<em class="r9-btn">${sun(22)}${word('NOX HELION')}</em></div>${panel(`${word('О проекте', 'r9-cap')}${lines(4, 20, 32)}${chips(4, ['Инструкции', 'Файлы', 'Диалоги', 'Задачи'])}`)}${panel(`${word('Внутри проекта', 'r9-cap')}${chips(5, ['Контекст чата', 'Этапы', 'Экспорт JSON', 'Архив ZIP', 'Этот браузер'])}`, 'r9-grow1')}`,
    r: () => `${panel(`<div class="r9-four">${rep(4, iconStat)}</div>`)}${panel(`${bars(5)}<div class="r9-scope">${donut(104, 15)}<div>${gl(3, 16, C.a)}${gl(6, 6, C.d)}${gl(3, 16, C.s)}${gl(5, 6, C.d)}</div></div>`)}${panel(`${worldMap()}<div class="r9-dots">${rep(6, (i) => `<div><i></i>${gl(3, 9)}${gl(6, 5, C.d)}</div>`)}</div>`, 'r9-grow1')}`,
    top: () => `<div class="r9-row r9-glance">${panel(`${word('Обзор', 'r9-cap')}<div class="r9-four">${rep(4, iconStat)}</div>`, 'r9-f1')}</div><div class="r9-row">${panel(curve(380, 84), 'r9-f2')}${rep(3, () => `<div class="r9-p r9-big">${gl(3, 17, C.a)}${gl(9, 7)}${spark(C.a, 90, 34)}${gl(11, 6, C.d)}</div>`)}</div>`,
    bot: () => `<div class="r9-row">${panel(`<div class="r9-cols">${rep(5, (i) => `<div>${gl(3, 9)}<span style="height:${[44, 78, 34, 20, 12][i]}px"></span>${gl(5, 6, C.d)}</div>`)}</div>`, 'r9-f1')}${panel(`${lines(3, 12, 24)}<em class="r9-btn">${gl(14, 9, C.s)}</em>`, 'r9-f1')}</div>`,
  },
};
const ROUTE = { events: 'feed', inbox: 'feed', board: 'modules', downloads: 'modules', memory: 'neuro', evidence: 'neuro', brain: 'neuro', system: 'flow', journal: 'info', projects: 'card' };
const route = () => location.hash.replace(/^#\/?/, '').split(/[/?]/)[0];

function paint(root) {
  root.querySelectorAll('canvas[data-r9]').forEach((el) => {
    const w = Math.round(el.clientWidth), h = Math.round(el.clientHeight); if (!w || !h || el.dataset.s === w + 'x' + h) return; el.dataset.s = w + 'x' + h; seed(el.dataset.r9.length * 31 + 7);
    ({ cloud: () => cloud(el, w), globe: () => globe(el, w), vista: () => vista(el, w, h), city: () => city(el, w, h) })[el.dataset.r9]();
  });
}
const node = (cls, html) => { const e = document.createElement('div'); e.className = cls; e.setAttribute('aria-hidden', 'true'); e.innerHTML = html; return e; };
let cur = '', parts = [], mo = null, pending = 0, topped = 0;
function clear() { parts.forEach((p) => p.remove()); parts = []; mo?.disconnect(); mo = null; cur = ''; delete document.body.dataset.r90; document.body.style.removeProperty('--r9l'); document.body.style.removeProperty('--r9r'); }
function mount() {
  const r = route(), kind = Object.hasOwn(ROUTE, r) ? ROUTE[r] : '', view = document.querySelector('#view');
  if (!kind || !view) return clear();
  if (cur !== r) {
    clear(); cur = r; const K = L[kind]; document.body.dataset.r90 = kind; seed([...r].reduce((a, c) => a + c.charCodeAt(0), 0));
    document.body.style.setProperty('--r9l', (K.w[0] + K.w[1]) + 'px'); document.body.style.setProperty('--r9r', K.w[2] + 'px');
    const left = node('r9-rail r9-l r9-k-' + kind, `<div class="r9-col" style="width:${K.w[0]}px">${K.l()}</div>${K.l2 ? `<div class="r9-col" style="width:${K.w[1]}px">${K.l2()}</div>` : ''}`);
    const right = node('r9-rail r9-rt r9-k-' + kind, `<div class="r9-col">${K.r()}</div>`), top = node('r9-stage r9-top', K.top()), bot = node('r9-stage r9-bot', K.bot());
    parts = [left, right, top, bot];
    mo = new MutationObserver(() => { clearTimeout(pending); pending = setTimeout(place, 60); });
    mo.observe(view, { childList: true });
  }
  place(); totop();
}
/* страницы ставят фокус внутрь контента и прокручивают вид — первые секунды держим начало, пока человек сам не крутит */
function totop() {
  const view = document.querySelector('#view'); if (!view) return; const run = ++topped;
  const stop = () => { topped++; }; ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach((e) => addEventListener(e, stop, { once: true, passive: true }));
  [0, 400, 1200, 2500].forEach((ms) => setTimeout(() => { if (run === topped) view.scrollTop = 0; }, ms));
}
function place() {
  const view = document.querySelector('#view'); if (!view || !parts.length || route() !== cur) return;
  const [left, right, top, bot] = parts;
  if (top.parentNode !== view || view.firstChild !== top) view.prepend(top);
  if (bot.parentNode !== view || view.lastElementChild !== bot) view.append(bot);
  if (!left.isConnected) document.body.append(left, right);
  const b = view.getBoundingClientRect();
  left.style.cssText = `top:${b.top}px;left:${b.left}px;height:${b.height}px`; right.style.cssText = `top:${b.top}px;right:${innerWidth - b.right}px;height:${b.height}px`;
  requestAnimationFrame(() => parts.forEach(paint));
}
addEventListener('hashchange', () => { if (route() !== cur) clear(); setTimeout(mount, 30); });
document.addEventListener('nox:route-ready', () => setTimeout(mount, 0));
addEventListener('resize', () => { clearTimeout(pending); pending = setTimeout(place, 150); });
addEventListener('visibilitychange', () => { document.documentElement.classList.toggle('r9-paused', document.hidden); });
setTimeout(mount, 200); setTimeout(mount, 1500);
if (REDUCE()) document.documentElement.classList.add('r9-still');
