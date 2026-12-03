/* Read-only project views for the existing NOX chat. Only numeric preferences persist. */
const prefKey = 'nox.wow.council.v1';
const defaults = { models: 5, waves: 7 };
const views = {
  lanes: { label: 'Потоки', command: '/резонанс', component: 'resonance' },
  memory: { label: 'Память', command: '/организм статус', component: 'organism' },
  disk: { label: 'Диск', command: '/диск', component: 'disk' },
  tasks: { label: 'Задачи', command: '/задачи', component: 'ledger' }
};
function within(x, min, max) { return Number.isInteger(x) && x >= min && x <= max; }
function validPrefs(x) {
  return x && within(x.models, 3, 5) && within(x.waves, 1, 20)
    ? { models: x.models, waves: x.waves } : { ...defaults };
}
let prefs;
try { prefs = validPrefs(JSON.parse(localStorage.getItem(prefKey))); }
catch { prefs = { ...defaults }; }
export function councilLimits() { return { ...prefs }; }

const number = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 1 });
function numeric(x) { return typeof x === 'number' && Number.isFinite(x) && x >= 0; }
function field(x) { return numeric(x) ? number.format(x) : 'нет замера'; }
function bytes(n) { return numeric(n) ? number.format(n / 1024 ** 3) + ' ГиБ' : 'нет замера'; }
function element(tag, text) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = String(text);
  return node;
}
function metrics(rows) {
  const dl = element('dl');
  for (const [label, value] of rows) dl.append(element('dt', label), element('dd', value));
  return dl;
}
function safeOrigin() {
  return location.protocol === 'https:' || (location.protocol === 'http:' &&
    (location.hostname === 'localhost' || location.hostname === '[::1]' || /^127(?:\.\d{1,3}){3}$/.test(location.hostname)));
}
function ensure(value) { if (!value) throw new Error('Сервер не вернул измерение в ожидаемом формате.'); }
function sampleTime(unix) {
  if (!numeric(unix)) return null;
  const d = new Date(unix * 1000);
  return Number.isNaN(d.getTime()) ? null : d.toLocaleString('ru-RU');
}
function laneData(obj) {
  ensure(obj && obj.scope === 'current_chat_process' && Array.isArray(obj.lanes) &&
         obj.lanes.length <= 60 && within(obj.turn_capacity, 1, 100000) && sampleTime(obj.sampled_at_unix));
  const ids = new Set();
  const list = element('div'); list.className = 'res-lanes';
  const state = { active: 'В работе', waiting: 'В очереди', idle: 'Ожидает работу' };
  for (const row of obj.lanes) {
    ensure(row && typeof row.name === 'string' && row.name.length <= 160 &&
           typeof row.id === 'string' && row.id.length <= 96 && !ids.has(row.id) &&
           ['active','waiting','done','failed','cancelled'].every(k => Number.isSafeInteger(row[k]) && row[k] >= 0));
    ids.add(row.id);
    const card = element('article');
    card.append(element('h4', row.name), element('p', (state[row.state] || 'Состояние неизвестно') +
      ' · Активно ' + field(row.active) + ' · В очереди ' + field(row.waiting)));
    card.append(element('p', 'Готово ' + field(row.done) + ' · Ошибок ' + field(row.failed) +
      ' · Отменено ' + field(row.cancelled)));
    if (numeric(row.last_ms)) card.append(element('p', 'Последняя операция ' + field(row.last_ms) + ' мс'));
    if (row.wait_reason) card.append(element('p', row.wait_reason === 'turn_limit'
      ? 'Ожидает свободное место для запроса' : 'Причина ожидания: ' + String(row.wait_reason).slice(0,120)));
    list.append(card);
  }
  return [element('p', 'Потоков в этом процессе: ' + ids.size + '. Лимит одновременных запросов: ' + obj.turn_capacity + '.'), list];
}
function hostData(obj) {
  ensure(obj && obj.scope === 'current_host' && obj.memory_bytes && typeof obj.memory_bytes === 'object');
  const ram = obj.memory_bytes;
  return [metrics([['Доступно RAM', bytes(ram.MemAvailable)], ['Всего RAM на хосте', bytes(ram.MemTotal)],
    ['Средняя нагрузка за минуту', field(obj.load_1m)], ['Свободно на диске проекта',bytes(obj.disk_free_bytes)],
    ['Объём диска проекта', bytes(obj.disk_total_bytes)], ['Телеметрия GPU', obj.gpu_telemetry === 'unmeasured'
      ? 'Замер отсутствует' : typeof obj.gpu_telemetry === 'string' ? obj.gpu_telemetry : 'Нет данных']])];
}
function diskData(obj) {
  ensure(obj && obj.scope === 'operator_manifest' && typeof obj.status === 'string');
  if (obj.status === 'manifest_missing') return [element('p','Инвентарь диска не настроен. Сервер не нашёл манифест проекта.')];
  if (obj.status === 'manifest_invalid') return [element('p','Сервер отклонил манифест диска проекта.')];
  ensure(obj.status === 'ok' && obj.disk && Array.isArray(obj.items));
  const policy = {normal:'Обычный', restrained:'Ограниченный', hold:'Приостановка', critical:'Критический'};
  const count = key => Array.isArray(obj[key]) ? String(obj[key].length) : 'нет данных';
  return [metrics([['Свободное место', bytes(obj.disk.free_bytes)], ['Режим диска',policy[obj.disk.pressure] || 'Нет данных'],
    ['Бюджет тёплого кэша', bytes(obj.disk.warm_budget_bytes)], ['Выбрано для тёплого кэша', bytes(obj.disk.warm_selected_bytes)],
    ['Позиций в манифесте', String(obj.items.length)], ['Защищённые',count('protected')], ['Закреплённые',count('keep')],
    ['Удалённые источники',count('remote')], ['Только RAM',count('ram_only')]])];
}

