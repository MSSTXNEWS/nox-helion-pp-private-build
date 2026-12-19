/* DSN-205 · «Сон дня» и ночной цикл. Окно 02:00–06:00 МСК — значение по умолчанию канона (строка 993), решение владельца.
   Фаза: /v7/state/phase. Отчёт: sleepReport — эндпоинта нет → HOLD (не выдумывается).
   Пункт отчёта показывается только со ссылкой на эпизод (правило канона: отчёт без ссылок запрещён); без ссылки — скрыт и посчитан. */
import { probe, payloadOf, captionOf, esc, mskTime, mskHour, safeHref, capHtml } from './ai-core.js';

export const SLEEP_WINDOW = Object.freeze({ fromHour: 2, toHour: 6, tz: 'Europe/Moscow' });
export const MAX_ITEMS = 5;
export const TOTAL_STEPS = 7;

/** Внутри окна ночного цикла (МСК, верхняя граница не входит). */
export const inSleepWindow = (ts) => { const h = mskHour(ts); return h >= SLEEP_WINDOW.fromHour && h < SLEEP_WINDOW.toHour; };

/** Статус фазы из ответа /v7/state/phase. */
export function phaseLine(phase) {
  if (phase?.cls?.status !== 'LIVE') return { key: 'hold', text: captionOf(phase?.cls) || 'нет данных' };
  const d = payloadOf(phase) || {};
  const p = String(d.phase ?? d.state ?? '').toLowerCase();
  if (p === 'sleep' || p === 'сон') {
    const step = Number.isInteger(d.step) && d.step >= 1 && d.step <= TOTAL_STEPS ? d.step : null;
    return { key: 'sleep', text: step ? `идёт сон (шаг ${step} из ${TOTAL_STEPS})` : 'идёт сон (шаг н/д)' };
  }
  if (p === 'report' || p === 'ready' || p === 'отчёт') return { key: 'report', text: 'отчёт готов' };
  if (p === 'awake' || p === 'бодрствует') return { key: 'awake', text: 'бодрствует' };
  return { key: 'unknown', text: 'нет данных' };
}

/**
 * Пункты отчёта. Каждый пункт: { title, episode_url, ts? }. Без безопасной ссылки на эпизод — не показывается.
 * Возвращает { state: 'hold'|'empty'|'ready', items, unlinked, text }.
 */
export function reportView(report) {
  if (report?.cls?.status !== 'LIVE') return { state: 'hold', items: [], unlinked: 0, text: captionOf(report?.cls) };
  const raw = payloadOf(report);
  const list = Array.isArray(raw) ? raw : (Array.isArray(raw?.items) ? raw.items : []);
  if (!list.length) return { state: 'empty', items: [], unlinked: 0, text: 'пусто — данных ещё нет (первая ночь)' };
  const items = [], linkless = [];
  for (const it of list) {
    const href = safeHref(it?.episode_url);
    const title = typeof it?.title === 'string' ? it.title.trim() : '';
    if (href && title) items.push({ title, href }); else linkless.push(it);
  }
  const shown = items.slice(0, MAX_ITEMS);
  return { state: shown.length ? 'ready' : 'empty', items: shown, unlinked: linkless.length + Math.max(0, items.length - MAX_ITEMS), text: shown.length ? '' : 'пунктов со ссылкой на эпизод нет' };
}

export function mountSleep(root, { now = () => Date.now() } = {}) {
  root.innerHTML = `
    <section class="ai-sleep" aria-labelledby="aiSleepH">
      <h2 id="aiSleepH" class="ai-sleep__h">Сон дня</h2>
      <p class="ai-sleep__win">Ночной цикл: 02:00–06:00 МСК</p>
      <p class="ai-sleep__phase" data-key="unknown" role="status" aria-live="polite">загрузка…</p>
      <div class="ai-sleep__body" aria-live="polite"></div>
    </section>`;
  const phaseEl = root.querySelector('.ai-sleep__phase'), body = root.querySelector('.ai-sleep__body');
  const refresh = async () => {
    // фаза и отчёт опрашиваются независимо: отказ одного не скрывает другой
    const [phase, report] = await Promise.all([probe('phase'), probe('sleepReport')]);
    const p = phaseLine(phase);
    phaseEl.dataset.key = p.key; phaseEl.textContent = (inSleepWindow(now()) ? 'ночной цикл · ' : '') + p.text;
    const r = reportView(report);
    if (r.state === 'hold') { body.innerHTML = capHtml(report.cls, 'aiSleepCap'); return; }
    if (r.state === 'empty') { body.innerHTML = `<p class="ai-sleep__empty">${esc(r.text)}</p>`; return; }
    const at = payloadOf(report)?.ts;
    const stamp = at != null && !Number.isNaN(Date.parse(at)) ? ` <time datetime="${esc(new Date(at).toISOString())}">${esc(mskTime(Date.parse(at)))}</time>` : '';
    body.innerHTML = `<h3 class="ai-sleep__sub">Отчёт${stamp}</h3><ol class="ai-sleep__list">${r.items.map((it) =>
      `<li><a href="${esc(it.href)}">${esc(it.title)}</a></li>`).join('')}</ol>` +
      (r.unlinked ? `<p class="ai-cap" data-st="hold" role="status">скрыто пунктов без ссылки на эпизод: ${r.unlinked}</p>` : '');
  };
  const run = () => refresh().catch(() => {});
  const timer = setInterval(run, 15000); run();
  return { destroy() { clearInterval(timer); } };
}

export const mount = (el) => mountSleep(el);
