/* NOX · D-B P1: отдельная локальная БД 'nox-p1b' (навыки, входящее, дела юр-студии, журнал файлов). Чужие схемы Dexie не тронуты. Всё — только этот браузер. */
import Dexie from '../../vendor/dexie/dexie.mjs';
export const pdb1 = new Dexie('nox-p1b');
pdb1.version(1).stores({ skills: 'id, name, ts', inbox: 'id, ts, state', cases: 'id, updatedAt', cdocs: 'id, caseId, ts', cevents: 'id, caseId, date', files: 'id, ts' });
export { rid, LSj, LSw, undo10, esc, fmtT, ago } from '../mem/store.js';
export const nl2 = (s) => String(s ?? '');
export const sha = async (buf) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', buf))].map((b) => b.toString(16).padStart(2, '0')).join('');
export const dl = (name, data, type = 'application/json') => { const a = document.createElement('a'); a.href = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], { type })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); };
/* ход в чат: только черновик композера (nox.chat.draft) — ничего не отправляется и не «выполняется» */
export const toChat = (text) => { try { localStorage.setItem('nox.chat.draft', text); } catch { /* нет хранилища */ } location.hash = '#/chat'; };
