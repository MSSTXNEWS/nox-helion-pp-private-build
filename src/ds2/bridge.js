/* NOX · ds2/bridge.js (Дизайнер-2): мост UI ↔ живые данные. Тонкий слой над api.liveStore + хелперы честного показа («н/д» вместо выдумки). */
import { liveStore } from '../api.js';
export { liveStore };
export const NA = 'н/д';
/** значение сигнала для показа: число/строка либо «н/д» */
export const show = (v, unit = '') => (v == null || v === '' || (typeof v === 'number' && !isFinite(v)) ? NA : String(v) + unit);
/** подпись канала /live для интерфейса */
export function liveLabel(st = liveStore.state) {
  return st.status === 'LIVE' ? 'канал /live: LIVE' : st.status === 'NA' ? 'канал /live: ещё не проверялся' : `канал /live: ${st.status}${st.reason ? ' — ' + st.reason : ''}`;
}
/** безопасная подписка с авто-отпиской по AbortSignal */
export function onLive(fn, signal) { const un = liveStore.subscribe(fn); signal?.addEventListener('abort', un, { once: true }); return un; }
