// Аудит контраста WCAG для oklch/color-mix токенов (axe не умеет oklch и градиенты -> 'incomplete'). Возвращает нарушения < 4.5 (текст <18.66px/700 или <24px) либо < 3 (крупный).
(function () {
  const cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', { willReadFrequently: true });
  const rgba = (c) => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (f, b) => { const a = f[3] + b[3] * (1 - f[3]); return a ? [0, 1, 2].map((i) => (f[i] * f[3] + b[i] * b[3] * (1 - f[3])) / a).concat(a) : [0, 0, 0, 0]; };
  const lum = (c) => { const l = c.slice(0, 3).map((v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * l[0] + .7152 * l[1] + .0722 * l[2]; };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const fg0t = (cs) => rgba(cs.color)[3] < .05 || /text/.test(cs.webkitBackgroundClip || cs.backgroundClip || ''); // градиентный текст (background-clip:text) — не проверяется
  window.__contrastAudit = function (rootSel) {
    const root = document.querySelector(rootSel) || document.body; const base = rgba(getComputedStyle(document.documentElement).getPropertyValue('--nox-bg') || '#000'); const out = []; const seen = new Set();
    // фон = слои предков; градиент -> все его цветовые остановки (берём худший контраст)
    const stops = (bi) => (bi.match(/(?:oklch|oklab|color|rgba?|hsla?|lab|lch)\([^()]*(?:\([^()]*\)[^()]*)*\)/g) || []).map(rgba).filter((c) => c[3] > .5);
    // слои background-image верхнеуровневыми запятыми; если верхний слой почти непрозрачен (alpha>=.85 у всех остановок) — нижние (например, border-box градиент кромки) текст не видит
    const layersOf = (bi) => { const out = []; let d = 0, cur = ''; for (const ch of bi) { if (ch === '(') d++; if (ch === ')') d--; if (ch === ',' && d === 0) { out.push(cur); cur = ''; } else cur += ch; } out.push(cur); return out; };
    const stopsTop = (bi) => { const ls = layersOf(bi).filter((l) => /gradient/.test(l)); const first = ls.length ? stops2(ls[0]) : []; if (first.length && first.every((c) => c[3] >= .85)) return first; return stops(bi); };
    const stops2 = (l) => (l.match(/(?:oklch|oklab|color|rgba?|hsla?|lab|lch)\([^()]*(?:\([^()]*\)[^()]*)*\)/g) || []).map(rgba);
    const bgsOf = (el) => { let layers = []; for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const cs = getComputedStyle(e); const c = rgba(cs.backgroundColor); const gi = cs.backgroundImage !== 'none' && /gradient/.test(cs.backgroundImage) ? stopsTop(cs.backgroundImage) : null; if (gi && gi.length) { layers.push({ alts: gi }); break; } if (c[3] > 0) layers.push({ alts: [c] }); if (c[3] >= .999) break; }
      let accs = [base]; for (let i = layers.length - 1; i >= 0; i--) { const nx = []; for (const a of accs) for (const l of layers[i].alts) nx.push(over(l, a)); accs = nx; } return accs; };
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n; (n = w.nextNode());) {
      const t = n.nodeValue.trim(); if (!t) continue; const el = n.parentElement; if (!el || seen.has(el)) continue; seen.add(el);
      const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue; const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) continue;
      let op = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) op *= +getComputedStyle(e).opacity; if (op < .05) continue;
      if (el.closest('svg,.pv-bar,[hidden],[aria-hidden="true"],[disabled],[inert]') || el.closest('.sr-only')) continue;
      if (fg0t(cs)) continue; const bgs = bgsOf(el); let fg0 = rgba(cs.color); fg0[3] *= op; const px = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 700; const large = px >= 24 || (px >= 18.66 && bold); const need = large ? 3 : 4.5; let cr = 99; for (const bg of bgs) cr = Math.min(cr, ratio(over(fg0, bg), bg));
      if (cr < need) out.push({ sel: el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : ''), txt: t.slice(0, 28), cr: +cr.toFixed(2), need, px });
    }
    return out;
  };
})();
