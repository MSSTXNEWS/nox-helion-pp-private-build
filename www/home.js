/* Главная: живые плитки разных размеров (ref06–11, ref25). Данные только настоящие (браузер, localStorage, сервер через NOXbus). Нет источника — «Нет данных». */
(()=>{
const st=document.getElementById('start'),after=st&&st.querySelector('.st-run');if(!st||!after)return;
const $=(s,r=document)=>r.querySelector(s),esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem(k))??d}catch(e){return d}};
const still=matchMedia('(prefers-reduced-motion:reduce)').matches,idle=()=>/\b(paused|covered)\b/.test(document.body.className)||document.hidden;
const openT=n=>{const t=[...document.querySelectorAll('.tl')].find(x=>x.dataset.t===n);t?t.click():window.NOXpage(n)};
/* кино-кадры (фото, pics/SOURCES.md); плитки без кадра берут прежнюю home_*.webp */
const CINE={reso:'pics/cine_dome_s.webp',roles:'pics/cine_monolith_s.webp',studio:'pics/cine_glass_s.webp',tasks:'pics/cine_guard_s.webp',clock:'pics/cine_bridge_s.webp',cal:'pics/cine_stairs_s.webp',gal:'pics/cine_tower_grid_s.webp',weather:'pics/cine_concrete_prow_s.webp'},pic=c=>CINE[c]||'pics/home_'+c+'.webp';
const T=(cls,tint,head,body,go)=>`<div class="t-${cls}" role="button" tabindex="0" data-go="${go}" aria-label="${head}"><i class="pic" style="background-image:url(${pic(cls)})"></i><i class="veil" style="--c:${tint}"></i><h3>${head}</h3>${body}</div>`;
const hm=document.createElement('div');hm.className='hm';
hm.innerHTML=[
 T('reso','#a2441acc','Резонанс','<div><strong>Разговор с NOX</strong><small data-v="last"></small></div>','s:reso'),
 T('clock','#5c4324cc','Сейчас','<div><strong data-v="time"></strong><small data-v="date"></small></div>','p:Время в мире'),
 T('cal','#7a1f16cc','Календарь','<div><strong data-v="day"></strong><small data-v="wd"></small></div>','p:Календарь'),
 T('weather','#8a6a3acc','Погода','<div><strong data-v="temp">—</strong><small data-v="city">Нет данных</small></div>','p:Погода'),
 T('load','#1c1a18e6','Нагрузка','<div class="ch" data-ch="spark"></div>','s:dash'),
 T('studio','#c2571c99','Студии','<div><strong data-v="studio">—</strong><small data-v="sname">мастерских</small></div>','s:studios'),
 T('rings','#1c1a18e6','Приборы','<div class="ch" data-ch="rings"></div>','s:dash'),
 T('tasks','#6b2f2acc','Задачи','<div><strong data-v="tasks">0</strong><small data-v="task1">Открытых задач нет</small></div>','s:widgets'),
 T('roles','#3b3f45cc','Роли','<div><strong data-v="rn">58</strong><small data-v="role"></small></div>','s:rolesx'),
 T('gal','#00000000','Галерея работ','<small data-v="gal">Ваши работы из Дизайнера и графика миров</small>','gal'),
 T('news','#5c4324e6','Новости','<small data-v="news">Открыть ленту</small>','p:Новости'),
 T('fx','#7a4a16e6','Курсы','<small data-v="fx">Курсы ЦБ</small>','p:Курсы'),
 T('music','#1c1a18cc','Музыка','<div class="eqz">'+Array.from({length:22},(_,i)=>`<i style="--d:${(.5+((i*.37)%1)*.9).toFixed(2)}s"></i>`).join('')+'</div>','t:Музыка')].join('');
