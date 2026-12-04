/* NOX mobile: готовые библиотеки, ЛОКАЛЬНЫЕ бандлы из vendor/ (esbuild, без CDN). Версии сверены с npm 2026-12-05.
   Исключение (флаг, не бандлится из-за размера wasm/моделей): transformers, tesseract: грузятся с CDN только по явному действию пользователя. */
const V = new URL('../vendor/', import.meta.url).href, CDN = 'https://cdn.jsdelivr.net/npm/';
export const LIBS = {
  marked:      { lic: 'MIT', ver: '18.4.0', js: V + 'marked.js', g: 'marked' },
  dompurify:   { lic: 'Apache-2.0/MPL', ver: '3.5.1', js: V + 'dompurify.js', g: 'DOMPurify' },
  dexie:       { lic: 'Apache-2.0', ver: '4.4.7', js: V + 'dexie.js', g: 'Dexie' },
  tiptap:      { lic: 'MIT', ver: '3.35.1', esm: [V + 'tiptap.js'] },
  cropper:     { lic: 'MIT', ver: '2.3.1', js: V + 'cropper.js', g: 'Cropper' },
  transformers:{ lic: 'Apache-2.0', cdn: true, esm: [CDN + '@huggingface/transformers@3.7.6/+esm'] },
  mediabunny:  { lic: 'MPL-2.0', ver: '1.66.5', esm: [V + 'mediabunny.js'] },
  wavesurfer:  { lic: 'BSD-3-Clause', ver: '8.1.1', esm: [V + 'wavesurfer.js'] },
  fabric:      { lic: 'MIT', ver: '7.4.0', js: V + 'fabric.js', g: 'fabric' },
  jspdf:       { lic: 'MIT', ver: '4.2.1', js: V + 'jspdf.js', g: 'jspdf' },
  pptxgen:     { lic: 'MIT', ver: '4.0.1', js: V + 'pptxgen.js', g: 'PptxGenJS' },
  pdfjs:       { lic: 'Apache-2.0', ver: '6.5.438', esm: [V + 'pdfjs.js'], worker: V + 'pdf.worker.min.mjs' },
  tesseract:   { lic: 'Apache-2.0', cdn: true, js: CDN + 'tesseract.js@5.1.1/dist/tesseract.min.js', g: 'Tesseract' },
  diff:        { lic: 'BSD-3-Clause', ver: '9.0.0', js: V + 'diff.js', g: 'Diff' },
  pizzip:      { lic: 'MIT (двойная MIT/GPL, берём MIT)', ver: '3.3.0', js: V + 'pizzip.js', g: 'PizZip' },
  docxtemplater:{ lic: 'MIT', ver: '3.71.1', js: V + 'docxtemplater.js', g: 'docxtemplater' },
  minisearch:  { lic: 'MIT', ver: '7.2.0', js: V + 'minisearch.js', g: 'MiniSearch' }
};
const cache = {};
const tag = (el) => new Promise((res, rej) => { el.onload = res; el.onerror = () => rej(new Error('CDN недоступен: ' + (el.src || el.href))); document.head.appendChild(el); });
export function lib(name) {
  if (cache[name]) return cache[name];
  const d = LIBS[name]; if (!d) return Promise.reject(new Error('нет библиотеки ' + name));
  cache[name] = (async () => {
    if (d.css) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = d.css; await tag(l); }
    if (d.esm) { const mods = await Promise.all(d.esm.map((u) => import(/* @vite-ignore */ u))); return Object.assign({}, ...mods); }
    if (window[d.g]) return window[d.g];
    const s = document.createElement('script'); s.src = d.js; s.crossOrigin = 'anonymous'; await tag(s);
    if (!window[d.g]) throw new Error('библиотека ' + name + ' не инициализировалась');
    return window[d.g];
  })();
  cache[name].catch(() => { delete cache[name]; });   // повторная попытка при следующем открытии
  return cache[name];
}
