/* DSN-207 · Ателье и студии (#/studio). Эндпоинты: /v7/graphics/status (GET), /v7/graphics/submit (POST).
   Ателье ждёт GPU — видно текстом («GPU отдан рою»); чат не блокируется. Режима отключения модерации нет:
   генерация проходит модерацию на сервере, в UI — только подпись политики (канон P-в, строки 7004–7008).
   Картинки: alt обязателен (из описания или «изображение без описания»), src — только безопасные ссылки. */
import { probe, payloadOf, captionOf, esc, safeHref } from './ai-core.js';

export const GPU_TEXT = Object.freeze({
  yielded: 'GPU отдан рою, Ателье ждёт',
  busy: 'генерация идёт на GPU',
  ready: 'GPU свободен',
});
export const POLICY_TEXT = 'Модерация включена на входе и выходе. Отключить её здесь нельзя.';

/** Вид страницы по ответу /v7/graphics/status. 503 — сервис недоступен, чат работает. */
export function atelierView(res) {
  if (res.cls.status === 'HOLD' && res.http === 503) return { state: 'unavailable', text: 'сервис Ателье недоступен (503): чат работает', gallery: [], queue: [] };
  if (res.cls.status !== 'LIVE') return { state: res.cls.status.toLowerCase(), text: captionOf(res.cls), gallery: [], queue: [] };
  const d = payloadOf(res) || {};
  const gpuKey = d.gpu?.state ?? d.gpu ?? d.yield_state ?? null;
  const gpu = GPU_TEXT[gpuKey] ?? 'нет данных о GPU';
  const gallery = (Array.isArray(d.gallery) ? d.gallery : []).map((g) => {
    const src = safeHref(g?.url);
    const alt = (typeof g?.alt === 'string' && g.alt.trim()) || (typeof g?.prompt === 'string' && g.prompt.trim()) || 'изображение без описания';
    return src ? { src, alt } : null;
  }).filter(Boolean);
  const queue = (Array.isArray(d.queue) ? d.queue : []).filter((q) => q && typeof q.id === 'string').map((q) => ({
    id: q.id, status: ['queued', 'running', 'done', 'error'].includes(q.status) ? q.status : 'unknown', error: typeof q.error === 'string' ? q.error : '',
  }));
  return { state: 'live', text: gpu, gpu: gpuKey, gallery, queue };
}

const QTXT = { queued: 'в очереди', running: 'генерация', done: 'готово', error: 'ошибка рендера', unknown: 'статус н/д' };

export function mountAtelier(root, { intervalMs = 10000 } = {}) {
  root.innerHTML = `
    <section class="ai-studio" aria-labelledby="aiStudioH">
      <h2 id="aiStudioH" class="ai-studio__h">Ателье</h2>
      <p class="ai-studio__gpu" role="status" aria-live="polite">загрузка…</p>
      <p class="ai-studio__policy">${esc(POLICY_TEXT)}</p>
      <form class="ai-studio__form">
        <label for="aiStudioPrompt">Описание для генерации</label>
        <textarea id="aiStudioPrompt" name="prompt" rows="3" maxlength="2000"></textarea>
        <button type="submit" class="ai-btn">поставить в очередь</button>
        <p class="ai-studio__send" role="status" aria-live="polite"></p>
      </form>
      <h3 class="ai-studio__sub">Очередь</h3>
      <ul class="ai-studio__queue"></ul>
      <h3 class="ai-studio__sub">Галерея</h3>
      <div class="ai-studio__grid"></div>
    </section>`;
  const gpuEl = root.querySelector('.ai-studio__gpu'), grid = root.querySelector('.ai-studio__grid'),
    qEl = root.querySelector('.ai-studio__queue'), form = root.querySelector('.ai-studio__form'),
    send = root.querySelector('.ai-studio__send'), ta = root.querySelector('#aiStudioPrompt');
  let busy = false;
  const paint = (v) => {
    gpuEl.textContent = v.text;
    if (v.state !== 'live') { grid.innerHTML = `<p class="ai-cap" data-st="${esc(v.state)}" role="status">${esc(v.text)}</p>`; qEl.innerHTML = ''; return; }
    qEl.innerHTML = v.queue.length ? v.queue.map((q) => `<li data-st="${esc(q.status)}">${esc(QTXT[q.status])}${q.error ? ' — ' + esc(q.error) : ''}</li>`).join('') : '<li>очередь пуста</li>';
    grid.innerHTML = v.gallery.length ? v.gallery.map((g) => `<figure class="ai-studio__fig"><img src="${esc(g.src)}" alt="${esc(g.alt)}" loading="lazy"></figure>`).join('') : '<p class="ai-studio__empty">галерея пуста</p>';
  };
  const refresh = async () => paint(atelierView(await probe('graphicsStatus')));
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const prompt = ta.value.trim();
    if (!prompt) { send.textContent = 'введите описание'; return; }
    if (busy) return; busy = true; send.textContent = 'отправляется…';
    const r = await probe('graphicsSubmit', { body: { prompt } });
    busy = false;
    send.textContent = r.cls.status === 'LIVE' ? 'поставлено в очередь' : 'не поставлено: ' + captionOf(r.cls);
    if (r.cls.status === 'LIVE') { ta.value = ''; refresh(); }
  });
  const timer = setInterval(() => refresh().catch(() => {}), intervalMs);
  refresh().catch(() => {});
  return { destroy() { clearInterval(timer); } };
}

export const mount = (el) => mountAtelier(el);
