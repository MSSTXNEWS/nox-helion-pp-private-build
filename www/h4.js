/* H4: телефон 390 — под героем блок приборов; настоящих данных нет — «Нет данных» (правило 5).
   Картинки дока теперь в dock.js (таблица 6.6). */
(()=>{
const K=window.NOXK;if(!matchMedia('(max-width:700px)').matches)return;
const m25=K.q('#start .m25');if(!m25||!K.once(m25,'h4'))return;
const box=K.el('div','h4-rings');
const t=K.el('small','','Приборы');
const msg=K.el('p','h4-nodata','Нет данных');msg.setAttribute('role','status');
const retry=K.el('button','h4-retry','Повторить');retry.type='button';
retry.onclick=e=>{e.stopPropagation();window.go('dash')};
box.append(t,msg,retry);m25.after(box);
})();
