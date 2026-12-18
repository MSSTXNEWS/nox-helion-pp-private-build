/* nox-viz.js — витрина графиков/диаграмм/формул. Готовые движки (mermaid, echarts, katex, highlight.js, markmap, cytoscape,
   svg-pan-zoom) подгружаются лениво из vendor_candidates по MANIFEST.json; весь HTML/SVG проходит через DOMPurify.
   Подключение: <script type="module" src="/features/web/nox-viz.js"></script>, затем NoxViz.render(el,{type:'mermaid',src:'graph TD;A-->B'}) */
const BASE = (window.NOX_VIZ_BASE || '/features/web/vendor_candidates/');
let MAN = null; const loaded = {};
async function manifest() { if (!MAN) MAN = await (await fetch(BASE + 'MANIFEST.json', {cache: 'no-cache'})).json(); return MAN; }
function addScript(src) { return new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('load ' + src)); document.head.appendChild(s); }); }
function addCss(href) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; document.head.appendChild(l); }
async function lib(name) {
  if (loaded[name]) return loaded[name];
  loaded[name] = (async () => {
    const m = (await manifest())[name]; if (!m) throw new Error('vendor not available: ' + name);
    for (const c of (m.css || [])) addCss(BASE + m.dir + '/' + c);
    for (const j of (m.js || [])) await addScript(BASE + m.dir + '/' + j);
    return m;
  })();
  return loaded[name];
}
async function clean(html, svg) { await lib('dompurify'); return window.DOMPurify.sanitize(html, svg ? {USE_PROFILES: {svg: true, svgFilters: true}} : {}); }
const R = {
  async mermaid(el, spec) { await lib('mermaid'); window.mermaid.initialize({startOnLoad: false, securityLevel: 'strict', theme: spec.theme || 'dark'});
    const {svg} = await window.mermaid.render('nv' + Math.random().toString(36).slice(2), spec.src); el.innerHTML = await clean(svg, true); },
  async chart(el, spec) { await lib('echarts'); const c = window.echarts.init(el, spec.theme || null); c.setOption(spec.option); new ResizeObserver(() => c.resize()).observe(el); return c; },
  async math(el, spec) { await lib('katex'); window.katex.render(spec.src, el, {throwOnError: false, displayMode: !!spec.display}); },
  async code(el, spec) { await lib('highlight.js'); const pre = document.createElement('pre'), code = document.createElement('code'); code.textContent = spec.src; if (spec.lang) code.className = 'language-' + spec.lang; pre.appendChild(code); el.replaceChildren(pre); window.hljs.highlightElement(code); },
  async markdown(el, spec) { await lib('marked'); el.innerHTML = await clean(window.marked.parse(spec.src)); },
  async svg(el, spec) { el.innerHTML = await clean(spec.src, true); await lib('svg-pan-zoom'); const s = el.querySelector('svg'); if (s) window.svgPanZoom(s, {controlIconsEnabled: true}); },
  async graph(el, spec) { await lib('cytoscape'); return window.cytoscape({container: el, elements: spec.elements, style: spec.style || [], layout: spec.layout || {name: 'cose'}}); },
};
export const NoxViz = { render(el, spec) { const f = R[spec.type]; if (!f) throw new Error('unknown viz type ' + spec.type); return f(el, spec); }, available: async () => Object.keys(await manifest()) };
window.NoxViz = NoxViz;
