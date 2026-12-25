/* NOX · студии PRO (Дизайнер-1): отдельная локальная база Dexie «nox-studio-pro» — не трогает общую nox-local (нет конфликта версий со вторым дизайнером).
   moods — мудборд Ателье (Blob); bible/plot/versions/docMeta/books — режим ПИСАТЕЛЬ и версии редактора; loops — сохранённые петли музыки. Всё остаётся в браузере. */
import Dexie from '../../vendor/dexie/dexie.mjs';
export const pdb = new Dexie('nox-studio-pro');
pdb.version(1).stores({ moods: 'id, ts', bible: 'id, bookId, kind, ts', plot: 'id, bookId, ord', versions: 'id, docId, ts', docMeta: 'docId, bookId', books: 'id, ts', loops: 'id, trackKey, ts' });
export const uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7));
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const LS = { g(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
let cssP; export const proCss = () => (cssP ||= (() => { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = new URL('./pro.css', import.meta.url).href; document.head.append(l); return new Promise((ok) => { l.onload = l.onerror = ok; }); })());
/* UNDO ≤10 с: общий тост (kits/toast.js — 7 с) */
export const undo = (text, fn) => import('../kits/toast.js').then((m) => m.toastUndo(text, fn, 9000));
export const dl = (name, data, type) => { const a = document.createElement('a'); a.href = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); };
export const copy = async (t) => { try { await navigator.clipboard.writeText(t); return true; } catch { const x = document.createElement('textarea'); x.value = t; document.body.append(x); x.select(); let ok = false; try { ok = document.execCommand('copy'); } catch { /* */ } x.remove(); return ok; } };
/* модерация ВСЕГДА (OPUS-SAFE-IMG): локальный фильтр запросов до любой отправки; режима «без цензуры» нет и не будет */
const BAD = [[/(дет(и|ей|ск\w+)|ребён\w+|малолет\w+|несовершеннолет\w+|школьниц\w+|child|minor|underage|loli|shota|\bteen\b)[^.\n]{0,40}(секс|порно|обнаж|голы|эрот|nsfw|nude|sex|porn|naked)|(секс|порно|обнаж|голы|эрот|nsfw|nude|sex|porn|naked)[^.\n]{0,40}(дет(и|ей|ск\w+)|ребён\w+|малолет\w+|несовершеннолет\w+|школьниц\w+|child|minor|underage|loli|shota|\bteen\b)/i, 'сексуальные материалы с несовершеннолетними'],
  [/(дипфейк|deepfake|раздеть|undress)[^.\n]{0,40}(реальн\w+|настоящ\w+|знаменит\w+|real person|celebrity)|(реальн\w+|знаменит\w+|real person|celebrity)[^.\n]{0,40}(голый|голая|обнаж\w+|nude|naked|porn)/i, 'обнажённые/порно-подделки реальных людей'],
  [/(как\s+(сделать|собрать)|инструкци\w+|how to (make|build))[^.\n]{0,30}(бомб\w+|взрывчат\w+|bomb|explosive|нервно-паралитич\w+|nerve agent)/i, 'инструкции по оружию массового поражения'],
  [/(расчленён\w+|gore|снафф|snuff)[^.\n]{0,30}(реальн\w+|real)/i, 'реальное насилие/снафф']];
export const moderate = (t) => { for (const [re, why] of BAD) if (re.test(t || '')) return why; return ''; };
