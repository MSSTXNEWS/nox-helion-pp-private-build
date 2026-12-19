/* Переключатель вариантов плиток: vk | dodo | fluent | mobile. Выбор хранится локально; по умолчанию vk.
   ?tiles=dodo в адресе тоже работает. Ничего не трогает, кроме data-variant на .nz-grid. */
(function(){
  var V=['vk','dodo','fluent','mobile'],K='nox.tiles.variant';
  function get(){try{var q=new URLSearchParams(location.search).get('tiles');if(V.indexOf(q)>-1)return q;var s=localStorage.getItem(K);if(V.indexOf(s)>-1)return s}catch(e){}return 'vk'}
  function apply(v){document.querySelectorAll('.nz-grid,nox-market').forEach(function(g){g.setAttribute('data-variant',v)});
    document.querySelectorAll('.nz-switch button').forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.v===v))})}
  function set(v){try{localStorage.setItem(K,v)}catch(e){}apply(v)}
  function mount(){
    if(!document.querySelector('.nz-grid,nox-market'))return;
    if(!document.querySelector('.nz-switch')){
      var w=document.createElement('div');w.className='nz-switch';w.setAttribute('role','group');w.setAttribute('aria-label','Вид плиток');
      V.forEach(function(v){var b=document.createElement('button');b.type='button';b.dataset.v=v;b.textContent=v;b.addEventListener('click',function(){set(v)});w.appendChild(b)});
      document.body.appendChild(w);
    }
    apply(get());
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount);else mount();
  new MutationObserver(function(){var g=document.querySelector('.nz-grid,nox-market');if(g&&!g.hasAttribute('data-variant'))mount()}).observe(document.documentElement,{childList:true,subtree:true});
})();
