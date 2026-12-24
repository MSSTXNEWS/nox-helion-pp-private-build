/* Постоянный статус и STOP, поиск по всему (Ctrl+K), чипы разделов, «Сегодня», движение только на виду */
(()=>{
const el=h=>{const t=document.createElement('template');t.innerHTML=h.trim();return t.content.firstChild};
const bar=el('<div id="trust" role="toolbar" aria-label="Состояние и STOP"><span class="s"><b>OFFLINE</b>нет данных</span><button class="q" aria-label="Поиск"><svg class="ti2" data-r3-icon="magnifying-glass" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg></button><button class="pf" aria-label="Профиль"><svg class="ti2" data-r3-icon="user" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="10" r="3"/><path d="M7 20.662V19a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v1.662"/></svg></button><button class="ev" aria-label="События"><svg class="ti2" data-r3-icon="bell" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.3 21a2 2 0 0 0 3.4 0M3.3 15.3A1 1 0 0 0 4 17h16a1 1 0 0 0 .7-1.7C19.4 14 18 12.5 18 8A6 6 0 0 0 6 8c0 4.5-1.4 6-2.7 7.3"/></svg><i></i></button><button class="pz" aria-label="Пауза анимации"><svg class="ti2" data-r3-icon="pause" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg></button><button class="st2">STOP</button></div>');
document.body.appendChild(bar);
const on=(s,f)=>bar.querySelector(s).onclick=f;
on('.st2',()=>{NOXrun('STOP');go('reso')});
on('.ev',()=>go('events'));
on('.pf',()=>NOXpage('Настройки'));
on('.pz',()=>{const p=document.body.classList.contains('paused');NOXrun(p?'пуск':'пауза');$$('video').forEach(v=>p?v.play().catch(()=>{}):v.pause());bar.querySelector('.pz').innerHTML=p?'<svg class="ti2" data-r3-icon="pause" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>':'<svg class="ti2" data-r3-icon="play" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M6 4l14 8-14 8z"/></svg>'});
const count=()=>{const n=$$('#feed li').length;bar.querySelector('.ev i').textContent=n||'';bar.querySelector('.ev i').hidden=!n};
if($('#feed'))new MutationObserver(count).observe($('#feed'),{childList:true});count();
/* палитра */
const pal=el('<div id="pal" role="dialog" aria-modal="true" aria-label="Поиск и команды" hidden><div class="box"><div class="h2in"><input placeholder="Раздел, студия, роль · @роли · /команды" aria-label="Поиск и команды"><button type="button" class="h2v" aria-label="Голосовая команда" title="Голос"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg></button></div><div class="h2chips" role="group" aria-label="Подсказки (только заполняют поле)"></div><ul role="listbox"></ul></div></div>');
document.body.appendChild(pal);
const inp=pal.querySelector('input'),ul=pal.querySelector('ul');let hits=[],sel=0;
const low=s=>s.toLowerCase().replace(/ё/g,'е');
function index(){const m=new Map(),add=(n,k,f)=>{const key=low(n);if(n&&!m.has(key))m.set(key,{n,k,f})};
 [['home','Главная'],['reso','Резонанс'],['dash','Дашборды'],['studios','Студии'],['rolesx','Роли'],['funcs','Функции'],['widgets','Виджеты'],['reports','Отчёты'],['events','События'],['services','Сервисы'],['worlds','Миры']].forEach(([id,n])=>add(n,'раздел',()=>go(id)));
 ['Погода','Курсы','Новости','Карта осадков','Настройки'].forEach(n=>add(n,'раздел',()=>window.NOXpage(n)));
 $$('.card[data-go] strong').forEach(s=>add(s.textContent,'сервис',()=>s.closest('.card').click()));
 $$('.tl[data-t]').forEach(t=>add(t.dataset.t,t.closest('#rolesx')?'роль':t.closest('#funcs')?'функция':'плитка',()=>t.click()));
 [['Свет','light'],['HELION','helion'],['CHRONOS','chronos'],['SOMNIUM','somnium'],['FORGE','forge'],['SYNAPSE','synapse']].forEach(([n,k])=>add('Тема '+n,'настройки',()=>document.querySelector(`[data-theme-b="${k}"]`)?.click()));
 add('Удалить и очистить','настройки',()=>window.NOXpage('Настройки'));
 ['крупнее','мельче','пауза','пуск','отчёт','мир chronos','режим день'].forEach(c=>add(c,'команда',()=>NOXrun(c)));return[...m.values()]}
let all=[];
/* неверная раскладка: ghbdtn → привет и обратно; @ — роли, / — команды */
const EN="qwertyuiop[]asdfghjkl;'zxcvbnm,.",RU="йцукенгшщзхъфывапролджэячсмитьбю",swap=t=>[...t].map(c=>{let i=EN.indexOf(c);if(i>=0)return RU[i];i=RU.indexOf(c);return i>=0?EN[i]:c}).join('');
function draw(){const raw=inp.value.trim();
 if(window.NOXx&&NOXx.search){hits=NOXx.search.query(raw).map(x=>({n:x.title,k:x.holdReason?'HOLD: '+x.holdReason:x.class,f:x.run||(()=>NOXx.toast&&NOXx.toast(x.holdReason))}));
  if(!hits.length&&raw&&NOXx.search.fallbackAllowed(raw)){hits=[{n:'Передать как команду: '+raw,k:'NOX не подключён',f:()=>NOXrun(raw)}]}
  else if(!hits.length&&raw){hits=[{n:'Опасное действие из поиска не запускается',k:'нет результатов',f:()=>{}}]}
 }else{
  let q=low(raw),kind='';if(q[0]==='@'){kind='роль';q=q.slice(1)}else if(q[0]==='/'){kind='команда';q=q.slice(1)}
  const pool=kind?all.filter(x=>x.k===kind):all,find=q=>pool.filter(x=>low(x.n).includes(q)).sort((a,b)=>low(b.n).startsWith(q)-low(a.n).startsWith(q));
  hits=find(q);if(!hits.length&&q)hits=find(low(swap(q)));hits=hits.slice(0,q||kind?40:14);
  if(!hits.length&&q&&!/удал|очист|стер|сброс/i.test(raw)){hits=[{n:'Передать как команду: '+raw,k:'NOX не подключён',f:()=>NOXrun(raw)}]}
 }
 sel=0;ul.innerHTML='';hits.forEach((x,i)=>{const li=document.createElement('li');li.setAttribute('role','option');li.setAttribute('aria-selected',i===0);const a=document.createElement('span'),b=document.createElement('small');a.textContent=x.n;b.textContent=x.k;li.append(a,b);li.onclick=()=>run(i);ul.appendChild(li)})}
function show(){if(window.NOXx&&NOXx.search){NOXx.search.reset()}else all=index();pal.hidden=false;inp.value='';hi=-1;draw();chipsDraw();inp.focus()}
function hide(){pal.hidden=true;inp.blur()}
/* R2-NAV-09: история команд nox.cmd (до 100), подсказки-чипы из недавних (только заполняют поле), голос через NOXx.voice */
const hget=(k,d)=>{try{const v=JSON.parse(localStorage.getItem(k));return v??d}catch(e){return d}},hput=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const hist=()=>hget('nox.cmd',[]);let hi=-1;
function chipsDraw(){const box=pal.querySelector('.h2chips');box.innerHTML='';const off=hget('nox.chips','on')==='off';
 if(!off)hget('nox.recent',[]).slice(0,3).forEach(t=>{const b=document.createElement('button');b.type='button';b.textContent=t;b.onclick=()=>{inp.value=t;hi=-1;draw();inp.focus()};box.appendChild(b)});
 const tg=document.createElement('button');tg.type='button';tg.className='h2tg';tg.textContent=off?'подсказки: выкл':'подсказки: вкл';tg.onclick=()=>{hput('nox.chips',off?'on':'off');chipsDraw()};box.appendChild(tg)}
pal.querySelector('.h2v').onclick=()=>{if(window.NOXx&&NOXx.voice&&NOXx.voice.listen)NOXx.voice.listen();else window.NOXx&&NOXx.toast&&NOXx.toast('Голос: ждёт модуль NOXx.voice')};
function run(i){const h=hits[i];if(!h)return;const q=inp.value.trim();if(q)hput('nox.cmd',[q,...hist().filter(x=>x!==q)].slice(0,100));hide();document.body.classList.remove('menus');if(window.NOXx&&NOXx.recentPush&&h.n)NOXx.recentPush(h.n);h.f()}
on('.q',show);inp.oninput=draw;pal.onclick=e=>{if(e.target===pal)hide()};
$('#find').addEventListener('focus',e=>{e.target.blur();show()});
addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.code==='KeyK'){e.preventDefault();e.stopImmediatePropagation();show();return}
 if(pal.hidden)return;e.stopImmediatePropagation();
 if((e.key==='ArrowUp'||e.key==='ArrowDown')&&hist().length&&(!inp.value||inp.value===hist()[hi])&&(e.key==='ArrowUp'||hi>=0)){e.preventDefault();hi=Math.max(-1,Math.min(hist().length-1,hi+(e.key==='ArrowUp'?1:-1)));inp.value=hi<0?'':hist()[hi];draw();return}
 if(e.key==='Escape')hide();else if(e.key==='Enter'){e.preventDefault();run(sel)}else if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();sel=(sel+(e.key==='ArrowDown'?1:-1)+hits.length)%hits.length;[...ul.children].forEach((li,i)=>li.setAttribute('aria-selected',i===sel));ul.children[sel].scrollIntoView({block:'nearest'})}},true);
