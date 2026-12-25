/* NOX · D1-f1: реальные локальные функции для функциональных разделов. Подключается по nox:route-ready (одна строка в shell.js), страницы-хозяева НЕ правятся.
   Только этот браузер: ничего не уходит в сеть. Серверное (aria2, откат релиза, поиск) остаётся честным HOLD. Готовое: uPlot 1.6 (MIT), Dexie (Apache-2.0), nox-consent. */
import { call, liveStore } from '../api.js';
import { pdb1, rid, sha, esc, fmtT, undo10, dl, LSj, LSw } from '../p1b/db.js';
import { mdb } from '../mem/store.js';
import { db } from '../lib/db.js';
import { NoxConsent } from '../components/nox-consent.js';

const wait = (sel, ms = 6000) => new Promise((ok) => { const t0 = Date.now(), f = () => { const n = document.querySelector(sel); if (n) return ok(n); if (Date.now() - t0 > ms) return ok(null); setTimeout(f, 120); }; f(); });
const bytes = (n) => (n > 1048576 ? (n / 1048576).toFixed(1) + ' МБ' : Math.max(1, Math.round(n / 1024)) + ' КБ');
const bar = (b) => `<div class="btn-list">${b}</div>`;
const mk = (id, title, sub, body) => { const s = document.createElement('section'); s.id = id; s.className = 'card mb-3 mt-3 d1f'; s.innerHTML = `<div class="card-header"><div><h3 class="card-title">${esc(title)}</h3><div class="card-subtitle">${esc(sub)}</div></div></div><div class="card-body">${body}</div>`; return s; };
const put = (route, node) => { const pg = document.querySelector('#view .page') || document.querySelector('#view'); if (!pg || location.hash.replace('#/', '').split('?')[0] !== route) return null; pg.querySelector('#' + node.id)?.remove(); const t = pg.querySelector('.page-body .container-xl') || pg; t.append(node); return node; };
const copy = async (t) => { try { await navigator.clipboard.writeText(t); return true; } catch { return false; } };
const html = (n, h) => { n.querySelector('.card-body').innerHTML = h; };
const cssOnce = (h) => { if (!document.querySelector(`link[href="${h}"]`)) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = h; document.head.append(l); } };

/* ---- единая локальная диагностика (Диспетчер / Статус / CPU-GPU) ---- */
async function checks() {
  const L = [], add = (k, ok, v, why) => L.push({ k, ok, v, why: why || '' });
  const reg = await navigator.serviceWorker?.getRegistration?.().catch(() => null);
  add('Service Worker', !!reg?.active, reg?.active ? (navigator.serviceWorker.controller ? 'активен, управляет страницей' : 'активен (страница не под контролем до перезагрузки)') : 'нет', navigator.serviceWorker ? '' : 'API недоступен');
  add('IndexedDB', !!window.indexedDB, window.indexedDB ? 'есть' : 'нет');
  const ck = await caches?.keys?.().catch(() => null); add('Cache Storage', !!ck, ck ? `кэшей: ${ck.length}` : 'нет');
  const st = await navigator.storage?.estimate?.().catch(() => null); add('Хранилище', !!st, st ? `${bytes(st.usage)} из ${bytes(st.quota)}` : 'н/д');
  const pe = await navigator.storage?.persisted?.().catch(() => null); add('Постоянное хранилище', pe === true, pe == null ? 'н/д' : pe ? 'да' : 'нет — браузер может очистить', 'кнопка «Закрепить» в Загрузках');
  let gl = ''; try { const c = document.createElement('canvas'), g = c.getContext('webgl2') || c.getContext('webgl'); const e = g?.getExtension('WEBGL_debug_renderer_info'); gl = g ? (e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'WebGL') : ''; } catch { /* нет */ }
  add('WebGL', !!gl, gl || 'нет');
  add('Web Crypto (sha-256)', !!crypto?.subtle, crypto?.subtle ? 'есть' : 'нет (нужен https/localhost)');
  add('Сеть', navigator.onLine, navigator.onLine ? 'online' : 'offline');
  add('Канал /live', liveStore.state.status === 'LIVE', liveStore.state.status || 'н/д', liveStore.state.reason || 'сервер S1 не отвечает — честно н/д');
  const h = await call('/v7/health', { timeout: 3000 }); add('/v7/health', h.cls.status === 'LIVE', h.cls.status + (h.ms ? ` · ${h.ms} мс` : ''), h.cls.reason);
  add('Уведомления', typeof Notification !== 'undefined' && Notification.permission === 'granted', typeof Notification === 'undefined' ? 'нет API' : Notification.permission);
  return L;
}
const chkTable = (L) => `<div class="table-responsive"><table class="table table-sm"><thead><tr><th scope="col">Проверка</th><th scope="col">Результат</th><th scope="col">Заметка</th></tr></thead><tbody>${L.map((x) => `<tr><td>${esc(x.k)}</td><td><span class="badge bg-${x.ok ? 'success' : 'secondary'}-lt">${x.ok ? 'OK' : 'н/д'}</span> ${esc(x.v)}</td><td class="text-secondary small">${esc(x.why)}</td></tr>`).join('')}</tbody></table></div>`;

