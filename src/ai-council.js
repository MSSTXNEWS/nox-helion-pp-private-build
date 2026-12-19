/* DSN-209 · Олимп и консилиум (#/council). Реальные эндпоинты: /council/health, /council/registry (раскладка волн и квоты),
   /council/{id} (журнал запуска, см. consilium/engine.js). Имена моделей скрыты до свода (фаза synthesis/done).
   Запрос, ушедший наружу, помечен «внешний»; при блоке AIRGAP показана причина и внешний вызов не делается.
   Ключи провайдеров в интерфейсе не показываются. */
import { probe, payloadOf, captionOf, esc, every, councilJournalUrl } from './ai-core.js';
import { call } from './api.js';

export const REVEAL_PHASES = Object.freeze(['synthesis', 'done']);

/** Имя модели до свода — «модель N» (номер в волне), после свода — имя из журнала. */
export const displayName = (m, idx, phase) => (REVEAL_PHASES.includes(phase) && typeof m?.name === 'string' && m.name ? m.name : 'модель ' + (idx + 1));

/** Квота провайдера: исчерпана при remaining === 0 (срок — из reset_at, если есть). */
export function quotaText(q) {
  if (!q || typeof q !== 'object') return { exhausted: false, text: 'квота: н/д' };
  if (q.remaining === 0) return { exhausted: true, text: 'квота исчерпана' + (q.reset_at ? ' до ' + q.reset_at : '') };
  if (Number.isInteger(q.remaining)) return { exhausted: false, text: 'осталось: ' + q.remaining };
  return { exhausted: false, text: 'квота: н/д' };
}

/** Чистая сборка вида панели из результатов probe() и журнала запуска. */
export function councilView({ health, registry, run, runId }) {
  const out = { gateway: captionOf(health?.cls) || 'шлюз отвечает', providers: [], waves: [], airgap: null, requests: [], runText: '' };
  if (!runId) out.runText = 'запуска не выбрано';
  const reg = payloadOf(registry);
  if (registry?.cls?.status === 'LIVE' && reg && Array.isArray(reg.providers)) {
    out.providers = reg.providers.filter((p) => p && typeof p.name === 'string').map((p) => ({ name: p.name, external: p.external === true, ...quotaText(p.quota) }));
  } else out.providers = [];
  if (!runId) return out;
  if (run?.cls?.status !== 'LIVE') { out.runText = captionOf(run?.cls); return out; }
  const d = payloadOf(run) || {}, phase = String(d.phase || '');
  out.phase = phase;
  out.waves = (Array.isArray(d.waves) ? d.waves : []).map((w, wi) => ({
    n: Number.isInteger(w?.n) ? w.n : wi + 1,
    models: (Array.isArray(w?.models) ? w.models : []).map((m, mi) => ({ label: displayName(m, mi, phase), state: typeof m?.state === 'string' ? m.state : 'н/д' })),
  }));
  if (d.airgap && d.airgap.blocked === true) out.airgap = 'AIRGAP заблокировал внешний запрос: ' + (d.airgap.reason || 'причина не передана');
  out.requests = (Array.isArray(d.requests) ? d.requests : []).filter((r) => r && typeof r.label === 'string')
    .map((r) => ({ label: r.label, where: r.external === true ? 'внешний' : 'локально' }));
  return out;
}

export function mountCouncil(root, { intervalMs = 5000 } = {}) {
  root.innerHTML = `
    <section class="ai-council" aria-labelledby="aiCouncilH">
      <h2 id="aiCouncilH" class="ai-council__h">Олимп и консилиум</h2>
      <p class="ai-council__gw" role="status" aria-live="polite"></p>
      <form class="ai-council__open" role="search">
        <label for="aiCouncilId">Запуск (id)</label>
        <input id="aiCouncilId" name="id" autocomplete="off" maxlength="80">
        <button type="submit" class="ai-btn">открыть</button>
      </form>
      <p class="ai-council__run" role="status" aria-live="polite"></p>
      <p class="ai-council__air" role="alert"></p>
      <div class="ai-council__waves"></div>
      <h3 class="ai-council__sub">Квоты внешних провайдеров</h3>
      <ul class="ai-council__quota"></ul>
      <h3 class="ai-council__sub">Запросы</h3>
      <ul class="ai-council__req"></ul>
    </section>`;
  const gw = root.querySelector('.ai-council__gw'), run = root.querySelector('.ai-council__run'), air = root.querySelector('.ai-council__air'),
    waves = root.querySelector('.ai-council__waves'), quota = root.querySelector('.ai-council__quota'), req = root.querySelector('.ai-council__req'),
    form = root.querySelector('.ai-council__open'), idIn = root.querySelector('#aiCouncilId');
  let runId = null;
  const paint = (v) => {
    gw.textContent = 'шлюз: ' + v.gateway;
    run.textContent = v.runText || (v.phase ? 'фаза: ' + v.phase + (REVEAL_PHASES.includes(v.phase) ? ' (имена открыты)' : ' (имена скрыты до свода)') : '');
    air.textContent = v.airgap || '';
    waves.innerHTML = v.waves.length ? v.waves.map((w) => `<section class="ai-council__wave" aria-label="волна ${esc(w.n)}"><h3>Волна ${esc(w.n)}</h3><ol>${w.models.map((m) => `<li data-st="${esc(m.state)}">${esc(m.label)} · ${esc(m.state)}</li>`).join('')}</ol></section>`).join('') : '';
    quota.innerHTML = v.providers.length ? v.providers.map((p) => `<li data-ex="${p.external}" data-exhausted="${p.exhausted}">${esc(p.name)}${p.external ? ' (внешний)' : ''} — ${esc(p.text)}</li>`).join('') : '<li>провайдеров нет в реестре (н/д)</li>';
    req.innerHTML = v.requests.length ? v.requests.map((r) => `<li data-where="${esc(r.where)}">${esc(r.label)} — ${esc(r.where)}</li>`).join('') : '<li>запросов нет</li>';
  };
  const refresh = async () => {
    const [health, registry, journal] = await Promise.all([
      probe('councilHealth'), probe('councilRegistry'),
      runId ? call(councilJournalUrl(runId), { timeout: 6000 }) : Promise.resolve(null),
    ]);
    paint(councilView({ health, registry, run: journal, runId }));
  };
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const v = idIn.value.trim();
    runId = /^[\w-]{1,80}$/.test(v) ? v : null;
    if (!runId) run.textContent = 'id запуска: только буквы, цифры, дефис';
    refresh().catch(() => {});
  });
  const stop = every(refresh, intervalMs);
  return { destroy: stop };
}

export const mount = (el) => mountCouncil(el);
