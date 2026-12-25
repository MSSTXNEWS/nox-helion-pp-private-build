/* NOX · P2: mini-map для холста litegraph (DEF-014). Рисует только реальные узлы схемы и рамку видимой области; клик — переход. ≤40 строк. */
export function minimap(stage, gc, graph) {
  const W = 168, H = 108, cv = document.createElement('canvas'); cv.className = 'gx-mini'; cv.width = W * 2; cv.height = H * 2; cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', 'Мини-карта схемы: клик — перейти к области'); cv.title = 'Мини-карта';
  stage.append(cv); const x = cv.getContext('2d'); x.scale(2, 2); let box = null;
  const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim() || '#c2410c';
  const draw = () => { if (!cv.isConnected) return; const ns = graph._nodes || []; x.clearRect(0, 0, W, H); cv.hidden = !ns.length || !gc.canvas?.isConnected; if (cv.hidden) return;
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; ns.forEach((n) => { x0 = Math.min(x0, n.pos[0]); y0 = Math.min(y0, n.pos[1]); x1 = Math.max(x1, n.pos[0] + n.size[0]); y1 = Math.max(y1, n.pos[1] + n.size[1]); });
    const sc = gc.ds.scale || 1, vx = -gc.ds.offset[0], vy = -gc.ds.offset[1], vw = gc.canvas.width / (devicePixelRatio || 1) / sc, vh = gc.canvas.height / (devicePixelRatio || 1) / sc;
    x0 = Math.min(x0, vx); y0 = Math.min(y0, vy); x1 = Math.max(x1, vx + vw); y1 = Math.max(y1, vy + vh); const k = Math.min((W - 12) / (x1 - x0 || 1), (H - 12) / (y1 - y0 || 1));
    box = { x0, y0, k, ox: (W - (x1 - x0) * k) / 2, oy: (H - (y1 - y0) * k) / 2 }; const P = (a, b) => [box.ox + (a - x0) * k, box.oy + (b - y0) * k];
    x.fillStyle = css('--accent'); ns.forEach((n) => { const [a, b] = P(n.pos[0], n.pos[1]); x.globalAlpha = .75; x.fillRect(a, b, Math.max(3, n.size[0] * k), Math.max(2, n.size[1] * k)); });
    const [a, b] = P(vx, vy); x.globalAlpha = 1; x.strokeStyle = css('--text'); x.lineWidth = 1.2; x.strokeRect(a, b, vw * k, vh * k); };
  cv.addEventListener('pointerdown', (e) => { if (!box) return; const r = cv.getBoundingClientRect(), mx = (e.clientX - r.left) * W / r.width, my = (e.clientY - r.top) * H / r.height, sc = gc.ds.scale || 1;
    const gx = box.x0 + (mx - box.ox) / box.k, gy = box.y0 + (my - box.oy) / box.k; gc.ds.offset[0] = -gx + gc.canvas.width / (devicePixelRatio || 1) / sc / 2; gc.ds.offset[1] = -gy + gc.canvas.height / (devicePixelRatio || 1) / sc / 2; gc.setDirty(true, true); draw(); });
  const iv = setInterval(draw, 350); draw(); return () => { clearInterval(iv); cv.remove(); };
}
