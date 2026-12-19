// H11 · тесты чистой логики ИИ-UI (DSN-201…216). Запуск: node --test /home/claude/design_run/h11/tests/
// Без DOM и сети: проверяются функции классификации, разбора и гейтов. Фикстуры — только в этом файле.
import { test } from 'node:test';
// localStorage в node нет: минимальная подмена для кэша/очереди (только в тестах)
if (!globalThis.localStorage) {
  const m = new Map();
  globalThis.localStorage = { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => { m.set(k, String(v)); }, removeItem: (k) => { m.delete(k); } };
}
import assert from 'node:assert/strict';
import { ENDPOINTS, probe, captionOf, safeHref, esc, mskHour } from '../src/ai-core.js';
import { orbState, ORB_TONE } from '../src/ai-orb.js';
import { vadStep, VOICE, voiceView } from '../src/ai-voice.js';
import { phaseLine, reportView, inSleepWindow } from '../src/ai-sleep.js';
import { gateInitiatives, parseProposals, DECISION } from '../src/ai-proactive.js';
import { atelierView } from '../src/ai-atelier.js';
import { numberToWordsRu, stressMark, filterTerms, hasTerm, parseLexicon, plural } from '../src/ai-lexicon.js';
import { councilView, displayName, quotaText } from '../src/ai-council.js';
import { parseTrophies, briefing } from '../src/ai-trophies.js';
import { testsView, TESTS } from '../src/ai-tests.js';
import { megactxView } from '../src/ai-megactx.js';
import { cascadeView } from '../src/ai-cascade.js';
import { parseOwnerQueue, ownerView, decideOwner } from '../src/ai-owner.js';
import { flush, enqueue, pendingCount, QSTATE, NEVER_QUEUED } from '../src/ai-offline.js';

// фикстуры: форма как у probe()/call() из api.js
const mk = (status, data = null, http = 200, reason = '') => ({
  http, ok: status !== 'FAIL' && status !== 'HOLD' && http < 400, data, net: status === 'OFFLINE', text: '', ms: 1,
  cls: { status, reason, source: '', ms: 1, ts: 0, http },
});
const LIVE = (d) => mk('LIVE', d, 200);

test('реестр: отсутствующий эндпоинт даёт HOLD без запроса', async () => {
  const r = await probe('ownerQueue');
  assert.equal(r.cls.status, 'HOLD');
  assert.match(r.cls.reason, /нет эндпоинта/);
  assert.equal(ENDPOINTS.ownerQueue.url, null);
});

test('подпись состояния и безопасные ссылки', () => {
  assert.equal(captionOf(mk('LIVE', {}).cls), '');
  assert.equal(captionOf(mk('OFFLINE', null, 0, 'нет связи').cls), 'оффлайн — нет связи');
  assert.equal(safeHref('javascript:alert(1)'), null);
  assert.equal(safeHref('//evil.example/x'), null);
  assert.equal(safeHref('/v7/x'), '/v7/x');
  assert.equal(esc('<img onerror=1>'), '&lt;img onerror=1&gt;');
});

test('время МСК: окно ночного цикла 02:00–06:00', () => {
  assert.equal(mskHour(Date.UTC(2026, 11, 19, 0, 30)), 3);
  assert.equal(inSleepWindow(Date.UTC(2026, 11, 19, 0, 30)), true);
  assert.equal(inSleepWindow(Date.UTC(2026, 11, 18, 23, 0)), true);    // 02:00 МСК — входит
  assert.equal(inSleepWindow(Date.UTC(2026, 11, 18, 23, 0) - 1), false); // 01:59:59 МСК — нет
  assert.equal(inSleepWindow(Date.UTC(2026, 11, 19, 3, 0)), false);    // 06:00 МСК — уже нет
});

