/* H2: плотный дашборд (ref12–20, 30–31): мелкие модули в #dash .dg поверх имеющихся. ECharts уже в vendor. */
(()=>{
const K=window.NOXK,dg=K.q('#dash .dg');if(!dg||!K.once(dg,'h2'))return;
const panel=(id,title,mark,cls,body)=>{const p=K.el('div','pn h2-p '+cls,`<h3>${title}<i>${mark}</i></h3><div class="h2-b">${body||''}</div>`);p.dataset.id=id;dg.appendChild(p);return p};
const ink=()=>({fg:K.css('--fg')||'#222',mu:K.css('--mu')||'#666',acc:K.css('--acc')||'#a2441a',bg:K.css('--bg')||'#fff'});
const charts=[];
const ec=(p,mk)=>{const box=p.querySelector('.h2-b'),init=()=>{if(!box.clientWidth)return;const c=echarts.init(box);c.setOption(mk(ink()));charts.push([c,mk]);new ResizeObserver(()=>box.clientWidth&&c.resize()).observe(box);ro.disconnect()};const ro=new ResizeObserver(init);ro.observe(box)};
/* модули без сервера: только «Нет данных» */
panel('h2-srv','Службы','нет связи','h2-s3',['Шлюз','Модель BODY','Память','Очередь','Голос'].map(n=>`<div class="h2-row"><span>${n}</span><b>Нет данных</b></div>`).join(''));
panel('h2-ok','Подтверждения','нет связи','h2-s3','<p class="h2-none">Нет данных</p>');
/* настоящие данные браузера */
let tasks=[];try{tasks=JSON.parse(localStorage.getItem('nox.tasks'))||[]}catch(e){}
const done=tasks.filter(t=>t[1]).length;
panel('h2-num','Мои задачи','это устройство','h2-s3',`<div class="h2-nums"><div><strong data-n="${tasks.length-done}">0</strong><small>открыто</small></div><div><strong data-n="${done}">0</strong><small>готово</small></div></div>`);
K.need('countup/countUp.umd.js').then(()=>K.qa('[data-n]',dg).forEach(e=>new countUp.CountUp(e,+e.dataset.n,{duration:1.2}).start()));
})();
