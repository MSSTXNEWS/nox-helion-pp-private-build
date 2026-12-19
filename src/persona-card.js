/* Character Card v3 (chara_card_v3): валидация, нормализация, экспорт. Только пользовательские карточки в localStorage;
   личные паспорта/лица (PERSONAS_LOCKED) не подключаются. Чистые функции (тестируются в Node). */
const STR = ['name', 'description', 'personality', 'scenario', 'first_mes', 'mes_example', 'creator_notes', 'system_prompt', 'post_history_instructions', 'creator', 'character_version'];
const MAX = 20000;
export function validateCard(j) {
  const err = [];
  if (!j || typeof j !== 'object') return { ok: false, err: ['не JSON-объект'] };
  if (j.spec !== 'chara_card_v3') err.push('spec должен быть chara_card_v3');
  const d = j.data;
  if (!d || typeof d !== 'object') return { ok: false, err: [...err, 'нет data'] };
  if (typeof d.name !== 'string' || !d.name.trim()) err.push('data.name обязателен');
  for (const k of STR) if (d[k] != null && (typeof d[k] !== 'string' || d[k].length > MAX)) err.push(`data.${k}: строка до ${MAX} символов`);
  for (const k of ['alternate_greetings', 'tags']) if (d[k] != null && !(Array.isArray(d[k]) && d[k].every((x) => typeof x === 'string'))) err.push(`data.${k}: массив строк`);
  return { ok: !err.length, err };
}
export function normalizeCard(j) {
  const d = j.data, out = {};
  for (const k of STR) out[k] = typeof d[k] === 'string' ? d[k] : '';
  out.alternate_greetings = Array.isArray(d.alternate_greetings) ? d.alternate_greetings.slice(0, 20) : [];
  out.tags = Array.isArray(d.tags) ? d.tags.slice(0, 50) : [];
  out.extensions = d.extensions && typeof d.extensions === 'object' ? d.extensions : {};
  return { spec: 'chara_card_v3', spec_version: '3.0', data: out };
}
