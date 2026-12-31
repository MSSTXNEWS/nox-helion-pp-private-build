// NOX · доводка до референсов, группа 3: своя графика (SVG) и HUD-раскладки. Приборы декоративные — без цифр.
import './r32_1.js';
const nx = (k, a = '') => `<nx-d data-nx="${k}" ${a}></nx-d>`;
let sq = 0;
const SR = ['frames', 'kb', 'ms', 'days'];
const ser = (t, c, h) => nx('series', `data-s="${SR[sq++ % 4]}" data-t="${t}" data-c="${c}" style="--nxh:${h}px"`);
const met = (n) => nx('meters', `data-n="${n}" data-o="${sq++ % 7}"`);
const rg = (c) => nx('ring', `data-o="${sq++ % 8}" data-c="${c}"`);
const A = '#e8a254', S = '#d9b98a', R = '#a8341f', I = '#f3e9dc', G = '#17130f';
let uid = 0;
const rnd = (s) => () => (s = (s * 16807) % 2147483647) / 2147483647;
const svg = (w, h, body, cls = '', par = 'none') => `<svg class="q3-s ${cls}" viewBox="0 0 ${w} ${h}" preserveAspectRatio="${par}" aria-hidden="true" focusable="false">${body}</svg>`;
const seq = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('');
const poly = (p) => p.map((q) => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' ');
const grad = (id, c, a = .55, b = 0) => `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c}" stop-opacity="${a}"/><stop offset="1" stop-color="${c}" stop-opacity="${b}"/></linearGradient>`;

