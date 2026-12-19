// Логические тесты чистых функций голосового слоя. Запуск: node --test tests/
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  PHASE, initialVoiceState, voiceReducer, rmsOf, levelFromRms, concatFloat32, resampleLinear,
  encodeWav, formatDuration, checkVadVersion, classifyMicError, errorText, shouldCancelBySwipe,
  pttKeyAction, hapticPattern, isIOS, isStandaloneIOS, endpointDecision,
} from '../../src/voice/pure.js';
import { VOICE_CFG } from '../../src/voice/config.js';

const run = (evs, s = initialVoiceState()) => evs.reduce((acc, ev) => voiceReducer(acc, ev), s);

test('PTT: нажатие → запрос → готово → запись → отпускание → обработка → готово', () => {
  let s = run([{ type: 'press' }]);
  assert.equal(s.phase, PHASE.REQUESTING);
  assert.equal(s.held, true);
  s = voiceReducer(s, { type: 'ready' });
  assert.equal(s.phase, PHASE.LISTENING);
  s = voiceReducer(s, { type: 'release' });
  assert.equal(s.phase, PHASE.PROCESSING);
  assert.equal(s.held, false);
  s = voiceReducer(s, { type: 'done' });
  assert.equal(s.phase, PHASE.IDLE);
});

test('PTT: отпустили до готовности микрофона → после ready остаёмся в IDLE, без записи', () => {
  let s = run([{ type: 'press' }, { type: 'release' }, { type: 'ready' }]);
  assert.equal(s.phase, PHASE.IDLE);
});

test('свайп-отмена во время записи → IDLE без обработки', () => {
  const s = run([{ type: 'press' }, { type: 'ready' }, { type: 'cancel' }]);
  assert.equal(s.phase, PHASE.IDLE);
  assert.equal(s.held, false);
});

test('короткая запись → discard → IDLE', () => {
  const s = run([{ type: 'press' }, { type: 'ready' }, { type: 'release' }, { type: 'discard' }]);
  assert.equal(s.phase, PHASE.IDLE);
});

test('отказ в микрофоне → ERROR с кодом, держание сброшено', () => {
  const s = run([{ type: 'press' }, { type: 'mic_error', code: 'denied' }]);
  assert.equal(s.phase, PHASE.ERROR);
  assert.equal(s.error, 'denied');
  assert.equal(s.held, false);
  // после ошибки можно снова нажать
  assert.equal(voiceReducer(s, { type: 'press' }).phase, PHASE.REQUESTING);
});

test('HOLD: эндпоинта нет → HOLD с причиной, затем новое нажатие допустимо', () => {
  const s = run([{ type: 'press' }, { type: 'ready' }, { type: 'release' }, { type: 'hold', reason: 'эндпоинт не найден' }]);
  assert.equal(s.phase, PHASE.HOLD);
  assert.equal(s.reason, 'эндпоинт не найден');
  assert.equal(voiceReducer(s, { type: 'press' }).phase, PHASE.REQUESTING);
});

test('fail от сервера → ERROR с текстом причины', () => {
  const s = run([{ type: 'press' }, { type: 'ready' }, { type: 'release' }, { type: 'fail', reason: 'HTTP 500' }]);
  assert.equal(s.phase, PHASE.ERROR);
  assert.equal(s.error, 'fail');
  assert.equal(s.reason, 'HTTP 500');
});

test('barge-in: нажатие во время озвучки переводит из SPEAKING в REQUESTING', () => {
  const s = run([{ type: 'speak_start' }, { type: 'press' }]);
  assert.equal(s.phase, PHASE.REQUESTING);
});

test('speak_end не сбивает другое состояние', () => {
  const s = run([{ type: 'press' }, { type: 'speak_end' }]);
  assert.equal(s.phase, PHASE.REQUESTING);
});

test('свободная речь: VAD-цикл вкл → начало → конец → обработка → готово', () => {
  let s = run([{ type: 'handsfree', on: true }]);
  assert.equal(s.handsFree, true);
  assert.equal(s.phase, PHASE.IDLE);
  s = voiceReducer(s, { type: 'vad_start' });
  assert.equal(s.phase, PHASE.LISTENING);
  s = voiceReducer(s, { type: 'vad_end' });
  assert.equal(s.phase, PHASE.PROCESSING);
  s = voiceReducer(s, { type: 'done' });
  assert.equal(s.phase, PHASE.IDLE);
  assert.equal(s.handsFree, true);
});

test('свободная речь: ложное срабатывание VAD (misfire) → IDLE', () => {
  const s = run([{ type: 'handsfree', on: true }, { type: 'vad_start' }, { type: 'vad_misfire' }]);
  assert.equal(s.phase, PHASE.IDLE);
});

