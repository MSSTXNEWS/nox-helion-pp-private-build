/* H10: режимы качества MAX / BALANCED / ECO / REDUCED и спокойный режим (calm).
   Класс на body: q-max | q-bal | q-eco | q-reduced. Класс eco ставится только при ручном выборе ECO или при reduced,
   чтобы авто-ECO не останавливало видео героя (его паузу ведёт perf.js только при реальном падении кадров).
   Выбор хранится в localStorage: nox.quality = auto | max | bal | eco | reduced; nox.calm = 0 | 1. */
(()=>{
window.NOXx=window.NOXx||{};
const B=document.body,KEY='nox.quality',CKEY='nox.calm',MODES=['max','bal','eco','reduced'];
const reduce=matchMedia('(prefers-reduced-motion:reduce)');
const get=(k,d)=>{try{return localStorage.getItem(k)||d}catch(e){return d}};
const put=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}};
let saved=get(KEY,'auto');

/* авто: reduce → reduced; слабое устройство (ядра или память ≤4) или узкий экран → eco/bal; иначе max */
const auto=()=>{
  if(reduce.matches)return 'reduced';
  if((navigator.hardwareConcurrency||8)<=4||(navigator.deviceMemory||8)<=4)return 'eco';
  if(innerWidth<700)return 'bal';
  return 'max';
};

function apply(){
  const m=saved==='auto'?auto():saved;
  const mode=MODES.includes(m)?m:'max';
  MODES.forEach(x=>B.classList.toggle('q-'+x,x===mode));
  B.classList.toggle('eco',(saved==='eco')||mode==='reduced');
  B.dataset.quality=mode;
  B.dataset.qualityChoice=saved;
  document.querySelectorAll('[data-quality-b]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.qualityB===saved)));
  return mode;
}

/* NOXx.quality(режим): 'auto' | 'max' | 'bal' | 'eco' | 'reduced' */
NOXx.quality=mode=>{
  if(mode!==undefined){
    if(mode!=='auto'&&!MODES.includes(mode))return false;
    saved=mode;put(KEY,mode);
  }
  return apply();
};

/* NOXx.calm(вкл): спокойный режим — фоновое движение почти выключено, при чтении и вводе */
NOXx.calm=on=>{
  const v=on===undefined?!B.classList.contains('calm'):!!on;
  B.classList.toggle('calm',v);put(CKEY,v?'1':'0');
  document.querySelectorAll('[data-calm-b]').forEach(b=>b.setAttribute('aria-pressed',String(v)));
  return v;
};

/* выбор режима кнопками: data-quality-b="auto|max|bal|eco|reduced", переключатель: data-calm-b */
addEventListener('click',e=>{
  const q=e.target.closest('[data-quality-b]');if(q){NOXx.quality(q.dataset.qualityB);return}
  const c=e.target.closest('[data-calm-b]');if(c){NOXx.calm()}
});

reduce.addEventListener?.('change',apply);
addEventListener('resize',()=>{if(saved==='auto')apply()});

apply();
NOXx.calm(get(CKEY,'0')==='1');
})();
/* H10 · R1-DSG-04, R2-DS-04: высокий контраст (класс hc) и смена темы/цвета через View Transitions с откатом на обычный клик */
(()=>{
const get=()=>{try{return localStorage.getItem('nox.hc')==='1'}catch(e){return false}};
NOXx.hc=on=>{const v=on===undefined?!get():!!on;try{localStorage.setItem('nox.hc',v?'1':'0')}catch(e){}document.body.classList.toggle('hc',v);return v};
document.body.classList.toggle('hc',get()||matchMedia('(prefers-contrast:more)').matches);
let pass=false;
document.addEventListener('click',e=>{
  if(pass||!document.startViewTransition||matchMedia('(prefers-reduced-motion:reduce)').matches||document.body.classList.contains('calm'))return;
  const b=e.target.closest?.('[data-theme-b],[data-color-b]');if(!b)return;
  e.stopImmediatePropagation();e.preventDefault();
  const root=document.documentElement;root.style.setProperty('--vt-x',(e.clientX||innerWidth/2)+'px');root.style.setProperty('--vt-y',(e.clientY||innerHeight/2)+'px');
  document.startViewTransition(()=>{pass=true;try{b.click()}finally{pass=false}});
},true);
})();
