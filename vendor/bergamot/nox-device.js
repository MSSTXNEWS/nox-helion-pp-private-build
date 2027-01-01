/* Перевод на устройстве: готовый движок Bergamot (@browsermt/bergamot-translator 0.4.9) и модели Mozilla ru↔en
   (пакеты @langle/mt-en-ru, @langle/mt-ru-en; MPL-2.0). Модели лежат частями по manifest.json и грузятся только по нажатию. */
import { LatencyOptimisedTranslator, TranslatorBacking } from './translator.js';
const DIR = new URL('./models/', import.meta.url);
const PAIRS = ['enru', 'ruen'];
const hex = (b) => Array.from(new Uint8Array(b), (x) => x.toString(16).padStart(2, '0')).join('');
class Local extends TranslatorBacking {
  async loadModelRegistery() { return PAIRS.map((p) => ({ from: p.slice(0, 2), to: p.slice(2), files: {} })); }
  async loadTranslationModel({ from, to }) {
    const base = new URL(`${from}${to}/`, DIR);
    const get = async (n) => { const r = await fetch(new URL(n, base)); if (!r.ok) throw new Error(`${n}: ${r.status}`); return r.arrayBuffer(); };
    const man = JSON.parse(new TextDecoder().decode(await get('manifest.json')));
    const file = async (f) => {
      const parts = await Promise.all(f.parts.map((p) => get(p.path)));
      const buf = await new Blob(parts).arrayBuffer();
      if (buf.byteLength !== f.size || (crypto.subtle && hex(await crypto.subtle.digest('SHA-256', buf)) !== f.sha256)) throw new Error('файл модели повреждён');
      return buf;
    };
    const [model, shortlist, vocab] = await Promise.all([file(man.files.model), file(man.files.lex), file(man.files.vocab)]);
    return { model, shortlist, vocabs: [vocab], qualityModel: null, config: {} };
  }
}
let tr = null;
export const has = (from, to) => PAIRS.includes(from + to);
export async function translate(from, to, text) {
  tr ||= new LatencyOptimisedTranslator({ pivotLanguage: null, onerror: (e) => console.error(e) }, new Local({ pivotLanguage: null }));
  /* по абзацам: переносы строк сохраняются */
  const out = [];
  for (const line of text.split('\n')) out.push(line.trim() ? (await tr.translate({ from, to, text: line, html: false })).target.text : '');
  return out.join('\n');
}
