/* NOX · Консилиум: чистая логика панели (без DOM). Источник ТЗ — прототип владельца nox-consilium.html.
   Раскладка этапов по волнам и пределы берутся из реестра движка (GET /council/registry), если он ответил;
   локальная раскладка — ТОЛЬКО предварительный запасной план (зеркало правил реестра: wave_layouts + wave_rules), помечается как такой. */
export const SCHEMA_VERSION = 1;
export const STAGES = 12;
export const RANGE = { models: [2, 10], waves: [1, 20] };           // ТЗ владельца (панель)
export const PROFILES = [
  { id: 'fast', label: 'Быстрый', models: 3, waves: 1 },
  { id: 'deep', label: 'Глубокий', models: 3, waves: 5 },
  { id: 'pro',  label: 'PRO',     models: 5, waves: 7 },
  { id: 'mega', label: 'MEGA',    models: 5, waves: 12 },
  { id: 'max',  label: 'MAX',     models: 5, waves: 20 }
];
export const cap = (models, waves) => models * waves;                 // верхняя граница экспертиз
export const matchProfile = (m, w) => PROFILES.find((p) => p.models === m && p.waves === w)?.id || null;
/* профиль движка по числу волн — то же правило, что config.profile_name на сервере */
export const engineMode = (w) => (w <= 1 ? 'fast' : w <= 5 ? 'deep' : w <= 7 ? 'pro' : w <= 12 ? 'mega' : 'max');

/** Раскладка 12 этапов по N волнам. layouts — wave_layouts реестра (если есть). Элемент 'x' = доп-проверка (13–20). */
export function planWaves(waves, layouts) {
  const L = layouts && layouts[String(waves)];
  if (L) return { waves: L.map((w) => [...w]), source: 'registry' };
  if (waves > 12) {
    const base = planWaves(12, layouts).waves;
    return { waves: [...base.slice(0, 10), ...Array.from({ length: waves - 12 }, () => ['x']), ...base.slice(10)], source: layouts ? 'registry+rules' : 'local' };
  }
  const g = waves - 2; if (g < 1) return { waves: [Array.from({ length: 12 }, (_, i) => i + 1)], source: 'local' };
  const sizes = Array.from({ length: g }, (_, i) => Math.floor(10 / g) + (i < 10 % g ? 1 : 0));
  let k = 1; const out = sizes.map((s) => Array.from({ length: s }, () => k++));
  return { waves: [...out, [11], [12]], source: layouts ? 'registry+rules' : 'local' };
}
/** «1–2» / «11» / «доп.» подпись волны */
export const waveLabel = (w) => (w[0] === 'x' ? 'доп-проверка' : w.length === 1 ? `этап ${w[0]}` : `этапы ${w[0]}–${w[w.length - 1]}`);
/** какая волна панели содержит этап движка (wave из SSE) */
export const waveOfStage = (plan, stage) => plan.findIndex((w) => w.includes(stage));

export function makeConfig({ models, waves, adaptive, seniors, fact_check, parallelism }) {
  return { models: +models, waves: +waves, adaptive: !!adaptive, seniors: !!seniors, fact_check: !!fact_check, parallelism: !!parallelism, schema_version: SCHEMA_VERSION };
}
/** что реально уходит в POST /council: JSON владельца + mode (профиль движка по волнам) */
export const requestConfig = (cfg) => ({ ...cfg, mode: engineMode(cfg.waves) });

/** допустимо ли для движка (panel_schema реестра) → причина отказа или '' */
export function engineLimit(cfg, schema) {
  if (!schema) return '';
  const [ml, mh] = schema.models_range || [], [wl, wh] = schema.waves_range || [];
  if (ml != null && (cfg.models < ml || cfg.models > mh)) return `движок принимает models ${ml}–${mh} (panel_schema), выбрано ${cfg.models}`;
  if (wl != null && (cfg.waves < wl || cfg.waves > wh)) return `движок принимает waves ${wl}–${wh}, выбрано ${cfg.waves}`;
  if (schema.supported_versions && !schema.supported_versions.includes(cfg.schema_version)) return `schema_version ${cfg.schema_version} не поддерживается`;
  return '';
}

