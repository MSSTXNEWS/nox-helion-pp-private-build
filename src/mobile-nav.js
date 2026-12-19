/* NOX · мобильная навигация C (H22, волна 2): нижняя панель «2 пункта · орб · 2 пункта · ЕЩЁ» (только ≤600px).
   Орб: тап = голос (только при согласии) или фокус на ввод; тап во время записи = STOP (MOB-123);
   удержание 350 мс = радиал CORE8 (MOB-108); CORE8 также доступен кнопкой в листе «ЕЩЁ» (альтернатива жесту).
   Лист «ЕЩЁ»: ручка → свайп вниз закрывает, свайп вверх раскрывает (peek / half / full, MOB-109).
   visualViewport: клавиатура открыта → нижняя панель скрыта, поле ввода в видимой зоне (MOB-103/114).
   Голос: Web Speech API (ru-RU). Аудио уходит в сервис распознавания браузера, поэтому включается только по явному согласию (MOB-136). */
import { ROUTES } from './routes.js';

const LEFT = ['home', 'chat'];
const RIGHT = ['photo', 'ai'];
const CORE8 = ['chat', 'consilium', 'constructor', 'market', 'widgets', 'memory', 'scene', 'status'];
const CONSENT_KEY = 'nox.voice.consent';
const HAPTIC_KEY = 'nox.haptics';
const LONG_MS = 350;
const MOVE_PX = 10;

const mq = matchMedia('(max-width: 600px)');
const reduce = matchMedia('(prefers-reduced-motion: reduce)');
const coarse = matchMedia('(pointer: coarse)');
const SR = window.SpeechRecognition || window.webkitSpeechRecognition || null;

let bar = null, dlg = null, orb = null, core = null, rec = null;

