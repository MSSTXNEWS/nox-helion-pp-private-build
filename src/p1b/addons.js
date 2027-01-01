/* NOX · D-B P1: добавки к чужим страницам БЕЗ правки их файлов — подключаются по событию nox:route-ready (boot.js).
   persona (W8-43) · docs (W8-60) · install (W8-67, ссылка «Правда о сборке») · downloads (W8-66) · advisors (W8-69) · atlas (W8-70) · security (W8-74) · settings (резервная копия). */
import { call } from '../api.js';
import { pdb1, esc, fmtT, undo10, dl, toChat, sha } from './db.js';
import { LSj } from '../mem/store.js';
const wait = (sel, ms = 6000) => new Promise((ok) => { const t0 = Date.now(), f = () => { const n = document.querySelector(sel); if (n) return ok(n); if (Date.now() - t0 > ms) return ok(null); setTimeout(f, 150); }; f(); });
const box = (id, html) => { const d = document.createElement('section'); d.id = id; d.className = 'card mb-3 p1b-add'; d.innerHTML = html; return d; };
const put = (host, node) => { host.querySelector('#' + node.id)?.remove(); host.prepend(node); };
const bytes = (n) => (n > 1048576 ? (n / 1048576).toFixed(1) + ' МБ' : Math.max(1, Math.round(n / 1024)) + ' КБ');

