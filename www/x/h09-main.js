/* H09 · входная точка: подгружает модули раздела H09 по порядку (динамические скрипты выполняются в порядке вставки).
   Порядок: внимание → приватность → голос → настройки → ядра. Файлы info.js и pages.js подключает index.html (владелец H01). */
(()=>{
'use strict';
const MODULES=['x/h09-attention.js','x/h09-privacy.js','x/h09-voice.js','x/h09-settings.js','x/h09-cores.js','x/h09-notes.js','x/h09-world.js','x/h09-wcag.js','x/h09-pages.js'];
MODULES.forEach(src=>{const s=document.createElement('script');s.src=src;s.async=false;s.dataset.h09='1';(document.body||document.documentElement).append(s)});
})();
