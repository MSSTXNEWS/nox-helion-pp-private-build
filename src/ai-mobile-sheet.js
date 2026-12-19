/* NOX · мобильная AI-панель (≤600px): кнопка «ИИ» над нижней панелью + нижний лист (peek/half/full) с голосовым слоем src/voice (createVoice).
   Лист/жесты — из H-M2 (ai-mobile-panel.js); голос — единый модуль src/voice (PTT, VAD vad-web 0.0.31, HOLD при отсутствии эндпоинтов), дублей нет. */
import { mountAiPanel } from './ai-mobile-panel.js';
const mq = matchMedia('(max-width: 600px)');
let api = null;
function mount() {
  if (api) return;
  const fab = document.createElement('button');
  fab.type = 'button'; fab.className = 'nx-ai-fab'; fab.setAttribute('aria-label', 'Открыть ИИ-панель'); fab.setAttribute('aria-expanded', 'false'); fab.textContent = 'ИИ';
  const panel = mountAiPanel(document, { title: 'ИИ-панель', onState: (s) => fab.setAttribute('aria-expanded', String(s !== 'closed')) });
  const body = panel.element.querySelector('.aip__body');
  const root = document.createElement('div'); root.className = 'nx-voice-host'; body.append(root);
  fab.addEventListener('click', () => { panel.open('half'); startVoice(); });
  document.body.append(fab);
  api = { fab, panel, root, voice: null, loading: false };
}
async function startVoice() {
  if (!api || api.voice || api.loading) return; api.loading = true;
  try {
    if (!document.querySelector('link[data-voice-css]')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = './src/voice/voice.css'; l.dataset.voiceCss = '1'; document.head.append(l); }
    const m = await import('./voice/index.js');
    api.voice = m.createVoice({ root: api.root, onTranscript: (t) => document.dispatchEvent(new CustomEvent('nox:voice-phrase', { detail: t })) });
  } catch (e) { api.root.textContent = 'Голос: модуль не загрузился — ' + e.message; }
  finally { if (api) api.loading = false; }
}
function unmount() { if (!api) return; api.voice?.destroy?.(); api.panel.destroy(); api.fab.remove(); api = null; }
const sync = () => (mq.matches ? mount() : unmount());
mq.addEventListener('change', sync); sync();