const byId = (id) => ROUTES.find((r) => r.id === id);
const cur = () => (location.hash.replace(/^#\/?/, '').split(/[?/]/)[0] || 'home').replace(/^atelier$/, 'photo');
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const say = (msg) => { const l = document.getElementById('live'); if (l) l.textContent = msg; };
const voiceOn = () => localStorage.getItem(CONSENT_KEY) === '1';

function haptic(ms) {
  // вибрация только по настройке (по умолчанию выкл), не при reduce; iOS молча пропускает (navigator.vibrate нет)
  if (localStorage.getItem(HAPTIC_KEY) === '1' && !reduce.matches && navigator.vibrate) navigator.vibrate(Math.min(ms, 20));
}
function mark() {
  if (!bar) return;
  const c = cur();
  bar.querySelectorAll('a[data-id]').forEach((a) => {
    if (a.dataset.id === c) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  });
}
function setOrb(state) {
  if (!orb) return;
  orb.dataset.state = state;
  orb.setAttribute('aria-pressed', state === 'listening' ? 'true' : 'false');
}
function focusComposer() {
  if (location.hash !== '#/chat') location.hash = '#/chat';
  setTimeout(() => document.querySelector('#inp')?.focus(), 200);
}

/* ---------- голос (MOB-119/123) ---------- */
function stopVoice() {
  try { rec?.stop(); } catch (e) { /* уже остановлено */ }
  rec = null;
  setOrb('idle');
}
function startVoice() {
  rec = new SR();
  rec.lang = 'ru-RU';
  rec.interimResults = false;
  rec.continuous = false;
  rec.onresult = (e) => {
    const t = e.results[0]?.[0]?.transcript || '';
    const inp = document.getElementById('inp');
    if (inp) {
      inp.value = inp.value ? inp.value + ' ' + t : t;   // текст попадает в поле; отправляет пользователь
      inp.dispatchEvent(new Event('input', { bubbles: true }));
      inp.focus();
    }
  };
  rec.onerror = (e) => { say('Голос: ошибка ' + e.error); };
  rec.onend = () => { rec = null; setOrb('idle'); };
  setOrb('listening');
  say('Слушаю');
  rec.start();
}
function orbTap() {
  if (rec) { stopVoice(); say('Остановлено'); return; }             // повторный тап = STOP
  if (voiceOn() && SR) { startVoice(); return; }
  focusComposer();
  say(SR ? 'Голос выключен: включите его в меню CORE8' : 'Голос недоступен в этом браузере — пишите текстом');
}

/* ---------- CORE8 (радиал, MOB-108) ---------- */
function refreshVoiceBtn() {
  const b = core?.querySelector('.nx-core8__voice');
  if (!b) return;
  b.disabled = !SR;
  b.setAttribute('aria-pressed', voiceOn() ? 'true' : 'false');
  b.textContent = !SR ? 'Голос недоступен в браузере' : (voiceOn() ? 'Голос: вкл — выключить' : 'Голос: выкл — включить (с согласием)');
}
function toggleVoice() {
  if (!SR) return;
  if (voiceOn()) {
    localStorage.setItem(CONSENT_KEY, '0');
    stopVoice();
  } else if (window.confirm('Голос распознаётся средствами браузера. Chrome отправляет аудио сервису Google. Включить голос?')) {
    localStorage.setItem(CONSENT_KEY, '1');
  }
  refreshVoiceBtn();
}
function buildCore8() {
  core = document.createElement('dialog');
  core.className = 'nox-menu radial nx-core8';
  core.setAttribute('aria-label', 'CORE8: быстрые разделы');
  core.innerHTML =
    '<div class="mn-box"><div class="mn-h"><b>CORE8</b>' +
    '<form method="dialog"><button class="nx-mnav__close" aria-label="Закрыть">×</button></form></div>' +
    '<div class="mn-ring"></div>' +
    '<p class="mn-n"><button type="button" class="nx-core8__voice" aria-pressed="false"></button></p></div>';
  const ring = core.querySelector('.mn-ring');
  const items = CORE8.map(byId).filter(Boolean);
  items.forEach((r, i) => {
    const a = document.createElement('a');
    a.className = 'mn-i';
    a.href = '#/' + r.id;
    a.innerHTML = '<span>' + esc(r.label) + '</span><small>' + esc(r.title || '') + '</small>';
    const ang = (-90 + (i * 360) / items.length) * Math.PI / 180;     // позиции кольца: CSS-переменные --x/--y
    a.style.setProperty('--x', Math.round(Math.cos(ang) * 120) + 'px');
    a.style.setProperty('--y', Math.round(Math.sin(ang) * 120) + 'px');
    ring.append(a);
  });
  core.querySelector('.nx-core8__voice').addEventListener('click', toggleVoice);
  core.addEventListener('click', (e) => { if (e.target === core || e.target.closest('a')) core.close(); });
  core.addEventListener('close', () => { orb?.focus({ preventScroll: true }); });
  document.body.append(core);
}
function openCore8() {
  if (!core) buildCore8();
  refreshVoiceBtn();
  if (!core.open) core.showModal();
}

/* ---------- орб: тап / удержание / клавиатура ---------- */
function bindOrb(el) {
  let timer = 0, x0 = 0, y0 = 0;
  el.addEventListener('pointerdown', (e) => {
    x0 = e.clientX; y0 = e.clientY;
    timer = setTimeout(() => { timer = 0; haptic(10); openCore8(); }, LONG_MS);
  });
  el.addEventListener('pointermove', (e) => {
    if (timer && Math.hypot(e.clientX - x0, e.clientY - y0) > MOVE_PX) { clearTimeout(timer); timer = 0; }
  });
  el.addEventListener('pointerup', () => { if (timer) { clearTimeout(timer); timer = 0; orbTap(); } });
  el.addEventListener('pointercancel', () => { clearTimeout(timer); timer = 0; });
  el.addEventListener('click', (e) => { e.preventDefault(); });           // действие — в pointerup/keydown
  el.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    e.preventDefault();
    if (e.shiftKey) openCore8(); else orbTap();                           // Shift+Enter = CORE8 для клавиатуры
  });
}

/* ---------- лист «ЕЩЁ»: ручка, peek/half/full, свайп вниз ---------- */
function snap(s) { if (dlg) dlg.dataset.snap = s; }
function bindSheetDrag() {
  const grip = dlg.querySelector('.nx-mnav__grip');
  let y0 = 0, t0 = 0, dy = 0, active = false;
  grip.addEventListener('pointerdown', (e) => {
    active = true; y0 = e.clientY; t0 = performance.now(); dy = 0;
    grip.setPointerCapture(e.pointerId);
    dlg.dataset.drag = '1';
  });
  grip.addEventListener('pointermove', (e) => {
    if (!active) return;
    dy = e.clientY - y0;
    dlg.style.setProperty('--h22-drag', Math.max(-40, dy) + 'px');       // лист следует за пальцем
  });
  const end = () => {
    if (!active) return;
    active = false;
    delete dlg.dataset.drag;
    dlg.style.removeProperty('--h22-drag');
    const v = dy / Math.max(1, performance.now() - t0);                 // px/мс
    if (dy > 120 || (dy > 30 && v > 0.5)) { dlg.close(); return; }
    if (dy < -50) snap('full'); else if (dy > 40) snap('peek'); else snap('half');
  };
  grip.addEventListener('pointerup', end);
  grip.addEventListener('pointercancel', end);
}

