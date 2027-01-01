/* ЦВЕТ СЦЕНЫ / НАСТРОЙКИ (частично: B09, G05, G06, G11, G21): плитки 5 миров и 6 цветов с живым превью, качество, reduce-motion.
   Остальные секции S03 (звук, присутствие, экспорт скина, ECO-расписание) — для проверяющего. */
import { WORLDS, COLORS, getWorld, setWorld, getColor, setColor, isReduce, setReduce, getMood, MATS, ATMS, WORLD_MAT, getMat, setMat, getAtm, setAtm, getLayer, setLayer, checkNow, getStyle, getStyleLog, getPresets, savePreset, deletePreset, applyStyle, SCHEMES, getScheme, setScheme, cssRgb } from '../worlds.js';
import { SCHEME_LUT, contrast } from '../ds2/lut.js';
import * as Recipe from '../ds2/recipe.js';
import { liveStore } from '../api.js';
import { iconPh } from '../icons.js';
const SCH_IC = { '': 'moon-stars', day: 'sun', kino: 'film-slate', oled: 'circle-half', bronze: 'sparkles', deep: 'moon-stars', dawn: 'sun', neon: 'bolt' };
import { liveLabel } from '../ds2/bridge.js';
import { LAYERS, check } from '../compat.js';
import { esc } from '../lib/db.js';
const LS = { g: (k, d) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } }, s: (k, v) => { try { v === '' ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* нет хранилища */ } } };
const HUES = { gold: 76, copper: 42, glacier: 82, ion: 32, amethyst: 303, platinum: 80 };
const QUALITY = [['auto', 'АВТО', 'по GPU + адаптивный бюджет FPS'], ['eco', 'ECO', '½ разрешения, 30 к/с, без частиц'], ['on', 'BALANCED', 'DPR ≤ 1.5, частицы'], ['high', 'MAX', 'DPR ≤ 2, bloom (postprocessing)']];
/* регуляторы Tweakpane (готовый vendor/tweakpane, MIT) — тонкий адаптер: выбор в панели нажимает ту же плитку, что и рукой,
   поэтому проверка совместимости и сохранение остаются в одном месте */
