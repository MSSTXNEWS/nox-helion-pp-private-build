/* NOX · чистые операции над PDF поверх pdf-lib (MIT). Без DOM: проверяется из node. */
/* «1-3,5» → [0,1,2,4]; открытые концы «3-» и «-2» тоже понимаются */
export function parseRanges(text, total) {
  const out = [];
  for (const part of String(text).split(',').map((s) => s.trim()).filter(Boolean)) {
    const m = part.match(/^(\d*)\s*(-)?\s*(\d*)$/);
    if (!m || (!m[1] && !m[3])) throw new Error('непонятный диапазон: ' + part);
    const a = m[1] ? +m[1] : 1, b = m[2] ? (m[3] ? +m[3] : total) : a;
    if (a < 1 || b > total || a > b) throw new Error(`страницы ${part}: в файле их ${total}`);
    for (let i = a; i <= b; i++) out.push(i - 1);
  }
  if (!out.length) throw new Error('не указаны страницы');
  return out;
}
const open = async (L, bytes) => {
  try { return await L.PDFDocument.load(bytes); }
  catch (e) { throw new Error(/encrypt/i.test(e.message) ? 'PDF зашифрован: такие файлы не меняю' : 'это не читается как PDF'); }
};
export async function mergePdf(L, list) {
  const out = await L.PDFDocument.create();
  for (const bytes of list) { const src = await open(L, bytes); (await out.copyPages(src, src.getPageIndices())).forEach((p) => out.addPage(p)); }
  return out.save();
}
export async function extractPdf(L, bytes, ranges) {
  const src = await open(L, bytes), out = await L.PDFDocument.create();
  (await out.copyPages(src, parseRanges(ranges, src.getPageCount()))).forEach((p) => out.addPage(p));
  return out.save();
}
export async function splitPdf(L, bytes) {
  const src = await open(L, bytes), files = [];
  for (const i of src.getPageIndices()) { const out = await L.PDFDocument.create(); out.addPage((await out.copyPages(src, [i]))[0]); files.push(await out.save()); }
  return files;
}
/* images: [{bytes, png}] — уже перекодированные холстом (без EXIF); страница равна картинке */
export async function imagesToPdf(L, images) {
  const out = await L.PDFDocument.create();
  for (const { bytes, png } of images) {
    const img = png ? await out.embedPng(bytes) : await out.embedJpg(bytes);
    out.addPage([img.width, img.height]).drawImage(img, { x: 0, y: 0, width: img.width, height: img.height });
  }
  return out.save();
}
