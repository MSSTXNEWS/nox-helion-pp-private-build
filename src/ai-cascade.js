/* DSN-213 · Каскад моделей, своп и индикаторы загрузки (#/monitor). Монитор ролей: модель, стадия, VRAM, tok/s, статус.
   Источник — OpenTelemetry / Prometheus (W-08), эндпоинта в каноне нет → HOLD, без фейковых значений.
   Пустые показатели — «нет данных», не 0 и не процент. Правила канона: свободно ≥ 3 ГБ; простой GPU между стадиями ≤ 200 мс.
   Графиков нет (uPlot в проекте не подключён): значения — текстом. */
import { probe, payloadOf, captionOf, esc, every } from './ai-core.js';

export const ROLE_STATUS = Object.freeze(['cold', 'warming', 'hot', 'yield']);
export const MIN_FREE_GB = 3;
export const MAX_GAP_MS = 200;
const num = (v, unit = '') => (typeof v === 'number' && Number.isFinite(v) ? v + unit : 'нет данных');

/** Чистая сборка таблицы и предупреждений из ответа каскада. */
export function cascadeView(res) {
  if (res.cls.status !== 'LIVE') return { state: res.cls.status.toLowerCase(), text: captionOf(res.cls), rows: [], warnings: [] };
  const d = payloadOf(res) || {};
  const rows = (Array.isArray(d.roles) ? d.roles : []).filter((r) => r && typeof r.role === 'string').map((r) => ({
    role: r.role,
    model: typeof r.model === 'string' && r.model ? r.model : 'нет данных',
    stage: typeof r.stage === 'string' && r.stage ? r.stage : 'нет данных',
    vram: num(r.vram_gb, ' ГБ'),
    toks: num(r.tok_s, ' tok/s'),
    status: ROLE_STATUS.includes(r.status) ? r.status : 'нет данных',
  }));
  const warnings = [];
  const free = d.gpu && typeof d.gpu.free_gb === 'number' ? d.gpu.free_gb : null;
  if (free === null) warnings.push('свободная VRAM: нет данных');
  else if (free < MIN_FREE_GB) warnings.push(`свободно ${free} ГБ — меньше ${MIN_FREE_GB} ГБ (правило канона)`);
  if (typeof d.gap_ms === 'number' && d.gap_ms > MAX_GAP_MS) warnings.push(`простой GPU между стадиями ${d.gap_ms} мс — больше ${MAX_GAP_MS} мс`);
  if (d.snapshot_at) warnings.push('снимок: ' + esc(d.snapshot_at));
  return { state: 'live', text: '', rows, warnings };
}

export function mountCascade(root, { intervalMs = 5000 } = {}) {
  root.innerHTML = `
    <section class="ai-cas" aria-labelledby="aiCasH">
      <h2 id="aiCasH" class="ai-cas__h">Каскад моделей</h2>
      <p class="ai-cas__state" role="status" aria-live="polite"></p>
      <ul class="ai-cas__warn"></ul>
      <div class="ai-cas__wrap"><table class="ai-cas__table">
        <caption>Роли и VRAM</caption>
        <thead><tr><th scope="col">Роль</th><th scope="col">Модель</th><th scope="col">Стадия</th><th scope="col">VRAM</th><th scope="col">Скорость</th><th scope="col">Статус</th></tr></thead>
        <tbody></tbody></table></div>
    </section>`;
  const st = root.querySelector('.ai-cas__state'), warn = root.querySelector('.ai-cas__warn'), tb = root.querySelector('tbody');
  const refresh = async () => {
    const v = cascadeView(await probe('cascade'));
    st.textContent = v.state === 'live' ? 'обновляется каждые 5 с' : v.text;
    warn.innerHTML = v.warnings.map((w) => `<li>${w}</li>`).join('');
    tb.innerHTML = v.rows.length ? v.rows.map((r) => `<tr data-st="${esc(r.status)}"><th scope="row">${esc(r.role)}</th><td>${esc(r.model)}</td><td>${esc(r.stage)}</td><td>${esc(r.vram)}</td><td>${esc(r.toks)}</td><td>${esc(r.status)}</td></tr>`).join('')
      : `<tr><td colspan="6">${esc(v.state === 'live' ? 'ролей нет' : 'нет данных')}</td></tr>`;
  };
  const stop = every(refresh, intervalMs);
  return { destroy: stop };
}

export const mount = (el) => mountCascade(el);
