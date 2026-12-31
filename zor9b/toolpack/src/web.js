// Интернет без ключей: поиск, чтение страниц (Readability + Turndown), открытые API.
import { Readability } from '@mozilla/readability';
import TurndownService from 'turndown';
import { createSearch, formatResults, clipText } from './core.js';

const PRIVATE = /^(localhost|.*\.(local|internal|localhost)|0\.|10\.|127\.|169\.254\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.|\[)/i;

/** Адрес от модели: только http(s), без логина в адресе, без локальной сети. */
export function publicUrl(u) {
  const url = new URL(u);
  if (!/^https?:$/.test(url.protocol) || url.username || url.password || !url.hostname.includes('.') || PRIVATE.test(url.hostname)) throw new Error('адрес запрещён');
  return url.href;
}

export function htmlToText(html, parseHTML = (h) => new DOMParser().parseFromString(h, 'text/html')) {
  const doc = parseHTML(html);
  const art = new Readability(doc).parse();
  if (!art?.content) return (doc.body?.textContent ?? '').trim();
  // DOMParser внутри Turndown: отдаём уже разобранный узел
  const node = parseHTML(`<html><body>${art.content}</body></html>`).body;
  return `${art.title ?? ''}\n\n${new TurndownService({ headingStyle: 'atx' }).remove(['script', 'style']).turndown(node)}`.trim();
}

const enc = encodeURIComponent;
const list = (rows) => formatResults(rows.filter(Boolean));

export function webTools({ searxng, fetch: f = fetch, parseHTML, rerank } = {}) {
  const req = async (url, signal) => {
    const r = await f(url, { credentials: 'omit', signal: AbortSignal.any([AbortSignal.timeout(12000), ...(signal ? [signal] : [])]) });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    if (r.url) publicUrlUnlessLocalSearch(r.url);
    return r;
  };
  const publicUrlUnlessLocalSearch = (u) => (searxng && u.startsWith(searxng) ? u : publicUrl(u));
  const json = async (url, o) => (await req(url, o?.signal)).json();
  const search = createSearch({ searxng, fetch: f });
  const api = (help, params, run) => ({ help, params, run });
  return {
    web_search: api('search the internet', { query: 'string' }, async ({ query }, o) => {
      const rows = await search(query, o);
      return formatResults(rerank ? await rerank(query, rows) : rows);
    }),
    read_page: api('open a public web page and return its main text', { url: 'string' }, async ({ url }, o) => htmlToText(await (await req(publicUrl(url), o?.signal)).text(), parseHTML)),
    weather: api('current weather and 3 day forecast', { city: 'string' }, async ({ city }, o) => {
      const p = (await json(`https://geocoding-api.open-meteo.com/v1/search?count=1&name=${enc(city)}`, o)).results?.[0];
      if (!p) return 'город не найден';
      const w = await json(`https://api.open-meteo.com/v1/forecast?latitude=${p.latitude}&longitude=${p.longitude}&current=temperature_2m,wind_speed_10m,precipitation&daily=temperature_2m_max,temperature_2m_min,precipitation_sum&forecast_days=3&timezone=auto`, o);
      return JSON.stringify({ place: `${p.name}, ${p.country}`, current: w.current, daily: w.daily });
    }),
    currency: api('convert currency at the latest ECB rate', { amount: 'number', from: 'string', to: 'string' }, async ({ amount, from, to }, o) => {
      const [a, b] = [from, to].map((c) => String(c).toUpperCase());
      const j = await json(`https://api.frankfurter.app/latest?amount=${Number(amount) || 1}&from=${enc(a)}&to=${enc(b)}`, o);
      return `${j.amount} ${a} = ${j.rates[b]} ${b} (${j.date})`;
    }),
    wikidata: api('find an entity and its short description', { query: 'string' }, async ({ query }, o) => list(
      (await json(`https://www.wikidata.org/w/api.php?action=wbsearchentities&format=json&origin=*&language=en&limit=5&search=${enc(query)}`, o)).search
        .map((e) => ({ title: e.label, url: e.concepturi, content: e.description })))),
    papers: api('search scientific works (OpenAlex)', { query: 'string' }, async ({ query }, o) => list(
      (await json(`https://api.openalex.org/works?per-page=5&search=${enc(query)}`, o)).results
        .map((w) => ({ title: w.display_name, url: w.doi ?? w.id, content: `${w.publication_year}, cited ${w.cited_by_count}` })))),
    stackoverflow: api('search programming questions', { query: 'string' }, async ({ query }, o) => list(
      (await json(`https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=relevance&site=stackoverflow&pagesize=5&q=${enc(query)}`, o)).items
        .map((q) => ({ title: q.title, url: q.link, content: `score ${q.score}, answered: ${q.is_answered}` })))),
    hackernews: api('search tech news and discussions', { query: 'string' }, async ({ query }, o) => list(
      (await json(`https://hn.algolia.com/api/v1/search?hitsPerPage=5&query=${enc(query)}`, o)).hits
        .map((h) => ({ title: h.title ?? h.story_title, url: h.url ?? `https://news.ycombinator.com/item?id=${h.objectID}`, content: clipText(h.story_text ?? h.comment_text ?? `points ${h.points}`, 300) })))),
    books: api('search books (Open Library)', { query: 'string' }, async ({ query }, o) => list(
      (await json(`https://openlibrary.org/search.json?limit=5&q=${enc(query)}`, o)).docs
        .map((b) => ({ title: b.title, url: `https://openlibrary.org${b.key}`, content: `${b.author_name?.join(', ') ?? '?'}, ${b.first_publish_year ?? '?'}` })))),
  };
}
