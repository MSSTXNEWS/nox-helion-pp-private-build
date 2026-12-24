/* H10: непрерывное движение плиток, карточек и кнопок (R3-014, RDY-03).
   Каждому элементу назначается один из 10 видов движения и один из 10 темпов по хешу его идентификатора.
   Соседние элементы не получают одинаковый вид. Движение — отдельный слой ::before (pointer-events:none),
   поэтому зона нажатия не смещается. CSS-анимация идёт только у живых элементов (класс h10-live из NOXx.live). */
(()=>{
const SEL='#main .tl,#main .card,#main .mb,#main .st-t,#main .mosaic .tl,#rolesx .tl,#studios .tl,#services .card';
/* 10 видов движения (соответствуют @keyframes h10-mv1…h10-mv10 в x/h10-main.css) */
const KINDS=10;
/* 10 несоизмеримых темпов, секунды одного цикла */
const TEMPO=[6.1,7.3,8.7,9.9,11.3,12.7,14.1,15.3,16.9,18.5];
const hash=s=>{let h=2166136261;for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619)}return h>>>0};
const ident=el=>(el.id||el.getAttribute('aria-label')||el.dataset.t||el.textContent||'').trim().slice(0,80)+'|'+(el.parentElement?.id||el.parentElement?.className||'');

function assign(root=document){
  root.querySelectorAll(SEL).forEach(el=>{
    if(el.dataset.mv)return;
    const h=hash(ident(el));
    let kind=h%KINDS+1;
    const prev=el.previousElementSibling;
    if(prev&&prev.dataset.mv===String(kind))kind=kind%KINDS+1;   /* соседний не совпадает */
    el.dataset.mv=String(kind);
    el.style.setProperty('--mv-d',TEMPO[(h>>>5)%TEMPO.length]+'s');
    el.classList.add('h10-mv');
    if(window.NOXx?.live)NOXx.live(el);
  });
}

let t=0;
new MutationObserver(()=>{clearTimeout(t);t=setTimeout(assign,350)}).observe(document.body,{childList:true,subtree:true});
assign();
})();
