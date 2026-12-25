/* W8-19: #/skills — реестр навыков (SkillCards): название · параметры ввода · шаги · критерий · провенанс. Dexie 'nox-p1b'.
   Запуск ТОЛЬКО формирует ход (черновик композера) — ничего не исполняется «в мире». Серверное исполнение/автоподбор (ToolGrant, SELF-03) = HOLD. */
import * as tb from '../kits/tb.js';
import { NoxConsent } from '../components/nox-consent.js';
import { pdb1, rid, LSj, undo10, esc, fmtT, dl, toChat } from './db.js';
import { STARTER } from '../p5/starter-skills.js';   /* P5: галерея готовых навыков */
const SK = (s) => {
  if (!s || typeof s !== 'object') return 'не объект';
  if (typeof s.name !== 'string' || !s.name.trim() || s.name.length > 120) return 'нет названия';
  if (typeof s.criterion !== 'string' || !s.criterion.trim()) return 'нет критерия (навык без критерия не принимается)';
  if (typeof s.template !== 'string' || !s.template.trim() || s.template.length > 8000) return 'нет шаблона хода';
  if (!Array.isArray(s.inputs) || s.inputs.length > 12 || s.inputs.some((i) => !i || !/^[a-zа-я_0-9]{1,24}$/i.test(i.k || ''))) return 'неверные параметры ввода';
  if (!Array.isArray(s.steps) || s.steps.length > 20 || s.steps.some((x) => typeof x !== 'string')) return 'неверные шаги';
  return '';
};
async function migrate() {
  const tpl = LSj('nox.chat.tpl', []), done = new Set(LSj('nox.skills.migrated', []));
  const fresh = tpl.filter((t) => t && t.text && !done.has(t.id)); if (!fresh.length) return 0;
  await pdb1.skills.bulkPut(fresh.map((t) => ({ id: rid(), name: String(t.text).split('\n')[0].slice(0, 60), template: t.text, inputs: [], steps: ['Подставить текст заготовки в ввод'], criterion: 'Проверяет владелец вручную (заготовка перенесена без критерия)', prov: { src: 'заготовка чата', ref: t.id, ts: Date.now() }, ts: Date.now(), pinned: !!t.pinned })));
  localStorage.setItem('nox.skills.migrated', JSON.stringify([...done, ...fresh.map((t) => t.id)])); return fresh.length;   // исходные «Заготовки» остаются на месте — без потерь
}
export async function mount(el) {
  const ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }); let editing = null, running = null;
  el.innerHTML = '<div class="page"><div class="cb"></div></div>'; const cb = el.querySelector('.cb'); await tb.ready(cb);
  const mig = await migrate();
  async function draw(msg = '') {
    const L = (await pdb1.skills.orderBy('ts').reverse().toArray()).sort((a, b) => (b.pinned | 0) - (a.pinned | 0));
    const form = editing ? `<div class="card mb-3"><div class="card-body"><h3 class="h4">${editing.id ? 'Изменить навык' : 'Новый навык'}</h3>
      <div class="row g-2"><div class="col-md-6"><label class="form-label" for="kN">Название</label><input class="form-control" id="kN" maxlength="120" value="${esc(editing.name || '')}"></div>
      <div class="col-md-6"><label class="form-label" for="kI">Параметры ввода (через запятую, латиницей/кириллицей)</label><input class="form-control" id="kI" placeholder="тема, аудитория" value="${esc((editing.inputs || []).map((i) => i.k).join(', '))}"></div>
      <div class="col-12"><label class="form-label" for="kT">Шаблон хода — параметры как {тема}</label><textarea class="form-control" id="kT" rows="4">${esc(editing.template || '')}</textarea></div>
      <div class="col-md-6"><label class="form-label" for="kS">Шаги (по одному в строке)</label><textarea class="form-control" id="kS" rows="3">${esc((editing.steps || []).join('\n'))}</textarea></div>
      <div class="col-md-6"><label class="form-label" for="kC">Критерий готовности (обязателен)</label><textarea class="form-control" id="kC" rows="3" placeholder="по чему понять, что ответ годится">${esc(editing.criterion || '')}</textarea></div></div>
      <div class="btn-list mt-3"><button class="btn btn-primary" id="kSave">Сохранить</button><button class="btn" id="kCancel">Отмена</button><span class="small text-danger" id="kErr" role="alert"></span></div></div></div>` : '';
    const run = running ? `<div class="card mb-3 border-info"><div class="card-body"><h3 class="h4">Запуск: ${esc(running.name)}</h3><p class="small text-secondary">Навык будет запущен как ХОД — подставится в ввод чата, ничего не исполняется автономно.</p>
      ${running.inputs.map((i) => `<label class="form-label" for="rp-${esc(i.k)}">${esc(i.k)}</label><input class="form-control mb-2" id="rp-${esc(i.k)}" data-rp="${esc(i.k)}">`).join('')}
      <div class="btn-list"><button class="btn btn-primary" id="kGo">В ввод чата</button><button class="btn" id="kRX">Отмена</button></div></div></div>` : '';
    cb.innerHTML = tb.header('Навыки', 'SkillCards · реестр · локально', `<div class="btn-list"><button class="btn btn-primary" id="kNew">Новый навык</button><button class="btn" id="kExp">Экспорт JSON</button><label class="btn mb-0" for="kImp">Импорт…</label><input type="file" id="kImp" accept="application/json" hidden></div>`)
      + `<div class="page-body mt-0"><div class="container-xl"><p class="small text-secondary" role="status">${esc(msg || (mig ? `Перенесено заготовок чата: ${mig} (исходные остаются). ` : ''))}</p>${form}${run}
      ${(() => { const have = new Set(L.map((x) => x.name)), left = STARTER.filter((x) => !have.has(x.name)); return left.length ? `<section aria-labelledby="p5G"><h3 class="h4" id="p5G">Готовые навыки · стартовый набор (${left.length})</h3><div class="p5-gal">${left.map((x) => `<div class="p5-sk"><b>${esc(x.name)}</b><p>${esc(x.d)}</p><small>ввод: ${x.inputs.map((i) => esc(i.k)).join(', ')}</small><button type="button" class="p5-add" data-add="${STARTER.indexOf(x)}">Добавить в реестр</button></div>`).join('')}</div></section>` : ''; })()}
      ${L.length > 3 ? '<label class="visually-hidden" for="p5Q">Поиск по навыкам</label><input type="search" class="p5-q" id="p5Q" placeholder="Поиск по навыкам">' : ''}
      ${L.length ? tb.grid(L.map((s) => tb.card(s.name, `${s.prov?.src || 'вручную'} · ${fmtT(s.ts)}`, `<p class="small mb-2"><b>Критерий:</b> ${esc(s.criterion)}</p>${s.inputs.length ? `<p class="small mb-1"><b>Ввод:</b> ${s.inputs.map((i) => esc(i.k)).join(', ')}</p>` : ''}<ol class="small ps-3 mb-2">${s.steps.map((x) => `<li>${esc(x)}</li>`).join('')}</ol><pre class="small p-2 mb-2" style="white-space:pre-wrap;background:var(--tblr-bg-surface-secondary,#0003)">${esc(s.template.slice(0, 220))}${s.template.length > 220 ? '…' : ''}</pre>
        <div class="btn-list"><button class="btn btn-sm btn-primary" data-run="${s.id}">Запустить</button><button class="btn btn-sm" data-ed="${s.id}">Изменить</button><button class="btn btn-sm" data-pin="${s.id}" aria-pressed="${!!s.pinned}">${s.pinned ? 'Открепить' : 'Закрепить'}</button><button class="btn btn-sm btn-outline-danger" data-del="${s.id}">Удалить</button></div>`))) : tb.empty('Навыков пока нет', 'Создайте навык или перенесите заготовки чата — они переносятся автоматически при первом открытии.', '')}
      <div class="mt-4">${tb.card('Серверное исполнение и автоподбор', 'HOLD', `<p class="small mb-2"><nox-state status="HOLD" reason="нет tool_registry / ToolGrant на сервере; рост навыков только через приёмку (CAN-SELF-03)" compact></nox-state></p><p class="small text-secondary mb-0">Что работает сейчас: реестр, параметры, запуск как ход, импорт/экспорт. Чего нет: автоматический выбор навыка, вызов инструментов, «выполнено».</p>`)}</div></div></div>`;
  }
  on(cb, 'click', async (e) => {
    const T = (s) => e.target.closest(s), id = (k) => T(`[data-${k}]`)?.dataset[k];
    if (T('#kNew')) { editing = { inputs: [], steps: [] }; running = null; draw(); }
    else if (T('#kCancel')) { editing = null; draw(); }
    else if (T('[data-add]')) { const x = STARTER[+T('[data-add]').dataset.add]; const { d: _d, ...r } = x; await pdb1.skills.put({ ...r, id: rid(), ts: Date.now(), prov: { src: 'стартовый набор', ts: Date.now() } }); draw('Навык добавлен: ' + x.name); }
    else if (id('ed')) { editing = await pdb1.skills.get(id('ed')); running = null; draw(); }
    else if (T('#kSave')) {
      const g = (s) => cb.querySelector(s).value, s = { ...editing, name: g('#kN').trim(), template: g('#kT'), criterion: g('#kC').trim(), steps: g('#kS').split('\n').map((x) => x.trim()).filter(Boolean), inputs: g('#kI').split(',').map((x) => x.trim()).filter(Boolean).map((k) => ({ k })), ts: Date.now() };
      const err = SK(s); if (err) { cb.querySelector('#kErr').textContent = err; return; } if (!s.id) { s.id = rid(); s.prov = { src: 'вручную', ts: Date.now() }; } await pdb1.skills.put(s); editing = null; draw('Навык сохранён.');
    } else if (id('run')) { const s = await pdb1.skills.get(id('run')); if (!s.inputs.length) return toChat(s.template); running = s; editing = null; draw(); }
    else if (T('#kRX')) { running = null; draw(); }
    else if (T('#kGo')) { let t = running.template; cb.querySelectorAll('[data-rp]').forEach((i) => { t = t.split('{' + i.dataset.rp + '}').join(i.value); }); toChat(t); }
    else if (id('pin')) { const s = await pdb1.skills.get(id('pin')); await pdb1.skills.update(s.id, { pinned: !s.pinned }); draw(); }
    else if (id('del')) { const s = await pdb1.skills.get(id('del')); await pdb1.skills.delete(s.id); draw(); undo10('Навык удалён', async () => { await pdb1.skills.put(s); draw(); }); }
    else if (T('#kExp')) dl('nox-skills.json', JSON.stringify({ format: 'nox-skills', v: 1, items: (await pdb1.skills.toArray()).map(({ id: _i, ...r }) => r) }, null, 1));
  });
  on(cb, 'input', (e) => { if (e.target.id !== 'p5Q') return; const q = e.target.value.toLowerCase(); cb.querySelectorAll('.card').forEach((c) => { if (c.querySelector('[data-run]')) c.parentElement.hidden = !!q && !c.textContent.toLowerCase().includes(q); }); });
  on(cb, 'change', async (e) => {
    if (e.target.id !== 'kImp' || !e.target.files[0]) return; const f = e.target.files[0]; e.target.value = '';
    if (f.size > 2e6) return draw('Импорт отклонён: файл больше 2 МБ');
    let o; try { o = JSON.parse(await f.text()); } catch { return draw('Импорт отклонён: не JSON'); }
    if (o?.format !== 'nox-skills' || o.v !== 1 || !Array.isArray(o.items) || o.items.length > 200) return draw('Импорт отклонён: не файл навыков NOX (format/v/items)');
    const bad = o.items.map((s, i) => [i, SK(s)]).find(([, r]) => r); if (bad) return draw(`Импорт отклонён: навык №${bad[0] + 1} — ${bad[1]}`);
    const r = await NoxConsent.ask({ category: 'other', title: 'Импорт навыков', preview: `Файл: ${f.name}\nНавыков: ${o.items.length}\n${o.items.slice(0, 8).map((s) => '• ' + s.name).join('\n')}\n\nНавыки только добавляются в реестр этого браузера и ничего не исполняют.`, execute: async () => { await pdb1.skills.bulkPut(o.items.map((s) => ({ name: s.name.trim(), template: s.template, criterion: s.criterion.trim(), steps: s.steps, inputs: s.inputs.map((i) => ({ k: i.k })), id: rid(), ts: Date.now(), prov: { src: 'импорт ' + f.name, ts: Date.now() } }))); return { receipt: 'импортировано ' + o.items.length }; } });
    draw(r?.executed ? `Импортировано: ${o.items.length}` : 'Импорт отменён.');
  });
  draw(); return () => ac.abort();
}