test('vad_start без включённой свободной речи игнорируется', () => {
  const s = voiceReducer(initialVoiceState(), { type: 'vad_start' });
  assert.equal(s.phase, PHASE.IDLE);
});

test('ошибка VAD отключает свободную речь, PTT остаётся рабочим через ERROR→press', () => {
  let s = run([{ type: 'handsfree', on: true }, { type: 'vad_error', reason: 'версия' }]);
  assert.equal(s.handsFree, false);
  assert.equal(s.phase, PHASE.ERROR);
  assert.equal(s.error, 'vad');
  assert.equal(voiceReducer(s, { type: 'press' }).phase, PHASE.REQUESTING);
});

test('STOP из любого состояния → полностью сброшено', () => {
  const states = [
    run([{ type: 'press' }, { type: 'ready' }]),
    run([{ type: 'speak_start' }]),
    run([{ type: 'handsfree', on: true }, { type: 'vad_start' }]),
    run([{ type: 'hold', reason: 'x' }]),
  ];
  for (const st of states) {
    assert.deepEqual(voiceReducer(st, { type: 'stop' }), initialVoiceState());
  }
});

test('rmsOf: пустой массив → 0; синус amplitude 1 ≈ 1/√2', () => {
  assert.equal(rmsOf([]), 0);
  assert.equal(rmsOf(new Float32Array([1, -1, 1, -1])), 1);
  const n = 1000;
  const sine = new Float32Array(n).map((_, i) => Math.sin((2 * Math.PI * 10 * i) / n));
  assert.ok(Math.abs(rmsOf(sine) - Math.SQRT1_2) < 0.01);
});

test('levelFromRms: 0 → 0; 1 (0 дБ) → 1; −60 дБ → 0; монотонность', () => {
  assert.equal(levelFromRms(0), 0);
  assert.equal(levelFromRms(-1), 0);
  assert.equal(levelFromRms(1), 1);
  assert.equal(levelFromRms(10), 1);
  assert.ok(Math.abs(levelFromRms(0.001)) < 1e-9);   // −60 дБ
  assert.ok(levelFromRms(0.1) < levelFromRms(0.3));
  assert.ok(levelFromRms(0.3) < levelFromRms(0.9));
});

test('concatFloat32 сохраняет порядок и длину', () => {
  const out = concatFloat32([new Float32Array([1, 2]), new Float32Array([]), new Float32Array([3])]);
  assert.deepEqual(Array.from(out), [1, 2, 3]);
});

test('resampleLinear: одинаковая частота — копия; 32 кГц→16 кГц — половина длины', () => {
  const src = new Float32Array([0, 1, 2, 3]);
  const same = resampleLinear(src, 16000, 16000);
  assert.deepEqual(Array.from(same), [0, 1, 2, 3]);
  assert.notEqual(same, src);
  const half = resampleLinear(src, 32000, 16000);
  assert.equal(half.length, 2);
  assert.equal(half[0], 0);
  assert.equal(half[1], 2);
});

test('resampleLinear: интерполяция между отсчётами (8→16 кГц)', () => {
  const out = resampleLinear(new Float32Array([0, 1]), 8000, 16000);
  assert.equal(out.length, 4);
  assert.equal(out[0], 0);
  assert.ok(Math.abs(out[1] - 0.5) < 1e-6);
  assert.equal(out[2], 1);
});

test('encodeWav: заголовок RIFF/WAVE, PCM16 моно, корректная длина и значения', () => {
  const samples = new Float32Array([0, 1, -1, 0.5]);
  const buf = encodeWav(samples, 16000);
  assert.equal(buf.byteLength, 44 + samples.length * 2);
  const v = new DataView(buf);
  const tag = (o) => String.fromCharCode(v.getUint8(o), v.getUint8(o + 1), v.getUint8(o + 2), v.getUint8(o + 3));
  assert.equal(tag(0), 'RIFF');
  assert.equal(tag(8), 'WAVE');
  assert.equal(tag(12), 'fmt ');
  assert.equal(tag(36), 'data');
  assert.equal(v.getUint16(22, true), 1);          // моно
  assert.equal(v.getUint32(24, true), 16000);      // частота
  assert.equal(v.getUint16(34, true), 16);         // бит
  assert.equal(v.getUint32(40, true), samples.length * 2);
  assert.equal(v.getInt16(44, true), 0);
  assert.equal(v.getInt16(46, true), 32767);
  assert.equal(v.getInt16(48, true), -32768);
  assert.equal(v.getInt16(50, true), 16383);       // 0.5 * 32767 = 16383.5 → усечение ToInt16
});

test('encodeWav: выходы за [-1,1] зажимаются', () => {
  const v = new DataView(encodeWav(new Float32Array([5, -5]), 8000));
  assert.equal(v.getInt16(44, true), 32767);
  assert.equal(v.getInt16(46, true), -32768);
});

