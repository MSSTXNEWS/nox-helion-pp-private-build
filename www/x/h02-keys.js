/* H02. Горячие клавиши (R2-NAV-10) и подсказка «?» (R2-NAV-07), строятся из реестра. Разбор нажатий собственный (по e.code), tinykeys не используется: он не нужен для этих семи сочетаний. */
(()=>{
const W=window,X=W.NOXx,D=document;
function chat(n){
  if(X.chat&&typeof X.chat.open==='function'){X.chat.open(n);return}
  if(X.toast)X.toast('Переключение диалогов ждёт H05 (NOXx.chat.open)');
}
function stop(){
  if(W.NOXbus&&typeof W.NOXbus.stop==='function'){W.NOXbus.stop('*');return}
  if(W.NOXrun)W.NOXrun('STOP');
}
/* Записи: строка сочетания → действие */
const BIND={
 'Alt+N':()=>W.NOXpage('Заметки'),
 'Alt+Shift+N':()=>{W.go&&W.go('reso');const b=[...D.querySelectorAll('#reso button')].find(x=>/Новый диалог/.test(x.textContent));if(b)b.click();else if(X.toast)X.toast('Новый диалог: кнопка ещё не подключена (H05)')},
 'Control+Shift+.':stop,
 'Meta+Shift+.':stop,
 'Control+Tab':()=>{if(X.chat&&X.chat.next)X.chat.next();else chat(1)},
 '?':()=>help()
};
for(let n=1;n<=9;n++)BIND['Alt+'+n]=()=>chat(n);
/* Строка сочетания из нажатия */
function keyOf(e){
  if(e.key==='?')return'?';
  let k;
  if(e.code.startsWith('Digit'))k=e.code.slice(5);
  else if(e.code.startsWith('Key'))k=e.code.slice(3);
  else if(e.code==='Period')k='.';
  else if(e.code==='Tab')k='Tab';
  else k=e.key;
  if(!k||['Control','Shift','Alt','Meta'].includes(k))return null;
  const parts=[];
  if(e.ctrlKey)parts.push('Control');if(e.metaKey)parts.push('Meta');if(e.altKey)parts.push('Alt');if(e.shiftKey)parts.push('Shift');
  parts.push(k);return parts.join('+');
}
const editing=e=>e.target.closest?.('input,textarea,select,[contenteditable]');
D.addEventListener('keydown',e=>{
  const k=keyOf(e);if(!k)return;
  const f=BIND[k];if(!f)return;
  if(k==='?'&&editing(e))return;
  e.preventDefault();f();
},true);
/* Подсказка «?»: список клавиш из BIND и записей реестра с полем hotkey */
function help(){
  let d=D.getElementById('keys');if(d){d.remove();return}
  d=D.createElement('div');d.id='keys';d.setAttribute('role','dialog');d.setAttribute('aria-label','Клавиши');
  const box=D.createElement('div');const h=D.createElement('h3');h.textContent='Клавиши';
  const dl=D.createElement('dl');
  const rows=[['Ctrl+K','поиск и команды (@ — роли, / — команды)'],['Alt+N','заметки'],['Alt+Shift+N','новый диалог'],['Alt+1…9','переключить диалог'],['Ctrl+Tab','следующий диалог'],['Ctrl+Shift+.','STOP'],['Esc','закрыть окно, лист или меню'],['?','эта подсказка']];
  X.actions().filter(a=>a.hotkey).forEach(a=>rows.push([a.hotkey,a.title]));
  rows.forEach(([k,v])=>{const dt=D.createElement('dt');dt.textContent=k;const dd=D.createElement('dd');dd.textContent=v;dl.append(dt,dd)});
  const b=D.createElement('button');b.type='button';b.textContent='Закрыть';
  box.append(h,dl,b);d.appendChild(box);
  d.onclick=x=>{if(x.target===d||x.target===b)d.remove()};
  D.body.appendChild(d);b.focus();
}
X.help=help;
X.keys=()=>Object.keys(BIND);
})();