export const donut = () => nx('donut');
export const area = (seed, rise, c = A) => ser('line', c, 80);
export const bars = (n, seed, c = A) => ser('bar', c, 64);
export const hbars = (labels) => met(labels.length);
export const dotmap = () => {
  const L = [[52, 30, 30, 17], [70, 52, 12, 8], [88, 74, 13, 20], [150, 30, 19, 11], [158, 58, 18, 22], [205, 30, 45, 20], [235, 52, 14, 9], [252, 82, 17, 10]];
  let d = '';
  for (let y = 6; y < 106; y += 5) for (let x = 6; x < 296; x += 5) if (L.some(([cx, cy, a, b]) => ((x - cx) / a) ** 2 + ((y - cy) / b) ** 2 < 1 + Math.sin(x * .7 + y) * .3)) d += `M${x} ${y}h2v2h-2z`;
  return svg(300, 110, `<path d="${d}" fill="${S}" fill-opacity=".55"/>${[[55, 32], [150, 28], [210, 38], [90, 72], [250, 80]].map(([x, y], i) => `<g class="q3-ping" style="animation-delay:-${i * .8}s;transform-origin:${x}px ${y}px"><circle cx="${x}" cy="${y}" r="6" fill="none" stroke="${A}"/></g><circle cx="${x}" cy="${y}" r="2.6" fill="${A}"/>`).join('')}`, '', 'xMidYMid meet');
};
export const rings = (cls = '') => svg(200, 200, `<g fill="none" transform="translate(100 100)">
<circle r="96" stroke="${S}" stroke-opacity=".25"/><circle class="q3-spin" r="90" stroke="${A}" stroke-width="3" stroke-dasharray="70 40 12 40 120 90"/><circle class="q3-spin q3-rev" r="80" stroke="${S}" stroke-opacity=".6" stroke-width="7" stroke-dasharray="1.5 6"/>
<circle r="70" stroke="${A}" stroke-opacity=".3"/><circle class="q3-spin q3-fast" r="62" stroke="${R}" stroke-width="5" stroke-dasharray="46 150 20 180"/><circle class="q3-spin q3-rev" r="52" stroke="${A}" stroke-width="9" stroke-opacity=".5" stroke-dasharray="90 30 40 30"/><circle r="40" stroke="${S}" stroke-opacity=".5" stroke-dasharray="3 3"/>
<circle class="q3-spin" r="30" stroke="${I}" stroke-opacity=".7" stroke-dasharray="40 30"/><circle r="17" stroke="${A}" stroke-width="2"/><circle r="6" fill="${A}" class="q3-blink"/>
${seq(12, (i) => `<line transform="rotate(${i * 30})" y1="-44" y2="-50" stroke="${I}" stroke-opacity=".6" stroke-width="2"/>`)}</g>`, cls, 'xMidYMid meet');
export const globe = () => svg(200, 200, `<g transform="translate(100 100)" fill="none" stroke="${A}" stroke-opacity=".55"><circle r="78"/><circle class="q3-spin" r="92" stroke-dasharray="30 14 4 14" stroke-opacity=".8"/><circle r="86" stroke="${S}" stroke-opacity=".2"/>
${[-52, -26, 0, 26, 52].map((y) => `<ellipse cy="${y}" rx="${Math.sqrt(78 * 78 - y * y).toFixed(1)}" ry="${(Math.sqrt(78 * 78 - y * y) * .16).toFixed(1)}" stroke-opacity=".3"/>`).join('')}
${seq(6, (i) => `<ellipse class="q3-mer" style="animation-delay:-${i * 2}s" rx="78" ry="78" stroke-opacity=".3"/>`)}
<g fill="${R}" fill-opacity=".75" stroke="none"><path d="M-52-34l18-14 24 3 6 14-16 9-4 12-14 4-4-13-10-4zM-16 12l18 4 10 14-8 16-4 18-9-5-2-20-9-14zM28-46l22 6 10 14-12 6-4-6-14 4-8-12zM36-6l18 4 6 16-12 20-8-16-10-10z"/></g></g>`, 'q3-globe', 'xMidYMid meet');
export const radar = () => svg(100, 100, `<g fill="none" stroke="${A}" stroke-opacity=".45" transform="translate(50 50)"><circle r="46"/><circle r="31"/><circle r="16"/><path d="M-46 0H46M0-46V46"/><path class="q3-spin q3-fast" d="M0 0L0-46A46 46 0 0 1 32-33Z" fill="${A}" fill-opacity=".3" stroke="none"/></g>`, '', 'xMidYMid meet');
export const wave = (seed = 9, c = A) => { const r = rnd(seed * 131 + 1); return svg(400, 60, seq(100, (i) => { const h = 4 + Math.abs(Math.sin(i / 7 + seed)) * 30 * r() + r() * 14; return `<rect class="q3-eq" style="animation-delay:-${(r() * 3).toFixed(2)}s" x="${i * 4}" y="${30 - h / 2}" width="2.4" height="${h}" fill="${c}" fill-opacity=".85"/>`; })); };
export const dials = (n = 5) => `<div class="q3-dials">${seq(Math.min(n, 4), () => rg(A))}</div>`;
export const sliders = () => met(4);
export const heat = () => ser('bar', A, 70);
export const keys = (cols = 12, rows = 4, seed = 4) => { const r = rnd(seed * 29 + 3); return svg(cols * 20, rows * 20, seq(rows, (y) => seq(cols, (x) => { const v = r(); return `<rect x="${x * 20 + 2}" y="${y * 20 + 2}" width="16" height="16" rx="2" fill="${v > .93 ? R : S}" fill-opacity="${v > .93 ? .9 : v > .6 ? .38 : .1}" stroke="${S}" stroke-opacity=".35"/>`; }))); };
export const rowsTable = (n = 9) => nx('files', `data-n="${n}" data-o="${(sq++ % 4) * 7}"`);
export const terrain = () => { const r = rnd(4711), C = 44, Rw = 24, P = []; for (let j = 0; j <= Rw; j++) { P.push([]); for (let i = 0; i <= C; i++) { const u = i / C, v = j / Rw, h = Math.max(0, 118 * Math.exp(-(((u - .34) / .17) ** 2 + ((v - .45) / .24) ** 2)) + 72 * Math.exp(-(((u - .68) / .14) ** 2 + ((v - .55) / .2) ** 2))) + r() * 9 + Math.sin(u * 17 + v * 9) * 5; P[j].push([20 + u * 500 + v * 70, 120 + v * 130 - u * 20 - h]); } } return svg(620, 260, `<g fill="none" stroke="${A}" stroke-width=".7">${P.map((l, j) => `<polyline stroke-opacity="${.35 + j / 40}" points="${poly(l)}"/>`).join('')}${seq(C + 1, (i) => `<polyline stroke-opacity=".32" points="${poly(P.map((l) => l[i]))}"/>`)}</g><g fill="${I}">${seq(16, (i) => `<circle class="q3-blink" style="animation-delay:-${(i * .37).toFixed(1)}s" cx="${P[(i * 7) % Rw][(i * 11) % C][0]}" cy="${P[(i * 7) % Rw][(i * 11) % C][1]}" r="1.8"/>`)}</g><rect class="q3-scan" x="0" y="0" width="2" height="260" fill="${I}" fill-opacity=".45"/>`); };
export const isomap = () => { const r = rnd(808); let s = ''; const at = (x, y) => [300 + (x - y) * 30, 20 + (x + y) * 15]; for (let i = 0; i <= 10; i++) s += `<path d="M${at(i, 0)}L${at(i, 10)}M${at(0, i)}L${at(10, i)}" stroke="${S}" stroke-opacity=".2"/>`; for (let x = 0; x < 10; x++) for (let y = 0; y < 10; y++) { const h = 3 + r() * r() * 34; if (r() < .3) continue; const [a, b] = at(x + .5, y + .5); s += `<path d="M${a - 13} ${b - h}l13 -6 13 6 -13 7z" fill="${S}" fill-opacity=".2"/><path d="M${a - 13} ${b - h}v${h}l13 6.5v-${h - .5}z" fill="${G}"/><path d="M${a + 13} ${b - h}v${h}l-13 6.5v-${h - .5}z" fill="#2c2118"/><path d="M${a - 13} ${b - h}l13 7 13 -7" fill="none" stroke="${A}" stroke-opacity=".25"/>`; } const route = [at(1, 8), at(3, 8), at(3, 5), at(6, 5), at(6, 2), at(9, 2)], r2 = [at(1, 2), at(4, 2), at(4, 7), at(8, 7), at(8, 9)]; s += [[route, A], [r2, R]].map(([p, c]) => `<polyline class="q3-route" points="${poly(p)}" fill="none" stroke="${c}" stroke-width="3"/>${p.filter((_, i) => i % 2 === 0).map(([x, y]) => `<circle cx="${x}" cy="${y - 12}" r="7" fill="${c}" stroke="${I}" stroke-width="2"/><line x1="${x}" x2="${x}" y1="${y - 5}" y2="${y}" stroke="${c}" stroke-width="2"/>`).join('')}`).join(''); return svg(600, 330, s, '', 'xMidYMid slice'); };
/* пейзаж: солнце, гряды, по желанию деревья-пики; всё своё, рисуется на месте */
export const land = (seed = 1, { sun = true, spikes = false, moon = false } = {}) => { const r = rnd(seed * 997 + 13), g = 'r9l' + (++uid); const ridge = (base, amp, step, fill, op = 1) => { const p = [[0, 300]]; for (let x = 0; x <= 600; x += step) p.push([x, base - r() * amp - Math.max(0, Math.sin(x / 95 + seed * 2)) * amp]); p.push([600, 300]); return `<polygon points="${poly(p)}" fill="${fill}" fill-opacity="${op}"/>`; }; const sx = 150 + r() * 300; return svg(600, 300, `<defs><linearGradient id="${g}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#241416"/><stop offset=".45" stop-color="#6e3322"/><stop offset=".72" stop-color="#d98c4a"/><stop offset="1" stop-color="#f0c58b"/></linearGradient><radialGradient id="${g}s"><stop offset="0" stop-color="#ffe9c4"/><stop offset=".55" stop-color="#f2b56a"/><stop offset="1" stop-color="#f2b56a" stop-opacity="0"/></radialGradient></defs><rect width="600" height="300" fill="url(#${g})"/>${sun ? `<circle class="q3-breathe" cx="${sx}" cy="${moon ? 70 : 120}" r="${moon ? 58 : 74}" fill="url(#${g}s)"/>` : ''}${ridge(185, 62, 24, '#9a5a45', .75)}${ridge(215, 48, 20, '#63343a')}${ridge(248, 34, 16, '#3d2026')}<g class="q3-mist"><ellipse cx="180" cy="228" rx="240" ry="16" fill="#f0c58b" fill-opacity=".22"/><ellipse cx="470" cy="250" rx="200" ry="12" fill="#f0c58b" fill-opacity=".16"/></g>${ridge(284, 22, 12, '#1b100f')}${spikes ? `<path d="M0 262Q150 246 300 258T600 250V300H0z" fill="#b8715a" fill-opacity=".85"/>${seq(70, () => { const y = 262 + r() * 36, x = 150 + r() * 320; return `<rect class="q3-blink" x="${x.toFixed(0)}" y="${y.toFixed(0)}" width="${(6 + r() * 30).toFixed(0)}" height="1.4" fill="#ffe2b8" fill-opacity="${(.2 + r() * .5).toFixed(2)}"/>`; })}${seq(120, (i) => { const x = i % 2 ? r() * 190 : 410 + r() * 190, y = 236 + r() * 38, h = 12 + r() * 30; return `<path d="M${x.toFixed(0)} ${(y - h).toFixed(0)}l${(h * .24).toFixed(0)} ${h.toFixed(0)}h-${(h * .48).toFixed(0)}z" fill="${['#8a3a1c', '#3a1a14', '#c8702f', '#1e100e'][i % 4]}"/>`; })}` : ''}${spikes ? seq(46, (i) => { const x = i < 23 ? r() * 170 : 430 + r() * 170, y = 262 + r() * 34, h = 16 + r() * 34; return `<path d="M${x} ${y - h}l${h * .2} ${h}h-${h * .4}z" fill="#140b0a"/>`; }) : ''}`, 'q3-land', 'xMidYMid slice'); };
export const planet = () => { const g = 'r9pl' + (++uid), r = rnd(55); return svg(400, 400, `<defs><radialGradient id="${g}" cx=".36" cy=".28" r=".8"><stop offset="0" stop-color="#ffe2b0"/><stop offset=".3" stop-color="#d9823c"/><stop offset=".68" stop-color="#6b2a16"/><stop offset="1" stop-color="#120807"/></radialGradient><clipPath id="${g}c"><circle cx="200" cy="200" r="190"/></clipPath></defs><g clip-path="url(#${g}c)"><rect width="400" height="400" fill="#0b0706"/>${seq(90, (i) => `<circle class="${i % 6 ? '' : 'q3-blink'}" cx="${r() * 400}" cy="${r() * 230}" r="${r() * 1.3 + .2}" fill="${I}"/>`)}<circle cx="205" cy="150" r="96" fill="url(#${g})"/><ellipse class="q3-mist" cx="190" cy="150" rx="92" ry="9" fill="#f6cf94" fill-opacity=".28"/><path d="M0 300L50 250 92 272 140 214 178 262 214 240 262 204 300 258 346 232 400 276V400H0z" fill="#7a3a1f"/><path d="M0 332L60 290 120 316 186 270 236 318 300 284 362 322 400 300V400H0z" fill="#4a2014"/><path d="M0 362L80 334 150 358 232 326 320 362 400 340V400H0z" fill="#1e0e0a"/></g><circle cx="200" cy="200" r="190" fill="none" stroke="${A}" stroke-width="3"/><circle class="q3-spin" cx="200" cy="200" r="197" fill="none" stroke="${S}" stroke-dasharray="3 9" style="transform-origin:200px 200px"/>`, 'q3-planet', 'xMidYMid meet'); };
export const orb = (seed, ring = false) => { const g = 'r9o' + (++uid), c = [[A, '#5a2412'], [S, '#4a3420'], [R, '#200806'], ['#c9c0b4', '#2a2622']][seed % 4]; return svg(100, 100, `<defs><radialGradient id="${g}" cx=".32" cy=".3" r=".75"><stop offset="0" stop-color="#fff0d0"/><stop offset=".22" stop-color="${c[0]}"/><stop offset="1" stop-color="${c[1]}"/></radialGradient></defs><circle cx="50" cy="50" r="30" fill="url(#${g})"/>${ring ? `<ellipse class="q3-breathe" cx="50" cy="50" rx="47" ry="11" fill="none" stroke="${S}" stroke-width="2" transform="rotate(-18 50 50)"/>` : ''}`, '', 'xMidYMid meet'); };
export const bastion = () => { const g = 'r9b' + (++uid), r = rnd(99); const dot = (n, f) => seq(n, (i) => { const [x, y, q] = f(); return `<circle class="${i % 6 ? '' : 'q3-blink'}" style="animation-delay:-${(r() * 3).toFixed(1)}s" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${q.toFixed(2)}" fill="#eef1ee" fill-opacity="${(.25 + r() * .7).toFixed(2)}"/>`; }); const hill = 'M130 345C250 338 330 318 400 270C460 225 500 165 545 148Q600 132 655 148C700 165 740 225 800 270C870 318 950 338 1070 345Z';
return svg(1200, 620, `<defs><linearGradient id="${g}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c0f11"/><stop offset=".3" stop-color="#2b3134"/><stop offset=".55" stop-color="#4b5254"/><stop offset=".57" stop-color="#121415"/><stop offset="1" stop-color="#030404"/></linearGradient><linearGradient id="${g}b" x1="0" x2="1"><stop offset="0" stop-color="#dfe8e8" stop-opacity="0"/><stop offset=".5" stop-color="#dfe8e8" stop-opacity=".8"/><stop offset="1" stop-color="#dfe8e8" stop-opacity="0"/></linearGradient><radialGradient id="${g}h"><stop offset="0" stop-color="#e8efee" stop-opacity=".75"/><stop offset="1" stop-color="#e8efee" stop-opacity="0"/></radialGradient><linearGradient id="${g}m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3033"/><stop offset="1" stop-color="#08090a"/></linearGradient></defs><rect width="1200" height="620" fill="url(#${g})"/>
<ellipse cx="600" cy="120" rx="330" ry="120" fill="url(#${g}h)" opacity=".35"/><rect class="q3-breathe" x="560" y="0" width="80" height="140" fill="url(#${g}b)"/><rect x="595" y="0" width="10" height="138" fill="#eef4f2" opacity=".85"/><ellipse cx="600" cy="138" rx="60" ry="16" fill="url(#${g}h)"/>
<path d="${hill}" fill="url(#${g}m)"/>${seq(60, () => { const x = 300 + r() * 600, top = 150 + Math.abs(x - 600) * .55, y = top + r() * (335 - Math.min(top, 330)); return `<path d="M${x.toFixed(0)} ${y.toFixed(0)}l${x < 600 ? -1 : 1}${(10 + r() * 34).toFixed(0)} ${(6 + r() * 18).toFixed(0)}" stroke="#7d888a" stroke-opacity="${(.08 + r() * .18).toFixed(2)}" fill="none"/>`; })}<path d="${hill}" fill="none" stroke="#9aa5a6" stroke-opacity=".3"/>
<ellipse cx="600" cy="322" rx="80" ry="46" fill="url(#${g}h)"/><path d="M566 345v-26q34-30 68 0v26z" fill="#dfe6e3" fill-opacity=".9"/>${seq(10, (i) => `<rect x="${572 + i * 6}" y="304" width="2.4" height="41" fill="#15181a"/>`)}
<rect y="343" width="1200" height="277" fill="#08090a" fill-opacity=".55"/>
${[[90, 362], [240, 352], [400, 357], [800, 356], [960, 364], [1110, 352]].map(([x, y]) => `<ellipse cx="${x}" cy="${y}" rx="48" ry="12" fill="url(#${g}h)" opacity=".6"/>${dot(26, () => [x + (r() - .5) * 90, y + (r() - .5) * 16, .5 + r() * 1.5])}`).join('')}
${dot(220, () => [r() * 1200, 346 + r() * r() * 190, .4 + r() * 1.1])}
<path d="M586 345L410 620H530L595 345zM614 345L790 620H670L605 345z" fill="#1c2022"/>${[-1, 1].map((k) => `<path d="M${600 + k * 6} 345L${600 + k * 70} 620M${600 + k * 14} 345L${600 + k * 190} 620M${600 + k * 34} 345L${600 + k * 400} 620" stroke="#8d989a" stroke-opacity=".32" fill="none" stroke-width="2.5"/>`).join('')}${seq(30, (i) => { const t = (i / 30) ** 1.7, y = 347 + t * 270, w = 14 + t * 180; return `<path d="M${600 - w} ${y}H${600 - w * .42}M${600 + w * .42} ${y}H${600 + w}" stroke="#5d686b" stroke-opacity="${(.3 + t * .35).toFixed(2)}" stroke-width="${(1 + t * 6).toFixed(1)}" fill="none"/>`; })}<path class="q3-route" d="M600 620V345" stroke="#dfe6e3" stroke-opacity=".4" stroke-width="1.5" fill="none"/>
<g class="q3-mist"><ellipse cx="300" cy="348" rx="330" ry="18" fill="#aab4b5" fill-opacity=".13"/><ellipse cx="900" cy="354" rx="300" ry="16" fill="#aab4b5" fill-opacity=".11"/><ellipse cx="560" cy="342" rx="200" ry="9" fill="#dfe6e3" fill-opacity=".12"/></g>`, 'q3-bastion', 'xMidYMid slice'); };
/* скалы-останцы и рыжий кустарник поверх пейзажа (погода) */
export const mesa = () => { const r = rnd(321); const rock = (x, w, top, fill) => { const p = [[x, 300]]; for (let i = 0; i <= 8; i++) p.push([x + w * (.14 + i * .09), top + r() * 16 + (i % 8 ? 0 : 22)]); p.push([x + w, 300]); return `<polygon points="${poly(p)}" fill="${fill}"/>${seq(14, () => { const a = x + w * (.2 + r() * .6); return `<path d="M${a.toFixed(0)} ${(top + 14 + r() * 20).toFixed(0)}l${(r() * 6 - 3).toFixed(0)} ${(40 + r() * 70).toFixed(0)}" stroke="#f0c58b" stroke-opacity=".16" fill="none"/>`; })}`; }; return svg(600, 300, `${rock(230, 120, 128, '#8a5450')}${rock(10, 190, 52, '#3a2022')}<path d="M40 74L96 66 92 300H10z" fill="#e8a254" fill-opacity=".22"/>${rock(400, 150, 96, '#57303a')}${rock(520, 100, 140, '#2a1718')}<defs><radialGradient id="q3fog"><stop offset="0" stop-color="#f6d9b0" stop-opacity=".55"/><stop offset="1" stop-color="#f6d9b0" stop-opacity="0"/></radialGradient></defs><g class="q3-mist"><ellipse cx="260" cy="215" rx="330" ry="56" fill="url(#q3fog)"/><ellipse cx="430" cy="245" rx="270" ry="40" fill="url(#q3fog)"/></g>${seq(520, (i) => { const left = i % 2, x = left ? r() * 250 : 400 + r() * 200, y = 300 - r() * r() * (left ? 70 - x * .15 : 56); return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(1.5 + r() * 4).toFixed(1)}" fill="${['#c8702f', '#e8a254', '#8a3a1c', '#5a2414'][i % 4]}"/>`; })}`, 'q3-mesa', 'xMidYMid slice'); };
/* обложка-плитка раздела: своя графика по номеру */
export const cover = (i) => { const k = i % 6, r = rnd(i * 61 + 17), bg = [['#3a1a12', '#c8702f'], ['#14100e', '#8a2a1a'], ['#2a2016', '#c9a46a'], ['#1b1917', '#6d665c'], ['#40140d', '#e8a254'], ['#201410', '#9a5a45']][k], g = 'r9c' + (++uid); const art = [`<circle cx="60" cy="42" r="26" fill="#0a0605" stroke="${A}" stroke-width="2"/><path d="M0 92L34 70 62 86 90 66 120 84V120H0z" fill="#120a07"/>`, `${seq(7, (n) => `<rect x="${8 + n * 16}" y="${28 + r() * 40}" width="11" height="100" fill="#0c0807"/>`)}<circle cx="88" cy="26" r="11" fill="${A}"/>`, `<path d="M-10 84Q30 50 70 78T130 66V130H-10z" fill="#6b4a2a"/><path d="M-10 100Q40 70 80 98T130 90V130H-10z" fill="#1a120b"/><circle cx="82" cy="34" r="18" fill="#f3dcb0"/>`, `<circle cx="60" cy="48" r="34" fill="none" stroke="${I}" stroke-width="2"/><circle cx="60" cy="48" r="22" fill="none" stroke="${A}" stroke-width="6" stroke-dasharray="40 18"/><circle cx="60" cy="48" r="7" fill="${R}"/>`, `<path d="M60 8L104 96H16z" fill="#140a07"/><path d="M60 8V96" stroke="${A}" stroke-width="2"/><ellipse cx="60" cy="100" rx="58" ry="8" fill="#000" fill-opacity=".5"/>`, `${seq(6, (n) => `<path d="M60 58L${-40 + n * 40} 130" stroke="${A}" stroke-opacity=".5" fill="none"/>`)}<rect x="44" y="26" width="32" height="34" fill="#0c0807"/><rect x="58" y="4" width="4" height="24" fill="${I}"/>`][k]; return svg(120, 120, `<defs><linearGradient id="${g}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${bg[0]}"/><stop offset="1" stop-color="${bg[1]}"/></linearGradient></defs><rect width="120" height="120" fill="url(#${g})"/>${art}`, 'q3-cover', 'xMidYMid slice'); };
export const ic = (i) => svg(24, 24, `<g fill="none" stroke="${A}" stroke-width="1.6" stroke-linecap="round">${['<circle cx="9" cy="8" r="3.5"/><path d="M3 19q6-8 12 0M16 6a3 3 0 010 6M18 14q3 1 3 5"/>', '<path d="M2 12q10-12 20 0-10 12-20 0z"/><circle cx="12" cy="12" r="3"/>', '<circle cx="12" cy="9" r="6"/><path d="M8 14l-2 7 6-3 6 3-2-7"/>', '<path d="M4 20V4M4 20h17M7 16l4-6 3 3 5-8"/>', '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M12 12l8-8"/>', '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3q7 9 0 18-7-9 0-18"/>'][i % 6]}</g>`, 'q3-ic', 'xMidYMid meet');

export const circuit = () => { const r = rnd(2027); return svg(400, 700, `<g fill="none" stroke="${A}" stroke-opacity=".22">${seq(34, () => { let x = Math.round(r() * 40) * 10, y = Math.round(r() * 70) * 10; return `<path d="M${x} ${y}h${30 + r() * 60}l14 14v${20 + r() * 60}h${r() * 40}"/><circle cx="${x}" cy="${y}" r="2"/>`; })}</g>${seq(80, (i) => `<rect class="${i % 5 ? '' : 'q3-blink'}" style="animation-delay:-${i % 7}s" x="${r() * 400}" y="${r() * 700}" width="3" height="3" fill="${i % 9 ? A : R}" fill-opacity=".6"/>`)}`, '', 'xMidYMid slice'); };
export const panel = (title, body, cls = '', nd = false) => `<section class="q3-p ${cls}" data-noart><header><b>${title}</b>${nd ? '<em>Нет данных</em>' : ''}</header>${body}</section>`;
export const stats = (labels, cls = '') => `<div class="q3-stats ${cls}">${labels.map((l, i) => `<div>${ic(i)}<strong>Нет данных</strong><small>${l}</small></div>`).join('')}</div>`;

/* ——— раскладки основной страницы ——— */
if (typeof document !== 'undefined' && document.getElementById('view')) {
  const view = document.getElementById('view');
  const $ = (s, r = view) => r.querySelector(s);
  const node = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; };
  const side = (cls, html) => `<div class="q3-z ${cls}">${html}</div>`;
  /* оборачивает содержимое host в сетку с приборами вокруг; повторный вызов только подбирает новые узлы */
  const frame = (host, name, zones) => {
    if (!host) return;
    let f = host.querySelector(':scope>.q3-frame');
    if (!f) {
      f = node(`<div class="q3-frame q3-f-${name}">${Object.entries(zones()).map(([k, h]) => side('q3-' + k, h)).join('')}<div class="q3-z q3-main"></div></div>`);
      const kids = [...host.childNodes]; host.append(f); f.querySelector(':scope>.q3-main').append(...kids);
    } else { const extra = [...host.childNodes].filter((n) => n !== f && n.nodeType === 1); if (extra.length) f.querySelector(':scope>.q3-main').append(...extra); }
    return f;
  };
  const list = (rows) => `<ul class="q3-list">${rows.map(([a, b], i) => `<li>${ic(i + 1)}<span><b>${a}</b>${b ? `<small>${b}</small>` : ''}</span></li>`).join('')}</ul>`;
  /* ref20: инфокарта — общая для навыков, исследования и палитры поиска */
  const kit = (what, about, pillars) => ({
    hero: `<div class="q3-hero"><h2>${what} <i>KIT</i></h2><p>Замысел. Отбор. Действие.</p><span class="q3-tag">NOX HELION · локально</span></div>`,
    glance: panel('Коротко', stats(['запусков', 'обращений', 'сохранено', 'вовлечённость']), 'q3-glance'),
    about: panel('О разделе', `<p>${about}</p>${list([['Профиль', 'NOX HELION'], ['Хранение', 'этот браузер'], ['Сервер', 'Нет данных']])}`, 'q3-about'),
    over: panel('Обзор', `<div class="q3-row"><div><h3>Направления</h3>${hbars(pillars)}</div><div class="q3-center"><h3>Состав</h3>${donut(5)}</div></div><h3>Распределение</h3>${bars(5, 7)}`, 'q3-over', true),
    eng: panel('Динамика и отдача', `<div class="q3-row q3-eng"><div>${area(6)}</div>${stats(['отклик', 'доверие', 'переходы'], 'q3-tiles')}</div>`, 'q3-engp', true),
    low: panel('Инструменты', list(pillars.slice(0, 4).map((p) => [p, ''])), '') + panel('Опоры', list([['Замысел', ''], ['Проверка', ''], ['Память', ''], ['Отчёт', '']])) + panel('География', dotmap(), 'q3-wide', true),
  });
  const KITS = {
    skills: ['НАВЫКИ', 'Навык — это повторяемый приём: вход, шаги и критерий готовности. Добавьте из стартового набора или создайте свой.', ['Тексты', 'Код', 'Письма', 'Договоры', 'Планы', 'Факты']],
    research: ['ПОИСК', 'Вы задаёте цель и вопросы, NOX ведёт план. Выводы появляются только по настоящим источникам.', ['Вопросы', 'Источники', 'Сверка', 'Отчёт', 'Заметки', 'Архив']],
  };
  /* ref11: домашний экран с полками */
  const xbox = (title, items, tiles) => `<div class="q3-xb" data-noart>${land(3, { sun: false })}<div class="q3-xbin"><div class="q3-xbtop"><span class="q3-ava">${orb(0)}</span><b>NOX</b><button type="button" class="q3-search" data-q3="palette">⌕ Поиск</button><time></time></div><h2>${title}</h2><div class="q3-shelf">${items.map(([t, h], i) => `<a href="${h}" class="q3-cv">${cover(i)}<span>${t}</span></a>`).join('')}</div><div class="q3-bigs">${tiles.map(([t, h, c, art]) => `<a href="${h}" class="q3-big ${c}">${art != null ? cover(art) : ic(tiles.length)}<span>${t}</span></a>`).join('')}</div><h2 class="q3-h3">Недавно добавлено в NOX</h2><div class="q3-shelf q3-peek">${[['Навыки', 'skills'], ['Повестка', 'agenda'], ['Писатель', 'writer'], ['Миры', 'scene'], ['Юр-студия', 'legal'], ['Виджеты', 'widgets']].map(([t, id], i) => `<a href="#/${id}" class="q3-cv">${cover(i + 9)}<span>${t}</span></a>`).join('')}</div></div></div>`;
  const recent = () => { let ids = []; try { ids = JSON.parse(localStorage.getItem('nox.recent')) || []; } catch {} const N = { chat: 'Резонанс', music: 'Музыка', cinema: 'Кинотеатр', board: 'Доска', notes: 'Заметки', studios: 'Студии', memory: 'Память', code: 'Код', docs: 'Документы', books: 'Книги', photo: 'Фото', settings: 'Настройки' }; const all = [...new Set([...ids.map((x) => x.id || x).filter((x) => N[x] && x !== 'history' && x !== 'cinema'), ...Object.keys(N)])].slice(0, 6); return all.map((id) => [N[id], '#/' + id]); };

  const HOME = {
    skills: () => frame($('.page-body>.container-xl'), 'kit', () => { const k = kit(...KITS.skills); return { hero: k.hero, glance: k.glance, left: k.about + k.over, bottom: k.eng + k.low }; }),
    research: () => frame($('.page-body>.container-xl'), 'kit', () => { const k = kit(...KITS.research); return { hero: k.hero, glance: k.glance, left: k.about + k.over, bottom: k.eng + k.low }; }),
    history: () => { const p = $('.page'); if (p && !$('.q3-xb', p)) { p.prepend(node(xbox('Продолжить', recent(), [['Мои студии', '#/studios', 'g'], ['Сервисы', '#/services', 'v'], ['Избранное', '#/favorites', 'w', 3], ['Музыка', '#/music', 'w', 2], ['Книги', '#/books', 'w', 4]]))); } },
    cinema: () => { const p = $('.page'); if (p && !$('.q3-xb', p)) { p.prepend(node(xbox('Вернуться к просмотру', [['Открыть видео', '#/cinema'], ['Монтаж', '#/studio/video'], ['История', '#/history'], ['Музыка', '#/music'], ['Фото', '#/photo'], ['Книги', '#/books']], [['Мои студии', '#/studios', 'g'], ['Сервисы', '#/services', 'v'], ['Избранное', '#/favorites', 'w', 3], ['Доска', '#/board', 'w', 1], ['Память', '#/memory', 'w', 5]]))); } },
    favorites: () => {
      const p = $('.page'); if (!p || $('.q3-store', p)) return;
      const FLATC = ['#a8341f', '#3b322b', '#d9822b', '#7a4a2a', '#c9a46a', '#6e1f14', '#b8742a', '#4a4038', '#3a2a1c'];
      const T = (items, base) => `<div class="q3-grid">${items.map(([t, id], i) => `<a href="#/${id}" class="q3-app"><span class="q3-face" style="background:${FLATC[(base + i * 4) % 9]}">${(base + i) % 4 === 1 ? cover(base + i) : ic(base + i)}</span><b>${t}</b><small>раздел NOX</small></a>`).join('')}</div>`;
      const col = (h, items, base) => `<div class="q3-col"><h3>${h} <small>все ›</small></h3>${T(items, base)}</div>`;
      p.prepend(node(`<div class="q3-store" data-noart><nav>${[['Главная', 'home'], ['Студии', 'studios'], ['Сервисы', 'services'], ['Подборки', 'atlas'], ['Профиль', 'me']].map(([t, id]) => `<a href="#/${id}">${t}</a>`).join('')}<button type="button" data-q3="palette">Поиск по разделам ⌕</button></nav><h2>Витрина</h2><div class="q3-cols"><div class="q3-col q3-first"><a class="q3-feature" href="#/studios">${land(5, { spikes: true })}<span><b>Студии NOX</b><small>мастерские для текста, кода и звука</small></span></a><h3>Подборки <small>все ›</small></h3><div class="q3-colls">${[['Работа', 'board'], ['Знания', 'memory'], ['Творчество', 'studios'], ['Досуг', 'cinema'], ['Общение', 'chat'], ['Система', 'status']].map(([t, id], i) => `<a href="#/${id}"><span>${seq(4, (n) => cover(i + n))}</span><small>${t}</small></a>`).join('')}</div></div>${col('Главное', [['Резонанс', 'chat'], ['Память', 'memory'], ['Доска', 'board'], ['Заметки', 'notes'], ['Код', 'code'], ['Документы', 'docs'], ['Голос', 'voice'], ['Мозг', 'brain'], ['Граф', 'evidence']], 0)}${col('Часто нужно', [['Музыка', 'music'], ['Кино', 'cinema'], ['Книги', 'books'], ['Фото', 'photo'], ['Перевод', 'translate'], ['Юр-студия', 'legal'], ['Погода', 'app-weather'], ['Курсы', 'app-rates'], ['Виджеты', 'widgets']], 7)}${col('Новое', [['Навыки', 'skills'], ['Повестка', 'agenda'], ['Писатель', 'writer']], 3)}</div></div>`));
    },
    scene: () => {
      const orbit = $('.ref-orbit'), pl = $('.ro-planet'); if (!orbit || !pl || $('.q3-planet', pl)) return;
      pl.insertAdjacentHTML('beforeend', planet());
      orbit.append(node(`<div class="q3-orbs" aria-hidden="true">${[[0, 1], [1, 0], [2, 0], [3, 1], [1, 1], [0, 0], [2, 1], [3, 0]].map(([s, r], i) => `<i class="q3-o${i}">${orb(s, r)}</i>`).join('')}</div>`));
      orbit.after(node(`<div class="q3-dock" data-noart>${[0, 1, 2, 3].map((k) => panel(['Орбиты', 'Погода сцены', 'Спутники', 'Горизонт'][k], k === 0 ? dials(4) : k === 1 ? area(k + 2, false) : k === 2 ? `<div class="q3-dials">${[0, 1, 2, 3].map((n) => orb(n, n % 2)).join('')}</div>` : bars(8, 5), '', k === 1)).join('')}</div>`));
    },
    music: () => {
      const root = $('.ws-root'); if (!root || $('.q3-mtiles', root)) return;
      root.classList.add('q3-music');
      root.append(node(`<div class="q3-mtiles" data-noart aria-hidden="true"><div class="q3-pair">${panel('Тон', dials(1) + sliders(4, 2))}${panel('Темп', radar())}</div>${panel('Микшер', sliders(9, 8))}<div class="q3-swatch">${[0, 1, 2, 3, 4, 5].map((i) => `<i>${i % 2 ? bars(4, i) : rings()}</i>`).join('')}</div>${panel('Фон', dials(4), '', true)}</div>`));
      root.append(node(`<div class="q3-mbot" data-noart aria-hidden="true">${panel('Волна', wave(3))}${panel('Спектр', bars(14, 4))}${panel('Ход', area(12, false))}</div>`));
      const c = $('.ws-c', root); if (c) c.prepend(node(`<div class="q3-mhero" aria-hidden="true">${land(2, { spikes: true, moon: true })}<div class="q3-moons">${[0, 1, 3].map((n) => orb(n)).join('')}</div></div>`));
    },
    agenda: () => {
      const p = $('.page.nx'); if (!p || $('.q3-ag-nav', p)) return;
      p.classList.add('q3-agenda');
      const nav = [['Обзор', 'agenda'], ['Задачи', 'board'], ['Календарь', 'app-calendar'], ['Заметки', 'notes'], ['События', 'events'], ['Отчёты', 'journal'], ['Настройки', 'settings']];
      p.append(node(`<nav class="q3-ag-nav q3-p" data-noart aria-label="Рабочие разделы"><b>NOX<i>Flow</i></b>${nav.map(([t, id], i) => `<a href="#/${id}"${i ? '' : ' aria-current="page"'}>${ic(i)}<span>${t}</span></a>`).join('')}</nav>`));
      p.append(node(`<div class="q3-ag-stats" data-noart>${['Дела в работе', 'Отдано', 'Завершено', 'Среднее время'].map((t, i) => panel(t, `<strong>Нет данных</strong>${area(20 + i, true, i % 2 ? S : A)}`)).join('')}</div>`));
      p.append(node(`<div class="q3-ag-map" data-noart>${panel('Карта дня', isomap(), '', true)}</div>`));
      p.append(node(`<div class="q3-ag-right" data-noart>${panel('Отдача', `<div class="q3-gauge">${donut(16)}<span>Нет данных</span></div>${hbars(['Выполнено', 'В срок', 'С первого раза'])}`)}</div>`));
      p.append(node(`<div class="q3-ag-low" data-noart>${panel('Состав дел', donut(8), '', true)}${panel('По дням', area(31, false), '', true)}${panel('Виды работ', hbars(['Тексты', 'Код', 'Встречи', 'Разбор']), '', true)}</div>`));
    },
    chat: () => {
      const desk = $('.ch-desk'); if (!desk) return;
      const mid = $('.col-chat', desk);
      if (mid && !mid.querySelector(':scope>.q3-core')) { mid.classList.add('q3-mid'); mid.prepend(node(`<div class="q3-core" aria-hidden="true"><div class="q3-c-board">${circuit()}</div><div class="q3-c-ring"><i></i>${rings()}<b></b></div><div class="q3-c-globe">${globe()}</div><div class="q3-c-radar">${radar()}</div><div class="q3-c-a">${area(41, false)}${bars(16, 9)}</div><div class="q3-c-b">${heat(5)}</div><div class="q3-c-c">${sliders(6, 3)}</div><div class="q3-c-d">${dials(3)}</div><i class="q3-c-tl"></i><i class="q3-c-br"></i></div>`)); }
      const add = (el, key, html) => { if (el && !el.querySelector(':scope>.q3-mini')) el.append(node(`<div class="q3-mini q3-mini-${key}" aria-hidden="true">${html}</div>`)); };
      const col = (sel) => $(sel + ' .col-b', desk);
      if (!desk.querySelector(':scope>.q3-desk-bg')) desk.prepend(node(`<div class="q3-desk-bg" aria-hidden="true">${circuit()}</div>`));
      add(col('.cl-left>section:first-child'), 'a', globe() + area(51, false) + keys(8, 4, 2) + dials(3));
      add(col('.cl-right>section:first-child'), 'b', radar() + heat(3) + rowsTable(7, 5) + bars(10, 3) + sliders(7, 9));
    },
    legal: () => {},
  };

  /* палитра поиска: инфокарта вокруг списка */
  const palette = () => {
    const d = document.querySelector('nox-palette wa-dialog'); if (!d || d.querySelector(':scope>.q3-frame')) return;
    const k = kit('ПОИСК', 'Разделы, команды, чаты и файлы этого браузера. Префиксы: > команды, @ персоны, # проекты.', ['Разделы', 'Команды', 'Чаты', 'Заметки', 'Книги', 'Треки']);
    const f = node(`<div class="q3-frame q3-f-pal">${['hero', 'glance'].map((z) => side('q3-' + z, k[z])).join('')}${side('q3-left', k.about)}${side('q3-right', k.over)}${side('q3-bottom', k.eng + k.low)}<div class="q3-z q3-main"></div></div>`);
    const kids = [...d.childNodes].filter((n) => !(n.nodeType === 1 && n.hasAttribute('slot'))); d.append(f); f.querySelector('.q3-main').append(...kids);
  };

  /* декор чата стоит, пока его не видно или вкладка скрыта */
  const seen = new IntersectionObserver((es) => es.forEach((e) => e.target.classList.toggle('q3-off', !e.isIntersecting || document.hidden)));
  const watched = new WeakSet();
  const watch = () => view.querySelectorAll('.q3-core,.q3-mini').forEach((e) => { if (!watched.has(e)) { watched.add(e); seen.observe(e); } });
  document.addEventListener('visibilitychange', () => view.querySelectorAll('.q3-core,.q3-mini').forEach((e) => { e.classList.toggle('q3-off', document.hidden); if (!document.hidden) { seen.unobserve(e); seen.observe(e); } }));

  const FLAT = ['favorites', 'history', 'cinema', 'scene', 'music'];
  const route = () => location.hash.replace(/^#\/?/, '').split(/[/?]/)[0] || 'home';
  let t = 0;
  const apply = () => {
    t = 0; const id = route();
    if (FLAT.includes(id)) document.body.dataset.nxflat = 'hud';
    document.body.dataset.q3 = id;
    try { HOME[id]?.(); palette(); watch(); } catch (e) { console.warn('r90_3', id, e); }
    view.querySelectorAll('.q3-xb time').forEach((x) => { if (!x.textContent) x.textContent = new Date().toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' }); });
  };
  const plan = () => { if (!t) t = setTimeout(apply, 90); };
  new MutationObserver(plan).observe(document.body, { childList: true, subtree: true });
  addEventListener('hashchange', plan); document.addEventListener('nox:route-ready', plan); plan();
  /* в ленте есть переписка — круг гаснет, чтобы текст читался */
  setInterval(() => { if (document.hidden) return; const c = view.querySelector('.q3-core'); const d = c && view.querySelector('deep-chat'); if (d?.getMessages) c.classList.toggle('q3-busy', d.getMessages().length > 1); }, 1500);
  document.addEventListener('click', (e) => { if (e.target.closest?.('[data-q3="palette"]')) document.dispatchEvent(new CustomEvent('nox:palette')); });
}