function mount(dialog) {
  const $ = id => document.getElementById(id);
  const data = $('resData'), status = $('resStatus'), key = $('resKey');
  let view = 'lanes', pending = null, timer = 0, returnFocus = null;

  function replaceData(...nodes) { data.textContent = ''; data.append(...nodes); }
  function updatePrefs(write) {
    prefs = validPrefs({ models: Number($('resModels').value), waves: Number($('resWaves').value) });
    $('resModelsOut').textContent = prefs.models;
    $('resWavesOut').textContent = prefs.waves;
    $('resEstimate').textContent = 'Модельных экспертиз за запрос — до ' + prefs.models * prefs.waves + '.';
    if (write) { try { localStorage.setItem(prefKey, JSON.stringify(prefs)); } catch { /* current tab still works */ } }
  }
  function populatePrefs(value) {
    $('resModels').value = value.models;
    $('resWaves').value = value.waves;
    updatePrefs(false);
  }
  populatePrefs(prefs);
  for (const id of ['resModels','resWaves']) $(id).addEventListener('input', () => updatePrefs(true));
  $('resDefault').addEventListener('click', () => { populatePrefs(defaults); updatePrefs(true); });

  function cancel() {
    clearTimeout(timer);
    timer = 0;
    const request = pending;
    pending = null;
    if (request) request.abort();
    data.setAttribute('aria-busy', 'false');
  }
  function schedule() {
    clearTimeout(timer);
    if (view === 'lanes' && dialog.open && $('resWatch').checked && !document.hidden) {
      timer = setTimeout(() => refresh(true), 5000);
    }
  }
  async function refresh(automatic = false) {
    cancel();
    if (!dialog.open || !views[view]) return;
    if (!safeOrigin()) {
      replaceData();
      status.textContent = 'Для подключения откройте NOX через HTTPS или на этом компьютере.';
      return;
    }
    const selected = views[view], ctrl = new AbortController();
    pending = ctrl;
    let timedOut = false;
    const timeout = setTimeout(() => { timedOut = true; ctrl.abort(); }, 10000);
    data.setAttribute('aria-busy', 'true');
    if (!automatic) status.textContent = 'Запрашиваем данные…';
    try {
      const token = key.value.trim();
      if (token && /[^\x21-\x7E]/.test(token)) throw new Error('Проверьте формат токена проекта.');
      const headers = { 'Content-Type':'application/json', Accept:'application/json' };
      if (token) headers.Authorization = 'Bearer ' + token;
      const res = await fetch('/v1/chat/completions', {method:'POST', mode:'same-origin', credentials:'same-origin',
        redirect:'error', cache:'no-store', referrerPolicy:'no-referrer', signal:ctrl.signal, headers,
        body:JSON.stringify({model:'nox',stream:false,messages:[{role:'user',content:selected.command}]})});
      if (res.status === 401 || res.status === 403) {
        if (pending !== ctrl) return;
        key.value = '';
        $('resAuth').open = true;
        throw new Error(res.status === 401 ? 'Нужен действующий токен проекта.' : 'Учётной записи не хватает прав для этого раздела.');
      }
      if (!res.ok) throw new Error('Сервис недоступен — HTTP ' + res.status + '.');
      const obj = await res.json();
      if (pending !== ctrl) return;
      const content = obj && obj.choices && obj.choices[0] && obj.choices[0].message && obj.choices[0].message.content;
      ensure(typeof content === 'string' && content.length > 0 && content.length <= 4000000);
      if (obj.nox) ensure(obj.nox.component === selected.component && obj.nox.status === 'done');
      let nodes, stamp;
      if (view === 'tasks') {
        // Plain model prose is indistinguishable from a fabricated task list without the ledger receipt.
        ensure(obj.nox && obj.nox.component === 'ledger');
        nodes = [element('pre',content)];
      } else {
        let parsed;
        try { parsed = JSON.parse(content); } catch { throw new Error('Команда недоступна в этой сборке NOX.'); }
        nodes = (view === 'lanes' ? laneData : view === 'memory' ? hostData : diskData)(parsed);
        stamp = sampleTime(parsed.sampled_at_unix);
      }
      replaceData(...nodes);
      status.textContent = stamp ? 'Измерено ' + stamp : 'Получено ' + new Date().toLocaleTimeString('ru-RU');
      schedule();
    } catch (error) {
      if (pending !== ctrl) return;
      replaceData();
      const fallback = 'Нет связи с NOX. Проверьте подключение и повторите запрос.';
      status.textContent = timedOut ? 'Время ожидания истекло. Повторите запрос.' :
        (error instanceof TypeError || !navigator.onLine ? fallback : error.message);
    } finally {
      clearTimeout(timeout);
      if (pending === ctrl) { pending = null; data.setAttribute('aria-busy', 'false'); }
    }
  }
  function select(name) {
    if (name !== 'council' && !Object.prototype.hasOwnProperty.call(views, name)) return;
    cancel();
    view = name;
    replaceData(); status.textContent = '';
    const settings = name === 'council';
    $('resLive').hidden = settings; $('resCouncil').hidden = !settings;
    $('resWatchLabel').hidden = name !== 'lanes';
    for (const b of $('resTabs').querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.dataset.resView === name));
    if (!settings) { $('resHeading').textContent = views[name].label; refresh(); }
  }
  function open(name, opener) {
    returnFocus = opener;
    dialog.showModal();
    select(name);
    $('resTabs').querySelector('[aria-pressed="true"]').focus();
  }
  $('resOpen').addEventListener('click', () => open('lanes',$('resOpen')));
  $('resSettings').addEventListener('click', async () => {
    const drawer = $('drSettings');
    if (drawer && typeof drawer.hide === 'function') await drawer.hide();
    else if (drawer) drawer.removeAttribute('open');
    open('council',$('btnSettings'));
  });
  function cleanup() {
    cancel(); key.value = ''; $('resAuth').open = false;
    replaceData(); status.textContent = '';
    if (returnFocus && returnFocus.isConnected) returnFocus.focus();
    returnFocus = null;
  }
  function closePanel() {
    dialog.close();
    cleanup();
  }
  $('resClose').addEventListener('click', closePanel);
  dialog.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.preventDefault(); event.stopPropagation(); closePanel();
    }
  });
  dialog.addEventListener('cancel', event => { event.preventDefault(); closePanel(); });
  dialog.addEventListener('close', () => { if (!dialog.open) cleanup(); });
  $('resTabs').addEventListener('click', e => {
    const b = e.target.closest('button[data-res-view]');
    if (b) select(b.dataset.resView);
  });
  $('resRefresh').addEventListener('click', () => refresh());
  $('resWatch').addEventListener('change', schedule);
  $('resAuthForm').addEventListener('submit', e => { e.preventDefault(); refresh(); });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) cancel();
    else if (dialog.open && view === 'lanes' && $('resWatch').checked) refresh();
  });
  window.addEventListener('pagehide', () => {
    cancel(); key.value = ''; replaceData();
    if (dialog.open) dialog.close();
  });
}
const dialog = document.getElementById('resPanel');
if (dialog) mount(dialog);
