/* NOX · адаптер nox.ui_cards.v1 (канон OMEGA XLVII.5): кадры card_start | card_delta | card_done → состояние карточек.
   Без DOM, чтобы проверяться отдельно. Неизвестные типы отбрасываются: типов строго 8. */
export const TYPES = ['card.answer', 'card.council_trace', 'card.vibe_diff', 'card.action_gate', 'card.horizon_abc', 'card.memory_ops', 'card.k1_telemetry', 'card.artifact'];
export const isCardFrame = (f) => !!f && /^card_(start|delta|done)$/.test(f.t || '');
export function createStore() {
  const cards = [], byId = new Map();
  return {
    cards,
    push(f) {
      if (!isCardFrame(f)) return null;
      const id = f.id || f.card_id; if (!id) return null;
      let c = byId.get(id);
      if (f.t === 'card_start') {
        const type = f.card || f.type; if (!TYPES.includes(type) || c) return null;
        c = { id, type, data: { ...(f.data || {}) }, done: false }; byId.set(id, c); cards.push(c); return c;
      }
      if (!c || c.done) return null;
      if (typeof f.text === 'string') c.data.text = (c.data.text || '') + f.text;
      for (const [k, v] of Object.entries(f.data || {})) c.data[k] = Array.isArray(v) && Array.isArray(c.data[k]) ? c.data[k].concat(v) : v;
      if (f.t === 'card_done') c.done = true;
      return c;
    }
  };
}