after.after(hm);
const go=(g,el)=>{const[k,v]=g.split(':');if(g==='gal')return window.NOXgallery(load('nox.r.gal',[]).map(src=>({src,width:480,height:270})).concat(['pics/cine_tower_grid.webp','pics/cine_glass.webp','pics/cine_monolith.webp','pics/cine_concrete_prow.webp','pics/cine_bridge.webp','pics/cine_dome.webp','pics/cine_stairs.webp','pics/cine_guard.webp','helion.jpg','chronos.jpg','somnium.jpg','forge.jpg','synapse.jpg'].map(src=>({src}))));if(k==='s')window.go(v);else if(k==='p')window.NOXpage(v);else openT(v)};
hm.addEventListener('click',e=>{const t=e.target.closest('[data-go]');if(t){e.stopPropagation();go(t.dataset.go)}});
hm.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){const t=e.target.closest('[data-go]');if(t){e.preventDefault();go(t.dataset.go)}}});
const V=k=>$(`[data-v="${k}"]`,hm),put=(k,v)=>{const n=V(k);if(n&&n.textContent!==String(v))n.textContent=v};
const data=()=>{const d=new Date();put('time',d.toLocaleTimeString('ru-RU'));put('date',d.toLocaleDateString('ru-RU',{day:'numeric',month:'long'}));put('day',d.getDate());put('wd',d.toLocaleDateString('ru-RU',{weekday:'long'}));
 const t=load('nox.tasks',[]).filter(x=>!x[1]);put('tasks',t.length);put('task1',t[0]?t[0][0]:'Открытых задач нет');
 const m=document.querySelectorAll('#log .msg');put('last',m.length?m[m.length-1].textContent.slice(0,80):'');
 const w=$('#if-w .now strong');if(w){put('temp',w.textContent);put('city',$('#if-w .now span').textContent.split('·')[0])}
 const n=$('#if-news li a');if(n)put('news',n.textContent);const f=$('#if-fx dd');if(f)put('fx','USD '+f.textContent)};
data();setInterval(()=>{if(!idle())data()},1000);
/* запас для смены картинок: плитка берёт первую свободную и возвращает её в конец очереди — две плитки не показывают одно и то же */
let rot=0;const spare=Array.from({length:16},(_,i)=>'pics/func_'+String(i).padStart(2,'0')+'.webp'),dark=/home_(clock|rings|music)|func_(01|04|09|15)/;
const paint=(p,src)=>{p.style.backgroundImage=`url(${src})`;p.classList.toggle('dk',dark.test(src))};
[...hm.children].forEach(t=>paint(t.querySelector('.pic'),pic(t.className.slice(2).split(' ')[0])));
/* плитки меняют картинку и подпись каждая в своём темпе */
const names=[...document.querySelectorAll('#studios .tl:not([aria-hidden])')].map(t=>t.dataset.t),roles=[...document.querySelectorAll('#rolesx .tl:not([aria-hidden])')].map(t=>t.dataset.t);
put('rn',roles.length);
[...hm.children].forEach((t,i)=>{const key=t.className.slice(2).split(' ')[0],own=pic(key);let alt='';const next=()=>{setTimeout(next,4200+i*730+(i*613%2600));if(idle()||still||document.body.classList.contains('eco')&&i%3)return;
 if(!CINE[key]){const p=t.querySelector('.pic');if(alt){spare.push(alt);alt='';paint(p,own)}else{alt=spare.shift();paint(p,alt)}p.animate([{opacity:.15},{opacity:1}],{duration:900})}
 if(t.classList.contains('t-studio')&&names.length){put('studio',names[(rot++)%names.length]);put('sname',names.length+' мастерских')}
 if(t.classList.contains('t-roles'))put('role',roles[(rot++)%roles.length]||'')};setTimeout(next,1500+i*400)});
put('role',roles[0]||'');
/* мини-графики: источника нет (нагрузка и приборы берутся с сервера через NOXbus, пока не подключены) -> «Нет данных», без выдуманных линий */
[$('[data-ch=spark]',hm),$('[data-ch=rings]',hm)].forEach(c=>{if(c)c.innerHTML='<small class="nd">Нет данных</small>'});
/* объём под курсором: vanilla-tilt (только мышь) */
if(matchMedia('(pointer:fine)').matches&&!still)window.NOXneed('tilt/vanilla-tilt.min.js').then(()=>VanillaTilt.init([...hm.children],{max:6,speed:500,glare:true,'max-glare':.18,scale:1.015})).catch(()=>{});
})();
/* герой главной: кино-кадр (фото + дорисовка, pics/SOURCES.md); прежнее видео colossus.mp4 перекрывало бы кадр и отключено */
(()=>{const bg=document.querySelector('#start .st-hero>b');if(!bg)return;
const F=['monolith','dome','glass','concrete_prow','guard','tower_grid'].map(n=>'pics/cine_'+n+'.webp');
const next=bg.cloneNode(false);bg.after(next);const L=[bg,next];L.forEach(l=>l.classList.add('raw','cin'));
let i=0,cur=0;const show=(l,src)=>{l.style.backgroundImage=`url(${src})`;l.style.animation='none';l.offsetWidth;l.style.animation='';l.classList.add('on')};
show(bg,F[0]);
if(!matchMedia('(prefers-reduced-motion:reduce)').matches)setInterval(()=>{if(document.hidden||/\b(paused|covered)\b/.test(document.body.className))return;
  const src=F[i=(i+1)%F.length],im=new Image();im.onload=()=>{L[cur].classList.remove('on');cur^=1;show(L[cur],src)};im.src=src},9000);
})();