/* чипы разделов */
const C_=[['mainx','Разделы'],['studios','Студии'],['rolesx','Роли'],['funcs','Функции'],['widgets','Виджеты'],['reports','Отчёты'],['events','События']].filter(([id])=>$('#'+id));
const chips=el('<div id="chips" role="navigation" aria-label="Разделы каталога">'+C_.map(([id,n])=>`<button data-c="${id}">${n}</button>`).join('')+'</div>');
$('#mainx').before(chips);
chips.onclick=e=>{const b=e.target.closest('button');if(b)$('#'+b.dataset.c).scrollIntoView({block:'start'})};
const spy=new IntersectionObserver(es=>es.forEach(x=>{if(x.isIntersecting)$$('#chips button').forEach(b=>b.classList.toggle('on',b.dataset.c===x.target.id))}),{rootMargin:'-30% 0px -60% 0px'});C_.forEach(([id])=>spy.observe($('#'+id)));
/* «Сегодня»: только из ваших записей */
const today=el('<div id="today"></div>');chips.before(today);
function drawT(){let t=[];try{t=JSON.parse(localStorage.getItem('nox.tasks'))||[]}catch(e){}const open=t.filter(x=>!x[1]);
 today.innerHTML='<b>СЕГОДНЯ</b>';const s=document.createElement('span');s.textContent=open.length?open.slice(0,3).map(x=>x[0]).join(' · ')+(open.length>3?' · ещё '+(open.length-3):''):'Открытых задач нет';today.appendChild(s);const b=document.createElement('button');b.textContent='Задачи';b.onclick=()=>go('widgets');today.appendChild(b)}
drawT();new MutationObserver(drawT).observe($('#wg'),{childList:true,subtree:true});$('#widgets').addEventListener('change',()=>setTimeout(drawT,0));
/* двигаются только видимые плитки */
const vis=new IntersectionObserver(es=>es.forEach(x=>x.target.classList.toggle('off',!x.isIntersecting)));$$('.tl').forEach(t=>vis.observe(t));
})();
