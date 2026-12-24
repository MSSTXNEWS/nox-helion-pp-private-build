/* R1: готовые библиотеки вместо рукописных эффектов.
   three.js (MIT) + UnrealBloomPass: глубина, туман и свечение пыли в янтарном свете (vendor/three).
   vanilla-tilt (MIT, vendor/tilt): наклон плиток, только на мыши и без движения у reduced-motion.
   motion (MIT, vendor/motion): волна нажатия на кнопках (вместо рукописного кольца).
   Библиотеки грузятся лениво, после простоя; на телефоне — без постобработки и с меньшим числом частиц.
   Уважает prefers-reduced-motion: статичный кадр или ничего. Без CDN. */
(()=>{
const RM=matchMedia('(prefers-reduced-motion: reduce)');
const FINE=matchMedia('(pointer: fine)');
const PHONE=/Mobi|Android|iPhone|iPad/i.test(navigator.userAgent)||Math.min(innerWidth,innerHeight)<600;
const idle=f=>('requestIdleCallback' in window)?requestIdleCallback(f,{timeout:1500}):setTimeout(f,400);
const script=src=>new Promise((res,rej)=>{if(document.querySelector(`script[src="${src}"]`))return res();const s=document.createElement('script');s.src=src;s.onload=res;s.onerror=rej;document.head.appendChild(s)});

/* ---------- 1. three.js: пыль, туман, свечение ---------- */
let amb=null;
async function startAmbient(){
  if(amb||RM.matches)return;
  const cv=document.createElement('canvas');cv.id='r1-amb';cv.setAttribute('aria-hidden','true');
  document.body.prepend(cv);
  const THREE=await import('three');
  const {EffectComposer}=await import('three/addons/postprocessing/EffectComposer.js');
  const {RenderPass}=await import('three/addons/postprocessing/RenderPass.js');
  const {UnrealBloomPass}=await import('three/addons/postprocessing/UnrealBloomPass.js');
  const {OutputPass}=await import('three/addons/postprocessing/OutputPass.js');
  const r=new THREE.WebGLRenderer({canvas:cv,antialias:false,alpha:true,powerPreference:'low-power'});
  r.setClearColor(0x000000,0);
  const scene=new THREE.Scene();
  scene.fog=new THREE.FogExp2(0x14120f,0.075);
  const cam=new THREE.PerspectiveCamera(55,1,0.1,60);cam.position.set(0,0,18);
  /* пыль: янтарные точки, плывут вверх и дрейфуют; у дальних — туман */
  const N=PHONE?160:420,geo=new THREE.BufferGeometry(),pos=new Float32Array(N*3),spd=new Float32Array(N);
  for(let i=0;i<N;i++){pos[i*3]=(Math.random()-.5)*30;pos[i*3+1]=(Math.random()-.5)*20;pos[i*3+2]=(Math.random()-.5)*26;spd[i]=.004+Math.random()*.012}
  geo.setAttribute('position',new THREE.BufferAttribute(pos,3));
  const dot=document.createElement('canvas');dot.width=dot.height=64;{const g=dot.getContext('2d'),q=g.createRadialGradient(32,32,0,32,32,32);q.addColorStop(0,'rgba(255,220,160,1)');q.addColorStop(.35,'rgba(232,150,70,.55)');q.addColorStop(1,'rgba(232,150,70,0)');g.fillStyle=q;g.fillRect(0,0,64,64)}
  const dotTex=new THREE.CanvasTexture(dot);
  const mat=new THREE.PointsMaterial({map:dotTex,color:0xffc98a,size:PHONE?0.7:0.55,transparent:true,opacity:.75,depthWrite:false,blending:THREE.AdditiveBlending,sizeAttenuation:true,fog:true});
  const motes=new THREE.Points(geo,mat);scene.add(motes);
  /* свет: большое мягкое пятно за колонной — глубина без геометрии */
  const haze=new THREE.Mesh(new THREE.PlaneGeometry(34,22),new THREE.MeshBasicMaterial({map:dotTex,color:0xc8772c,transparent:true,opacity:.16,depthWrite:false,blending:THREE.AdditiveBlending,fog:false}));
  haze.position.set(0,2,-12);scene.add(haze);
  let comp=null,bloom=null;
  if(!PHONE){comp=new EffectComposer(r);comp.addPass(new RenderPass(scene,cam));bloom=new UnrealBloomPass(new THREE.Vector2(256,256),.35,.5,.25);comp.addPass(bloom);comp.addPass(new OutputPass())}
  const size=()=>{const w=innerWidth,h=innerHeight,pr=Math.min(devicePixelRatio||1,PHONE?1.25:1.75);r.setPixelRatio(pr);r.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();if(comp){comp.setPixelRatio(pr);comp.setSize(w,h);bloom.resolution.set(w*pr,h*pr)}};
  size();addEventListener('resize',size);
  const draw=()=>comp?comp.render():r.render(scene,cam);
  let raf=0,last=0;
  const frame=ms=>{raf=0;
    if(document.hidden||document.body.classList.contains('paused')||RM.matches)return;
    raf=requestAnimationFrame(frame);
    if(PHONE&&ms-last<42)return;last=ms;
    const a=pos,t=ms/1000;
    for(let i=0;i<N;i++){a[i*3+1]+=spd[i];if(a[i*3+1]>10)a[i*3+1]=-10;a[i*3]+=Math.sin(t*.3+i)*.0025}
    geo.attributes.position.needsUpdate=true;
    motes.rotation.y=Math.sin(t*.05)*.08;
    haze.material.opacity=.13+.05*Math.sin(t*.4);
    draw();
  };
  const start=()=>{if(!raf)raf=requestAnimationFrame(frame)};
  document.addEventListener('visibilitychange',start);
  new MutationObserver(start).observe(document.body,{attributes:true,attributeFilter:['class']});
  start();
  amb={cv,draw,dispose(){cancelAnimationFrame(raf);r.dispose()}};
}

/* ---------- 2. vanilla-tilt: наклон плиток на мыши ---------- */
const TILT='#main .tl,#main .card,#rolesx .tl,#studios .tl,#services .card';
function tilt(){
  if(!FINE.matches||RM.matches||!window.VanillaTilt)return;
  document.querySelectorAll(TILT).forEach(el=>{if(el.dataset.r1t||el.vanillaTilt)return;el.dataset.r1t=1;VanillaTilt.init(el,{max:3.5,speed:500,scale:1.012,perspective:1000,glare:false,reset:true})});
}

/* ---------- 3. motion: волна нажатия на кнопках ---------- */
let motionP=null;
const motion=()=>motionP||(motionP=script('vendor/motion/motion.js').then(()=>window.Motion||null).catch(()=>null));
function press(){
  document.addEventListener('pointerdown',e=>{
    if(RM.matches)return;
    const b=e.target.closest&&e.target.closest('button,.btn');
    if(!b||b.disabled||b.closest('#r1-amb'))return;
    const box=b.getBoundingClientRect(),d=Math.max(box.width,box.height)*1.1;
    if(getComputedStyle(b).position==='static')b.classList.add('r1-rel');
    const s=document.createElement('span');s.className='r1-ripple';
    s.style.cssText=`width:${d}px;height:${d}px;left:${e.clientX-box.left-d/2}px;top:${e.clientY-box.top-d/2}px;transform:scale(.15);opacity:.55`;
    b.appendChild(s);
    const rm=()=>s.remove();
    motion().then(M=>{
      if(M&&M.animate)M.animate(s,{scale:[.15,1],opacity:[.55,0]},{duration:.6,ease:'easeOut'}).finished.then(rm,rm);
      else s.animate([{transform:'scale(.15)',opacity:.55},{transform:'scale(1)',opacity:0}],{duration:600,easing:'ease-out'}).onfinish=rm;
    });
  },{passive:true});
}

/* ---------- запуск ---------- */
press();
idle(async()=>{
  try{await script('vendor/tilt/vanilla-tilt.min.js')}catch(e){}
  tilt();
  new MutationObserver(()=>{clearTimeout(tilt._t);tilt._t=setTimeout(tilt,400)}).observe(document.body,{childList:true,subtree:true});
  if(!RM.matches){try{await startAmbient()}catch(e){console.warn('r1-fx: three недоступен',e)}}
});
window.NOXr1={ambient:()=>amb};
})();
