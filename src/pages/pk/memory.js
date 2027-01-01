/* NOX · Память на ПК (ref05): живое облако связей в центре, узлы слева, радар объёма и инвентарь справа. Граф и радар — ECharts; данные — только этот браузер и ответ сервера. */
import * as facts from '../../kits/facts.js';
import { mdb, remember, serverFacts, LSj, undo10, ago } from '../../mem/store.js';
import { db } from '../../lib/db.js';
import { inventory, erase, exportAll } from '../memory.js';
import { frame, title, charts, script, glow, esc, DIM, LINE, INK, HI, SAND, RED, C } from './pk.js';

const cut = (s, n = 26) => { s = String(s || 'без названия'); return s.length > n ? s.slice(0, n - 1) + '…' : s; };
export async function mount(el) {
  const ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal });
  let SF = { cls: null, items: null }, q = '', sort = 'ts', E, cy;
  const root = frame(el, 'memory', 'memory', `${title('memory', 'Память', 'факты · откуда знаю · что NOX знает обо мне', '<button type="button" data-exp="json">JSON</button><button type="button" data-exp="md">Markdown</button>')}
    <div class="mm pk-in">
      <aside class="pk-p mm-list"><h2>Узлы <em id="nf"></em></h2><div class="mm-find"><input id="mQ" placeholder="поиск по фактам" aria-label="Поиск по фактам"><select id="mS" aria-label="Сортировка"><option value="ts">свежие</option><option value="text">А–Я</option></select></div><div class="mm-scroll" id="list"></div></aside>
      <section class="mm-core" aria-label="Граф связей"><div class="mm-halo" aria-hidden="true"></div><div id="graph"></div></section>
      <aside class="pk-p mm-side"><h2>Объём памяти <em id="srv"></em></h2><div id="radar"></div><ul id="inv"></ul></aside>
      <form class="pk-p mm-add" id="add" autocomplete="off"><textarea id="aT" rows="2" placeholder="Запомнить факт…" aria-label="Факт"></textarea><input id="aS" value="вручную" aria-label="Откуда (источник)">
        <span class="mm-to"><label><input type="radio" name="aW" value="local" checked>этот браузер</label><label><input type="radio" name="aW" value="server">сервер NOX</label></span><button type="submit" class="hot">Запомнить</button><span id="aM" role="status"></span></form>
    </div>`);
  const $ = (s) => root.querySelector(s);
  const all = async () => [...(await mdb.facts.toArray()), ...(SF.items || [])];
  const srcOf = (x) => x.source ? String(typeof x.source === 'object' ? (x.source.source ?? x.source.kind ?? 'источник') : x.source) : '';

  async function list() {
    const pin = (x) => (facts.pinned(x.id) || x.pinned ? 1 : 0), raw = await all(), s = q.toLowerCase();
    const rows = raw.filter((x) => !s || (x.text + ' ' + srcOf(x)).toLowerCase().includes(s)).sort((a, b) => pin(b) - pin(a) || (sort === 'text' ? a.text.localeCompare(b.text) : (b.ts || 0) - (a.ts || 0)));
    $('#nf').textContent = raw.length || '';
    $('#list').innerHTML = rows.map((x) => { const loc = x.where === 'local', t = typeof x.ts === 'number' ? x.ts : Date.parse(x.ts);
      return `<article data-f="${esc(x.id)}" class="${pin(x) ? 'pin' : ''}"><p>${esc(x.text)}</p><small>${loc ? 'браузер' : 'сервер'}${srcOf(x) ? ' · ' + esc(srcOf(x)) : ''}${t ? ' · ' + ago(t) : ''}</small><div>${loc ? `<button type="button" data-lpin="${esc(x.id)}">${pin(x) ? 'открепить' : 'закрепить'}</button><button type="button" data-edit="${esc(x.id)}">исправить</button><button type="button" data-del="${esc(x.id)}">забыть</button>` : facts.actions(x.id)}</div></article>`; }).join('') || `<p class="pk-na">${raw.length ? 'ничего не найдено' : 'фактов пока нет'}</p>`;
  }
  async function side() {
    const inv = await inventory();
    $('#srv').textContent = SF.items ? `сервер: ${SF.items.length}` : 'сервер: нет данных';
    $('#inv').innerHTML = inv.map((r) => `<li><span>${esc(r.title)}</span><b>${r.n}</b>${r.n ? `<button type="button" data-erase="${esc(r.id)}" aria-label="Стереть локально: ${esc(r.title)}" title="стереть локально">✕</button>` : '<i></i>'}</li>`).join('');
    return inv;
  }
  async function cloud(inv) {
    await script('cytoscape/cytoscape.min.js');
    const rows = await all(), els = [], host = $('#graph'); if (ac.signal.aborted) return;
    const node = (id, name, size, color, level, extra = {}) => els.push({ data: { id, name, size, color, level, ...extra } });
    const link = (a, b) => els.push({ data: { id: a + '>' + b, source: a, target: b } });
    node('me', 'этот браузер', 54, '#0b0807', 4);
    inv.forEach((r) => { node(r.id, `${r.title} · ${r.n}`, r.n ? Math.min(34, 14 + Math.log2(r.n + 1) * 5) : 9, r.n ? HI : '#8a7a68', 3); link('me', r.id); });
    const leaves = (cat, arr, color) => arr.slice(0, 30).forEach((t, i) => { node(cat + '/' + i, cut(t), 8, color, 1); link(cat, cat + '/' + i); });
    leaves('ls:nox.notes', LSj('nox.notes', []).map((n) => n.t || n.title), SAND);
    leaves('ls:nox.chat.threads', LSj('nox.chat.threads', []).map((t) => t.title), C.bronze);
    const b = await db.boards.get('main').catch(() => null); leaves('db:boards', (b?.cols || []).flatMap((c) => c.cards.map((k) => k.title)), RED);
    if (SF.items) { node('srv', 'сервер NOX', 28, C.bronze, 3); link('me', 'srv'); }
    const seen = new Set();
    rows.slice(0, 120).forEach((x) => { const id = 'f/' + x.id; node(id, cut(x.text), facts.pinned(x.id) || x.pinned ? 18 : 11, '#fff0d2', 2, { fact: String(x.id) }); link(x.where !== 'local' && SF.items ? 'srv' : 'db:facts', id);
      const s = srcOf(x); if (s) { if (!seen.has(s)) { seen.add(s); node('s/' + s, cut(s, 18), 14, RED, 1); } link(id, 's/' + s); } });
    cy?.destroy();
    /* ref05: радиальное облако — ядро в центре, категории кольцом, записи по краю */
    cy = window.cytoscape({ container: host, elements: els, minZoom: .3, maxZoom: 3, wheelSensitivity: .25,
      layout: { name: 'concentric', concentric: (n) => n.data('level'), levelWidth: () => 1, minNodeSpacing: 10, padding: 24, animate: false },
      style: [
        { selector: 'node', style: { width: 'data(size)', height: 'data(size)', 'background-color': 'data(color)', 'underlay-color': '#e0a04a', 'underlay-opacity': .18, 'underlay-padding': 6, 'underlay-shape': 'ellipse', label: '', color: INK, 'font-size': 10, 'text-outline-color': '#0c0908', 'text-outline-width': 2, 'text-valign': 'bottom', 'text-margin-y': 4 } },
        { selector: 'node[level = 3]', style: { label: 'data(name)' } },
        { selector: 'node#me', style: { 'border-width': 2, 'border-color': '#f3c57c', 'underlay-opacity': .5, 'underlay-padding': 14 } },
        { selector: 'edge', style: { width: 1, 'line-color': '#c88a3c', opacity: .38, 'curve-style': 'unbundled-bezier', 'control-point-distances': 18, 'control-point-weights': .5 } },
        { selector: '.dim', style: { opacity: .12 } },
        { selector: 'node.lit', style: { label: 'data(name)', 'underlay-opacity': .55 } },
        { selector: 'edge.lit', style: { width: 2.4, opacity: 1, 'line-color': '#f3c57c' } }
      ] });
    const light = (n) => { cy.elements().removeClass('lit dim'); if (!n) return; const near = n.closedNeighborhood(); cy.elements().not(near).addClass('dim'); near.addClass('lit'); };
    cy.on('mouseover tap', 'node', (e) => { light(e.target); const f = e.target.data('fact'); root.querySelectorAll('[data-f].hit').forEach((n) => n.classList.remove('hit')); const a = f && root.querySelector(`[data-f="${CSS.escape(f)}"]`); if (a) { a.classList.add('hit'); a.scrollIntoView({ block: 'nearest' }); } });
    cy.on('mouseout', 'node', () => light(null));
    cy.on('tap', (e) => { if (e.target === cy) light(null); });
    $('#list').onpointerover = (e) => { const a = e.target.closest('[data-f]'); const n = a && cy.getElementById('f/' + a.dataset.f); light(n?.length ? n : null); };
    $('#list').onpointerleave = () => light(null);
    if (!E) return;
    const max = Math.max(1, ...inv.map((r) => r.n));
    E.set($('#radar'), {
      tooltip: { backgroundColor: 'rgba(16,12,10,.94)', borderColor: LINE, textStyle: { color: INK } },
      radar: { radius: '82%', indicator: inv.map((r) => ({ name: r.title, max })), axisName: { show: false }, splitNumber: 4, splitArea: { show: false }, splitLine: { lineStyle: { color: LINE } }, axisLine: { lineStyle: { color: LINE } } },
      series: [{ type: 'radar', symbolSize: 4, data: [{ name: 'записей', value: inv.map((r) => r.n) }], itemStyle: { color: HI }, lineStyle: { color: HI, width: 2, ...glow(HI) }, areaStyle: { color: 'rgba(224,160,74,.25)' } }]
    });
  }
  const draw = async () => { if (ac.signal.aborted) return; await list(); await cloud(await side()); };

  on(root, 'click', async (e) => {
    const b = e.target.closest('button'); if (!b) return;
    const { lpin, del, edit, erase: er, exp } = b.dataset;
    if (lpin) { const f = await mdb.facts.get(lpin), was = f.pinned; await mdb.facts.update(f.id, { pinned: was ? 0 : 1 }); undo10(was ? 'Откреплён' : 'Закреплён (локально)', async () => { await mdb.facts.update(f.id, { pinned: was }); draw(); }); draw(); }
    else if (del) { const f = await mdb.facts.get(del); await mdb.facts.delete(f.id); undo10('Локальный факт забыт', async () => { await mdb.facts.put(f); draw(); }); draw(); }
    else if (edit) { const f = await mdb.facts.get(edit), v = prompt('Исправить факт', f.text); if (v && v.trim() && v !== f.text) { await mdb.facts.update(f.id, { text: v.trim(), ts: Date.now() }); undo10('Факт исправлен', async () => { await mdb.facts.put(f); draw(); }); draw(); } }
    else if (er) { const row = (await inventory()).find((r) => r.id === er); if (row) { await erase(row); draw(); } }
    else if (exp) exportAll(exp, SF);
  });
  on($('#mQ'), 'input', (e) => { q = e.target.value; list(); });
  on($('#mS'), 'change', (e) => { sort = e.target.value; list(); });
  on($('#add'), 'submit', async (e) => { e.preventDefault(); const m = $('#aM'); try { const r = await remember({ text: $('#aT').value, source: $('#aS').value, target: $('input[name=aW]:checked').value }); m.textContent = r.ok ? (r.where === 'local' ? 'запомнено локально' : 'записано на сервере') : (r.reason || 'не записано'); if (r.ok) { $('#aT').value = ''; draw(); } } catch (er) { m.textContent = 'не записано: ' + er.message; } });
  facts.bind(root, draw); on(window, 'nox:mem-changed', draw);
  await draw();
  charts().then((c) => { if (ac.signal.aborted || !root.isConnected) return c.dispose(); E = c; draw(); });
  serverFacts().then((s) => { SF = s; draw(); });
  return () => { ac.abort(); cy?.destroy(); E?.dispose(); };
}
