/* NOX · «Инструменты файлов»: PDF (объединить, извлечь, разрезать, из картинок) и картинки (сжать, сменить формат, убрать метаданные).
   Всё в этом браузере, ничего не отправляется. pdf-lib (MIT), pica (MIT), JSZip (MIT) грузятся при первом действии. */
import { mergePdf, extractPdf, splitPdf, imagesToPdf } from './pdf-core.js';

const V = new URL('../../vendor/', import.meta.url).href;
const script = (src, key) => window[key] ? Promise.resolve(window[key]) : new Promise((ok, no) => {
  const s = document.createElement('script'); s.src = V + src; s.onload = () => ok(window[key]); s.onerror = () => no(new Error('не загрузился ' + src)); document.head.append(s);
});
const pdflib = () => import('../../vendor/pdf-lib/pdf-lib.esm.min.js');
const isPdf = (f) => f.type === 'application/pdf' || /\.pdf$/i.test(f.name);
const isImg = (f) => /^image\/(png|jpe?g|webp|gif|bmp|avif)$/.test(f.type);
const bytes = async (f) => new Uint8Array(await f.arrayBuffer());
const stem = (f) => f.name.replace(/\.[^.]+$/, '') || 'file';
const size = (n) => n > 1048576 ? (n / 1048576).toFixed(1) + ' МБ' : Math.max(1, Math.round(n / 1024)) + ' КБ';

export function download(blob, name) {
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
/* перекодирование через холст: ориентация применяется, EXIF и прочие метаданные не переносятся; уменьшение — pica */
export async function recode(file, { type = 'image/jpeg', quality = 0.85, maxSide = 0 } = {}) {
  const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });
  const k = maxSide > 0 ? Math.min(1, maxSide / Math.max(bmp.width, bmp.height)) : 1;
  const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(bmp.width * k)); c.height = Math.max(1, Math.round(bmp.height * k));
  if (k < 1) { const src = document.createElement('canvas'); src.width = bmp.width; src.height = bmp.height; src.getContext('2d').drawImage(bmp, 0, 0); const pica = (await script('pica/pica.min.js', 'pica'))(); await pica.resize(src, c); }
  else c.getContext('2d').drawImage(bmp, 0, 0);
  bmp.close();
  if (type === 'image/jpeg') { const g = c.getContext('2d'); g.globalCompositeOperation = 'destination-over'; g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); }
  const blob = await new Promise((ok) => c.toBlob(ok, type, quality));
  if (!blob) throw new Error('браузер не смог сохранить картинку');
  if (blob.type !== type) throw new Error('этот формат браузер не умеет сохранять');
  return blob;
}

let dlg, files = [];
const $ = (s) => dlg.querySelector(s);
const pdfBlob = (u8) => new Blob([u8], { type: 'application/pdf' });
const say = (t) => { $('#fxMsg').textContent = t; };
const ACTIONS = {
  merge: ['Объединить PDF', (p) => p.length > 1, async (p) => { const out = await mergePdf(await pdflib(), await Promise.all(p.map(bytes))); download(pdfBlob(out), 'объединено.pdf'); return `объединено файлов: ${p.length}, ${size(out.length)}`; }],
  extract: ['Извлечь страницы', (p) => p.length === 1, async ([f]) => { const out = await extractPdf(await pdflib(), await bytes(f), $('#fxRange').value); download(pdfBlob(out), stem(f) + '-страницы.pdf'); return 'страницы сохранены, ' + size(out.length); }],
  split: ['Разрезать по страницам (ZIP)', (p) => p.length === 1, async ([f]) => {
    const parts = await splitPdf(await pdflib(), await bytes(f)), JSZip = await script('jszip/jszip.min.js', 'JSZip'), zip = new JSZip();
    parts.forEach((u8, i) => zip.file(`${stem(f)}-${String(i + 1).padStart(3, '0')}.pdf`, u8));
    download(await zip.generateAsync({ type: 'blob' }), stem(f) + '-по-страницам.zip'); return 'страниц: ' + parts.length; }],
  img2pdf: ['Картинки → PDF', (p, i) => i.length > 0, async (p, imgs) => {
    const list = [];
    for (const f of imgs) { const png = f.type === 'image/png'; list.push({ png, bytes: await bytes(await recode(f, { type: png ? 'image/png' : 'image/jpeg', quality: 0.9 })) }); }
    const out = await imagesToPdf(await pdflib(), list); download(pdfBlob(out), 'картинки.pdf'); return `страниц: ${list.length}, ${size(out.length)}`; }],
  recode: ['Сжать картинки и убрать метаданные', (p, i) => i.length > 0, async (p, imgs) => {
    const type = $('#fxType').value, opt = { type, quality: +$('#fxQ').value / 100, maxSide: +$('#fxSide').value || 0 }, ext = { 'image/jpeg': 'jpg', 'image/webp': 'webp', 'image/png': 'png' }[type];
    const notes = [];
    for (const f of imgs) { const b = await recode(f, opt); download(b, `${stem(f)}-nox.${ext}`); notes.push(`${f.name}: ${size(f.size)} → ${size(b.size)}`); }
    return notes.join('; '); }],
};

