// Живой слой: пепел (tsParticles, MIT), наклон плиток (vanilla-tilt, MIT), дыхание карточек.
// Правило 10+10+10: текст и зоны клика стабильны, при печати движение приглушено, STOP и Reduced Motion гасят всё.
import VanillaTilt from 'vanilla-tilt';
import { tsParticles } from '@tsparticles/engine';
import { loadSlim } from '@tsparticles/slim';
const root = document.documentElement, mq = matchMedia('(prefers-reduced-motion: reduce)');
const off = () => mq.matches || root.dataset.noxReduce === '1' || root.dataset.noxQEff === 'eco' || root.dataset.noxCalm === '1';
const CARD = '.sk-z,.sk-t,.sk-art,.card,wa-card,.nf-card,.glass,.tile,.ws-card,.nx-jump>*';
const TILT = '.sk-t,.sk-art,.nf-card,.nx-jump>*';
let ash = null, starting = false, typing = false, n = 0;
const fine = matchMedia('(pointer:fine)').matches, phone = matchMedia('(max-width:759px)').matches;

const seen = new IntersectionObserver((es) => es.forEach((e) => e.target.classList.toggle('nx-on', e.isIntersecting)), { rootMargin: '40px' });
function wake(el) {
  if (el.dataset.nxa) return; el.dataset.nxa = '1';
  el.style.setProperty('--nxd', `${-((n++ * 2.7) % 17).toFixed(1)}s`);
  el.classList.add('nx-alive'); seen.observe(el);
  if (fine && !off() && el.matches(TILT)) VanillaTilt.init(el, { max: 6, speed: 700, scale: 1.02, glare: false, gyroscope: false });
}
const scan = (node) => { if (node.nodeType !== 1) return; if (node.matches(CARD)) wake(node); node.querySelectorAll(CARD).forEach(wake); };

async function air() {
  await loadSlim(tsParticles);
  const host = document.createElement('div'); host.id = 'nx-ash'; host.setAttribute('aria-hidden', 'true'); document.body.append(host);
  ash = await tsParticles.load({ id: 'nx-ash', element: host, options: {
    fullScreen: false, background: { color: 'transparent' }, fpsLimit: 30, detectRetina: true,
    particles: { number: { value: phone ? 24 : 60 }, color: { value: ['#f3d9b8', '#e8a254', '#8d8780'] },
      size: { value: { min: .5, max: 2.2 } }, opacity: { value: { min: .08, max: .5 }, animation: { enable: true, speed: .4, sync: false } },
      move: { enable: true, speed: { min: .12, max: .6 }, direction: 'top-right', random: true, outModes: 'out' } } } });
  sync();
}
function sync() {
  const calm = off() || typing || document.hidden;
  root.classList.toggle('nx-still', off()); root.classList.toggle('nx-typing', typing);
  if (ash) calm ? ash.pause() : ash.play();
  else if (!off() && !starting && document.body) { starting = true; air(); }
}
/* свой эффект (готового в этом стиле не нашлось): дымка и косые лучи поверх главного кадра страницы. Один WebGL-холст на всё приложение. */
const HERO = '.sk-live,.sk-home,.sk-z.hero,.sk-board,.nx-doc,.sk-hero-h';
const fx = (() => {
  const c = document.createElement('canvas'); c.className = 'nx-fx'; c.setAttribute('aria-hidden', 'true');
  const gl = c.getContext('webgl', { premultipliedAlpha: true, antialias: false }); if (!gl) return null;
  const sh = (t, src) => { const o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o); return o; };
  const pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}'));
  gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, `precision mediump float;uniform vec2 r;uniform float t;
    float h(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5);}
    float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1)),f.x),f.y);}
    float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<4;i++){v+=a*n(p);p*=2.03;a*=.5;}return v;}
    void main(){vec2 u=gl_FragCoord.xy/r;vec2 p=vec2(u.x*r.x/r.y,u.y);
      float haze=fbm(p*2.6+vec2(t*.035,-t*.008))*smoothstep(.75,0.,u.y);
      vec2 d=p-vec2(r.x/r.y*.78,1.25);float an=atan(d.y,d.x);
      float ray=pow(n(vec2(an*11.,t*.11))*n(vec2(an*27.-t*.07,3.)),2.)*smoothstep(1.7,.2,length(d));
      float a=clamp(haze*.34+ray*.75,0.,.42);gl_FragColor=vec4(vec3(1.,.72,.45)*a,a);}`));
  gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null;
  gl.useProgram(pr); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  const R = gl.getUniformLocation(pr, 'r'), T = gl.getUniformLocation(pr, 't');
  let last = 0, clock = 0;
  const frame = (now) => {
    requestAnimationFrame(frame);
    if (now - last < 40) return; const dt = Math.min(now - last, 80) / 1000; last = now;
    if (off() || typing || document.hidden) return;
    const host = c.isConnected ? c.parentElement : HERO.split(',').map((q) => document.querySelector(q)).find((e) => e && e.clientHeight > 90);
    if (!host) return; if (!c.isConnected) host.append(c);
    const w = c.clientWidth >> 1, ht = c.clientHeight >> 1; if (!w || !ht) return;
    if (c.width !== w || c.height !== ht) { c.width = w; c.height = ht; gl.viewport(0, 0, w, ht); }
    clock += dt; gl.uniform2f(R, w, ht); gl.uniform1f(T, clock); gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  requestAnimationFrame(frame);
  return c;
})();
const isField = (t) => t?.matches?.('input,textarea,select,[contenteditable="true"],nox-chat');
document.addEventListener('focusin', (e) => { typing = !!isField(e.target); sync(); });
document.addEventListener('focusout', () => { typing = false; sync(); });
document.addEventListener('visibilitychange', sync);
mq.addEventListener('change', sync);
new MutationObserver(sync).observe(root, { attributes: true, attributeFilter: ['data-nox-reduce', 'data-nox-calm', 'data-nox-q-eff'] });
new MutationObserver((ms) => ms.forEach((m) => m.addedNodes.forEach(scan))).observe(document.body, { childList: true, subtree: true });
scan(document.body);
setTimeout(sync, 1200);
