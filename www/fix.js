/* Замечания инспектора: I-14 (кнопки виджетов), I-16 (меню «Ещё» одним листом на телефоне). */
(()=>{
const wg=document.getElementById('wg');
if(wg){const run=()=>wg.querySelectorAll('.w h3 span').forEach(s=>{if(s.querySelector('.w-more'))return;const b=document.createElement('button');b.type='button';b.className='w-more';b.textContent='⋯';b.setAttribute('aria-label','Действия виджета');b.setAttribute('aria-expanded','false');
  b.onclick=e=>{e.stopPropagation();b.setAttribute('aria-expanded',s.closest('.w').classList.toggle('wed'))};s.append(b)});
 run();new MutationObserver(run).observe(wg,{childList:true})}
const l=document.getElementById('ml'),r=document.getElementById('mr');if(!l||!r)return;
const mq=matchMedia('(max-width:700px)'),kids=[...r.children],box=document.createElement('div');box.className='mm-all';
const sync=()=>{if(mq.matches){const x=r.querySelector('.mx')||l.querySelector('.mx');
  /* порядок листа: закрыть, разделы, продолжение, темы */
  const lf=l.querySelector(':scope>.mf');box.append(l.querySelector(':scope>.mh,.mm-all>.mh'),l.querySelector(':scope>.mg,.mm-all>.mg')||'',...kids.filter(k=>!k.classList.contains('mh')),...[lf||box.querySelector('.mf-l')].filter(Boolean));
  lf?.classList.add('mf-l');if(x){x.classList.add('mx-top');l.prepend(x)}l.append(box)}
 else if(box.isConnected){const x=l.querySelector('.mx');kids.forEach(k=>r.append(k));if(x){x.classList.remove('mx-top');r.querySelector('.mh').append(x)}[...box.children].forEach(k=>l.append(k));box.remove()}};
sync();mq.addEventListener('change',sync);
})();
