/* NOX · ПОСТОЯННАЯ сцена (K7): один canvas, один WebGLRenderer на весь документ-оболочку; разделы меняются поверх,
   сцена не перезагружается. three r186. Чёрное солнце + корона + угольки + туманность; цвет читается из токенов мира.
   Качество: eco (½ разрешения, 30 к/с, без частиц/bloom) | on (DPR≤1.5) | high (DPR≤2 + bloom из pmndrs/postprocessing).
   Reduce-motion: один кадр без цикла (перерисовка только по событию мира/размера/камеры). Адаптивный бюджет: FPS<38 три секунды → ступенью ниже. */
import * as THREE from 'three';
import { readScenePalette, onWorld, isReduce } from './worlds.js';

const NOISE = `
float h21(vec2 p){ p = fract(p*vec2(123.34,456.21)); p += dot(p,p+45.32); return fract(p.x*p.y); }
float n2(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float a=.5, s=0.; for(int i=0;i<5;i++){ s+=a*n2(p); p=p*2.03+vec2(7.1,3.7); a*=.5; } return s; }
float h31(vec3 p){ p = fract(p*vec3(.1031,.1030,.0973)); p += dot(p,p.yxz+33.33); return fract((p.x+p.y)*p.z); }
float n3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y), f.z); }
float fbm3(vec3 p){ float a=.5, s=0.; for(int i=0;i<4;i++){ s+=a*n3(p); p=p*2.1+vec3(3.3,1.7,5.1); a*=.5; } return s; }`;

const NEB_V = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.9999, 1.0); }';
const NEB_F = `precision highp float; varying vec2 vUv; uniform float uT, uAspect; uniform vec3 uA, uB; uniform vec2 uOff; ${NOISE}
void main(){ vec2 p = (vUv-.5)*vec2(uAspect,1.)*2.2 + uOff*.35; float t = uT*.012;
  float a = fbm(p*1.1 + vec2(t, -t*.6)), b = fbm(p*2.3 - vec2(t*1.4, t) + a*1.7), c = fbm(p*.6 + b*1.3 + vec2(-t,t*.5));
  float cloud = smoothstep(.34,.86,mix(a,b,.55)*c*2.1), veil = smoothstep(.45,.95,c)*.5;
  vec3 col = uA*cloud*.85 + uB*veil*.55; float r = length(vUv-.5); col *= smoothstep(.95,.1,r)*.9 + .1;
  gl_FragColor = vec4(col, 1.0); }`;
const BODY_V = 'varying vec3 vN; varying vec3 vP; varying vec3 vW; void main(){ vN = normalize(normalMatrix*normal); vP = position; vec4 w = modelMatrix*vec4(position,1.); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }';
const BODY_F = `precision highp float; varying vec3 vN; varying vec3 vP; varying vec3 vW; uniform float uT, uPulse; uniform vec3 uLava, uCor; ${NOISE}
void main(){ vec3 p = normalize(vP)*2.2 + vec3(uT*.012, uT*.006, 0.);
  float f = fbm3(p*1.6), g = fbm3(p*4.2 + f*2.0), ridge = 1.0-abs(fbm3(p*3.1+g)*2.0-1.0);
  float vein = pow(smoothstep(.86,.992,ridge),1.7), cracks = smoothstep(.6,.92,g)*.3;
  vec3 stone = vec3(.012,.006,.007) + vec3(.035,.014,.012)*f*f*f;
  float glow = (vein + cracks*vein)*(.65+.35*uPulse); vec3 lava = mix(uLava*.5, vec3(1.0,.7,.25), pow(vein,3.0)) * glow * .16;  /* «Затмение»: диск почти чёрный, жилы — лишь тлеющий намёк */
  vec3 V = normalize(cameraPosition - vW); float fr = pow(1.0 - max(dot(normalize(vN), V), 0.), 3.0);
  vec3 col = stone*.55 + lava + uCor*fr*.28; float edge = smoothstep(.0,.6,fr); col *= 1.0 - .45*(1.0-edge)*(1.0-glow);
  gl_FragColor = vec4(col, 1.0); }`;
