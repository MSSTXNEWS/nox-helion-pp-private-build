/* H04: нижнее меню телефона. Картинки по таблице 6.6 (pics/*.webp), не значки. Купол Резонанса — main_00. */
(()=>{
const BAR=[['Главная','pics/home_clock.webp','home'],['Роли','pics/main_03.webp','rolesx'],['Студии','pics/main_02.webp','studios'],['Дашборды','pics/main_01.webp','dash'],['Задачи','pics/main_05.webp','widgets'],['Ещё','pics/main_07.webp',()=>document.body.classList.toggle('menus')]];
const box=document.createElement('div');box.id='dock';box.setAttribute('role','navigation');box.setAttribute('aria-label','Нижнее меню');
const bar=document.createElement('div');bar.className='bar';
const add=(x,to,cls)=>{const b=document.createElement('button');b.className=cls||'';b.title=x[0];b.type='button';
 const pic=document.createElement('b');pic.style.backgroundImage=`url(${x[1]})`;
 const cap=document.createElement('span');cap.textContent=x[0];b.append(pic,cap);
 b.onclick=e=>{e.stopPropagation();if(typeof x[2]==='string'){box.querySelectorAll('button').forEach(z=>z.classList.toggle('on',z===b));document.body.classList.remove('menus');window.go(x[2])}else x[2]()};to.appendChild(b)};
add(['Резонанс','pics/main_00.webp','reso'],box,'c');box.appendChild(bar);BAR.forEach(x=>add(x,bar));
document.body.appendChild(box);
})();
/* H04, второй проход: радиальное меню (R3-113) — долгое нажатие на купол, только на телефоне.
   Задержка — NOXx.LONG_PRESS_MS (x/h04-main.js). Пункты ведут на существующие маршруты window.go. */
(()=>{
const dome=document.querySelector('#dock .c');if(!dome)return;
const LP=(window.NOXx&&window.NOXx.LONG_PRESS_MS)||350;
const RAD=[['Главная','home'],['Роли','rolesx'],['Студии','studios'],['Дашборды','dash'],['Задачи','widgets']];
let timer=null,fan=null,fired=false;
const r2=()=>window.NOXx&&NOXx.r2;
const shut=()=>{clearTimeout(timer);if(fan){r2()&&r2().shutRadial();fan.remove();fan=null}};
const pick=route=>{shut();document.body.classList.remove('menus');if(window.go)window.go(route)};
const open=()=>{
 shut();
 const r=dome.getBoundingClientRect();const cx=r.left+r.width/2,cy=r.top;
 const R=Math.max(64,Math.min(120,cx-8,innerWidth-cx-8));
 fan=document.createElement('div');fan.className='h4-radial';fan.setAttribute('role','menu');
 RAD.forEach((x,i)=>{
  const a=(150-i*30)*Math.PI/180;/* дуга над куполом: от 150° до 30° */
  const b=document.createElement('button');b.type='button';b.setAttribute('role','menuitem');b.textContent=x[0];b.dataset.route=x[1];
  b.style.left=(cx+R*Math.cos(a))+'px';b.style.top=(cy-R*Math.sin(a)-8)+'px';
  if(!r2())b.onclick=e=>{e.stopPropagation();pick(x[1])};
  fan.append(b)});
 document.body.appendChild(fan);
 if(r2())r2().radial(fan,pick);/* zag menu: стрелки, Enter, выбор */
};
dome.addEventListener('pointerdown',()=>{fired=false;clearTimeout(timer);timer=setTimeout(()=>{fired=true;open()},LP)});
['pointerup','pointerleave','pointercancel'].forEach(t=>dome.addEventListener(t,()=>clearTimeout(timer)));
/* после долгого нажатия короткий клик по куполу не должен открывать Резонанс */
dome.addEventListener('click',e=>{if(fired){fired=false;e.stopImmediatePropagation();e.preventDefault();return}shut()},true);
document.addEventListener('pointerdown',e=>{if(fan&&!fan.contains(e.target)&&!dome.contains(e.target))shut()});
addEventListener('keydown',e=>{if(e.key==='Escape')shut()});
})();
