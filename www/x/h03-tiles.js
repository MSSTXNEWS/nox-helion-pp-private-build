/* H03 (волна 2): плитки из реестра NOXx, орб у ролей, кнопки карточки «Открыть / Закрепить / Ещё», синхронизация вкладок.
   Порядок подключения: после x/h02-registry.js и catalog.js. Без реестра файл ничего не меняет. Нет источника — «Нет данных» или HOLD с причиной. */
(()=>{
'use strict';
const X=window.NOXx;
if(!X||typeof X.actions!=='function')return;
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const load=(k,d)=>{try{return JSON.parse(localStorage.getItem('nox.'+k))??d}catch(e){return d}};
const save=(k,v)=>{try{localStorage.setItem('nox.'+k,JSON.stringify(v))}catch(e){}};
const toast=t=>X.toast?X.toast(t):null;

/* 1. Орб у каждой роли (R2-ROL-01). Декоративный, без данных. */
$$('#rolesx .tl').forEach(t=>{if(!t.querySelector('.orb'))t.insertAdjacentHTML('afterbegin','<i class="orb" aria-hidden="true"></i>')});

/* 2. Плитки для сущностей реестра, которых нет в разметке (R3-003). Заглушки «Нет данных» и страницы не берутся. */
const ENT=['миры','советники','органы','модели','мини-приложения','сервисы'];
const have=new Set($$('.tl[data-t]').map(t=>t.dataset.t));
const add=X.actions().filter(a=>ENT.includes(a.class)&&a.title!=='Нет данных'&&!have.has(a.title));
if(add.length){
  const shelf=document.createElement('div');shelf.className='shelf';shelf.dataset.regShelf='1';
  shelf.innerHTML='<h3>Из реестра</h3><div class="run low"></div>';
  shelf.querySelector('.run').innerHTML=add.map(a=>`<button class="tl tap" data-t="${esc(a.title)}" data-reg="${esc(a.id)}"><span class="faces"><span><span><strong>${esc(a.title)}</strong><small>${a.run?esc(a.group||a.class):'HOLD: '+esc(a.holdReason)}</small></span></span></span></button>`).join('');
  const host=$('#funcs')||$('#services');if(host)host.appendChild(shelf);
}
/* Клик по плитке реестра: без действия — причина, не запуск. Капчер, чтобы каталог не открыл окно. */
document.addEventListener('click',e=>{const t=e.target.closest('[data-reg]');if(!t)return;e.stopPropagation();e.preventDefault();
  const a=X.actions().find(x=>x.id===t.dataset.reg);if(!a)return;
  if(!a.run){toast(a.holdReason||'Нет данных: источник не подключён');return}
  a.run()},true);

/* 3. Карточка сущности: «Открыть / Закрепить / Ещё» (R3-006). Списки «Ещё» у ролей и студий разные. */
const sheet=$('#sheet');
const fill=()=>{
  const h=sheet&&sheet.querySelector('header2');if(!h||h.nextElementSibling?.classList.contains('ca'))return;
  const name=(h.querySelector('h2')||{}).textContent||'';
  const pinned=load('pin',[]).includes(name);
  const bar=document.createElement('div');bar.className='ca';
  bar.innerHTML=`<button data-ca="open">Открыть</button><button data-ca="pin">${pinned?'Открепить':'Закрепить'}</button><button data-ca="more" aria-expanded="false">Ещё</button><div class="cm" hidden></div>`;
  h.after(bar);
};
const moreList=(name,isRole)=>{
  const acts=X.actions().filter(a=>a.title===name||a.id.endsWith(':'+name));
  const rows=acts.map(a=>`<button data-run="${esc(a.id)}"${a.run?'':' disabled'}>${a.run?esc(a.title):'HOLD: '+esc(a.holdReason)}</button>`);
  if(isRole)rows.push('<button data-ask="1">Спросить</button>','<p class="mu">Очередь: Нет данных</p>');
  return rows.length?rows.join(''):'<p class="mu">В реестре действий для «'+esc(name)+'» нет</p>';
};
if(sheet){
  new MutationObserver(fill).observe(sheet,{childList:true,subtree:true});
  sheet.addEventListener('click',e=>{
    const b=e.target.closest('[data-ca],[data-run],[data-ask]');if(!b||!sheet.contains(b))return;
    const h=sheet.querySelector('header2');if(!h)return;
    const name=(h.querySelector('h2')||{}).textContent||'';
    const isRole=/Роль/.test((h.querySelector('p')||{}).textContent||'');
    const m=sheet.querySelector('.ca .cm');
    if(b.dataset.ca==='open'){const i=sheet.querySelector('input');if(i)i.focus();return}
    if(b.dataset.ca==='pin'){const p=load('pin',[]);const k=p.indexOf(name);k>=0?p.splice(k,1):p.push(name);save('pin',p);b.textContent=k>=0?'Закрепить':'Открепить';return}
    if(b.dataset.ca==='more'){const open=m.hidden;m.hidden=!open;b.setAttribute('aria-expanded',String(open));if(open)m.innerHTML=moreList(name,isRole);return}
    if(b.dataset.ask){sheet.hidden=true;window.go&&window.go('reso');const i=document.querySelector('#reso form.ask input,#reso .ask input');if(i){i.value='@'+name+' ';i.focus()}return}
    if(b.dataset.run){const a=X.actions().find(x=>x.id===b.dataset.run);if(!a||!a.run){toast(a?a.holdReason:'Нет данных');return}sheet.hidden=true;a.run()}
  });
}

/* 4. Две вкладки: заметки и задачи на главной обновляются из storage (R2-HOME-07, частично). */
addEventListener('storage',e=>{
  if(e.key==='nox.notes'){const ta=$('[data-notes]');if(ta&&document.activeElement!==ta)ta.value=load('notes','')}
  if(e.key==='nox.tasks'){const t=load('tasks',[]);$$('[data-task]').forEach(c=>{const r=t[+c.dataset.task];if(r&&document.activeElement!==c)c.checked=!!r[1]})}
});
})();
