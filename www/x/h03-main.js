/* H03: загрузчик собственных модулей главной (правило раздела 8: свои файлы подключает x/h03-main.js). */
(()=>{
['x/h03-health.js','x/h03-tiles.js','x/h03-home.js'].forEach(src=>{const s=document.createElement('script');s.src=src;s.async=false;document.body.appendChild(s)});
})();
