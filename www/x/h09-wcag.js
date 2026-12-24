/* H09 · Таблица переменных и матрица контраста WCAG (R3-027).
   Значения — из кода: themes.js (светлая тема и цвета), polish.css (--nox-tile-bg по мирам), CL из themes.js.
   Считается по формуле WCAG 2.x (относительная яркость sRGB). Это расчёт по объявленным цветам, не замер страницы:
   итоговые пиксели зависят от градиентов, картинок и прозрачности, поэтому строка «по коду» — честная пометка. */
(()=>{
'use strict';
window.NOXx=window.NOXx||{};

const lin=c=>{c/=255;return c<=0.03928?c/12.92:Math.pow((c+0.055)/1.055,2.4)};
const parse=h=>{const s=h.replace('#','');const v=s.length===3?s.split('').map(x=>x+x).join(''):s;return[0,2,4].map(i=>parseInt(v.slice(i,i+2),16))};
const lum=h=>{const[r,g,b]=parse(h).map(lin);return 0.2126*r+0.7152*g+0.0722*b};
/* коэффициент контраста 1…21 */
const ratio=(a,b)=>{const x=lum(a),y=lum(b);return(Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)};
const grade=r=>r>=7?'AAA':r>=4.5?'AA':r>=3?'AA (крупное, UI)':'не проходит';

/* темы: поверхность плитки (--nox-tile-bg из polish.css; светлая — --card из themes.js) */
const THEMES=[['light','Свет','#f7f0e1','light'],['helion','HELION','#121010','dark'],['chronos','CHRONOS','#211a10','dark'],['somnium','SOMNIUM','#ece6f4','dark'],['forge','FORGE','#2a2c31','dark'],['synapse','SYNAPSE','#0a1d22','dark']];
/* цвета: [на светлой, на тёмной] — как в themes.js (CL) */
const COLORS=[['Янтарь','#a2441a','#ff9d3d'],['Кровь','#8e1f17','#ff5b4d'],['Медь','#7d5418','#e1ad56'],['Олива','#4f5c22','#b6c45a'],['Сталь','#245766','#5fc3d6']];
/* переменные и их назначение (как объявлены в коде) */
const VARS=[
 ['--bg','Фон страницы (светлая тема)','themes.js: #eadfcb'],
 ['--card','Фон карточек (светлая тема)','themes.js: #f7f0e1'],
 ['--fg','Основной текст (светлая тема)','themes.js: #1d1610'],
 ['--mu','Вторичный текст (светлая тема)','themes.js: #655645'],
 ['--acc','Акцент: рамки, активные кнопки, ссылки','themes.js: цвет из CL или акцент мира'],
 ['--nox-tile-bg','Фон плитки и кнопок мира','polish.css, по теме'],
 ['--glass / --edge','Стекло и кромка панелей мира','polish.css, по теме'],
 ['--h / --C / --r','Оттенок, насыщенность и радиус мира','index.html: W (world)'],
 ['--tint','Тон картинок мира','themes.css, по теме']];

const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function table(){
 const head='<tr><th scope="col">Тема \\ цвет</th>'+COLORS.map(c=>`<th scope="col">${esc(c[0])}</th>`).join('')+'</tr>';
 const rows=THEMES.map(([k,name,surf,mode])=>'<tr><th scope="row">'+esc(name)+'</th>'+COLORS.map(([cn,lightC,darkC])=>{
  const acc=mode==='light'?lightC:darkC,r=ratio(acc,surf),ok=r>=3;
  return `<td data-pass="${ok?'yes':'no'}" title="${esc(cn+' на '+name+': '+acc+' / '+surf)}">${r.toFixed(2)}:1 <small>${ok?'≥3 UI':'<3'}</small></td>`}).join('')+'</tr>').join('');
 return `<table class="h9-wcag"><thead>${head}</thead><tbody>${rows}</tbody></table>`;
}

function render(host){
 if(!host)return;
 const pass=THEMES.flatMap(([,,s,m])=>COLORS.map(([,l,d])=>ratio(m==='light'?l:d,s))).filter(r=>r>=3).length;
 host.innerHTML=
  '<p class="ifn">Матрица 6×5: каждый цвет акцента против фона плитки своей темы. Порог 3:1 — для элементов интерфейса (WCAG 1.4.11); для текста нужно 4.5:1. Значения считаются по объявленным в коде цветам, это не замер страницы.</p>'+
  table()+
  `<p class="ifn">Проходят порог 3:1: ${pass} из 30. Ниже порога — честная пометка: такие сочетания нужно править в теме, здесь не подменяются.</p>`+
  '<h4>Переменные по назначению</h4>'+
  '<table class="h9-wcag h9-vars"><thead><tr><th scope="col">Переменная</th><th scope="col">Назначение</th><th scope="col">Где объявлена</th></tr></thead><tbody>'+
  VARS.map(([v,p,w])=>`<tr><th scope="row"><code>${esc(v)}</code></th><td>${esc(p)}</td><td>${esc(w)}</td></tr>`).join('')+
  '</tbody></table>';
}

window.NOXx.wcag={ratio,lum,grade,render,THEMES,COLORS};
})();
