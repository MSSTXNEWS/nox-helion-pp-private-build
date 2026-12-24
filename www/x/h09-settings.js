/* H09 · Настройки: миры (темы), цвета, ECO, плотность, звук и вибрация, автономия, голос, внимание, приватность, лицензии.
   Переключатели — кнопки и ползунки, без выпадающих списков (R1-FUN-09). Все значения сохраняются в localStorage (nox.set.*).
   Темы и цвета переключаются через существующие элементы [data-theme-b] и [data-color-b]; если их нет — честное «Нет данных». */
(()=>{
'use strict';
const KEY='nox.set.';
const get=(k,d)=>{try{const v=JSON.parse(localStorage.getItem(KEY+k));return v??d}catch(e){return d}};
const put=(k,v)=>{try{localStorage.setItem(KEY+k,JSON.stringify(v))}catch(e){}};
const WORLDS=[['light','Свет'],['helion','HELION'],['chronos','CHRONOS'],['somnium','SOMNIUM'],['forge','FORGE'],['synapse','SYNAPSE']];
const COLORS=[['amber','Янтарь'],['blood','Кровь'],['copper','Медь'],['olive','Олива'],['steel','Сталь']];
const AUTO_L=[['L0','L0 — без подтверждений'],['L1','L1 — подтверждение записи'],['L2','L2 — подтверждение действий'],['L3','L3 — только по команде']];
const AUTO_A=[['A0','A0'],['A1','A1'],['A2','A2'],['A3','A3'],['A4','A4'],['A5','A5'],['A6','A6'],['A7','A7 — только с одобрения владельца'],['A8','A8 — только с одобрения владельца']];
const LOCKED=['A7','A8'];

/* ECO: по умолчанию включён на узком экране (до 700 px) до первого выбора */
const ecoDefault=()=>window.innerWidth<700;
const surfaceOf=()=>window.innerWidth<700?'mobile':window.innerWidth<1024?'tablet':'desktop';
const MODES=[['full','Полный'],['calm','Спокойный'],['night','Ночь'],['voice','Голос-HUD']];
const applyDataset=()=>{const d=document.documentElement.dataset;document.body&&(document.body.dataset.surface=surfaceOf());d.mode=get('mode','full');if(d.mode==='calm')d.motion='off';d.eco=get('eco',ecoDefault())?'1':'0';d.density=get('dense',false)?'dense':'normal';if(d.mode!=='calm')d.motion=get('motion',true)?'on':'off'};

/* звук и вибрация: выключены по умолчанию; вибрация ≤20 мс и не чаще 3 раз в секунду (R3-123) */
let lastBuzz=[];
function haptic(ms=10){if(!get('haptic',false))return false;if(!navigator.vibrate)return false;const now=Date.now();lastBuzz=lastBuzz.filter(t=>now-t<1000);if(lastBuzz.length>=3)return false;lastBuzz.push(now);return navigator.vibrate(Math.min(20,ms))}

/* клик по переключателю темы/цвета: элементы тем живут в шапке и меню H02/H10 */
function clickAttr(attr,val){const b=document.querySelector(`[${attr}="${val}"]`);if(!b)return false;b.click();return true}

function el(t,a={},...kids){const n=document.createElement(t);for(const[k,v]of Object.entries(a)){if(k==='text')n.textContent=v;else if(k==='class')n.className=v;else n.setAttribute(k,v)}for(const k of kids)if(k!=null)n.append(k);return n}
const sect=(title,...kids)=>el('section',{class:'h9-sec'},el('h3',{text:title}),...kids);
const toggle=(label,key,def,onChange)=>{const on=get(key,def);const b=el('button',{type:'button','aria-pressed':String(on),text:label+': '+(on?'вкл':'выкл')});
 b.onclick=()=>{const v=!get(key,def);put(key,v);b.setAttribute('aria-pressed',String(v));b.textContent=label+': '+(v?'вкл':'выкл');applyDataset();onChange&&onChange(v)};return b};

function render(host){
 host.replaceChildren();
 host.append(el('p',{class:'ifn',text:'Настройки сохраняются в этом браузере (ключи nox.set.* и nox.attn.*). Серверная синхронизация — только после подтверждения маршрута.'}));

 /* миры */
 const worlds=el('div',{class:'h9-row'});
 WORLDS.forEach(([v,t])=>{const b=el('button',{type:'button',text:t});b.onclick=()=>{if(!clickAttr('data-theme-b',v))window.NOXx?.toast?.('Переключатель темы «'+t+'» не найден на странице: Нет данных');put('world',v)};worlds.append(b)});
 host.append(sect('Миры (темы)',worlds,el('p',{class:'ifn',text:'Первый запуск: тема «Свет».'})));

 /* цвета */
 const colors=el('div',{class:'h9-row'});
 COLORS.forEach(([v,t])=>{const b=el('button',{type:'button',text:t});b.onclick=()=>{if(!clickAttr('data-color-b',v))window.NOXx?.toast?.('Переключатель цвета «'+t+'» не найден на странице: Нет данных');put('color',v)};colors.append(b)});
 host.append(sect('Цвета',colors));

 /* ECO, плотность, движение, звук и вибрация */
 host.append(sect('Вид и производительность',
  toggle('ECO','eco',ecoDefault(),applyDataset),
  toggle('Плотная сетка','dense',false,applyDataset),
  toggle('Движение','motion',true,applyDataset),
  toggle('Высокий контраст','hc',false,v=>window.NOXx?.hc?.(v)),
  toggle('Звук','sound',false),
  toggle('Вибрация','haptic',false),
  el('p',{class:'ifn',text:'Звук и вибрация выключены по умолчанию. Вибрация не длиннее 20 мс и не чаще трёх раз в секунду.'})));

 /* автономия: уровни L0–L3 (подтверждения) и A0–A8 (самостоятельность). Обе шкалы показаны (R3-046). */
 const curL=get('L','L1'),curA=get('A','A2');
 const lRow=el('div',{class:'h9-row'}),aRow=el('div',{class:'h9-row'});
 AUTO_L.forEach(([v,t])=>{const b=el('button',{type:'button','aria-pressed':String(curL===v),text:t});b.onclick=()=>{put('L',v);render(host)};lRow.append(b)});
 AUTO_A.forEach(([v,t])=>{const locked=LOCKED.includes(v);const b=el('button',{type:'button','aria-pressed':String(curA===v),text:t});
  if(locked)b.disabled=true;b.onclick=()=>{if(locked)return;put('A',v);render(host)};aRow.append(b)});
 host.append(sect('Автономия',el('p',{class:'ifn',text:'Уровни подтверждения L0–L3 и самостоятельность A0–A8 — две разные шкалы; обе действуют. Хранится в этом браузере. Выбор A7 и A8 заблокирован: нужно одобрение владельца.'}),lRow,aRow,
  el('p',{class:'ifn',text:'Ctrl+Shift+. или Cmd+Shift+. и Esc останавливают запись и голос. STOP чата — в разделе Резонанс (H05).'})));

 /* голос */
 const vLang=el('div',{class:'h9-row'});window.NOXx?.voice?.langButtons(vLang);
 const vChips=el('div',{class:'h9-row'},el('small',{text:'Загружаю голоса…'}));
 const thr=el('input',{type:'range',min:'0.2',max:'0.9',step:'0.05',value:String(window.NOXx?.voice?.threshold?.()??0.5),'aria-label':'Порог паузы'});
 const thrL=el('span',{text:'Порог паузы: '+thr.value});
 thr.oninput=()=>{window.NOXx?.voice?.setThreshold(+thr.value);thrL.textContent='Порог паузы: '+thr.value};
 host.append(sect('Голос',vLang,vChips,el('p',{class:'ifn',text:'Smart Turn выключен: конец фразы определяет VAD.'}),el('p',{class:'ifn',text:window.NOXx?.voice?.cloneBlocked||''}),el('label',{text:'Порог VAD'}),thr,thrL));
 window.NOXx?.voice?.voices?.().then(r=>{vChips.replaceChildren();
  if(r.state!=='ok'||!Array.isArray(r.data?.voices)){vChips.append(el('small',{text:'Нет данных: '+(r.reason||'список голосов не получен')}));return}
  r.data.voices.forEach(v=>{const name=String(v.id||v.name||'голос');const b=el('button',{type:'button','aria-pressed':String(window.NOXx.voice.voiceChoice()===name),text:String(v.label||name)});
   b.onclick=()=>{window.NOXx.voice.setVoice(name);render(host)};vChips.append(b)})});

 /* внимание */
 const A=window.NOXx?.attention;
 const att=el('div',{class:'h9-row'});
 att.append(toggle('Тихие часы 23:00–07:00 МСК','quiet',true,v=>window.NOXx?.attention?.setQuiet(v)));
 const snz=el('button',{type:'button',text:'Не сейчас на 4 часа'});snz.onclick=()=>{A?.snooze(4);snz.textContent='Не сейчас до '+new Date(A.snoozeUntil()).toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})};
 const dg=A?A.digest():[];
 host.append(sect('Внимание',att,snz,el('p',{class:'ifn',text:'Срочное (P0) пробивает тихие часы, если в нём есть вред. P1 — в дайджесте, P2 — молча. Вопросов не больше 3 в день, идей не больше 1. Сегодня: вопросов '+(A?A.countOf('question'):0)+', идей '+(A?A.countOf('idea'):0)+'. В дайджесте записей: '+dg.length+'.'})));

 /* режимы интерфейса: «Спокойный» выключает движение; «Ночь» пока только выставляет data-mode (стили темы — H10) */
 const modeRow=el('div',{class:'h9-row'});
 MODES.forEach(([v,t])=>{const b=el('button',{type:'button','aria-pressed':String(get('mode','full')===v),text:t});b.onclick=()=>{put('mode',v);applyDataset();render(host)};modeRow.append(b)});
 host.append(sect('Режим',modeRow,el('p',{class:'ifn',text:'Спокойный режим выключает движение. Ночной режим задаёт атрибут data-mode; оформление ночи — в темах (H10). Голос-HUD и полный режим на вывод пока не влияют.'})));

 /* устройства: только строки HOLD, подключения нет */
 host.append(sect('Устройства',
  el('p',{class:'ifn',text:'Поверхность сейчас: '+surfaceOf()+' (определяется по ширине окна).'}),
  el('p',{class:'ifn',text:'HOLD: Android Auto — только голос, подключения нет.'}),
  el('p',{class:'ifn',text:'HOLD: HUD очков — подключения нет.'}),
  el('p',{class:'ifn',text:'HOLD: e-ink-клиент — подключения нет.'})));

 /* приватность (отдельный модуль) */
 const priv=el('div',{class:'h9-priv'});host.append(sect('Приватность',priv));
 window.NOXx?.privacy?.render(priv);

 /* контраст WCAG: матрица 6×5 и таблица переменных (R3-027) */
 const wc=el('div',{class:'h9-wcag-box'});host.append(sect('Контраст (WCAG)',wc));
 window.NOXx?.wcag?.render(wc);

 /* лицензии */
 const lic=el('div',{class:'h9-lic'},el('p',{class:'ifn',text:'Загружаю список лицензий…'}));
 host.append(sect('Лицензии',lic));
 fetch('vendor/VERSIONS.md',{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.text()}).then(t=>{const pre=el('pre',{class:'h9-md'});pre.textContent=t;lic.replaceChildren(pre)}).catch(()=>lic.replaceChildren(el('p',{class:'ifn',text:'Нет данных: vendor/VERSIONS.md не найден.'})));
}

addEventListener('DOMContentLoaded',applyDataset);applyDataset();
window.NOXx=window.NOXx||{};
window.NOXx.haptic=haptic;
window.NOXx.settings={render,surface:surfaceOf,modes:MODES,get,put,applyDataset,worlds:WORLDS,colors:COLORS};
})();
