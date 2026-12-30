// NOX · доводка до референсов, группа 2: приборные композиции ref03/04/05/12/15/17/18/19/22/30/31.
// Графика — декоративные силуэты без цифр; числа только настоящие (часы, устройство, проверки браузера).
const A = '#e8a254', S = '#c9a57a', R = '#b2402c', G = '#6d645c', W = '#f3e9dc';
let seed = 1;
const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const many = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join('');
const P = (r, a) => `${(r * Math.cos(a)).toFixed(1)} ${(r * Math.sin(a)).toFixed(1)}`;
const svg = (vb, body, cls = '', par = 'xMidYMid meet') => `<svg class="r2-s ${cls}" viewBox="${vb}" preserveAspectRatio="${par}" aria-hidden="true">${body}</svg>`;
const circ = (r, c, w = 1, dash = '', extra = '') => `<circle r="${r}" fill="none" stroke="${c}" stroke-width="${w}"${dash ? ` stroke-dasharray="${dash}"` : ''} ${extra}/>`;
const arc = (r, a0, a1, c, w) => `<path d="M${P(r, a0)}A${r} ${r} 0 ${a1 - a0 > Math.PI ? 1 : 0} 1 ${P(r, a1)}" fill="none" stroke="${c}" stroke-width="${w}"/>`;
const line = (x1, y1, x2, y2, c, w = 1, o = 1) => `<path d="M${x1} ${y1}L${x2} ${y2}" stroke="${c}" stroke-width="${w}" opacity="${o}"/>`;
const rect = (x, y, w, h, c, o = 1, extra = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}" opacity="${o}" ${extra}/>`;

/* ---------- малые приборы ---------- */
const gauge = (c) => { const a = rnd() * 6; return svg('-50 -50 100 100', circ(46, G, 1, '1 4') + circ(38, 'rgba(222,170,110,.18)', 7) + `<g class="r2-spin" style="--t:${9 + rnd() * 14}s">${arc(38, a, a + 1.6 + rnd() * 3, c, 7)}</g><g class="r2-rev" style="--t:${14 + rnd() * 10}s">${circ(28, c, 1.5, '14 6 3 6')}</g>` + circ(17, G, 1) + `<circle r="5" fill="${c}" class="r2-pulse"/>`); };
const gauges = (n = 3) => `<div class="r2-row">${many(n, (i) => gauge([A, R, S, A][i % 4]))}</div>`;
const wavePath = (w, h, n, base, amp) => { let d = `M0 ${h}L0 ${base}`; for (let i = 1; i <= n; i++) d += `L${(w / n * i).toFixed(1)} ${(base + (rnd() - .5) * amp).toFixed(1)}`; return d + `L${w} ${h}Z`; };
const area = (w = 240, h = 80) => svg(`0 0 ${w} ${h}`, many(4, (i) => line(0, i * h / 4 + 4, w, i * h / 4 + 4, G, .5, .5)) + [R, A, S].map((c, i) => `<path class="r2-sway" style="--d:${-i * 2}s" d="${wavePath(w, h, 22, h * (.34 + i * .18), h * .46)}" fill="${c}" fill-opacity=".2" stroke="${c}" stroke-width="1.4"/>`).join(''), 'r2-fill', 'none');
const bars = (n = 28, c = A, h = 60) => svg(`0 0 ${n * 8} ${h}`, many(n, (i) => { const v = 6 + rnd() * (h - 8); return `<rect class="r2-bar" style="--d:${(-rnd() * 4).toFixed(2)}s" x="${i * 8 + 1}" y="${(h - v).toFixed(1)}" width="5" height="${v.toFixed(1)}" fill="${c}" opacity="${(.5 + rnd() * .5).toFixed(2)}"/>`; }), 'r2-fill', 'none');
const hbars = () => svg('0 0 200 80', many(7, (i) => rect(0, i * 11 + 2, 24, 4, G) + rect(30, i * 11 + 2, 168, 4, G, .35) + `<rect class="r2-grow" style="--d:${-i}s" x="30" y="${i * 11 + 2}" width="${40 + rnd() * 128}" height="4" fill="${i % 3 ? A : R}"/>`), 'r2-fill', 'none');
const sliders = () => svg('0 0 200 70', many(5, (i) => { const x = 20 + rnd() * 150; return line(6, i * 14 + 7, 194, i * 14 + 7, G, 2) + line(6, i * 14 + 7, x, i * 14 + 7, A, 2) + `<circle cx="${x}" cy="${i * 14 + 7}" r="4" fill="#120b08" stroke="${S}" stroke-width="1.6"/>`; }), 'r2-fill');
const cells = (cols = 14, rows = 5) => svg(`0 0 ${cols * 14} ${rows * 14}`, many(cols * rows, (i) => { const v = rnd(); return `<rect x="${(i % cols) * 14 + 1}" y="${(i / cols | 0) * 14 + 1}" width="11" height="11" fill="${v > .9 ? R : v > .66 ? A : 'none'}" stroke="${G}" stroke-width=".8" opacity="${v > .66 ? .85 : .7}"${v > .8 ? ` class="r2-blink" style="--d:${(-rnd() * 5).toFixed(1)}s"` : ''}/>`; }), 'r2-fill');
const dots = () => svg('0 0 200 90', many(17, (i) => line(i * 12 + 4, 0, i * 12 + 4, 90, G, .4, .45)) + many(8, (i) => line(0, i * 12 + 3, 200, i * 12 + 3, G, .4, .45)) + `<g class="r2-pulse">${many(9, () => `<circle cx="${(rnd() * 190 + 5).toFixed(0)}" cy="${(rnd() * 80 + 5).toFixed(0)}" r="2.6" fill="${rnd() > .5 ? A : R}"/>`)}</g><g class="r2-scan">${line(0, 0, 0, 90, A, 1.6)}</g>`, 'r2-fill', 'none');
const radar = () => svg('-80 -62 160 124', many(4, (k) => `<polygon points="${many(6, (i) => P(14 * (k + 1), i * Math.PI / 3 - Math.PI / 2) + ' ')}" fill="none" stroke="${G}" stroke-width=".8"/>`) + many(6, (i) => line(0, 0, ...P(56, i * Math.PI / 3 - Math.PI / 2).split(' '), G, .6)) + `<polygon class="r2-pulse" points="${many(6, (i) => P(18 + rnd() * 36, i * Math.PI / 3 - Math.PI / 2) + ' ')}" fill="${A}" fill-opacity=".28" stroke="${A}" stroke-width="1.6"/><g class="r2-spin" style="--t:7s">${line(0, 0, 56, 0, R, 1.4)}</g>`, 'r2-fill');
const net = (n = 26, w = 220, h = 110) => { const p = many(n, () => '').length === 0 ? Array.from({ length: n }, () => [rnd() * (w - 10) + 5, rnd() * (h - 10) + 5]) : []; let l = ''; p.forEach((a, i) => p.forEach((b, j) => { if (j > i && Math.hypot(a[0] - b[0], a[1] - b[1]) < w / 4.4) l += line(a[0].toFixed(0), a[1].toFixed(0), b[0].toFixed(0), b[1].toFixed(0), S, .6, .4); })); return svg(`0 0 ${w} ${h}`, l + p.map(([x, y], i) => `<circle cx="${x.toFixed(0)}" cy="${y.toFixed(0)}" r="${i % 5 ? 2 : 4}" fill="${i % 7 ? A : R}"${i % 3 ? '' : ` class="r2-blink" style="--d:${-i % 5}s"`}/>`).join(''), 'r2-fill'); };
const globe = () => svg('-70 -70 140 140', circ(62, A, 1) + circ(68, G, 1, '2 5') + many(5, (i) => `<ellipse rx="${62}" ry="${62 * Math.sin((i + 1) * Math.PI / 12)}" fill="none" stroke="${S}" stroke-width=".6" opacity=".6"/>`) + many(6, (i) => `<ellipse class="r2-mer" style="--d:${-i * 2}s" rx="62" ry="62" fill="none" stroke="${A}" stroke-width=".8" opacity=".55"/>`) + many(14, () => `<circle cx="${((rnd() - .5) * 90).toFixed(0)}" cy="${((rnd() - .5) * 90).toFixed(0)}" r="1.8" fill="${rnd() > .5 ? R : A}" class="r2-blink" style="--d:${(-rnd() * 5).toFixed(1)}s"/>`), 'r2-fill');
const rows = () => svg('0 0 220 96', many(9, (i) => { let x = 0, o = rect(0, i * 11 - 2, 220, .6, G, .5); for (const w of [30, 52, 40, 24, 46]) { o += rect(x, i * 11 + 2, w * (.35 + rnd() * .55), 3.4, rnd() > .85 ? A : S, .28 + rnd() * .45); x += w + 6; } return o; }), 'r2-fill', 'none');
const seq = () => svg('0 0 240 80', many(5, (r) => many(40, (i) => (rnd() > .68 ? rect(i * 6, r * 16 + 2, 4, 12, rnd() > .7 ? R : A, .35 + rnd() * .65) : rect(i * 6, r * 16 + 7, 4, 2, G, .6)))) + `<g class="r2-scan r2-scan-w">${line(0, 0, 0, 80, W, 1)}</g>`, 'r2-fill', 'none');
const nav = (list) => `<div class="r2-nav">${list.map(([h, t]) => `<a href="#/${h}">${t}</a>`).join('')}</div>`;

