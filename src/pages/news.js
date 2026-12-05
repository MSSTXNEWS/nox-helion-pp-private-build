/* NOX · Новости (T8). ЧЕСТНО: ничего не выдумывается и по умолчанию нет ни одного источника.
   Канон (I49 «Персональные информационные блоки»): управление источником, частотой и видимостью каждого блока; функция отложена владельцем — здесь только
   минимальная реализация по этому критерию: «блок» = RSS/Atom-лента, добавленная самим пользователем. Заголовки приходят только из его лент.
   Получение: 1) серверный прокси GET /v7/feed?url=… (нужен эндпоинт на сервере; пока 404 → HOLD), 2) прямой запрос из браузера — работает лишь у лент с CORS.
   Если не вышло ни так ни так — блок показывает причину, а не пустышку. Кэш последнего успешного ответа — только в этом браузере. */
import { call } from '../api.js';
import { esc, uid, toastUndo } from '../lib/db.js';

const KB = 'nox.news.blocks', KC = 'nox.news.cache', MAXI = 20;
const J = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const W = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } };
const safeUrl = (u) => { try { const x = new URL(u); return x.protocol === 'https:' ? x.href : ''; } catch { return ''; } };
const NEWS_PRESETS = [['BBC News (мир)', 'https://feeds.bbci.co.uk/news/world/rss.xml'], ['Хабр', 'https://habr.com/ru/rss/all/all/'], ['NASA', 'https://www.nasa.gov/feed/']];
const EVERY = [[15, 'каждые 15 мин'], [60, 'раз в час'], [360, 'раз в 6 часов'], [0, 'только вручную']];
const hm = (ts) => new Date(ts).toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });

/** RSS 2.0 / Atom → [{title, link, ts}]; только разбор данных, HTML из ленты не вставляется */
export function parseFeed(xml) {
  const doc = new DOMParser().parseFromString(xml, 'text/xml');
  if (doc.querySelector('parsererror')) throw new Error('ответ не похож на RSS/Atom (ошибка разбора XML)');
  const txt = (n, tag) => (n.getElementsByTagName(tag)[0]?.textContent || '').trim();
  const items = [...doc.getElementsByTagName('item')].map((n) => ({ title: txt(n, 'title'), link: txt(n, 'link'), ts: Date.parse(txt(n, 'pubDate') || txt(n, 'dc:date')) || 0 }));
  const entries = [...doc.getElementsByTagName('entry')].map((n) => { const l = [...n.getElementsByTagName('link')].find((x) => !x.getAttribute('rel') || x.getAttribute('rel') === 'alternate') || n.getElementsByTagName('link')[0]; return { title: txt(n, 'title'), link: l?.getAttribute('href') || '', ts: Date.parse(txt(n, 'updated') || txt(n, 'published')) || 0 }; });
  const all = (items.length ? items : entries).filter((x) => x.title);
  if (!all.length) throw new Error('в ленте нет записей');
  return all.slice(0, MAXI);
}

let proxy = null;   // null = не проверяли, true/false — доступность /v7/feed в этой сессии
async function fetchFeed(feedUrl) {
  if (proxy !== false) {
    const r = await call('/v7/feed?url=' + encodeURIComponent(feedUrl), { timeout: 12000 });
    if (r.cls.status === 'LIVE' && typeof r.data?.xml === 'string') { proxy = true; return { items: parseFeed(r.data.xml), via: 'сервер /v7/feed' }; }
    if (r.cls.status === 'HOLD' || r.cls.status === 'OFFLINE') proxy = false; else throw new Error('прокси: ' + (r.cls.reason || r.cls.status));
  }
  try { const res = await fetch(feedUrl, { cache: 'no-store', credentials: 'omit', referrerPolicy: 'no-referrer' }); if (!res.ok) throw new Error('HTTP ' + res.status); return { items: parseFeed(await res.text()), via: 'прямой запрос браузера' }; }
  catch (e) { if (e instanceof TypeError) throw new Error('браузер заблокировал прямой запрос (CORS) или сеть недоступна; нужен серверный прокси (серверный прокси новостей пока не подключён)'); throw e; }
}