const COR_V = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }';
const COR_F = `precision highp float; varying vec2 vUv; uniform float uT, uPulse, uInner, uDay; uniform vec3 uCor, uHot; ${NOISE}
void main(){ vec2 q = (vUv-.5)*2.0; float r = length(q), ang = atan(q.y,q.x);
  if(r<uInner*.985) discard;
  float rr = (r-uInner)/(1.0-uInner); vec2 dir = vec2(cos(ang), sin(ang));
  float flow = fbm(dir*2.4 + vec2(rr*3.0 - uT*.05, uT*.03)), flow2 = fbm(dir*5.5 + vec2(uT*.04, rr*6.0 + uT*.03));
  float streak = pow(max(flow*1.25+flow2*.4-.25,0.),1.7);
  float fall = exp(-rr*7.2*(1.25-streak*.95)), halo = exp(-rr*20.0)*.85;
  float inten = (halo + fall*(.32+streak*1.7))*(.84+.16*uPulse) * smoothstep(1.0,.7,r);
  vec3 col = mix(uCor, uHot, clamp(halo*.9,0.,1.)) * inten;
  /* бриллиантовое кольцо (rim #fff2e0) с одной «бусиной» и янтарный уголёк на противоположной стороне лимба */
  float ring = exp(-pow((r-uInner*1.010)/(uInner*.009),2.0));
  float bead = pow(max(cos((ang-2.35)*.5),0.),90.0), ember = pow(max(cos((ang+.62+uT*.004)*.5),0.),420.0);
  vec3 rim = vec3(1.0,.949,.878); col += rim*ring*(.55+3.4*bead) + uHot*ring*ember*1.8; inten = max(inten, ring*(.7+bead));
  /* P0 DEF-001: на светлой базе корона — обычное смешение (alpha) тёплым ореолом, а не аддитивный свет на чёрном */
  if (uDay > .5) { float a = clamp(inten*.85,0.,1.); vec3 c = mix(uCor*.82, uHot, clamp(halo*.8,0.,1.)); c = mix(c, rim, clamp(ring*(.35+bead),0.,1.)); gl_FragColor = vec4(c, a); return; }
  gl_FragColor = vec4(col, clamp(inten,0.,1.)); }`;
const PART_V = 'attribute float aS; attribute float aP; uniform float uT, uPx; varying float vA; void main(){ vec3 p = position; float t = uT*.04*aS; p.y += mod(aP*9.+t, 9.) - 4.5; p.x += sin(t*1.3+aP*40.)*.12; vec4 mv = modelViewMatrix*vec4(p,1.); gl_Position = projectionMatrix*mv; gl_PointSize = uPx*(1.+aS)*(9./-mv.z); vA = smoothstep(0.,1.,aS)*.7; }';
const PART_F = 'precision mediump float; uniform vec3 uC; varying float vA; void main(){ float d = length(gl_PointCoord-.5); if(d>.5) discard; float a = smoothstep(.5,.0,d)*vA; gl_FragColor = vec4(uC*a, a); }';

/* камерные «места»: раздел = положение солнца в кадре (камера и свет). dim — затемнение сцены под контентом */
export const CUES = {
  home:    { x: 0,    y: 1.15, z: 9.5, dim: 0 },   /* Д1: солнце выше центра — низ кадра свободен под контент */
  chat:    { x: 0,    y: 0,    z: 12,  dim: .62 },
  work:    { x: -3.0, y: .6,   z: 11,  dim: .30 },
  data:    { x: 3.0,  y: .8,   z: 12,  dim: .42 },
  media:   { x: 0,    y: 1.4,  z: 13,  dim: .55 },
  system:  { x: -3.4, y: -.5,  z: 12,  dim: .38 },
  settings:{ x: 2.6,  y: 1.0,  z: 11.5, dim: .32 }
};
const LEVELS = ['eco', 'on', 'high'];

