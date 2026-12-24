s=open('index.html').read()
def rep(a,b):
    global s
    assert a in s,a[:40]; s=s.replace(a,b,1)
# three menus slide out, page stays whole
rep(":root{--h:65;",":root{--h:65;") 
rep("header{top:0;height:var(--top);","header{top:0;transform:translateY(-101%);transition:transform .3s;height:var(--top);")
rep("footer{bottom:0;height:var(--bot);","footer{bottom:0;transform:translateY(101%);transition:transform .3s;height:var(--bot);")
rep("main{position:fixed;top:var(--top);bottom:var(--bot);left:0;right:0;","main{position:fixed;top:0;bottom:0;left:0;right:0;")
rep("#edge{position:fixed;left:0;top:var(--top);bottom:var(--bot);width:16px;z-index:30}","""header.open,footer.open{transform:none}
.hint{position:fixed;left:0;right:0;height:14px;z-index:19}.hint::after{content:"";position:absolute;left:42%;width:16%;height:4px;border-radius:2px;background:var(--acc);animation:glow 2.4s infinite}
#ht{top:0}#ht::after{top:3px}#hb{bottom:0}#hb::after{bottom:3px}
.stop{min-width:58px;height:34px;border:1px solid #d0604a;color:#f0907a;border-radius:8px;font-weight:600;flex:none}
.find{width:clamp(90px,22vw,320px);border:1px solid #fff2;border-radius:18px;padding:5px 12px;outline:0;min-width:0}
.cat{font-size:11px;letter-spacing:.2em;color:var(--acc);margin:14px 0 8px;text-transform:uppercase}
.st{position:absolute;right:8px;top:8px;font-size:10px;color:var(--mu);background:#000a;border-radius:8px;padding:1px 7px;z-index:2}
#edge{position:fixed;left:0;top:0;bottom:0;width:16px;z-index:30}""")
rep("nav{position:fixed;left:0;top:var(--top);bottom:var(--bot);","nav{position:fixed;left:0;top:0;bottom:0;")
rep('<span class="demo">ДЕМО: цифры — пример</span>','<input class="find" id="find" placeholder="Поиск разделов (Ctrl+K)" aria-label="Поиск разделов"><span class="demo">ДЕМО: цифры — пример</span>')
rep('<div class="met" id="met"></div></header>','<div class="met" id="met"></div><button class="stop tap" id="stop">STOP</button></header>\n<div class="hint" id="ht"></div><div class="hint" id="hb"></div>')
rep('<section id="services"><h2>Службы</h2><div class="cards" id="cards"></div></section>\n','')
rep('<section id="worlds">','<section id="services"><h2>Сервисы</h2><div id="cards"></div></section>\n<section id="worlds">')
a=s.index('/* bottom */'); b=s.index('/* worlds */')
s=s[:a]+r"""/* sections of the canon (ch. 4), each with a picture of what it does: [id,name,note,image,video] */
const C=[['Разговор и работа',[['reso','Резонанс','Разговор с NOX','chat','vault.mp4'],['voice','Голос','Живая речь','e_voice'],['council','Консилиум','Советники','e_council'],['roles','Роли','Исполнители по ролям','e_roles'],['tasks','Задачи','Что в работе','e_tasks2'],['board','Доска','Три колонки','e_board'],['projects','Проекты','Отдельные пространства','e_projects'],['dispatch','Диспетчер','Очередь ходов','e_dispatch'],['new','Новое','Начать','e_new']]],
['Знания и память',[['library','Библиотека','Архив и поиск','know'],['memory','Память','Факт и гипотеза','synapse'],['books','Книги','EPUB и PDF','e_books'],['mind','Самомодель','Почему так','e_mind'],['training','Обучение','Рост и дистилляция','e_training'],['universe','Конструктор вселенной','Граф узлов','e_universe']]],
['Творчество и досуг',[['studios','Студии','Мастерские','e_studios2'],['atelier','Ателье','Картинки по описанию','e_atelier'],['music','Музыка','Волна и плейлисты','e_music'],['cinema','Кинотеатр','Полка и плеер','e_cinema'],['worlds','Миры','Пять пространств','e_worlds']]],
['Система',[['monitor','Мониторинг','Карта, память, диск','server','reactor.mp4'],['swarm','Рой','Ряды исполнителей','tasks'],['downloads','Центр загрузок','Модели и файлы','e_downloads'],['install','Установка','Версия и откат','e_install']]]];
const ALL=C.flatMap(c=>c[1]),by=Object.fromEntries(ALL.map(x=>[x[0],x]));
$('#cards').innerHTML=C.map(([t,l])=>`<div class="cat">${t}</div><div class="cards">${l.map(([id,n,d,a,v])=>`<button class="card tap" id="c-${id}" data-go="${id}"><span class="st">Нет данных</span>${v?`<video autoplay muted loop playsinline poster="${a}.jpg" src="${v}"></video>`:art(a)}<span class="l"><strong>${n}</strong><small>${d}</small></span></button>`).join('')}</div>`).join('');
/* bottom: canon rail items */
const F=[['home','Главная','home','helion'],['services','Сервисы','world','e_services'],['reso','Резонанс','reso','chat'],['tasks','Задачи','task','e_tasks2'],['library','Библиотека','book','know'],['new','Новое','pen','e_new']];
$('#foot').innerHTML=F.map(([t,n,i,a])=>`<a href="#${t}" class="f tap${t==='reso'?' main':''}" title="${n}" aria-label="${n}" data-t="${t}"><i style="background-image:url(${a}.jpg)"></i>${ic(i)}</a>`).join('');
"""+s[b:]
a=s.index("$('#nav').innerHTML="); b=s.index("function scheme(s)")
s=s[:a]+r"""const thumb=a=>`<span style="width:28px;height:22px;border-radius:4px;flex:none;background:url(${a}.jpg) center/cover"></span>`;
$('#nav').innerHTML='<h4>РАЗДЕЛЫ</h4><a href="#home">'+thumb('helion')+'Главная</a><a href="#services">'+thumb('e_services')+'Сервисы</a>'+C.map(([t,l])=>`<h4>${t.toUpperCase()}</h4>`+l.map(([id,n,d,a])=>`<a href="#${id}">${thumb(a)}${n}</a>`).join('')).join('')+'<h4>МИР</h4><div class="sw">'+Object.entries(W).map(([k,w])=>`<button data-w="${k}">${w[0]}</button>`).join('')+'</div><h4>РЕЖИМ</h4><div class="sw">'+[['world','Мир'],['day','День'],['kino','Кино'],['oled','OLED']].map(([k,n])=>`<button data-s="${k}">${n}</button>`).join('')+'</div>';
"""+s[b:]
a=s.index("const nav=$('#nav');"); b=s.index("/* ripple */")
s=s[:a]+r"""/* three hidden menus: show on approach to the edge (tap on touch screens) */
function slide(el,...zones){let tm;const open=()=>{clearTimeout(tm);el.classList.add('open')},close=()=>{clearTimeout(tm);tm=setTimeout(()=>{if(!el.contains(document.activeElement)||!el.querySelector('input'))el.classList.remove('open')},350)};
zones.concat(el).forEach(z=>{z.addEventListener('pointerenter',open);z.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse')close()})});zones.forEach(z=>z.addEventListener('click',open))}
const nav=$('#nav'),top_=$('header'),bot=$('footer');slide(nav,$('#edge'));slide(top_,$('#ht'));slide(bot,$('#hb'));
const shut=()=>[nav,top_,bot].forEach(e=>e.classList.remove('open'));
$('#menu').addEventListener('click',()=>nav.classList.toggle('open'));
$('#main').addEventListener('pointerdown',shut);
addEventListener('keydown',e=>{if(e.key==='Escape'){document.activeElement.blur();shut()}if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();top_.classList.add('open');$('#find').focus()}});
function go(t){const el=$('#'+t)||$('#c-'+t);if(!el)return;el.scrollIntoView({block:el.id.startsWith('c-')?'center':'start'});shut();$$('#foot .f').forEach(f=>f.classList.toggle('on',f.dataset.t===t))}
document.addEventListener('click',e=>{const a=e.target.closest('a[href^="#"]'),g=e.target.closest('[data-go]');if(a){e.preventDefault();go(a.getAttribute('href').slice(1))}else if(g&&g.dataset.go==='reso')go('reso')});
$('#find').addEventListener('keydown',e=>{if(e.key!=='Enter')return;const q=e.target.value.trim().toLowerCase(),m=q&&ALL.find(x=>x[1].toLowerCase().includes(q));if(m){e.target.blur();go(m[0])}});
$('#stop').addEventListener('click',()=>{say('STOP: в макете останавливать нечего, сервер не подключён.');go('reso')});
"""+s[b:]
# drop the old section-scrolling handler if it survived
open('index.html','w').write(s)
