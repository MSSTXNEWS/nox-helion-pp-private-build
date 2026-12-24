/* NOXK: общее для h1..h5. Подключается ПЕРЕД hN.js. */
(()=>{
const rm=matchMedia('(prefers-reduced-motion:reduce)');
window.NOXK={
 q:(s,r=document)=>r.querySelector(s), qa:(s,r=document)=>[...r.querySelectorAll(s)],
 el(tag,cls,html){const e=document.createElement(tag);if(cls)e.className=cls;if(html!=null)e.innerHTML=html;return e},
 still:()=>rm.matches, idle:()=>document.hidden||/\b(paused|covered)\b/.test(document.body.className),
 /* NOXneed из rdy.js грузит из vendor/ */
 need:(...l)=>window.NOXneed(...l),
 /* PICS: {ключ:'путь'} из kit/pics/MANIFEST.md. Нет ключа — берётся запасная картинка citadel */
 PICS:{}, pic(k,fallback){return this.PICS[k]||fallback},
 css(e){return getComputedStyle(document.body).getPropertyValue(e).trim()},
 /* один раз на элемент */
 once(e,key){if(!e||e.dataset['k'+key])return false;e.dataset['k'+key]=1;return true},
 /* пауза анимаций вне экрана: класс .k-off */
 watch(list){const io=new IntersectionObserver(es=>es.forEach(x=>x.target.classList.toggle('k-off',!x.isIntersecting)));list.forEach(e=>io.observe(e))}
};
const st=document.createElement('style');
st.textContent='.k-off,.k-off *,body.paused .k-live,body.paused .k-live::before,body.paused .k-live::after{animation-play-state:paused!important}@media(prefers-reduced-motion:reduce){.k-live,.k-live::before,.k-live::after{animation:none!important}}';
document.head.appendChild(st);
})();
