/* NOX · Пульт «ФАКТ» + сервисы. Правило: на плитке только то, что реально измерено здесь и сейчас (бейдж ФАКТ) либо честное «Н/Д» с причиной.
   Ничего не имитируется: нет ответа сервиса - нет цифры. Задержка = performance.now() вокруг реального запроса. NOX - ИИ-система; панель описывает состояние служб, а не «самочувствие». */
import { call } from '../api.js';
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const SERVICES = [
  { id: 'health', name: 'Ядро NOX', ep: '/v7/health', hint: 'проверка живости' },
  { id: 'mood', name: 'Состояние (UI)', ep: '/v7/state/mood_ui', hint: 'сводка для интерфейса' },
  { id: 'presence', name: 'Присутствие', ep: '/presence/state', hint: 'канал присутствия' },
  { id: 'council', name: 'Консилиум', ep: '/council', hint: 'движок совета', method: 'GET' },
  { id: 'memory', name: 'Память', ep: '/memory/api', hint: 'хранилище фактов', method: 'POST', body: { op: 'list' } }
];
const tile = (cls, k, v, sub, badge) => `<div class="fp-t ${cls}" role="group" aria-label="${esc(k)}: ${esc(v)}"><span class="fp-k">${esc(k)}</span><b class="fp-v">${esc(v)}</b><span class="fp-s">${esc(sub)}</span><i class="fp-b">${badge}</i></div>`;
export function factPanel(root, ctx, sig) {
  const sc = ctx?.scene, sch = document.documentElement.dataset.noxScheme || 'н/д';
  const red = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const local = [
    tile('ok', 'Сеть браузера', navigator.onLine ? 'в сети' : 'офлайн', 'navigator.onLine', 'ФАКТ'),
    tile('ok', 'Сцена', sc?.ok ? (sc.fps ? `${sc.fps} к/с` : `режим ${sc.level}`) : 'выкл.', sc?.ok ? (sc.fps ? `режим ${sc.level}` : 'к/с ещё не измерены') : 'сцена недоступна или скрыта', 'ФАКТ'),
    tile('ok', 'Оформление', sch === 'light' ? 'светлое' : sch === 'dark' ? 'тёмное' : sch, red ? 'движение уменьшено' : 'анимации включены', 'ФАКТ'),
    tile('ok', 'Устройство', `${navigator.hardwareConcurrency ?? 'н/д'} ядер`, navigator.deviceMemory ? `≈${navigator.deviceMemory} ГБ ОЗУ` : 'ОЗУ: н/д', 'ФАКТ')
  ].join('');
  root.innerHTML = `<section class="panel fp" aria-labelledby="fp-h"><div class="fp-head"><h2 id="fp-h">Пульт «ФАКТ»</h2><span class="fp-note">Только измеренное. Нет данных - честное «Н/Д».</span><button class="btn btn-secondary fp-re" type="button">Проверить заново</button></div>
    <div class="fp-grid" id="fp-grid">${local}<div class="fp-t wait" id="fp-svc"><span class="fp-k">Сервисы</span><b class="fp-v">…</b><span class="fp-s">опрос</span><i class="fp-b">ИЗМЕРЯЕТСЯ</i></div></div>
    <h3 class="fp-h3">Сервисы</h3><div class="fp-list" id="fp-list" role="list">${SERVICES.map((s) => `<div class="fp-r" role="listitem" data-id="${s.id}"><span class="fp-dot" aria-hidden="true"></span><span class="fp-n"><b>${esc(s.name)}</b><small>${esc(s.hint)} · <code>${esc(s.ep)}</code></small></span><span class="fp-st">опрос…</span><span class="fp-ms">—</span></div>`).join('')}</div></section>`;
  const run = async () => {
    let live = 0;
    await Promise.all(SERVICES.map(async (s) => {
      const t0 = performance.now(); let r;
      try { r = await call(s.ep, { method: s.method || 'GET', body: s.body }); } catch (e) { r = { cls: { status: 'OFFLINE', reason: String(e?.message || e) } }; }
      if (sig.aborted) return;
      const ms = Math.round(performance.now() - t0), st = r.cls?.status || 'Н/Д', ok = st === 'LIVE'; if (ok) live++;
      const row = root.querySelector(`[data-id="${s.id}"]`); if (!row) return;
      row.dataset.s = ok ? 'live' : 'down'; row.querySelector('.fp-st').textContent = ok ? 'LIVE' : `${st}${r.cls?.reason ? ' · ' + String(r.cls.reason).slice(0, 70) : ''}`;
      row.querySelector('.fp-ms').textContent = ok ? `${ms} мс` : 'Н/Д';
    }));
    if (sig.aborted) return;
    const svc = root.querySelector('#fp-svc'); if (svc) { svc.className = 'fp-t ' + (live === SERVICES.length ? 'ok' : live ? 'warn' : 'na'); svc.querySelector('.fp-v').textContent = `${live} из ${SERVICES.length}`; svc.querySelector('.fp-s').textContent = live ? 'отвечают сейчас' : 'ни один сервис не ответил'; svc.querySelector('.fp-b').textContent = 'ФАКТ'; }
  };
  root.querySelector('.fp-re').addEventListener('click', () => { root.querySelectorAll('.fp-r').forEach((r) => { r.dataset.s = ''; r.querySelector('.fp-st').textContent = 'опрос…'; }); run(); });
  run();
}
