/* Нагрузка: под открытым окном страница не рисуется; на слабом устройстве без видеокарты — лёгкий режим. */
(()=>{
const B=document.body,sheet=document.getElementById('sheet'),page=document.getElementById('page');
const videos=()=>[...document.querySelectorAll('#main video')];
const cover=()=>{const c=!!(sheet&&!sheet.hidden)||!!(page&&!page.hidden);if(c===B.classList.contains('covered'))return;B.classList.toggle('covered',c);videos().forEach(v=>c?v.pause():(!B.classList.contains('paused')&&!B.classList.contains('eco')&&v.offsetParent&&v.play().catch(()=>{})))};
const mo=new MutationObserver(cover);[sheet,page].forEach(e=>e&&mo.observe(e,{attributes:true,attributeFilter:['hidden']}));
/* замер: меньше 24 кадров в секунду два раза подряд — лёгкий режим (движение остаётся, дорогие эффекты выключены) */
let low=0;const measure=()=>{if(document.hidden||B.classList.contains('covered'))return setTimeout(measure,3000);let n=0;const t=performance.now();
 const f=()=>{n++;if(performance.now()-t<1500)return requestAnimationFrame(f);if(n/1.5<24)low++;else low=0;if(low>=2){B.classList.add('eco');videos().forEach(v=>v.pause());return}if(low)setTimeout(measure,500)};requestAnimationFrame(f)};
setTimeout(measure,2500);
/* кнопка «команда странице» переезжает в верхнюю панель и не закрывает содержимое */
const trust=document.getElementById('trust'),cmd=document.getElementById('cmd');
if(trust&&cmd){const b=document.createElement('button');b.className='cmdb';b.setAttribute('aria-label','Команда странице');b.textContent='›_';b.onclick=()=>{cmd.classList.toggle('open');cmd.querySelector('input').focus()};trust.querySelector('.q').before(b)}
})();
