/* H10: точка входа. Подключает модули H10 по порядку (ordered, без async):
   цикл движения NOXx.live → режимы качества → назначение движения плиток.
   Подключается из index.html файлом x/h10-main.js (правка index.html — у H01). */
(()=>{
const here=(document.currentScript&&document.currentScript.src)||location.href;
const base=here.slice(0,here.lastIndexOf('/')+1);
const files=['h10-live.js','h10-quality.js','h10-motion.js'];
files.forEach(f=>{
  const s=document.createElement('script');
  s.src=base+f;s.async=false;s.dataset.h10='1';
  document.body.appendChild(s);
});
})();
