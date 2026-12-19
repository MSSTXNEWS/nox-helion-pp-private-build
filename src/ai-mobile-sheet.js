// NOX · точка монтирования мобильной AI-панели (≤600 px). Подключается из index.html (.patch).
// Голос — готовый src/voice (createVoice): PTT, VAD, STT, barge-in, Media Session, wake lock, хаптика.
// Добавлено здесь: ECO-гейт хаптики, STOP/barge-in тапом по орбу, события nox:voice-state и nox:voice-transcript.
// Текст распознанной речи уходит событием; эндпоинта отправки в чат в каноне нет, поэтому здесь ничего не отправляется.
import { mountAiPanel } from './ai-mobile-panel.js';
import { createVoice } from './voice/index.js';
import { ecoGatedNav, orbTapAction } from './voice-extras.js';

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

  fab.addEventListener('click', () => panel.open('half'));
  document.body.append(fab);
  document.addEventListener('click', onOrbClick, true);
  api = { fab, panel, voice };
  document.dispatchEvent(new CustomEvent('nox:ai-sheet-ready', { detail: { voice } }));
}

function unmount() {
  if (!api) return;
  document.removeEventListener('click', onOrbClick, true);
  api.voice.destroy();
  api.panel.destroy();
  api.fab.remove();
  api = null;
}

const sync = () => (mq.matches ? mount() : unmount());
mq.addEventListener('change', sync);
sync();
