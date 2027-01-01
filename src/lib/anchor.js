/* Якоря цитат (NX10-P04): TextQuote (цитата + контекст) и TextPosition (смещения) по модели W3C Web Annotation,
   плюс SHA-256 редакции, к которой якорь привязан. Состояния: exact | moved | ambiguous | missing. Без зависимостей от DOM. */
const CTX = 32;
export const sha256 = async (text) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)))].map((b) => b.toString(16).padStart(2, '0')).join('');
export async function makeAnchor(text, start, end) {
  if (!(start >= 0 && end > start && end <= text.length)) throw new RangeError('пустое или неверное выделение');
  return { exact: text.slice(start, end), prefix: text.slice(Math.max(0, start - CTX), start), suffix: text.slice(end, end + CTX), start, end, sha: await sha256(text) };
}
const tail = (a, b) => { let n = 0; while (n < a.length && n < b.length && a[a.length - 1 - n] === b[b.length - 1 - n]) n++; return n; };
const head = (a, b) => { let n = 0; while (n < a.length && n < b.length && a[n] === b[n]) n++; return n; };
export function resolveAnchor(a, text) {
  const found = [];
  for (let i = text.indexOf(a.exact); i >= 0; i = text.indexOf(a.exact, i + 1)) found.push({ start: i, end: i + a.exact.length, score: tail(text.slice(Math.max(0, i - CTX), i), a.prefix) + head(text.slice(i + a.exact.length, i + a.exact.length + CTX), a.suffix) });
  if (!found.length) return { state: 'missing', candidates: [] };
  const full = a.prefix.length + a.suffix.length, best = Math.max(...found.map((f) => f.score)), top = found.filter((f) => f.score === best);
  /* одинаково подходящих мест несколько, или совпал только сам текст среди повторов — не угадываем */
  if (top.length > 1 || (found.length > 1 && best < Math.min(8, full))) return { state: 'ambiguous', candidates: found };
  const { start, end } = top[0];
  return { state: start === a.start && best === full ? 'exact' : 'moved', start, end, candidates: found };
}
