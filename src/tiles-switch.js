/* Переключатель вариантов плиток: vk | dodo | fluent | mobile. Выбор хранится локально; по умолчанию vk.
   ?tiles=dodo в адресе тоже работает. Ничего не трогает, кроме data-variant на .nz-grid.
   A11y: role=radiogroup/radio + aria-checked, roving tabindex, стрелки/Home/End, aria-live для смены варианта. */
(function(){
  var V=['vk','dodo','fluent','mobile'],K='nox.tiles.variant';
  var live=null;
  function get(){try{var q=new URLSearchParams(location.search).get('tiles');if(V.indexOf(q)>-1)return q;var s=localStorage.getItem(K);if(V.indexOf(s)>-1)return s}catch(e){}return 'vk'}
  function apply(v){
    document.querySelectorAll('.nz-grid,nox-market').forEach(function(g){g.setAttribute('data-variant',v)});
    document.querySelectorAll('.nz-switch button').forEach(function(b){
      var on=b.dataset.v===v;
      b.setAttribute('aria-checked',String(on));
      b.setAttribute('tabindex',on?'0':'-1');
    });
  }
  function set(v,announce){
    try{localStorage.setItem(K,v)}catch(e){}
    apply(v);
    if(announce&&live)live.textContent='Вид плиток: '+(({vk:'solid',dodo:'warm',fluent:'glass',mobile:'touch'})[v]||v);
  }
  function onKey(e){
    var t=e.target;
    if(!t||t.tagName!=='BUTTON'||!t.dataset.v)return;
    var bs=[].slice.call(e.currentTarget.querySelectorAll('button')),n=bs.length,i=bs.indexOf(t),j;
    switch(e.key){
      case 'ArrowRight':case 'ArrowDown':j=(i+1)%n;break;
      case 'ArrowLeft':case 'ArrowUp':j=(i-1+n)%n;break;
      case 'Home':j=0;break;
      case 'End':j=n-1;break;
      default:return;
    }
    e.preventDefault();
    bs[j].focus();
    set(bs[j].dataset.v,true);
  }
  function mount(){
    var host=document.getElementById('nzSwitchHost');
  if(!host&&!document.querySelector('.nz-grid,nox-market'))return;
    if(!document.querySelector('.nz-switch')){
      var w=document.createElement('div');w.className='nz-switch';w.setAttribute('role','radiogroup');w.setAttribute('aria-label','Вид плиток');
      V.forEach(function(v){
        var b=document.createElement('button');b.type='button';b.dataset.v=v;b.textContent=({vk:'solid',dodo:'warm',fluent:'glass',mobile:'touch'})[v]||v;b.setAttribute('data-label',b.textContent);
        b.setAttribute('role','radio');
        b.addEventListener('click',function(){set(v,true)});
        w.appendChild(b);
      });
      w.addEventListener('keydown',onKey);
      var l=document.createElement('div');l.className='nz-switch-live';l.setAttribute('role','status');l.setAttribute('aria-live','polite');l.setAttribute('aria-atomic','true');
      (host||document.body).appendChild(w);
      document.body.appendChild(l);
    }
    var sw=document.querySelector('.nz-switch');
    if(host&&sw&&sw.parentNode!==host)host.appendChild(sw);
    live=document.querySelector('.nz-switch-live');
    apply(get());
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount);else mount();
  new MutationObserver(function(){var g=document.querySelector('.nz-grid,nox-market');if((g&&!g.hasAttribute('data-variant'))||(document.getElementById('nzSwitchHost')&&!document.querySelector('.nz-switch')))mount()}).observe(document.documentElement,{childList:true,subtree:true});
})();
