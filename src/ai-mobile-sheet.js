// NOX · точка монтирования мобильной AI-панели (≤600 px). Подключается из index.html (.patch).
// Голос — готовый src/voice (createVoice): PTT, VAD, STT, barge-in, Media Session, wake lock, хаптика.
// Добавлено здесь: ECO-гейт хаптики, STOP/barge-in тапом по орбу, события nox:voice-state и nox:voice-transcript.
// Текст распознанной речи уходит событием; эндпоинта отправки в чат в каноне нет, поэтому здесь ничего не отправляется.
import { mountAiPanel } from './ai-mobile-panel.js';
import { call } from './api.js';
import { createVoice } from './voice/index.js';
import { ecoGatedNav, orbTapAction, attachListenButton } from './voice-extras.js';

const mq = matchMedia('(max-width: 600px)');
let api = null;

function ensureVoiceCss() {
  if (document.querySelector('link[data-voice-css]')) return;
  const l = document.createElement('link');
  l.rel = 'stylesheet';
  l.href = './src/voice/voice.css';
  l.dataset.voiceCss = '1';
  document.head.append(l);
}

function onOrbClick(e) {
  if (!api || !e.target?.closest?.('nox-orb')) return;
  if (orbTapAction(api.voice.getState().phase) === 'stop') api.voice.stopAll();
}

/* Тап по орбу навигации: идёт запись/озвучка → STOP; иначе открыть лист ИИ (единый голосовой путь). */
function onToggle() {
  if (!api) return;
  const ph = api.voice.getState().phase;
  if (orbTapAction(ph) === 'stop') api.voice.stopAll(); else api.panel.open('half');
}

function mount() {
  if (api) return;
  ensureVoiceCss();
  const fab = document.createElement('button');
  fab.type = 'button';
  fab.className = 'nx-ai-fab';
  fab.setAttribute('aria-label', 'Открыть ИИ-панель');
  fab.setAttribute('aria-expanded', 'false');
  fab.textContent = 'ИИ';

  const panel = mountAiPanel(document, {
    title: 'ИИ-панель',
    onState: (s) => fab.setAttribute('aria-expanded', String(s !== 'closed')),
  });
  const body = panel.element.querySelector('.aip__body');
  const voiceRoot = document.createElement('div');
  voiceRoot.className = 'nx-voice-host';
  body.append(voiceRoot);

  const voice = createVoice({
    root: voiceRoot,
    nav: ecoGatedNav(navigator),
    onStateChange: (s) => document.dispatchEvent(new CustomEvent('nox:voice-state', { detail: s })),
    onTranscript: (text) => document.dispatchEvent(new CustomEvent('nox:voice-transcript', { detail: { text } })),
  });

  /* «Слушать» (MOB-122): озвучка текста последнего ответа ассистента из nox-chat (решение 17); нет ответа → кнопка отключена */
  const listen = document.createElement('button');
  listen.type = 'button'; listen.className = 'nx-listen';
  body.append(listen);
  const lastReply = () => { const m = [...(document.querySelector('nox-chat')?.msgs || [])].reverse().find((x) => x.role === 'assistant' && !x.pending && x.content); return m ? String(m.content).replace(/[`*_#>]+/g, '').slice(0, 4000) : ''; };
  const detachListen = attachListenButton(listen, { getText: lastReply, voice });
  const repaint = () => document.dispatchEvent(new CustomEvent('nox:voice-state', { detail: voice.getState() }));
  document.addEventListener('nox:busy', repaint);
  /* статус голоса сервера K1: GET /v7/voice/status (TTS-движки, Smart Turn); нет ответа → честное «нет данных» */
  const vstat = document.createElement('p'); vstat.className = 'nx-vstat ph-dim'; vstat.setAttribute('role', 'status'); vstat.textContent = 'Статус голоса сервера: проверяем…';
  body.append(vstat);
  const loadVs = async () => {
    const r = await call('/v7/voice/status', { timeout: 6000 });
    if (r.cls?.status !== 'LIVE') { vstat.textContent = 'Голос сервера: нет данных (' + (r.cls?.reason || r.cls?.status || 'нет ответа') + ')'; return; }
    const d = r.data || {}, t = d.tts ?? d.tts_engines, list = Array.isArray(t) ? t.map((x) => (typeof x === 'string' ? x : x?.name)).filter(Boolean) : [];
    vstat.textContent = (list.length ? 'TTS: ' + list.join(', ') : 'TTS: нет данных') + ' · Smart Turn: ' + (d.smart_turn != null ? (d.smart_turn ? 'вкл' : 'выкл') : 'нет данных');
  };
  fab.addEventListener('click', () => { panel.open('half'); loadVs(); });
  document.body.append(fab);
  document.addEventListener('click', onOrbClick, true);
  document.addEventListener('nox:ai-sheet-toggle', onToggle);
  api = { fab, panel, voice, detachListen };
  document.dispatchEvent(new CustomEvent('nox:ai-sheet-ready', { detail: { voice } }));
}

function unmount() {
  if (!api) return;
  document.removeEventListener('click', onOrbClick, true);
  document.removeEventListener('nox:ai-sheet-toggle', onToggle);
  api.detachListen?.();
  api.voice.destroy();
  api.panel.destroy();
  api.fab.remove();
  api = null;
}

const sync = () => (mq.matches ? mount() : unmount());
mq.addEventListener('change', sync);
sync();
