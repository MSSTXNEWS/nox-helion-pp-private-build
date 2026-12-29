function N(t,e){return Math.atan2(e.y-t.y,e.x-t.x)}function X(t){let e=Math.PI*2;return(t%e+e)%e}function C(t,e){let i=e.x-t.x,n=e.y-t.y;return Math.sqrt(i*i+n*n)}function E(t,e){return{x:t.x+e.distance*Math.cos(e.angle),y:t.y+e.distance*Math.sin(e.angle)}}function H(t,e){let i=X(e-t);return i>Math.PI?i-Math.PI*2:i}function P(t,e=-Math.PI/2,i=Math.PI*2){if(t<=0)return[];if(t===1)return[e];let n=i/t;return Array.from({length:t},(r,a)=>e+n*a+n/2)}function O(t,e){if(e.length===0)return-1;let i=0,n=Math.abs(H(t,e[0]));for(let r=1;r<e.length;r++){let a=Math.abs(H(t,e[r]));a<n&&(n=a,i=r)}return i}function Y(t,e,i=0){return{top:t.y-i,right:e.width-t.x-i,bottom:e.height-t.y-i,left:t.x-i}}function U(t,e,i,n=8){let r=Y(t,i,n),a=e,s={top:r.top<a,right:r.right<a,bottom:r.bottom<a,left:r.left<a},o={x:0,y:0};return s.left?o.x=a-r.left:s.right&&(o.x=-(a-r.right)),s.top?o.y=a-r.top:s.bottom&&(o.y=-(a-r.bottom)),{constrained:s,available:r,offset:o,isConstrained:s.top||s.right||s.bottom||s.left}}function V(t){let e=t==="horizontal"||t==="both",i=t==="vertical"||t==="both",n=e?-1:1,r=i?-1:1;return{mode:t,flipX:e,flipY:i,scaleX:n,scaleY:r,transform:`scale(${n}, ${r})`}}function j(t,e,i){let{available:n,constrained:r}=i,a=r.right&&n.left>n.right,s=r.bottom&&n.top>n.bottom,o="none";return a&&s?o="both":a?o="horizontal":s&&(o="vertical"),V(o)}function Z(t,e){if(t.length<2)return{vx:0,vy:0};let i=t.length-1,n=(e[i]-e[i-1])/1e3;return n<=0?{vx:0,vy:0}:{vx:(t[i].x-t[i-1].x)/n,vy:(t[i].y-t[i-1].y)/n}}function W(t,e,i=300,n=20){let r=e[e.length-1]||Date.now(),a=[];for(let s=Math.max(0,t.length-n);s<t.length;s++){let o=r-e[s];o<=i&&a.push({...t[s],timestamp:e[s],opacity:1-o/i})}return a}var D={radius:120,innerRadius:40,gap:.05,startAngle:-Math.PI/2,sweepAngle:Math.PI*2,animationDuration:200,edgeDetection:!0,smartFlip:!0,showDriftTrace:!1,infiniteSelection:!0,centerDeadzone:30,infiniteThreshold:0,edgeBehavior:"flip"},J=`
  :host {
    /* ===== Color Tokens ===== */
    --ray-bg: rgba(30, 30, 40, 0.95);
    --ray-text: #e4e4e7;
    --ray-border: rgba(255, 255, 255, 0.15);
    --ray-accent: rgba(100, 180, 255, 0.95);
    --ray-accent-text: white;
    --ray-accent-glow: rgba(100, 180, 255, 0.4);
    --ray-muted: rgba(255, 255, 255, 0.6);
    --ray-disabled-opacity: 0.5;
    
    /* ===== Arc/Segment Colors ===== */
    --ray-arc-fill: rgba(50, 50, 60, 0.6);
    --ray-arc-fill-hover: rgba(100, 180, 255, 0.4);
    --ray-arc-stroke: rgba(255, 255, 255, 0.1);
    --ray-arc-stroke-hover: rgba(100, 180, 255, 0.7);
    --ray-ring-stroke: rgba(255, 255, 255, 0.15);
    --ray-center-fill: rgba(0, 0, 0, 0.85);
    
    /* ===== Spacing Tokens ===== */
    --ray-padding-x: 12px;
    --ray-padding-y: 6px;
    --ray-gap: 8px;
    
    /* ===== Typography Tokens ===== */
    --ray-font-family: system-ui, -apple-system, sans-serif;
    --ray-font-size: 14px;
    --ray-font-weight: 500;
    --ray-shortcut-size: 12px;
    --ray-hint-size: 11px;
    
    /* ===== Effects Tokens ===== */
    --ray-radius: 8px;
    --ray-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    --ray-shadow-hover: 0 0 20px rgba(100, 180, 255, 0.4);
    --ray-transition: 150ms ease;
    --ray-scale-hover: 1.1;
    --ray-scale-focus: 1.05;
    --ray-frost-blur: 8px;

    /* ===== Animation Tokens ===== */
    --ray-enter-duration: 150ms;
    --ray-enter-easing: cubic-bezier(0.16, 1, 0.3, 1);
    --ray-exit-duration: 120ms;
    --ray-exit-easing: ease-in;
    --ray-pop-scale: 0.8;
    
    /* ===== State Colors ===== */
    --ray-error: #f87171;
    --ray-loading-track: rgba(255, 255, 255, 0.1);
    --ray-loading-spinner: rgba(100, 180, 255, 0.9);
    
    /* ===== Layout (non-customizable) ===== */
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    pointer-events: none;
    z-index: 9999;
    touch-action: none;
  }

  @keyframes ray-menu-enter {
    from { opacity: 0; transform: translate(-50%, -50%) var(--ray-flip-transform, scale(1, 1)) scale(var(--ray-pop-scale)); }
    to { opacity: 1; transform: translate(-50%, -50%) var(--ray-flip-transform, scale(1, 1)) scale(1); }
  }

  @keyframes ray-menu-exit {
    from { opacity: 1; transform: translate(-50%, -50%) var(--ray-flip-transform, scale(1, 1)) scale(1); }
    to { opacity: 0; transform: translate(-50%, -50%) var(--ray-flip-transform, scale(1, 1)) scale(var(--ray-pop-scale)); }
  }

  .ray-menu-container {
    position: absolute;
    pointer-events: auto;
    animation: ray-menu-enter var(--ray-enter-duration) var(--ray-enter-easing) forwards;
    transform: translate(-50%, -50%) var(--ray-flip-transform, scale(1, 1));
  }

  .ray-menu-container[data-closing="true"] {
    animation: ray-menu-exit var(--ray-exit-duration) var(--ray-exit-easing) forwards;
    pointer-events: none;
  }

  .ray-menu-container[data-drop-target="true"] {
    pointer-events: none;
  }

  .ray-menu-container[data-drop-target="true"]::before {
    content: '';
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 320px;
    height: 320px;
    border-radius: 50%;
    background: radial-gradient(circle, var(--ray-accent-glow) 0%, transparent 70%);
    animation: dropTargetPulse 1.5s ease-in-out infinite;
    pointer-events: none;
  }

  @keyframes dropTargetPulse {
    0%, 100% { opacity: 0.5; transform: translate(-50%, -50%) scale(1); }
    50% { opacity: 1; transform: translate(-50%, -50%) scale(1.1); }
  }

  .ray-menu-svg {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
  }

  .ray-menu-arc {
    cursor: pointer;
    transition: all var(--ray-transition);
  }

  .ray-menu-arc[data-disabled="true"] {
    cursor: not-allowed;
  }

  /* ===== SVG Element Styles ===== */
  .ray-menu-outer-ring {
    fill: none;
    stroke: var(--ray-ring-stroke);
    stroke-width: 2;
    opacity: 0.5;
  }

  .ray-menu-inner-ring {
    fill: var(--ray-center-fill);
    stroke: var(--ray-arc-stroke);
    stroke-width: 1;
  }

  .ray-menu-inner-ring[data-transparent="true"] {
    fill: transparent;
  }

  .ray-menu-arc {
    fill: var(--ray-arc-fill);
    stroke: var(--ray-arc-stroke);
    stroke-width: 1;
    opacity: 0.6;
  }

  .ray-menu-arc[data-hovered="true"],
  .ray-menu-arc[data-focused="true"] {
    fill: var(--ray-arc-fill-hover);
    stroke: var(--ray-arc-stroke-hover);
    stroke-width: 2;
    opacity: 1;
    filter: url(#glow);
  }

  .ray-menu-arc[data-disabled="true"] {
    opacity: 0.3;
  }

  /* ===== Frosted Glass Layer ===== */
  @keyframes ray-frost-enter {
    from { opacity: 0; transform: scale(var(--ray-pop-scale)); }
    to { opacity: 1; transform: scale(1); }
  }

  @keyframes ray-frost-exit {
    from { opacity: 1; transform: scale(1); }
    to { opacity: 0; transform: scale(var(--ray-pop-scale)); }
  }

  .ray-frost-wrapper {
    position: absolute;
    pointer-events: none;
    overflow: visible;
  }

  .ray-frost-wrapper[data-closing="true"] .ray-frost-layer {
    animation: ray-frost-exit var(--ray-exit-duration) var(--ray-exit-easing) forwards;
  }

  .ray-frost-layer {
    position: absolute;
    backdrop-filter: blur(var(--ray-frost-blur, 4px));
    -webkit-backdrop-filter: blur(var(--ray-frost-blur, 4px));
    background: rgb(255 255 255 / 0%);
    pointer-events: none;
    animation: ray-frost-enter var(--ray-enter-duration) var(--ray-enter-easing) forwards;
  }

  :host([frosted]) .ray-menu-container {
    z-index: 1;
  }

  :host([frosted]) .ray-menu-label {
    z-index: 2;
  }

  .ray-menu-parent-arc {
    fill: rgba(30, 30, 40, 0.3);
    stroke: rgba(255, 255, 255, 0.05);
    stroke-width: 1;
    opacity: 0.5;
  }

  .ray-menu-parent-arc[data-selected="true"] {
    fill: var(--ray-accent-glow);
    stroke: var(--ray-accent);
  }

  .ray-menu-back-arrow {
    fill: var(--ray-muted);
    font-size: 14px;
    text-anchor: middle;
    dominant-baseline: middle;
  }

  .ray-menu-label {
    position: absolute;
    z-index: 1;
    transform: translate(-50%, -50%);
    background: var(--ray-bg);
    color: var(--ray-text);
    border: 1px solid var(--ray-border);
    border-radius: var(--ray-radius);
    padding: var(--ray-padding-y) var(--ray-padding-x);
    font-size: var(--ray-font-size);
    font-weight: var(--ray-font-weight);
    font-family: var(--ray-font-family);
    white-space: nowrap;
    cursor: pointer;
    pointer-events: auto;
    transition: all var(--ray-transition);
    box-shadow: var(--ray-shadow);
    display: flex;
    align-items: center;
    gap: var(--ray-gap);
  }

  .ray-menu-label[data-hovered="true"] {
    background: var(--ray-accent);
    color: var(--ray-accent-text);
    transform: translate(-50%, -50%) scale(var(--ray-scale-hover));
    box-shadow: var(--ray-shadow-hover);
  }

  .ray-menu-label[data-focused="true"] {
    background: var(--ray-accent);
    color: var(--ray-accent-text);
    transform: translate(-50%, -50%) scale(var(--ray-scale-focus));
    box-shadow: 0 0 0 2px rgba(255, 255, 255, 0.8), var(--ray-shadow-hover);
  }

  .ray-menu-label[data-hovered="true"][data-focused="true"] {
    transform: translate(-50%, -50%) scale(var(--ray-scale-hover));
  }

  .ray-menu-label[data-disabled="true"] {
    opacity: var(--ray-disabled-opacity);
    cursor: not-allowed;
  }

  .ray-menu-label .ray-menu-key-hint {
    position: absolute;
    top: -8px;
    left: -8px;
    width: 18px;
    height: 18px;
    background: var(--ray-accent-text);
    color: var(--ray-bg);
    border-radius: 4px;
    font-size: var(--ray-hint-size);
    font-weight: 600;
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0;
    transition: opacity var(--ray-transition);
  }

  .ray-menu-container[data-keyboard-active="true"] .ray-menu-label .ray-menu-key-hint {
    opacity: 1;
  }

  .ray-menu-back-indicator {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    pointer-events: none;
    display: flex;
    align-items: center;
    justify-content: center;
  }

  .ray-menu-back-indicator .back-zone {
    position: absolute;
    border-radius: 50%;
    border: 2px dashed var(--ray-border);
    transition: all var(--ray-transition);
  }

  .ray-menu-back-indicator[data-active="true"] .back-zone {
    border-color: var(--ray-accent);
    background: var(--ray-accent-glow);
  }

  .ray-menu-back-indicator .back-progress {
    position: absolute;
    border-radius: 50%;
    border: 3px solid transparent;
    border-top-color: var(--ray-loading-spinner);
    animation: none;
  }

  .ray-menu-back-indicator[data-active="true"] .back-progress {
    animation: backProgressSpin 0.15s linear forwards;
  }

  @keyframes backProgressSpin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
  }

  .ray-menu-back-indicator .back-icon {
    font-size: 16px;
    color: var(--ray-muted);
    transition: all var(--ray-transition);
  }

  .ray-menu-back-indicator[data-active="true"] .back-icon {
    color: var(--ray-accent);
    transform: scale(1.2);
  }

  .ray-menu-shortcut {
    font-size: var(--ray-shortcut-size);
    opacity: 0.6;
  }

  .ray-menu-submenu-indicator {
    font-size: var(--ray-shortcut-size);
  }

  .ray-menu-loading-indicator {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    pointer-events: none;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--ray-gap);
  }

  .ray-menu-loading-spinner {
    width: 32px;
    height: 32px;
    border: 3px solid var(--ray-loading-track);
    border-top-color: var(--ray-loading-spinner);
    border-radius: 50%;
    animation: loadingSpin 0.8s linear infinite;
  }

  @keyframes loadingSpin {
    to { transform: rotate(360deg); }
  }

  .ray-menu-loading-text {
    font-size: var(--ray-shortcut-size);
    color: var(--ray-muted);
  }

  .ray-menu-error-indicator {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    pointer-events: none;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--ray-gap);
    color: var(--ray-error);
  }

  .ray-menu-error-icon {
    font-size: 24px;
  }

  .ray-menu-error-text {
    font-size: var(--ray-shortcut-size);
    max-width: 150px;
    text-align: center;
  }

  .ray-menu-label[data-loading="true"] {
    opacity: var(--ray-muted);
    pointer-events: none;
  }

  .ray-menu-label .ray-menu-label-spinner {
    width: 14px;
    height: 14px;
    border: 2px solid var(--ray-loading-track);
    border-top-color: var(--ray-loading-spinner);
    border-radius: 50%;
    animation: loadingSpin 0.8s linear infinite;
  }

  /* ===== Bubble Variant ===== */
  :host {
    --ray-bubble-fill: rgba(25, 25, 35, 0.92);
    --ray-bubble-fill-hover: rgba(80, 160, 240, 0.85);
    --ray-bubble-stroke: rgba(255, 255, 255, 0.08);
    --ray-bubble-stroke-hover: rgba(100, 180, 255, 0.8);
  }

  .ray-menu-bubble {
    fill: var(--ray-bubble-fill);
    stroke: var(--ray-bubble-stroke);
    stroke-width: 1.5;
    cursor: pointer;
    transition: fill 150ms ease, stroke 150ms ease, stroke-width 150ms ease, opacity 150ms ease;
    opacity: 0.95;
  }

  .ray-menu-bubble[data-hovered="true"],
  .ray-menu-bubble[data-focused="true"] {
    fill: var(--ray-bubble-fill-hover);
    stroke: var(--ray-bubble-stroke-hover);
    stroke-width: 2;
    opacity: 1;
    filter: url(#glow);
  }

  .ray-menu-bubble[data-disabled="true"] {
    opacity: 0.3;
    cursor: not-allowed;
  }

  .ray-menu-bubble-label {
    background: transparent;
    border: none;
    box-shadow: none;
    flex-direction: column;
    justify-content: center;
    text-align: center;
    padding: 4px;
    gap: 2px;
    pointer-events: none;
  }

  .ray-menu-bubble-label[data-hovered="true"] {
    background: transparent;
    box-shadow: none;
    transform: translate(-50%, -50%) scale(var(--ray-scale-hover));
  }

  .ray-menu-bubble-label[data-focused="true"] {
    background: transparent;
    box-shadow: none;
    transform: translate(-50%, -50%) scale(var(--ray-scale-focus));
  }

  .ray-menu-bubble-icon {
    font-size: 20px;
    line-height: 1;
  }

  .ray-menu-bubble-text {
    font-size: 10px;
    font-weight: 500;
    line-height: 1.2;
    max-width: 72px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  /* Dimmed parent bubbles */
  .ray-menu-bubble[data-dimmed="true"] {
    opacity: 0.3;
    cursor: default;
  }

  /* Selected parent bubble (highlighted) */
  .ray-menu-bubble[data-selected="true"] {
    stroke: var(--ray-bubble-stroke-hover);
    stroke-width: 2;
    opacity: 0.7;
  }

  /* Connector line from parent to submenu cluster */
  .ray-menu-connector {
    stroke: var(--ray-bubble-stroke);
    stroke-width: 1;
    stroke-dasharray: 4 3;
    opacity: 0.4;
  }

  /* Staggered entry animation for submenu bubbles */
  .ray-menu-bubble[data-submenu="true"]:not([data-dimmed="true"]) {
    animation: ray-bubble-pop 200ms cubic-bezier(0.16, 1, 0.3, 1) both;
  }

  @keyframes ray-bubble-pop {
    from { r: 0; opacity: 0; }
    to { opacity: 0.95; }
  }

  /* Dimmed labels */
  .ray-menu-label[data-dimmed="true"] {
    opacity: 0.3;
    pointer-events: none;
  }

  @media (prefers-reduced-motion: reduce) {
    .ray-menu-arc, .ray-menu-label { transition: none !important; }
    .ray-menu-container { animation: none !important; }
    .ray-menu-container[data-closing="true"] { animation: none !important; display: none; }
    .ray-menu-loading-spinner, .ray-menu-back-indicator .back-progress { animation: none !important; }
    .drop-target-overlay { animation: none !important; }
  }
`,S="http://www.w3.org/2000/svg",Q={menu:".ray-menu-arc",path:'.ray-menu-arc, .ray-menu-parent-arc[data-selected="true"]',all:".ray-menu-arc, .ray-menu-parent-arc"},tt={menu:".ray-menu-bubble:not([data-dimmed])",path:'.ray-menu-bubble:not([data-dimmed="true"])',all:".ray-menu-bubble"};function et(t,e,i){let n=document.createElement("div");n.className="ray-frost-wrapper",n.style.left=`${e.left}px`,n.style.top=`${e.top}px`,n.style.width=`${e.width}px`,n.style.height=`${e.height}px`;let r=a=>{let s=document.createElement("div");return s.className="ray-frost-layer",s.style.inset="0",s.style.clipPath=a,n.appendChild(s),s};return t.querySelectorAll(Q[i]).forEach(a=>{let s=a.getAttribute("d");s&&r(`path('${s}')`)}),t.querySelectorAll(tt[i]).forEach(a=>{let s=Number(a.getAttribute("cx")),o=Number(a.getAttribute("cy")),c=Number(a.getAttribute("r"));if(!c)return;let d=r("circle(50%)");d.style.inset="",d.style.left=`${s-c}px`,d.style.top=`${o-c}px`,d.style.width=`${c*2}px`,d.style.height=`${c*2}px`}),n}function z(t,e,i,n,r,a){let s={x:t+n*Math.cos(r),y:e+n*Math.sin(r)},o={x:t+n*Math.cos(a),y:e+n*Math.sin(a)},c={x:t+i*Math.cos(a),y:e+i*Math.sin(a)},d={x:t+i*Math.cos(r),y:e+i*Math.sin(r)},b=a-r>Math.PI?1:0;return[`M ${s.x} ${s.y}`,`A ${n} ${n} 0 ${b} 1 ${o.x} ${o.y}`,`L ${c.x} ${c.y}`,`A ${i} ${i} 0 ${b} 0 ${d.x} ${d.y}`,"Z"].join(" ")}function it(){let t=document.createElementNS(S,"defs"),e=document.createElementNS(S,"filter");e.setAttribute("id","glow"),e.setAttribute("x","-50%"),e.setAttribute("y","-50%"),e.setAttribute("width","200%"),e.setAttribute("height","200%");let i=document.createElementNS(S,"feGaussianBlur");i.setAttribute("stdDeviation","3"),i.setAttribute("result","coloredBlur");let n=document.createElementNS(S,"feMerge"),r=document.createElementNS(S,"feMergeNode");r.setAttribute("in","coloredBlur");let a=document.createElementNS(S,"feMergeNode");return a.setAttribute("in","SourceGraphic"),n.appendChild(r),n.appendChild(a),e.appendChild(i),e.appendChild(n),t.appendChild(e),t}function nt(t,e){let i=t*2+40,n=document.createElementNS(S,"svg");return n.setAttribute("class","ray-menu-svg"),n.setAttribute("width",String(i)),n.setAttribute("height",String(i)),n.setAttribute("viewBox",`0 0 ${i} ${i}`),e&&(n.style.pointerEvents="none"),n.appendChild(it()),n}function rt(t,e=-Math.PI/2,i=Math.PI*2){let n=t+20;if(Math.abs(i)<Math.PI*2-.01){let r=document.createElementNS(S,"path");r.setAttribute("class","ray-menu-outer-ring");let a=e+i,s=n+t*Math.cos(e),o=n+t*Math.sin(e),c=n+t*Math.cos(a),d=n+t*Math.sin(a),b=Math.abs(i)>Math.PI?1:0,l=i>0?1:0;return r.setAttribute("d",`M ${s} ${o} A ${t} ${t} 0 ${b} ${l} ${c} ${d}`),r}else{let r=document.createElementNS(S,"circle");return r.setAttribute("class","ray-menu-outer-ring"),r.setAttribute("cx",String(n)),r.setAttribute("cy",String(n)),r.setAttribute("r",String(t)),r}}function at(t,e,i,n=-Math.PI/2,r=Math.PI*2){let a=t+20;if(Math.abs(r)<Math.PI*2-.01&&!i){let s=document.createElementNS(S,"path");s.setAttribute("class","ray-menu-inner-ring"),s.setAttribute("data-transparent",String(i));let o=n+r,c=a+e*Math.cos(n),d=a+e*Math.sin(n),b=a+e*Math.cos(o),l=a+e*Math.sin(o),p=Math.abs(r)>Math.PI?1:0,u=r>0?1:0;return s.setAttribute("d",`M ${a} ${a} L ${c} ${d} A ${e} ${e} 0 ${p} ${u} ${b} ${l} Z`),s}else{let s=document.createElementNS(S,"circle");return s.setAttribute("class","ray-menu-inner-ring"),s.setAttribute("cx",String(a)),s.setAttribute("cy",String(a)),s.setAttribute("r",String(e)),s.setAttribute("data-transparent",String(i)),s}}function st(t,e,i,n,r,a,s,o,c){let d=document.createElementNS(S,"path");return d.setAttribute("class","ray-menu-arc"),d.setAttribute("d",z(t,e,i,n,r,a)),d.setAttribute("data-hovered",String(s)),d.setAttribute("data-disabled",String(o)),d.setAttribute("data-index",String(c)),d}function ot(t){let{item:e,angle:i,innerRadius:n,outerRadius:r,isHovered:a,isFocused:s,isDropTarget:o,index:c,showKeyHint:d}=t,b=E({x:0,y:0},{angle:i,distance:(n+r)/2}),l=document.createElement("div");l.className="ray-menu-label",l.id=`ray-menu-item-${c}`,l.style.left=`${b.x}px`,l.style.top=`${b.y}px`,o&&(l.style.pointerEvents="none"),l.setAttribute("role","menuitem"),e.disabled&&l.setAttribute("aria-disabled","true");let p=e.children&&e.children.length>0,u=typeof e.loadChildren=="function";if((p||u)&&l.setAttribute("aria-haspopup","menu"),l.setAttribute("data-hovered",String(a)),l.setAttribute("data-focused",String(s)),l.setAttribute("data-disabled",String(e.disabled||!1)),l.setAttribute("data-index",String(c)),d&&c<9){let h=document.createElement("span");h.className="ray-menu-key-hint",h.setAttribute("aria-hidden","true"),h.textContent=String(c+1),l.appendChild(h)}let m=document.createElement("span");if(m.textContent=e.label,l.appendChild(m),e.shortcut){let h=document.createElement("span");h.className="ray-menu-shortcut",h.textContent=e.shortcut,l.appendChild(h)}if(p||u){let h=document.createElement("span");h.className="ray-menu-submenu-indicator",h.setAttribute("aria-hidden","true"),h.textContent="\u25B8",l.appendChild(h)}return l}function lt(t,e){let i=(t-e)*2,n=document.createElement("div");n.className="ray-menu-back-indicator",n.setAttribute("role","button"),n.setAttribute("aria-label","Go back"),n.setAttribute("data-active","false");let r=document.createElement("div");r.className="back-zone",r.style.width=`${i}px`,r.style.height=`${i}px`;let a=document.createElement("div");a.className="back-progress",a.style.width=`${i+6}px`,a.style.height=`${i+6}px`;let s=document.createElement("div");return s.className="back-icon",s.textContent="\u21A9",n.appendChild(r),n.appendChild(a),n.appendChild(s),n}function F(t,e,i,n,r,a,s,o){let c=E({x:t,y:e},{angle:i,distance:n}),d=document.createElementNS(S,"circle");return d.setAttribute("class","ray-menu-bubble"),d.setAttribute("cx",String(c.x)),d.setAttribute("cy",String(c.y)),d.setAttribute("r",String(r)),d.setAttribute("data-hovered",String(a)),d.setAttribute("data-disabled",String(s)),d.setAttribute("data-index",String(o)),d}function q(t){let{item:e,angle:i,innerRadius:n,outerRadius:r,isHovered:a,isFocused:s,isDropTarget:o,index:c,showKeyHint:d}=t,b=E({x:0,y:0},{angle:i,distance:(n+r)/2}),l=document.createElement("div");l.className="ray-menu-label ray-menu-bubble-label",l.id=`ray-menu-item-${c}`,l.style.left=`${b.x}px`,l.style.top=`${b.y}px`,o&&(l.style.pointerEvents="none"),l.setAttribute("role","menuitem"),e.disabled&&l.setAttribute("aria-disabled","true");let p=e.children&&e.children.length>0,u=typeof e.loadChildren=="function";if((p||u)&&l.setAttribute("aria-haspopup","menu"),l.setAttribute("data-hovered",String(a)),l.setAttribute("data-focused",String(s)),l.setAttribute("data-disabled",String(e.disabled||!1)),l.setAttribute("data-index",String(c)),d&&c<9){let h=document.createElement("span");h.className="ray-menu-key-hint",h.setAttribute("aria-hidden","true"),h.textContent=String(c+1),l.appendChild(h)}if(e.icon){let h=document.createElement("span");h.className="ray-menu-bubble-icon",h.textContent=e.icon,l.appendChild(h)}let m=document.createElement("span");if(m.className="ray-menu-bubble-text",m.textContent=e.label,l.appendChild(m),p||u){let h=document.createElement("span");h.className="ray-menu-submenu-indicator",h.setAttribute("aria-hidden","true"),h.textContent="\u25B8",l.appendChild(h)}return l}function ct(t,e,i,n){if(i<=0)return{centers:[],angles:[]};let r=Math.min(i*.85,Math.PI*1.4),a=P(i,e-r/2,r);return{centers:a.map(s=>E(t,{angle:s,distance:n})),angles:a}}function dt(t,e,i,n,r,a=30){if(i<=0)return e;let s=Math.min(i*.85,Math.PI*1.4),o=P(i,e-s/2,s),c=1/0,d=-1/0,b=1/0,l=-1/0;for(let u of o){let m=t.x+n*Math.cos(u),h=t.y+n*Math.sin(u);c=Math.min(c,m),d=Math.max(d,m),b=Math.min(b,h),l=Math.max(l,h)}if(c>=a&&d<=r.width-a&&b>=a&&l<=r.height-a)return e;let p=e;if(d>r.width-a?p=Math.PI-(d-(r.width-a))/n:c<a&&(p=(a-c)/n),l>r.height-a){let u=(l-(r.height-a))/n;p-=u}else if(b<a){let u=(a-b)/n;p+=u}return p}function G(t,e,i,n){let r=document.createElementNS(S,"line");return r.setAttribute("class","ray-menu-connector"),r.setAttribute("x1",String(t)),r.setAttribute("y1",String(e)),r.setAttribute("x2",String(i)),r.setAttribute("y2",String(n)),r}function ht(t,e,i,n,r){if(i.length===0)return;let a=i[0],s=a.items,o=P(s.length,n.startAngle,n.sweepAngle),c=n.radius*.72,d=Math.min(c*Math.sin(Math.PI/Math.max(s.length,1))*.85,(n.radius-n.innerRadius)/2),b=Math.min(d,48),l=s.findIndex(p=>p.id===a.item.id);s.forEach((p,u)=>{let m=o[u],h=u===l,f=F(r,r,m,c,b,!1,p.disabled||!1,u);f.setAttribute("data-level","0"),f.setAttribute("data-dimmed","true"),h&&(f.setAttribute("data-selected","true"),f.setAttribute("data-dimmed","false")),t.appendChild(f);let x=q({item:p,angle:m,innerRadius:n.innerRadius,outerRadius:n.radius,isHovered:!1,isFocused:!1,isDropTarget:!1,index:u,showKeyHint:!1});x.setAttribute("data-level","0"),x.setAttribute("data-dimmed","true"),h&&x.setAttribute("data-dimmed","false"),e.appendChild(x)});for(let p=0;p<i.length-1;p++){let u=i[p];if(!u.parentCenter||!u.submenuAngles)continue;let m=i[p+1],h=u.item.children||[],f=h.findIndex(y=>y.id===m.item.id),x=E(u.parentCenter,{angle:u.entryAngle,distance:(u.submenuRadius||60)*.5});t.appendChild(G(u.parentCenter.x,u.parentCenter.y,x.x,x.y));let M=u.submenuRadius||60,T=Math.min(M*.38,30);h.forEach((y,I)=>{let R=u.submenuAngles[I],L=E(u.parentCenter,{angle:R,distance:M}),g=document.createElementNS(S,"circle");g.setAttribute("class","ray-menu-bubble"),g.setAttribute("cx",String(L.x)),g.setAttribute("cy",String(L.y)),g.setAttribute("r",String(T)),g.setAttribute("data-hovered","false"),g.setAttribute("data-disabled",String(y.disabled||!1)),g.setAttribute("data-index",String(I)),g.setAttribute("data-level",String(p+1)),g.setAttribute("data-dimmed","true"),g.setAttribute("data-submenu","true"),I===f&&(g.setAttribute("data-selected","true"),g.setAttribute("data-dimmed","false")),t.appendChild(g)})}}function ut(t,e,i,n,r){e.length!==0&&e.forEach((a,s)=>{let o=i.radius+s*n,c=s===0?i.innerRadius:i.radius+(s-1)*n,d=a.items,b=P(d.length,i.startAngle,i.sweepAngle),l=d.findIndex(p=>p.id===a.item.id);d.forEach((p,u)=>{let m=b[u],h=Math.PI*2/d.length,f=.05,x=m-h/2+f/2,M=m+h/2-f/2,T=u===l,y=document.createElementNS(S,"path");y.setAttribute("class","ray-menu-parent-arc"),y.setAttribute("d",z(r+20,r+20,c,o,x,M)),y.setAttribute("data-selected",String(T)),t.appendChild(y)})})}var k="http://www.w3.org/2000/svg",$="rgba(100, 180, 255, 0.5)";function pt(t){let e=t.closest("ray-menu");if(e){let i=getComputedStyle(e).getPropertyValue("--ray-accent").trim();if(i)return i}return $}function B(t,e,i){let n=document.createElementNS(k,"stop");return n.setAttribute("offset",t),n.setAttribute("stop-color",e),n.setAttribute("stop-opacity",i),n}function mt(){let t=document.createElementNS(k,"svg");t.setAttribute("class","ray-menu-drift-trace"),t.style.cssText=`
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    pointer-events: none;
    z-index: 9998;
  `;let e=document.createElementNS(k,"defs"),i=document.createElementNS(k,"linearGradient");i.setAttribute("id","trailGradient"),i.setAttribute("gradientUnits","userSpaceOnUse"),i.appendChild(B("0%",$,"0")),i.appendChild(B("100%",$,"0.6"));let n=document.createElementNS(k,"linearGradient");n.setAttribute("id","anchorGradient"),n.setAttribute("gradientUnits","userSpaceOnUse"),n.appendChild(B("0%",$,"0.8")),n.appendChild(B("100%",$,"0.2"));let r=document.createElementNS(k,"filter");r.setAttribute("id","trailBlur"),r.setAttribute("x","-50%"),r.setAttribute("y","-50%"),r.setAttribute("width","200%"),r.setAttribute("height","200%");let a=document.createElementNS(k,"feGaussianBlur");return a.setAttribute("stdDeviation","2"),r.appendChild(a),e.appendChild(i),e.appendChild(n),e.appendChild(r),t.appendChild(e),t}function bt(t,e){let{menuPosition:i,pointerPosition:n,positionHistory:r,timestampHistory:a,velocity:s,currentRadius:o,hoveredIndex:c,itemCount:d,startAngle:b,sweepAngle:l,showTrailPath:p,showAnchorLine:u}=e,m=pt(t),h=300,f=20,x=t.querySelector("defs");for(;t.lastChild&&t.lastChild!==x;)t.removeChild(t.lastChild);let M=t.querySelector("#trailGradient");M&&M.querySelectorAll("stop").forEach(A=>A.setAttribute("stop-color",m));let T=t.querySelector("#anchorGradient");T&&T.querySelectorAll("stop").forEach(A=>A.setAttribute("stop-color",m));let y=W(r,a,h,f),I=Math.sqrt(s.vx**2+s.vy**2),R=Math.min(1,I/500),L=P(d,b,l),g=c>=0?L[c]:void 0,K=C(i,n);if(u&&g!==void 0&&K>o){let A={x:i.x+Math.cos(g)*o,y:i.y+Math.sin(g)*o},_=t.querySelector("#anchorGradient");_&&(_.setAttribute("x1",String(A.x)),_.setAttribute("y1",String(A.y)),_.setAttribute("x2",String(n.x)),_.setAttribute("y2",String(n.y)));let v=document.createElementNS(k,"path");v.setAttribute("d",`M ${A.x},${A.y} L ${n.x},${n.y}`),v.setAttribute("fill","none"),v.setAttribute("stroke","url(#anchorGradient)"),v.setAttribute("stroke-width","2"),v.setAttribute("stroke-linecap","round"),v.setAttribute("stroke-dasharray","8 4"),v.setAttribute("opacity","0.6"),t.appendChild(v);let w=document.createElementNS(k,"circle");w.setAttribute("cx",String(A.x)),w.setAttribute("cy",String(A.y)),w.setAttribute("r","4"),w.setAttribute("fill",m),w.setAttribute("opacity","0.9"),t.appendChild(w)}if(p){if(y.length>=2){let _="M "+y.map(w=>`${w.x},${w.y}`).join(" L "),v=document.createElementNS(k,"path");v.setAttribute("d",_),v.setAttribute("fill","none"),v.setAttribute("stroke","url(#trailGradient)"),v.setAttribute("stroke-width",String(3+R*2)),v.setAttribute("stroke-linecap","round"),v.setAttribute("stroke-linejoin","round"),v.setAttribute("filter","url(#trailBlur)"),t.appendChild(v)}y.forEach((_,v)=>{let w=document.createElementNS(k,"circle");w.setAttribute("cx",String(_.x)),w.setAttribute("cy",String(_.y)),w.setAttribute("r",String(2+v/y.length*3)),w.setAttribute("fill",m),w.setAttribute("opacity",String(_.opacity*.5)),t.appendChild(w)});let A=document.createElementNS(k,"circle");if(A.setAttribute("cx",String(n.x)),A.setAttribute("cy",String(n.y)),A.setAttribute("r","6"),A.setAttribute("fill",m),A.setAttribute("opacity","0.8"),A.setAttribute("filter","url(#trailBlur)"),t.appendChild(A),I>50){let _=document.createElementNS(k,"line");_.setAttribute("x1",String(n.x)),_.setAttribute("y1",String(n.y)),_.setAttribute("x2",String(n.x+s.vx/I*30)),_.setAttribute("y2",String(n.y+s.vy/I*30)),_.setAttribute("stroke",m),_.setAttribute("stroke-width","2"),_.setAttribute("stroke-linecap","round"),_.setAttribute("opacity",String(R*.5)),t.appendChild(_)}}}var yt=typeof HTMLElement<"u"?HTMLElement:class{},gt=class extends yt{_items=[];_isOpen=!1;_isClosing=!1;_position={x:0,y:0};_hoveredIndex=-1;_flipState={mode:"none",flipX:!1,flipY:!1,scaleX:1,scaleY:1,transform:"scale(1, 1)"};_pointerPosition=null;_centerTransparent=!0;_showTrailPath=!1;_showAnchorLine=!1;_positionHistory=[];_timestampHistory=[];_velocity={vx:0,vy:0};_driftTraceSvg=null;_isDropTarget=!1;_springLoadTimer=null;_springLoadItemId=null;_springLoadDelay=500;_navStack=[];_currentItems=[];_submenuEntryConfirmed=!1;_backDwellTimer=null;_centerSafeZone=25;_backDwellDelay=150;_backIndicatorEl=null;_backProgressRAF=null;_dragThroughVelocityThreshold=200;_dragThroughDistanceThreshold=.7;_submenuRadiusStep=60;_instantDragThrough=!1;_focusedIndex=-1;_keyboardActive=!1;_isLoading=!1;_loadingItemId=null;_loadError=null;_loadingIndicatorEl=null;_scrollBehavior="close";_scrollCloseThreshold=10;_initialScrollY=0;_initialScrollX=0;_documentPosition={x:0,y:0};_savedBodyOverflow="";_savedBodyPaddingRight="";_variant="slice";_hasRenderedOnce=!1;_frosted=!1;_isStatic=!1;_defaultOpen=!1;_config={...D};_pointerDownPos=null;_pointerDownTime=0;_handlePointerMove=this._onPointerMove.bind(this);_handleClick=this._onClick.bind(this);_handlePointerDown=this._onPointerDown.bind(this);_handlePointerUp=this._onPointerUp.bind(this);_handleKeyDown=this._onKeyDown.bind(this);_handleDragOver=this._onDragOver.bind(this);_handleScroll=this._onScroll.bind(this);static get observedAttributes(){return["radius","inner-radius","infinite-selection","center-deadzone","infinite-threshold","edge-behavior","show-trail-path","show-anchor-line","center-transparent","instant-drag-through","scroll-behavior","scroll-threshold","start-angle","sweep-angle","static","default-open","variant","frosted"]}constructor(){super(),this.attachShadow({mode:"open"}),this._initStyles()}get items(){return this._items}set items(t){this._items=t,this._isOpen&&!this._isClosing&&this._render()}get isOpen(){return this._isOpen}get isDropTarget(){return this._isDropTarget}get isLoading(){return this._isLoading}get submenuDepth(){return this._navStack.length}open(t,e){let i={x:t,y:e},n={width:window.innerWidth,height:window.innerHeight},r=U(i,this._config.radius,n);(this._config.edgeBehavior==="flip"||this._config.smartFlip)&&(this._flipState=j(i,this._config.radius,r)),this._config.edgeBehavior==="shift"||this._config.edgeDetection?this._position={x:i.x+r.offset.x,y:i.y+r.offset.y}:this._position=i,this._isOpen=!0,this._hoveredIndex=-1,this._navStack=[],this._currentItems=[...this._items],this._submenuEntryConfirmed=!0,this._initialScrollX=window.scrollX,this._initialScrollY=window.scrollY,this._documentPosition={x:this._position.x+this._initialScrollX,y:this._position.y+this._initialScrollY},this._scrollBehavior==="lock"&&this._lockScroll(),this._render(),this._addGlobalListeners(),this.dispatchEvent(new CustomEvent("ray-open",{detail:this._position}))}close(){if(this._defaultOpen&&this._isStatic){this._hoveredIndex=-1,this._focusedIndex=-1,this._keyboardActive=!1,this._navStack=[],this._currentItems=[...this._items],this._render();return}let t=this.shadowRoot?.querySelector(".ray-menu-container"),e=()=>{this._isOpen=!1,this._isClosing=!1,this._isDropTarget=!1,this._hoveredIndex=-1,this._focusedIndex=-1,this._keyboardActive=!1,this._isLoading=!1,this._loadingItemId=null,this._loadError=null,this._pointerPosition=null,this._positionHistory=[],this._timestampHistory=[],this._velocity={vx:0,vy:0},this._navStack=[],this._currentItems=[],this._hasRenderedOnce=!1,this._clearSpringLoad(),this._clearBackDwell(),this._removeBackIndicator(),this._removeLoadingIndicator(),this._clearContainer(),this._removeDriftTrace(),window.removeEventListener("dragover",this._handleDragOver),this._scrollBehavior==="lock"&&this._unlockScroll()};this._removeGlobalListeners(),this._isClosing=!0,this._isDropTarget?e():t?(t.setAttribute("data-closing","true"),this.shadowRoot?.querySelectorAll(".ray-frost-wrapper").forEach(i=>i.setAttribute("data-closing","true")),t.addEventListener("animationend",e,{once:!0}),setTimeout(e,200)):e(),this.dispatchEvent(new CustomEvent("ray-close"))}toggle(t,e){this._isOpen?this.close():this.open(t,e)}goBack(){return this._exitSubmenu()}goToRoot(){for(;this._navStack.length>0;)this._exitSubmenu()}openAsDropTarget(t,e){this._isDropTarget=!0,this.open(t,e),window.addEventListener("dragover",this._handleDragOver)}updateHoverFromPoint(t,e){if(!this._isOpen)return;this._pointerPosition={x:t,y:e},this._trackVelocity(),this._checkSubmenuEntryConfirmation(),this._checkDragThrough(),this._checkDragBack();let i=this._calculateHoveredIndex(this._pointerPosition);i!==this._hoveredIndex&&(this._hoveredIndex=i,this._updateSelectionState(),this._handleSpringLoad())}dropOnHovered(t){if(!this._isOpen||this._hoveredIndex<0||this._hoveredIndex>=this._currentItems.length)return this.close(),null;let e=this._currentItems[this._hoveredIndex];return e.disabled||e.selectable===!1?(this.close(),null):(this.dispatchEvent(new CustomEvent("ray-drop",{detail:{item:e,data:t}})),e.onSelect?.(),this.dispatchEvent(new CustomEvent("ray-select",{detail:e})),this.close(),e)}cancelDrop(){this._clearSpringLoad(),this.close()}getHoveredItem(){return this._hoveredIndex>=0&&this._hoveredIndex<this._currentItems.length?this._currentItems[this._hoveredIndex]:null}connectedCallback(){this.hasAttribute("static")&&(this._isStatic=!0,this._updateStaticMode()),this.hasAttribute("default-open")&&(this._defaultOpen=!0,requestAnimationFrame(()=>{let t=this.getBoundingClientRect();this.open(t.left+t.width/2,t.top+t.height/2)})),this._render()}_updateStaticMode(){if(!this.shadowRoot)return;let t=this.shadowRoot.host;this._isStatic?(t.style.position="relative",t.style.width="auto",t.style.height="auto",t.style.top="auto",t.style.left="auto"):(t.style.position="",t.style.width="",t.style.height="",t.style.top="",t.style.left="")}disconnectedCallback(){this._removeGlobalListeners()}attributeChangedCallback(t,e,i){switch(t){case"radius":this._config.radius=Number(i)||D.radius;break;case"inner-radius":this._config.innerRadius=Number(i)||D.innerRadius;break;case"infinite-selection":this._config.infiniteSelection=i!==null&&i!=="false";break;case"center-deadzone":this._config.centerDeadzone=Number(i)||D.centerDeadzone;break;case"infinite-threshold":this._config.infiniteThreshold=Number(i)||D.infiniteThreshold;break;case"edge-behavior":this._config.edgeBehavior=i||D.edgeBehavior;break;case"show-trail-path":this._showTrailPath=i!==null&&i!=="false";break;case"show-anchor-line":this._showAnchorLine=i!==null&&i!=="false";break;case"center-transparent":this._centerTransparent=i!=="false";break;case"instant-drag-through":this._instantDragThrough=i!==null&&i!=="false";break;case"scroll-behavior":i==="keep"||i==="lock"||i==="none"?this._scrollBehavior=i:this._scrollBehavior="close";break;case"scroll-threshold":this._scrollCloseThreshold=Number(i)||10;break;case"start-angle":this._config.startAngle=i!==null?Number(i)*Math.PI/180:D.startAngle;break;case"sweep-angle":this._config.sweepAngle=i!==null?Number(i)*Math.PI/180:D.sweepAngle;break;case"static":this._isStatic=i!==null&&i!=="false",this._updateStaticMode();break;case"default-open":this._defaultOpen=i!==null&&i!=="false";break;case"variant":this._variant=i==="bubble"?"bubble":"slice";break;case"frosted":i===null||i==="false"?this._frosted=!1:i==="path"||i==="all"?this._frosted=i:this._frosted="menu";break}this._isOpen&&this._render()}_onPointerMove(t){if(!this._isOpen)return;this._pointerPosition={x:t.clientX,y:t.clientY};let e=this._calculateHoveredIndex(this._pointerPosition);this._keyboardActive&&(this._keyboardActive=!1,this._focusedIndex=-1,this._setKeyboardActiveAttribute(!1)),e!==this._hoveredIndex&&(this._hoveredIndex=e,this._updateSelectionState()),this._showTrailPath||this._showAnchorLine||this._isDropTarget?(this._trackVelocity(),this._isDropTarget&&(this._checkSubmenuEntryConfirmation(),this._checkDragThrough(),this._checkDragBack()),(this._showTrailPath||this._showAnchorLine)&&this._updateDriftTrace()):this._driftTraceSvg&&this._removeDriftTrace()}_onDragOver(t){!this._isOpen||!this._isDropTarget||this.updateHoverFromPoint(t.clientX,t.clientY)}_onClick(t){if(this._isOpen){if(C(this._position,{x:t.clientX,y:t.clientY})<this._getCurrentInnerRadius()){this._navStack.length>0?this._exitSubmenu():this.close();return}if(this._hoveredIndex>=0&&this._hoveredIndex<this._currentItems.length){let e=this._currentItems[this._hoveredIndex];e.disabled||this._selectItem(e)}else this.close()}}_onPointerDown(t){!this._isOpen||t.pointerType!=="touch"||(this._pointerDownPos={x:t.clientX,y:t.clientY},this._pointerDownTime=Date.now())}_onPointerUp(t){if(!this._isOpen||t.pointerType!=="touch"||!this._pointerDownPos)return;let e=Date.now()-this._pointerDownTime,i=C(this._pointerDownPos,{x:t.clientX,y:t.clientY});this._pointerDownPos=null,i<20&&e<300&&this._onClick(t)}_onScroll(){if(!this._isOpen||this._scrollBehavior==="none"||this._scrollBehavior==="lock")return;let t=window.scrollX,e=window.scrollY;if(this._scrollBehavior==="close"){let i=Math.abs(t-this._initialScrollX),n=Math.abs(e-this._initialScrollY);(i>this._scrollCloseThreshold||n>this._scrollCloseThreshold)&&this.close()}else if(this._scrollBehavior==="keep"){let i=this._documentPosition.x-t,n=this._documentPosition.y-e;if(this._position={x:i,y:n},this.shadowRoot){let r=this.shadowRoot.querySelector(".ray-menu-container");r&&(r.style.left=`${this._position.x}px`,r.style.top=`${this._position.y}px`)}}}_lockScroll(){let t=window.innerWidth-document.documentElement.clientWidth;this._savedBodyOverflow=document.body.style.overflow,this._savedBodyPaddingRight=document.body.style.paddingRight,document.body.style.overflow="hidden",t>0&&(document.body.style.paddingRight=`${t}px`)}_unlockScroll(){document.body.style.overflow=this._savedBodyOverflow,document.body.style.paddingRight=this._savedBodyPaddingRight,this._savedBodyOverflow="",this._savedBodyPaddingRight=""}_onKeyDown(t){if(!this._isOpen)return;let e=this._currentItems.length;if(e!==0)switch(t.key){case"Escape":this.close(),t.preventDefault();break;case"ArrowLeft":this._activateKeyboardMode(),this._moveFocus(-1),t.preventDefault();break;case"ArrowRight":this._activateKeyboardMode(),this._moveFocus(1),t.preventDefault();break;case"ArrowUp":this._navStack.length>0?this._exitSubmenu():this.close(),t.preventDefault();break;case"ArrowDown":case"Enter":case" ":if(this._focusedIndex>=0&&this._focusedIndex<e){let i=this._currentItems[this._focusedIndex];i.disabled||this._selectItem(i)}else this._keyboardActive&&e>0?(this._focusedIndex=0,this._updateSelectionState()):this._activateKeyboardMode();t.preventDefault();break;case"Home":this._activateKeyboardMode(),this._focusedIndex=0,this._updateSelectionState(),t.preventDefault();break;case"End":this._activateKeyboardMode(),this._focusedIndex=e-1,this._updateSelectionState(),t.preventDefault();break;case"Backspace":this._navStack.length>0&&this._exitSubmenu(),t.preventDefault();break;default:if(t.key>="1"&&t.key<="9"){let i=parseInt(t.key,10)-1;if(i<e){this._activateKeyboardMode(),this._focusedIndex=i;let n=this._currentItems[i];n.disabled||this._selectItem(n)}t.preventDefault()}break}}_initStyles(){if(!this.shadowRoot)return;let t=document.createElement("style");t.textContent=J,this.shadowRoot.appendChild(t)}_addGlobalListeners(){window.addEventListener("pointermove",this._handlePointerMove),window.addEventListener("click",this._handleClick),window.addEventListener("pointerdown",this._handlePointerDown),window.addEventListener("pointerup",this._handlePointerUp),window.addEventListener("keydown",this._handleKeyDown),(this._scrollBehavior==="close"||this._scrollBehavior==="keep")&&window.addEventListener("scroll",this._handleScroll,{passive:!0})}_removeGlobalListeners(){window.removeEventListener("pointermove",this._handlePointerMove),window.removeEventListener("click",this._handleClick),window.removeEventListener("pointerdown",this._handlePointerDown),window.removeEventListener("pointerup",this._handlePointerUp),window.removeEventListener("keydown",this._handleKeyDown),window.removeEventListener("scroll",this._handleScroll)}_trackVelocity(){if(!this._pointerPosition)return;let t=Date.now();for(this._positionHistory.push({...this._pointerPosition}),this._timestampHistory.push(t);this._positionHistory.length>20;)this._positionHistory.shift(),this._timestampHistory.shift();this._velocity=Z(this._positionHistory,this._timestampHistory)}_getCurrentRadius(){return this._variant==="bubble"?this._config.radius:this._config.radius+this._navStack.length*this._submenuRadiusStep}_getCurrentInnerRadius(){return this._variant==="bubble"?this._config.innerRadius:this._navStack.length===0?this._config.innerRadius:this._config.radius+(this._navStack.length-1)*this._submenuRadiusStep}_calculateHoveredIndex(t){if(this._variant==="bubble")return this._calculateBubbleHoveredIndex(t);let e=C(this._position,t),i=this._getCurrentInnerRadius(),n=this._getCurrentRadius();if(e<(this._config.infiniteSelection?Math.max(this._config.centerDeadzone,i):i)||!this._config.infiniteSelection&&e>n*1.5||this._config.infiniteSelection&&this._config.infiniteThreshold>0&&e>this._config.infiniteThreshold)return-1;let r=N(this._position,t);r=this._adjustAngleForFlip(r);let a=P(this._currentItems.length,this._config.startAngle,this._config.sweepAngle);return O(r,a)}_adjustAngleForFlip(t){let e=t;return this._flipState.flipX&&(e=Math.PI-e),this._flipState.flipY&&(e=-e),e}_svgToScreen(t){let e=this._config.radius+20;return{x:this._position.x+(t.x-e),y:this._position.y+(t.y-e)}}_calculateBubbleHoveredIndex(t){if(this._navStack.length===0)return this._calculateRootBubbleHoveredIndex(t);let e=this._navStack[this._navStack.length-1];if(!e.parentCenter||!e.submenuAngles)return-1;let i=this._svgToScreen(e.parentCenter),n=C(this._position,t);return n>=this._config.innerRadius&&n<=this._config.radius*1.3&&n<C(i,t)?(this._handleBubbleLevelChange(),-1):n<this._config.innerRadius||this._config.infiniteSelection&&this._config.infiniteThreshold>0&&C(i,t)>this._config.infiniteThreshold?-1:O(N(i,t),e.submenuAngles)}_calculateRootBubbleHoveredIndex(t){let e=C(this._position,t);if(e<(this._config.infiniteSelection?Math.max(this._config.centerDeadzone,this._config.innerRadius):this._config.innerRadius)||!this._config.infiniteSelection&&e>this._config.radius*1.5||this._config.infiniteSelection&&this._config.infiniteThreshold>0&&e>this._config.infiniteThreshold)return-1;let i=N(this._position,t);i=this._adjustAngleForFlip(i);let n=P((this._navStack.length>0?this._navStack[0].items:this._currentItems).length,this._config.startAngle,this._config.sweepAngle);return O(i,n)}_handleBubbleLevelChange(){for(;this._navStack.length>0;)this._exitSubmenu()}_selectItem(t){let e=t.children&&t.children.length>0,i=typeof t.loadChildren=="function";if(e||i){let n=this._pointerPosition?N(this._position,this._pointerPosition):this._config.startAngle;this._enterSubmenu(t,n,!0);return}t.selectable!==!1&&(t.onSelect?.(),this.dispatchEvent(new CustomEvent("ray-select",{detail:t})),this.close())}_clearSpringLoad(){this._springLoadTimer!==null&&(window.clearTimeout(this._springLoadTimer),this._springLoadTimer=null),this._springLoadItemId=null}async _enterSubmenu(t,e,i=!1){let n=t.children&&t.children.length>0,r=typeof t.loadChildren=="function";if(!(!n&&!r)){if(!n&&r){await this._loadChildrenAsync(t,e,i);return}this._performSubmenuEntry(t,e,i)}}async _loadChildrenAsync(t,e,i){if(t.loadChildren){this._isLoading=!0,this._loadingItemId=t.id,this._loadError=null,this._showLoadingIndicator(t),this.dispatchEvent(new CustomEvent("ray-load-start",{detail:t}));try{let n=await t.loadChildren();if(!this._isOpen||this._loadingItemId!==t.id)return;t.children=n,this._isLoading=!1,this._loadingItemId=null,this._removeLoadingIndicator(),this.dispatchEvent(new CustomEvent("ray-load-complete",{detail:t})),n.length>0&&this._performSubmenuEntry(t,e,i)}catch(n){if(!this._isOpen||this._loadingItemId!==t.id)return;this._isLoading=!1,this._loadingItemId=null,this._loadError=n instanceof Error?n:new Error(String(n)),this._showErrorIndicator(this._loadError),this.dispatchEvent(new CustomEvent("ray-load-error",{detail:{item:t,error:this._loadError}})),setTimeout(()=>{this._loadError&&(this._loadError=null,this._removeLoadingIndicator())},2e3)}}}_performSubmenuEntry(t,e,i){if(!t.children?.length)return;let n={item:t,entryAngle:e,items:[...this._currentItems]};if(this._variant==="bubble"){let r=this._config.radius+20,a=this._config.radius*.72,s=this._currentItems.findIndex(u=>u.id===t.id),o,c;if(this._navStack.length>0&&this._navStack[this._navStack.length-1].parentCenter){let u=this._navStack[this._navStack.length-1],m=u.submenuAngles||[];c=s>=0&&s<m.length?m[s]:e;let h=u.submenuRadius||60;o=E(u.parentCenter,{angle:c,distance:h})}else{let u=P(this._currentItems.length,this._config.startAngle,this._config.sweepAngle);c=s>=0?u[s]:e,o=E({x:r,y:r},{angle:c,distance:a})}let d=Math.pow(.92,this._navStack.length),b=Math.max(a*1.1*d,65),l=dt(this._svgToScreen(o),c,t.children.length,b,{width:window.innerWidth,height:window.innerHeight}),p=ct(o,l,t.children.length,b);n.parentCenter=o,n.submenuRadius=b,n.submenuAngles=p.angles}this._navStack.push(n),this._currentItems=t.children,this._hoveredIndex=-1,this._focusedIndex=this._keyboardActive?0:-1,this._submenuEntryConfirmed=i,this._clearSpringLoad(),this._clearBackDwell(),this._render(),this.dispatchEvent(new CustomEvent("ray-submenu-enter",{detail:{item:t,depth:this._navStack.length}}))}_exitSubmenu(){if(this._navStack.length===0)return!1;let t=this._navStack.pop();return this._currentItems=t.items,this._hoveredIndex=-1,this._focusedIndex=this._keyboardActive?this._currentItems.findIndex(e=>e.id===t.item.id):-1,this._clearSpringLoad(),this._render(),this.dispatchEvent(new CustomEvent("ray-submenu-exit",{detail:{item:t.item,depth:this._navStack.length}})),!0}_checkDragThrough(){if(!this._instantDragThrough||!this._pointerPosition||this._hoveredIndex<0)return;let t=this._currentItems[this._hoveredIndex],e=t?.children&&t.children.length>0,i=typeof t?.loadChildren=="function";if(!e&&!i)return;let n=C(this._position,this._pointerPosition),r=this._getCurrentRadius(),a=N(this._position,this._pointerPosition),s=this._velocity.vx*Math.cos(a)+this._velocity.vy*Math.sin(a)>this._dragThroughVelocityThreshold,o=n>r*this._dragThroughDistanceThreshold;s&&o&&this._enterSubmenu(t,a)}_checkSubmenuEntryConfirmation(){if(this._submenuEntryConfirmed||this._navStack.length===0||!this._pointerPosition)return;let t=C(this._position,this._pointerPosition),e=this._getCurrentInnerRadius(),i=this._getCurrentRadius();t>=e&&t<=i*1.2&&(this._submenuEntryConfirmed=!0)}_clearBackDwell(){this._backDwellTimer!==null&&(window.clearTimeout(this._backDwellTimer),this._backDwellTimer=null),this._backProgressRAF!==null&&(cancelAnimationFrame(this._backProgressRAF),this._backProgressRAF=null),this._updateBackIndicator(!1)}_checkDragBack(){if(!this._pointerPosition||this._navStack.length===0||!this._submenuEntryConfirmed)return;let t=C(this._position,this._pointerPosition),e=this._config.innerRadius;if(t<this._centerSafeZone){this._clearBackDwell();return}t<e&&t>=this._centerSafeZone?(this._updateBackIndicator(!0),this._backDwellTimer===null&&(this._backDwellTimer=window.setTimeout(()=>{this._backDwellTimer=null,this._exitSubmenu()},this._backDwellDelay))):this._clearBackDwell()}_handleSpringLoad(){let t=this.getHoveredItem();(!t||t.id!==this._springLoadItemId)&&this._clearSpringLoad();let e=t?.children&&t.children.length>0,i=typeof t?.loadChildren=="function";(e||i)&&t&&t.id!==this._springLoadItemId&&(this._springLoadItemId=t.id,this._springLoadTimer=window.setTimeout(()=>{let n=N(this._position,this._pointerPosition);this._enterSubmenu(t,n,!0)},this._springLoadDelay))}_createBackIndicator(t){if(this._navStack.length===0){this._removeBackIndicator();return}let e=lt(this._config.innerRadius,this._centerSafeZone);t.appendChild(e),this._backIndicatorEl=e}_updateBackIndicator(t){this._backIndicatorEl&&this._backIndicatorEl.setAttribute("data-active",String(t))}_removeBackIndicator(){this._backIndicatorEl&&(this._backIndicatorEl.remove(),this._backIndicatorEl=null)}_showLoadingIndicator(t){if(this._removeLoadingIndicator(),!this.shadowRoot)return;let e=this.shadowRoot.querySelector(".ray-menu-container");if(!e)return;e.querySelectorAll(".ray-menu-label").forEach(a=>{let s=parseInt(a.getAttribute("data-index")||"-1",10);if(s>=0&&this._currentItems[s]?.id===t.id){a.setAttribute("data-loading","true");let o=document.createElement("span");o.className="ray-menu-label-spinner",a.appendChild(o)}});let i=document.createElement("div");i.className="ray-menu-loading-indicator",i.setAttribute("role","status"),i.setAttribute("aria-live","polite");let n=document.createElement("div");n.className="ray-menu-loading-spinner";let r=document.createElement("div");r.className="ray-menu-loading-text",r.textContent="Loading...",i.appendChild(n),i.appendChild(r),e.appendChild(i),this._loadingIndicatorEl=i}_showErrorIndicator(t){if(this._removeLoadingIndicator(),!this.shadowRoot)return;let e=this.shadowRoot.querySelector(".ray-menu-container");if(!e)return;let i=document.createElement("div");i.className="ray-menu-error-indicator";let n=document.createElement("div");n.className="ray-menu-error-icon",n.textContent="\u26A0";let r=document.createElement("div");r.className="ray-menu-error-text",r.textContent=t.message||"Failed to load",i.appendChild(n),i.appendChild(r),e.appendChild(i),this._loadingIndicatorEl=i}_removeLoadingIndicator(){this._loadingIndicatorEl&&(this._loadingIndicatorEl.remove(),this._loadingIndicatorEl=null),this.shadowRoot&&this.shadowRoot.querySelectorAll('.ray-menu-label[data-loading="true"]').forEach(t=>{t.removeAttribute("data-loading");let e=t.querySelector(".ray-menu-label-spinner");e&&e.remove()})}_clearContainer(){if(!this.shadowRoot)return;this.shadowRoot.querySelectorAll(".ray-frost-wrapper").forEach(e=>e.remove());let t=this.shadowRoot.querySelector(".ray-menu-container");t&&t.remove()}_activateKeyboardMode(){this._keyboardActive||(this._keyboardActive=!0,this._setKeyboardActiveAttribute(!0),this._focusedIndex<0&&(this._focusedIndex=0),this._updateSelectionState())}_moveFocus(t){let e=this._currentItems.length;if(e===0)return;let i=this._focusedIndex,n=0;do i=(i+t+e)%e,n++;while(this._currentItems[i]?.disabled&&n<e);i!==this._focusedIndex&&(this._focusedIndex=i,this._updateSelectionState())}_setKeyboardActiveAttribute(t){if(!this.shadowRoot)return;let e=this.shadowRoot.querySelector(".ray-menu-container");e&&e.setAttribute("data-keyboard-active",String(t))}_updateSelectionState(){if(!this.shadowRoot)return;let t=this._variant==="bubble"&&this._navStack.length>0,e=t?String(this._navStack.length):null,i=this.shadowRoot.querySelectorAll(".ray-menu-arc, .ray-menu-bubble"),n=0;i.forEach(c=>{let d=c.getAttribute("data-level"),b=c.getAttribute("data-dimmed")==="true";if(t&&d!==e||b)return;let l=n++,p=l===this._hoveredIndex,u=l===this._focusedIndex&&this._keyboardActive,m=this._currentItems[l];c.setAttribute("data-hovered",String(p)),c.setAttribute("data-focused",String(u)),c.setAttribute("data-disabled",String(!!m?.disabled))});let r=this.shadowRoot.querySelectorAll(".ray-menu-label"),a="",s=0;r.forEach(c=>{let d=c.getAttribute("data-level"),b=c.getAttribute("data-dimmed")==="true";if(t&&d!==null&&d!==e||b)return;let l=s++,p=l===this._hoveredIndex,u=l===this._focusedIndex&&this._keyboardActive,m=p||u;c.setAttribute("data-hovered",String(p)),c.setAttribute("data-focused",String(u)),c.setAttribute("aria-current",String(m)),m&&(a=c.id)});let o=this.shadowRoot.querySelector(".ray-menu-container");o&&(a?o.setAttribute("aria-activedescendant",a):o.removeAttribute("aria-activedescendant"))}_render(){if(!this.shadowRoot||(this._clearContainer(),!this._isOpen||this._currentItems.length===0))return;let t=this._variant==="bubble"&&this._navStack.length>0,e=t?this._config.radius:this._getCurrentRadius(),i=t?this._config.innerRadius:this._getCurrentInnerRadius(),n=P(this._currentItems.length,this._config.startAngle,this._config.sweepAngle),r=document.createElement("div");r.className="ray-menu-container",r.setAttribute("role","menu"),r.setAttribute("aria-label","Menu"),r.style.left=`${this._position.x}px`,r.style.top=`${this._position.y}px`,r.style.setProperty("--ray-flip-transform",this._flipState.transform),this._hasRenderedOnce&&(r.style.animation="none",r.style.opacity="1"),this._hasRenderedOnce=!0,this._isDropTarget&&r.setAttribute("data-drop-target","true"),this._keyboardActive&&r.setAttribute("data-keyboard-active","true");let a=nt(e,this._isDropTarget),s=e+20;if(t&&(a.style.overflow="visible"),this._variant!=="bubble"&&(a.appendChild(rt(e,this._config.startAngle,this._config.sweepAngle)),a.appendChild(at(e,i,this._centerTransparent,this._config.startAngle,this._config.sweepAngle))),this._variant==="bubble")if(this._navStack.length>0){ht(a,r,this._navStack,this._config,s);let o=this._navStack[this._navStack.length-1];if(o.parentCenter&&o.submenuAngles){let c=o.submenuRadius||60,d=Math.min(c*.38,30),b=E(o.parentCenter,{angle:o.entryAngle,distance:c*.5});a.appendChild(G(o.parentCenter.x,o.parentCenter.y,b.x,b.y)),this._currentItems.forEach((l,p)=>{let u=o.submenuAngles[p],m=E(o.parentCenter,{angle:u,distance:c}),h=document.createElementNS("http://www.w3.org/2000/svg","circle");h.setAttribute("class","ray-menu-bubble"),h.setAttribute("cx",String(m.x)),h.setAttribute("cy",String(m.y)),h.setAttribute("r",String(d));let f=p===this._hoveredIndex,x=p===this._focusedIndex&&this._keyboardActive;h.setAttribute("data-hovered",String(f||x)),h.setAttribute("data-disabled",String(l.disabled||!1)),h.setAttribute("data-index",String(p)),h.setAttribute("data-submenu","true"),h.setAttribute("data-level",String(this._navStack.length)),a.appendChild(h);let M=m.x-s,T=m.y-s,y=document.createElement("div");if(y.className="ray-menu-label ray-menu-bubble-label",y.id=`ray-menu-item-${p}`,y.style.left=`${M}px`,y.style.top=`${T}px`,y.setAttribute("role","menuitem"),l.disabled&&y.setAttribute("aria-disabled","true"),y.setAttribute("data-hovered",String(f)),y.setAttribute("data-focused",String(x)),y.setAttribute("data-disabled",String(l.disabled||!1)),y.setAttribute("data-index",String(p)),l.icon){let g=document.createElement("span");g.className="ray-menu-bubble-icon",g.textContent=l.icon,y.appendChild(g)}let I=document.createElement("span");I.className="ray-menu-bubble-text",I.textContent=l.label,y.appendChild(I);let R=l.children&&l.children.length>0,L=typeof l.loadChildren=="function";if(R||L){let g=document.createElement("span");g.className="ray-menu-submenu-indicator",g.setAttribute("aria-hidden","true"),g.textContent="\u25B8",y.appendChild(g)}r.appendChild(y)})}}else{let o=e*.72,c=this._currentItems.length,d=Math.min(o*Math.sin(Math.PI/Math.max(c,1))*.85,(e-i)/2),b=Math.min(d,48);this._currentItems.forEach((l,p)=>{let u=n[p],m=p===this._hoveredIndex,h=p===this._focusedIndex&&this._keyboardActive,f=F(s,s,u,o,b,m||h,l.disabled||!1,p);a.appendChild(f);let x=q({item:l,angle:u,innerRadius:i,outerRadius:e,isHovered:m,isFocused:h,isDropTarget:this._isDropTarget,index:p,showKeyHint:!0});r.appendChild(x)})}else ut(a,this._navStack,this._config,this._submenuRadiusStep,e),this._currentItems.forEach((o,c)=>{let d=n[c],b=c===this._hoveredIndex,l=c===this._focusedIndex&&this._keyboardActive,p=this._config.sweepAngle/this._currentItems.length,u=.05,m=d-p/2+u/2,h=d+p/2-u/2,f=st(e+20,e+20,i,e,m,h,b||l,o.disabled||!1,c);a.appendChild(f);let x=ot({item:o,angle:d,innerRadius:i,outerRadius:e,isHovered:b,isFocused:l,isDropTarget:this._isDropTarget,index:c,showKeyHint:!0});r.appendChild(x)});if(r.appendChild(a),this._createBackIndicator(r),this.shadowRoot.appendChild(r),this._frosted){let o=e*2+40,c=et(a,{left:this._position.x-o/2,top:this._position.y-o/2,width:o,height:o},this._frosted);this.shadowRoot.insertBefore(c,r)}}_removeDriftTrace(){this._driftTraceSvg&&(this._driftTraceSvg.remove(),this._driftTraceSvg=null)}_updateDriftTrace(){!this.shadowRoot||!this._pointerPosition||(this._driftTraceSvg||(this._driftTraceSvg=mt(),this.shadowRoot.appendChild(this._driftTraceSvg)),bt(this._driftTraceSvg,{menuPosition:this._position,pointerPosition:this._pointerPosition,positionHistory:this._positionHistory,timestampHistory:this._timestampHistory,velocity:this._velocity,currentRadius:this._getCurrentRadius(),hoveredIndex:this._hoveredIndex,itemCount:this._currentItems.length,startAngle:this._config.startAngle,sweepAngle:this._config.sweepAngle,showTrailPath:this._showTrailPath,showAnchorLine:this._showAnchorLine}))}};typeof customElements<"u"&&!customElements.get("ray-menu")&&customElements.define("ray-menu",gt);