async function regulators(el) {
  const home = el.querySelector('#hSch')?.closest('section'); if (!home) return null;
  const { Pane } = await import('../../vendor/tweakpane/tweakpane.js'); if (!home.isConnected) return null;
  const box = document.createElement('div'); box.className = 'set-tp'; home.querySelector('h2').after(box);
  const pane = new Pane({ container: box }), state = {};
  const list = (key, label, sel, attr) => {
    const btns = () => [...el.querySelectorAll(`${sel} [data-${attr}]`)], cur = () => btns().find((b) => b.getAttribute('aria-pressed') === 'true')?.dataset[attr] ?? '';
    state[key] = cur();
    pane.addBinding(state, key, { label, options: btns().map((b) => ({ text: (b.querySelector('b')?.textContent || b.textContent).trim(), value: b.dataset[attr] })) })
      .on('change', (e) => { if (e.value !== cur()) btns().find((b) => b.dataset[attr] === e.value)?.click(); });
    return () => { state[key] = cur(); };
  };
  const flag = (key, label, sel) => {
    const sw = el.querySelector(sel); state[key] = sw.hasAttribute('checked') || !!sw.checked;
    pane.addBinding(state, key, { label }).on('change', (e) => { if (!!sw.checked === e.value) return; sw.checked = e.value; sw.dispatchEvent(new Event('change', { bubbles: true })); });
    return () => { state[key] = !!sw.checked; };
  };
  const syncs = [list('world', 'Мир', '#worlds', 'w'), list('scheme', 'Режим', '#schemes', 'sch'), list('color', 'Цвет', '#colors', 'c'), list('quality', 'Качество', '#quality', 'q'),
    list('mat', 'Материал', '#mats', 'm'), list('atm', 'Атмосфера', '#atms', 'a'), list('layer', 'Слой FX', '#layers', 'l'), flag('reduce', 'Меньше движения', '#reduce'), flag('follow', 'За настроением', '#follow')];
  const onTile = (e) => { if (e.target.closest('.tile, wa-switch') && !box.contains(e.target)) setTimeout(() => { syncs.forEach((f) => f()); pane.refresh(); }, 60); };
  el.addEventListener('click', onTile);
  return () => { el.removeEventListener('click', onTile); pane.dispose(); };
}
export function mount(el, { scene }) {
  if (!document.getElementById('set-css')) { const l = document.createElement('link'); l.id = 'set-css'; l.rel = 'stylesheet'; l.href = new URL('./settings.css', import.meta.url).href; document.head.append(l); }
  const q = LS.g('nox.quality', 'auto');
  el.innerHTML = `<div class="page"><div class="page-h"><h1>Настройки</h1><nox-state id="sSc" label="Сцена"></nox-state><a class="set-user" href="#/me" aria-label="Пользователь"><i aria-hidden="true">${esc((LS.g('nox.user.name', '') || 'Создатель')[0])}</i><span>${esc(LS.g('nox.user.name', '') || 'Создатель')}</span></a></div>
    <div class="ref-orbit"><section class="panel ro-core" aria-labelledby="hW"><h2 class="u-fs18" id="hW">5 миров</h2><p class="dim">Цвета, шрифт, формы, ритм — одни токены для сцены и интерфейса.</p><div class="ro-planet" aria-hidden="true"><i></i></div>
      <div class="tiles" id="worlds" role="group" aria-label="Миры">${WORLDS.map((w) => `<button type="button" class="tile" data-nox-world="${w.id}" data-w="${w.id}" aria-pressed="${w.id === getWorld()}"><span class="sw"></span><b>${w.name}</b><small>${w.note}</small></button>`).join('')}</div></section>
    <section class="panel ro-left" aria-labelledby="hSch"><h2 class="u-fs18" id="hSch">Оформление</h2><p class="dim">Фон, текст и акцент поверх любого мира. <b>По умолчанию — тёмная «Кино»</b>; светлая «Свет» и другие режимы выбираются здесь.</p>
      <div class="tiles" id="schemes" role="group" aria-label="Режим оформления">${SCHEMES.map((x) => `<button type="button" class="tile" data-sch="${x.id}" aria-pressed="${x.id === getScheme()}"><span class="d2-sw" aria-hidden="true">${x.sw.map((c) => `<i style="background:${c}"></i>`).join('')}</span><b><span class="u-ico" aria-hidden="true">${iconPh(SCH_IC[x.id], 18)}</span>${x.name}</b><small>${x.note}</small><small class="mono" data-ctr="${x.id}">контраст: …</small></button>`).join('')}</div></section>
    <section class="panel ro-right" aria-labelledby="hC"><h2 class="u-fs18" id="hC">6 цветов</h2><p class="dim">Цвет не зависит от мира; нет данных настроения — остаётся цвет мира.</p>
      <div class="tiles" id="colors" role="group" aria-label="Цвета">${COLORS.map((c) => `<button type="button" class="tile ctile" data-c="${c.id}" style="--ch:${HUES[c.id] ?? 'var(--w-hue)'};--cs:${({ platinum: .12, glacier: .4 })[c.id] ?? 1}" aria-pressed="${c.id === getColor()}"><span class="sw"></span><b>${c.name}</b></button>`).join('')}</div>
      <p class="u-mt16"><wa-switch id="follow" ${LS.g('nox.mood.follow', '1') === '1' ? 'checked' : ''}>Следовать настроению NOX</wa-switch> <nox-state id="sMood" compact></nox-state></p></section></div>
    <section class="panel u-mt16" aria-labelledby="hQ"><h2 class="u-fs18" id="hQ">Качество и движение</h2>
      <div class="tiles" id="quality" role="group" aria-label="Качество">${QUALITY.map(([id, n, d]) => `<button type="button" class="tile" data-q="${id}" aria-pressed="${id === q}"><b>${n}</b><small>${d}</small></button>`).join('')}</div>
      <p class="u-mt16"><wa-switch id="reduce" ${isReduce() ? 'checked' : ''}>Уменьшить движение (сцена — один кадр, переходы отключены)</wa-switch></p>
      <p class="mono dim" id="sInfo"></p></section>
    <section class="panel u-mt16" aria-labelledby="hM"><h2 class="u-fs18" id="hM">6 материалов кнопок</h2><p class="dim">Материал не зависит от мира. «Авто» — материал по миру (${WORLDS.map((w) => w.name + ' → ' + (MATS.find((m) => m.id === WORLD_MAT[w.id])?.name)).join(', ')}). Живой образец — реальная кнопка в каждой плитке.</p>
      <div class="mat-grid" id="mats" role="group" aria-label="Материалы кнопок"><button type="button" class="tile" data-m="" aria-pressed="${getMat() === ''}"><b>Авто</b><small>по миру</small></button>${MATS.map((m) => `<button type="button" class="tile" data-m="${m.id}" aria-pressed="${m.id === getMat()}"><span class="mat-btn u-mb8" data-mat-prev="${m.id}" aria-hidden="true">Кнопка</span><b>${m.name}</b><small>${m.note}</small></button>`).join('')}</div>
      <p class="u-mt16" id="matDemo"><wa-button variant="brand">Пример</wa-button> <wa-button appearance="outlined">Пример</wa-button> <wa-button disabled>Отключена</wa-button> <wa-button variant="danger" appearance="outlined">Опасная</wa-button></p></section>
    <section class="panel u-mt16" aria-labelledby="hL"><h2 class="u-fs18" id="hL">Слой FX (один из пяти)</h2><p class="dim">Дополнительный слой поверх живой сцены мира; матрица совместимости из ТЗ V6: слой подходит не всем мирам, дорогие слои запрещены в ECO. Несовместимое не применяется — показывается причина и одна согласованная альтернатива.</p>
      <div class="tiles" id="layers" role="group" aria-label="Слой FX">${LAYERS.map((l) => `<button type="button" class="tile" data-l="${l.id}" aria-pressed="${l.id === getLayer()}"><b>${l.name}</b><small>${l.note}${l.worlds ? ' · ' + l.worlds.join(', ').toUpperCase() : ''}</small></button>`).join('')}</div>
      <p class="mono u-mt8" id="cmpMsg" role="status" aria-live="polite"></p><p><wa-button id="cmpAlt" appearance="outlined" size="s" hidden>Применить альтернативу</wa-button></p></section>
    <section class="panel u-mt16" aria-labelledby="hA"><h2 class="u-fs18" id="hA">12 атмосфер</h2><p class="dim">Слой света/частиц над сценой, под интерфейсом. Не перекрывает управление (pointer-events: none), при «уменьшить движение» не анимируется.</p>
      <div class="tiles" id="atms" role="group" aria-label="Атмосферы"><button type="button" class="tile" data-a="" aria-pressed="${getAtm() === ''}"><b>Ясно</b><small>без атмосферы</small></button>${ATMS.map((a) => `<button type="button" class="tile" data-a="${a.id}" aria-pressed="${a.id === getAtm()}"><span class="atm-prev"><span style="position:absolute;inset:0;background:var(--ap-${a.id})"></span></span><b>${a.name}</b></button>`).join('')}</div></section>
    <section class="panel u-mt16" aria-labelledby="hP"><h2 class="u-fs18" id="hP">Приложение (PWA)</h2><p class="dim">Service worker на workbox-precaching: оболочка работает без сети после первого открытия; ответы сервера (/api, /v7, /memory…) в кэш не кладутся.</p>
      <p><wa-button id="pwaInst" appearance="outlined" disabled>Установить как приложение</wa-button> <wa-button id="pwaClr" appearance="outlined" size="s">Сбросить кэш оболочки</wa-button></p><p class="mono dim" id="pwaInfo" role="status"></p></section>
    <section class="panel u-mt16" aria-labelledby="hSt"><h2 class="u-fs18" id="hSt">Стиль: пресеты, границы, история</h2><p class="dim">Пресет — именованный снимок оформления (мир, цвет, материал, атмосфера, слой FX, качество). Границы — матрица совместимости ТЗ V6: несовместимое не применяется, причина показывается. История — последние 50 изменений, только в этом браузере.</p>
      <div class="wow-bar"><label class="dim" for="stN">Имя пресета</label><input id="stN" class="mono u-minw160" maxlength="30"><wa-button id="stS" size="s" appearance="outlined">Сохранить текущий</wa-button></div>
      <ul class="u-list" id="stL"></ul><p class="mono dim" id="stM" role="status" aria-live="polite"></p>
      <h3 class="u-h15">Границы текущего мира</h3><p class="mono" id="stB"></p>
      <h3 class="u-h15">История</h3><ol id="stH" class="mono u-scroll200"></ol></section>
    <section class="panel u-mt16" aria-labelledby="hX"><h2 class="u-fs18" id="hX">Скин: экспорт / импорт</h2><p class="dim">JSON с миром, цветом, качеством, reduce и «следовать настроению». Хранится только у вас.</p>
      <wa-button id="skExp">Экспорт JSON</wa-button> <wa-button id="skImp" appearance="outlined">Импорт JSON…</wa-button><input type="file" id="skFile" accept="application/json" hidden><p class="mono dim" id="skMsg" role="status"></p></section>
    <section class="panel u-mt16" aria-labelledby="hK"><h2 class="u-fs18" id="hK">Конструктор интерфейса (рецепт)</h2><p class="dim">Рецепт — одна строка JSON из разрешённых значений: мир, режим, цвет, материал, атмосфера, слой FX, компоновка Резонанса, плотность. Никакого HTML/JS: чужие поля и значения отклоняются. Несовместимое (матрица V6) не применяется — показывается причина и одна альтернатива.</p>
      <div class="d2-recipe"><pre id="rcP" aria-label="Текущий рецепт"></pre><wa-textarea id="rcI" label="Рецепт для применения (JSON)" rows="3" resize="auto"></wa-textarea>
      <p><wa-button id="rcChk" appearance="outlined">Проверить текущий</wa-button> <wa-button id="rcCopy" appearance="outlined">Копировать рецепт</wa-button> <wa-button id="rcApply" variant="brand">Применить из поля</wa-button></p><p class="mono" id="rcM" role="status" aria-live="polite"></p></div></section>
    <section class="panel u-mt16" aria-labelledby="hLv"><div class="u-row"><h2 class="u-fs18" id="hLv">Живой канал /live</h2><nox-state id="sLive" label="Канал"></nox-state></div><p class="dim" id="lvT"></p><p class="dim">Эндпоинты /live/signals и /live/stream, /api/passport, /api/nox/sleep|wake, /api/models, /api/autonomy не подтверждены (HOLD): интерфейс при 404 показывает HOLD и ничего не имитирует.</p></section>
    <section class="panel u-mt16"><h2 class="u-fs18">Звук · присутствие · тихие часы · ECO-расписание</h2>
      <p><nox-state status="HOLD" reason="нужны soundscape.js (SELF), /presence/state (WOW :8096) и серверное расписание; в этой оболочке не подключены" source="MAP.md"></nox-state> <span class="dim">Настройки не имитируются; подключить на живом S1.</span></p></section></div>`;
  const $ = (s) => el.querySelector(s), press = (box, attr, val) => box.querySelectorAll('.tile').forEach((t) => t.setAttribute('aria-pressed', String(t.dataset[attr] === val)));
  $('#matDemo').addEventListener('click', (e) => { if (e.target.closest('wa-button')) import('../kits/nox-toast.js').then((m) => m.toast('Это образец: так выглядят кнопки выбранного материала')); });
  import('../canon.js').then((c) => c.settingsPanel(el));
  let pend = null;
  const cmsg = (t, alt) => { $('#cmpMsg').textContent = t; $('#cmpAlt').hidden = !alt; pend = alt || null; };
  const refreshCompat = () => {
    const mark = (box, attr, fn) => box.querySelectorAll('.tile').forEach((t) => { const r = fn(t.dataset[attr]); t.dataset.blocked = r.ok ? '' : '1'; t.title = r.ok ? '' : r.reasons.join('; '); t.setAttribute('aria-disabled', String(!r.ok)); t.style.opacity = r.ok ? '' : '.45'; });
    mark($('#worlds'), 'w', (v) => checkNow({ world: v })); mark($('#mats'), 'm', (v) => checkNow({ mat: v })); mark($('#layers'), 'l', (v) => checkNow({ layer: v }));
  };
  /* применить с проверкой матрицы: при отказе — причина + одна альтернатива (кнопка) */
  const tryApply = (kind, val) => {
    const r = kind === 'w' ? setWorld(val) : kind === 'm' ? setMat(val) : setLayer(val);
    if (r.ok === false) { const a = r.alt || {}, parts = []; if ('mat' in a) parts.push(['m', a.mat, 'материал «' + (MATS.find((m) => m.id === a.mat)?.name || 'Авто') + '»']); if ('layer' in a) parts.push(['l', a.layer, 'без слоя FX']);
      cmsg('Заблокировано: ' + r.reasons.join('; ') + (parts.length ? '. Альтернатива: ' + parts[0][2] + '.' : ''), parts.length ? () => { const [k, v] = parts[0]; k === 'm' ? setMat(v) : setLayer(v); const r2 = kind === 'w' ? setWorld(val) : kind === 'm' ? setMat(val) : setLayer(val); sync(); cmsg(r2.ok === false ? 'Всё ещё заблокировано: ' + r2.reasons.join('; ') : 'Применено вместе с альтернативой', null); } : null);
    } else cmsg('Применено', null);
    sync();
  };
  const sync = () => { press($('#worlds'), 'w', getWorld()); press($('#mats'), 'm', getMat()); press($('#layers'), 'l', getLayer()); refreshCompat(); };
  $('#cmpAlt').addEventListener('click', () => pend && pend());
  $('#worlds').addEventListener('click', (e) => { const b = e.target.closest('[data-w]'); if (b) tryApply('w', b.dataset.w); });
  $('#layers').addEventListener('click', (e) => { const b = e.target.closest('[data-l]'); if (b) tryApply('l', b.dataset.l); });
  document.addEventListener('nox:quality', refreshCompat); setTimeout(refreshCompat, 0);
  $('#colors').addEventListener('click', (e) => { const b = e.target.closest('[data-c]'); if (b) { setColor(b.dataset.c); press($('#colors'), 'c', b.dataset.c); } });
  $('#mats').addEventListener('click', (e) => { const b = e.target.closest('[data-m]'); if (b) tryApply('m', b.dataset.m); });
  $('#atms').addEventListener('click', (e) => { const b = e.target.closest('[data-a]'); if (b) { setAtm(b.dataset.a); press($('#atms'), 'a', b.dataset.a); } });
  const pwa = async () => { const r = await navigator.serviceWorker?.getRegistration?.(), keys = await (caches?.keys?.() || []); $('#pwaInfo').textContent = `service worker: ${r ? (r.active ? 'активен' : 'устанавливается') : window.__noxSW?.error ? 'FAIL ' + window.__noxSW.error : 'не зарегистрирован (нужен https/localhost)'} · кэши: ${keys.join(', ') || 'нет'} · режим: ${matchMedia('(display-mode: standalone)').matches ? 'установлено' : 'вкладка браузера'}`; $('#pwaInst').disabled = !window.__noxInstall; };
  document.addEventListener('nox:installable', pwa); pwa(); setTimeout(pwa, 1500);
  $('#pwaInst').addEventListener('click', async () => { const e = window.__noxInstall; if (!e) return; e.prompt(); await e.userChoice; pwa(); });
  $('#pwaClr').addEventListener('click', async () => { for (const k of await caches.keys()) await caches.delete(k); (await navigator.serviceWorker?.getRegistration?.())?.unregister(); $('#pwaInfo').textContent = 'кэш сброшен, service worker снят; перезагрузите страницу'; });
  $('#quality').addEventListener('click', (e) => { const b = e.target.closest('[data-q]'); if (!b) return; LS.s('nox.quality', b.dataset.q); press($('#quality'), 'q', b.dataset.q); document.dispatchEvent(new CustomEvent('nox:quality', { detail: b.dataset.q })); });
  $('#follow').addEventListener('change', (e) => { LS.s('nox.mood.follow', e.target.checked ? '1' : '0'); document.dispatchEvent(new CustomEvent('nox:mood-follow')); });
  $('#reduce').addEventListener('change', (e) => setReduce(e.target.checked));
  const info = () => { const sc = scene; $('#sSc').apply({ status: sc?.ok ? 'LIVE' : 'FAIL', reason: sc?.ok ? '' : sc?.reason || 'сцена не запущена', source: 'three r186 / WebGL', ts: Date.now() }); $('#sInfo').textContent = sc?.ok ? `уровень: ${sc.level} · ${sc.fps || '—'} к/с · камера: ${sc.cue}` : ''; };
  const msg = (t) => ($('#skMsg').textContent = t), SK = ['nox.world', 'nox.color', 'nox.quality', 'nox.reduce', 'nox.mood.follow'];
  $('#skExp').addEventListener('click', () => { const o = { nox_skin: 1, world: getWorld(), color: getColor(), quality: LS.g('nox.quality', 'auto'), reduce: isReduce(), mat: getMat(), layer: getLayer(), atm: getAtm(), scheme: getScheme(), follow: LS.g('nox.mood.follow', '1') === '1' }; const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(o, null, 2)], { type: 'application/json' })); a.download = 'nox-skin.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); msg('экспортировано'); });
  $('#skImp').addEventListener('click', () => $('#skFile').click());
  $('#skFile').addEventListener('change', async (e) => { try { const o = JSON.parse(await e.target.files[0].text()); if (!o.nox_skin || !WORLDS.some((w) => w.id === o.world)) throw new Error('не скин NOX или неизвестный мир');
    const qv = ['eco', 'on', 'high'].includes(o.quality) ? o.quality : 'on', cr = check({ world: o.world, mat: o.mat || '', layer: o.layer || '', quality: qv }, WORLD_MAT); if (!cr.ok) throw new Error('сочетание запрещено матрицей: ' + cr.reasons.join('; '));
    setLayer(''); setMat(''); setWorld(o.world); setLayer(o.layer || ''); setColor(COLORS.some((c) => c.id === o.color) ? o.color : ''); if (['auto', 'eco', 'on', 'high'].includes(o.quality)) { LS.s('nox.quality', o.quality); document.dispatchEvent(new CustomEvent('nox:quality', { detail: o.quality })); }
    setMat(o.mat || ''); setAtm(o.atm || ''); setScheme(SCHEMES.some((x) => x.id === o.scheme) ? o.scheme : ''); sync(); press($('#mats'), 'm', getMat()); press($('#atms'), 'a', getAtm()); setReduce(!!o.reduce); LS.s('nox.mood.follow', o.follow ? '1' : '0'); press($('#worlds'), 'w', o.world); msg('импортировано: мир ' + o.world); } catch (err) { msg('FAIL: ' + err.message); } e.target.value = ''; });
  const WN = Object.fromEntries(WORLDS.map((w) => [w.id, w.name])), fmt = (x) => `${WN[x.world] || x.world} · цвет ${x.color || 'мира'} · мат ${x.mat || 'авто'} · атм ${x.atm || '—'} · слой ${x.layer || '—'} · ${x.quality}`;
  const paintStyle = () => { const pl = getPresets(); $('#stL').innerHTML = pl.map((p, i) => `<li class="wow-bar u-my4"><b>${esc(p.name)}</b><span class="dim">${esc(fmt(p))}</span><wa-button size="s" appearance="outlined" data-ap="${i}">Применить</wa-button><wa-button size="s" appearance="outlined" variant="danger" data-dp="${i}" aria-label="Удалить пресет ${esc(p.name)}">Удалить</wa-button></li>`).join('') || '<li class="dim">пресетов нет</li>';
    const w = getWorld(), bad = LAYERS.filter((l) => !check({ world: w, mat: getMat(), layer: l.id, quality: 'on' }, WORLD_MAT).ok).map((l) => l.name), badM = MATS.filter((m) => !check({ world: w, mat: m.id, layer: '', quality: 'on' }, WORLD_MAT).ok).map((m) => m.name);
    $('#stB').textContent = `${WN[w]}: запрещённые слои — ${bad.join(', ') || 'нет'}; запрещённые материалы — ${badM.join(', ') || 'нет'}; в ECO запрещены дорогие слои (prism, lensing); максимум один слой.`;
    $('#stH').innerHTML = getStyleLog().slice().reverse().map((x) => `<li>${new Date(x.ts).toLocaleString('ru')} · ${esc(fmt(x))}</li>`).join('') || '<li class="dim">записей нет</li>'; };
  $('#stS').addEventListener('click', () => { $('#stM').textContent = savePreset($('#stN').value) ? 'пресет сохранён' : 'введите имя пресета'; paintStyle(); });
  $('#stL').addEventListener('click', (e) => { const a = e.target.closest('[data-ap]'), d = e.target.closest('[data-dp]'); if (a) { const r = applyStyle(getPresets()[+a.dataset.ap]); press($('#colors'), 'c', getColor()); press($('#atms'), 'a', getAtm()); sync(); $('#stM').textContent = r.ok ? 'пресет применён' : 'применён частично, не применено: ' + r.skipped.join(' | '); } else if (d) { deletePreset(getPresets()[+d.dataset.dp]?.name); paintStyle(); } paintStyle(); });
  paintStyle(); document.addEventListener('nox:style', paintStyle);
  /* ---- Дизайнер-2: режимы схемы, рецепт, канал /live ---- */
  const ctrAll = () => $('#schemes').querySelectorAll('[data-ctr]').forEach((n) => { const l = SCHEME_LUT[n.dataset.ctr]; try { n.textContent = 'контраст текста: ' + contrast(cssRgb(l.text), cssRgb(l.bg)).toFixed(1) + ' : 1'; } catch { n.textContent = 'контраст: н/д'; } });
  ctrAll();
  $('#schemes').addEventListener('click', (e) => { const b = e.target.closest('[data-sch]'); if (b) { setScheme(b.dataset.sch); press($('#schemes'), 'sch', b.dataset.sch); rcDraw(); } });
  const rcDraw = () => { $('#rcP').textContent = JSON.stringify(Recipe.current(), null, 1); };
  const rcMsg = (t) => { $('#rcM').textContent = t; };
  rcDraw(); ['nox:style', 'nox:layout', 'nox:scheme'].forEach((ev) => document.addEventListener(ev, rcDraw));
  $('#rcChk').addEventListener('click', () => { const r = Recipe.check2(Recipe.current(), getQ0()); rcMsg(r.ok ? 'Рецепт совместим' : 'Конфликт: ' + r.reasons.join('; ')); });
  const getQ0 = () => { const q0 = LS.g('nox.quality', 'auto'); return q0 === 'auto' ? 'on' : q0; };
  $('#rcCopy').addEventListener('click', async () => { try { await navigator.clipboard.writeText(JSON.stringify(Recipe.current())); rcMsg('Скопировано'); } catch { $('#rcI').value = JSON.stringify(Recipe.current()); rcMsg('Буфер недоступен: рецепт вставлен в поле ниже'); } });
  $('#rcApply').addEventListener('click', () => { const p = Recipe.parse($('#rcI').value); if (!p.ok) return rcMsg('Отклонено: ' + p.reasons.join('; ')); const r = Recipe.apply(p.recipe); sync(); press($('#colors'), 'c', getColor()); press($('#atms'), 'a', getAtm()); press($('#schemes'), 'sch', getScheme()); rcDraw();
    rcMsg(r.ok ? 'Применено' : 'Не применено: ' + r.reasons.join('; ') + (r.alt && 'layer' in r.alt ? '. Альтернатива: без слоя FX.' : r.alt && 'mat' in r.alt ? '. Альтернатива: материал по миру.' : '')); });
  const lv = (st) => { $('#sLive').apply({ status: st.status, reason: st.reason, source: '/live/signals', ts: st.ts || Date.now() }); $('#lvT').textContent = liveLabel(st); };
  const unLive = liveStore.subscribe(lv);
  info(); const t = setInterval(info, 1500);
  const mood = () => { const m = getMood(); $('#sMood').apply({ status: m ? 'LIVE' : 'NA', reason: m ? '' : 'данных настроения нет — действует цвет мира', source: '/v7/state/mood_ui', ts: Date.now() }); };
  mood(); document.addEventListener('nox:mood', mood);
  let offTp = null, gone = false; regulators(el).then((f) => { if (gone) f?.(); else offTp = f; }).catch((e) => console.warn('tweakpane', e));
  return () => { gone = true; offTp?.(); unLive(); clearInterval(t); document.removeEventListener('nox:mood', mood); document.removeEventListener('nox:style', paintStyle); document.removeEventListener('nox:installable', pwa); };
}