test('formatDuration: мм:сс', () => {
  assert.equal(formatDuration(0), '00:00');
  assert.equal(formatDuration(61999), '01:01');
  assert.equal(formatDuration(-5), '00:00');
});

test('checkVadVersion: канон 0.0.31 — совпадение принимается, 0.0.22 отклоняется', () => {
  assert.equal(VOICE_CFG.VAD_VERSION, '0.0.31');
  assert.deepEqual(checkVadVersion('0.0.31', '0.0.31'), { ok: true, reason: '' });
  assert.deepEqual(checkVadVersion(' 0.0.31 ', '0.0.31').ok, true);
  const bad = checkVadVersion('0.0.22', '0.0.31');
  assert.equal(bad.ok, false);
  assert.match(bad.reason, /0\.0\.22.*0\.0\.31/);
  assert.equal(checkVadVersion(undefined, '0.0.31').ok, false);
  assert.equal(checkVadVersion('', '0.0.31').ok, false);
});

test('classifyMicError: соответствие DOMException-именам', () => {
  assert.equal(classifyMicError({ name: 'NotAllowedError' }), 'denied');
  assert.equal(classifyMicError('NotFoundError'), 'no_device');
  assert.equal(classifyMicError('NotReadableError'), 'busy');
  assert.equal(classifyMicError('SecurityError'), 'insecure');
  assert.equal(classifyMicError('OverconstrainedError'), 'constraints');
  assert.equal(classifyMicError('TypeError'), 'unsupported');
  assert.equal(classifyMicError({ name: 'Что-то другое' }), 'unknown');
  assert.equal(classifyMicError(undefined), 'unknown');
});

test('errorText: iOS standalone добавляет подсказку только для denied', () => {
  const plain = errorText('denied');
  const ios = errorText('denied', { standaloneIOS: true });
  assert.ok(ios.startsWith(plain));
  assert.ok(ios.length > plain.length);
  assert.equal(errorText('busy', { standaloneIOS: true }), errorText('busy'));
  assert.ok(errorText('no-such-code').length > 0);
});

test('shouldCancelBySwipe: только свайп влево на порог и дальше', () => {
  assert.equal(shouldCancelBySwipe(-64, 64), true);
  assert.equal(shouldCancelBySwipe(-63, 64), false);
  assert.equal(shouldCancelBySwipe(+200, 64), false);
  assert.equal(shouldCancelBySwipe(-100, 64), true);
});

test('pttKeyAction: Space/Enter — press и release, повтор и прочие клавиши игнорируются', () => {
  assert.equal(pttKeyAction({ type: 'keydown', key: ' ', repeat: false }), 'press');
  assert.equal(pttKeyAction({ type: 'keydown', key: 'Enter', repeat: false }), 'press');
  assert.equal(pttKeyAction({ type: 'keydown', key: ' ', repeat: true }), null);
  assert.equal(pttKeyAction({ type: 'keyup', key: ' ' }), 'release');
  assert.equal(pttKeyAction({ type: 'keydown', key: 'a', repeat: false }), null);
  assert.equal(pttKeyAction(null), null);
});

test('hapticPattern: известные виды; неизвестный → null; копия массива', () => {
  assert.deepEqual(hapticPattern('cancel'), [20, 40, 20]);
  assert.equal(hapticPattern('nope'), null);
  const p = hapticPattern('start');
  p.push(999);
  assert.deepEqual(hapticPattern('start'), [15]);
});

test('isIOS / isStandaloneIOS: iPhone, iPadOS-desktop, Android — разделяются', () => {
  assert.equal(isIOS('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)'), true);
  assert.equal(isIOS('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)', 5), true);
  assert.equal(isIOS('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)', 0), false);
  assert.equal(isIOS('Mozilla/5.0 (Linux; Android 14)', 5), false);
  assert.equal(isStandaloneIOS({ ua: 'iPhone', navigatorStandalone: true }), true);
  assert.equal(isStandaloneIOS({ ua: 'iPhone', displayStandalone: true }), true);
  assert.equal(isStandaloneIOS({ ua: 'iPhone' }), false);
  assert.equal(isStandaloneIOS({ ua: 'Linux; Android', displayStandalone: true }), false);
});

test('endpointDecision: каждый статус api.js имеет явное решение UI', () => {
  assert.equal(endpointDecision('LIVE').kind, 'ok');
  assert.equal(endpointDecision('HOLD').kind, 'hold');
  assert.equal(endpointDecision('OFFLINE').kind, 'offline');
  assert.equal(endpointDecision('FAIL').kind, 'fail');
  assert.equal(endpointDecision('NA').kind, 'empty');
  assert.equal(endpointDecision('???').kind, 'fail');
});
