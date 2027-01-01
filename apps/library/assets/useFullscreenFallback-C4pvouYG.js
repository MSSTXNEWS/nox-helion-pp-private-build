import{Vn as e}from"./index-C2yywDRb.js";var t=`data-fullscreen-fallback`,n=`
  [${t}] {
    position: fixed !important;
    top: var(--r-safe-t) !important;
    left: var(--r-safe-l) !important;
    right: auto !important;
    bottom: auto !important;
    width: calc(100vw - var(--r-safe-l) - var(--r-safe-r)) !important;
    height: calc(100svh - var(--r-safe-t) - var(--r-safe-b)) !important;
    z-index: 99999 !important;
    background: var(--r-color-canvas-bg, black) !important;
    /* Paints the safe-area strips around the stage, which stays clear of them. */
    box-shadow: 0 0 0 100vmax var(--r-color-canvas-bg, black) !important;
  }
`;function r(){return`requestFullscreen`in HTMLElement.prototype||`webkitRequestFullscreen`in HTMLElement.prototype}function i(){if(r())return()=>{};let e=HTMLElement.prototype,i=[],a=(e,t,n)=>{i.push({target:e,key:t,prev:Object.getOwnPropertyDescriptor(e,t)}),Object.defineProperty(e,t,{configurable:!0,...n})},o=document.createElement(`style`);o.textContent=n,document.head.appendChild(o);let s=null,c=e=>{document.dispatchEvent(new Event(`fullscreenchange`)),e.dispatchEvent(new Event(`fullscreenchange`))},l=new MutationObserver(()=>{s&&!s.isConnected&&d()}),u=e=>(s===e||(s&&d(),e.setAttribute(t,``),s=e,l.observe(document,{childList:!0,subtree:!0}),c(e)),Promise.resolve()),d=()=>{let e=s;return e&&(e.removeAttribute(t),s=null,l.disconnect(),c(e)),Promise.resolve()};return a(document,`fullscreenEnabled`,{get:()=>!0}),a(document,`fullscreenElement`,{get:()=>s}),a(document,`fullScreen`,{get:()=>s!==null}),a(document,`exitFullscreen`,{value:d,writable:!0}),a(e,`requestFullscreen`,{value:function(){return u(this)},writable:!0}),a(e,`webkitRequestFullscreen`,{value:function(){u(this)},writable:!0}),()=>{for(d(),l.disconnect(),o.remove();i.length;){let{target:e,key:t,prev:n}=i.pop();n?Object.defineProperty(e,t,n):Reflect.deleteProperty(e,t)}}}var a=1e3;async function o(){if(!document.fullscreenElement)return;let e;await Promise.race([document.exitFullscreen().catch(()=>void 0),new Promise(t=>{e=setTimeout(t,a)})]),clearTimeout(e)}var s=0,c=null;function l(){s++===0&&(c=i()),e(()=>{--s>0||(c?.(),c=null)})}export{o as n,l as t};