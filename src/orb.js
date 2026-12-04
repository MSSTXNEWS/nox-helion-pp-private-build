/* NOX · ЖИВОЙ ОРБ (DES-BRAIN-004). <nox-life-orb state="idle|attending|thinking|council|speaking|holding|error" weight="0..1" size="sm|md|lg">
   «Вес» = сколько советников/волн сейчас участвует (0..1): больше колец, ярче ядро, шире дыхание.
   Источники состояния: событие document 'nox:orb' {state, weight, why} (чат, консилиум) и 'nox:busy' (запасной путь). Нет сигнала → idle.
   ГАРДРЕЙЛЫ ЖИЗНИ: орб — индикатор ФУНКЦИОНАЛЬНОГО состояния интерфейса, а не чувств; подпись и aria — «функциональное состояние: …».
   Всё под мастер-переключателем жизни (localStorage nox.life = 'off' → статичная точка без анимации). prefers-reduced-motion / data-nox-reduce=1 → один статичный кадр.
   Анимация ставится на паузу вне экрана и при скрытой вкладке; никакого давления вернуться и никаких заявлений о сознании. Нокс — прозрачно ИИ. */
export const ORB_STATES = {
  idle:      { ru: 'покой',        why: 'ничего не происходит',                       speed: .35, amp: .035, rings: 2, glow: .35, tone: 'accent' },
  attending: { ru: 'слушает',      why: 'идёт ввод или запрос принят',                speed: .8,  amp: .06,  rings: 3, glow: .55, tone: 'accent2' },
  thinking:  { ru: 'думает',       why: 'ход выполняется, ответа ещё нет',            speed: 1.7, amp: .10,  rings: 4, glow: .7,  tone: 'accent' },
  council:   { ru: 'совет',        why: 'работают несколько советников / волны',      speed: 1.2, amp: .12,  rings: 6, glow: .85, tone: 'accent2' },
  speaking:  { ru: 'отвечает',     why: 'идёт потоковый ответ',                       speed: 1.1, amp: .09,  rings: 3, glow: .8,  tone: 'accent2' },
  holding:   { ru: 'ожидает (HOLD)', why: 'источник или эндпоинт не подключён; данных нет', speed: .25, amp: .02, rings: 2, glow: .2, tone: 'hold' },
  error:     { ru: 'сбой',         why: 'ход завершился ошибкой',                     speed: .6,  amp: .15,  rings: 3, glow: .6,  tone: 'bad' }
};
const LS_KEY = 'nox.life';
export const lifeOn = () => { try { return localStorage.getItem(LS_KEY) !== 'off'; } catch { return true; } };
export function setLife(on) { try { localStorage.setItem(LS_KEY, on ? 'on' : 'off'); } catch { /* нет хранилища */ } document.documentElement.dataset.noxLife = on ? 'on' : 'off'; document.dispatchEvent(new CustomEvent('nox:life', { detail: on })); }
document.documentElement.dataset.noxLife ||= lifeOn() ? 'on' : 'off';
const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.dataset.noxReduce === '1';
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));

/** глобальная публикация состояния орба (чат/консилиум зовут её; орбы на странице подписаны) */
export const orbSet = (state, weight, why) => document.dispatchEvent(new CustomEvent('nox:orb', { detail: { state, weight, why } }));
/** вес из числа участников: советников ≤10 → 0..1 */
export const weightOf = (n, max = 10) => clamp((Number(n) || 0) / max);