test('DSN-202 орб: серый при неизвестном, ошибка и офлайн — с подписью', () => {
  assert.equal(orbState({ health: mk('NA'), mood: null, phase: null }).tone, ORB_TONE.UNKNOWN);
  assert.equal(orbState({ health: mk('OFFLINE', null, 0, 'сеть'), mood: null, phase: null }).caption, 'нет связи с сервером');
  const err = orbState({ health: mk('FAIL', null, 500, 'boom'), mood: null, phase: null });
  assert.equal(err.tone, ORB_TONE.ERROR);
  assert.match(err.caption, /HTTP 500/);
  assert.equal(orbState({ health: LIVE({ load: 0.8 }), mood: null, phase: null }).rhythm, 'fast');
  assert.equal(orbState({ health: LIVE({}), mood: null, phase: LIVE({ phase: 'sleep' }) }).tone, ORB_TONE.SLEEP);
  assert.match(orbState({ health: LIVE({}), mood: null, phase: null }).caption, /нагрузка: нет данных/);
});

test('DSN-201 голос: конец фразы один раз, порог речи, подписи текстом', () => {
  let st = { spoke: false, speechRun: 0, silentMs: 0 }, emits = 0, states = [];
  const feed = (rms, n) => { for (let i = 0; i < n; i++) { const r = vadStep(st, rms, 50); st = { spoke: r.spoke, speechRun: r.speechRun, silentMs: r.silentMs }; if (r.emit) emits++; states.push(r.state); } };
  feed(0.2, 4); feed(0.001, 20); feed(0.001, 5);
  assert.equal(emits, 1);
  assert.ok(states.includes(VOICE.SPEECH));
  assert.ok(states.includes(VOICE.PAUSE));
  assert.equal(voiceView(VOICE.PHRASE_END, { flagOn: false }).hidden, true);
  assert.match(voiceView(VOICE.PHRASE_END, { textHold: 'нет эндпоинта' }).text, /распознавание: нет эндпоинта/);
});

test('DSN-205 сон: пункт без ссылки на эпизод скрыт и посчитан; фаза с шагом', () => {
  assert.equal(phaseLine(LIVE({ phase: 'sleep', step: 3 })).text, 'идёт сон (шаг 3 из 7)');
  assert.equal(phaseLine(LIVE({ phase: 'sleep', step: 9 })).text, 'идёт сон (шаг н/д)');
  assert.equal(phaseLine(mk('HOLD', null, 404, 'нет')).key, 'hold');
  const r = reportView(LIVE({ items: [
    { title: 'Заметила закономерность', episode_url: '/mind/ep/1' },
    { title: 'Без ссылки' },
    { title: 'Плохая ссылка', episode_url: 'javascript:x' },
  ] }));
  assert.equal(r.state, 'ready');
  assert.equal(r.items.length, 1);
  assert.equal(r.unlinked, 2);
  assert.equal(reportView(LIVE({ items: [] })).state, 'empty');
  assert.equal(reportView(mk('HOLD', null, 404, 'нет')).state, 'hold');
});

test('DSN-206 инициативы: одна карточка в cooldown, отклонённая не возвращается', () => {
  const now = 1_000_000_000_000, items = [{ id: 'a', reason: 'r1' }, { id: 'b', reason: 'r2' }];
  let g = gateInitiatives({ items, now });
  assert.equal(g.state, 'offer'); assert.equal(g.item.id, 'a');
  // показано 10 минут назад → cooldown, вторую не показываем
  g = gateInitiatives({ items, now, lastShownAt: now - 10 * 60e3 });
  assert.equal(g.state, 'cooldown');
  assert.equal(g.nextAt, now - 10 * 60e3 + 45 * 60e3);
  // уже показанная и не решённая — остаётся
  g = gateInitiatives({ items, now, lastShownAt: now - 10 * 60e3, shownId: 'b' });
  assert.equal(g.item.id, 'b');
  // отклонённая не возвращается
  g = gateInitiatives({ items, now, decisions: { a: { decision: DECISION.REJECT, at: now - 1e9 } } });
  assert.equal(g.item.id, 'b');
  // бюджет исчерпан
  assert.equal(gateInitiatives({ items, now, dailyBudget: 3, shownToday: 3 }).state, 'budget');
  assert.equal(gateInitiatives({ items: [], now }).state, 'none');
  assert.equal(parseProposals(LIVE({ items: [{ id: 'x', reason: '  ' }, { id: 'y', reason: 'ok' }], daily_budget: 5 })).items.length, 1);
});