function build() {
  if (bar) return;
  const item = (r) => `<a href="#/${esc(r.id)}" data-id="${esc(r.id)}"><span>${esc(r.label)}</span></a>`;
  bar = document.createElement('nav');
  bar.className = 'nx-mnav';
  bar.setAttribute('aria-label', 'Основная навигация');
  bar.innerHTML =
    LEFT.map(byId).filter(Boolean).map(item).join('') +
    '<button type="button" class="nx-mnav__orb" data-state="idle" aria-pressed="false" aria-label="NOX: голос или ввод; удержать — меню CORE8">NOX</button>' +
    RIGHT.map(byId).filter(Boolean).map(item).join('') +
    '<button type="button" class="nx-mnav__more" aria-haspopup="dialog" aria-expanded="false">ЕЩЁ</button>';
  orb = bar.querySelector('.nx-mnav__orb');
  bindOrb(orb);

  dlg = document.createElement('dialog');
  dlg.className = 'nx-mnav__sheet';
  dlg.dataset.snap = 'half';
  dlg.setAttribute('aria-label', 'Все разделы');
  dlg.innerHTML =
    '<div class="nx-mnav__grip" aria-hidden="true"></div>' +
    '<form method="dialog"><button class="nx-mnav__close" aria-label="Закрыть">×</button></form>' +
    '<button type="button" class="nx-mnav__core8">CORE8 · быстрые разделы</button>' +
    '<ul>' + ROUTES.filter((r) => !r.alias).map((r) => `<li><a href="#/${esc(r.id)}">${esc(r.label)}<small>${esc(r.title || '')}</small></a></li>`).join('') + '</ul>';
  const more = bar.querySelector('.nx-mnav__more');
  const exp = (v) => more.setAttribute('aria-expanded', v ? 'true' : 'false');
  more.addEventListener('click', () => { snap('half'); dlg.showModal(); exp(true); });
  dlg.querySelector('.nx-mnav__core8').addEventListener('click', () => { dlg.close(); openCore8(); });
  dlg.addEventListener('close', () => exp(false));
  dlg.addEventListener('cancel', () => exp(false));
  dlg.addEventListener('click', (e) => { if (e.target === dlg || e.target.closest('a')) dlg.close(); });
  bindSheetDrag();
  document.body.append(bar, dlg);
  document.documentElement.dataset.mnav = '1';
  mark();
}
function drop() {
  bar?.remove();
  dlg?.remove();
  core?.remove();
  bar = dlg = orb = core = null;
  stopVoice();
  delete document.documentElement.dataset.mnav;
}
const sync = () => (mq.matches ? build() : drop());
mq.addEventListener('change', sync);
addEventListener('hashchange', mark);
sync();

/* ---------- состояние орба из реального presence (shell.js шлёт nox:presence с state) ---------- */
document.addEventListener('nox:presence', (e) => {
  if (!orb || rec) return;                 // во время записи остаётся «listening»
  setOrb(e.detail?.state === 'think' ? 'thinking' : 'idle');
});

/* ---------- клавиатура: visualViewport (MOB-103/114) ---------- */
(function kbWatch() {
  const vv = window.visualViewport;
  if (!vv) return;
  const root = document.documentElement;
  const upd = () => {
    const kb = Math.max(0, Math.round(window.innerHeight - vv.height - vv.offsetTop));
    const inputFocused = document.activeElement?.id === 'inp';
    const open = inputFocused && (kb > 120 || coarse.matches);            // Chrome/Safari считают высоту по-разному: проверить на iPhone
    root.style.setProperty('--h22-kb', kb + 'px');
    root.dataset.kb = open ? '1' : '0';
  };
  vv.addEventListener('resize', upd);
  vv.addEventListener('scroll', upd);
  document.addEventListener('focusin', (e) => {
    if (e.target?.id === 'inp') setTimeout(() => { upd(); e.target.scrollIntoView({ block: 'end' }); }, 250);
  });
  document.addEventListener('focusout', () => setTimeout(upd, 100));
  upd();
})();

/* ---------- экономия трафика (MOB-131): Save-Data, где браузер его отдаёт (Safari — нет) ---------- */
if (navigator.connection?.saveData) document.documentElement.dataset.noxSave = '1';
