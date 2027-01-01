var e=globalThis.Event||class{},t=class extends e{oldState;newState;constructor(e,t={}){let n=Object.assign({},t);delete n.oldState,delete n.newState,super(e,n),this.oldState=String(t.oldState||``),this.newState=String(t.newState||``)}},n=new WeakMap;function r(e,r,i){n.set(e,setTimeout(()=>{n.has(e)&&e.dispatchEvent(new t(`toggle`,{cancelable:!1,oldState:r,newState:i}))},0))}var i=globalThis.ShadowRoot||function(){},a=globalThis.HTMLDialogElement||function(){},o=new WeakMap,s=new WeakMap,c=new WeakMap,l=new WeakMap;function u(e){return l.get(e)||`hidden`}var d=new WeakMap;function f(e){return[...e].pop()}function p(e,t){return!(e.popover!==`auto`&&e.popover!==`manual`&&e.popover!==`hint`||!e.isConnected||t&&u(e)!==`showing`||!t&&u(e)!==`hidden`||e instanceof a&&e.hasAttribute(`open`)||document.fullscreenElement===e)}function m(e){if(!e)return 0;let t=s.get(document)||new Set,n=c.get(document)||new Set;return n.has(e)?[...n].indexOf(e)+t.size+1:t.has(e)?[...t].indexOf(e)+1:0}function h(e){let t,n=c.get(e)||new Set,r=s.get(e)||new Set,i=n.size>0?n:r.size>0?r:null;return i?(t=f(i)).isConnected?t:(i.delete(t),h(e)):null}function g(e){for(let t of e||[])if(!t.isConnected)e.delete(t);else return t;return null}function _(e){return typeof e.getRootNode==`function`?e.getRootNode():e.parentNode?_(e.parentNode):e}function v(e){for(;e;){if(e instanceof HTMLElement&&e.popover===`auto`&&l.get(e)===`showing`)return e;if((e=e instanceof Element&&e.assignedSlot||e.parentElement||_(e))instanceof i&&(e=e.host),e instanceof Document)return}}function y(e,t){let n=new Map,r=0;for(let e of t||[])n.set(e,r),r+=1;n.set(e,r),r+=1;let i=null;return function(t){if(!t)return;let r=!1,a=null;for(;!r;){if((a=v(t)||null)===null||!n.has(a))return;(e.popover===`hint`||a.popover===`auto`)&&(r=!0),r||(t=a.parentElement)}let o=n.get(a)??null;(i===null||n.get(i)<o)&&(i=a)}(e.parentElement||_(e)),i}function b(e){return e.hidden||e instanceof i||(e instanceof HTMLButtonElement||e instanceof HTMLInputElement||e instanceof HTMLSelectElement||e instanceof HTMLTextAreaElement||e instanceof HTMLOptGroupElement||e instanceof HTMLOptionElement||e instanceof HTMLFieldSetElement)&&e.disabled||e instanceof HTMLInputElement&&e.type===`hidden`||e instanceof HTMLAnchorElement&&e.href===``?!1:typeof e.tabIndex==`number`&&e.tabIndex!==-1}var x=new WeakMap;function S(e){if(!p(e,!1))return;let n=e.ownerDocument;if(!e.dispatchEvent(new t(`beforetoggle`,{cancelable:!0,oldState:`closed`,newState:`open`}))||!p(e,!1))return;let i=!1,a=e.popover,u=null,f=y(e,s.get(n)||new Set),m=y(e,c.get(n)||new Set);if(a===`auto`&&(T(c.get(n)||new Set,i,!0),D(f||n,i,!0),u=`auto`),a===`hint`&&(m?(D(m,i,!0),u=`hint`):(T(c.get(n)||new Set,i,!0),f?(D(f,i,!0),u=`auto`):u=`hint`)),a===`auto`||a===`hint`){if(a!==e.popover||!p(e,!1))return;h(n)||(i=!0),u===`auto`?(s.has(n)||s.set(n,new Set),s.get(n).add(e)):u===`hint`&&(c.has(n)||c.set(n,new Set),c.get(n).add(e))}x.delete(e);let g=n.activeElement;e.classList.add(`:popover-open`),l.set(e,`showing`),o.has(n)||o.set(n,new Set),o.get(n).add(e),j(d.get(e),!0),function(e){var t;(t=function(e){if(e.shadowRoot&&e.shadowRoot.delegatesFocus!==!0)return null;let t=e;t.shadowRoot&&(t=t.shadowRoot);let n=t.querySelector(`[autofocus]`);if(n)return n;{let e=t.querySelectorAll(`slot`);for(let t of e){let e=t.assignedElements({flatten:!0});for(let t of e)if(t.hasAttribute(`autofocus`))return t;else if(n=t.querySelector(`[autofocus]`))return n}}let r=e.ownerDocument.createTreeWalker(t,NodeFilter.SHOW_ELEMENT),i=r.currentNode;for(;i;){if(b(i))return i;i=r.nextNode()}}(e))==null||t.focus()}(e),i&&g&&e.popover===`auto`&&x.set(e,g),r(e,`closed`,`open`)}function C(e,n=!1,i=!1){var a,u;if(!p(e,!0))return;let m=e.ownerDocument;if([`auto`,`hint`].includes(e.popover)&&(D(e,n,i),!p(e,!0)))return;let h=s.get(m)||new Set,g=h.has(e)&&f(h)===e;if(j(d.get(e),!1),d.delete(e),i&&(e.dispatchEvent(new t(`beforetoggle`,{oldState:`open`,newState:`closed`})),g&&f(h)!==e&&D(e,n,i),!p(e,!0)))return;(a=o.get(m))==null||a.delete(e),h.delete(e),(u=c.get(m))==null||u.delete(e),e.classList.remove(`:popover-open`),l.set(e,`hidden`),i&&r(e,`open`,`closed`);let _=x.get(e);_&&(x.delete(e),n&&_.focus())}function w(e,t=!1,n=!1){let r=h(e);for(;r;)C(r,t,n),r=h(e)}function T(e,t=!1,n=!1){let r=g(e);for(;r;)C(r,t,n),r=g(e)}function E(e,t,n,r){let i=!1,a=!1;for(;i||!a;){a=!0;let o=null,s=!1;for(let n of t)if(n===e)s=!0;else if(s){o=n;break}if(!o)return;for(;u(o)===`showing`&&t.size;)C(f(t),n,r);t.has(e)&&f(t)!==e&&(i=!0),i&&(r=!1)}}function D(e,t,n){let r=e.ownerDocument||e;if(e instanceof Document)return w(r,t,n);c.get(r)?.has(e)?E(e,c.get(r),t,n):(T(c.get(r)||new Set,t,n),s.get(r)?.has(e)&&E(e,s.get(r),t,n))}var O=new WeakMap;function k(e){if(!e.isTrusted)return;let t=e.composedPath()[0];if(!t)return;let n=t.ownerDocument||t;if(!h(n))return;let r=function(e){let t=v(e),n=function(e){for(;e;){let t=e.popoverTargetElement;if(t instanceof HTMLElement)return t;if((e=e.parentElement||_(e))instanceof i&&(e=e.host),e instanceof Document)return}}(e);return m(t)>m(n)?t:n}(t);if(r&&e.type===`pointerdown`)O.set(n,r);else if(e.type===`pointerup`){let e=O.get(n)===r;O.delete(n),e&&D(r||n,!1,!0)}}var A=new WeakMap;function j(e,t=!1){if(!e)return;A.has(e)||A.set(e,e.getAttribute(`aria-expanded`));let n=e.popoverTargetElement;if(n instanceof HTMLElement&&n.popover===`auto`)e.setAttribute(`aria-expanded`,String(t));else{let t=A.get(e);t?e.setAttribute(`aria-expanded`,t):e.removeAttribute(`aria-expanded`)}}var M=globalThis.ShadowRoot||function(){};function N(e,t,n){let r=e[t];Object.defineProperty(e,t,{value(e){return r.call(this,n(e))}})}var P=/(^|[^\\]):popover-open\b/g,F=null;function I(e,t){let n=function(e){let t=typeof globalThis.CSSLayerBlockRule==`function`,n=(e??window.POPOVER_POLYFILL_OPTIONS?.layerName??`popover-polyfill`).split(`.`).map(e=>CSS.escape(e)).join(`.`);return`
${t?`@layer ${n} {`:``}
  :where([popover]) {
    position: fixed;
    z-index: 2147483647;
    inset: 0;
    padding: 0.25em;
    width: fit-content;
    height: fit-content;
    border-width: initial;
    border-color: initial;
    border-image: initial;
    border-style: solid;
    background-color: canvas;
    color: canvastext;
    overflow: auto;
    margin: auto;
  }

  :where([popover]:not(.\\:popover-open)) {
    display: none;
  }

  :where(dialog[popover].\\:popover-open) {
    display: block;
  }

  :where(dialog[popover][open]) {
    display: revert;
  }

  :where([anchor].\\:popover-open) {
    inset: auto;
  }

  :where([anchor]:popover-open) {
    inset: auto;
  }

  @supports not (background-color: canvas) {
    :where([popover]) {
      background-color: white;
      color: black;
    }
  }

  @supports (width: -moz-fit-content) {
    :where([popover]) {
      width: -moz-fit-content;
      height: -moz-fit-content;
    }
  }

  @supports not (inset: 0) {
    :where([popover]) {
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
    }
  }
${t?`}`:``}
`}(t);if(F===null)try{(F=new CSSStyleSheet).replaceSync(n)}catch{F=!1}if(F===!1||!e.adoptedStyleSheets){let t=document.createElement(`style`);t.textContent=n,e instanceof Document?e.head.prepend(t):e.prepend(t)}else e.adoptedStyleSheets=[F,...e.adoptedStyleSheets]}typeof HTMLElement<`u`&&typeof HTMLElement.prototype==`object`&&`popover`in HTMLElement.prototype&&`showPopover`in HTMLElement.prototype||function(e){if(typeof window>`u`)return;function n(e){return e?.includes(`:popover-open`)&&(e=e.replace(P,`$1.\\:popover-open`)),e}window.ToggleEvent=window.ToggleEvent||t,N(Document.prototype,`querySelector`,n),N(Document.prototype,`querySelectorAll`,n),N(Element.prototype,`querySelector`,n),N(Element.prototype,`querySelectorAll`,n),N(Element.prototype,`matches`,n),N(Element.prototype,`closest`,n),N(DocumentFragment.prototype,`querySelectorAll`,n),Object.defineProperties(HTMLElement.prototype,{popover:{enumerable:!0,configurable:!0,get(){if(!this.hasAttribute(`popover`))return null;let e=(this.getAttribute(`popover`)||``).toLowerCase();return e===``||e==`auto`?`auto`:e==`hint`?`hint`:`manual`},set(e){e===null?this.removeAttribute(`popover`):this.setAttribute(`popover`,e)}},showPopover:{enumerable:!0,configurable:!0,writable:!0,value(e={}){S(this)}},hidePopover:{enumerable:!0,configurable:!0,writable:!0,value(){C(this,!0,!0)}},togglePopover:{enumerable:!0,configurable:!0,writable:!0,value(e={}){return typeof e==`boolean`&&(e={force:e}),l.get(this)===`showing`&&e.force===void 0||e.force===!1?C(this,!0,!0):(e.force===void 0||e.force===!0)&&S(this),l.get(this)===`showing`}}});let r=Element.prototype.attachShadow;r&&Object.defineProperties(Element.prototype,{attachShadow:{enumerable:!0,configurable:!0,writable:!0,value(e){let t=r.call(this,e);return I(t,void 0),t}}});let i=HTMLElement.prototype.attachInternals;i&&Object.defineProperties(HTMLElement.prototype,{attachInternals:{enumerable:!0,configurable:!0,writable:!0,value(){let e=i.call(this);return e.shadowRoot&&I(e.shadowRoot,void 0),e}}});let a=new WeakMap;function o(e){Object.defineProperties(e.prototype,{popoverTargetElement:{enumerable:!0,configurable:!0,set(e){if(e===null)this.removeAttribute(`popovertarget`),a.delete(this);else if(e instanceof Element)this.setAttribute(`popovertarget`,``),a.set(this,e);else throw TypeError(`popoverTargetElement must be an element or null`)},get(){if(this.localName!==`button`&&this.localName!==`input`||this.localName===`input`&&this.type!==`reset`&&this.type!==`image`&&this.type!==`button`||this.disabled||this.form&&this.type===`submit`)return null;let e=a.get(this);if(e&&e.isConnected)return e;if(e&&!e.isConnected)return a.delete(this),null;let t=_(this),n=this.getAttribute(`popovertarget`);return(t instanceof Document||t instanceof M)&&n&&t.getElementById(n)||null}},popoverTargetAction:{enumerable:!0,configurable:!0,get(){let e=(this.getAttribute(`popovertargetaction`)||``).toLowerCase();return e===`show`||e===`hide`?e:`toggle`},set(e){this.setAttribute(`popovertargetaction`,e)}}})}o(HTMLButtonElement),o(HTMLInputElement);let s=e=>{if(e.defaultPrevented)return;let t=e.composedPath(),n=t[0];if(!(n instanceof Element)||n?.shadowRoot)return;let r=_(n);if(!(r instanceof M||r instanceof Document))return;let i=t.find(e=>e.matches?.call(e,`[popovertargetaction],[popovertarget]`));i&&(function(e){let t=e.popoverTargetElement;if(!(t instanceof HTMLElement))return;let n=u(t);e.popoverTargetAction===`show`&&n===`showing`||e.popoverTargetAction===`hide`&&n===`hidden`||(n===`showing`?C(t,!0,!0):p(t,!1)&&(d.set(t,e),S(t)))}(i),e.preventDefault())},c=e=>{let t=e.key,n=e.target;!e.defaultPrevented&&n&&(t===`Escape`||t===`Esc`)&&D(n.ownerDocument||n,!0,!0)};(e=>{e.addEventListener(`click`,s),e.addEventListener(`keydown`,c),e.addEventListener(`pointerdown`,k),e.addEventListener(`pointerup`,k)})(document),I(document,void 0)}();
//# sourceMappingURL=popover-CQVUnaHe.js.map