/* ---------- SSE: разбор блоков ---------- */
export function parseSSE(buf) {            // → {events:[{event,data}], rest}
  const events = []; buf = buf.replace(/\r\n/g, '\n'); let i;
  while ((i = buf.indexOf('\n\n')) >= 0) {
    const blk = buf.slice(0, i); buf = buf.slice(i + 2); let ev = 'message', dt = '';
    for (const l of blk.split('\n')) { if (l.startsWith('event:')) ev = l.slice(6).trim(); else if (l.startsWith('data:')) dt += l.slice(5).replace(/^ /, ''); }
    if (dt) { try { events.push({ event: ev, data: JSON.parse(dt) }); } catch { /* не JSON — игнор (ping) */ } }
  }
  return { events, rest: buf };
}

/* ---------- редьюсер монитора: одно состояние из потока ИЛИ из журнала (GET /council/{id}) ---------- */
export const emptyRun = () => ({ id: null, started: false, finished: false, plan: null, mode: null, judge: null, models: [], wave: null, waves: {}, advisors: [], degraded: [], budget: null, series: [], final: null, error: null, stats: null, n: 0, last: null });
export function reduce(s, event, d) {
  s.n++; d = d || {};
  const W = (n) => (s.waves[n] ||= { wave: n, role: '', stage: '', status: 'wait', models: [], end: null });
  switch (event) {
    case 'start': s.id = d.id; s.started = true; s.plan = d.plan || null; s.mode = d.council_mode || null; s.judge = d.judge_mode || null; s.models = d.models || []; s.cascade = d.cascade; break;
    case 'wave_start': { const w = W(d.wave); Object.assign(w, { role: d.role, stage: d.stage, status: 'run', models: d.models || w.models }); s.wave = d.wave; break; }
    case 'advisor': {
      const key = (a) => a.wave === d.wave && a.model === d.model; let a = s.advisors.find((x) => key(x) && x.status === 'thinking');
      if (!a || d.status === 'thinking') { a = { wave: d.wave, model: d.model, status: d.status, sec: null, tokens: 0, text: null }; s.advisors.push(a); }
      Object.assign(a, d); break;
    }
    case 'wave_end': { const w = W(d.wave); w.status = 'done'; w.end = d; break; }
    case 'budget': s.budget = d; s.series.push({ n: s.series.length, sec: d.sec_used, tokens: d.tokens_used }); break;
    case 'degraded': s.degraded.push(d); break;
    case 'final': s.final = d; break;
    case 'done': s.finished = true; s.stats = d.stats || null; break;
    case 'error': s.error = d.detail || 'ошибка движка'; s.finished = true; break;
    default: s.extra = (s.extra || 0) + 1;       // неизвестные кадры (расширения движка) не ломают панель
  }
  s.last = event; return s;
}
export const fold = (events) => events.reduce((s, e) => reduce(s, e.event, e.data), emptyRun());
/** итоги для четырёх «живых» полей: только реальные данные, иначе null (= «Н/Д») */
export function summary(s) {
  const done = Object.values(s.waves).filter((w) => w.end);
  const lastEnd = done.length ? done[done.length - 1].end : null, note = lastEnd?.nox_note || null;
  return {
    check: lastEnd ? { judge: lastEnd.judge ?? s.judge, ranking: lastEnd.ranking || [], usefulness: lastEnd.usefulness ?? null, verified: lastEnd.verified ?? lastEnd.fact_check ?? null } : null,
    open: note && (note.disputed?.length || note.gaps?.length) ? { disputed: note.disputed || [], gaps: note.gaps || [] } : null,
    basis: note ? { next: note.next, reason: note.reason || '' } : null,
    spent: s.budget ? { sec: s.budget.sec_used, tokens: s.budget.tokens_used, left: s.budget.waves_left, vram: s.budget.vram_free_gb ?? null } : null
  };
}