const LAND = [[[-58, -30], [-30, -48], [-8, -40], [-14, -24], [-28, -18], [-22, -6], [-34, -8], [-48, -18]], [[-24, -2], [-6, 4], [2, 16], [-6, 30], [-14, 48], [-20, 34], [-22, 14]], [[10, -34], [34, -44], [56, -30], [46, -18], [30, -22], [18, -14], [8, -22]], [[12, -8], [34, -10], [42, 4], [30, 18], [24, 36], [16, 20], [6, 6]], [[38, 22], [52, 18], [50, 32], [40, 34]]];
const inside = (x, y, p) => p.reduce((a, [x1, y1], i) => { const [x2, y2] = p[(i + p.length - 1) % p.length]; return (y1 > y) !== (y2 > y) && x < (x2 - x1) * (y - y1) / (y2 - y1) + x1 ? !a : a; }, false);
const earth = () => { let d = ''; for (let y = -58; y <= 58; y += 3.4) for (let x = -60; x <= 60; x += 3.4) if (Math.hypot(x, y) < 60 && LAND.some((p) => inside(x, y, p))) d += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="1.5" fill="${rnd() > .8 ? A : R}" opacity="${(.6 + rnd() * .4).toFixed(2)}"/>`; return svg('-74 -74 148 148', circ(62, A, 1.4) + circ(70, G, 1, '2 5') + d + many(5, (i) => `<ellipse class="r2-mer" style="--d:${-i * 2.4}s" rx="62" ry="62" fill="none" stroke="${S}" stroke-width=".5" opacity=".45"/>`) + line(-62, 0, 62, 0, S, .5, .5) + `<g class="r2-spin" style="--t:18s">${arc(70, 0, 1.1, A, 3)}</g>`, 'r2-fill'); };
const quad = (hue, hue2, kind) => `<div class="r2-quad" style="--h:${hue}">${M('Сводка', hbars())}${M('Гряда', alp(kind, hue, hue2), 'r2-mid')}${M('Круги', kind % 2 ? gauge(hue) : gauge(hue2))}${M('Ряд', bars(20, hue))}${M('Приборы', gauges(3))}${M('Ход', area())}</div>`;
const quads = () => `<div class="r2-quads">${quad(S, '#d8d0c4', 0)}${quad(R, '#d9764a', 1)}${quad('#c8704e', S, 2)}${quad(A, '#f0c060', 3)}</div>`;
const kpi = () => `<div class="r2-kpi">${[['Ядра', navigator.hardwareConcurrency || nd], ['Память', navigator.deviceMemory ? '≥' + navigator.deviceMemory + ' ГБ' : nd], ['Экран', screen.width + '×' + screen.height], ['Язык', navigator.language], ['Сеть', navigator.onLine ? navigator.connection?.effectiveType || 'онлайн' : 'нет']].map(([k, v]) => `<div><small>${k}</small><b>${v}</b></div>`).join('')}</div>`;
const compass = () => svg('-80 -80 160 160', circ(70, S, 1) + circ(58, G, 1, '3 4') + `<g class="r2-rev" style="--t:26s">${circ(46, A, 4, '30 10')}</g>` + circ(16, A, 1.5) + many(4, (i) => `<g transform="rotate(${i * 90})"><path d="M0 -76L-7 -62H7Z" fill="${A}"/><path d="M-6 -30L0 -42L6 -30" fill="none" stroke="${W}" stroke-width="2"/></g>`) + line(-70, 0, -18, 0, S, 1) + line(18, 0, 70, 0, S, 1) + `<circle r="6" fill="${R}" class="r2-pulse"/>`, 'r2-fill');
const face = () => { const rowsN = [[-62, 26], [-46, 40], [-26, 46], [-6, 44], [14, 40], [34, 32], [52, 22], [66, 8]], p = rowsN.map(([y, w]) => [-1, -.55, 0, .55, 1].map((k) => [k * w, y + (1 - k * k) * 5])); let l = ''; p.forEach((r, j) => r.forEach(([x, y], i) => { for (const [a, b] of [r[i + 1], p[j + 1]?.[i], p[j + 1]?.[i + 1]].filter(Boolean)) l += line(x, y.toFixed(0), a, b.toFixed(0), S, .7, .55); })); return svg('-80 -80 160 160', l + p.flat().map(([x, y]) => `<circle cx="${x}" cy="${y.toFixed(0)}" r="1.6" fill="${A}"/>`).join('') + `<circle cx="-20" cy="-18" r="5" fill="none" stroke="${R}"/><circle cx="20" cy="-18" r="5" fill="none" stroke="${R}"/><g class="r2-scan-v">${line(-60, -66, 60, -66, W, 1, .8)}</g>`, 'r2-fill'); };
const tree = () => { let d = ''; const br = (x, y, a, len, k) => { const x2 = x + Math.cos(a) * len, y2 = y + Math.sin(a) * len; d += line(x.toFixed(0), y.toFixed(0), x2.toFixed(0), y2.toFixed(0), k > 2 ? S : A, k * .35, .8); if (!k) { d += `<circle cx="${x2.toFixed(0)}" cy="${y2.toFixed(0)}" r="1.3" fill="${rnd() > .7 ? R : A}" class="r2-blink" style="--d:${(-rnd() * 4).toFixed(1)}s"/>`; return; } for (let i = -1; i <= 1; i++) br(x2, y2, a + i * (.35 + rnd() * .3), len * .72, k - 1); }; br(100, 150, -Math.PI / 2, 46, 4); return svg('0 0 200 155', d, 'r2-fill'); };
const heal = (t, c) => `<div class="r2-m r2-neon r2-heal" style="--c:${c}">${gauge(c)}<div><span>${t}</span><u></u><u></u></div>${gauge(c)}</div>`;
const radial = (list) => `<div class="r2-radial">${svg('-100 -70 200 140', `<ellipse rx="96" ry="64" fill="#120b08" fill-opacity=".8" stroke="${S}" stroke-width=".8"/><g class="r2-spin" style="--t:40s">${circ(52, A, 6, '34 8')}</g>` + circ(38, G, 1) + `<circle r="12" fill="#070303" stroke="${A}" stroke-width="2"/>`, 'r2-fill')}${list.map(([h, t], i) => `<a href="#/${h}" style="left:${i % 2 ? 56 : 4}%;top:${16 + (i >> 1) * 26}%">${t}</a>`).join('')}</div>`;
const folders = (list) => `<div class="r2-folders">${list.map(([h, t]) => `<a href="#/${h}">${t}</a>`).join('')}</div>`;
const datebox = () => `<div class="r2-date"><b>${new Date().getDate()}</b><span>${new Date().toLocaleDateString('ru-RU', { month: 'long' })}</span><em data-r2clock></em></div>`;
const horizon = () => svg('0 0 800 500', `<circle cx="150" cy="120" r="118" fill="none" stroke="${A}" stroke-width="3" opacity=".5"/><circle cx="150" cy="120" r="108" fill="#030101"/>${many(70, () => `<circle cx="${(rnd() * 800).toFixed(0)}" cy="${(rnd() * 330).toFixed(0)}" r="${(rnd() * 1.3 + .3).toFixed(1)}" fill="${S}" opacity=".5"/>`)}<radialGradient id="r2pl" cx=".22" cy=".28" r=".8"><stop offset="0" stop-color="#8a5a36"/><stop offset=".45" stop-color="#3a2114"/><stop offset="1" stop-color="#0a0503"/></radialGradient><circle cx="545" cy="262" r="205" fill="url(#r2pl)"/><path d="M350 200A205 205 0 0 1 690 116" fill="none" stroke="#f0c892" stroke-width="3" opacity=".8" class="r2-pulse"/><path d="M372 228Q520 196 740 248M356 300Q520 270 748 318M400 380Q540 356 704 394" fill="none" stroke="${S}" stroke-width="1" opacity=".22"/><path d="M0 420Q200 330 430 392T800 340V500H0Z" fill="#3a2013" opacity=".8"/><path d="M0 462Q260 390 520 452T800 430V500H0Z" fill="#1d0f09"/><path d="M600 356L622 270L636 262L648 278L658 360Z" fill="#160b07"/>`, 'r2-bg', 'xMidYMid slice');

/* горы: ломаный гребень, освещённый склон и светлые вершины */
const alp = (kind, hue, hue2) => {
  const uid = 'r2a' + Math.floor(rnd() * 1e9);
  const crest = (base, amp, j) => { const out = []; for (let i = 0; i <= 60; i++) { const x = i * 5, k = Math.exp(-(((x - 105 - j) / 46) ** 2)) + .8 * Math.exp(-(((x - 205 + j) / 38) ** 2)) + .25; out.push([x, +(base - k * amp * (.72 + rnd() * .34)).toFixed(0)]); } return out; };
  const path = (c) => 'M0 120' + c.map(([x, y]) => `L${x} ${y}`).join('') + 'L300 120Z';
  const back = crest(104, 70, 24), mid = crest(112, 66, -10), front = crest(120, 34, 40);
  const caps = mid.filter(([, y], i) => i > 1 && i < 59 && y < mid[i - 1][1] && y < mid[i + 1][1] && y < 78).map(([x, y]) => `<path d="M${x} ${y}l-9 15l5 -3l4 7l3 -8l8 5Z" fill="${W}" opacity=".72"/>`).join('');
  return svg('0 0 300 120', `<defs><linearGradient id="${uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${hue2}" stop-opacity=".95"/><stop offset="1" stop-color="${hue}" stop-opacity=".08"/></linearGradient></defs>` +
    many(5, (i) => line(0, i * 24 + 10, 300, i * 24 + 10, G, .5, .5)) + `<path d="${path(back)}" fill="${G}" fill-opacity=".45" stroke="${S}" stroke-width=".6"/><path d="${path(mid)}" fill="url(#${uid})" stroke="${hue2}" stroke-width="1"/>${caps}<path d="${path(front)}" fill="#140c09" fill-opacity=".72" stroke="${hue}" stroke-width=".8"/>` +
    (kind === 1 ? `<path d="M75 108A78 92 0 0 1 225 108" fill="none" stroke="${G}" stroke-width="7"/><path class="r2-dash" d="M75 108A78 92 0 0 1 205 40" fill="none" stroke="${A}" stroke-width="7" stroke-dasharray="14 2"/>` : '') +
    (kind ? `<path d="M0 ${80}C40 40 70 96 110 66S180 20 215 58S275 84 300 34" fill="none" stroke="${kind === 3 ? A : W}" stroke-width="${kind === 3 ? 3 : 1.4}" class="r2-pulse"/>` : ''), 'r2-fill', 'none');
};
/* рука у экрана (каркас), схема цепи, шпили */
const hand = () => { const pts = [[0, 200], [18, 150], [40, 116], [52, 70], [58, 22], [68, 12], [78, 22], [78, 80], [86, 74], [98, 78], [100, 92], [112, 90], [120, 100], [118, 118], [130, 120], [134, 140], [122, 170], [112, 200]]; const hub = [[46, 150], [70, 110], [68, 56], [96, 134], [74, 180]]; let l = ''; pts.forEach(([x, y], i) => hub.forEach(([a, b]) => { if (Math.hypot(x - a, y - b) < 62) l += line(x, y, a, b, S, .6, .5); })); return svg('0 0 140 200', `<path d="M${pts.map((p) => p.join(' ')).join('L')}Z" fill="#2a1a11" fill-opacity=".88" stroke="${S}" stroke-width="1.2"/>${l}${pts.concat(hub).map(([x, y]) => `<circle cx="${x}" cy="${y}" r="1.7" fill="${A}"/>`).join('')}<g transform="translate(68,16)">${circ(9, A, 1.4)}<circle r="16" fill="none" stroke="${A}" stroke-width=".8" class="r2-pulse"/></g>`, 'r2-hand'); };
const chip = () => svg('-100 -70 200 140', many(12, (i) => { const x = [-90, -60, 60, 90][i % 4], y = -52 + (i >> 2) * 52; return `<path d="M${x} ${y}H${x / 3}V${y / 3}H0" fill="none" stroke="${S}" stroke-width=".8" opacity=".7" class="r2-dash" stroke-dasharray="5 3"/>` + rect(x - 8, y - 8, 16, 16, i % 5 ? A : R, .8, 'rx="3"'); }) + rect(-24, -24, 48, 48, '#120b08', 1, `stroke="${A}" stroke-width="2"`) + circ(12, S, 2), 'r2-fill');
const spires = () => svg('0 0 200 110', `<circle cx="140" cy="34" r="22" fill="#050202" stroke="${A}" stroke-width="2"/>` + many(17, (i) => { const x = i * 12 + rnd() * 6, h = 20 + rnd() * 62; return `<path d="M${x.toFixed(0)} 110L${(x + 5).toFixed(0)} ${(110 - h).toFixed(0)}L${(x + 11).toFixed(0)} 110Z" fill="${i % 3 ? '#3a2013' : R}" stroke="${S}" stroke-width=".5"/>`; }) + many(3, (i) => `<g class="r2-bob"><ellipse cx="${30 + i * 40}" cy="${22 + i * 9}" rx="22" ry="7" fill="${S}" opacity=".28"/></g>`), 'r2-fill', 'none');
/* ref19: кнопки-круги, радарный прицел, плитка значков, большая кнопка */
const rbtn = (n = 7) => `<div class="r2-rbtn">${many(n, (i) => svg('-20 -20 40 40', circ(17, i % 3 ? A : R, 2.4) + circ(12, G, 1) + [line(-6, 0, 6, 0, W, 2) + line(0, -6, 0, 6, W, 2), `<path d="M-4 -7L7 0L-4 7Z" fill="${W}"/>`, circ(6, W, 2), rect(-5, -5, 10, 10, W, .9)][i % 4]))}</div>`;
const scope = () => svg('-70 -70 140 140', circ(64, A, 4) + circ(52, S, 1) + circ(34, S, .8) + circ(16, S, .8) + line(-64, 0, 64, 0, S, .6) + line(0, -64, 0, 64, S, .6) + `<g class="r2-spin" style="--t:5s"><path d="M0 0L${P(62, -1.1)}A62 62 0 0 1 ${P(62, 0)}Z" fill="${A}" opacity=".38"/></g>` + many(6, () => `<circle cx="${((rnd() - .5) * 80).toFixed(0)}" cy="${((rnd() - .5) * 80).toFixed(0)}" r="2.4" fill="${R}" class="r2-blink" style="--d:${(-rnd() * 4).toFixed(1)}s"/>`), 'r2-fill');
const tiles = () => svg('0 0 96 72', many(12, (i) => { const x = (i % 4) * 24 + 2, y = (i / 4 | 0) * 24 + 2, c = i % 5 === 1 ? R : A; return rect(x, y, 20, 20, c, i % 3 ? .18 : .7, `stroke="${c}" stroke-width="1"`) + [line(x + 5, y + 5, x + 15, y + 15, W, 2) + line(x + 15, y + 5, x + 5, y + 15, W, 2), `<circle cx="${x + 10}" cy="${y + 10}" r="5" fill="none" stroke="${W}" stroke-width="2"/>`, `<path d="M${x + 10} ${y + 4}l6 12h-12Z" fill="${W}"/>`, `<path d="M${x + 4} ${y + 10}l6 -6l6 6l-6 6Z" fill="none" stroke="${W}" stroke-width="2"/>`][i % 4]; }), 'r2-fill');
const play = () => svg('-50 -50 100 100', circ(44, A, 3) + `<g class="r2-spin" style="--t:8s">${circ(36, R, 3, '40 14')}</g><circle r="26" fill="${A}" fill-opacity=".18" stroke="${W}" class="r2-pulse"/><path d="M-8 -13L15 0L-8 13Z" fill="${W}"/>`, 'r2-fill');
const dock = (list) => `<div class="r2-dock">${list.map(([h, t]) => `<a href="#/${h}">${t}</a>`).join('')}</div>`;
const vrail = () => `<div class="r2-vrail">${svg('0 0 24 300', line(12, 0, 12, 300, G, 3) + line(12, 120, 12, 300, A, 3) + rect(5, 112, 14, 12, W, .85) + many(5, (i) => `<circle cx="12" cy="${14 + i * 22}" r="8" fill="#120b08" stroke="${S}"/><circle cx="12" cy="${14 + i * 22}" r="3" fill="${A}"/>`) + many(20, (i) => line(2, 130 + i * 8, 7, 130 + i * 8, S, 1, .6)), 'r2-fill')}</div>`;
const toggles = () => `<div class="r2-tg">${['Звук', 'Текст', 'Кадр', 'Лента'].map((t, i) => `<div><span>${t}</span><i class="${i % 2 ? 'off' : ''}"></i></div>`).join('')}</div>`;
const orb = () => svg('-40 -40 80 80', circ(34, A, 2) + circ(38, G, 1, '2 4') + `<circle r="24" fill="#d89452" fill-opacity=".75" class="r2-pulse"/><circle r="19" fill="#050202"/>`, 'r2-fill');

/* ---------- настоящие данные этого браузера ---------- */
const nd = 'Нет данных';
const dev = () => { const c = navigator.connection; return `<dl class="r2-dl">${[['Ядра процессора', navigator.hardwareConcurrency || nd], ['Память', navigator.deviceMemory ? '≥ ' + navigator.deviceMemory + ' ГБ' : nd], ['Сеть', navigator.onLine ? 'онлайн' + (c?.effectiveType ? ' · ' + c.effectiveType : '') : 'нет сети'], ['Экран', `${screen.width}×${screen.height}`], ['Язык', navigator.language], ['Часовой пояс', Intl.DateTimeFormat().resolvedOptions().timeZone]].map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>`; };
const checks = () => `<ul class="r2-ck">${[['Сеть', navigator.onLine], ['Защищённый контекст', isSecureContext], ['Service worker', !!navigator.serviceWorker?.controller], ['WebGL 2', 'WebGL2RenderingContext' in window], ['Локальная база', 'indexedDB' in window], ['Сервер NOX', null]].map(([t, v]) => `<li data-ok="${v == null ? 'na' : +v}"><i></i>${t}<span>${v == null ? nd : v ? 'да' : 'нет'}</span></li>`).join('')}</ul>`;
const clock = () => `<div class="r2-clock"><b data-r2clock></b><small data-r2date></small></div>`;

/* ---------- центральные фигуры ---------- */
function orbit(nodes = []) {
  const ticks = (r, n, len, c, o = 1) => many(n, (i) => { const a = i / n * 2 * Math.PI; return line(...P(r, a).split(' '), ...P(r + (i % 5 ? len : len * 2), a).split(' '), c, i % 5 ? 1 : 1.8, o); });
  return svg('-300 -240 600 480',
    many(9, (i) => line(-300, -240 + i * 60, 300, -240 + i * 60, G, .5, .25)) + many(11, (i) => line(-300 + i * 60, -240, -300 + i * 60, 240, G, .5, .25)) +
    `<ellipse rx="292" ry="92" fill="none" stroke="${S}" stroke-width="1" opacity=".35"/><ellipse rx="265" ry="70" fill="none" stroke="${R}" stroke-width="1" opacity=".45" stroke-dasharray="4 6"/>` +
    circ(232, G, 1) + `<g class="r2-spin" style="--t:90s">${ticks(214, 120, 6, S, .8)}</g>` + circ(204, A, 2) +
    `<g class="r2-rev" style="--t:60s">${arc(190, .2, 1.5, A, 14)}${arc(190, 2.2, 2.9, R, 14)}${arc(190, 3.6, 5.6, S, 5)}</g>` +
    `<g class="r2-spin" style="--t:40s">${many(72, (i) => { const a = i / 72 * 2 * Math.PI; return `<path d="M${P(150, a)}L${P(172, a)}L${P(172, a + .055)}L${P(150, a + .055)}Z" fill="${i % 9 < 6 ? W : G}" opacity="${i % 9 < 6 ? .72 : .5}"/>`; })}</g>` +
    circ(140, G, 1) + `<g class="r2-rev" style="--t:30s">${circ(126, A, 3, '60 14 8 14')}${ticks(110, 60, 6, A, .7)}</g>` + circ(98, S, 1) +
    `<g class="r2-spin" style="--t:14s"><path d="M0 0L${P(96, -.7)}A96 96 0 0 1 ${P(96, 0)}Z" fill="${A}" opacity=".12"/></g>` + circ(74, A, 1.4, '3 5') + circ(58, G, 8) +
    `<circle r="44" fill="#070303" stroke="${A}" stroke-width="2.4"/>` +
    nodes.map((t, i) => { const a = -Math.PI / 2 + (i + .5) * 2 * Math.PI / nodes.length, [x, y] = P(232, a).split(' '); return `<circle cx="${x}" cy="${y}" r="9" fill="#120b08" stroke="${A}" stroke-width="1.6"/><circle cx="${x}" cy="${y}" r="3" fill="${A}" class="r2-blink" style="--d:${-i}s"/><text x="${x}" y="${+y + (y > 0 ? 26 : -17)}" text-anchor="middle" fill="${S}" font-size="12">${t}</text>`; }).join(''), 'r2-fill') + '<div class="r2-core"><b data-r2clock></b></div>';
}
function fan() {
  const rays = many(520, (i) => { const a = rnd() * 2 * Math.PI, r = 80 + rnd() * 140, x = (r * 1.25 * Math.cos(a)).toFixed(0), y = (r * .9 * Math.sin(a)).toFixed(0), c = i % 7 === 0 ? R : i % 3 ? A : S; return `<path d="M0 0Q${(x * .5 - y * .18).toFixed(0)} ${(y * .5 + x * .18).toFixed(0)} ${x} ${y}" fill="none" stroke="${c}" stroke-width=".6" opacity="${(.3 + rnd() * .6).toFixed(2)}"/>${i % 6 ? '' : `<circle cx="${x}" cy="${y}" r="1.6" fill="${c}"/>`}`; });
  return svg('-300 -215 600 430', `<g class="r2-spin" style="--t:120s">${rays}</g>` + circ(206, G, 1, '2 6') + `<g class="r2-rev" style="--t:50s">${arc(192, .4, 2, A, 9)}${arc(192, 3.3, 4.4, R, 9)}${circ(178, S, 1, '26 8')}</g><circle r="30" fill="#070303" stroke="${A}" stroke-width="2"/><circle r="8" fill="${A}" class="r2-pulse"/>`, 'r2-fill');
}
function mesh() {
  const pts = Array.from({ length: 90 }, () => { const a = rnd() * 6.283, r = Math.sqrt(rnd()); return [r * 250 * Math.cos(a), r * 160 * Math.sin(a) - 10]; });
  let l = ''; pts.forEach((p, i) => pts.forEach((q, j) => { if (j > i && Math.hypot(p[0] - q[0], p[1] - q[1]) < 62) l += line(p[0].toFixed(0), p[1].toFixed(0), q[0].toFixed(0), q[1].toFixed(0), S, .7, .4); }));
  return svg('-300 -215 600 430', many(8, (i) => `<ellipse rx="262" ry="${20 + i * 22}" cy="-10" fill="none" stroke="${G}" stroke-width=".6" opacity=".35"/>`) + l + pts.map(([x, y], i) => `<circle cx="${x.toFixed(0)}" cy="${y.toFixed(0)}" r="${i % 6 ? 2.2 : 4.4}" fill="${i % 11 ? A : R}"${i % 4 ? '' : ` class="r2-blink" style="--d:${-(i % 6)}s"`}/>`).join('') +
    `<g transform="translate(95,70)">${circ(58, A, 2)}<g class="r2-spin" style="--t:20s">${circ(46, S, 6, '6 5')}</g>${circ(30, R, 1.5)}<circle r="10" fill="${A}" class="r2-pulse"/></g>` +
     '', 'r2-fill');
}
const iso = () => {
  const dia = (x, y, w, fill, o = 1, stroke = S) => `<path d="M${x} ${y - w / 2}L${x + w} ${y}L${x} ${y + w / 2}L${x - w} ${y}Z" fill="${fill}" fill-opacity="${o}" stroke="${stroke}" stroke-width="1.2"/>`;
  const slab = (x, y, w, h, c) => `<path d="M${x - w} ${y}v${h}l${w} ${w / 2}v${-h}Z" fill="${c}" opacity=".5"/><path d="M${x + w} ${y}v${h}l${-w} ${w / 2}v${-h}Z" fill="${c}" opacity=".28"/>` + dia(x, y, w, c, .2, c);
  const tower = (x, y, c, h) => slab(x, y - h, 17, h, c) + `<circle cx="${x}" cy="${y - h - 16}" r="3" fill="${c}" class="r2-blink" style="--d:${(-rnd() * 4).toFixed(1)}s"/>`;
  return svg('-300 -215 600 430', slab(0, 70, 270, 18, S) + many(9, (i) => `<path d="M${-270 + i * 30} ${70 + i * 15}l270 -135" stroke="${G}" stroke-width=".6" opacity=".6"/><path d="M${270 - i * 30} ${70 + i * 15}l-270 -135" stroke="${G}" stroke-width=".6" opacity=".6"/>`) + slab(0, 40, 170, 14, A) + slab(0, 12, 112, 12, S) + slab(0, -18, 66, 12, A) +
    tower(-190, 70, S, 34) + tower(190, 70, S, 46) + tower(-112, 118, A, 26) + tower(112, 118, R, 30) + tower(0, 178, A, 20) + tower(-100, 20, A, 52) + tower(100, 20, R, 40) + tower(0, -50, S, 20) +
    `<g class="r2-bob">${slab(0, -104, 36, 34, A)}${dia(0, -130, 24, R, .5, R)}</g><path d="M0 -60V-20M-100 -34L-40 -18M100 -20L40 -12" stroke="${A}" stroke-dasharray="3 5" class="r2-dash"/>` +
    many(6, (i) => { const x = [-190, 190, -112, 112, -100, 100][i], y = [20, 8, 80, 76, -48, -38][i]; return `<path d="M${x} ${y}l${x < 0 ? -34 : 34} -34h${x < 0 ? -44 : 44}" fill="none" stroke="${S}" stroke-width=".9"/>` + rect(x < 0 ? x - 80 : x + 36, y - 46, 44, 9, A, .5); }), 'r2-fill');
};
const mountain = () => {
  const ridge = (base, amp, c, o, d) => { let p = 'M0 300'; const n = 46; for (let i = 0; i <= n; i++) { const peak = Math.sin(i / n * Math.PI) ** 2; p += `L${(600 / n * i).toFixed(1)} ${(base - peak * amp * (.55 + rnd() * .6)).toFixed(1)}`; } return `<path class="r2-sway" style="--d:${d}s" d="${p}L600 300Z" fill="${c}" fill-opacity="${o}" stroke="${c}" stroke-width="1.3"/>`; };
  return svg('0 0 600 300', many(6, (i) => line(0, i * 50 + 20, 600, i * 50 + 20, G, .5, .5)) + many(12, (i) => line(i * 54 + 6, 0, i * 54 + 6, 300, G, .5, .3)) + ridge(235, 210, S, .2, 0) + ridge(260, 170, R, .34, -2) + ridge(285, 120, A, .36, -4) + `<circle cx="470" cy="62" r="26" fill="#050202" stroke="${A}" stroke-width="3"/><g transform="translate(470,62)" class="r2-pulse">${circ(36, A, 1, '2 6')}</g>`, 'r2-fill', 'none');
};
const terrain = () => {
  const N = 40, M = 24, H = (i, j) => { const x = i / N, y = j / M; return 175 * Math.exp(-((x - .28) ** 2 * 30 + (y - .4) ** 2 * 14)) + 70 * Math.exp(-((x - .66) ** 2 * 18 + (y - .62) ** 2 * 20)) + 9 * Math.sin(i * 1.7) * Math.cos(j * 1.3); };
  const pt = (i, j) => `${(14 + i * 12.6 + j * 5).toFixed(0)} ${(180 + j * 6 - i * 1 - H(i, j)).toFixed(0)}`;
  return svg('0 0 640 330', many(M + 1, (j) => `<path d="M${many(N + 1, (i) => pt(i, j) + ' ')}" fill="none" stroke="${j % 4 ? A : R}" stroke-width=".9" opacity=".8"/>`) + many(N + 1, (i) => `<path d="M${many(M + 1, (j) => pt(i, j) + ' ')}" fill="none" stroke="${A}" stroke-width=".6" opacity=".5"/>`) + `<path d="M${many(N + 1, (i) => pt(i, M) + ' ')}L630 310L130 310Z" fill="${R}" opacity=".2"/><g class="r2-scan r2-scan-t">${line(40, 20, 130, 310, W, 1, .7)}</g>` + many(9, (i) => `<g transform="translate(${150 + i * 42},20)">${circ(9, i % 3 ? A : W, 3)}<circle r="3" fill="${S}"/></g>`) + many(32, (i) => line(20 + i * 19.5, 318, 20 + i * 19.5, i % 4 ? 323 : 328, S)) + [[190, 40], [460, 150]].map(([x, y]) => `<path d="M${x} ${y}l30 -22h54" fill="none" stroke="${S}"/>` + rect(x + 40, y - 33, 42, 8, A, .7)).join(''), 'r2-fill', 'none');
};
const nodesphere = () => svg('-300 -130 600 260', `<g transform="translate(-95,0) scale(1.7)">${circ(68, G, 1, '2 5')}${circ(62, S, 1)}${many(5, (i) => `<ellipse rx="62" ry="${62 * Math.sin((i + 1) * Math.PI / 12)}" fill="none" stroke="${S}" stroke-width=".4" opacity=".5"/><ellipse class="r2-mer" style="--d:${-i * 2.4}s" rx="62" ry="62" fill="none" stroke="${S}" stroke-width=".5" opacity=".5"/>`)}${(() => { const p = Array.from({ length: 18 }, () => [(rnd() - .5) * 104, (rnd() - .5) * 104]); return p.map(([x, y], i) => line(x, y, p[(i + 1) % 18][0], p[(i + 1) % 18][1], i % 3 ? A : R, .6, .7) + `<circle cx="${x}" cy="${y}" r="${i % 3 ? 2 : 4}" fill="${i % 2 ? R : A}" class="r2-blink" style="--d:${-(i % 5)}s"/>`).join(''); })()}</g><g transform="translate(170,0)">${circ(104, G, 1, '2 5')}<g class="r2-spin" style="--t:30s">${arc(90, 0, 2.2, R, 12)}${arc(90, 2.4, 4.4, A, 12)}${arc(90, 4.6, 6, S, 12)}</g><g class="r2-rev" style="--t:22s">${circ(68, A, 3, '30 8 6 8')}</g>${circ(46, S, 1)}<circle r="24" fill="${R}" fill-opacity=".25" stroke="${A}" class="r2-pulse"/></g>`, 'r2-fill');
/* собственный кадр: чёрное солнце над пустыней и бастионом */
const scene = () => svg('0 0 640 300', `<defs><linearGradient id="r2sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1b1110"/><stop offset=".55" stop-color="#7a3b22"/><stop offset=".78" stop-color="#d89452"/><stop offset="1" stop-color="#3a1f12"/></linearGradient><radialGradient id="r2halo"><stop offset=".55" stop-color="#ffd9a0" stop-opacity=".85"/><stop offset="1" stop-color="#ffd9a0" stop-opacity="0"/></radialGradient></defs>${rect(0, 0, 640, 300, 'url(#r2sky)')}<circle cx="452" cy="108" r="78" fill="url(#r2halo)" class="r2-pulse"/><circle cx="452" cy="108" r="44" fill="#050202"/><path d="M0 206L70 186L120 196L168 150L182 150L188 88L204 76L214 92L220 152L256 170L330 200L420 188L520 204L640 180V300H0Z" fill="#2b1710"/><path d="M0 232Q110 196 230 232T470 226T640 222V300H0Z" fill="#1a0e0a"/><path d="M0 268Q160 226 330 268T640 252V300H0Z" fill="#0c0605"/><g fill="#0c0605"><rect x="262" y="178" width="8" height="34"/><rect x="276" y="190" width="6" height="22"/><path d="M548 116h54l-10 9h-34z" class="r2-bob"/></g><g class="r2-drift">${many(26, () => `<circle cx="${(rnd() * 640).toFixed(0)}" cy="${(150 + rnd() * 130).toFixed(0)}" r="${(rnd() * 1.4 + .3).toFixed(1)}" fill="#ffd9a0" opacity=".5"/>`)}</g>` + many(64, (i) => line(10 + i * 9.8, 6, 10 + i * 9.8, i % 5 ? 10 : 15, W, 1, .5)), 'r2-fill', 'xMidYMid slice');
const transport = () => `<div class="r2-tl">${svg('0 0 640 40', line(0, 14, 640, 14, G, 2) + many(80, (i) => line(i * 8 + 4, 22, i * 8 + 4, i % 8 ? 27 : 33, S, 1, .6)) + `<g class="r2-scan r2-scan-t">${rect(300, 4, 4, 22, R)}</g>`, 'r2-fill', 'none')}</div>`;

/* ---------- сборка ---------- */
const M = (title, body, cls = '') => `<div class="r2-m ${cls}"><div class="r2-h"><span>${title}</span><i></i></div>${body}</div>`;
const col = (cls, list) => `<div class="r2-col ${cls}">${list.join('')}</div>`;
const top = (title, tabs, jump) => `<div class="r2-top"><b>${title}</b><div class="r2-tabs">${tabs.map(([h, t]) => `<a href="#/${h}">${t}</a>`).join('')}</div>${jump ? `<button type="button" class="r2-jump">${jump} ↓</button>` : ''}<span class="r2-time" data-r2clock></span></div>`;
const hud = (title, tabs, L, C, Rr, B, jump = '') => top(title, tabs, jump) + col('r2-L', L) + `<div class="r2-C">${C}</div>` + col('r2-R', Rr) + (B.length ? `<div class="r2-B">${B.join('')}</div>` : '');

const SYS = [['status', 'Состояние'], ['hw', 'Железо'], ['dispatcher', 'Диспетчер'], ['security', 'Права'], ['release', 'Сборка']];
const AI = [['chat', 'Резонанс'], ['advisors', 'Советники'], ['consilium', 'Консилиум'], ['voice', 'Голос'], ['training', 'Обучение']];
const HERO = {
  dispatcher: () => hud('Диспетчер очереди', SYS,
    [M('Горизонт', spires(), 'r2-big'), M('Узел · это устройство', dev(), 'r2-big'), M('Потоки', area()), M('Очередь', hbars())],
    M('Рельеф очереди', mountain(), 'r2-grow1') + `<div class="r2-C3">${M('Слоты', cells(16, 5))}${M('Волны', bars(24, S))}${M('Такт', seq())}</div><div class="r2-C3 r2-donuts">${M('Поток I', gauge(A))}${M('Поток II', gauge(R))}${M('Поток III', gauge(S))}</div>`,
    [M('Загрузка узлов', gauges(2) + gauges(2)), M('Проверки', checks()), M('Переходы', nav(SYS))],
    [M('Нагрузка', bars(30)), M('Баланс', gauges(4)), M('Ход очереди', area(360, 80)), M('Матрица', dots())]),
  advisors: () => hud('Разум советников', AI,
    [M('Роли', gauges(3) + sliders()), M('Волны', hbars()), M('Устройство', dev())],
    M('Нейросеть советов', mesh() + hand(), 'r2-grow1') + `<div class="r2-C3 r2-tall">${M('Контур лица', face())}${M('Прицел камеры', compass())}${M('Отпечаток', gauge(S))}</div>`,
    [M('Связи', net()), M('Цепь связей', chip(), 'r2-big'), M('Переходы', nav(AI))],
    [M('Сканирование', area(360, 80)), M('Ячейки', cells()), M('Частоты', bars(30, R)), M('Карта', globe())]),
  consilium: () => hud('Консилиум · обзор', AI,
    [M('Компас мнений', radar()), M('Фокус', gauge(A), 'r2-big'), M('Линии', sliders())],
    M('Веер рассуждений', fan(), 'r2-grow1'),
    [M('Крона доводов', tree(), 'r2-big'), M('Расхождения', hbars()), M('Решётка', dots())],
    [M('Волна A', area(360, 76)), M('Волна B', area(360, 76)), M('Ходы', seq())], 'К панели совета'),
  voice: () => hud('Голос · кольцо записи', AI,
    [M('Время', clock()), M('Папки', folders(AI.concat([['translate', 'Перевод']])), 'r2-big'), M('Устройство', dev()), M('Линии', sliders())],
    vrail() + dock(AI) + horizon() + orbit(['Микрофон', 'Запись', 'Волна', 'Эхо', 'Шум', 'Выход']) + '<div class="r2-rec"><button type="button" class="r2-jump" data-click="#vxRec">● Запись</button></div>',
    [M('Сегодня', datebox()), M('Приборы', gauges(3)), M('Переходы', radial(AI.concat([['video', 'Видео']])), 'r2-big'), M('Спектр', area())],
    [M('Волна', bars(40)), M('Такт', seq()), M('Ячейки', cells()), M('Уровни', hbars())], 'К пульту записи'),
  effects: () => hud('Эффекты · орбита', [['effects', 'Эффекты'], ['settings', 'Настройки'], ['widgets', 'Виджеты']],
    [M('Время', clock()), M('Папки', folders([['notes', 'Заметки'], ['docs', 'Документы'], ['downloads', 'Загрузки'], ['video', 'Видео'], ['photo', 'Снимки'], ['voice', 'Звук']]), 'r2-big'), M('Устройство', dev()), M('Поток', area())],
    vrail() + dock([['effects', 'Эффекты'], ['widgets', 'Виджеты'], ['settings', 'Оформление'], ['home', 'Старт']]) + horizon() + orbit(['Стекло', 'Комета', 'Наклон', 'Магнит', 'Шейдер', 'Камера']),
    [M('Сегодня', datebox()), M('Приборы', gauges(3)), M('Переходы', radial([['settings', 'Оформление'], ['widgets', 'Виджеты'], ['status', 'Состояние'], ['home', 'Старт'], ['hw', 'Железо'], ['me', 'Я']]), 'r2-big'), M('Сетка', dots())],
    [M('Кадры', bars(30)), M('Ячейки', cells()), M('Такт', seq()), M('Баланс', gauges(4))], 'К каталогу'),
  widgets: () => hud('Виджеты · панорама', [['widgets', 'Виджеты'], ['home', 'Старт'], ['hw', 'Железо']], [], quads(), [], [], 'К живым виджетам'),
  training: () => hud('Обучение · вершины', AI, [], quads(), [], [], 'К карточкам'),
  hw: () => hud('Центр данных устройства', SYS,
    [M('Узел', dev()), M('Доли ресурсов', gauges(3)), M('Тренд', area()), M('Очереди', hbars())],
    kpi() + M('Изометрия узла', iso(), 'r2-grow1'),
    [M('Качество', gauges(2)), M('Модели', cells(14, 4)), M('Служба', area()), M('Обмен', bars(28, S))],
    [M('Главные', bars(30, R)), M('Проверки', checks()), M('Потоки', area(360, 80)), M('Решётка', dots())], 'К датчикам'),
  status: () => hud('Кольцо состояния NOX', SYS,
    [M('Время', clock()), M('Папки', folders([['chat', 'Резонанс'], ['notes', 'Заметки'], ['docs', 'Документы'], ['memory', 'Память'], ['downloads', 'Загрузки'], ['events', 'События']]), 'r2-big'), M('Проверки', checks()), M('Устройство', dev())],
    vrail() + dock(SYS) + horizon() + orbit(['Сеть', 'Ядра', 'Память', 'Диск', 'Видео', 'Сервер']),
    [M('Сегодня', datebox()), M('Графики', area()), M('Каналы', rows()), M('Переходы', radial(SYS.concat([['me', 'Я']])), 'r2-big')],
    [M('Пульс', area(360, 80)), M('Спектр', bars(30)), M('Ячейки', cells()), M('Волна', seq())], 'К источникам'),
  me: () => hud('Я · устройство', SYS,
    [M('Мир', earth(), 'r2-big'), M('Маршруты', net()), M('Устройство', dev())],
    orbit(['Диалоги', 'Заметки', 'Память', 'Карточки', 'Файлы', 'События']),
    [M('Датчики', area() + bars(28, S, 36)), M('Модули', rows()), M('Контуры', gauges(3)), M('Переходы', nav([['memory', 'Память'], ['notes', 'Заметки'], ['board', 'Доска'], ['downloads', 'Файлы']]))],
    [M('Проверки', checks()), M('Спектр', bars(30)), M('Решётка', dots()), M('Такт', seq())], 'К моим данным'),
  security: () => hud('Защита · инвентарь прав', SYS,
    [M('Щит', gauge(R), 'r2-big r2-neon'), M('Согласия', hbars(), 'r2-neon'), M('Проверки', checks(), 'r2-neon')],
heal('Ключ Создателя', A) + heal('Опасные действия', R) + rbtn(9) + `<div class="r2-inv">${[['Прицел защиты', scope()], ['Связи прав', area(240, 90)], ['Инвентарь', gauge(A)], ['Карта', iso()], ['Замки', tiles()], ['Запуск', play()]].map(([t, b], i) => M(t, b, 'r2-neon' + (i % 2 ? ' r2-red' : ''))).join('')}</div>`,
    [M('Периметр', radar(), 'r2-neon r2-red'), M('Шкалы', sliders(), 'r2-neon'), M('Переходы', nav(SYS), 'r2-neon')],
    [M('Журнал', seq(), 'r2-neon'), M('Приборы', gauges(4), 'r2-neon r2-red'), M('Нагрузка', bars(30, R), 'r2-neon')], 'К таблице прав'),
  release: () => hud('Правда о сборке · инфографика', SYS,
    [M('Версия', rows()), M('Кольца', gauges(3)), M('Ряды', hbars()), M('Проверки', checks())],
    M('Карта проверок', nodesphere(), 'r2-grow1') + `<div class="r2-C3">${M('Узлы', rows())}${M('Квитанции', rows())}${M('Сегменты', dots())}</div>` + `<div class="r2-C2">${M('Тесты', bars(36, R, 90))}${M('Диск', bars(36, S, 90))}</div>`,
    [M('Радар', radar(), 'r2-big'), M('Статусы', gauges(2) + gauges(2)), M('Переходы', nav(SYS))],
    [M('Матрица', cells()), M('Приборы', gauges(4)), M('Связи', net()), M('Такт', seq())], 'К отчёту'),
  tools: () => hud('Анализ ландшафта · инструменты', [['tools', 'Инструменты'], ['code', 'Код'], ['studio', 'Студия']], [],
    M('Рельеф функции', terrain(), 'r2-grow1'),
    [M('Последовательности', seq()), M('Клетки данных', cells(16, 7)), M('Ряды', rows())],
    [M('Таблица', rows()), M('Сегменты', area(300, 80)), M('Органы', sliders()), M('Шесть граней', gauge(A))], 'К калькулятору'),
  world: () => hud('Мир · круговой центр', [['world', 'Мир'], ['translate', 'Перевод'], ['me', 'Устройство']],
    [M('Глобус', earth(), 'r2-big'), M('Маршруты', net()), M('Часы', clock())],
    orbit(['Страны', 'Языки', 'Валюты', 'Время', 'Карта', 'Солнце']),
    [M('Данные', area() + bars(28, S, 36)), M('Модули', rows()), M('Контуры', gauges(3))],
    [M('Спектр', bars(30)), M('Решётка', dots()), M('Такт', seq()), M('Приборы', gauges(4))], 'К справочнику'),
  pc: () => hud('ПК · лента управления', [['pc', 'Управление'], ['hw', 'Железо'], ['security', 'Права']],
    [`<div class="r2-pair">${M('Связь', `<div class="r2-big-t">${navigator.onLine ? 'ОНЛАЙН' : 'ОФЛАЙН'}</div>${clock()}`)}${M('Позиция', dots())}${M('Отряд', gauge(S))}${M('Сетка', cells(8, 9))}${M('Линии', sliders())}${M('Уровни', hbars())}${M('Голос', bars(18))}${M('Карта', radar())}</div>`],
    `<div class="r2-screen">${scene()}<span>Экран ПК не подключён · ${nd}</span></div>${transport()}<div class="r2-C3">${M('Порт A', rows())}${M('Камера', seq())}${M('Транспорт', '<div class="r2-play"><i></i><i></i><i></i><i></i></div>')}</div>`,
    [`<div class="r2-feeds">ЛЕНТЫ</div>`, M('Главная карта', net(20, 220, 110)), M('Камера судна', globe()), M('Приборы', gauges(2)), M('Канал', area())], [], 'К Companion'),
};
/* рамочный режим (ref22 / ref04): боковые ленты вокруг рабочей страницы */
const FRAME = {
  translate: () => `<div class="r2-cine"><div class="r2-screen">${scene()}<span>Студия перевода · текст остаётся в браузере</span></div>${transport()}<div class="r2-C3">${M('Порт A', rows())}${M('Камера', seq())}${M('Транспорт', '<div class="r2-play"><i></i><i></i><i></i><i></i></div>')}</div></div>` + col('r2-L', [M('Связь', `<div class="r2-big-t">ЛОКАЛЬНО</div>${clock()}`), M('Эмблема', orb()), M('Режимы', toggles()), M('Позиция', dots()), M('Голос', bars(20)), M('Сетка', cells(10, 6))]) + col('r2-R', ['<div class="r2-feeds">ЛЕНТЫ</div>', M('Карта', net(20, 220, 110)), M('Мир', globe()), M('Приборы', gauges(2)), M('Канал', area())]) + `<div class="r2-foot">${transport()}</div>`,
  video: () => col('r2-L', [M('Связь', `<div class="r2-big-t">МОНТАЖ</div>${clock()}`), M('Эмблема', orb()), M('Режимы', toggles()), M('Позиция', dots()), M('Сигнал', bars(20)), M('Сетка', cells(10, 6))]) + col('r2-R', ['<div class="r2-feeds">ЛЕНТЫ</div>', M('Камера', radar()), M('Затвор', gauge(A)), M('Приборы', gauges(2)), M('Канал', area())]) + `<div class="r2-foot"><button type="button" class="r2-jump" data-click="#vdF">Добавить видео</button>${transport()}<div class="r2-play"><i></i><i></i><i></i><i></i></div></div>`,
};

const view = () => document.getElementById('view');
const route = () => location.hash.replace(/^#\/?/, '').split(/[/?]/)[0];
let timer = 0, cur = '';
const tick = () => { const d = new Date(), t = d.toLocaleTimeString('ru-RU'), ds = d.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' }); document.querySelectorAll('.r2 [data-r2clock]').forEach((n) => { n.textContent = t; }); document.querySelectorAll('.r2 [data-r2date]').forEach((n) => { n.textContent = ds; }); };
function apply() {
  const v = view(); if (!v) return;
  const id = route(), mode = Object.hasOwn(HERO, id) && !(id === 'voice' && innerWidth <= 1100) ? 'hero' : Object.hasOwn(FRAME, id) ? 'frame' : '';
  const old = v.querySelector(':scope > .r2');
  if (old && old.dataset.id === id) { if (v.firstElementChild !== old) v.prepend(old); return; }
  old?.remove();
  v.classList.toggle('r2-framed', mode === 'frame');
  if (mode) v.dataset.r2 = id; else delete v.dataset.r2;
  if (!mode) { clearInterval(timer); timer = 0; return; }
  seed = [...id].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) % 2147483646 || 1;
  const box = document.createElement('div');
  box.className = `r2 r2-${mode} r2-p-${id}`; box.dataset.id = id;
  box.innerHTML = (mode === 'hero' ? HERO : FRAME)[id]();
  box.addEventListener('click', (e) => { const j = e.target.closest('.r2-jump'); if (!j) return; const real = j.dataset.click && v.querySelector(j.dataset.click); if (real) { real.click(); real.scrollIntoView({ block: 'center' }); return; } box.nextElementSibling?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth', block: 'start' }); });
  v.prepend(box);
  if (cur !== id) { cur = id; v.scrollTop = 0; }
  if (!timer) timer = setInterval(tick, 1000);
  tick();
}
const v0 = view();
if (v0) new MutationObserver(apply).observe(v0, { childList: true });
addEventListener('hashchange', () => setTimeout(apply, 0));
document.addEventListener('nox:route-ready', apply);
apply();
