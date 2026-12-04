/* NOX mobile: ленивая загрузка ГОТОВЫХ библиотек с CDN (только разрешительные лицензии: MIT/Apache-2.0/BSD/MPL/OFL). Ничего не бандлится в репо. */
const CDN = 'https://cdn.jsdelivr.net/npm/';
export const LIBS = {
  marked:      { lic: 'MIT',          js: CDN + 'marked@12.0.2/marked.min.js', g: 'marked' },
  dompurify:   { lic: 'Apache-2.0/MPL', js: CDN + 'dompurify@3.2.4/dist/purify.min.js', g: 'DOMPurify' },
  dexie:       { lic: 'Apache-2.0',   js: CDN + 'dexie@4.0.11/dist/dexie.min.js', g: 'Dexie' },
  tiptap:      { lic: 'MIT',          esm: [CDN + '@tiptap/core@2.11.5/+esm', CDN + '@tiptap/starter-kit@2.11.5/+esm'] },
  cropper:     { lic: 'MIT',          js: CDN + 'cropperjs@1.6.2/dist/cropper.min.js', css: CDN + 'cropperjs@1.6.2/dist/cropper.min.css', g: 'Cropper' },
  transformers:{ lic: 'Apache-2.0',   esm: [CDN + '@huggingface/transformers@3.7.6/+esm'] },
  mediabunny:  { lic: 'MPL-2.0',      esm: [CDN + 'mediabunny@1.20.0/+esm'] },
  wavesurfer:  { lic: 'BSD-3-Clause', esm: [CDN + 'wavesurfer.js@7.10.1/dist/wavesurfer.esm.js'] },
  fabric:      { lic: 'MIT',          js: CDN + 'fabric@6.7.1/dist/index.min.js', g: 'fabric' },
  jspdf:       { lic: 'MIT',          js: CDN + 'jspdf@2.5.2/dist/jspdf.umd.min.js', g: 'jspdf' },
  pptxgen:     { lic: 'MIT',          js: CDN + 'pptxgenjs@3.12.0/dist/pptxgen.bundle.js', g: 'PptxGenJS' },
  pdfjs:       { lic: 'Apache-2.0',   esm: [CDN + 'pdfjs-dist@4.10.38/build/pdf.min.mjs'], worker: CDN + 'pdfjs-dist@4.10.38/build/pdf.worker.min.mjs' },
  tesseract:   { lic: 'Apache-2.0',   js: CDN + 'tesseract.js@5.1.1/dist/tesseract.min.js', g: 'Tesseract' },
  diff:        { lic: 'BSD-3-Clause', js: CDN + 'diff@5.2.0/dist/diff.min.js', g: 'Diff' },
  pizzip:      { lic: 'MIT (двойная MIT/GPL, берём MIT)', js: CDN + 'pizzip@3.2.0/dist/pizzip.min.js', g: 'PizZip' },
  docxtemplater:{ lic: 'MIT',         js: CDN + 'docxtemplater@3.61.1/build/docxtemplater.js', g: 'docxtemplater' },
  minisearch:  { lic: 'MIT',          js: CDN + 'minisearch@7.1.2/dist/umd/index.js', g: 'MiniSearch' }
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
