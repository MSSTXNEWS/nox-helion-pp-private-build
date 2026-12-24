/* H05 · автомат состояний чата (R2-CHAT-19). Файл: citadel/x/h05-state.js. Текст выводится только через textContent. */
(()=>{
'use strict';
const H=window.NOXh05=window.NOXh05||{};
const LBL={
 IDLE:'Готов',
 WAITING:'Ожидание ответа',
 STREAMING:'Идёт ответ',
 TOOL_RUNNING:'Работает инструмент',
 STOPPED:'Остановлено',
 ERROR:'Ошибка',
 OFFLINE:'Нет связи',
 HOLD:'Не подключено',
 AUTH_REQUIRED:'Нужен вход',
 STALE:'Нет новых данных больше 30 с'
};
const BUSY=['WAITING','STREAMING','TOOL_RUNNING','STALE'];
const st={v:'IDLE',source:'нет',t:Date.now(),reason:'',frame:0};
/* колонка «Чат»: панель поиска/экспорта (flex:1 1 100% в колонке) сжимала #log до 0 px, сообщения были в DOM, но не видны */
const css=document.createElement('style');
css.textContent='#reso .col:has(>#log){overflow-y:auto}#reso .col:has(>#log)>*{flex-shrink:0}#reso .col>.h05-tools{flex:0 0 auto}#reso .col>#log{flex:1 0 220px;min-height:220px;overflow-y:auto}';
document.head.appendChild(css);
H.STATES=Object.keys(LBL);
H.LABEL=LBL;
H.st=st;
H.busy=false;
const pad=n=>String(n).padStart(2,'0');
const clock=t=>{const d=new Date(t);return pad(d.getHours())+':'+pad(d.getMinutes())+':'+pad(d.getSeconds())};
function paint(){
 const el=document.querySelector('#reso .h05-state');
 if(!el)return;
 el.dataset.s=st.v;
 el.textContent='Состояние: '+LBL[st.v]+' · источник: '+st.source+' · '+clock(st.t)+(st.reason?' · '+st.reason:'');
}
H.set=(v,source,reason)=>{
 if(!LBL[v])return;
 st.v=v;
 if(source)st.source=source;
 st.t=Date.now();
 st.reason=reason||'';
 if(BUSY.includes(v)&&v!=='STALE')st.frame=st.t;
 paint();
 const busy=BUSY.includes(v);
 if(busy!==H.busy){
  H.busy=busy;
  document.dispatchEvent(new CustomEvent('nox:chat-busy',{detail:{busy}}));
 }
};
H.touch=()=>{
 st.frame=Date.now();
 if(st.v==='STALE')H.set('STREAMING',st.source);
};
/* связь из NOXbus.link() → состояние и причина */
H.fromLink=l=>({
 live:['IDLE',''],
 mock:['HOLD','сервер NOX по этому адресу не найден'],
 auth:['AUTH_REQUIRED','устройство не доверено'],
 lost:['OFFLINE','связь потеряна'],
 bad:['ERROR','неверный ответ связи'],
 hold:['HOLD','сервер отвечает, готовность ядра не подтверждена'],
 offline:['OFFLINE','нет сети']
})[l]||['HOLD','связь неизвестна'];
/* поток молчит больше 30 с → STALE */
setInterval(()=>{
 if(st.v==='STREAMING'||st.v==='WAITING'||st.v==='TOOL_RUNNING'){
  if(Date.now()-st.frame>30000)H.set('STALE',st.source,'кадров нет');
 }
},1000);
})();