export const A = {
  async persona() {
    const h = await wait('.ph-grid'); if (!h || document.getElementById('p1bPh')) return;
    const names = [...h.querySelectorAll('.ph-card')].map((c) => c.dataset.n), act = localStorage.getItem('nox.persona.active') || '';
    const d = box('p1bPh', `<div class="card-body"><h2 class="card-title">Сравнить профили · как подключить паспорта</h2><div class="d-flex gap-2 flex-wrap align-items-end mb-2"><div><label class="form-label" for="pA">Профиль 1</label><select class="form-select" id="pA">${names.map((n) => `<option>${esc(n)}</option>`).join('')}</select></div><div><label class="form-label" for="pB">Профиль 2</label><select class="form-select" id="pB">${names.map((n, i) => `<option ${i === 1 ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select></div></div>
      <div id="pCmp" aria-live="polite"></div>
      <details class="mt-3"><summary><b>Как подключить паспорта (пошагово, без выдумок)</b></summary><ol class="small mt-2"><li>Паспорта и лица лежат на Диске в <code>PERSONAS_LOCKED</code> и в сборку не включены — доступ к папке даёт только владелец (⛔OWNER).</li><li>Программист определяет эндпоинт паспортов и формат полей (контракт пока не согласован — поля ниже остаются «н/д»).</li><li>Конфликт идентичности по Элине Вейл (<code>IDENTITY_CONFLICT_HOLD</code>) снимает владелец; до этого выбор профиля заблокирован.</li><li>После подключения страница читает поля с сервера; выбор «локально» здесь НЕ равен серверному применению профиля.</li></ol></details>
      <p class="small text-secondary mt-2 mb-0">Предпросмотр голоса (WaveSurfer) появится только при наличии реального аудио паспорта: <nox-state status="HOLD" reason="нет голосового образца в сборке" compact></nox-state> Активный профиль в этом браузере: <b>${esc(act || 'не выбран')}</b>.</p></div>`);
    const draw = () => { const a = d.querySelector('#pA').value, b = d.querySelector('#pB').value, hold = (n) => n === 'Элина Вейл' ? 'IDENTITY_CONFLICT_HOLD' : 'н/д';
      d.querySelector('#pCmp').innerHTML = `<table class="table table-sm"><caption class="visually-hidden">Сравнение двух профилей</caption><thead><tr><th scope="col">Поле</th><th scope="col">${esc(a)}</th><th scope="col">${esc(b)}</th></tr></thead><tbody>${['Роль', 'Черты', 'Голос', 'Стиль', 'Паспорт'].map((f) => `<tr><th scope="row">${f}</th><td>н/д — паспорт не подключён</td><td>н/д — паспорт не подключён</td></tr>`).join('')}<tr><th scope="row">Статус</th><td>${hold(a)}</td><td>${hold(b)}</td></tr></tbody></table>`; };
    d.addEventListener('change', draw); draw(); h.parentElement.prepend(d);
  },
  async docs() {
    const body = await wait('#dcBody'); if (!body || document.getElementById('p1bAsk')) return;
    const bar = document.createElement('div'); bar.id = 'p1bAsk'; bar.className = 'sfb-bar p1b-add'; bar.innerHTML = '<button class="sfb-btn pri" id="p1bAskB" type="button">Спросить по документу → в чат</button><span class="mono dim" id="p1bAskM" role="status" aria-live="polite">Выделите фрагмент в тексте или перейдите на нужную страницу. Файл не уходит — в черновик чата попадёт только цитата.</span>';
    body.prepend(bar);
    bar.querySelector('#p1bAskB').addEventListener('click', () => {
      const sel = String(getSelection()).trim(), m = document.querySelector('#dcRc')?.textContent.match(/[0-9a-f]{64}/), p = +document.querySelector('#dcGo')?.value || 1, nm = document.querySelector('#dcM')?.textContent || 'документ';
      if (!sel) { bar.querySelector('#p1bAskM').textContent = 'Сначала выделите фрагмент текста в документе.'; return; }
      if (!m) { bar.querySelector('#p1bAskM').textContent = 'Нет sha-квитанции документа — откройте вкладку «Квитанция» и повторите.'; return; }
      toChat(`Вопрос по документу (${nm.slice(0, 80)}, стр. ${p}, nox://doc/${m[0].slice(0, 16)}#p=${p}):\n\n> ${sel.slice(0, 1500).replace(/\n/g, '\n> ')}\n\nМой вопрос: `);
    });
  },
  async install() {
    const h = await wait('.page-body .container-xl'); if (!h || document.getElementById('p1bInst')) return;
    const idx = await fetch('./index.html').then((r) => r.arrayBuffer()).catch(() => null), hash = idx ? await sha(idx) : null;
    let swv = 'н/д', swt = await fetch('./sw.js').then((r) => r.text()).catch(() => ''); const m = swt.match(/__NOX_SW_VERSION="([^"]+)"/); if (m) swv = m[1];
    const reg = await navigator.serviceWorker?.getRegistration?.().catch(() => null), errs = window.__noxErrs || [];
    const d = box('p1bInst', `<div class="card-body"><h2 class="card-title">Сборка в этом браузере</h2><dl class="row mb-2"><dt class="col-sm-4">sha-256 index.html</dt><dd class="col-sm-8 text-break"><code>${hash || 'н/д'}</code></dd><dt class="col-sm-4">Версия service worker</dt><dd class="col-sm-8"><code>${esc(swv)}</code> · ${reg?.active ? 'активен' : 'не зарегистрирован'}</dd><dt class="col-sm-4">JS-ошибки с загрузки</dt><dd class="col-sm-8">${errs.length}</dd><dt class="col-sm-4">Производительность железа</dt><dd class="col-sm-8">NOT_MEASURED — замера на целевом железе нет</dd></dl>
      <div class="btn-list"><a class="btn btn-primary" href="#/release">Правда о сборке</a><button class="btn" id="p1bPwa" type="button" ${window.__noxInstall ? '' : 'disabled'}>Установить NOX как приложение</button><button class="btn" id="p1bRep" type="button">Сообщить об ошибке (локальный отчёт)</button></div><p class="small text-secondary mt-2 mb-0" id="p1bIM" role="status">${window.__noxInstall ? '' : 'Установка недоступна: браузер не предложил её (нужен HTTPS/localhost и PWA-критерии) либо приложение уже установлено.'} Отчёт сохраняется файлом и не отправляется по сети.</p></div>`);
    h.prepend(d); (async () => { /* P5: готовность к установке PWA — только реальные проверки браузера */
      const man = document.querySelector('link[rel=manifest]'), mj = man ? await fetch(man.href).then((r) => r.json()).catch(() => null) : null, ck = await caches?.keys?.().catch(() => []) || [];
      const items = [['Безопасный контекст (HTTPS / localhost)', window.isSecureContext], ['Манифест подключён' + (mj ? ` · иконок: ${(mj.icons || []).length}` : ''), !!mj && (mj.icons || []).length > 0], ['Service worker активен', !!reg?.active], ['Офлайн-кэш создан' + (ck.length ? ` · кэшей: ${ck.length}` : ''), ck.length > 0], ['Браузер предложил установку', !!window.__noxInstall], ['Уже запущено как приложение', matchMedia('(display-mode: standalone)').matches]], ok = items.filter((x) => x[1]).length;
      const c = box('p1bReady', `<div class="card-body"><h2 class="card-title">Готовность к установке · ${ok} из ${items.length}</h2><wa-progress-bar value="${Math.round(ok / items.length * 100)}" label="Готовность к установке: ${ok} из ${items.length}"></wa-progress-bar><ul class="p5-check">${items.map(([t, v]) => `<li data-ok="${v}"><span aria-hidden="true">${v ? '✓' : '○'}</span><span>${esc(t)}<span class="visually-hidden"> — ${v ? 'да' : 'нет'}</span></span></li>`).join('')}</ul><p class="small text-secondary mb-0">Проверки выполняются в этом браузере; ничего не имитируется. Версия и откат сборки — на странице «Правда о сборке».</p></div>`); d.after(c); })();
    document.addEventListener('nox:installable', () => d.querySelector('#p1bPwa').removeAttribute('disabled'), { once: true });
    d.querySelector('#p1bPwa').addEventListener('click', async () => { const e = window.__noxInstall; if (!e) return; e.prompt(); const r = await e.userChoice; d.querySelector('#p1bIM').textContent = 'Выбор: ' + r.outcome; });
    d.querySelector('#p1bRep').addEventListener('click', () => dl('nox-report.json', JSON.stringify({ ts: new Date().toISOString(), ua: navigator.userAgent, hash, sw: swv, hashRoute: location.hash, errors: errs.slice(0, 30) }, null, 1)));
  },
  async downloads() {
    const h = await wait('.page-body .container-xl'); if (!h || document.getElementById('p1bDl')) return;
    const d = box('p1bDl', '<div class="card-body"></div>'); h.prepend(d);
    const draw = async () => { const L = (await pdb1.files.orderBy('ts').reverse().toArray()), q = await navigator.storage?.estimate?.().catch(() => null);
      const ext = (n) => (String(n).match(/\.([a-z0-9]{1,5})$/i)?.[1] || 'др').toLowerCase(), exts = [...new Set(L.map((f) => ext(f.name)))].sort(), tot = L.reduce((a, f) => a + (f.size || 0), 0), pct = q?.quota ? Math.max(0.5, (q.usage / q.quota) * 100) : 0;
      d.querySelector('.card-body').innerHTML = `<h2 class="card-title">Журнал файлов (этот браузер)</h2><p class="small text-secondary">Всё, что вы экспортировали из студий и разделов. Повторное скачивание — из копии в браузере. Серверные загрузки моделей (aria2) — HOLD.${q ? ` Занято хранилища: ${bytes(q.usage)} из ${bytes(q.quota)}.` : ''}</p>
        <div class="p5-stats" role="group" aria-label="Сводка журнала"><div class="p5-st"><b>${L.length}</b><span>файлов в журнале</span></div><div class="p5-st"><b>${bytes(tot)}</b><span>занято копиями</span></div><div class="p5-st"><wa-progress-bar value="${pct.toFixed(1)}" label="Хранилище браузера занято на ${pct.toFixed(1)}%"></wa-progress-bar><span>${q ? `хранилище: ${bytes(q.usage)} из ${bytes(q.quota)}` : 'квота недоступна'}</span></div></div>
        ${exts.length > 1 ? `<div class="p5-chips" role="group" aria-label="Фильтр по типу файла"><button type="button" class="p5-chip" data-x="" aria-pressed="true">Все</button>${exts.map((x) => `<button type="button" class="p5-chip" data-x="${esc(x)}" aria-pressed="false">.${esc(x)}</button>`).join('')}</div>` : ''}
        ${L.length ? `<div class="table-responsive"><table class="table table-sm"><thead><tr><th scope="col">Файл</th><th scope="col">Размер</th><th scope="col">Когда</th><th scope="col">sha-256</th><th scope="col"><span class="visually-hidden">Действия</span></th></tr></thead><tbody>${L.map((f) => `<tr data-ext="${esc(ext(f.name))}"><td>${esc(f.name)}</td><td>${bytes(f.size)}</td><td>${fmtT(f.ts)}</td><td><code title="${f.sha}">${f.sha ? f.sha.slice(0, 12) + '…' : 'н/д'}</code></td><td class="text-nowrap">${f.blob ? `<button class="btn btn-sm" data-re="${f.id}">Скачать снова</button> ` : '<span class="small text-secondary">копии нет (>25 МБ)</span> '}<button class="btn btn-sm btn-ghost-danger" data-rm="${f.id}">Удалить</button></td></tr>`).join('')}</tbody></table></div>` : `<div class="p5-empty"><b>Файлов пока нет</b><p>Экспортируйте что-нибудь из студии — запись с sha-256 появится здесь, а повторное скачивание пойдёт из копии в браузере.</p><div class="btn-list justify-content-center"><a class="btn btn-primary" href="#/studios">К студиям</a><a class="btn" href="#/editor">Редактор</a><a class="btn" href="#/notes">Заметки</a></div></div>`}`; };
    d.addEventListener('click', (e) => { const c = e.target.closest('.p5-chip'); if (!c) return; d.querySelectorAll('.p5-chip').forEach((b) => b.setAttribute('aria-pressed', String(b === c))); d.querySelectorAll('tbody tr').forEach((r) => { r.hidden = !!c.dataset.x && r.dataset.ext !== c.dataset.x; }); });
    d.addEventListener('click', async (e) => { const re = e.target.closest('[data-re]'), rm = e.target.closest('[data-rm]');
      if (re) { const f = await pdb1.files.get(re.dataset.re), a = document.createElement('a'); a.href = URL.createObjectURL(f.blob); a.download = f.name; a.dataset.noxSkip = '1'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); }
      if (rm) { const f = await pdb1.files.get(rm.dataset.rm); await pdb1.files.delete(f.id); draw(); undo10('Запись удалена', async () => { await pdb1.files.put(f); draw(); }); } });
    document.addEventListener('nox:file-logged', draw); draw();
  },
  async advisors() {
    const h = await wait('.cb, .page'); if (!h || document.getElementById('p1bAdv')) return;
    const r = await call('/council/registry', { timeout: 4000 }), live = r.cls.status === 'LIVE', d = r.data?.data ?? r.data, arr = live ? (Array.isArray(d) ? d : d?.roles || d?.items || d?.advisors || null) : null;
    const rows = Array.isArray(arr) ? arr.map((x) => ({ role: x.role || x.name || x.id, st: x.status || x.state || null })).filter((x) => x.role) : null;
    const node = box('p1bAdv', `<div class="card-body"><h2 class="card-title">Живой пул · реестр ролей <nox-state status="${r.cls.status}" reason="${esc(live ? (rows?.length ? 'реестр получен' : 'формат ответа не распознан') : r.cls.reason || 'нет /council/registry')}" source="/council/registry" compact></nox-state></h2>
      ${rows?.length ? `<table class="table table-sm mb-0"><thead><tr><th scope="col">Роль</th><th scope="col">Статус (hot / warming / down)</th></tr></thead><tbody>${rows.map((x) => `<tr><td>${esc(x.role)}</td><td>${esc(x.st ?? 'н/д')}</td></tr>`).join('')}</tbody></table>` : '<p class="small text-secondary mb-0">Реестр недоступен — строк нет. Названия моделей не показываются (⛔OWNER). Ниже — статический справочник, он НЕ отражает живое состояние.</p>'}</div>`);
    const tgt = document.querySelector('.cb') || h; tgt.prepend(node);
  },
  async atlas() {
    const h = await wait('.page'); if (!h || document.getElementById('p1bCov')) return;
    const d = await fetch('./data/web_canon_progress.json').then((r) => r.json()).catch(() => null);
    const c = {}; if (d) Object.values(d).forEach((x) => { c[x.status] = (c[x.status] || 0) + 1; }); const total = Object.values(c).reduce((a, b) => a + b, 0), order = ['DONE', 'PART', 'OPEN', 'HOLD'], RU = { DONE: 'готово', PART: 'частично', OPEN: 'не начато', HOLD: 'отложено' };
    const node = box('p1bCov', `<details class="card-body"><summary class="card-title" style="cursor:pointer">Покрытие ТЗ</summary>${d ? `<figure class="mb-0"><div class="progress mb-2" style="height:14px" role="img" aria-label="${order.map((k) => `${RU[k]} ${c[k] || 0}`).join(', ')}">${order.map((k, i) => `<div class="progress-bar" style="width:${(c[k] || 0) / total * 100}%;background:${['#2fb344', '#f59f00', '#d63939', '#667382'][i]}" title="${k}"></div>`).join('')}</div>
      <figcaption class="small">Из <code>data/web_canon_progress.json</code> (${total} позиций): ${order.map((k) => `<b>${RU[k]}</b> ${c[k] || 0}`).join(' · ')}${Object.keys(c).filter((k) => !order.includes(k)).map((k) => ` · ${esc(k)} ${c[k]}`).join('')}. Числа прочитаны из файла, не вручную.</figcaption>
      <details class="mt-2"><summary class="small">Таблица данных</summary><table class="table table-sm"><thead><tr><th scope="col">Статус</th><th scope="col">Позиций</th></tr></thead><tbody>${Object.entries(c).map(([k, v]) => `<tr><td>${esc(RU[k] || k)}</td><td>${v}</td></tr>`).join('')}</tbody></table></details></figure>` : '<p class="text-secondary mb-0">н/д — файл прогресса не загрузился.</p>'}</details>`);
    h.prepend(node);
  },
  async security() {
    const h = await wait('.page-body .container-xl'); if (!h || document.getElementById('p1bCon')) return;
    const CON = [['Почта', 'E — рассылка', 'ключи/OAuth владельца'], ['Календарь', 'D — запись во внешний сервис', 'ключи/OAuth владельца'], ['Файлы (облако)', 'D — запись/удаление', 'ключи/OAuth владельца'], ['Браузер-агент', 'F — действия от имени пользователя', 'NOX Companion + владелец'], ['Платежи', 'A — деньги', 'только Создатель']];
    const j = LSj('nox.journal', []).filter((x) => /соглас|consent/i.test(`${x.cat || ''} ${x.title || ''}`)).slice(-5).reverse();
    const node = box('p1bCon', `<div class="card-body"><h2 class="card-title">Реестр коннекторов <nox-state status="HOLD" reason="коннекторы серверные; нет ни одной квитанции подключения" compact></nox-state></h2><div class="table-responsive"><table class="table table-sm"><caption class="visually-hidden">Коннекторы, класс действий, статус</caption><thead><tr><th scope="col">Коннектор</th><th scope="col">Класс действий</th><th scope="col">Статус</th><th scope="col">Кто может включить</th><th scope="col"><span class="visually-hidden">Действие</span></th></tr></thead><tbody>${CON.map(([n, k, w]) => `<tr><td>${n}</td><td>${k}</td><td><span class="badge bg-warning-lt">HOLD · не подключён</span></td><td>${w}</td><td><button class="btn btn-sm" disabled title="нет серверного коннектора и квитанции">Подключить</button></td></tr>`).join('')}</tbody></table></div>
      <p class="small text-secondary mb-1">«Подключено» не показывается без квитанции сервера. Кнопки заблокированы с причиной.</p><p class="small mb-0"><b>Последние решения по согласию (этот браузер):</b> ${j.length ? j.map((x) => esc(x.title || x.cat)).join(' · ') : 'записей нет'}</p></div>`);
    h.prepend(node);
  },
  async settings() {
    const s = await wait('#wbExp'); if (!s || document.getElementById('p1bBk')) return;
    const nav = document.createElement('p'); nav.id = 'p1bBk'; nav.className = 'p1b-add small'; nav.innerHTML = '<a href="#wbExp" id="p1bBkA">Резервная копия и сброс — к разделу</a> · <a href="#/downloads">Журнал файлов</a>';
    const h1 = document.querySelector('.page h1, .page .page-title'); (h1?.closest('.page-header, .page-h') || document.querySelector('.page'))?.append(nav);
    nav.querySelector('#p1bBkA').addEventListener('click', (e) => { e.preventDefault(); const sec = s.closest('.tz-setb > section'); if (sec) { const i = [...sec.parentElement.querySelectorAll(':scope > section')].indexOf(sec); document.querySelector(`#tzSet [data-i="${i}"]`)?.click(); } s.scrollIntoView({ block: 'center' }); s.focus?.(); });
  }
};