function build() {
  dlg = document.createElement('dialog'); dlg.id = 'noxFxFiles'; dlg.className = 'nox-fx'; dlg.setAttribute('aria-labelledby', 'fxH');
  dlg.innerHTML = `<h2 id="fxH">Инструменты файлов</h2><p class="fx-dim">PDF и картинки обрабатываются в этом браузере и никуда не отправляются.</p>
    <label class="fx-drop">Выберите или перетащите файлы<input type="file" id="fxIn" multiple accept="application/pdf,image/*"></label>
    <ul id="fxList"></ul>
    <div class="fx-row fx-pdf"><label>Страницы <input id="fxRange" value="1" placeholder="1-3,5" size="8"></label></div>
    <div class="fx-row fx-img"><label>Формат <select id="fxType"><option value="image/jpeg">JPEG</option><option value="image/webp">WebP</option><option value="image/png">PNG</option></select></label>
      <label>Качество <input type="range" id="fxQ" min="30" max="100" value="80"></label><label>Длинная сторона <input id="fxSide" type="number" min="0" step="100" placeholder="как есть" style="width:8em"></label></div>
    <div class="fx-row" id="fxActs">${Object.entries(ACTIONS).map(([k, [t]]) => `<button type="button" data-a="${k}">${t}</button>`).join('')}</div>
    <p id="fxMsg" role="status" aria-live="polite"></p><div class="fx-row"><button type="button" id="fxClear">Очистить</button><button type="button" id="fxClose">Закрыть</button></div>`;
  document.body.append(dlg);
  $('#fxIn').addEventListener('change', (e) => { add(e.target.files); e.target.value = ''; });
  dlg.addEventListener('dragover', (e) => e.preventDefault());
  dlg.addEventListener('drop', (e) => { e.preventDefault(); add(e.dataTransfer.files); });
  $('#fxClear').onclick = () => { files = []; say(''); paint(); };
  $('#fxClose').onclick = () => dlg.close();
  $('#fxActs').addEventListener('click', async (e) => {
    const k = e.target.dataset?.a; if (!k) return;
    const p = files.filter(isPdf), i = files.filter(isImg);
    say('работаю…'); e.target.disabled = true;
    try { say('Готово: ' + await ACTIONS[k][2](p, i)); } catch (err) { say('Не вышло: ' + err.message); }
    e.target.disabled = false;
  });
}
function paint() {
  const list = $('#fxList'); list.replaceChildren(...files.map((f, n) => {
    const li = document.createElement('li'); li.textContent = `${f.name} · ${size(f.size)}`;
    const up = document.createElement('button'); up.type = 'button'; up.textContent = '↑'; up.disabled = !n; up.setAttribute('aria-label', 'Выше: ' + f.name); up.onclick = () => { [files[n - 1], files[n]] = [files[n], files[n - 1]]; paint(); };
    li.append(up); return li;
  }));
  const p = files.filter(isPdf), i = files.filter(isImg);
  dlg.querySelectorAll('[data-a]').forEach((b) => { b.hidden = !ACTIONS[b.dataset.a][1](p, i); });
  $('.fx-pdf').hidden = p.length !== 1; $('.fx-img').hidden = !i.length;
}
function add(list) {
  const all = [...(list || [])], ok = all.filter((f) => isPdf(f) || isImg(f));
  files.push(...ok); say(ok.length < all.length ? 'Принимаю только PDF и картинки' : ''); paint();
}
export function openFiles(list) {
  if (!dlg) build();
  if (!dlg.open) { files = []; say(''); dlg.showModal(); }
  add(list);
}
export const accepts = (f) => isPdf(f) || isImg(f);
