/* W1-04 действия над фактами Памяти: «закрепить» (локально, отменяемо) и «забыть» (nox-consent → POST /memory/api op:forget; бэкенда нет → честный HOLD/ошибка, не имитация). */
import { call } from '../api.js';
import { NoxConsent } from '../components/nox-consent.js';
import { toastUndo } from './toast.js';
const pins = () => { try { return JSON.parse(localStorage.getItem('nox.memory.pins')) || []; } catch { return []; } };
export const pinned = (id) => pins().includes(String(id));
export const actions = (id) => `<span class="btn-list flex-nowrap"><button class="btn btn-sm" data-pin="${id}">${pinned(id) ? 'открепить' : 'закрепить'}</button><button class="btn btn-sm btn-outline-danger" data-forget="${id}">забыть</button></span>`;
export function bind(B, redraw) {
  B.addEventListener('click', async (e) => { const p = e.target.closest('[data-pin]'), f = e.target.closest('[data-forget]');
    if (p) { const id = p.dataset.pin, was = pinned(id), set = (on) => { const a = pins().filter((x) => x !== id); localStorage.setItem('nox.memory.pins', JSON.stringify(on ? [...a, id] : a)); redraw(); }; set(!was); toastUndo(was ? 'Факт откреплён' : 'Факт закреплён (локально)', () => set(was)); }
    if (f) { const id = f.dataset.forget; await NoxConsent.ask({ category: 'delete', title: 'Забыть факт ' + id, preview: `Факт ${id} будет удалён из памяти на сервере (POST /memory/api op:forget).\nБез серверного бэкенда действие не выполнится.`,
      execute: async () => { const r = await call('/memory/api', { method: 'POST', body: { op: 'forget', id }, timeout: 6000 }); if (r.cls.status !== 'LIVE') throw new Error('HOLD: ' + (r.cls.reason || 'сервер памяти недоступен')); redraw(); return r.data; } }); } });
}
