/* H1: мозаика главной (ref01–11). Живая мозаика .hm уже есть (home.js) — здесь: hover-карточка, полка «Продолжить», картинки. */
(()=>{
const K=window.NOXK,hm=K.q('#start .hm');if(!hm)return;
/* CONFIG: ключ плитки (класс после t-) -> [pics/home_*.webp из MANIFEST, описание]. */
const CFG={reso:['pics/cine_dome_s.webp','Разговор с NOX'],clock:['pics/cine_bridge_s.webp','Время и даты'],cal:['pics/cine_stairs_s.webp','Календарь'],weather:['pics/cine_concrete_prow_s.webp','Погода в вашем городе'],load:['pics/home_load.webp','Нагрузка'],studio:['pics/cine_glass_s.webp','Мастерские'],rings:['pics/home_rings.webp','Приборы'],tasks:['pics/cine_guard_s.webp','Ваши задачи'],roles:['pics/cine_monolith_s.webp','Роли разума'],gal:['pics/cine_tower_grid_s.webp','Ваши работы'],news:['pics/home_news.webp','Лента новостей'],fx:['pics/home_fx.webp','Курсы валют'],music:['pics/home_music.webp','Музыка']};
/* 1) hover 400 мс -> карточка 320x380 (R3-006). Долгое нажатие уже есть в странице. */
if(matchMedia('(hover:hover) and (pointer:fine)').matches){
 const card=K.el('div','h1-card');card.hidden=true;card.setAttribute('role','dialog');document.body.appendChild(card);let t,cur;
 const hide=()=>{clearTimeout(t);card.hidden=true;cur=null};
 const show=tile=>{const k=(tile.className.match(/\bt-(\w+)/)||[])[1],c=CFG[k];if(!c)return;cur=tile;
  card.innerHTML=`<i style="background-image:url(${c[0]})"></i><h3>${tile.getAttribute('aria-label')}</h3><p>${c[1]}</p><button data-a="open">Открыть</button><button data-a="pin">Закрепить</button>`;
  card.hidden=false;const r=tile.getBoundingClientRect(),w=320,h=380;
  card.style.left=Math.max(8,Math.min(innerWidth-w-8,r.right+8+w<innerWidth?r.right+8:r.left-w-8))+'px';card.style.top=Math.max(8,Math.min(innerHeight-h-8,r.top))+'px'};
 hm.addEventListener('pointerover',e=>{const tile=e.target.closest('.hm>*');if(!tile||tile===cur)return;hide();t=setTimeout(()=>show(tile),400)});
 const out=e=>{const to=e.relatedTarget;if(to&&(card.contains(to)||cur&&cur.contains(to)))return;hide()};
 hm.addEventListener('pointerleave',out);card.addEventListener('pointerleave',out);K.q('#main').addEventListener('scroll',hide,{passive:true});
 addEventListener('keydown',e=>e.key==='Escape'&&hide());
 card.addEventListener('click',e=>{const a=e.target.dataset.a,tile=cur;if(!a||!tile)return;
  if(a==='open')tile.click();else{const n=tile.getAttribute('aria-label').replace(/ · пример$/,''),k=(tile.className.match(/\bt-(\w+)/)||[])[1],g=tile.dataset.go||'';
   window.NOXfavAdd&&window.NOXfavAdd({n,a:CFG[k][0],s:g.startsWith('s:')?g.slice(2):g==='gal'?'start':''});e.target.textContent='Закреплено';return}hide()});
}
/* 2) полка «Продолжить» -> Swiper (свайп + стрелки). Кнопки те же, обработчики сохраняются. */
const run=K.q('#start .st-run'),list=run&&run.querySelector(':scope>div');
if(list&&K.once(list,'h1'))K.need('swiper/swiper-bundle.min.css','swiper/swiper-bundle.min.js').then(()=>{
 const box=K.el('div','swiper h1-sw');list.before(box);box.appendChild(list);list.classList.add('swiper-wrapper');[...list.children].forEach(b=>b.classList.add('swiper-slide'));
 box.append(K.el('div','swiper-button-prev'),K.el('div','swiper-button-next'));
 new Swiper(box,{slidesPerView:'auto',spaceBetween:8,freeMode:true,watchOverflow:true,navigation:{prevEl:box.querySelector('.swiper-button-prev'),nextEl:box.querySelector('.swiper-button-next')}});
});
})();
