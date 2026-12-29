/* Команды NOX (ТЗ раздел 4): логика без DOM. Калькулятор — рекурсивный разбор, без eval.
   Данные из сети только читаются и возвращаются как строки; вывод на страницу — только textContent. */
export const NODATA = 'Нет данных';
const TIMEOUT_MS = 12000;
import { streamTurn } from '../api.js';
import * as ai from '../ai.js';
const live = new Set(); // все идущие запросы; СТОП прерывает их разом

export function abortAll() { for (const c of live) c.abort(); live.clear(); }

async function getJSON(url) {
  const ctl = new AbortController(); live.add(ctl);
  const timer = setTimeout(() => ctl.abort(), TIMEOUT_MS);
  try {
    const r = await fetch(url, { signal: ctl.signal });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return await r.json();
  } finally { clearTimeout(timer); live.delete(ctl); }
}

/* «считай»: + - * / % ( ), десятичная точка или запятая; всё остальное отвергается */
export function calc(src) {
  const s = String(src).replace(/,/g, '.');
  const t = s.match(/\d+\.?\d*|[-+*/%()]/g) || [];
  if (!t.length || t.join('') !== s.replace(/\s+/g, '')) throw new Error('не понял пример');
  let i = 0;
  const peek = () => t[i];
  const primary = () => {
    const x = t[i++];
    if (x === undefined) throw new Error('пример не закончен');
    if (x === '-') return -primary();
    if (x === '+') return primary();
    if (x === '(') { const v = expr(); if (t[i++] !== ')') throw new Error('нет закрывающей скобки'); return v; }
    const n = Number(x);
    if (Number.isNaN(n)) throw new Error('не понял пример');
    return n;
  };
  const term = () => {
    let v = primary();
    while (peek() === '*' || peek() === '/' || peek() === '%') {
      const o = t[i++], b = primary();
      v = o === '*' ? v * b : o === '/' ? v / b : v % b;
    }
    return v;
  };
  const expr = () => {
    let v = term();
    while (peek() === '+' || peek() === '-') {
      const o = t[i++], b = term();
      v = o === '+' ? v + b : v - b;
    }
    return v;
  };
  const r = expr();
  if (i !== t.length) throw new Error('лишнее в примере');
  if (!Number.isFinite(r)) throw new Error('деление на ноль или переполнение');
  return r;
}

/* «погода»: open-meteo, без ключа */
export async function weather(city) {
  const g = await getJSON('https://geocoding-api.open-meteo.com/v1/search?count=1&language=ru&name=' + encodeURIComponent(city));
  if (!g.results || !g.results[0]) return 'Город не найден: ' + city;
  const p = g.results[0];
  const j = await getJSON('https://api.open-meteo.com/v1/forecast?latitude=' + Number(p.latitude) +
    '&longitude=' + Number(p.longitude) + '&current=temperature_2m,wind_speed_10m,relative_humidity_2m&timezone=auto');
  const c = j.current || {};
  return `${p.name}: ${Math.round(c.temperature_2m)}°, ветер ${c.wind_speed_10m} км/ч, влажность ${c.relative_humidity_2m}% · open-meteo.com`;
}

/* «найти» / «модели» / «репо»: Википедия, Hugging Face, GitHub. Возвращает список строк. */
export async function search(kind, q) {
  const e = encodeURIComponent(q);
  if (kind === 'wiki') {
    const j = await getJSON('https://ru.wikipedia.org/w/api.php?origin=*&format=json&action=query&list=search&srlimit=5&srsearch=' + e);
    return (j.query?.search || []).map(r => `${r.title} — https://ru.wikipedia.org/?curid=${Number(r.pageid)}`);
  }
  if (kind === 'models') {
    const j = await getJSON('https://huggingface.co/api/models?limit=5&sort=downloads&search=' + e);
    return j.map(m => `${m.id} — скачиваний ${Number(m.downloads || 0)} — https://huggingface.co/${m.id}`);
  }
  const j = await getJSON('https://api.github.com/search/repositories?per_page=5&sort=stars&q=' + e);
  return (j.items || []).map(r => `${r.full_name} — ★ ${Number(r.stargazers_count)} — ${r.html_url}`);
}

/* «открыть <страница>»: поиск по data/sitemap.json (id или название) */
let sitemapCache = null;
export async function sitemap() {
  if (!sitemapCache) {
    const r = await fetch(new URL('data/sitemap.json', document.baseURI));
    if (!r.ok) throw new Error('HTTP ' + r.status);
    sitemapCache = await r.json();
  }
  return sitemapCache;
}
export async function findPage(q) {
  const n = q.trim().toLowerCase();
  if (!n) return null;
  const list = await sitemap();
  return list.find(p => p.id.toLowerCase() === n || String(p.title).toLowerCase() === n)
    || list.find(p => String(p.title).toLowerCase().includes(n) || p.id.toLowerCase().includes(n))
    || null;
}

/* Прочий текст: сервер только если задан в config.runtime.js (NOX_API.base) */
export async function turn(text) {
  const ctl = new AbortController(); live.add(ctl);
  let late = false; const timer = setTimeout(() => { late = true; ctl.abort(); }, 60000);
  let out = '';
  try {
    await streamTurn({ cid: 'cmd', message: text, signal: ctl.signal, onDelta: (t) => { out += t; } });
    return out || NODATA;
  } catch (err) {
    return NODATA + ' (' + (late ? 'ядро не ответило за 60 с' : ai.why(err)) + ')';
  } finally { clearTimeout(timer); live.delete(ctl); }
}

/* Локальные заметки и задачи этого браузера */
const LS = { notes: 'nox.cmd.notes', tasks: 'nox.cmd.tasks' };
export function getList(key) {
  try { const v = JSON.parse(localStorage.getItem(LS[key]) || '[]'); return Array.isArray(v) ? v : []; } catch { return []; }
}
export function addItem(key, text) {
  const list = getList(key); list.push({ t: text, at: new Date().toISOString() });
  try { localStorage.setItem(LS[key], JSON.stringify(list.slice(-200))); } catch { /* хранилище недоступно: только в текущем окне */ }
  return list.length;
}
