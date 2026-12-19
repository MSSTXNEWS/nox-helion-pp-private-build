/* NOX · студия «Фото» (Ателье, канон DSN-063 / OM-031 / OM-035), маршрут #/photo.
   Реальные эндпоинты — те же, что уже объявлены в src/pages/section.js:47 и data/inventory.json («АТЕЛЬЕ / Image Studio»):
     GET  /v7/graphics/status  — готовность Ателье; статус LIVE/HOLD/OFFLINE/FAIL классифицирует api.js (classify).
     POST /v7/graphics/submit  — постановка генерации / правки. Ответ LIVE: { images: [{ url, seed?, model? }] }.
   Контракт тела submit (mode, prompt, negative, seed, variants, source_image, + опц. steps, cfg, sampler, width, height) и формат галереи на сервере — «уточнить»
   (канон: формат yield и эндпоинт очереди — не определены). Поэтому клиент шлёт ровно эти поля и принимает только images[].url.
   Ателье на K1 :8500 сейчас не отвечает → статус OFFLINE/HOLD, отправка заблокирована, галерея — только из кэша браузера.
   Никаких мок-изображений: показываем только URL, которые вернул сервер; без валидного URL — честное «ошибка», не картинка.
   Очередь живёт в памяти модуля (переживает переход между разделами); в localStorage — только метаданные и ссылки.
   Модерация включена всегда: режима «без цензуры» в интерфейсе нет (канон, раздел P-в). */
import { esc, uid } from '../lib/db.js';
import { call, poll, STATUS } from '../api.js';
import { url as cfgUrl } from '../config.js';

const EP_STATUS = '/v7/graphics/status';
const EP_SUBMIT = '/v7/graphics/submit';
const STATUS_EVERY = 15000;
const SUBMIT_TIMEOUT = 240000;             // генерация долгая; общий таймаут api.call = 7 с не подходит
const MAX_BYTES = 10 * 1024 * 1024;
const TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_PROMPT = 1000, MAX_NEG = 500, MAX_Q = 50, MAX_G = 200;
const LS_Q = 'nox.photo.queue', LS_G = 'nox.photo.gallery';
const MODES = {
  generate: { label: 'Генерация', hint: 'картинка с нуля по тексту' },
  edit: { label: 'Правка фото', hint: 'нужно исходное фото' },
};
const STATE_LABEL = { queued: 'в очереди', sending: 'отправлено, ждём Ателье', done: 'готово', hold: 'HOLD', offline: 'OFFLINE', fail: 'ошибка' };
const TERMINAL = ['done', 'hold', 'offline', 'fail'];

