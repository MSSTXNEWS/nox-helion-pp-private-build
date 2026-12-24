/* H08 · входная точка: подгружает свои модули x/h08-trust.js и x/h08-dash.js по порядку. */
(()=>{
'use strict';
const files=['x/h08-trust.js','x/h08-dash.js'];
const base=(document.currentScript&&document.currentScript.src)?document.currentScript.src.replace(/[^/]*$/,''):'x/';
files.reduce((p,f)=>p.then(()=>new Promise(res=>{const s=document.createElement('script');s.src=base+f.replace(/^x\//,'');s.onload=res;s.onerror=()=>{console.warn('H08: не загрузился '+f);res()};document.body.appendChild(s)})),Promise.resolve());
})();
