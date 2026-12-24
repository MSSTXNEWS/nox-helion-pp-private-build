/* установка и офлайн; где service worker запрещён (песочница) — тихо ничего не делаем */
(()=>{if(!/^https?:$/.test(location.protocol))return;try{navigator.serviceWorker&&navigator.serviceWorker.register('sw.js').catch(()=>{})}catch(e){}})();
/* H02: стек слоёв. Esc и системное «назад» закрывают верхний слой: подсказка «?», палитра, меню, окно маршрута, лист, страница. Сайт не покидается. */
(()=>{
const D=document,W=window;
const byId=i=>D.getElementById(i);
const layers=[
 {open:()=>!!D.querySelector('dialog.h4-sheet[open],dialog.s2-dlg[open]'),close:()=>[...D.querySelectorAll('dialog.h4-sheet[open],dialog.s2-dlg[open]')].pop()?.close()},
 {open:()=>!!byId('keys'),close:()=>byId('keys')?.remove()},
 {open:()=>{const p=byId('pal');return!!p&&!p.hidden},close:()=>{const p=byId('pal');if(p)p.hidden=true}},
 {open:()=>D.body.classList.contains('menus'),close:()=>D.body.classList.remove('menus')},
 {open:()=>D.body.classList.contains('h2m'),close:()=>D.body.classList.remove('h2m','h2m-t','h2m-b')},
 {open:()=>{const c=byId('h2cat');return!!c&&!c.hidden},close:()=>{const c=byId('h2cat');if(c)c.hidden=true;D.body.classList.remove('h2c-on')}},
 {open:()=>{const s=byId('h02-screen');return!!s&&!s.hidden},close:()=>{const s=byId('h02-screen');if(s)s.hidden=true}},
 {open:()=>{const s=byId('sheet');return!!s&&!s.hidden},close:()=>{const s=byId('sheet');if(s)s.hidden=true}},
 {open:()=>{const p=byId('page');return!!p&&!p.hidden},close:()=>{const b=D.querySelector('#page .pg-back');if(b)b.click();else byId('page').hidden=true}}
];
const top=()=>layers.find(l=>l.open())||null;
let pushed=false,skip=false;
const sync=()=>{const open=!!top();if(open&&!pushed){history.pushState({nox:1},'');pushed=true}else if(!open&&pushed){pushed=false;skip=true;history.back()}};
new MutationObserver(sync).observe(D.body,{attributes:true,attributeFilter:['class','hidden','open'],subtree:true});
W.addEventListener('popstate',()=>{if(skip){skip=false;return}if(!pushed)return;pushed=false;const t=top();if(t)t.close();sync()});
/* Esc: закрыть один верхний слой; дальше обработчики не получают нажатие */
W.addEventListener('keydown',e=>{if(e.key!=='Escape')return;const t=top();if(!t)return;t.close();e.stopImmediatePropagation();e.preventDefault();sync()},true);
})();