/* ---- хранение ---- */
const load = (k) => { try { const v = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(v) ? v : []; } catch { return []; } };
const store = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* квота: остаётся в памяти до перезагрузки */ } };
/** принимаем только https или относительный путь от корня API; data:/blob:/javascript: отбрасываем */
const safeUrl = (u) => (typeof u === 'string' && (/^https:\/\//.test(u) || /^\/(?!\/)/.test(u)) ? u.slice(0, 2000) : '');
const fmtTime = (t) => new Date(t).toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' });
const readAsDataUrl = (f) => new Promise((ok, no) => { const fr = new FileReader(); fr.onload = () => ok(fr.result); fr.onerror = () => no(fr.error); fr.readAsDataURL(f); });

// состояние модуля: живёт между переходами по разделам; DOM существует только пока открыта страница
let jobs = load(LS_Q), gallery = load(LS_G);
const sources = new Map();        // jobId → dataURL исходного фото (только в памяти, в хранилище не пишется)
let busy = false, root = null, lastStatus = null, cssOn = false;
jobs.forEach((j) => { if (j.state === 'queued' || j.state === 'sending') { j.state = 'fail'; j.reason = 'страница перезагружена до ответа Ателье — отправьте заново'; } });

const persist = () => { jobs = jobs.slice(0, MAX_Q); store(LS_Q, jobs); };

/* ---- очередь: один запрос за раз (один GPU) ---- */
function enqueue(p, src) {
  const id = uid();
  jobs.unshift({ id, mode: p.mode, prompt: p.prompt, negative: p.negative, seed: p.seed, variants: p.variants, params: p.params || {}, mask: p.mask || null, hasSource: !!src, state: 'queued', reason: '', created: Date.now() });
  if (src) sources.set(id, src);
  persist(); render(); pump();
}

async function pump() {
  if (busy) return;
  const job = [...jobs].reverse().find((j) => j.state === 'queued');   // FIFO: самая старая ожидающая
  if (!job) return;
  busy = true; job.state = 'sending'; persist(); render();
  const body = { mode: job.mode, prompt: job.prompt, variants: job.variants };
  if (job.negative) body.negative = job.negative;
  Object.assign(body, job.params || {});   /* steps/cfg/sampler/width/height — только заполненные */
  if (job.seed !== null) body.seed = job.seed;
  if (sources.has(job.id)) body.source_image = sources.get(job.id);
  if (job.mode === 'edit' && job.mask) body.mask = job.mask;   /* PNG-маска из «Слоёв» (белое = область генерации) */
  const r = await call(EP_SUBMIT, { method: 'POST', body, timeout: SUBMIT_TIMEOUT });
  busy = false;
  settle(job, r);
  persist(); render(); pump();
}

/** раскладываем ответ по классификации api.js; галерея пополняется только реальными URL */
function settle(job, r) {
  const c = r.cls;
  if (c.status === STATUS.LIVE) {
    const raw = r.data && Array.isArray(r.data.images) ? r.data.images : [];
    const imgs = raw.map((x) => ({ url: safeUrl(x && x.url), seed: Number.isInteger(x && x.seed) ? x.seed : job.seed, model: x && typeof x.model === 'string' ? x.model.slice(0, 80) : '' })).filter((x) => x.url);
    if (!imgs.length) { job.state = 'fail'; job.reason = 'Ателье ответило без изображений'; return; }
    gallery = [...imgs.map((x) => ({ id: uid(), jobId: job.id, mode: job.mode, prompt: job.prompt, negative: job.negative, seed: x.seed, model: x.model, url: x.url, created: Date.now() })), ...gallery].slice(0, MAX_G);
    store(LS_G, gallery);
    job.state = 'done'; job.reason = 'вариантов: ' + imgs.length;
    sources.delete(job.id);
    return;
  }
  job.state = c.status === STATUS.HOLD ? 'hold' : c.status === STATUS.OFFLINE ? 'offline' : 'fail';
  job.reason = c.reason || 'нет ответа от Ателье';
}

const canRetry = (j) => ['hold', 'offline', 'fail'].includes(j.state) && (!j.hasSource || sources.has(j.id));

function retry(id) {
  const j = jobs.find((x) => x.id === id);
  if (!j || busy) return;
  if (j.hasSource && !sources.has(id)) { j.reason = 'исходное фото не сохранено — загрузите его заново и отправьте'; render(); return; }
  j.state = 'queued'; j.reason = ''; persist(); render(); pump();
}

/* ---- статус Ателье ---- */
function onStatus(r) {
  lastStatus = r;
  if (!root) return;
  const c = r.cls, ok = c.status === STATUS.LIVE;
  const st = root.querySelector('#ph-st');
  if (st && typeof st.apply === 'function') st.apply(r);
  const gpu = r.data && typeof r.data.gpu === 'string' ? r.data.gpu.slice(0, 60) : 'н/д';
  root.querySelector('#ph-gpu').textContent = 'GPU: ' + gpu;
  root.querySelector('#ph-go').disabled = !ok;
  const lf = root.querySelector('#ph-lora');
  if (lf) { const L = ok && r.data && Array.isArray(r.data.loras) ? r.data.loras.filter((x) => typeof x === 'string' && x.length <= 80).slice(0, 30) : [];
    lf.querySelectorAll('label').forEach((x) => x.remove());
    const h = lf.querySelector('#ph-lora-h'); h.hidden = !!L.length;
    for (const n of L) { const lb = document.createElement('label'), i = document.createElement('input'); i.type = 'checkbox'; i.name = 'lora'; i.value = n; lb.append(i, ' ' + n); lf.append(lb); } }
  root.querySelector('#ph-gate').textContent = ok ? '' : 'Отправка недоступна: ' + (c.reason || 'Ателье не отвечает') + '.';
  root.querySelector('#ph-gal-note').hidden = ok || !gallery.length;
  root.querySelector('#ph-gal-note').textContent = 'Ателье недоступно: показана сохранённая галерея, новая генерация не запущена.';
}

/* ---- отрисовка очереди и галереи (форма не перерисовывается — не теряем ввод) ---- */
function render() {
  if (!root) return;
  const qEl = root.querySelector('#ph-q');
  root.querySelector('#ph-qn').textContent = jobs.length ? '(' + jobs.length + ')' : '';
  qEl.innerHTML = jobs.length ? jobs.map((j) => `
    <li class="ph-q ph-q--${esc(j.state)}">
      <div class="ph-q-body">
        <p><b>${esc(MODES[j.mode] ? MODES[j.mode].label : j.mode)}</b> <span class="ph-b">${esc(STATE_LABEL[j.state] || j.state)}</span> <span class="ph-dim">${esc(fmtTime(j.created))}</span></p>
        <p class="ph-cap">${esc(j.prompt)}</p>
        ${j.reason ? `<p class="ph-msg">${esc(j.reason)}</p>` : ''}
      </div>
      <div class="ph-acts">
        ${canRetry(j) ? `<button type="button" data-act="retry" data-id="${esc(j.id)}">Повторить</button>` : ''}
        ${TERMINAL.includes(j.state) ? `<button type="button" data-act="rm-job" data-id="${esc(j.id)}">Убрать</button>` : ''}
      </div>
    </li>`).join('')
    : '<li class="ph-empty nx-studio-empty">Очередь пуста. Отправленные генерации появятся здесь.</li>';

  const gEl = root.querySelector('#ph-g');
  gEl.innerHTML = gallery.length ? gallery.map((g) => `
    <figure class="ph-card">
      <img data-ph="img" src="${esc(cfgUrl(g.url))}" alt="${esc('Результат Ателье: ' + g.prompt.slice(0, 160))}" loading="lazy" decoding="async">
      <p class="ph-imgerr" hidden>Изображение не загрузилось: ссылка Ателье недоступна.</p>
      <figcaption class="ph-cap">${esc(MODES[g.mode] ? MODES[g.mode].label : g.mode)}${g.seed !== null && g.seed !== undefined ? ' · seed ' + esc(g.seed) : ''} · ${esc(fmtTime(g.created))}<br>${esc(g.prompt)}</figcaption>
      <div class="ph-acts">
        <a href="${esc(cfgUrl(g.url))}" target="_blank" rel="noopener noreferrer">Открыть полностью</a>
        <button type="button" data-act="again" data-id="${esc(g.id)}">Повторить с правкой</button>
        <button type="button" data-act="rm-img" data-id="${esc(g.id)}">Убрать из галереи</button>
      </div>
    </figure>`).join('')
    : '<p class="nx-studio-empty ph-empty">Галерея пуста. Результаты появятся здесь после первой успешной генерации.</p>';
}

function showErr(text) { if (root) root.querySelector('#ph-err').textContent = text; }

/* ---- разметка ---- */
const modeTiles = Object.entries(MODES).map(([v, m], i) => `
  <label class="ph-tile"><input type="radio" name="mode" value="${v}"${i === 0 ? ' checked' : ''}>
    <b>${esc(m.label)}</b><small>${esc(m.hint)}</small></label>`).join('');

const MARKUP = `
<div class="page ph nx-studio">
  <div class="page-h">
    <h1>Фото</h1>
    <nox-state id="ph-st" status="NA" reason="проверяем Ателье…" source="GET ${EP_STATUS}" compact></nox-state>
    <span class="ph-dim mono" id="ph-gpu">GPU: н/д</span>
  </div>
  <p class="ph-note">Модерация включена всегда. Генерация уступает GPU фоновому рою — статус GPU показан выше.</p>
  <p id="ph-gate" class="ph-gate" role="status">Проверяем связь с Ателье…</p>
  <div class="ph-grid">
    <section class="panel ph-form" aria-labelledby="ph-h-new">
      <h2 id="ph-h-new">Новая генерация</h2>
      <form id="ph-f" novalidate>
        <fieldset class="ph-fs">
          <legend>Режим</legend>
          <div class="ph-tiles" id="ph-modes">${modeTiles}</div>
        </fieldset>
        <div class="ph-field">
          <label for="ph-prompt">Что получить</label>
          <textarea id="ph-prompt" class="ph-in" name="prompt" rows="4" maxlength="${MAX_PROMPT}" aria-describedby="ph-prompt-h"></textarea>
          <p id="ph-prompt-h" class="ph-dim">До ${MAX_PROMPT} символов.</p>
        </div>
        <div class="ph-field">
          <label for="ph-neg">Чего не должно быть (необязательно)</label>
          <textarea id="ph-neg" class="ph-in" name="negative" rows="2" maxlength="${MAX_NEG}"></textarea>
        </div>
        <div class="ph-row">
          <div class="ph-field">
            <label for="ph-seed">Seed (необязательно)</label>
            <input id="ph-seed" class="ph-in" name="seed" inputmode="numeric" autocomplete="off" aria-describedby="ph-seed-h">
            <p id="ph-seed-h" class="ph-dim">Целое от 0 до 2147483647.</p>
          </div>
          <div class="ph-field">
            <label for="ph-var">Вариантов</label>
            <select id="ph-var" class="ph-in" name="variants">
              <option value="2" selected>2</option>
              <option value="3">3</option>
            </select>
          </div>
        </div>
        <div class="ph-row" id="ph-params">
          <div class="ph-field"><label for="ph-steps">Шагов (1–150)</label><input id="ph-steps" class="ph-in" name="steps" type="number" min="1" max="150" step="1" inputmode="numeric"></div>
          <div class="ph-field"><label for="ph-cfg">CFG (1–30)</label><input id="ph-cfg" class="ph-in" name="cfg" type="number" min="1" max="30" step="0.5" inputmode="decimal"></div>
          <div class="ph-field"><label for="ph-smp">Сэмплер</label><input id="ph-smp" class="ph-in" name="sampler" maxlength="40" autocomplete="off" placeholder="напр. euler"></div>
          <div class="ph-field"><label for="ph-w">Ширина (256–2048)</label><input id="ph-w" class="ph-in" name="width" type="number" min="256" max="2048" step="64" inputmode="numeric"></div>
          <div class="ph-field"><label for="ph-h">Высота (256–2048)</label><input id="ph-h" class="ph-in" name="height" type="number" min="256" max="2048" step="64" inputmode="numeric"></div>
        </div>
        <fieldset class="ph-fs" id="ph-lora"><legend>LoRA</legend><p class="ph-dim" id="ph-lora-h">Список из статуса Ателье: нет данных.</p></fieldset>
        <p class="ph-dim">Параметры необязательны: пустое поле не отправляется (решает сервер). LoRA и ControlNet — в разделе «Граф-нод».</p>
        <fieldset class="ph-fs" id="ph-src-fs">
          <legend>Исходное фото (для «Правки фото»)</legend>
          <input id="ph-file" class="ph-in" name="file" type="file" accept="image/jpeg,image/png,image/webp" aria-describedby="ph-file-h">
          <p id="ph-file-h" class="ph-dim">JPEG, PNG или WebP, до 10 МБ. Файл остаётся на этом устройстве до отправки.</p>
          <figure id="ph-prev" class="ph-prev" hidden>
            <img id="ph-prev-img" alt="Исходное фото для правки">
            <figcaption class="ph-cap"><span id="ph-prev-name"></span></figcaption>
            <button type="button" data-act="clear-file">Убрать фото</button>
          </figure>
        </fieldset>
        <p id="ph-err" class="ph-err" role="alert"></p>
        <button type="submit" id="ph-go" class="ph-go" disabled>Поставить в очередь</button>
      </form>
    </section>
    <div class="ph-side">
      <section class="panel" aria-labelledby="ph-h-q">
        <h2 id="ph-h-q">Очередь <span id="ph-qn" class="ph-dim"></span></h2>
        <ol id="ph-q" class="ph-q-list" aria-live="polite" aria-relevant="additions removals text"></ol>
        <button type="button" data-act="clear-done">Убрать завершённые</button>
      </section>
      <section class="panel" aria-labelledby="ph-h-g">
        <h2 id="ph-h-g">Галерея</h2>
        <p id="ph-gal-note" class="ph-note" hidden></p>
        <div id="ph-g" class="ph-gallery"></div>
      </section>
    </div>
  </div>
</div>`;

function ensureCss() {
  if (cssOn) return; cssOn = true;
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = './src/studio-photo.css'; document.head.append(l);
}

/* ---- монтирование ---- */
export async function mount(el) {
  ensureCss();
  root = el; el.innerHTML = MARKUP;
  const ac = new AbortController(), sig = { signal: ac.signal };
  const form = root.querySelector('#ph-f'), file = root.querySelector('#ph-file');
  let previewUrl = '';

  const clearPreview = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl); previewUrl = '';
    root.querySelector('#ph-prev').hidden = true; root.querySelector('#ph-prev-img').removeAttribute('src');
    file.value = '';
  };

  file.addEventListener('change', () => {
    const f = file.files && file.files[0];
    if (!f) { clearPreview(); return; }
    if (!TYPES.includes(f.type)) { showErr('Фото: допустимы JPEG, PNG или WebP.'); clearPreview(); return; }
    if (f.size > MAX_BYTES) { showErr('Фото больше 10 МБ.'); clearPreview(); return; }
    showErr('');
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(f);
    root.querySelector('#ph-prev-img').src = previewUrl;
    root.querySelector('#ph-prev-name').textContent = f.name.slice(0, 120);
    root.querySelector('#ph-prev').hidden = false;
  }, sig);

  // режим «Генерация» не требует фото: поле отключено, чтобы не путать пользователя
  root.querySelector('#ph-modes').addEventListener('change', () => {
    const mode = form.elements.mode.value;
    root.querySelector('#ph-src-fs').disabled = mode !== 'edit';
    showErr('');
  }, sig);
  root.querySelector('#ph-src-fs').disabled = true;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = root.querySelector('#ph-go');
    const mode = form.elements.mode.value;
    const prompt = form.elements.prompt.value.trim();
    const negative = form.elements.negative.value.trim();
    const seedRaw = form.elements.seed.value.trim();
    const variants = Number(form.elements.variants.value) === 3 ? 3 : 2;
    const errs = [];
    if (!prompt) errs.push('Опишите, что нужно получить.');
    if (prompt.length > MAX_PROMPT) errs.push('Запрос длиннее ' + MAX_PROMPT + ' символов.');
    if (negative.length > MAX_NEG) errs.push('Негативный запрос длиннее ' + MAX_NEG + ' символов.');
    let seed = null;
    if (seedRaw) {
      const n = Number(seedRaw);
      if (!Number.isInteger(n) || n < 0 || n > 2147483647) errs.push('Seed — целое число от 0 до 2147483647.');
      else seed = n;
    }
    const params = {};
    const num = (name, lo, hi, int, label) => { const raw = form.elements[name].value.trim(); if (!raw) return; const n = Number(raw); if (!Number.isFinite(n) || n < lo || n > hi || (int && !Number.isInteger(n))) errs.push(label + ': число от ' + lo + ' до ' + hi + (int ? ' (целое)' : '') + '.'); else params[name] = n; };
    num('steps', 1, 150, true, 'Шагов'); num('cfg', 1, 30, false, 'CFG'); num('width', 256, 2048, true, 'Ширина'); num('height', 256, 2048, true, 'Высота');
    const smp = form.elements.sampler.value.trim(); if (smp) { if (!/^[\w .+-]{1,40}$/.test(smp)) errs.push('Сэмплер: латиница, цифры, пробел, . + - _'); else params.sampler = smp; }
    const f = file.files && file.files[0];
    if (mode === 'edit' && !f) errs.push('Для «Правки фото» загрузите исходное фото.');
    if (errs.length) { showErr(errs.join(' ')); return; }
    if (!lastStatus || lastStatus.cls.status !== STATUS.LIVE) { showErr('Ателье сейчас недоступно — отправка заблокирована.'); return; }
    showErr('');
    let src = null;
    if (mode === 'edit') {
      btn.disabled = true;
      try { src = await readAsDataUrl(f); }
      catch { showErr('Не удалось прочитать фото. Выберите файл снова.'); btn.disabled = false; return; }
      btn.disabled = false;
    }
    let mask = null; try { mask = mode === 'edit' ? sessionStorage.getItem('nox.photo.mask') : null; } catch { /* нет хранилища */ }
    if (mask && !/^data:image\/png;base64,/.test(mask)) mask = null;
    const lora = [...root.querySelectorAll('input[name=lora]:checked')].map((x) => x.value).slice(0, 4); if (lora.length) params.lora = lora;
    enqueue({ mode, prompt, negative, seed, variants, params, mask }, src);
    form.elements.prompt.value = ''; form.elements.seed.value = '';
    clearPreview();
  }, sig);

  root.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-act]');
    if (!b) return;
    const id = b.dataset.id, act = b.dataset.act;
    if (act === 'retry') retry(id);
    else if (act === 'rm-job') { jobs = jobs.filter((j) => j.id !== id); sources.delete(id); persist(); render(); }
    else if (act === 'clear-done') { jobs = jobs.filter((j) => !TERMINAL.includes(j.state)); persist(); render(); }
    else if (act === 'rm-img') { gallery = gallery.filter((g) => g.id !== id); store(LS_G, gallery); render(); }
    else if (act === 'clear-file') { clearPreview(); }
    else if (act === 'again') {
      const g = gallery.find((x) => x.id === id); if (!g) return;
      form.elements.mode.value = 'edit';
      root.querySelector('#ph-src-fs').disabled = false;
      form.elements.prompt.value = g.prompt;
      form.elements.negative.value = g.negative || '';
      form.elements.seed.value = g.seed !== null && g.seed !== undefined ? String(g.seed) : '';
      showErr('Загрузите исходное фото, чтобы продолжить правку.');
      form.elements.file.focus();
    }
  }, sig);

  // битая ссылка на изображение: error не всплывает, ловим в фазе capture
  root.addEventListener('error', (e) => {
    const img = e.target;
    if (img && img.matches && img.matches('img[data-ph="img"]')) {
      img.hidden = true; const m = img.nextElementSibling; if (m) m.hidden = false;
    }
  }, { capture: true, signal: ac.signal });

  const stop = poll(EP_STATUS, onStatus, STATUS_EVERY);
  render();
  return () => {
    stop(); ac.abort();
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    root = null;
  };
}