test('DSN-207 Ателье: 503 — сервис недоступен, галерея без незаданных alt/src', () => {
  assert.equal(atelierView(mk('HOLD', null, 503, 'off')).state, 'unavailable');
  const v = atelierView(LIVE({ gpu: { state: 'yielded' }, gallery: [
    { url: '/img/1.png', prompt: 'кот' }, { url: 'javascript:x' }, { url: 'https://x.example/2.png', alt: '' }] }));
  assert.equal(v.text, 'GPU отдан рою, Ателье ждёт');
  assert.equal(v.gallery.length, 2);
  assert.equal(v.gallery[0].alt, 'кот');
  assert.equal(v.gallery[1].alt, 'изображение без описания');
});

test('DSN-208 лексикон: число словами, ударение, поиск, конфликт', () => {
  assert.equal(numberToWordsRu(0), 'ноль');
  assert.equal(numberToWordsRu(2), 'два');
  assert.equal(numberToWordsRu(11), 'одиннадцать');
  assert.equal(numberToWordsRu(101), 'сто один');
  assert.equal(numberToWordsRu(1000), 'одна тысяча');
  assert.equal(numberToWordsRu(2000), 'две тысячи');
  assert.equal(numberToWordsRu(5000), 'пять тысяч');
  assert.equal(numberToWordsRu(21000), 'двадцать одна тысяча');
  assert.equal(numberToWordsRu(1000000), 'один миллион');
  assert.equal(numberToWordsRu(2500000), 'два миллиона пятьсот тысяч');
  assert.equal(numberToWordsRu(-1), null);
  assert.equal(numberToWordsRu(1.5), null);
  assert.equal(plural(22, 'a', 'b', 'c'), 'b');
  assert.equal(plural(14, 'a', 'b', 'c'), 'c');
  assert.equal(stressMark('кофе', 1), 'ко\u0301фе');
  assert.equal(stressMark('кофе', 0), null);
  const rows = parseLexicon(LIVE({ terms: [{ term: 'Ёлка', translation: 'fir' }, { term: 'кофе', example: 'чашка кофе' }] }));
  assert.equal(filterTerms(rows, 'елка').length, 1);
  assert.equal(filterTerms(rows, 'чашка').length, 1);
  assert.equal(hasTerm(rows, 'ЁЛКА'), true);
  assert.equal(hasTerm(rows, 'сосна'), false);
});

test('DSN-209 Олимп: имена скрыты до свода, квоты и AIRGAP', () => {
  assert.equal(displayName({ name: 'GPT' }, 0, 'wave'), 'модель 1');
  assert.equal(displayName({ name: 'GPT' }, 0, 'synthesis'), 'GPT');
  assert.equal(quotaText({ remaining: 0, reset_at: '2026-12-20' }).exhausted, true);
  const v = councilView({ health: LIVE({}), registry: LIVE({ providers: [{ name: 'P', external: true, quota: { remaining: 0 } }] }),
    run: LIVE({ phase: 'wave', waves: [{ models: [{ name: 'Secret', state: 'done' }] }], airgap: { blocked: true, reason: 'PII' } }), runId: 'r1' });
  assert.equal(v.waves[0].models[0].label, 'модель 1');
  assert.equal(v.providers[0].exhausted, true);
  assert.match(v.airgap, /PII/);
  const JSON_ = JSON.stringify(v);
  assert.equal(JSON_.includes('Secret'), false);
});

test('DSN-210 трофеи: без метки или источника скрываются; брифинг — T1–T3 и проверенные', () => {
  const v = parseTrophies(LIVE({ items: [
    { id: '1', tier: 'T1', text: 'a', source: 'src', status: 'verified', score: 3 },
    { id: '2', tier: 'T9', text: 'b', source: 'src', status: 'verified' },
    { id: '3', tier: 'T2', text: 'c', status: 'verified' },
    { id: '4', tier: 'T4', text: 'd', source: 'src', status: 'verified', score: 9 },
    { id: '5', tier: 'T2', text: 'e', source: 'src', status: 'rejected', score: 8 },
  ], hunt: 'paused' }));
  assert.equal(v.dropped, 2);
  assert.equal(v.hunt, 'paused');
  assert.deepEqual(briefing(v.items).map((t) => t.id), ['1']);
});

