/* H10: общий цикл движения NOXx.live.
   Один requestAnimationFrame на всю страницу, не чаще 30 кадров в секунду, не более 40 живых элементов.
   Элемент становится живым, только когда он виден на экране. Пауза: скрытая вкладка, открытое окно поверх
   (body.covered), STOP (body.stopped), пауза (body.paused) и prefers-reduced-motion.
   Каждому живому элементу выставляется CSS-переменная --h10-t (секунды со своим темпом и фазой)
   и класс h10-live; CSS-анимации класса h10-live играют только у живых элементов. */
(()=>{
window.NOXx=window.NOXx||{};
const LIMIT=40, GAP=1000/30;
const reduce=matchMedia('(prefers-reduced-motion:reduce)');
const B=document.body;
const seen=new Set();   // видимые на экране (в порядке появления)
const live=new Set();   // живые (не больше LIMIT)
let raf=0, last=0;

const paused=()=>document.hidden||reduce.matches||/\b(paused|covered|stopped)\b/.test(B.className);

const release=el=>{if(!live.has(el))return;live.delete(el);el.classList.remove('h10-live');el.style.removeProperty('--h10-t')};

function admit(){
  // отпускаем тех, кто ушёл с экрана или отключён от страницы
  [...live].forEach(el=>{if(!seen.has(el)||!el.isConnected)release(el)});
  // берём видимых по очереди, пока есть место
  for(const el of seen){
    if(live.size>=LIMIT)break;
    if(live.has(el))continue;
    live.add(el);el.classList.add('h10-live');
  }
  ensure();
}

function frame(ms){
  if(paused()){raf=0;return}
  raf=requestAnimationFrame(frame);
  if(ms-last<GAP)return;
  last=ms;
  const t=ms/1000;
  live.forEach(el=>{
    if(!el.isConnected){release(el);return}
    el.style.setProperty('--h10-t',(t*el._h10k+el._h10p).toFixed(3));
  });
}

function ensure(){
  if(!raf&&live.size&&!paused())raf=requestAnimationFrame(frame);
}

const io=new IntersectionObserver(es=>{
  es.forEach(e=>{e.isIntersecting?seen.add(e.target):seen.delete(e.target)});
  admit();
});

/* NOXx.live(элемент): взять элемент в общий цикл; возвращает true, если элемент принят в наблюдение */
NOXx.live=el=>{
  if(!el||el.nodeType!==1)return false;
  if(!el._h10){
    el._h10=1;
    el._h10k=.55+Math.random()*.9;   /* у каждого свой темп */
    el._h10p=Math.random()*12.56;    /* и своя фаза */
    io.observe(el);
  }
  return true;
};
/* NOXx.liveRelease(элемент): убрать из цикла навсегда (например, при уничтожении виджета) */
NOXx.liveRelease=el=>{if(!el)return;io.unobserve(el);seen.delete(el);release(el);el._h10=0};
/* сколько элементов живут сейчас (для проверки предела 40) */
NOXx.liveCount=()=>live.size;
NOXx.liveLimit=LIMIT;

/* смена состояния страницы: пауза, открытое окно, STOP, reduced-motion */
new MutationObserver(()=>{if(!paused())ensure()}).observe(B,{attributes:true,attributeFilter:['class']});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)ensure()});
reduce.addEventListener?.('change',()=>{if(reduce.matches)[...live].forEach(release);else admit()});
})();