export class NoxLifeOrb extends HTMLElement {
  static observedAttributes = ['state', 'weight'];
  #cv; #ctx; #raf = 0; #t0 = performance.now(); #vis = true; #io; #cur = { speed: .35, amp: .035, glow: .35, w: .15 }; #col = {};
  connectedCallback() {
    this.setAttribute('role', 'img'); this.#cv = document.createElement('canvas'); this.#cv.setAttribute('aria-hidden', 'true'); this.append(this.#cv); this.#ctx = this.#cv.getContext('2d');
    this.dataset.size ||= 'md'; if (!this.hasAttribute('state')) this.setAttribute('state', 'idle');
    this.#size(); this.#ro = new ResizeObserver(() => { this.#size(); this.#frame(performance.now(), true); }); this.#ro.observe(this);
    this.#io = new IntersectionObserver((e) => { this.#vis = e[e.length - 1].isIntersecting; this.#kick(); }); this.#io.observe(this);
    this.#onOrb = (e) => { const d = e.detail || {}; if (d.state && ORB_STATES[d.state]) this.setAttribute('state', d.state); if (d.weight != null) this.setAttribute('weight', String(clamp(+d.weight || 0))); this.#why = d.why || ''; this.#label(); };
    this.#onBusy = (e) => { if (this.dataset.follow === 'off' || this.#fresh()) return; this.setAttribute('state', e.detail ? 'thinking' : 'idle'); };
    this.#onLife = () => { this.#label(); this.#kick(); };
    if (this.dataset.follow !== 'off') { document.addEventListener('nox:orb', this.#onOrb); document.addEventListener('nox:busy', this.#onBusy); }
    document.addEventListener('nox:life', this.#onLife); document.addEventListener('visibilitychange', this.#onLife);
    this.#label(); this.#kick();
  }
  disconnectedCallback() { cancelAnimationFrame(this.#raf); this.#ro?.disconnect(); this.#io?.disconnect(); document.removeEventListener('nox:orb', this.#onOrb); document.removeEventListener('nox:busy', this.#onBusy); document.removeEventListener('nox:life', this.#onLife); document.removeEventListener('visibilitychange', this.#onLife); }
  attributeChangedCallback() { if (!this.#ctx) return; this.#label(); this.#kick(); }
  #ro; #onOrb; #onBusy; #onLife; #why = ''; #lastOrb = 0;
  #fresh() { return false; }
  get state() { const s = this.getAttribute('state'); return ORB_STATES[s] ? s : 'idle'; }
  get weight() { return clamp(parseFloat(this.getAttribute('weight')) || 0); }
  #label() {
    const S = ORB_STATES[this.state], off = !lifeOn(), w = Math.round(this.weight * 100);
    const t = off ? 'жизнь выключена (мастер-переключатель)' : `${S.ru}${this.weight ? ' · вес ' + w + '%' : ''}`;
    this.setAttribute('aria-label', 'Функциональное состояние интерфейса: ' + t);
    this.title = `Функциональное состояние ИИ-интерфейса (не чувства): ${off ? 'жизнь выключена' : S.ru}. ${this.#why || S.why}${this.weight ? '. Вес: ' + w + '% (доля советников/волн)' : ''}`;
    this.dataset.s = this.state; this.dataset.life = off ? 'off' : 'on';
  }
  #size() { const r = this.getBoundingClientRect(), px = Math.max(16, Math.round(Math.min(r.width || 32, r.height || 32))), d = Math.min(devicePixelRatio || 1, 2); this.#cv.width = this.#cv.height = Math.round(px * d); this.#px = px; this.#d = d; }
  #px = 32; #d = 1;
  #colors() {
    const cs = getComputedStyle(this), pick = (v, f) => cs.getPropertyValue(v).trim() || f;
    this.#col = { accent: pick('--nox-accent', '#e8a050'), accent2: pick('--nox-accent-2', '#f6c27a'), hold: pick('--nox-hold', '#8ab4f8'), bad: pick('--nox-bad', '#e5484d'), bg: pick('--nox-bg', '#0b0b10') };
  }
  #kick() {
    cancelAnimationFrame(this.#raf); this.#raf = 0; this.#colors();
    const animate = lifeOn() && !reduced() && this.#vis && !document.hidden;
    if (!animate) { this.#frame(performance.now(), true); return; }
    const loop = (now) => { this.#frame(now); this.#raf = requestAnimationFrame(loop); }; this.#raf = requestAnimationFrame(loop);
  }
  #frame(now, still = false) {
    const ctx = this.#ctx, P = this.#px * this.#d, c = P / 2, S = ORB_STATES[this.state], on = lifeOn();
    const tw = clamp(this.weight || (this.state === 'idle' ? .15 : .4));
    const k = still ? 1 : .08, cu = this.#cur; cu.speed += (S.speed - cu.speed) * k; cu.amp += (S.amp - cu.amp) * k; cu.glow += (S.glow - cu.glow) * k; cu.w += (tw - cu.w) * k;
    const t = still ? 0 : (now - this.#t0) / 1000 * cu.speed;
    const col = this.#col[S.tone === 'accent2' ? 'accent2' : S.tone] || this.#col.accent, base = this.#col.accent;
    ctx.clearRect(0, 0, P, P);
    if (!on) { ctx.fillStyle = base; ctx.globalAlpha = .45; ctx.beginPath(); ctx.arc(c, c, P * .14, 0, 6.2832); ctx.fill(); ctx.globalAlpha = 1; return; }
    const R = P * (.30 + .08 * cu.w);
    const g = ctx.createRadialGradient(c, c, 0, c, c, R * 1.9); g.addColorStop(0, col); g.addColorStop(1, 'transparent');
    ctx.globalAlpha = .18 + .4 * cu.glow; ctx.fillStyle = g; ctx.beginPath(); ctx.arc(c, c, R * 1.9, 0, 6.2832); ctx.fill();
    const rings = Math.max(2, Math.round(S.rings * (.6 + .6 * cu.w))), N = 64;
    ctx.lineWidth = Math.max(1, P * .016);
    for (let i = 0; i < rings; i++) {
      const ph = i * 1.7, rr = R * (.62 + .5 * (i / rings)); ctx.beginPath();
      for (let j = 0; j <= N; j++) {
        const a = j / N * 6.2832, n = Math.sin(a * 3 + t * 1.3 + ph) * .5 + Math.sin(a * 5 - t * .9 + ph * 1.3) * .3 + Math.sin(a * 2 + t * .6 - ph) * .2;
        const r = rr * (1 + cu.amp * n * (1 + i * .25)), x = c + Math.cos(a) * r, y = c + Math.sin(a) * r; j ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      }
      ctx.closePath(); ctx.strokeStyle = i % 2 ? this.#col.accent2 : col; ctx.globalAlpha = (.75 - .55 * (i / rings)) * (.5 + .5 * cu.glow); ctx.stroke();
    }
    const cr = R * (.34 + .06 * Math.sin(t * 2.2) * (still ? 0 : 1) + .08 * cu.w); const cg = ctx.createRadialGradient(c, c, 0, c, c, cr); cg.addColorStop(0, '#fff'); cg.addColorStop(.35, col); cg.addColorStop(1, 'transparent');
    ctx.globalAlpha = .55 + .4 * cu.glow; ctx.fillStyle = cg; ctx.beginPath(); ctx.arc(c, c, cr, 0, 6.2832); ctx.fill(); ctx.globalAlpha = 1;
  }
}
if (!customElements.get('nox-life-orb')) customElements.define('nox-life-orb', NoxLifeOrb);
