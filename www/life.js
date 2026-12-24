/* Живое движение: у каждой картинки свой ритм из трёх несоизмеримых волн — плавно и без видимого повтора */
(()=>{
const still=matchMedia('(prefers-reduced-motion:reduce)');if(still.matches)return;
const R=(a,b)=>a+Math.random()*(b-a);
const wave=()=>{const w=R(.11,.23),k=[w,w*1.618,w*2.414],p=[R(0,6.28),R(0,6.28),R(0,6.28)];return t=>(Math.sin(t*k[0]+p[0])+.55*Math.sin(t*k[1]+p[1])+.3*Math.sin(t*k[2]+p[2]))/1.85};
const items=new Map(),seen=new Set();
/* свет и пылинки — только у карточек на экране и не больше лимита, уходят вместе с ней */
let lit=0;
const off=n=>{const it=items.get(n);if(!it||!it.fx)return;it.fx.forEach(s=>{s.getAnimations().forEach(a=>{a.onfinish=null;a.cancel()});s.remove()});it.fx=it.glow=null;lit--};
const on=n=>{const it=items.get(n),box=n.parentElement;if(!it||it.fx||it.mask||lit>=5||!box||n.offsetWidth<110||n.offsetHeight<80||box.querySelector(':scope>s.lg'))return;
 const g=document.createElement('s');g.className='lg';box.appendChild(g);it.fx=[g,mote(box),mote(box)];it.glow=g;it.gx=wave();it.gy=wave();lit++};
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){seen.add(e.target);on(e.target)}else{seen.delete(e.target);off(e.target)}}));
const mote=box=>{const s=document.createElement('s');s.className='mo';box.appendChild(s);
 const fly=()=>{const x=R(5,95),y=R(45,100),d=R(1.5,3.5);s.style.cssText=`left:${x}%;top:${y}%;width:${d}px;height:${d}px`;
  const a=s.animate([{opacity:0,translate:'0 0'},{opacity:R(.5,.95),translate:`${R(-14,14)}px ${R(-30,-12)}px`,offset:R(.3,.6)},{opacity:0,translate:`${R(-26,26)}px ${R(-70,-36)}px`}],{duration:R(5000,11000),delay:R(0,4000),easing:'ease-in-out',fill:'backwards'});a.onfinish=fly};fly();return s};
const add=n=>{if(items.has(n))return;
 const big=n.offsetWidth>=110&&n.offsetHeight>=80;
 items.set(n,{x:wave(),y:wave(),z:wave(),l:wave(),mask:n.tagName==='U',amp:big?1:1.8});io.observe(n)};
const scan=()=>{document.querySelectorAll('b[style*=".jpg"],i[style*=".jpg"],span.art>u,.flow>u').forEach(add);
 /* повторяющиеся CSS-анимации разводим: у каждой своя скорость и фаза */
 document.getAnimations().forEach(a=>{if(a.effect&&a.effect.getTiming().iterations===Infinity&&!a._u){a._u=wave();const d=a.effect.getTiming().duration;a.currentTime=R(0,d*4)}})};
scan();let t0=0;new MutationObserver(()=>{clearTimeout(t0);t0=setTimeout(scan,400)}).observe(document.body,{childList:true,subtree:true});
setInterval(()=>{if(document.hidden)return;const t=performance.now()/1000;document.getAnimations().forEach(a=>{if(a._u)a.playbackRate=.8+.35*a._u(t*2)})},700);
const glowers=()=>document.querySelectorAll('#trust .pz,#trust .stp,.send,#today');
let last=0;const tick=ms=>{requestAnimationFrame(tick);if(ms-last<(document.body.classList.contains('eco')?250:34)||document.hidden||/\b(paused|covered)\b/.test(document.body.className))return;last=ms;const t=ms/1000;
 document.querySelectorAll('video').forEach(v=>{v._w=v._w||wave();const r=+(.85+.25*v._w(t*3)).toFixed(2);if(Math.abs(v.playbackRate-r)>.03)v.playbackRate=r});
 [...seen].slice(0,40).forEach(n=>{const it=items.get(n);if(!n.isConnected){off(n);seen.delete(n);items.delete(n);return}
  if(it.mask){n.style.opacity=(.62+.3*it.l(t*4)+.08*it.z(t*13)).toFixed(3);n.style.translate=`${(it.x(t)*1.5).toFixed(2)}% 0`;n.style.scale=(1.07+.05*it.z(t)).toFixed(4);return}
  n.style.translate=`${(it.x(t*1.3)*2.6*it.amp).toFixed(2)}% ${(it.y(t*1.1)*2.2*it.amp).toFixed(2)}%`;
  n.style.scale=(1.1+.07*it.z(t*1.4)*it.amp).toFixed(4);
  if(it.glow){it.glow.style.translate=`${(it.gx(t*1.7)*45).toFixed(1)}% ${(it.gy(t*1.2)*30).toFixed(1)}%`;it.glow.style.opacity=(.45+.4*it.l(t*2.5)).toFixed(3)}});
 glowers().forEach((e,i)=>{e._w=e._w||wave();const v=(e._w(t*5)+1)/2;
  if(e.id==='today')e.style.backgroundPosition=`0 ${(e._w(t*1.5)*120).toFixed(1)}%`;
  else e.style.boxShadow=`0 0 ${(4+12*v).toFixed(1)}px ${(v*3).toFixed(1)}px color-mix(in srgb,var(--acc) ${Math.round(20+40*v)}%,transparent)`})};
requestAnimationFrame(tick);
/* волны Резонанса: каждая со своей паузой, скоростью и центром */
const ripple=()=>{const c=document.querySelector('#dock .c');if(!c)return setTimeout(ripple,500);
 if(!document.hidden&&!document.body.classList.contains('paused')){const s=document.createElement('s');s.className='rg';s.style.left='50%';c.appendChild(s);
  s.animate([{scale:.2,opacity:R(.8,1)},{scale:R(1.8,2.6),opacity:0}],{duration:R(2000,3200),easing:'cubic-bezier(.2,.6,.4,1)'}).onfinish=()=>s.remove()}
 setTimeout(ripple,R(700,1300))};ripple();
})();
