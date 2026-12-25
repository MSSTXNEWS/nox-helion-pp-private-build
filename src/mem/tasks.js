/* W8-23: «Превратить в задачи» — чек-лист (markdown, через marked.lexer) → карточки Доски (db.boards 'main', колонка todo) с обратной ссылкой. Идемпотентно по ключу backlink+текст. Это перенос в задачи, НЕ агент. */
import { marked } from '../../vendor/marked.esm.js';
import { db, uid } from '../lib/db.js';
import { undo10 } from './store.js';
export function parseItems(md) {
  const out = []; const walk = (toks) => toks.forEach((t) => { if (t.type === 'list') t.items.forEach((i) => { const first = (i.text || '').split('\n')[0].trim(); if (first) out.push(first.replace(/^\[[ x]\]\s*/i, '')); if (i.tokens) walk(i.tokens.filter((x) => x.type === 'list')); }); });
  walk(marked.lexer(String(md || ''))); return [...new Set(out.filter(Boolean))];
}
export async function toTasks(md, backlink) {
  const items = parseItems(md); if (!items.length) return { added: 0, skipped: 0, reason: 'в тексте нет пунктов списка (- пункт / 1. пункт / - [ ] пункт)' };
  const B = (await db.boards.get('main')) || { id: 'main', cols: [['todo', 'Очередь'], ['doing', 'В работе'], ['done', 'Готово (локально)']].map(([id, title]) => ({ id, title, cards: [] })), updatedAt: 0 };
  const have = new Set(B.cols.flatMap((c) => c.cards).map((c) => c.key)), add = [];
  for (const t of items) { const key = backlink + '|' + t; if (have.has(key)) continue; add.push({ id: uid(), title: t, note: 'из: ' + backlink, key, from: backlink, ts: Date.now() }); }
  const todo = B.cols.find((c) => c.id === 'todo') || B.cols[0]; todo.cards.push(...add); B.updatedAt = Date.now(); await db.boards.put(B);
  const ids = new Set(add.map((a) => a.id)); if (add.length) undo10(`Задач добавлено: ${add.length}`, async () => { const b = await db.boards.get('main'); b.cols.forEach((c) => { c.cards = c.cards.filter((x) => !ids.has(x.id)); }); await db.boards.put(b); });
  return { added: add.length, skipped: items.length - add.length };
}
if (typeof window !== 'undefined') window.noxToTasks = toTasks;
