/* NOX · <nox-sun> — ЦЕНТРАЛЬНОЕ ЯДРО HELION (канон v10: WEB 003 «Центральное ядро», Дизайн V5: основное солнце, корона, атмосфера, перелив).
   Объёмное солнце: тело (лава-перелив из двух вращающихся слоёв, затемнение к краю, блик), корона (кольцо с градиентом), атмосфера (гало).
   Состояния (честные, из событий процесса): ready (готовность) ⇄ busy (занятость: ярче, быстрее, корона пульсирует) · na (н/д: нет связи; приглушено, без пульса).
   Источники: документ-событие 'nox:orb' {state} (чат/консилиум) и опциональный атрибут src (проба /v7/health раз в 30 с: нет ответа → na).
   reduced-motion / data-nox-reduce=1 → без анимации. Атрибуты: state, src, size (px). */
import { call } from './api.js';
const BUSY = new Set(['attending', 'thinking', 'council', 'speaking']);
const CSS = `:host{display:inline-block;width:var(--s,96px);height:var(--s,96px);position:relative;flex:none;--g1:#fff4d8;--g2:#ffb347;--g3:#ff7a1a;--g4:#c2410c;--g5:#7c2d12;--sp:60s;--cor:.8;--glow:.55;contain:layout}
.halo,.corona,.body,.shade,.spec{position:absolute;border-radius:50%}
.halo{inset:-48%;background:radial-gradient(circle,rgba(255,170,70,calc(.5*var(--glow))) 0,rgba(255,110,30,calc(.2*var(--glow))) 38%,transparent 66%);animation:br 6s ease-in-out infinite}
.corona{inset:-17%;background:conic-gradient(from 0deg,rgba(255,214,150,0),rgba(255,196,110,.85) 14%,rgba(255,120,30,0) 31%,rgba(255,176,86,.7) 52%,rgba(255,120,30,0) 70%,rgba(255,206,130,.8) 86%,rgba(255,214,150,0));-webkit-mask:radial-gradient(circle closest-side,transparent 64%,#000 74%,transparent 100%);mask:radial-gradient(circle closest-side,transparent 64%,#000 74%,transparent 100%);opacity:var(--cor);animation:spin 38s linear infinite,pulse 4.5s ease-in-out infinite}
.body{inset:0;overflow:hidden;background:radial-gradient(circle at 50% 50%,var(--g1) 0,var(--g2) 22%,var(--g3) 52%,var(--g4) 82%,var(--g5) 100%);box-shadow:0 0 0 1px rgba(255,170,80,.4),0 0 calc(var(--s)*.22) calc(var(--s)*.03) rgba(255,130,40,.55)}
.lava{position:absolute;inset:-30%;mix-blend-mode:soft-light;animation:spin var(--sp) linear infinite}
.l1{background:conic-gradient(from 20deg,#fff3 0,#7c2d1280 12%,#ffd27a99 25%,#c2410c80 40%,#fff4 55%,#7c2d1290 70%,#ffcf7099 85%,#fff3 100%)}
.l2{background:conic-gradient(from 200deg,#0000 0,#ffe5a088 18%,#0000 34%,#8a2f0f88 50%,#0000 66%,#ffd58a77 84%,#0000 100%);animation-duration:calc(var(--sp)*1.7);animation-direction:reverse;mix-blend-mode:overlay}
.shade{inset:0;background:radial-gradient(circle at 50% 50%,transparent 46%,rgba(90,20,0,.55) 100%)}
.spec{inset:11% 40% 56% 16%;background:radial-gradient(ellipse at 40% 35%,rgba(255,255,255,.55),transparent 70%);filter:blur(1px)}
:host([state=busy]){--glow:.95;--cor:1;--sp:22s;--g1:#fffbe8;--g2:#ffc45e}
:host([state=busy]) .corona{animation-duration:16s,1.6s}:host([state=busy]) .halo{animation-duration:2.4s}
:host([state=na]){--glow:.26;--cor:.32;--sp:240s;--g1:#f1dcc2;--g2:#d49a58;--g3:#a8602a;--g4:#6e3a18;--g5:#3d2010}
:host([state=na]) .corona,:host([state=na]) .halo{animation:none}
:host([state=na]) .body{box-shadow:0 0 0 1px rgba(200,150,100,.4),0 0 calc(var(--s)*.12) rgba(255,150,60,.25)}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes br{50%{transform:scale(1.08);opacity:.85}}@keyframes pulse{50%{opacity:calc(var(--cor)*.62)}}
@media (prefers-reduced-motion:reduce){.halo,.corona,.lava{animation:none!important}}
:host-context(:root[data-nox-reduce="1"]) .halo,:host-context(:root[data-nox-reduce="1"]) .corona,:host-context(:root[data-nox-reduce="1"]) .lava{animation:none!important}`;
export class NoxSun extends HTMLElement {
  static observedAttributes = ['size', 'state'];
  #r; #on; #t; #net = true; #ev = 'idle';
  constructor() { super(); this.#r = this.attachShadow({ mode: 'open' }); }
  connectedCallback() {
    this.#r.innerHTML = `<style>${CSS}</style><i class="halo"></i><i class="corona"></i><div class="body"><i class="lava l1"></i><i class="lava l2"></i><i class="shade"></i></div><i class="spec"></i>`;
    this.setAttribute('role', 'img'); this.#size(); this.#apply();
    this.#on = (e) => { this.#ev = e.detail?.state || 'idle'; this.#apply(); };
    document.addEventListener('nox:orb', this.#on);
    if (this.getAttribute('src')) { this.#probe(); this.#t = setInterval(() => this.#probe(), 30000); }
  }
  disconnectedCallback() { document.removeEventListener('nox:orb', this.#on); clearInterval(this.#t); }
  attributeChangedCallback(n) { if (n === 'size') this.#size(); }
  async #probe() { try { const r = await call(this.getAttribute('src'), { timeout: 6000 }); this.#net = r?.cls?.status === 'LIVE'; } catch { this.#net = false; } this.#apply(); }
  #size() { const s = +this.getAttribute('size'); if (s) this.style.setProperty('--s', s + 'px'); }
  #apply() {
    const busy = BUSY.has(this.#ev), st = this.#ev === 'holding' || (!this.#net && !busy) ? 'na' : busy ? 'busy' : 'ready';
    if (this.getAttribute('state') !== st) this.setAttribute('state', st);
    const ru = { ready: 'готовность', busy: 'занято', na: 'н/д (нет связи)' }[st];
    this.setAttribute('aria-label', 'Ядро HELION: ' + ru); this.title = 'Ядро HELION: ' + ru;
  }
}
if (!customElements.get('nox-sun')) customElements.define('nox-sun', NoxSun);
