/* правило: ни одной мёртвой кнопки. Текстовой кнопке даём живую миниатюру (оживляет themes.js, только на экране) */
(()=>{
const MAP=[[/раздел/i,'e_services'],[/студи/i,'e_studios2'],[/рол/i,'e_roles'],[/функц/i,'synapse'],[/видж/i,'e_board'],[/отч[её]т/i,'e_projects'],[/команд/i,'e_dispatch'],[/пуш|событ/i,'e_new'],[/задач/i,'tasks'],[/отправ|спрос|чат/i,'chat'],[/голос/i,'e_voice'],[/памят/i,'synapse'],[/библи|поиск/i,'e_books'],[/дашб|открыть/i,'server'],[/мир|тем/i,'e_worlds']];
const ALL=MAP.map(m=>m[1]);
const skip=b=>b.dataset.lv||b.matches('[data-theme-b],[data-s],#cmd,#fab')||b.closest('#dock,#themebar')||b.querySelector('img,video,svg,canvas,.art,[style*="url("]')||b.style.backgroundImage||/^[^a-zа-яё0-9]*(stop)?[^a-zа-яё0-9]*$/i.test(b.textContent)||getComputedStyle(b).backgroundImage.includes('url(');
const run=()=>document.querySelectorAll('button,.btn').forEach(b=>{if(skip(b))return;const t=b.textContent.trim(),m=MAP.find(x=>x[0].test(t));
 const n=m?m[1]:ALL[[...t].reduce((s,c)=>s+c.charCodeAt(0),0)%ALL.length];b.dataset.lv=1;const i=document.createElement('i');i.className='lv';i.style.backgroundImage=`url(${n}.jpg)`;b.prepend(i)});
/* поиск и события в верхней плашке: вместо мутного фона живая картинка */
const top=()=>[['#trust .q','e_books'],['#trust .ev','e_new']].forEach(([q,n])=>{const b=document.querySelector(q);if(!b||b.querySelector('i.lv'))return;b.dataset.lv=1;const i=document.createElement('i');i.className='lv';i.style.backgroundImage=`url(${n}.jpg)`;b.prepend(i)});
let t=0;top();run();new MutationObserver(()=>{clearTimeout(t);t=setTimeout(()=>{top();run()},300)}).observe(document.body,{childList:true,subtree:true});
})();
