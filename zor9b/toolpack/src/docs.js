// Документы и картинки: PDF (pdf.js), DOCX (mammoth), HTML (Readability), OCR (Tesseract, ru+en).
import { htmlToText } from './web.js';

export async function pdfText(bytes, pdfjs) {
  pdfjs ??= await import('pdfjs-dist');
  const task = pdfjs.getDocument({ data: new Uint8Array(bytes), isEvalSupported: false });
  const doc = await task.promise;
  const pages = [];
  for (let i = 1; i <= doc.numPages; i++) {
    const c = await (await doc.getPage(i)).getTextContent();
    pages.push(c.items.map((x) => x.str + (x.hasEOL ? '\n' : '')).join(''));
  }
  await task.destroy();
  return pages.join('\n\n');
}

export async function docxText(input) {
  const mammoth = (await import('mammoth')).default;
  return (await mammoth.extractRawText(input)).value;
}

export async function ocr(image, options = {}) {
  const { createWorker } = await import('tesseract.js');
  const w = await createWorker(['rus', 'eng'], 1, options);
  try { return (await w.recognize(image)).data.text.trim(); } finally { await w.terminate(); }
}

/** Любой файл пользователя → текст (и сразу в базу знаний, если передана). */
export async function ingest(name, bytes, { knowledge, pdfjs, ocrOptions, parseHTML, buffer } = {}) {
  const ext = name.toLowerCase().split('.').pop();
  const text = ext === 'pdf' ? await pdfText(bytes, pdfjs)
    : ext === 'docx' ? await docxText(buffer ? { buffer: Buffer.from(bytes) } : { arrayBuffer: bytes })
    : ['png', 'jpg', 'jpeg', 'webp', 'bmp'].includes(ext) ? await ocr(bytes, ocrOptions)
    : ['html', 'htm'].includes(ext) ? htmlToText(new TextDecoder().decode(bytes), parseHTML)
    : new TextDecoder().decode(bytes);
  knowledge?.add(name, text);
  return text;
}
