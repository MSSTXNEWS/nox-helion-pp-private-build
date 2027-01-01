/* NOX · общий адаптер разделов разума (советники, консилиум): стеклянные модули (glass.css + augmented-ui), орбы-аватары
   и нейрооблако на готовом 3d-force-graph (MIT, vendor/forcegraph3d). Данные облака — только настоящая конфигурация. */
export const AUG = 'tl-clip br-clip border';
const href = (h) => new URL(h, import.meta.url).href;
export function assets() {
  for (const [id, h] of [['aug-css', '../../vendor/augmented-ui/augmented-ui.min.css'], ['gl-css', '../glass.css'], ['c5-css', './c5.css']]) if (!document.getElementById(id)) { const l = document.createElement('link'); l.id = id; l.rel = 'stylesheet'; l.href = href(h); document.head.append(l); }
}
export function glassify(nodes) { nodes.forEach((n) => { n.classList.add('gl'); n.setAttribute('data-augmented-ui', AUG); }); }
/* свой орб: чёрное солнце с кольцом заданного цвета */
export const orb = (c = '#e8a254') => 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><defs><radialGradient id="g"><stop offset=".55" stop-color="#070303"/><stop offset=".72" stop-color="${c}"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient></defs><circle cx="20" cy="20" r="20" fill="url(#g)"/><circle cx="20" cy="20" r="12" fill="none" stroke="#ffe2b4" stroke-width=".8" stroke-dasharray="9 4"/></svg>`);
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';
/* data: {nodes:[{id,name,color,val}], links:[{source,target}]} */
export async function cloud(host, data, sig) {
  let g = null, ro = null, raf = 0, next = data, dead = false;
  sig.addEventListener('abort', () => { dead = true; cancelAnimationFrame(raf); ro?.disconnect(); g?._destructor?.(); });
  try {
    const { ForceGraph3D } = await import('../../vendor/forcegraph3d/forcegraph3d.bundle.js'); if (dead) return null;
    g = ForceGraph3D({ controlType: 'orbit', rendererConfig: { alpha: true, antialias: true } })(host);
    const gl = g.renderer().getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info'), soft = /swiftshader|llvmpipe|software/i.test(ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : '');   /* без видеокарты не крутим */
    g.backgroundColor('rgba(0,0,0,0)').showNavInfo(false).enableNodeDrag(false).nodeResolution(10).nodeRelSize(5).nodeOpacity(.95).nodeColor((n) => n.color).nodeVal((n) => n.val || 1).nodeLabel((n) => n.name)
      .linkColor(() => '#e8b878').linkOpacity(.35).linkDirectionalParticles(soft || calm() || next.links.length > 160 ? 0 : 1).linkDirectionalParticleWidth(1.6).linkDirectionalParticleColor(() => '#ffd49a').warmupTicks(60).cooldownTime(4000);
    g.controls().enableZoom = false;
    g.onEngineStop(() => g.zoomToFit(0, 24));
    const fit = () => g.width(host.clientWidth || 400).height(host.clientHeight || 300);
    ro = new ResizeObserver(fit); ro.observe(host); fit(); g.graphData(next);
    setTimeout(() => !dead && g.zoomToFit(400, 24), 900);
    if (!calm() && !soft) { g.controls().autoRotate = true; g.controls().autoRotateSpeed = .7; const spin = () => { if (!document.hidden) g.controls().update(); raf = requestAnimationFrame(spin); }; spin(); }
  } catch (e) { console.warn('нейрооблако: WebGL недоступен', e); host.hidden = true; return null; }
  return { set(d) { next = d; g.graphData(d); setTimeout(() => !dead && g.zoomToFit(400, 24), 900); } };
}
