/* NOX · ds2/livefields.js: панель «Живые сигналы /live» (Статус, Диспетчер, Система, CPU/GPU/VRAM). Только liveStore; поля нет → «н/д» + причина. Ничего не имитируется. */
import { liveStore } from '../api.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const SETS = {
  status: [['presence', 'Присутствие', 'орб: сон / слушает / думает / говорит'], ['cascade', 'Каскад A→E', 'стадии текущего ответа'], ['cores', 'Три ядра', 'LONG / WORKING / TASK'], ['context', 'Контекст', 'заполнение окна'], ['advisors', 'Советники', 'кто сейчас работает'], ['idle', 'Простой', 'время без задач'], ['load', 'Нагрузка', 'очередь и ресурсы']],
  dispatcher: [['load', 'Очередь и нагрузка', 'одна очередь, один владелец GPU'], ['idle', 'Простой', 'время без задач'], ['advisors', 'Исполнители', 'активные роли'], ['cascade', 'Каскад', 'стадии'], ['ledger_tail', 'Журнал (хвост)', 'последние записи']],
  system: [['load', 'Нагрузка', ''], ['idle', 'Простой', ''], ['ledger_tail', 'Журнал (хвост)', ''], ['context', 'Контекст', '']],
  hw: [['load', 'Нагрузка', 'CPU/GPU/VRAM из /live'], ['idle', 'Простой', '']]
};
export const show = (v) => { if (v == null) return null; if (typeof v === 'number' || typeof v === 'string' || typeof v === 'boolean') return String(v); if (Array.isArray(v)) return v.length ? v.length + ' эл.' : '0'; const e = Object.entries(v).filter(([, x]) => typeof x !== 'object').slice(0, 3); return e.length ? e.map(([k, x]) => `${k} ${x}`).join(' · ') : Object.keys(v).length + ' полей'; };
export function mountLiveFields(host, kind, signal) {
  const set = SETS[kind]; if (!host || !set || host.querySelector('.lf')) return;
  const box = document.createElement('section'); box.className = 'panel lf'; box.setAttribute('aria-label', 'Живые сигналы'); host.append(box);
  const un = liveStore.subscribe((S) => {
    const ok = S.status === 'LIVE', why = ok ? 'поля нет в ответе /live' : S.reason || 'канал /live не подтверждён';
    box.innerHTML = `<div class="bm-hd"><h2>Живые сигналы</h2><span class="gl-chip" data-s="${ok ? 'live' : 'na'}">${ok ? '/live · LIVE' : 'н/д · ' + esc(S.status)}</span><span class="sp"></span><span class="gl-k">${S.ts ? new Date(S.ts).toLocaleTimeString('ru-RU') : 'не опрошено'}</span></div>
      <div class="lf-g">${set.map(([k, t, d]) => { const v = show(liveStore.field(k)); return `<div class="gl-l2 lf-c"><span class="gl-k">${esc(t)}</span>${v != null ? `<b class="mono">${esc(v)}</b><span class="dim">${esc(d)}</span>` : `<b class="gl-na">н/д</b><span class="dim">${esc(why)}</span>`}</div>`; }).join('')}</div>`;
  });
  signal?.addEventListener('abort', un, { once: true });
}
