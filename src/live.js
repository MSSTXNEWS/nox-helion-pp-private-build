/* NOX · ЕДИНОЕ хранилище реальных сигналов «жизни» (CAN-ALIVE-003..010, AUD2-L02..L07/L11). Источник — GET /live/signals (OwnerPort, nox/orch/liveness.py).
   Контракт секции: { status: LIVE|HOLD|NA|OFFLINE|FAIL, reason, source, data }. Дизайнеры рисуют индикаторы ТОЛЬКО от live.get(name): не LIVE -> «н/д»/скрыть, без анимации и без выдуманных значений.
   События: nox:live {signals} на каждый ответ; nox:live:<section> при смене статуса/данных секции. Атрибут data-live-src=имя-секции связывает индикатор с источником (линтер tools/lint-live.mjs). */
import { call, poll } from './api.js';
const SECTIONS = ['presence', 'owner', 'preemption', 'memory_cores', 'supercontext', 'cascade', 'away', 'sleep', 'continuity'];
const st = { raw: null, res: null, last: {} };
const na = (name, why) => ({ status: 'NA', reason: why, source: '/live/signals', data: null, section: name });
export const live = {
  sections: SECTIONS,
  /** секция по имени; нет связи/ответа -> честный статус транспорта, не последнее «красивое» значение */
  get(name) {
    const r = st.res; if (!r) return na(name, 'ещё не опрошено');
    if (r.cls.status !== 'LIVE') return { status: r.cls.status, reason: r.cls.reason, source: '/live/signals', data: null, section: name };
    const s = st.raw && st.raw[name]; return s && typeof s === 'object' ? { ...s, section: name } : na(name, 'секции нет в ответе сервера');
  },
  isLive: (name) => live.get(name).status === 'LIVE',
  start(every = 5000) { if (live._stop) return; live._stop = poll('/live/signals', (r) => {
    st.res = r; st.raw = r.cls.status === 'LIVE' && r.data && typeof r.data === 'object' ? r.data : null;
    document.dispatchEvent(new CustomEvent('nox:live', { detail: { signals: st.raw, cls: r.cls } }));
    for (const n of SECTIONS) { const g = live.get(n), k = g.status + '|' + JSON.stringify(g.data); if (st.last[n] !== k) { st.last[n] = k; document.dispatchEvent(new CustomEvent('nox:live:' + n, { detail: g })); } }
  }, every); },
  stop() { live._stop?.(); live._stop = null; }
};
/** разовое чтение «пока вас не было»: одна строка или null (нет событий — молчание) */
export const awayLine = () => { const a = live.get('away'); if (a.status !== 'LIVE') return null; const e = a.data.events || {}, n = Object.values(e).reduce((x, y) => x + y, 0); return n ? `за время отсутствия: ${n} событий` + (a.data.proposals_waiting_owner ? `, ждут решения: ${a.data.proposals_waiting_owner}` : '') : null; };
export { call };
