/* H02. R3-021: меню категорий. От 701 px — панель 420 px справа; меньше — нижняя шторка 85dvh (CSS в x/h02-main.css).
   Поиск, фильтр по классу, сортировка по названию и недавним, закрепление (nox.pin). Список берётся из реестра NOXx.actions(). */
(()=>{
const W=window,D=document,X=W.NOXx=W.NOXx||{};
const get=(k,d)=>{try{const v=JSON.parse(localStorage.getItem(k));return v??d}catch(e){return d}};
const put=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const norm=s=>String(s||'').toLowerCase().replace(/ё/g,'е');
/* недавние: заголовки действий, которые запускали из меню или палитры */
X.recentPush=t=>put('nox.recent',[t,...get('nox.recent',[]).filter(x=>x!==t)].slice(0,30));
const sec=D.createElement('section');sec.id='h2cat';sec.hidden=true;sec.setAttribute('role','dialog');sec.setAttribute('aria-label','Категории');
sec.innerHTML='<header class="h2c-h"><input type="search" class="h2c-q" placeholder="Поиск по категориям" aria-label="Поиск по категориям"><select class="h2c-f" aria-label="Фильтр по классу"><option value="">Все классы</option></select><select class="h2c-s" aria-label="Сортировка"><option value="name">По названию</option><option value="recent">Недавние</option></select><button type="button" class="h2c-x" aria-label="Закрыть"><span data-r3-icon="x">✕</span></button></header><ul class="h2c-l" role="listbox"></ul>';
D.body.appendChild(sec);
const q=s=>sec.querySelector(s),ul=q('.h2c-l');
q('.h2c-f').insertAdjacentHTML('beforeend',(X.CLASSES||[]).map(c=>`<option value="${c}">${c}</option>`).join(''));
function rows(){
 const txt=norm(q('.h2c-q').value).trim(),cls=q('.h2c-f').value,srt=q('.h2c-s').value;
 const rec=get('nox.recent',[]),pin=get('nox.pin',[]);
 const list=(X.actions?X.actions():[]).filter(a=>a.title&&(!cls||a.class===cls)&&(!txt||norm(a.title+' '+(a.aliases||[]).join(' ')).includes(txt)));
 const at=a=>{const i=rec.indexOf(a.title);return i<0?1e9:i};
 list.sort((a,b)=>(pin.includes(b.title)-pin.includes(a.title))||(srt==='recent'?at(a)-at(b):a.title.localeCompare(b.title,'ru')));
 ul.innerHTML='';
 if(!list.length){const li=D.createElement('li');li.className='h2c-none';li.textContent='Нет совпадений';ul.appendChild(li);return}
 list.forEach(a=>{
  const li=D.createElement('li');li.setAttribute('role','option');
  const b=D.createElement('button');b.type='button';b.className='h2c-go';
  b.innerHTML='<span></span><small></small>';b.querySelector('span').textContent=a.title;b.querySelector('small').textContent=a.holdReason?'HOLD: '+a.holdReason:a.class;
  b.onclick=()=>{const hold=!a.run;if(hold){X.toast&&X.toast('HOLD: '+(a.holdReason||'нет обработчика'));return}X.recentPush(a.title);close();a.run()};
  const p=D.createElement('button');p.type='button';p.className='h2c-pin';const on=pin.includes(a.title);p.setAttribute('aria-pressed',on);p.setAttribute('aria-label',(on?'Открепить ':'Закрепить ')+a.title);p.textContent=on?'★':'☆';
  p.onclick=()=>{const v=get('nox.pin',[]);put('nox.pin',v.includes(a.title)?v.filter(x=>x!==a.title):[...v,a.title]);rows()};
  li.append(b,p);ul.appendChild(li);
 });
}
function open(){if(X.r2)X.r2.set('h2cat',true);else{sec.hidden=false;D.body.classList.add('h2c-on')}rows();q('.h2c-q').focus()}
function close(){if(X.r2)return X.r2.set('h2cat',false);sec.hidden=true;D.body.classList.remove('h2c-on')}
q('.h2c-q').addEventListener('input',rows);q('.h2c-f').addEventListener('change',rows);q('.h2c-s').addEventListener('change',rows);
q('.h2c-x').onclick=close;
X.catMenu={open,close,rows};
})();
