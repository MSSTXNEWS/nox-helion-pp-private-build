// Локальные инструменты на готовых движках: mathjs (счёт, единицы), chrono (даты), MiniSearch (своя база).
import { create, all } from 'mathjs';
import * as chrono from 'chrono-node';
import MiniSearch from 'minisearch';

const math = create(all, { number: 'number' });
const evaluate = math.evaluate;
// выражение пишет модель: отключаем функции, меняющие сам движок
math.import(Object.fromEntries(['import', 'createUnit', 'evaluate', 'parse', 'simplify', 'derivative', 'resolve', 'reviver']
  .map((n) => [n, () => { throw new Error(`${n} отключена`); }])), { override: true });

export function calc(expression) {
  const s = String(expression);
  if (s.length > 500 || /\d{7,}\s*!|\b(zeros|ones|identity|range|random\w*)\s*\(|:/.test(s)) throw new Error('слишком тяжёлое выражение');
  return math.format(evaluate(s), { precision: 14 });
}

export function parseDate(text, now = new Date()) {
  const r = chrono.parse(text, now)[0] ?? chrono.ru.parse(text, now)[0];
  if (!r) throw new Error('дата не распознана');
  const d = r.start.date();
  const days = Math.round((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}, дней от сегодня: ${days}`;
}

export function createKnowledge() {
  const index = new MiniSearch({ fields: ['title', 'text'], storeFields: ['title', 'text'], searchOptions: { prefix: true, fuzzy: 0.15, boost: { title: 2 } } });
  let n = 0;
  return {
    add(title, text) {
      for (let i = 0; i < text.length; i += 1000) index.add({ id: n++, title, text: text.slice(i, i + 1200) });
    },
    search: (q, k = 4) => index.search(q).slice(0, k).map((r, i) => `[${i + 1}] ${r.title}\n${r.text}`).join('\n') || 'ничего не найдено',
  };
}

export function localTools({ knowledge } = {}) {
  const tools = {
    calc: { help: 'math, unit conversion, e.g. "12.5% * 80", "5 km to mile", "det([1,2;3,4])"', params: { expression: 'string' }, run: ({ expression }) => calc(expression) },
    date: { help: 'resolve a date phrase (en/ru) and count days from today', params: { text: 'string' }, run: ({ text }) => parseDate(text) },
  };
  if (knowledge) tools.knowledge_search = { help: 'search the local knowledge base and loaded documents', params: { query: 'string' }, run: ({ query }) => knowledge.search(query) };
  return tools;
}
