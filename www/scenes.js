/* сцены со знамёнами и статуями (свой рендер) не только на главной */
(()=>{
const A=['pics/cine_monolith_s','pics/cine_tower_grid_s','pics/cine_stairs_s','pics/cine_glass_s','pics/cine_concrete_prow_s','pics/cine_guard_s','pics/cine_bridge_s','pics/cine_dome_s'];
const set=(el,i)=>{if(!el||el.dataset.art)return;el.dataset.art=1;el.style.backgroundImage=`url("${A[i%A.length]}.webp")`};
const each=(sel,step,shift,inner)=>document.querySelectorAll(sel).forEach((n,i)=>{if(i%step===shift)set(inner?n.querySelector(inner):n,(i/step|0)+shift)});
function run(){
 each('.m2-sets button',1,0);
 each('#start .st-t>b',3,1);
 each('#start .vk-sv button:not(.all)>i',3,2);
 document.querySelectorAll('#rolesx .tl,#funcs .tl').forEach((t,i)=>{if(i%4!==2||t.dataset.art)return;t.dataset.art=1;t.querySelectorAll('.flow i').forEach(n=>n.style.backgroundImage=`url("${A[(i/4|0)%A.length]}.webp")`);t.querySelector('.flow u')?.style.setProperty('display','none')});
 document.querySelectorAll('#worlds button>i,#worlds .tl .flow i').forEach((n,i)=>{if(i%3===1)set(n,i)});
}
run();addEventListener('load',run);setTimeout(run,1500);
/* шапки окон: совет, проекты, расписание, диспетчер */
const W={'Консилиум':2,'Проекты':1,'Диспетчер':5,'Расписание':3,'Резонанс':0,'Стратегия':4,'Память':3,'Библиотека':1,'Юридическая':0};
const sh=document.getElementById('sheet');sh&&new MutationObserver(()=>{const h=sh.querySelector('header2'),n=h&&h.querySelector('h2')?.textContent;if(!h||!(n in W)||h.dataset.art)return;h.dataset.art=1;h.querySelectorAll('.flow i').forEach(x=>x.style.backgroundImage=`url("${A[W[n]]}.webp")`);h.querySelector('.flow u')?.style.setProperty('display','none')}).observe(sh,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden']});
})();
