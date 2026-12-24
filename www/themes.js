/* Темы (графит с янтарём по умолчанию), живые картинки только на виду, 6 кнопок внизу телефона */
(()=>{
const LIVE=new Set('e_atelier e_board e_books e_cinema e_council e_dispatch e_downloads e_install e_mind e_music e_new e_projects e_roles e_services e_studios2 e_tasks2 e_training e_universe e_voice e_worlds helion chat server know synapse tasks'.split(' '));
const still=matchMedia('(prefers-reduced-motion:reduce)');
/* роли: у каждой плитки своя сцена */
const ARTS=[...LIVE];const num=new Map();
document.querySelectorAll('#rolesx .tl').forEach(t=>{const n=t.dataset.t;if(!num.has(n))num.set(n,num.size);const a=ARTS[num.get(n)%ARTS.length];
 t.querySelectorAll('.flow i').forEach(i=>i.style.backgroundImage=`url("${a}.jpg")`);const u=t.querySelector('.flow u');if(u){u.style.webkitMaskImage=u.style.maskImage=a.startsWith('e_')?`url("${a}.png")`:'none';if(!a.startsWith('e_'))u.style.display='none'}});
/* живые картинки */
const seen=new Set();
const nameOf=n=>(n.style.backgroundImage.match(/([\w-]+)\.(?:jpg|webp)/)||[])[1];
function paint(n){const a=nameOf(n);if(!LIVE.has(a)||!n.parentElement)return;const on=seen.has(n)&&[...seen].indexOf(n)<40&&!still.matches&&!document.body.classList.contains('paused')&&!document.body.classList.contains('covered'),u=`url("${a}.jpg")`;if(n.style.backgroundImage!==u)n.style.backgroundImage=u;n.parentElement.classList.toggle('live',on)}
const io=new IntersectionObserver(es=>es.forEach(e=>{e.isIntersecting?seen.add(e.target):seen.delete(e.target);paint(e.target)}));
const watched=new WeakSet();
const scan=()=>document.querySelectorAll('[style*=".jpg"],[style*=".webp"]').forEach(n=>{if(!watched.has(n)&&LIVE.has(nameOf(n))&&/^(B|I|SPAN)$/.test(n.tagName)){watched.add(n);io.observe(n)}});
scan();new MutationObserver(scan).observe(document.body,{childList:true,subtree:true});
new MutationObserver(()=>seen.forEach(paint)).observe(document.body,{attributes:true,attributeFilter:['class']});
/* темы */
/* ядра: [название, акцент, вид 0 лава·1 металл·2 жидкое солнце, тело, свечение, переливы, жилы] */
window.NOXCORES={
nox:['Чёрная лава','#d9a45a',1,[.085,.075,.105],[1,.42,.1],.8,.7],
amber:['Янтарная лава','#ff9d3d',0,[1,.8,.6],[1,.42,.06],.3,1],
obsidian:['Фиолетовый обсидиан','#b9a7d8',2,[.07,.06,.1],[.45,.36,.7],.8,0],
mercury:['Жидкий хром','#c9d3dc',1,[.82,.86,.92],[.55,.68,.85],.25,0],
gold:['Золото','#f0c25a',1,[1,.72,.26],[1,.62,.14],.08,.15],
bronze:['Бронза','#d08a55',1,[.72,.4,.22],[.2,.75,.58],.15,.7],
opal:['Опал','#e6b6d6',1,[.75,.74,.8],[.8,.55,.85],1,0],
emerald:['Изумруд','#2fd08a',2,[.02,.55,.28],[.12,1,.55],.12,0],
sapphire:['Сапфир','#5b8cff',2,[.04,.16,.75],[.25,.52,1],.12,0],
ruby:['Рубин','#ff4d63',2,[.68,.02,.09],[1,.13,.2],.1,0],
amethyst:['Аметист','#b77cff',2,[.38,.1,.66],[.72,.35,1],.3,0],
diamond:['Белое солнце','#dfefff',2,[.62,.68,.76],[.68,.84,1],.9,.2]};
Object.assign(window.NOXCORES,{
hudaqua:['HUD бирюза и фиолет','#3fe0d0',2,[.06,.2,.42],[.16,.9,.85],.5,0],
hudcyan:['HUD циан модули','#35c8ff',1,[.1,.2,.28],[.15,.75,1],.2,.2],
hudneon:['HUD неон пурпур','#ff4fd8',2,[.3,.04,.5],[1,.2,.8],.3,0],
hudduo:['HUD фиолет и янтарь','#ffab47',2,[.28,.08,.55],[1,.55,.14],.6,0]});
window.NOXHUD=['hudaqua','hudcyan','hudneon','hudduo'];
window.NOXSCENES={arena:['Арена Харконненов','#d9d4ca','pics/fon_arena.webp','pics/fon_arena_p.webp'],bastion:['Чёрный бастион','#e8e2d4','pics/fon_bastion.webp','pics/fon_bastion_p.webp'],kanyon:['Каньон знамён','#e0453a','pics/fon_kanyon.webp','pics/fon_kanyon_p.webp'],korabli:['Парящие корабли','#cfcac0','pics/fon_korabli.webp','pics/fon_korabli_p.webp'],citw:['Белая цитадель','#e6b261','pics/fon_citadel_white.webp'],citb:['Чёрная цитадель','#d8d4cc','pics/fon_citadel_black.webp']};
window.NOXFORMS={forms:['Живые фигуры · золото','#e6b261'],formsb:['Живые фигуры · хром','#cfd6e4'],formsr:['Живые фигуры · алые','#ff5a45']};
const T={...window.NOXFORMS,...Object.fromEntries(Object.entries(window.NOXSCENES).map(([k,v])=>[k,[v[0],v[1]]])),...Object.fromEntries(Object.entries(window.NOXCORES).map(([k,v])=>[k,[v[0],v[1]]])),blacksun:['Чёрное солнце','#d8d4cc'],light:['Свет','#c2410c'],helion:['HELION','#ff8656'],chronos:['CHRONOS','#e1ad56'],somnium:['SOMNIUM','#5148c4'],forge:['FORGE','#ff5b4d'],synapse:['SYNAPSE','#00d2e4']};
const R=document.documentElement.style,P=['--bg','--card','--fg','--mu','--acc'];
function theme(k,keep=true){if(!document.getElementById('hv')){const v=document.createElement('video');v.id='hv';v.muted=true;v.hidden=true;document.body.appendChild(v)}if(!T[k])k='nox';P.forEach(p=>R.removeProperty(p));
 if(k==='light'){world('helion');['#eadfcb','#f7f0e1','#1d1610','#655645','#a2441a'].forEach((v,i)=>R.setProperty(P[i],v))}
 else{const own=k==='blacksun'||k in window.NOXCORES||k in window.NOXSCENES||k in window.NOXFORMS;world(own?'helion':k);R.setProperty('--acc',T[k][1]);if(own)['#050407','rgba(16,13,19,.55)','#ece8e2','#a49f98'].forEach((v,i)=>R.setProperty(P[i],v))}
 document.body.dataset.theme=k;document.body.classList.toggle('light',k==='light');paintColor();
 document.querySelectorAll('[data-theme-b]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.themeB===k));
 if(keep)try{localStorage.setItem('nox.theme2',k)}catch(e){}}
/* 5 цветов поверх любой темы: [на светлой, на тёмной] */
const CL={'Янтарь':['#a2441a','#ff9d3d'],'Кровь':['#8e1f17','#ff5b4d'],'Медь':['#7d5418','#e1ad56'],'Олива':['#4f5c22','#b6c45a'],'Сталь':['#245766','#5fc3d6']};
let color='';try{color=localStorage.getItem('nox.color')||''}catch(e){}
function paintColor(){const c=CL[color];if(c)R.setProperty('--acc',c[document.body.classList.contains('light')?0:1]);document.body.dataset.color=c?color:'';document.querySelectorAll('[data-color-b]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.colorB===color))}
addEventListener('click',e=>{const b=e.target.closest('[data-color-b]');if(!b)return;color=color===b.dataset.colorB?'':b.dataset.colorB;try{localStorage.setItem('nox.color',color)}catch(x){}theme(document.body.dataset.theme,false)});
const colors=()=>'<div class="themes colors" role="group" aria-label="Цвет">'+Object.entries(CL).map(([n,c])=>`<button type="button" data-color-b="${n}" aria-pressed="false" style="--c:${c[0]}"><i></i>${n}</button>`).join('')+'</div>';
const row=()=>'<div class="themes">'+Object.entries(T).map(([k,[n,c]])=>`<button data-theme-b="${k}" style="--c:${c}"><i></i>${n}</button>`).join('')+'</div>';
/* выбор темы — только в меню «Ещё», на главной не нужен */
const mf=document.querySelector('#mr .mf');if(mf){mf.innerHTML=row()+colors()+'<div class="themes"><button data-s="kino">Кино</button><button data-s="oled">OLED</button></div>';mf.style.flexWrap='wrap'}
const sw=document.querySelector('#mr .mh .sw');if(sw){sw.innerHTML='<small>Темы и разделы</small>'}
addEventListener('click',e=>{const b=e.target.closest('[data-theme-b]');if(b)theme(b.dataset.themeB)});
/* по умолчанию светлая тема (слово владельца 24.12) */
let first='nox';try{first=localStorage.getItem('nox.theme2')||'nox'}catch(e){}theme(first,false);
/* телефон: Главная · Дашборды · Резонанс · Задачи · Поиск · Ещё */
const foot=document.querySelector('#foot');
foot.querySelectorAll('.f').forEach(f=>{if(['#home','#dash','#reso','#tasks'].includes(f.getAttribute('href')))f.classList.add('ph6')});
})();
