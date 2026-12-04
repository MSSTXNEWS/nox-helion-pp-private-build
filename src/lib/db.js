/* NOX · локальная база (Dexie 4, Apache-2.0, vendor/dexie): книги, документы редактора, холсты. Всё остаётся в браузере. */
import Dexie from '../../vendor/dexie/dexie.mjs';
export const db = new Dexie('nox-local');
db.version(1).stores({ books: '++id, title, kind, addedAt', docs: 'id, title, updatedAt', canvases: 'id, title, updatedAt' });
/* v2: конструктор (графы litegraph), доска, музыка (треки-Blob), локальный граф доказательств */
db.version(2).stores({ graphs: 'id, title, updatedAt', boards: 'id, updatedAt', tracks: '++id, title, addedAt', evidence: 'id, updatedAt' });
export const uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'i' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7));
export const REDUCE = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';
let motionP; export const motion = () => (motionP ||= new Promise((ok) => { if (window.Motion) return ok(window.Motion); const s = document.createElement('script'); s.src = './vendor/motion/motion.js'; s.onload = () => ok(window.Motion); s.onerror = () => ok(null); document.head.append(s); }));
/* мини-тост с UNDO (локальные удаления) */
export function toastUndo(text, fn) { const t = document.createElement('wa-callout'); t.setAttribute('variant', 'neutral'); t.style.cssText = 'position:fixed;left:50%;bottom:90px;transform:translateX(-50%);z-index:150'; t.innerHTML = esc(text) + ' <wa-button size="s" class="un">Отменить</wa-button>'; document.body.append(t); const k = setTimeout(() => t.remove(), 7000); t.querySelector('.un').onclick = () => { clearTimeout(k); t.remove(); fn(); }; }
export const sha256 = async (buf) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', buf))].map((b) => b.toString(16).padStart(2, '0')).join('');
export const fmtBytes = (n) => (n > 1048576 ? (n / 1048576).toFixed(1) + ' МБ' : Math.max(1, Math.round(n / 1024)) + ' КБ');
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const loadScript = (src) => new Promise((ok, no) => { if (document.querySelector(`script[data-src="${src}"]`)) return ok(); const s = document.createElement('script'); s.src = src; s.dataset.src = src; s.onload = ok; s.onerror = () => no(new Error('не загрузился ' + src)); document.head.append(s); });
/* v3: закладки и история просмотра (кино: «продолжить») */
db.version(3).stores({ bookmarks: 'id, addedAt', watch: 'key, ts' });
/* v4: голосовые сообщения чата (Blob + длительность + пики волны) */
db.version(4).stores({ voice: 'id, ts' });

/* v5: «Доска мира» (I38): объекты, связи, группы с постоянными id */
db.version(5).stores({ wboards: 'id, updatedAt' });
