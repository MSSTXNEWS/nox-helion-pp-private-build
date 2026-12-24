/* H02. Точка входа. */
/* Загрузчик модулей H02 (index.html подключает только этот файл). Порядок сохраняется (async=false). */
(()=>{
const css=document.createElement('link');css.rel='stylesheet';css.href='x/h02-buttons.css';document.head.appendChild(css);const css2=document.createElement('link');css2.rel='stylesheet';css2.href='x/h02-main.css?v=2';document.head.appendChild(css2);
const add=(src,done)=>{const s=document.createElement('script');s.src=src;s.async=false;if(done)s.onload=done;document.body.appendChild(s)};
add('vendor/minisearch/minisearch.js');
['registry','routes','search','keys','capsule','edges','catmenu','crumbs'].forEach(n=>add('x/h02-'+n+'.js?v=2'));
})();
