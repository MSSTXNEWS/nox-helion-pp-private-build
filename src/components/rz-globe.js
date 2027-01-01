/* Резонанс · модуль «Мир» (ref31: глобус сбоку). Готовое: globe.gl (MIT, vendor/globe) + world-atlas/topojson-client (ISC, vendor/world). Только границы суши, без данных и цифр. */
const url = (p) => new URL('../../vendor/' + p, import.meta.url).href;
let lib;
const load = () => (lib ||= new Promise((ok, no) => { if (window.Globe) return ok(); const s = document.createElement('script'); s.src = url('globe/globe.gl.min.js'); s.onload = ok; s.onerror = () => { lib = null; no(new Error('globe.gl')); }; document.head.append(s); }));
export async function mountGlobe(host, signal) {
  try {
    const [, topo, atlas] = await Promise.all([load(), import('../../vendor/world/topojson.bundle.js'), fetch(url('world/countries-110m.json')).then((r) => r.json())]);
    if (signal.aborted || !host.isConnected) return;
    const g = window.Globe()(host); g.backgroundColor('rgba(0,0,0,0)').showAtmosphere(true).atmosphereColor('#e8a254').atmosphereAltitude(.18)
      .showGraticules(true)
      .pathsData(topo.mesh(atlas, atlas.objects.countries).coordinates).pathPointLat((p) => p[1]).pathPointLng((p) => p[0]).pathColor(() => '#ffcf8f').pathTransitionDuration(0);   /* линии границ (ref31): дёшево, без расчёта сот */
    g.globeMaterial().color.set('#160d09'); g.controls().enableZoom = false;
    const gl = g.renderer().getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info'), soft = /swiftshader|llvmpipe|software/i.test(ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : '');
    const calm = soft || matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';
    g.controls().autoRotate = !calm; g.controls().autoRotateSpeed = .8; if (calm) setTimeout(() => g.pauseAnimation(), 1500);
    const fit = () => { const w = host.clientWidth; if (w) g.width(w).height(Math.min(w, 220)); g.pointOfView({ lat: 30, lng: 20, altitude: 1.9 }); };
    const ro = new ResizeObserver(fit); ro.observe(host); fit();
    signal.addEventListener('abort', () => { ro.disconnect(); g._destructor?.(); });
  } catch (e) { console.warn('глобус не загрузился', e); host.closest('section')?.remove(); }
}