export async function startScene({ canvas, level = 'on', onStats } = {}) {
  const api = { ok: false, level, fps: 0, reason: '', cue: 'home' };
  let gl;
  try {
    gl = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, premultipliedAlpha: true, powerPreference: 'high-performance' });
  } catch (e) { api.reason = 'WebGL недоступен: ' + (e && e.message ? e.message : e); canvas.dataset.state = 'fail'; return api; }
  gl.setClearColor(0x040102, 1);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(34, 1, .1, 60);
  const R0 = 1.28;
  const P0 = readScenePalette();
  const v3 = (a) => new THREE.Vector3(...a);
  const U = { uT: { value: 0 }, uAspect: { value: 1 }, uA: { value: v3(P0.nebA) }, uB: { value: v3(P0.nebB) }, uOff: { value: new THREE.Vector2() } };
  const CU = { uT: U.uT, uPulse: { value: 1 }, uInner: { value: R0 / 3.6 }, uDay: { value: 0 }, uCor: { value: v3(P0.cor) }, uHot: { value: v3(P0.hot) } };
  const BU = { uT: U.uT, uPulse: CU.uPulse, uLava: { value: v3(P0.lava) }, uCor: CU.uCor };
  const neb = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ vertexShader: NEB_V, fragmentShader: NEB_F, uniforms: U, depthTest: false, depthWrite: false }));
  neb.frustumCulled = false; neb.renderOrder = -10; scene.add(neb);
  const sun = new THREE.Group(); scene.add(sun);
  const cor = new THREE.Mesh(new THREE.PlaneGeometry(7.2, 7.2), new THREE.ShaderMaterial({ vertexShader: COR_V, fragmentShader: COR_F, uniforms: CU, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
  cor.position.z = -.2; sun.add(cor);
  sun.add(new THREE.Mesh(new THREE.SphereGeometry(R0, 64, 48), new THREE.ShaderMaterial({ vertexShader: BODY_V, fragmentShader: BODY_F, uniforms: BU })));
  // угольки
  const N = innerWidth < 700 ? 240 : 640, pos = new Float32Array(N * 3), aS = new Float32Array(N), aP = new Float32Array(N);
  for (let i = 0; i < N; i++) { const a = Math.random() * 6.283, r = 1.6 + Math.pow(Math.random(), .6) * 5.5; pos.set([Math.cos(a) * r * 1.25, (Math.random() - .5) * 9, Math.sin(a) * r * .6 - 1], i * 3); aS[i] = Math.random(); aP[i] = Math.random(); }
  const pg = new THREE.BufferGeometry(); pg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); pg.setAttribute('aS', new THREE.BufferAttribute(aS, 1)); pg.setAttribute('aP', new THREE.BufferAttribute(aP, 1));
  const PU = { uT: U.uT, uPx: { value: 6 }, uC: { value: v3(P0.hot) } };
  const parts = new THREE.Points(pg, new THREE.ShaderMaterial({ vertexShader: PART_V, fragmentShader: PART_F, uniforms: PU, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
  parts.frustumCulled = false; scene.add(parts);

  // --- состояние ---
  const st = { level, tgt: { ...CUES.home }, cur: { ...CUES.home }, tilt: { x: 0, y: 0 }, pal: P0, palTo: P0, palUntil: 0, mood: null, running: true, composer: null, bloom: null, frames: 0, t0: performance.now(), slow: 0, last: performance.now(), tAcc: 0 };
  const reduce = () => isReduce();
  /* P0 DEF-001/102: светлая база («Свет») — «чёрное солнце» как премиум-акцент: без туманности/угольков, прозрачный фон, малый диск в заданной точке кадра.
     Тёмные схемы (Кино и др.) — полноэкранная сцена как раньше. Позиция/радиус — DAY_AT (доли кадра, px радиуса). */
  const DAY_AT = { home: [.80, .135, 56] };   /* только главная: на плотных экранах диск был бы наполовину под панелями (глюк) — там бренд несут орб логотипа и CSS-орб пустого чата */
  const isDay = () => { const v = document.documentElement.dataset.noxScheme; return !v || v === 'day' || v === 'light'; };
  function applyScheme() {
    const d = isDay(); CU.uDay.value = d ? 1 : 0; cor.material.blending = d ? THREE.NormalBlending : THREE.AdditiveBlending; cor.material.needsUpdate = true;
    neb.visible = !d; parts.visible = !d && st.level !== 'eco'; gl.setClearColor(0x040102, d ? 0 : 1); st.day = d; canvas.dataset.day = d ? '1' : '0'; setPal(st.pal); invalidate();
  }
  document.addEventListener('nox:scheme', applyScheme);

  function applyLevel(l) {
    st.level = api.level = l; canvas.dataset.level = l;
    const dprCap = l === 'high' ? 2 : l === 'on' ? 1.5 : .6;
    gl.setPixelRatio(Math.min(devicePixelRatio || 1, dprCap));
    parts.visible = l !== 'eco' && !st.day; PU.uPx.value = l === 'high' ? 7 : 5;
    ensureComposer(l === 'high');
    resize(); invalidate();
  }
  async function ensureComposer(want) {
    if (!want) { st.composer = null; return; }
    if (st.composer) return;
    try {
      const pp = await import('postprocessing');
      const c = new pp.EffectComposer(gl, { frameBufferType: THREE.HalfFloatType, multisampling: 0 });
      c.addPass(new pp.RenderPass(scene, cam));
      st.bloom = new pp.BloomEffect({ intensity: .85, luminanceThreshold: .55, luminanceSmoothing: .25, mipmapBlur: true });
      c.addPass(new pp.EffectPass(cam, st.bloom));
      st.composer = c; resize(); invalidate();
    } catch (e) { api.reason = 'bloom недоступен: ' + e.message; st.composer = null; }
  }
  function resize() {
    const w = canvas.clientWidth || innerWidth, h = canvas.clientHeight || innerHeight;
    gl.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); U.uAspect.value = w / h;
    if (st.composer) st.composer.setSize(w, h, false);
  }
  const ro = new ResizeObserver(() => { resize(); invalidate(); }); ro.observe(canvas);

  // палитра: токены мира → uniforms; --h едет плавно (CSS transition), поэтому читаем несколько секунд после события
  const DAY_COR = [.93, .38, .09], DAY_HOT = [1, .74, .38];   /* «Свет»: тёплая корона из акцента (#c2410c → ярче/светлее); токены --scene-* в светлой схеме не резолвятся */
  const setPal = (p) => { if (st.day) p = { ...p, cor: DAY_COR, hot: DAY_HOT, lava: DAY_COR }; U.uA.value.set(...p.nebA); U.uB.value.set(...p.nebB); CU.uCor.value.set(...p.cor); CU.uHot.value.set(...p.hot); BU.uLava.value.set(...p.lava); PU.uC.value.set(...p.hot); st.pulseHz = p.pulseHz; };
  setPal(P0); st.pulseHz = P0.pulseHz;
  onWorld(() => { st.palUntil = performance.now() + 1600; invalidate(); });

  // камера: раздел = место
  api.setCue = (name) => { const c = CUES[name] || CUES.home; api.cue = name in CUES ? name : 'home'; st.tgt = { ...c }; st.dimCue = c.dim; paintDim(); invalidate(); };
  const paintDim = () => { const o = String(1 - Math.min(.85, Math.max(0, (st.dimCue || 0) + (st.dimExtra || 0)))); canvas.style.opacity = o; document.documentElement.style.setProperty('--scene-op', o); };
  api.setDim = (extra) => { st.dimExtra = extra; paintDim(); };   // «сцена слушает ввод» (G01)
  api.setLevel = applyLevel;
  api.setPointer = (nx, ny) => { st.tilt.x = nx; st.tilt.y = ny; invalidate(); };
  api.setLive = (live) => { st.live = live; };
  api.destroy = () => { st.running = false; ro.disconnect(); gl.dispose(); };

  let raf = 0, pending = false;
  function invalidate() { if (!reduce()) return; if (!pending) { pending = true; requestAnimationFrame(() => { pending = false; frame(performance.now(), true); }); } }
  function frame(now, once) {
    if (!st.running) return;
    const dt = Math.min(.1, (now - st.last) / 1000); st.last = now;
    if (!once) st.tAcc += dt; U.uT.value = once ? U.uT.value : st.tAcc * (st.level === 'eco' ? .6 : 1);
    // пульс: частота мира (или bpm настроения, если пришёл)
    const hz = st.mood && st.mood.bpm ? st.mood.bpm / 60 : st.pulseHz || .5;
    CU.uPulse.value = reduce() ? 1 : .5 + .5 * Math.sin(st.tAcc * hz * 6.283);
    // демпфированный перелёт камеры (независим от FPS); reduce → прыжок
    const k = reduce() ? 1 : 1 - Math.exp(-dt * 2.6);
    for (const key of ['x', 'y', 'z']) st.cur[key] += (st.tgt[key] - st.cur[key]) * k;
    sun.position.set(st.cur.x * .55 + st.tilt.x * .25, st.cur.y * .55 - st.tilt.y * .18, 0); sun.scale.setScalar(1); sun.visible = true;
    U.uOff.value.set(-st.cur.x * .05, -st.cur.y * .05);
    cam.position.set(0, 0, st.cur.z * Math.max(1, .75 / cam.aspect)); cam.lookAt(0, 0, 0);   /* узкий экран: отъезд, чтобы корона не обрезалась */
    sun.rotation.y = st.tilt.x * .08;
    if (st.day) {   // «Свет»: орб в точке кадра, радиус в px не зависит от камеры/окна
      const at = DAY_AT[api.cue]; sun.visible = !!at; parts.visible = false; const h = canvas.clientHeight || innerHeight, w = canvas.clientWidth || innerWidth, camZ = cam.position.z, ty = Math.tan(cam.fov * Math.PI / 360), pxU = h / (2 * camZ * ty);
      if (at) sun.scale.setScalar(at[2] / (R0 * pxU)); if (at) sun.position.set((at[0] * 2 - 1) * camZ * ty * (w / h), (1 - at[1] * 2) * camZ * ty, 0); neb.visible = false;
    }
    if (now < st.palUntil || once) { const p = readScenePalette(); st.pal = p; setPal(p); }
    if (st.composer) st.composer.render(dt); else gl.render(scene, cam);
    // FPS и адаптивный бюджет
    if (!once && !reduce()) {
      st.frames++; const el = now - st.t0;
      if (el > 1000) { api.fps = Math.round(st.frames * 1000 / el); st.frames = 0; st.t0 = now; onStats && onStats(api.fps, st.level);
        if (api.fps < 38 && !document.hidden) st.slow++; else st.slow = 0;
        if (st.slow >= 3 && st.autoAdapt !== false) { const i = LEVELS.indexOf(st.level); if (i > 0) { applyLevel(LEVELS[i - 1]); api.adapted = true; onStats && onStats(api.fps, st.level, true); } st.slow = 0; }
      }
    }
  }
  function loop(now) { raf = requestAnimationFrame(loop); if (reduce()) return; // eco: 30 к/с
    if (st.level === 'eco' && now - st.last < 30) return; frame(now, false); }
  api.autoAdapt = (v) => { st.autoAdapt = v; };
  api.setActive = (v) => { st.paused = !v; canvas.style.visibility = v ? '' : 'hidden'; if (v) api.start(); else cancelAnimationFrame(raf); };
  api.start = () => { cancelAnimationFrame(raf); if (st.paused) return; if (reduce()) { frame(performance.now(), true); } raf = requestAnimationFrame(loop); };
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); canvas.dataset.state = 'lost'; api.reason = 'контекст WebGL потерян'; onStats && onStats(0, st.level, false, 'lost'); });
  canvas.addEventListener('webglcontextrestored', () => { canvas.dataset.state = 'ok'; api.reason = ''; resize(); invalidate(); });
  matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', () => api.start());
  api.setMood = (m) => { st.mood = m; };
  api.ok = true; canvas.dataset.state = 'ok';
  applyScheme(); applyLevel(level); api.start();
  return api;
}