export function mount(el) {
  const ac = new AbortController(), sig = ac.signal; let blocks = J(KB, []), cache = J(KC, {}); const timers = new Map(), st = {};
  el.innerHTML = `<div class="page"><div class="page-h"><h1>Новости</h1><span class="chip dim">ваши источники</span></div>
    <section class="panel" aria-label="Добавить источник"><h2 style="font-size:16px">Добавить источник</h2>
      <p class="dim" style="margin:4px 0 8px">Новости не придумываются: здесь только те RSS/Atom-ленты, которые добавите вы. Ссылка должна быть https.</p>
      <form id="nf" class="nw-form"><wa-input name="url" label="Адрес ленты (https://…)" type="url" required></wa-input><wa-input name="title" label="Название блока (необязательно)"></wa-input>
      <fieldset class="nw-seg"><legend>Как часто обновлять</legend>${EVERY.map(([v, l], k) => `<label><input type="radio" name="every" value="${v}" ${k === 1 ? 'checked' : ''}><span>${l}</span></label>`).join('')}</fieldset>
      <wa-button type="submit" variant="brand" class="nw-go">Добавить</wa-button></form>
      <div class="nw-tiles" aria-label="Добавить в один клик"><b>Добавить в один клик</b>${NEWS_PRESETS.map((x) => `<button type="button" class="nw-tile" data-url="${x[1]}" data-title="${x[0]}"><span>${x[0]}</span><small>${new URL(x[1]).host}</small></button>`).join('')}</div></section>
    <div id="nb" style="display:grid;gap:14px;margin-top:14px;grid-template-columns:repeat(auto-fill,minmax(min(380px,100%),1fr))"></div>
    <p class="dim mono" id="nsrv" style="margin-top:14px"></p></div>`;
  const nb = el.querySelector('#nb');
  const save = () => W(KB, blocks), saveC = () => W(KC, cache);

  const paint = () => {
    nb.replaceChildren();
    if (!blocks.length) { nb.innerHTML = `<section class="panel nw-empty"><svg viewBox="0 0 120 80" width="120" height="80" aria-hidden="true"><rect x="10" y="12" width="100" height="58" rx="10" fill="none" stroke="currentColor" stroke-width="2" opacity=".5"/><path d="M26 30h44M26 42h68M26 54h52" stroke="currentColor" stroke-width="3" stroke-linecap="round" opacity=".7"/><circle cx="92" cy="30" r="5" fill="var(--nox-accent)"/></svg><h2 style="font-size:17px;margin:8px 0 2px">Пока нет ни одного источника</h2><p class="dim" style="margin:0;max-width:52ch">Новости не придумываются: здесь только ленты, которые добавите вы. Вставьте адрес RSS выше или выберите готовую ленту в один клик.</p><details class="nw-admin"><summary>Для администратора</summary><p class="dim">Для лент без CORS серверу нужен прокси <code>/v7/feed</code>.</p></details></section>`; return; }
    for (const b of blocks) {
      const sec = document.createElement('section'); sec.className = 'panel'; sec.dataset.id = b.id; sec.setAttribute('aria-label', 'Блок: ' + b.title);
      const host = (() => { try { return new URL(b.url).host; } catch { return b.url; } })(), c = cache[b.id], S = st[b.id] || {};
      sec.innerHTML = `<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h2 style="font-size:16px;flex:1;min-width:0;overflow-wrap:anywhere">${esc(b.title)}</h2><nox-state compact status="${S.status || (c ? 'NA' : 'NA')}" reason="${esc(S.reason || (c ? 'показан кэш от ' + hm(c.ts) : 'ещё не загружено'))}" source="${esc(host)}"></nox-state></div>
        <div class="dim mono" style="font-size:11px;margin:2px 0 6px">${esc(host)}${S.via ? ' · ' + esc(S.via) : ''}${c ? ' · обновлено ' + hm(c.ts) : ''}</div>
        <div class="nb-ctl" style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px"><wa-switch data-act="vis" ${b.visible === false ? '' : 'checked'}>Показывать</wa-switch>
          <select data-act="every" aria-label="Частота обновления" style="width:auto;background:transparent;color:inherit;border:1px solid var(--nox-line);border-radius:8px;min-height:30px">${EVERY.map(([v, l]) => `<option value="${v}" ${v === b.every ? 'selected' : ''}>${l}</option>`).join('')}</select>
          <wa-button size="s" appearance="outlined" data-act="ref">Обновить</wa-button><wa-button size="s" appearance="plain" data-act="rm">Удалить</wa-button></div>
        <ul class="nb-items" style="list-style:none;padding:0;margin:0;display:${b.visible === false ? 'none' : 'grid'};gap:6px"></ul>${S.status && S.status !== 'LIVE' ? `<p class="hold-note" style="margin:6px 0 0">${esc(S.reason)}</p>` : ''}`;
      const ul = sec.querySelector('.nb-items');
      for (const it of (c?.items || [])) { const li = document.createElement('li'), l = safeUrl(it.link); if (l) { const a = document.createElement('a'); a.href = l; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.textContent = it.title; li.append(a); } else li.textContent = it.title; if (it.ts) { const t = document.createElement('small'); t.className = 'dim'; t.textContent = ' · ' + hm(it.ts); li.append(t); } ul.append(li); }
      if (!c?.items?.length && !S.status) { const li = document.createElement('li'); li.className = 'dim'; li.textContent = 'загрузка…'; ul.append(li); }
      nb.append(sec);
    }
  };
  async function refresh(b) {
    st[b.id] = { status: 'NA', reason: 'загрузка…' }; paint();
    try { const r = await fetchFeed(b.url); if (sig.aborted) return; cache[b.id] = { ts: Date.now(), items: r.items }; saveC(); st[b.id] = { status: 'LIVE', reason: '', via: r.via }; }
    catch (e) { if (sig.aborted) return; st[b.id] = { status: /CORS|прокси/.test(e.message) ? 'HOLD' : 'FAIL', reason: String(e.message || e) }; }
    paint(); srvLine();
  }
  const arm = (b) => { clearInterval(timers.get(b.id)); timers.delete(b.id); if (b.every > 0 && b.visible !== false) timers.set(b.id, setInterval(() => { if (!document.hidden) refresh(b); }, Math.max(5, b.every) * 60000)); };
  const srvLine = () => { el.querySelector('#nsrv').textContent = proxy === true ? 'Новостной прокси подключён.' : proxy === false ? 'Серверный прокси новостей пока не подключён: открываются только ленты, которые разрешают чтение из браузера.' : ''; };

  el.querySelector('#nf').addEventListener('submit', (e) => {
    e.preventDefault(); const f = e.target, u = safeUrl(String(f.elements.url.value || '').trim());
    if (!u) { f.elements.url.setCustomValidity?.('нужна ссылка https://…'); f.elements.url.reportValidity?.(); return; }
    if (blocks.some((x) => x.url === u)) { f.elements.url.value = ''; return; }
    const b = { id: uid(), url: u, title: String(f.elements.title.value || '').trim() || new URL(u).host, every: +f.elements.every.value || 0, visible: true };
    blocks.push(b); save(); f.reset(); arm(b); refresh(b);
  }, { signal: sig });
  el.querySelector('.nw-tiles').addEventListener('click', (e) => { const t = e.target.closest('.nw-tile'); if (!t) return; const f = el.querySelector('#nf'); f.elements.url.value = t.dataset.url; f.elements.title.value = t.dataset.title; f.requestSubmit(); }, { signal: sig });
  nb.addEventListener('click', (e) => {
    const t = e.target.closest('[data-act]'), sec = e.target.closest('[data-id]'); if (!t || !sec) return; const b = blocks.find((x) => x.id === sec.dataset.id); if (!b) return;
    if (t.dataset.act === 'ref') refresh(b);
    if (t.dataset.act === 'rm') { const i = blocks.indexOf(b), c = cache[b.id]; blocks.splice(i, 1); delete cache[b.id]; clearInterval(timers.get(b.id)); save(); saveC(); paint(); toastUndo('Блок удалён', () => { blocks.splice(i, 0, b); if (c) cache[b.id] = c; save(); saveC(); arm(b); paint(); }); }
  }, { signal: sig });
  nb.addEventListener('change', (e) => {
    const t = e.target.closest('[data-act]'), sec = e.target.closest('[data-id]'); if (!t || !sec) return; const b = blocks.find((x) => x.id === sec.dataset.id); if (!b) return;
    if (t.dataset.act === 'vis') { b.visible = !!t.checked; save(); arm(b); paint(); }
    if (t.dataset.act === 'every') { b.every = +t.value || 0; save(); arm(b); }
  }, { signal: sig });

  paint(); blocks.forEach((b) => { arm(b); if (b.visible !== false) refresh(b); });
  return () => { ac.abort(); timers.forEach((t) => clearInterval(t)); };
}