const R = {
  /* ---------- Загрузки ---------- */
  async downloads() {
    await wait('.page-body .container-xl'); const pg = document.querySelector('#view .page');
    [...pg.querySelectorAll('.card')].filter((c) => /^Загрузки/.test(c.querySelector('.card-title')?.textContent.trim() || '') && c.querySelector('nox-state[status=HOLD]')).forEach((c) => { const col = c.closest('.col-md-6,.col-xl-4,.col'); (col || c).remove(); });
    const n = mk('d1Dl', 'Принять файл и снять sha-256', 'локально: файл читается в браузере, копия ≤ 25 МБ остаётся в журнале выше', `<div class="mb-2"><input class="form-control" type="file" id="d1F" multiple aria-label="Файлы для sha-256"></div>
      <div class="input-group mb-2"><span class="input-group-text">ожидаемый sha-256</span><input class="form-control mono" id="d1Exp" placeholder="вставьте для сверки (64 hex)" aria-label="Ожидаемый sha-256"></div><div id="d1Res" role="status" aria-live="polite" class="small mb-2"></div>
      ${bar('<button class="btn" id="d1Exj" type="button">Экспорт журнала (JSON)</button><button class="btn" id="d1Per" type="button">Закрепить хранилище</button><button class="btn" id="d1Fl" type="button">Фильтр журнала</button>')}
      <p class="small text-secondary mt-2 mb-0">Серверные загрузки моделей (aria2, ресурсное зеркало) — HOLD: на S1 нет загрузчика; кнопка не имитируется.</p>`);
    if (!put('downloads', n)) return; const $ = (s) => n.querySelector(s), res = (h) => ($('#d1Res').innerHTML = h);
    $('#d1F').addEventListener('change', async (e) => { const out = []; const want = $('#d1Exp').value.trim().toLowerCase();
      for (const f of e.target.files) { const buf = await f.arrayBuffer(), h = await sha(buf), small = f.size <= 25 * 1048576; await pdb1.files.put({ id: rid(), name: f.name, size: f.size, sha: h, ts: Date.now(), blob: small ? new Blob([buf], { type: f.type }) : null, type: f.type });
        out.push(`<div><b>${esc(f.name)}</b> · ${bytes(f.size)} · <code>${h}</code>${want ? (want === h ? ' <span class="badge bg-success-lt">совпало</span>' : ' <span class="badge bg-danger-lt">НЕ совпало</span>') : ''}${small ? '' : ' <span class="text-secondary">(>25 МБ: копия не хранится)</span>'}</div>`); }
      res(out.join('')); document.dispatchEvent(new CustomEvent('nox:file-logged')); e.target.value = ''; });
    $('#d1Exj').addEventListener('click', async () => { const L = await pdb1.files.orderBy('ts').reverse().toArray(); dl('nox-files-journal.json', JSON.stringify(L.map(({ blob, ...r }) => r), null, 1)); });
    $('#d1Per').addEventListener('click', async () => { const ok = await navigator.storage?.persist?.().catch(() => false); res(ok ? 'Постоянное хранилище: <b>включено</b>.' : 'Браузер отказал (решает браузер, обычно нужна установка как приложения).'); });
    $('#d1Fl').addEventListener('click', () => { const q = prompt('Показать только строки журнала, содержащие:', '') ?? ''; pg.querySelectorAll('#p1bDl tbody tr').forEach((r) => { r.hidden = !!q && !r.textContent.toLowerCase().includes(q.toLowerCase()); }); res(q ? `Фильтр: «${esc(q)}»` : 'Фильтр снят'); });
  },
  /* ---------- Установка ---------- */
  async install() {
    await wait('.page-body .container-xl'); const pg = document.querySelector('#view .page');
    [...pg.querySelectorAll('.card')].filter((c) => /Установка \/ версия \/ откат/.test(c.querySelector('.card-title')?.textContent || '')).forEach((c) => (c.closest('.col-md-6,.col-xl-4,.col') || c).remove());
    const n = mk('d1In', 'Приложение, обновление и кэш', 'сервис-воркер, манифест и кэши этого браузера — реальные данные', '<p class="text-secondary">загрузка…</p>'); if (!put('install', n)) return;
    const draw = async (msg = '') => { const reg = await navigator.serviceWorker?.getRegistration?.().catch(() => null), ks = (await caches?.keys?.().catch(() => [])) || [], man = await fetch('./manifest.webmanifest').then((r) => r.json()).catch(() => null);
      const sizes = await Promise.all(ks.map(async (k) => [k, (await (await caches.open(k)).keys()).length])), sa = matchMedia('(display-mode: standalone)').matches;
      html(n, `<div class="row g-3"><div class="col-md-6"><dl class="row mb-0 small"><dt class="col-5">Режим</dt><dd class="col-7">${sa ? 'приложение (standalone)' : 'вкладка браузера'}</dd><dt class="col-5">SW</dt><dd class="col-7">${reg?.active ? 'активен' : 'нет'}${reg?.waiting ? ' · <b>ждёт обновление</b>' : ''}${reg?.installing ? ' · ставится' : ''}</dd><dt class="col-5">Scope</dt><dd class="col-7 mono">${esc(reg?.scope || '—')}</dd><dt class="col-5">Манифест</dt><dd class="col-7">${man ? `${esc(man.name || man.short_name)} · иконок ${man.icons?.length || 0} · ярлыков ${man.shortcuts?.length || 0}` : 'н/д'}</dd><dt class="col-5">Офлайн</dt><dd class="col-7">${ks.length ? 'оболочка в кэше' : 'кэша нет'}</dd></dl></div>
        <div class="col-md-6"><div class="table-responsive"><table class="table table-sm mb-0"><thead><tr><th scope="col">Кэш</th><th scope="col">Записей</th></tr></thead><tbody>${sizes.map(([k, c]) => `<tr><td class="mono">${esc(k)}</td><td>${c}</td></tr>`).join('') || '<tr><td colspan="2" class="text-secondary">кэшей нет</td></tr>'}</tbody></table></div></div></div>
        <div class="btn-list mt-3"><button class="btn" id="d1Up" type="button">Проверить обновление</button><button class="btn" id="d1Ap" type="button" ${reg?.waiting ? '' : 'disabled'}>Применить обновление</button><button class="btn btn-outline-danger" id="d1Cl" type="button" ${ks.length ? '' : 'disabled'}>Очистить кэши</button><button class="btn" id="d1Cp" type="button">Скопировать диагностику</button><button class="btn" id="d1Rb" type="button" disabled title="HOLD: нет сервера выкатки ⛔OWNER">Откат версии (HOLD)</button></div>
        <p id="d1Im" class="small mt-2 mb-0" role="status" aria-live="polite">${esc(msg)}</p><p class="small text-secondary mb-0">Откат релиза — HOLD ⛔OWNER: пойдёт через nox-consent на сервере выкатки, которого нет на S1; здесь он не имитируется.</p>`);
      const $ = (s) => n.querySelector(s), say = (t) => ($('#d1Im').textContent = t);
      $('#d1Up').onclick = async () => { say('проверяю…'); try { await reg?.update(); } catch (e) { return say('Не удалось проверить: ' + e.message); } draw(reg?.waiting || reg?.installing ? 'Найдена новая версия.' : 'Установлена актуальная версия.'); };
      $('#d1Ap').onclick = () => { reg?.waiting?.postMessage({ type: 'SKIP_WAITING' }); setTimeout(() => location.reload(), 400); };
      $('#d1Cl').onclick = () => NoxConsent.ask({ category: 'delete', title: 'Очистить кэши приложения', preview: `Будут удалены кэши: ${ks.join(', ')}. Данные (заметки, схемы) не затрагиваются; оболочка скачается заново.`, execute: async () => { await Promise.all(ks.map((k) => caches.delete(k))); return { cleared: ks.length }; } }).then(() => draw('Кэши очищены.')).catch(() => {});
      $('#d1Cp').onclick = async () => say((await copy(JSON.stringify({ ts: new Date().toISOString(), ua: navigator.userAgent, hash: location.hash, sw: !!reg?.active, caches: Object.fromEntries(sizes), standalone: sa }, null, 1))) ? 'Диагностика в буфере.' : 'Буфер недоступен.'); };
    draw();
  },
  /* ---------- Обучение ---------- */
  async training() {
    await wait('.page-body .container-xl');
    const n = mk('d1Tr', 'Лента событий и нагрузка (локально)', 'из nox.journal этого браузера; обучение модели на паузе — честно, серверного цикла нет', '<p class="text-secondary">загрузка…</p>'); if (!put('training', n)) return;
    const J = LSj('nox.journal', []), days = {}; J.forEach((x) => { const d = new Date(x.ts).toISOString().slice(0, 10); days[d] = (days[d] || 0) + 1; });
    const cats = [...new Set(J.map((x) => x.cat || 'other'))], dk = Object.keys(days).sort();
    let due = null; try { const m = await import('../nx13/kit.js'); due = (await m.all?.('card'))?.filter((c) => new Date(c.fsrs.due) <= new Date()).length ?? null; } catch { /* нет хранилища карточек */ }
    html(n, `<div class="row g-3"><div class="col-md-4"><div class="h1 mb-0">${J.length}</div><div class="text-secondary small">событий в журнале · ${dk.length} дн.</div><div class="mt-2"><a class="btn btn-primary btn-sm" href="#/cards">Тренажёр карточек${due != null ? ` · к повтору: ${due}` : ''}</a></div></div>
      <div class="col-md-8"><div id="d1Ch" style="height:110px" role="img" aria-label="События по дням"></div></div></div>
      <div class="d-flex gap-2 my-3 flex-wrap"><select class="form-select form-select-sm" style="max-width:220px" id="d1Cat" aria-label="Категория"><option value="">все категории</option>${cats.map((c) => `<option>${esc(c)}</option>`).join('')}</select>${bar('<button class="btn btn-sm" id="d1Cs" type="button">Экспорт CSV</button>')}</div>
      <div id="d1Ls"></div>`);
    const list = () => { const c = n.querySelector('#d1Cat').value, rows = J.filter((x) => !c || (x.cat || 'other') === c).slice(-30).reverse(); n.querySelector('#d1Ls').innerHTML = rows.length ? `<div class="table-responsive"><table class="table table-sm"><thead><tr><th scope="col">Когда</th><th scope="col">Категория</th><th scope="col">Событие</th><th scope="col">Итог</th></tr></thead><tbody>${rows.map((x) => `<tr><td>${fmtT(x.ts)}</td><td>${esc(x.cat || '')}</td><td>${esc(x.title || '')}</td><td>${x.ok === false ? '<span class="badge bg-danger-lt">отказ</span>' : '<span class="badge bg-success-lt">ок</span>'}</td></tr>`).join('')}</tbody></table></div>` : '<p class="text-secondary mb-0">Событий нет: ночных итогов и действий с согласием пока не было — лента не выдумывается.</p>'; };
    list(); n.querySelector('#d1Cat').onchange = list;
    n.querySelector('#d1Cs').onclick = () => dl('nox-training-events.csv', 'ts;cat;title;ok\n' + J.map((x) => [new Date(x.ts).toISOString(), x.cat, String(x.title || '').replace(/;/g, ','), x.ok].join(';')).join('\n'), 'text/csv');
    if (dk.length >= 2) { const U = (await import('../../vendor/uplot/uPlot.esm.js')).default; cssOnce('./vendor/uplot/uPlot.min.css'); const host = n.querySelector('#d1Ch'); new U({ width: host.clientWidth || 420, height: 110, legend: { show: false }, cursor: { show: false }, axes: [{ stroke: '#9c8f80', grid: { show: false } }, { stroke: '#9c8f80', size: 30 }], series: [{}, { stroke: '#ff9e4d', fill: 'rgba(198,131,60,.25)', width: 2 }] }, [dk.map((d) => Date.parse(d) / 1000), dk.map((d) => days[d])], host); }
    else n.querySelector('#d1Ch').innerHTML = '<p class="text-secondary small">график нужен ≥2 дня событий — не рисуется без данных</p>';
  },
  /* ---------- Исследование: источники [S#] ---------- */
  async research() {
    await wait('.page-body .container-xl'); const K = 'nox.research.src', P = 'nox.research.plan';
    const n = mk('d1Rs', 'Источники [S#] и отчёт', 'ваши источники: номер, ссылка, цитата. Ничего не ищется и не выдумывается', ''); if (!put('research', n)) return;
    const draw = () => { const S = LSj(K, []); html(n, `<div class="row g-2 mb-2"><div class="col-md-4"><input class="form-control" id="sT" placeholder="название источника" aria-label="Название"></div><div class="col-md-4"><input class="form-control" id="sU" placeholder="https://… или файл" aria-label="Ссылка"></div><div class="col-md-3"><input class="form-control" id="sQ" placeholder="цитата / факт" aria-label="Цитата"></div><div class="col-md-1"><button class="btn w-100" id="sA" type="button">+</button></div></div>
      ${S.length ? `<div class="table-responsive"><table class="table table-sm"><thead><tr><th scope="col">№</th><th scope="col">Источник</th><th scope="col">Цитата</th><th scope="col"></th></tr></thead><tbody>${S.map((s, i) => `<tr><td><b>[S${i + 1}]</b></td><td>${/^https?:/.test(s.u) ? `<a href="${esc(s.u)}" target="_blank" rel="noopener">${esc(s.t)}</a>` : esc(s.t)}</td><td class="small">${esc(s.q)}</td><td class="text-nowrap"><button class="btn btn-sm" data-ins="${i + 1}" type="button" title="Вставить маркер в поле проверки опоры">[S${i + 1}] в текст</button> <button class="btn btn-sm btn-ghost-danger" data-rm="${i}" type="button" aria-label="Убрать источник">×</button></td></tr>`).join('')}</tbody></table></div>` : '<p class="text-secondary small">Источников нет — добавьте первый выше.</p>'}
      ${bar('<button class="btn" id="sMd" type="button">Экспорт отчёта (Markdown)</button><button class="btn" id="sCp" type="button">Копировать список</button>')}`); };
    const md = () => { const p = LSj(P, { goal: '', qs: [] }), S = LSj(K, []); return `# Исследование\n\n**Цель:** ${p.goal || '—'}\n\n## Вопросы\n${p.qs.map((q, i) => `${i + 1}. [${q.done ? 'x' : ' '}] ${q.t}`).join('\n') || '—'}\n\n## Источники\n${S.map((s, i) => `- [S${i + 1}] ${s.t}${s.u ? ' — ' + s.u : ''}${s.q ? `\n  > ${s.q}` : ''}`).join('\n') || '—'}\n`; };
    n.addEventListener('click', (e) => { const S = LSj(K, []), t = (s) => e.target.closest(s);
      if (t('#sA')) { const v = (id) => n.querySelector(id).value.trim(); if (!v('#sT')) return n.querySelector('#sT').focus(); S.push({ t: v('#sT'), u: v('#sU'), q: v('#sQ') }); LSw(K, S); draw(); }
      else if (t('[data-rm]')) { const i = +t('[data-rm]').dataset.rm, x = S.splice(i, 1)[0]; LSw(K, S); draw(); undo10('Источник убран (номера сдвинулись)', () => { const m = LSj(K, []); m.splice(i, 0, x); LSw(K, m); draw(); }); }
      else if (t('[data-ins]')) { const ta = document.querySelector('#rT'); if (ta) { ta.value += ` [S${t('[data-ins]').dataset.ins}]`; ta.focus(); } }
      else if (t('#sMd')) dl('nox-research.md', md(), 'text/markdown'); else if (t('#sCp')) copy(md()); });
    draw();
  },
  /* ---------- Помощник: закрепить советника ---------- */
  async advisors() {
    await wait('.cb .tiles, .cb .panel'); const cb = document.querySelector('#view .cb'); if (!cb) return;
    const r = await call('./data/advisors_free.json'), list = r.data?.providers || []; const K = 'nox.advisor.pin', LG = 'nox.advisor.log';
    const n = mk('d1Ad', 'Закрепить советника в ходе', 'выбор сохраняется в этом браузере (nox.advisor.pin); чат читает его при подключённом сервере советников', ''); n.className += ' mt-3'; cb.append(n);
    const waves = [...new Set(list.map((p) => p.prio))].sort((a, b) => a - b);
    const draw = () => { const pin = LSj(K, ''), log = LSj(LG, []).slice(-6).reverse(); html(n, `<div class="d-flex gap-2 flex-wrap mb-3"><select class="form-select" style="max-width:260px" id="aP" aria-label="Советник">${'<option value="">— авто (по волнам) —</option>' + list.map((p) => `<option value="${esc(p.name)}" ${p.name === pin ? 'selected' : ''}>${esc(p.name)} · ${esc(p.role)}</option>`).join('')}</select><button class="btn btn-primary" id="aS" type="button">Закрепить</button><button class="btn" id="aC" type="button" ${pin ? '' : 'disabled'}>Снять</button></div>
      <p class="mb-2">Сейчас: <b>${esc(pin || 'авто')}</b></p>
      <div class="row g-2 mb-3">${waves.map((w) => `<div class="col-md-4"><div class="border rounded p-2 small"><b>Волна ${w}</b><br>${list.filter((p) => p.prio === w).map((p) => `${esc(p.name)} <span class="text-secondary">${p.rpm} rpm</span>`).join('<br>')}</div></div>`).join('')}</div>
      <p class="small text-secondary mb-1">Журнал закреплений</p>${log.length ? `<ul class="small mb-0">${log.map((x) => `<li>${fmtT(x.ts)} · ${esc(x.to || 'авто')}</li>`).join('')}</ul>` : '<p class="small text-secondary mb-0">пока пусто</p>'}`); };
    n.addEventListener('click', (e) => { const set = (v) => { LSw(K, v); const l = LSj(LG, []); l.push({ ts: Date.now(), to: v }); LSw(LG, l.slice(-50)); draw(); };
      if (e.target.closest('#aS')) set(n.querySelector('#aP').value); else if (e.target.closest('#aC')) set(''); });
    if (list.length) draw(); else html(n, `<p class="text-secondary mb-0">Каталог советников недоступен (${esc(r.cls.reason || 'нет файла')}) — закреплять нечего.</p>`);
  },
  /* ---------- Диспетчер / Статус: локальная диагностика ---------- */
  async dispatcher() { return R._diag('dispatcher', 'd1Dp', 'Службы этого устройства', 'реальные проверки браузера; серверные службы — выше, по /v7/*'); },
  async status() { return R._diag('status', 'd1St', 'Сводка здоровья клиента', 'итог локальных проверок + диагностика для отчёта'); },
  async _diag(route, id, title, sub) {
    await wait('.kit-t .row, .page-body'); const n = mk(id, title, sub, '<p class="text-secondary">проверяю…</p>'); if (!put(route, n)) return;
    const run = async () => { const L = await checks(), ok = L.filter((x) => x.ok).length; html(n, `<p class="mb-2"><b>${ok}</b> из ${L.length} проверок OK. «н/д» — не ошибка скрипта: сервера нет или API недоступно.</p>${chkTable(L)}${bar('<button class="btn" id="dR" type="button">Перепроверить</button><button class="btn" id="dC" type="button">Скопировать диагностику</button><button class="btn" id="dJ" type="button">Скачать JSON</button>')}<p id="dM" class="small mt-2 mb-0" role="status" aria-live="polite"></p>`);
      const rep = () => JSON.stringify({ ts: new Date().toISOString(), hash: location.hash, checks: L }, null, 1); n.querySelector('#dR').onclick = run; n.querySelector('#dJ').onclick = () => dl('nox-diagnostics.json', rep());
      n.querySelector('#dC').onclick = async () => (n.querySelector('#dM').textContent = (await copy(rep())) ? 'Скопировано.' : 'Буфер недоступен.'); }; run();
  },
  /* ---------- CPU / GPU / VRAM: живая телеметрия клиента ---------- */
  async hw() {
    await wait('.kit-t .row, .page-body'); const n = mk('d1Hw', 'Телеметрия этого устройства (живая)', 'FPS кадров страницы и куча JS — измеряются здесь; CPU/GPU/VRAM сервера — «н/д» без эндпоинта', '<div id="hC" style="height:140px"></div><div id="hK" class="small mt-2"></div>' + bar('<button class="btn" id="hP" type="button">Пауза</button><button class="btn" id="hX" type="button">Сбросить</button><button class="btn" id="hE" type="button">Экспорт CSV</button>')); if (!put('hw', n)) return;
    const U = (await import('../../vendor/uplot/uPlot.esm.js')).default; cssOnce('./vendor/uplot/uPlot.min.css');
    const T = [], F = [], M = []; let paused = false, last = performance.now(), fr = 0, lt = 0, raf = 0, iv = 0, ch = null;
    try { new PerformanceObserver((l) => { lt += l.getEntries().length; }).observe({ entryTypes: ['longtask'] }); } catch { /* нет longtask */ }
    const host = n.querySelector('#hC'), mem = () => (performance.memory ? performance.memory.usedJSHeapSize / 1048576 : null);
    const opts = () => ({ width: host.clientWidth || 360, height: 140, legend: { show: true }, cursor: { show: false }, scales: { m: { auto: true } }, axes: [{ stroke: '#9c8f80', grid: { show: false } }, { stroke: '#9c8f80', size: 36 }, { scale: 'm', side: 1, stroke: '#9c8f80', size: 40, grid: { show: false } }], series: [{}, { label: 'FPS', stroke: '#ff9e4d', width: 2 }, ...(mem() != null ? [{ label: 'куча МБ', scale: 'm', stroke: '#6ec1a0', width: 1.5 }] : [])] });
    const tick = () => { fr++; raf = requestAnimationFrame(tick); }; raf = requestAnimationFrame(tick);
    const draw = () => { const d = [T, F, ...(mem() != null ? [M] : [])]; if (!ch) { ch = new U(opts(), d, host); } else ch.setData(d); };
    iv = setInterval(async () => { if (paused || !document.contains(n)) { if (!document.contains(n)) { clearInterval(iv); cancelAnimationFrame(raf); } return; } const now = performance.now(), fps = Math.round(fr * 1000 / (now - last)); fr = 0; last = now; T.push(Date.now() / 1000); F.push(fps); M.push(mem()); if (T.length > 90) { T.shift(); F.shift(); M.shift(); }
      const bat = await navigator.getBattery?.().catch(() => null), cn = navigator.connection; if (T.length >= 2) draw();
      n.querySelector('#hK').innerHTML = `ядра: <b>${navigator.hardwareConcurrency ?? 'н/д'}</b> · память ≈ <b>${navigator.deviceMemory ?? 'н/д'}</b> ГБ · FPS: <b>${fps}</b> · long tasks: <b>${lt}</b> · куча: <b>${mem() != null ? mem().toFixed(0) + ' МБ' : 'н/д (браузер не отдаёт)'}</b> · батарея: <b>${bat ? Math.round(bat.level * 100) + '%' + (bat.charging ? ' (заряд)' : '') : 'н/д'}</b> · сеть: <b>${cn ? `${cn.effectiveType || '?'} · ${cn.downlink ?? '?'} Мбит/с` : 'н/д'}</b>`; }, 1000);
    n.querySelector('#hP').onclick = (e) => { paused = !paused; e.target.textContent = paused ? 'Продолжить' : 'Пауза'; };
    n.querySelector('#hX').onclick = () => { T.length = F.length = M.length = 0; lt = 0; ch?.destroy(); ch = null; host.innerHTML = ''; };
    n.querySelector('#hE').onclick = () => dl('nox-hw-client.csv', 'ts;fps;heap_mb\n' + T.map((t, i) => [t, F[i], M[i] ?? ''].join(';')).join('\n'), 'text/csv');
  },
  /* ---------- Граф доказательств: проверка целостности и импорт ---------- */
  async evidence() {
    await wait('#evLoc, .page-body'); const pg = document.querySelector('#view .page') || document.querySelector('#view'); if (!pg.querySelector('#evLoc')) return;
    const n = mk('d1Ev', 'Целостность и импорт графа', 'локальный граф (IndexedDB): висячие связи, утверждения без источника, противоречия', ''); if (!put('evidence', n)) return;
    const draw = async (msg = '') => { const D = (await db.evidence.get('main')) || { nodes: [], edges: [] }, ids = new Set(D.nodes.map((x) => x.id)), dang = D.edges.filter((e) => !ids.has(e.source) || !ids.has(e.target)), sup = new Set(D.edges.filter((e) => e.rel === 'supports').map((e) => e.target)), claims = D.nodes.filter((x) => x.kind === 'claim'), bare = claims.filter((c) => !sup.has(c.id)), con = D.edges.filter((e) => e.rel === 'contradicts');
      html(n, `<div class="row g-2 mb-2"><div class="col-6 col-md-3"><div class="h2 mb-0">${D.nodes.length}</div><div class="small text-secondary">узлов</div></div><div class="col-6 col-md-3"><div class="h2 mb-0">${D.edges.length}</div><div class="small text-secondary">связей</div></div><div class="col-6 col-md-3"><div class="h2 mb-0 ${bare.length ? 'text-danger' : ''}">${bare.length}</div><div class="small text-secondary">утверждений без источника</div></div><div class="col-6 col-md-3"><div class="h2 mb-0 ${con.length ? 'text-warning' : ''}">${con.length}</div><div class="small text-secondary">противоречий</div></div></div>
        ${bare.length ? `<ul class="small">${bare.slice(0, 8).map((c) => `<li>${esc(c.label)}</li>`).join('')}</ul>` : D.nodes.length ? '<p class="small text-success">Все утверждения опираются на источник.</p>' : '<p class="small text-secondary">Граф пуст — проверять нечего.</p>'}
        ${dang.length ? `<p class="small text-danger">Висячих связей: ${dang.length}. <button class="btn btn-sm" id="eFix" type="button">Убрать висячие</button></p>` : ''}
        ${bar('<label class="btn mb-0" for="eIm">Импорт JSON</label><input id="eIm" type="file" accept=".json,application/json" hidden><button class="btn" id="eRe" type="button">Пересчитать</button>')}<p class="small mt-2 mb-0" id="eM" role="status" aria-live="polite">${msg}</p>`);
      n.querySelector('#eRe').onclick = () => draw();
      n.querySelector('#eFix')?.addEventListener('click', async () => { D.edges = D.edges.filter((e) => ids.has(e.source) && ids.has(e.target)); await db.evidence.put({ id: 'main', ...D, updatedAt: Date.now() }); draw('Висячие связи убраны — переоткройте раздел, чтобы обновить холст.'); });
      n.querySelector('#eIm').onchange = async (e) => { try { const j = JSON.parse(await e.target.files[0].text()); if (!Array.isArray(j.nodes) || !j.nodes.every((x) => x && x.id && x.label)) throw new Error('нужен JSON {nodes:[{id,label}], edges:[]}');
        const have = new Set(D.nodes.map((x) => x.id)), add = j.nodes.filter((x) => !have.has(x.id)).map((x) => ({ id: String(x.id), label: String(x.label), kind: x.kind === 'source' ? 'source' : 'claim', level: x.level || 'partial' })), ed = (j.edges || []).filter((x) => x.source && x.target && ['supports', 'contradicts'].includes(x.rel));
        await db.evidence.put({ id: 'main', nodes: [...D.nodes, ...add], edges: [...D.edges, ...ed], updatedAt: Date.now() }); draw(`Добавлено узлов: ${add.length}, связей: ${ed.length}. <a href="#/home" onclick="setTimeout(()=>location.hash='#/evidence',60)">Обновить холст</a>`); } catch (er) { n.querySelector('#eM').textContent = 'Импорт не удался: ' + er.message; } }; };
    draw();
  },
  /* ---------- Память: глубина и свежесть ---------- */
  async memory() {
    await wait('#mBody'); const pg = document.querySelector('#view .page'); if (!pg) return;
    const n = mk('d1Me', 'Глубина памяти (этот браузер)', 'свежесть локальных фактов, объём хранилищ, экспорт/импорт', ''); if (!put('memory', n)) return;
    const draw = async (msg = '') => { const F = await mdb.facts.toArray(), now = Date.now(), b = [['сегодня', 864e5], ['7 дней', 6048e5], ['30 дней', 2592e6]].map(([l, ms]) => [l, F.filter((f) => now - (f.ts || 0) <= ms).length]), old = F.filter((f) => now - (f.ts || 0) > 2592e6).length, pinned = F.filter((f) => f.pinned).length, st = await navigator.storage?.estimate?.().catch(() => null);
      html(n, `<div class="row g-2 mb-2">${[...b, ['старше', old], ['закреплено', pinned]].map(([l, v]) => `<div class="col-4 col-md-2"><div class="h2 mb-0">${v}</div><div class="small text-secondary">${l}</div></div>`).join('')}<div class="col-12 col-md-4"><div class="small text-secondary">хранилище браузера</div>${st ? `<div class="progress mt-1" style="height:8px" role="img" aria-label="занято ${bytes(st.usage)} из ${bytes(st.quota)}"><div class="progress-bar" style="width:${Math.max(1, st.usage / st.quota * 100)}%"></div></div><div class="small">${bytes(st.usage)} из ${bytes(st.quota)}</div>` : '<div class="small">н/д</div>'}</div></div>
        ${bar('<button class="btn" id="mX" type="button">Экспорт фактов (JSON)</button><label class="btn mb-0" for="mI">Импорт JSON</label><input id="mI" type="file" accept=".json,application/json" hidden>')}<p class="small mt-2 mb-0" id="mM" role="status" aria-live="polite">${esc(msg)} Серверная память (слои M0–M7, provenance) — HOLD, пока нет /memory/api.</p>`);
      n.querySelector('#mX').onclick = () => dl('nox-facts-local.json', JSON.stringify(F, null, 1));
      n.querySelector('#mI').onchange = async (e) => { try { const j = JSON.parse(await e.target.files[0].text()); if (!Array.isArray(j)) throw new Error('нужен массив фактов'); const ok = j.filter((x) => x && typeof x.text === 'string' && x.text.trim()).map((x) => ({ id: String(x.id || rid()), text: x.text.slice(0, 2000), source: x.source || 'импорт', ref: x.ref || '', ts: +x.ts || Date.now(), pinned: x.pinned ? 1 : 0, where: 'local' })); await mdb.facts.bulkPut(ok); dispatchEvent(new CustomEvent('nox:mem-changed')); draw(`Импортировано: ${ok.length}.`); } catch (er) { n.querySelector('#mM').textContent = 'Импорт не удался: ' + er.message; } };
      };
    draw(); addEventListener('nox:mem-changed', () => document.contains(n) && draw(), { once: false });
  }
};
document.addEventListener('nox:route-ready', (e) => { const f = Object.hasOwn(R, e.detail) && !e.detail.startsWith('_') ? R[e.detail] : null; if (f) f().catch((er) => console.warn('d1f1', e.detail, er.message)); });