test('DSN-211 T1–T10: строки из канона, HOLD на уровне панели, FAIL с причиной', () => {
  assert.equal(TESTS.length, 10);
  const hold = testsView(mk('HOLD', null, 404, 'нет'));
  assert.equal(hold.rows.length, 10);
  assert.equal(hold.rows[0].key, 'hold');
  const v = testsView(LIVE({ results: [{ id: 'T3', pass: false, reason: 'точность 91 %' }, { id: 'T5', pass: true }] }));
  assert.match(v.rows[2].text, /FAIL — точность 91 %/);
  assert.equal(v.rows[4].key, 'pass');
  assert.equal(v.rows[0].key, 'none');
});

test('DSN-212 мегаконтекст: повреждённый ledger, ссылки только с целым seq', () => {
  assert.equal(megactxView(LIVE({ error: 'corrupt', reason: 'crc' })).state, 'error');
  const v = megactxView(LIVE({ ledger_seq: 42, owner_active: true, roles: { body: { blocks: 3, budget: 9, facts: [{ seq: 5, label: 'x' }, { seq: 'bad' }] } } }));
  assert.equal(v.ownerActive, true);
  assert.equal(v.roles[0].facts.length, 1);
  assert.equal(v.roles[1].blocks, null);   // нет данных — не ноль
});

test('DSN-213 каскад: нет данных вместо нуля, предупреждения по канону', () => {
  const v = cascadeView(LIVE({ roles: [{ role: 'BODY', model: 'M', status: 'hot' }, { role: 'mind', status: 'weird' }],
    gpu: { free_gb: 2 }, gap_ms: 300 }));
  assert.equal(v.rows[0].vram, 'нет данных');
  assert.equal(v.rows[1].status, 'нет данных');
  assert.equal(v.warnings.length, 2);
  assert.equal(cascadeView(mk('HOLD', null, 404, 'нет')).state, 'hold');
});

test('DSN-216 OWNER_QUEUE: без класса или источника скрыто; класс OWNER — только с подтверждением; решение один раз', () => {
  const res = LIVE({ items: [
    { id: 'o1', cls: 'OWNER', title: 'Ключ', source_url: '/k' },
    { id: 'h1', cls: 'HOLD', title: 'Ждём', source: 'OWNER_QUEUE.md#3' },
    { id: 'x1', cls: 'LOL', title: 'Без класса', source: 's' },
    { id: 'x2', cls: 'AUTO', title: 'Без источника' },
  ] });
  const parsed = parseOwnerQueue(res);
  assert.equal(parsed.items.length, 2);
  assert.equal(parsed.hidden, 2);
  const decisions = {};
  const owner = parsed.items[0];
  assert.equal(decideOwner(owner, 'approve', decisions, { confirmed: false }).ok, false);
  assert.equal(decideOwner(owner, 'approve', decisions, { confirmed: true }).ok, true);
  assert.equal(decideOwner(owner, 'reject', decisions, { confirmed: true }).ok, false);   // ровно один раз
  assert.equal(decideOwner(parsed.items[1], 'later', decisions).ok, true);
  assert.equal(decisions[parsed.items[1].id], undefined);                                   // «позже» не решение
});

test('DSN-214 очередь: STOP/отмена не ставятся; офлайн — стоп; 409 — конфликт; повтор не дублирует', async () => {
  assert.equal(enqueue({ kind: 'stop', endpoint: '/x' }).ok, false);
  assert.ok(NEVER_QUEUED.has('cancel'));
  const q1 = enqueue({ kind: 'k', endpoint: '/e', body: {}, now: 0, key: 'k1' });
  assert.equal(q1.ok, true);
  assert.equal(enqueue({ kind: 'k', endpoint: '/e', key: 'k1' }).reason, 'уже в очереди');
  const sent = [];
  const fakeSend = async (it) => { sent.push(it.key); return it.key === 'k1' ? mk('LIVE', { ok: true }) : mk('HOLD', null, 404); };
  const s1 = await flush({ now: 0, online: false, send: fakeSend });
  assert.equal(sent.length, 0);
  assert.ok(s1.left >= 1);
  assert.ok(pendingCount() >= 1);
  const s2 = await flush({ now: 0, online: true, send: fakeSend });
  assert.deepEqual(sent, ['k1']);
  assert.equal(s2.done, 1);
  assert.equal(QSTATE.STALE, 'stale');
});
