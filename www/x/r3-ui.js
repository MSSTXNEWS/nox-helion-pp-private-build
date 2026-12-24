/* R3 · тонкий адаптер готовых значков vendor/phosphor-core/duotone (MIT, лицензия рядом).
   <svg data-r3-icon="house">старый рисунок</svg> → заменяется готовым SVG (класс и width/height сохраняются).
   <span data-r3-icon="x">✕</span> → SVG вставляется внутрь. Если файл не загрузился, остаётся старое.
   Док (#dock) и рейка (#rail) не трогаются: там картинки. */
(()=>{
'use strict';
const BASE='vendor/phosphor-core/duotone/';
const cache=new Map();
const seen=new WeakSet();/* не атрибут: копии узла (cloneNode) тоже должны перерисоваться */
const SKIP='#dock,#rail';
function load(name){
  if(!cache.has(name)){
    cache.set(name,((window.NOXICONS||{})[name]?Promise.resolve(window.NOXICONS[name]):fetch(BASE+name+'-duotone.svg').then(r=>{if(!r.ok)throw new Error(r.status);return r.text()})).then(t=>{
      const n=new DOMParser().parseFromString(t,'image/svg+xml').documentElement;
      if(n.nodeName!=='svg')throw new Error('not svg');
      return n;
    }));
  }
  return cache.get(name);
}
function paint(el){
  const name=el.getAttribute('data-r3-icon');
  if(!name||!/^[a-z0-9-]+$/.test(name)||seen.has(el)||el.closest(SKIP))return;
  seen.add(el);
  load(name).then(src=>{
    const node=document.importNode(src,true);
    node.setAttribute('aria-hidden','true');node.setAttribute('focusable','false');
    if(el.localName==='svg'){
      ['class','width','height','style'].forEach(a=>{const v=el.getAttribute(a);if(v!==null)node.setAttribute(a,v)});
      node.classList.add('r3-svg');el.replaceWith(node);
    }else{
      node.classList.add('r3-svg');el.replaceChildren(node);el.classList.add('r3-ico');
    }
  }).catch(()=>{cache.delete(name)});
}
function scan(root){root.querySelectorAll('[data-r3-icon]').forEach(paint)}
window.NOXr3={scan,paint};
const mo=new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes){if(n.nodeType!==1)continue;if(n.hasAttribute('data-r3-icon'))paint(n);else scan(n)}});
function start(){scan(document);mo.observe(document.body,{childList:true,subtree:true})}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
