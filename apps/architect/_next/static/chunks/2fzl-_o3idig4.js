(globalThis.TURBOPACK||(globalThis.TURBOPACK=[])).push(["object"==typeof document?document.currentScript:void 0,38721,a=>{"use strict";let b,c,d,e,f="bippy-0.5.43",g=Object.defineProperty,h=Object.prototype.hasOwnProperty,i=()=>{},j=a=>{try{Function.prototype.toString.call(a).indexOf("^_^")>-1&&setTimeout(()=>{throw Error("React is running in production mode, but dead code elimination has not been applied. Read how to correctly configure React for production: https://reactjs.org/link/perf-use-production-build")})}catch{}},k=(a=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__)=>!!(a&&"getFiberRoots"in a),l=!1,m,n=(a=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__)=>!!l||(a&&"function"==typeof a.inject&&(m=a.inject.toString()),!!m?.includes("(injected)")),o=new Set,p=new Set,q=a=>{a&&o.add(a);try{let b=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__;if(!b)return;if(!b._instrumentationSource){b.checkDCE=j,b.supportsFiber=!0,b.supportsFlight=!0,b.hasUnsupportedRendererAttached=!1,b._instrumentationSource=f,b._instrumentationIsActive=!1;let a=k(b);if(a||(b.on=i),b.renderers.size){b._instrumentationIsActive=!0,o.forEach(a=>a());return}let c=b.inject,d=n(b);d&&!a&&(l=!0,b.inject({scheduleRefresh(){}})&&(b._instrumentationIsActive=!0)),b.inject=a=>{let e=c(a);return p.add(a),d&&b.renderers.set(e,a),b._instrumentationIsActive=!0,o.forEach(a=>a()),e}}(b.renderers.size||b._instrumentationIsActive||n())&&a?.()}catch{}},r=a=>h.call(globalThis,"__REACT_DEVTOOLS_GLOBAL_HOOK__")?(q(a),globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__):(a=>{let b=new Map,c=0,d={_instrumentationIsActive:!1,_instrumentationSource:f,checkDCE:j,hasUnsupportedRendererAttached:!1,inject(a){let e=++c;return b.set(e,a),p.add(a),d._instrumentationIsActive||(d._instrumentationIsActive=!0,o.forEach(a=>a())),e},on:i,onCommitFiberRoot:i,onCommitFiberUnmount:i,onPostCommitFiberRoot:i,renderers:b,supportsFiber:!0,supportsFlight:!0};try{g(globalThis,"__REACT_DEVTOOLS_GLOBAL_HOOK__",{configurable:!0,enumerable:!0,get:()=>d,set(b){if(b&&"object"==typeof b){let c=d.renderers;d=b,c.size>0&&(c.forEach((a,c)=>{p.add(a),b.renderers.set(c,a)}),q(a))}}});let b=window.hasOwnProperty,c=!1;g(window,"hasOwnProperty",{configurable:!0,value:function(...a){try{if(!c&&"__REACT_DEVTOOLS_GLOBAL_HOOK__"===a[0])return globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__=void 0,c=!0,-0}catch{}return b.apply(this,a)},writable:!0})}catch{q(a)}return d})(a);try{"u">typeof window&&(window.document?.createElement||window.navigator?.product==="ReactNative")&&r()}catch{}let s=a=>{switch(a.tag){case 5:case 26:case 27:return!0;default:return"string"==typeof a.type}},t=a=>{switch(a.tag){case 1:case 11:case 0:case 14:case 15:return!0;default:return!1}},u=a=>{let b=a.memoizedProps,c=a.alternate?.memoizedProps||{},d=a.flags??a.effectTag??0;switch(a.tag){case 1:case 9:case 11:case 0:case 14:case 15:return(1&d)==1;default:return!a.alternate||c!==b||a.alternate.memoizedState!==a.memoizedState||a.alternate.ref!==a.ref}},v=a=>!!(13374&a.flags||13374&a.subtreeFlags),w=a=>{switch(a.tag){case 18:case 7:case 6:case 23:case 22:return!0;case 3:return!1;default:{let b="object"==typeof a.type&&null!==a.type?a.type.$$typeof:a.type;switch("symbol"==typeof b?b.toString():b){case 60111:case"Symbol(react.concurrent_mode)":case"Symbol(react.async_mode)":return!0;default:return!1}}}};function x(a,b,c=!1){if(!a)return null;let d=b(a);if(d instanceof Promise)return(async()=>{if(await d===!0)return a;let e=c?a.return:a.child;for(;e;){let a=await z(e,b,c);if(a)return a;e=c?null:e.sibling}return null})();if(!0===d)return a;let e=c?a.return:a.child;for(;e;){let a=y(e,b,c);if(a)return a;e=c?null:e.sibling}return null}let y=(a,b,c=!1)=>{if(!a)return null;if(!0===b(a))return a;let d=c?a.return:a.child;for(;d;){let a=y(d,b,c);if(a)return a;d=c?null:d.sibling}return null},z=async(a,b,c=!1)=>{if(!a)return null;if(await b(a)===!0)return a;let d=c?a.return:a.child;for(;d;){let a=await z(d,b,c);if(a)return a;d=c?null:d.sibling}return null},A=a=>{let b=a?.actualDuration??0,c=b,d=a?.child??null;for(;b>0&&null!=d;)c-=d.actualDuration??0,d=d.sibling;return{selfTime:c,totalTime:b}},B=a=>!!a.updateQueue?.memoCache,C=a=>"function"==typeof a?a:"object"==typeof a&&a?C(a.type||a.render):null,D=a=>{if("string"==typeof a)return a;if("function"!=typeof a&&!("object"==typeof a&&a))return null;let b=a.displayName||a.name||null;if(b)return b;let c=C(a);return c&&(c.displayName||c.name)||null},E=a=>{try{if("string"==typeof a.version&&a.bundleType>0)return"development"}catch{}return"production"},F=0,G=new WeakMap,H=a=>{let b=G.get(a);return!b&&a.alternate&&(b=G.get(a.alternate)),b||((a,b=F++)=>{G.set(a,b)})(a,b=F++),b},I=(a,b,c)=>{let d=b;for(;null!=d;){if(G.has(d)||H(d),!w(d)&&u(d)&&a(d,"mount"),13===d.tag)if(null!==d.memoizedState){let b=d.child,c=b?b.sibling:null;if(c){let b=c.child;null!==b&&I(a,b,!1)}}else{let b=null;null!==d.child&&(b=d.child.child),null!==b&&I(a,b,!1)}else null!=d.child&&I(a,d.child,!0);d=c?d.sibling:null}},J=(a,b,c,d)=>{if(G.has(b)||H(b),!c)return;G.has(c)||H(c);let e=13===b.tag,f=!w(b);f&&u(b)&&a(b,"update");let g=e&&null!==c.memoizedState,h=e&&null!==b.memoizedState;if(g&&h){let d=b.child?.sibling??null,e=c.child?.sibling??null;null!==d&&null!==e&&J(a,d,e,b)}else if(g&&!h){let c=b.child;null!==c&&I(a,c,!0)}else if(!g&&h){L(a,c);let d=b.child?.sibling??null;null!==d&&I(a,d,!0)}else if(b.child!==c.child){let c=b.child;for(;c;){if(c.alternate){let e=c.alternate;J(a,c,e,f?b:d)}else I(a,c,!1);c=c.sibling}}},K=(a,b)=>{3!==b.tag&&w(b)||a(b,"unmount")},L=(a,b)=>{let c=13===b.tag&&null!==b.memoizedState,d=b.child;for(c&&(d=(b.child?.sibling??null)?.child??null);null!==d;)null!==d.return&&(K(a,d),L(a,d)),d=d.sibling},M=0,N=new WeakMap;Error();var O,P,Q,R,S,T,U,V,W,X,Y,Z,$,_,aa,ab,ac,ad,ae,af,ag,ah,ai,aj,ak,al={},am=[],an=/acit|ex(?:s|g|n|p|$)|rph|grid|ows|mnc|ntw|ine[ch]|zoo|^ord|itera/i,ao=Array.isArray;function ap(a,b){for(var c in b)a[c]=b[c];return a}function aq(a){a&&a.parentNode&&a.parentNode.removeChild(a)}function ar(a,b,c){var d,e,f,g={};for(f in b)"key"==f?d=b[f]:"ref"==f?e=b[f]:g[f]=b[f];if(arguments.length>2&&(g.children=arguments.length>3?Y.call(arguments,2):c),"function"==typeof a&&null!=a.defaultProps)for(f in a.defaultProps)void 0===g[f]&&(g[f]=a.defaultProps[f]);return as(a,g,d,e,null)}function as(a,b,c,d,e){var f={type:a,props:b,key:c,ref:d,__k:null,__:null,__b:0,__e:null,__c:null,constructor:void 0,__v:null==e?++$:e,__i:-1,__u:0};return null==e&&null!=Z.vnode&&Z.vnode(f),f}function at(a){return a.children}function au(a,b){this.props=a,this.context=b}function av(a,b){if(null==b)return a.__?av(a.__,a.__i+1):null;for(var c;b<a.__k.length;b++)if(null!=(c=a.__k[b])&&null!=c.__e)return c.__e;return"function"==typeof a.type?av(a):null}function aw(a){(!a.__d&&(a.__d=!0)&&_.push(a)&&!ax.__r++||aa!=Z.debounceRendering)&&((aa=Z.debounceRendering)||ab)(ax)}function ax(){try{for(var a,b=1;_.length;)_.length>b&&_.sort(ac),a=_.shift(),b=_.length,function(a){if(a.__P&&a.__d){var b=a.__v,c=b.__e,d=[],e=[],f=ap({},b);f.__v=b.__v+1,Z.vnode&&Z.vnode(f),aD(a.__P,f,b,a.__n,a.__P.namespaceURI,32&b.__u?[c]:null,d,null==c?av(b):c,!!(32&b.__u),e),f.__v=b.__v,f.__.__k[f.__i]=f,aE(d,f,e),b.__e=b.__=null,f.__e!=c&&function a(b){if(null!=(b=b.__)&&null!=b.__c)return b.__e=b.__c.base=null,b.__k.some(function(a){if(null!=a&&null!=a.__e)return b.__e=b.__c.base=a.__e}),a(b)}(f)}}(a)}finally{_.length=ax.__r=0}}function ay(a,b,c,d,e,f,g,h,i,j,k){var l,m,n,o,p,q,r=d&&d.__k||am,s=b.length;for(i=function(a,b,c,d,e){var f,g,h,i,j,k=c.length,l=k,m=0;for(a.__k=Array(e),f=0;f<e;f++)null!=(g=b[f])&&"boolean"!=typeof g&&"function"!=typeof g?("string"==typeof g||"number"==typeof g||"bigint"==typeof g||g.constructor==String?g=a.__k[f]=as(null,g,null,null,null):ao(g)?g=a.__k[f]=as(at,{children:g},null,null,null):void 0===g.constructor&&g.__b>0?g=a.__k[f]=as(g.type,g.props,g.key,g.ref?g.ref:null,g.__v):a.__k[f]=g,i=f+m,g.__=a,g.__b=a.__b+1,h=null,-1!=(j=g.__i=function(a,b,c,d){var e,f,g,h=a.key,i=a.type,j=b[c],k=null!=j&&0==(2&j.__u);if(null===j&&null==h||k&&h==j.key&&i==j.type)return c;if(d>+!!k){for(e=c-1,f=c+1;e>=0||f<b.length;)if(null!=(j=b[g=e>=0?e--:f++])&&0==(2&j.__u)&&h==j.key&&i==j.type)return g}return -1}(g,c,i,l))&&(l--,(h=c[j])&&(h.__u|=2)),null==h||null==h.__v?(-1==j&&(e>k?m--:e<k&&m++),"function"!=typeof g.type&&(g.__u|=4)):j!=i&&(j==i-1?m--:j==i+1?m++:(j>i?m--:m++,g.__u|=4))):a.__k[f]=null;if(l)for(f=0;f<k;f++)null!=(h=c[f])&&0==(2&h.__u)&&(h.__e==d&&(d=av(h)),function a(b,c,d){var e,f;if(Z.unmount&&Z.unmount(b),(e=b.ref)&&(e.current&&e.current!=b.__e||aF(e,null,c)),null!=(e=b.__c)){if(e.componentWillUnmount)try{e.componentWillUnmount()}catch(a){Z.__e(a,c)}e.base=e.__P=e.__n=null}if(e=b.__k)for(f=0;f<e.length;f++)e[f]&&a(e[f],c,d||"function"!=typeof b.type);d||aq(b.__e),b.__c=b.__=b.__e=void 0}(h,h));return d}(c,b,r,i,s),l=0;l<s;l++)null!=(n=c.__k[l])&&(m=-1!=n.__i&&r[n.__i]||al,n.__i=l,q=aD(a,n,m,e,f,g,h,i,j,k),o=n.__e,n.ref&&m.ref!=n.ref&&(m.ref&&aF(m.ref,null,n),k.push(n.ref,n.__c||o,n)),null==p&&null!=o&&(p=o),4&n.__u?(i=function a(b,c,d){var e,f;if("function"==typeof b.type){for(e=b.__k,f=0;e&&f<e.length;f++)e[f]&&(e[f].__=b,c=a(e[f],c,d));return c}b.__e!=c&&(c&&b.type&&!c.parentNode&&(c=av(b)),c=d.insertBefore(b.__e,c||null));do c=c&&c.nextSibling;while(null!=c&&8==c.nodeType)return c}(n,i,a),m.__e&&(m.__e=null)):"function"==typeof n.type&&void 0!==q?i=q:o&&(i=o.nextSibling),n.__u&=-7);return c.__e=p,i}function az(a,b){return b=b||[],null==a||"boolean"==typeof a||(ao(a)?a.some(function(a){az(a,b)}):b.push(a)),b}function aA(a,b,c){"-"==b[0]?a.setProperty(b,null==c?"":c):a[b]=null==c?"":"number"!=typeof c||an.test(b)?c:c+"px"}function aB(a,b,c,d,e){var f,g;a:if("style"==b)if("string"==typeof c)a.style.cssText=c;else{if("string"==typeof d&&(a.style.cssText=d=""),d)for(b in d)c&&b in c||aA(a.style,b,"");if(c)for(b in c)d&&c[b]==d[b]||aA(a.style,b,c[b])}else if("o"==b[0]&&"n"==b[1])f=b!=(b=b.replace(ag,"$1")),b=(g=b.toLowerCase())in a||"onFocusOut"==b||"onFocusIn"==b?g.slice(2):b.slice(2),a.l||(a.l={}),a.l[b+f]=c,c?d?c[af]=d[af]:(c[af]=ah,a.addEventListener(b,f?aj:ai,f)):a.removeEventListener(b,f?aj:ai,f);else{if("http://www.w3.org/2000/svg"==e)b=b.replace(/xlink(H|:h)/,"h").replace(/sName$/,"s");else if("width"!=b&&"height"!=b&&"href"!=b&&"list"!=b&&"form"!=b&&"tabIndex"!=b&&"download"!=b&&"rowSpan"!=b&&"colSpan"!=b&&"role"!=b&&"popover"!=b&&b in a)try{a[b]=null==c?"":c;break a}catch(a){}"function"==typeof c||(null==c||!1===c&&"-"!=b[4]?a.removeAttribute(b):a.setAttribute(b,"popover"==b&&1==c?"":c))}}function aC(a){return function(b){if(this.l){var c=this.l[b.type+a];if(null==b[ae])b[ae]=ah++;else if(b[ae]<c[af])return;return c(Z.event?Z.event(b):b)}}}function aD(a,b,c,d,e,f,g,h,i,j){var k,l,m,n,o,p,q,r,s,t,u,v,w,x,y,z,A=b.type;if(void 0!==b.constructor)return null;128&c.__u&&(i=!!(32&c.__u),f=[h=b.__e=c.__e]),(k=Z.__b)&&k(b);a:if("function"==typeof A){l=g.length;try{if(s=b.props,t=A.prototype&&A.prototype.render,u=(k=A.contextType)&&d[k.__c],v=k?u?u.props.value:k.__:d,c.__c?r=(m=b.__c=c.__c).__=m.__E:(t?b.__c=m=new A(s,v):(b.__c=m=new au(s,v),m.constructor=A,m.render=aG),u&&u.sub(m),m.state||(m.state={}),m.__n=d,n=m.__d=!0,m.__h=[],m._sb=[]),t&&null==m.__s&&(m.__s=m.state),t&&null!=A.getDerivedStateFromProps&&(m.__s==m.state&&(m.__s=ap({},m.__s)),ap(m.__s,A.getDerivedStateFromProps(s,m.__s))),o=m.props,p=m.state,m.__v=b,n)t&&null==A.getDerivedStateFromProps&&null!=m.componentWillMount&&m.componentWillMount(),t&&null!=m.componentDidMount&&m.__h.push(m.componentDidMount);else{if(t&&null==A.getDerivedStateFromProps&&s!==o&&null!=m.componentWillReceiveProps&&m.componentWillReceiveProps(s,v),b.__v==c.__v||!m.__e&&null!=m.shouldComponentUpdate&&!1===m.shouldComponentUpdate(s,m.__s,v)){b.__v!=c.__v&&(m.props=s,m.state=m.__s,m.__d=!1),b.__e=c.__e,b.__k=c.__k,b.__k.some(function(a){a&&(a.__=b)}),am.push.apply(m.__h,m._sb),m._sb=[],m.__h.length&&g.push(m),h=av(c);break a}null!=m.componentWillUpdate&&m.componentWillUpdate(s,m.__s,v),t&&null!=m.componentDidUpdate&&m.__h.push(function(){m.componentDidUpdate(o,p,q)})}if(m.context=v,m.props=s,m.__P=a,m.__e=!1,w=Z.__r,x=0,t)m.state=m.__s,m.__d=!1,w&&w(b),k=m.render(m.props,m.state,m.context),am.push.apply(m.__h,m._sb),m._sb=[];else do m.__d=!1,w&&w(b),k=m.render(m.props,m.state,m.context),m.state=m.__s;while(m.__d&&++x<25)m.state=m.__s,null!=m.getChildContext&&(d=ap(ap({},d),m.getChildContext())),t&&!n&&null!=m.getSnapshotBeforeUpdate&&(q=m.getSnapshotBeforeUpdate(o,p)),y=null!=k&&k.type===at&&null==k.key?function a(b){return"object"!=typeof b||null==b||b.__b>0?b:ao(b)?b.map(a):void 0!==b.constructor?null:ap({},b)}(k.props.children):k,h=ay(a,ao(y)?y:[y],b,c,d,e,f,g,h,i,j),m.base=b.__e,b.__u&=-161,m.__h.length&&g.push(m),r&&(m.__E=m.__=null)}catch(a){if(g.length=l,b.__v=null,i||null!=f){if(a.then){for(b.__u|=i?160:128;h&&8==h.nodeType&&h.nextSibling;)h=h.nextSibling;null!=f&&(f[f.indexOf(h)]=null),b.__e=h}else if(null!=f)for(z=f.length;z--;)aq(f[z])}else b.__e=c.__e;null==b.__k&&(b.__k=c.__k||[]),a.then||function a(b){b&&(b.__c&&(b.__c.__e=!0),b.__k&&b.__k.some(a))}(b),Z.__e(a,b,c)}}else null==f&&b.__v==c.__v?(b.__k=c.__k,b.__e=c.__e):h=b.__e=function(a,b,c,d,e,f,g,h,i){var j,k,l,m,n,o,p,q=c.props||al,r=b.props,s=b.type;if("svg"==s?e="http://www.w3.org/2000/svg":"math"==s?e="http://www.w3.org/1998/Math/MathML":e||(e="http://www.w3.org/1999/xhtml"),null!=f){for(j=0;j<f.length;j++)if((n=f[j])&&"setAttribute"in n==!!s&&(s?n.localName==s:3==n.nodeType)){a=n,f[j]=null;break}}if(null==a){if(null==s)return document.createTextNode(r);a=document.createElementNS(e,s,r.is&&r),h&&(Z.__m&&Z.__m(b,f),h=!1),f=null}if(null==s)q===r||h&&a.data==r||(a.data=r);else{if(f="textarea"==s&&null!=r.defaultValue?null:f&&Y.call(a.childNodes),!h&&null!=f)for(q={},j=0;j<a.attributes.length;j++)q[(n=a.attributes[j]).name]=n.value;for(j in q)n=q[j],"dangerouslySetInnerHTML"==j?l=n:"children"==j||j in r||"value"==j&&"defaultValue"in r||"checked"==j&&"defaultChecked"in r||aB(a,j,null,n,e);for(j in r)n=r[j],"children"==j?m=n:"dangerouslySetInnerHTML"==j?k=n:"value"==j?o=n:"checked"==j?p=n:h&&"function"!=typeof n||q[j]===n||aB(a,j,n,q[j],e);if(k)h||l&&(k.__html==l.__html||k.__html==a.innerHTML)||(a.innerHTML=k.__html),b.__k=[];else if(l&&(a.innerHTML=""),ay("template"==b.type?a.content:a,ao(m)?m:[m],b,c,d,"foreignObject"==s?"http://www.w3.org/1999/xhtml":e,f,g,f?f[0]:c.__k&&av(c,0),h,i),null!=f)for(j=f.length;j--;)aq(f[j]);h&&"textarea"!=s||(j="value","progress"==s&&null==o?a.removeAttribute("value"):null==o||o===a[j]&&("progress"!=s||o)&&("option"!=s||o==q[j])||aB(a,j,o,q[j],e),j="checked",null!=p&&p!=a[j]&&aB(a,j,p,q[j],e))}return a}(c.__e,b,c,d,e,f,g,i,j);return(k=Z.diffed)&&k(b),128&b.__u?void 0:h}function aE(a,b,c){for(var d=0;d<c.length;d++)aF(c[d],c[++d],c[++d]);Z.__c&&Z.__c(b,a),a.some(function(b){try{a=b.__h,b.__h=[],a.some(function(a){a.call(b)})}catch(a){Z.__e(a,b.__v)}})}function aF(a,b,c){try{if("function"==typeof a){var d="function"==typeof a.__u;d&&a.__u(),d&&null==b||(a.__u=a(b))}else a.current=b}catch(a){Z.__e(a,c)}}function aG(a,b,c){return this.constructor(a,c)}function aH(a,b,c){var d,e,f,g;b==document&&(b=document.documentElement),Z.__&&Z.__(a,b),e=(d="function"==typeof c)?null:c&&c.__k||b.__k,f=[],g=[],aD(b,a=(!d&&c||b).__k=ar(at,null,[a]),e||al,al,b.namespaceURI,!d&&c?[c]:e?null:b.firstChild?Y.call(b.childNodes):null,f,!d&&c?c:e?e.__e:b.firstChild,d,g),aE(f,a,g),a.props.children=null}function aI(a){function b(a){var c,d;return this.getChildContext||(c=new Set,(d={})[b.__c]=this,this.getChildContext=function(){return d},this.componentWillUnmount=function(){c=null},this.shouldComponentUpdate=function(a){this.props.value!=a.value&&c.forEach(function(a){a.__e=!0,aw(a)})},this.sub=function(a){c.add(a);var b=a.componentWillUnmount;a.componentWillUnmount=function(){c&&c.delete(a),b&&b.call(a)}}),a.children}return b.__c="__cC"+ak++,b.__=a,b.Provider=b.__l=(b.Consumer=function(a,b){return a.children(b)}).contextType=b,b}Y=am.slice,Z={__e:function(a,b,c,d){for(var e,f,g;b=b.__;)if((e=b.__c)&&!e.__)try{if((f=e.constructor)&&null!=f.getDerivedStateFromError&&(e.setState(f.getDerivedStateFromError(a)),g=e.__d),null!=e.componentDidCatch&&(e.componentDidCatch(a,d||{}),g=e.__d),g)return e.__E=e}catch(b){a=b}throw a}},$=0,au.prototype.setState=function(a,b){var c;c=null!=this.__s&&this.__s!=this.state?this.__s:this.__s=ap({},this.state),"function"==typeof a&&(a=a(ap({},c),this.props)),a&&ap(c,a),null!=a&&this.__v&&(b&&this._sb.push(b),aw(this))},au.prototype.forceUpdate=function(a){this.__v&&(this.__e=!0,a&&this.__h.push(a),aw(this))},au.prototype.render=at,_=[],ab="function"==typeof Promise?Promise.prototype.then.bind(Promise.resolve()):setTimeout,ac=function(a,b){return a.__v.__b-b.__v.__b},ax.__r=0,ae="__d"+(ad=Math.random().toString(8)),af="__a"+ad,ag=/(PointerCapture)$|Capture$/i,ah=0,ai=aC(!1),aj=aC(!0),ak=0;var aJ,aK,aL,aM,aN=0,aO=[],aP=Z,aQ=aP.__b,aR=aP.__r,aS=aP.diffed,aT=aP.__c,aU=aP.unmount,aV=aP.__;function aW(a,b){aP.__h&&aP.__h(aK,a,aN||b),aN=0;var c=aK.__H||(aK.__H={__:[],__h:[]});return a>=c.__.length&&c.__.push({}),c.__[a]}function aX(a){return aN=1,function(a,b){var c=aW(aJ++,2);if(c.t=a,!c.__c&&(c.__=[a7(void 0,b),function(a){var b=c.__N?c.__N[0]:c.__[0],d=c.t(b,a);b!==d&&(c.__N=[d,c.__[1]],c.__c.setState({}))}],c.__c=aK,!aK.__f)){var d=function(a,b,d){if(!c.__c.__H)return!0;var f=!1,g=c.__c.props!==a;if(c.__c.__H.__.some(function(a){if(a.__N){f=!0;var b=a.__[0];a.__=a.__N,a.__N=void 0,b!==a.__[0]&&(g=!0)}}),e){var h=e.call(this,a,b,d);return f?h||g:h}return!f||g};aK.__f=!0;var e=aK.shouldComponentUpdate,f=aK.componentWillUpdate;aK.componentWillUpdate=function(a,b,c){if(this.__e){var g=e;e=void 0,d(a,b,c),e=g}f&&f.call(this,a,b,c)},aK.shouldComponentUpdate=d}return c.__N||c.__}(a7,a)}function aY(a,b){var c=aW(aJ++,3);!aP.__s&&a6(c.__H,b)&&(c.__=a,c.u=b,aK.__H.__h.push(c))}function aZ(a,b){var c=aW(aJ++,4);!aP.__s&&a6(c.__H,b)&&(c.__=a,c.u=b,aK.__h.push(c))}function a$(a){return aN=5,a_(function(){return{current:a}},[])}function a_(a,b){var c=aW(aJ++,7);return a6(c.__H,b)&&(c.__=a(),c.__H=b,c.__h=a),c.__}function a0(a,b){return aN=8,a_(function(){return a},b)}function a1(a){var b=aK.context[a.__c],c=aW(aJ++,9);return c.c=a,b?(null==c.__&&(c.__=!0,b.sub(aK)),b.props.value):a.__}function a2(){for(var a;a=aO.shift();){var b=a.__H;if(a.__P&&b)try{b.__h.some(a4),b.__h.some(a5),b.__h=[]}catch(c){b.__h=[],aP.__e(c,a.__v)}}}aP.__b=function(a){aK=null,aQ&&aQ(a)},aP.__=function(a,b){a&&b.__k&&b.__k.__m&&(a.__m=b.__k.__m),aV&&aV(a,b)},aP.__r=function(a){aR&&aR(a),aJ=0;var b=(aK=a.__c).__H;b&&(aL===aK?(b.__h=[],aK.__h=[],b.__.some(function(a){a.__N&&(a.__=a.__N),a.u=a.__N=void 0})):(b.__h.some(a4),b.__h.some(a5),b.__h=[],aJ=0)),aL=aK},aP.diffed=function(a){aS&&aS(a);var b=a.__c;b&&b.__H&&(b.__H.__h.length&&(1!==aO.push(b)&&aM===aP.requestAnimationFrame||((aM=aP.requestAnimationFrame)||function(a){var b,c=function(){clearTimeout(d),a3&&cancelAnimationFrame(b),setTimeout(a)},d=setTimeout(c,35);a3&&(b=requestAnimationFrame(c))})(a2)),b.__H.__.some(function(a){a.u&&(a.__H=a.u,a.u=void 0)})),aL=aK=null},aP.__c=function(a,b){b.some(function(a){try{a.__h.some(a4),a.__h=a.__h.filter(function(a){return!a.__||a5(a)})}catch(c){b.some(function(a){a.__h&&(a.__h=[])}),b=[],aP.__e(c,a.__v)}}),aT&&aT(a,b)},aP.unmount=function(a){aU&&aU(a);var b,c=a.__c;c&&c.__H&&(c.__H.__.some(function(a){try{a4(a)}catch(a){b=a}}),c.__H=void 0,b&&aP.__e(b,c.__v))};var a3="function"==typeof requestAnimationFrame;function a4(a){var b=aK,c=a.__c;"function"==typeof c&&(a.__c=void 0,c()),aK=b}function a5(a){var b=aK;a.__c=a.__(),aK=b}function a6(a,b){return!a||a.length!==b.length||b.some(function(b,c){return b!==a[c]})}function a7(a,b){return"function"==typeof b?b(a):b}var a8=Symbol.for("preact-signals");function a9(){if(bf>1)bf--;else{var a,b=!1,c=bj;for(bj=void 0;void 0!==c;){var d=c.S;if(d.v===c.v)for(var e=d.t;void 0!==e;e=e.x)e.i===c.i&&(e.i=d.i);c=c.o}for(;void 0!==be;){var f=be;for(be=void 0,bg++;void 0!==f;){var g=f.u;if(f.u=void 0,f.f&=-3,!(8&f.f)&&bo(f))try{f.c()}catch(c){b||(a=c,b=!0)}f=g}}if(bg=0,bf--,b)throw a}}function ba(a){if(bf>0)return a();bi=++bh,bf++;try{return a()}finally{a9()}}var bb,bc=void 0;function bd(a){var b=bc,c=bb;bc=void 0,bb=void 0;try{return a()}finally{bc=b,bb=c}}var be=void 0,bf=0,bg=0,bh=0,bi=0,bj=void 0,bk=0;function bl(a){if(void 0!==bc){var b=a.n;if(void 0===b||b.t!==bc)return b={i:0,S:a,p:bc.s,n:void 0,t:bc,e:void 0,x:void 0,r:b},void 0!==bc.s&&(bc.s.n=b),bc.s=b,a.n=b,32&bc.f&&a.S(b),b;if(-1===b.i)return b.i=0,void 0!==b.n&&(b.n.p=b.p,void 0!==b.p&&(b.p.n=b.n),b.p=bc.s,b.n=void 0,bc.s.n=b,bc.s=b),b}}function bm(a,b){this.v=a,this.i=0,this.n=void 0,this.t=void 0,this.l=0,this.W=null==b?void 0:b.watched,this.Z=null==b?void 0:b.unwatched,this.name=null==b?void 0:b.name}function bn(a,b){return new bm(a,b)}function bo(a){for(var b=a.s;void 0!==b;b=b.n)if(b.S.i!==b.i||!b.S.h()||b.S.i!==b.i)return!0;return!1}function bp(a){for(var b=a.s;void 0!==b;b=b.n){var c=b.S.n;if(void 0!==c&&(b.r=c),b.S.n=b,b.i=-1,void 0===b.n){a.s=b;break}}}function bq(a){for(var b=a.s,c=void 0;void 0!==b;){var d=b.p;-1===b.i?(b.S.U(b),void 0!==d&&(d.n=b.n),void 0!==b.n&&(b.n.p=d)):c=b,b.S.n=b.r,void 0!==b.r&&(b.r=void 0),b=d}a.s=c}function br(a,b){bm.call(this,void 0,b),this.x=a,this.s=void 0,this.g=bk-1,this.f=4}function bs(a,b){return new br(a,b)}function bt(a){var b=a.j;if(a.j=void 0,"function"==typeof b){bf++;var c=bc;bc=void 0;try{b()}catch(b){throw a.x=void 0,a.f&=-2,a.f|=8,bu(a),b}finally{bc=c,a9()}}}function bu(a){for(var b=a.s;void 0!==b;b=b.n)b.S.U(b);a.s=void 0,bt(a)}function bv(a){if(bc!==this)throw Error("Out-of-order effect");bq(this),bc=a,this.f&=-2;try{8&this.f&&bu(this)}finally{a9()}}function bw(a,b){this.x=a,this.j=void 0,this.s=void 0,this.u=void 0,this.f=32,this.name=null==b?void 0:b.name,bb&&bb.push(this)}function bx(a,b){var c=new bw(a,b);try{c.c()}catch(a){throw c.d(),a}var d=c.d.bind(c);return d[Symbol.dispose]=d,d}bm.prototype.brand=a8,bm.prototype.h=function(){return!0},bm.prototype.S=function(a){var b=this,c=this.t;c!==a&&void 0===a.e&&(a.x=c,this.t=a,void 0!==c?c.e=a:bd(function(){var a;null==(a=b.W)||a.call(b)}))},bm.prototype.U=function(a){var b=this;if(void 0!==this.t){var c=a.e,d=a.x;void 0!==c&&(c.x=d,a.e=void 0),void 0!==d&&(d.e=c,a.x=void 0),a===this.t&&(this.t=d,void 0===d&&bd(function(){var a;null==(a=b.Z)||a.call(b)}))}},bm.prototype.subscribe=function(a){var b=this;return bx(function(){var c=b.value;bd(function(){return a(c)})},{name:"sub"})},bm.prototype.valueOf=function(){return this.value},bm.prototype.toString=function(){return this.value+""},bm.prototype.toJSON=function(){return this.value},bm.prototype.peek=function(){var a=this;return bd(function(){return a.value})},Object.defineProperty(bm.prototype,"value",{get:function(){var a=bl(this);return void 0!==a&&(a.i=this.i),this.v},set:function(a){if(a!==this.v){if(bg>100)throw Error("Cycle detected");0!==bf&&0===bg&&this.l!==bi&&(this.l=bi,bj={S:this,v:this.v,i:this.i,o:bj}),this.v=a,this.i++,bk++,bf++;try{for(var b=this.t;void 0!==b;b=b.x)b.t.N()}finally{a9()}}}}),br.prototype=new bm,br.prototype.h=function(){if(this.f&=-3,1&this.f)return!1;if(32==(36&this.f)||(this.f&=-5,this.g===bk))return!0;if(this.g=bk,this.f|=1,this.i>0&&!bo(this))return this.f&=-2,!0;var a=bc;try{bp(this),bc=this;var b=this.x();(16&this.f||this.v!==b||0===this.i)&&(this.v=b,this.f&=-17,this.i++)}catch(a){this.v=a,this.f|=16,this.i++}return bc=a,bq(this),this.f&=-2,!0},br.prototype.S=function(a){if(void 0===this.t){this.f|=36;for(var b=this.s;void 0!==b;b=b.n)b.S.S(b)}bm.prototype.S.call(this,a)},br.prototype.U=function(a){if(void 0!==this.t&&(bm.prototype.U.call(this,a),void 0===this.t)){this.f&=-33;for(var b=this.s;void 0!==b;b=b.n)b.S.U(b)}},br.prototype.N=function(){if(!(2&this.f)){this.f|=6;for(var a=this.t;void 0!==a;a=a.x)a.t.N()}},Object.defineProperty(br.prototype,"value",{get:function(){if(1&this.f)throw Error("Cycle detected");var a=bl(this);if(this.h(),void 0!==a&&(a.i=this.i),16&this.f)throw this.v;return this.v}}),bw.prototype.c=function(){var a=this.S();try{if(8&this.f||void 0===this.x)return;var b=this.x();"function"==typeof b&&(this.j=b)}finally{a()}},bw.prototype.S=function(){if(1&this.f)throw Error("Cycle detected");this.f|=1,this.f&=-9,bt(this),bp(this),bf++;var a=bc;return bc=this,bv.bind(this,a)},bw.prototype.N=function(){2&this.f||(this.f|=2,this.u=be,be=this)},bw.prototype.d=function(){this.x=void 0,this.f|=8,1&this.f||bu(this)},bw.prototype.dispose=function(){this.d()};var by,bz,bA,bB="u">typeof window&&!!window.__PREACT_SIGNALS_DEVTOOLS__,bC=[],bD=[];function bE(a,b){Z[a]=b.bind(null,Z[a]||function(){})}function bF(a){if(bA){var b=bA;bA=void 0,b()}bA=a&&a.S()}function bG(a){var b=this,c=a.data,d=bH(c);d.name="ReactiveDom",d.value=c;var e=a_(function(){for(var a=b.__v;a=a.__;)if(a.__c){a.__c.__$f|=4;break}var c=bs(function(){var a=d.value.value;return 0===a?0:!0===a?"":a||""}),e=bs(function(){var a;return!Array.isArray(c.value)&&(null==(a=c.value)||void 0!==a.constructor)}),f=bx(function(){if(this.N=bN,e.value){var a=c.value;b.__v&&b.__v.__e&&3===b.__v.__e.nodeType&&(b.__v.__e.data=a)}}),g=b.__$u.d;return b.__$u.d=function(){f(),g.call(this)},[e,c]},[]),f=e[0],g=e[1];return f.value?g.peek():g.value}function bH(a,b){return a_(function(){return bn(a,b)},[])}bx(function(){by=this.N})(),bG.displayName="ReactiveTextNode",Object.defineProperties(bm.prototype,{constructor:{configurable:!0,value:ar(at,null).constructor},type:{configurable:!0,value:bG},props:{configurable:!0,get:function(){var a=this;return{data:{get value(){return a.value}}}}},__b:{configurable:!0,value:1}}),bE("__b",function(a,b){if(bF(),bz=void 0,"string"==typeof b.type){var c,d=b.props;for(var e in d)if("children"!==e){var f=d[e];f instanceof bm&&(c||(b.__np=c={}),c[e]=f,d[e]=f.peek())}}a(b)}),bE("__r",function(a,b){if(a(b),b.type!==at){bF();var c,d,e=b.__c;e&&(e.__$f&=-2,void 0===(d=e.__$u)&&(bx(function(){c=this},{name:"function"==typeof b.type?b.type.displayName||b.type.name:""}),c.c=function(){var a;bB&&(null==(a=this.y)||a.call(this)),e.__$f|=1,e.setState({})},e.__$u=d=c)),bz=e,bF(d)}}),bE("__e",function(a,b,c,d){bF(),bz=void 0,a(b,c,d)}),bE("diffed",function(a,b){if(bF(),bz=void 0,"string"==typeof b.type&&(c=b.__e)){var c,d=b.__np,e=b.props,f=c.U;if(f)for(var g in f){var h=f[g];void 0===h||d&&g in d||(h.d(),f[g]=void 0)}if(d)for(var i in f||(f={},c.U=f),d){var j=f[i],k=d[i];void 0===j?(j=function(a,b,c,d){var e=b in a&&void 0===a.ownerSVGElement,f=bn(c);return{o:function(a,b){f.value=a,d=b},d:bx(function(){this.N=bN;var c=f.value.value;d[b]!==c&&(d[b]=c,e?a[b]=c:null!=c&&(!1!==c||"-"===b[4])?a.setAttribute(b,c):a.removeAttribute(b))})}}(c,i,k,e),f[i]=j):j.o(k,e)}}a(b)}),bE("unmount",function(a,b){if("string"==typeof b.type){var c=b.__e;if(c){var d=c.U;if(d)for(var e in c.U=void 0,d){var f=d[e];f&&f.d()}}var g=b.__np;if(g){var h=b.props;for(var i in g)h[i]=g[i]}b.__np=void 0}else{var j=b.__c;if(j){j.__$f|=8;var k,l=j.__$u;l&&(j.__$u=void 0,l.d());var m=j.__$m;if(m)for(j.__$m=void 0;k=m.pop();)k[Symbol.dispose]&&k[Symbol.dispose]()}}a(b)}),bE("__k",function(a){return bd(a)}),bE("__h",function(a,b,c,d){d<3&&(b.__$f|=2),a(b,c,d)}),au.prototype.shouldComponentUpdate=function(a,b){if(this.__R)return!0;var c=this.__$u,d=c&&void 0!==c.s;for(var e in b)return!0;if(this.__f||"boolean"==typeof this.u&&!0===this.u){var f=2&this.__$f;if(!(d||f||4&this.__$f)||1&this.__$f)return!0}else if(!(d||4&this.__$f)||3&this.__$f)return!0;for(var g in a)if("__source"!==g&&a[g]!==this.props[g])return!0;for(var h in this.props)if(!(h in a))return!0;return!1};var bI="u"<typeof requestAnimationFrame?setTimeout:function(a){var b=function(){clearTimeout(c),cancelAnimationFrame(d),a()},c=setTimeout(b,35),d=requestAnimationFrame(b)},bJ=function(a){queueMicrotask(function(){queueMicrotask(a)})};function bK(){ba(function(){for(var a;a=bC.shift();)by.call(a)})}function bL(){1===bC.push(this)&&(Z.requestAnimationFrame||bI)(bK)}function bM(){ba(function(){for(var a;a=bD.shift();)by.call(a)})}function bN(){1===bD.push(this)&&(Z.requestAnimationFrame||bJ)(bM)}function bO(a,b){var c=a$(a);c.current=a;var d=bz;aY(function(){return bx(function(){if(this.N=bL,!(d&&8&d.__$f))return c.current()},b)},[])}function bP(a,b){for(var c in b)a[c]=b[c];return a}function bQ(a,b){for(var c in a)if("__source"!==c&&!(c in b))return!0;for(var d in b)if("__source"!==d&&a[d]!==b[d])return!0;return!1}function bR(a){var b,c;try{return((b=a.__)!==(c=a.u())||0===b&&1/b!=1/c)&&(b==b||c==c)}catch(a){return!0}}function bS(a,b){this.props=a,this.context=b}function bT(a,b){function c(a){var c=this.props.ref;return c!=a.ref&&c&&("function"==typeof c?c(null):c.current=null),b?!b(this.props,a)||c!=a.ref:bQ(this.props,a)}function d(b){return this.shouldComponentUpdate=c,ar(a,b)}return d.displayName="Memo("+(a.displayName||a.name)+")",d.__f=d.prototype.isReactComponent=!0,d.type=a,d}(bS.prototype=new au).isPureReactComponent=!0,bS.prototype.shouldComponentUpdate=function(a,b){return bQ(this.props,a)||bQ(this.state,b)};var bU=Z.__b;Z.__b=function(a){a.type&&a.type.__f&&a.ref&&(a.props.ref=a.ref,a.ref=null),bU&&bU(a)};var bV="u">typeof Symbol&&Symbol.for&&Symbol.for("react.forward_ref")||3911;function bW(a){function b(b){var c=bP({},b);return delete c.ref,a(c,b.ref||null)}return b.$$typeof=bV,b.render=a,b.prototype.isReactComponent=b.__f=!0,b.displayName="ForwardRef("+(a.displayName||a.name)+")",b}var bX=Z.__e;Z.__e=function(a,b,c,d){if(a.then){for(var e,f=b;f=f.__;)if((e=f.__c)&&e.__c)return null==b.__e&&(b.__e=c.__e,b.__k=c.__k||[]),e.__c(a,b)}bX(a,b,c,d)};var bY=Z.unmount;function bZ(){this.__u=0,this.o=null,this.__b=null}function b$(a){var b=a.__&&a.__.__c;return b&&b.__a&&b.__a(a)}function b_(){this.i=null,this.l=null}Z.unmount=function(a){var b=a.__c;b&&(b.__z=!0),b&&b.__R&&b.__R(),b&&32&a.__u&&(a.type=null),bY&&bY(a)},(bZ.prototype=new au).__c=function(a,b){var c=b.__c,d=this;null==d.o&&(d.o=[]),d.o.push(c);var e=b$(d.__v),f=!1,g=function(){f||d.__z||(f=!0,c.__R=null,e?e(i):i())};c.__R=g;var h=c.__P;c.__P=null;var i=function(){if(!--d.__u){if(d.state.__a){var a,b=d.state.__a;d.__v.__k[0]=function a(b,c,d){return b&&d&&(b.__v=null,b.__k=b.__k&&b.__k.map(function(b){return a(b,c,d)}),b.__c&&b.__c.__P===c&&(b.__e&&d.appendChild(b.__e),b.__c.__e=!0,b.__c.__P=d)),b}(b,b.__c.__P,b.__c.__O)}for(d.setState({__a:d.__b=null});a=d.o.pop();)a.__P=h,a.forceUpdate()}};d.__u++||32&b.__u||d.setState({__a:d.__b=d.__v.__k[0]}),a.then(g,g)},bZ.prototype.componentWillUnmount=function(){this.o=[]},bZ.prototype.render=function(a,b){if(this.__b){if(this.__v.__k){var c=document.createElement("div"),d=this.__v.__k[0].__c;this.__v.__k[0]=function a(b,c,d){return b&&(b.__c&&b.__c.__H&&(b.__c.__H.__.forEach(function(a){"function"==typeof a.__c&&a.__c()}),b.__c.__H=null),null!=(b=bP({},b)).__c&&(b.__c.__P===d&&(b.__c.__P=c),b.__c.__e=!0,b.__c=null),b.__k=b.__k&&b.__k.map(function(b){return a(b,c,d)})),b}(this.__b,c,d.__O=d.__P)}this.__b=null}var e=b.__a&&ar(at,null,a.fallback);return e&&(e.__u&=-33),[ar(at,null,b.__a?null:a.children),e]};var b0=function(a,b,c){if(++c[1]===c[0]&&a.l.delete(b),a.props.revealOrder&&("t"!==a.props.revealOrder[0]||!a.l.size))for(c=a.i;c;){for(;c.length>3;)c.pop()();if(c[1]<c[0])break;a.i=c=c[2]}};function b1(a){return this.getChildContext=function(){return a.context},a.children}function b2(a){var b=this,c=a.h;if(b.componentWillUnmount=function(){aH(null,b.v),b.v=null,b.h=null},b.h&&b.h!==c&&b.componentWillUnmount(),!b.v){for(var d=b.__v;null!==d&&!d.__m&&null!==d.__;)d=d.__;b.h=c,b.v={nodeType:1,parentNode:c,childNodes:[],__k:{__m:d.__m},contains:function(){return!0},namespaceURI:c.namespaceURI,insertBefore:function(a,c){this.childNodes.push(a),b.h.insertBefore(a,c)},removeChild:function(a){this.childNodes.splice(this.childNodes.indexOf(a)>>>1,1),b.h.removeChild(a)}}}aH(ar(b1,{context:b.context},a.__v),b.v)}(b_.prototype=new au).__a=function(a){var b=this,c=b$(b.__v),d=b.l.get(a);return d[0]++,function(e){var f=function(){b.props.revealOrder?(d.push(e),b0(b,a,d)):e()};c?c(f):f()}},b_.prototype.render=function(a){this.i=null,this.l=new Map;var b=az(a.children);a.revealOrder&&"b"===a.revealOrder[0]&&b.reverse();for(var c=b.length;c--;)this.l.set(b[c],this.i=[1,0,this.i]);return a.children},b_.prototype.componentDidUpdate=b_.prototype.componentDidMount=function(){var a=this;this.l.forEach(function(b,c){b0(a,c,b)})};var b3="u">typeof Symbol&&Symbol.for&&Symbol.for("react.element")||60103,b4=/^(?:accent|alignment|arabic|baseline|cap|clip(?!PathU)|color|dominant|fill|flood|font|glyph(?!R)|horiz|image(!S)|letter|lighting|marker(?!H|W|U)|overline|paint|pointer|shape|stop|strikethrough|stroke|text(?!L)|transform|underline|unicode|units|v|vector|vert|word|writing|x(?!C))[A-Z]/,b5=/^on(Ani|Tra|Tou|BeforeInp|Compo)/,b6=/[A-Z0-9]/g,b7="u">typeof document;au.prototype.isReactComponent=!0,["componentWillMount","componentWillReceiveProps","componentWillUpdate"].forEach(function(a){Object.defineProperty(au.prototype,a,{configurable:!0,get:function(){return this["UNSAFE_"+a]},set:function(b){Object.defineProperty(this,a,{configurable:!0,writable:!0,value:b})}})});var b8=Z.event;Z.event=function(a){return b8&&(a=b8(a)),a.persist=function(){},a.isPropagationStopped=function(){return this.cancelBubble},a.isDefaultPrevented=function(){return this.defaultPrevented},a.nativeEvent=a};var b9={configurable:!0,get:function(){return this.class}},ca=Z.vnode;Z.vnode=function(a){"string"==typeof a.type&&function(a){var b=a.props,c=a.type,d={},e=-1==c.indexOf("-");for(var f in b){var g=b[f];if(!("value"===f&&"defaultValue"in b&&null==g||b7&&"children"===f&&"noscript"===c||"class"===f||"className"===f)){var h,i=f.toLowerCase();"defaultValue"===f&&"value"in b&&null==b.value?f="value":"download"===f&&!0===g?g="":"translate"===i&&"no"===g?g=!1:"o"===i[0]&&"n"===i[1]?"ondoubleclick"===i?f="ondblclick":"onchange"!==i||"input"!==c&&"textarea"!==c||(h=b.type,("u">typeof Symbol&&"symbol"==typeof Symbol()?/fil|che|rad/:/fil|che|ra/).test(h))?"onfocus"===i?f="onfocusin":"onblur"===i?f="onfocusout":b5.test(f)&&(f=i):i=f="oninput":e&&b4.test(f)?f=f.replace(b6,"-$&").toLowerCase():null===g&&(g=void 0),"oninput"===i&&d[f=i]&&(f="oninputCapture"),d[f]=g}}"select"==c&&(d.multiple&&Array.isArray(d.value)&&(d.value=az(b.children).forEach(function(a){a.props.selected=-1!=d.value.indexOf(a.props.value)})),null!=d.defaultValue&&(d.value=az(b.children).forEach(function(a){a.props.selected=d.multiple?-1!=d.defaultValue.indexOf(a.props.value):d.defaultValue==a.props.value}))),b.class&&!b.className?(d.class=b.class,Object.defineProperty(d,"className",b9)):b.className&&(d.class=d.className=b.className),a.props=d}(a),a.$$typeof=b3,ca&&ca(a)};var cb=Z.__r;Z.__r=function(a){cb&&cb(a),a.__c};var cc=Z.diffed;Z.diffed=function(a){cc&&cc(a);var b=a.props,c=a.__e;null!=c&&"textarea"===a.type&&"value"in b&&b.value!==c.value&&(c.value=null==b.value?"":b.value)};var cd=0;function ce(a,b,c,d,e,f){b||(b={});var g,h,i=b;if("ref"in i)for(h in i={},b)"ref"==h?g=b[h]:i[h]=b[h];var j={type:a,props:i,key:c,ref:g,__k:null,__:null,__b:0,__e:null,__c:null,constructor:void 0,__v:--cd,__i:-1,__u:0,__source:e,__self:f};if("function"==typeof a&&(g=a.defaultProps))for(h in g)void 0===i[h]&&(i[h]=g[h]);return Z.vnode&&Z.vnode(j),j}let cf=null,cg=(()=>{if(null!==cf)return cf;try{cf=window.matchMedia("(color-gamut: p3)").matches}catch{cf=!1}return cf})(),ch=a=>cg?`color(display-p3 0.84 0.19 0.78 / ${a})`:`rgba(210, 57, 192, ${a})`,ci=["/components/ui/","/packages/ui/","/design-system/","/design-systems/","/primitives/"],cj=8e3,ck=1e4,cl=(ch(.4),ch(.05),ch(.5),ch(.08),ch(.15),["id","class","aria-label","data-testid","role","name","title"]),cm=new Set(["id","data-testid","aria-label","href","src","alt","type","name","placeholder","role","for","action","method","title","disabled","checked","readonly","required","selected","open"]),cn=new Set(["a","button","code","label","option","pre","summary","text"]),co=new Set(["script","style","template","noscript"]),cp="data-react-grab-frozen",cq=new Set("display.position.top.right.bottom.left.z-index.overflow.overflow-x.overflow-y.width.height.min-width.min-height.max-width.max-height.margin-top.margin-right.margin-bottom.margin-left.padding-top.padding-right.padding-bottom.padding-left.flex-direction.flex-wrap.justify-content.align-items.align-self.align-content.flex-grow.flex-shrink.flex-basis.order.gap.row-gap.column-gap.grid-template-columns.grid-template-rows.grid-template-areas.font-family.font-size.font-weight.font-style.line-height.letter-spacing.text-align.text-decoration-line.text-decoration-style.text-transform.text-overflow.text-shadow.white-space.word-break.overflow-wrap.vertical-align.color.background-color.background-image.background-position.background-size.background-repeat.border-top-width.border-right-width.border-bottom-width.border-left-width.border-top-style.border-right-style.border-bottom-style.border-left-style.border-top-color.border-right-color.border-bottom-color.border-left-color.border-top-left-radius.border-top-right-radius.border-bottom-left-radius.border-bottom-right-radius.box-shadow.opacity.transform.filter.backdrop-filter.object-fit.object-position".split(".")),cr=a=>"object"==typeof a&&!!a&&"nodeType"in a&&a.nodeType===Node.ELEMENT_NODE,cs=new WeakMap,ct=a=>{if(!a)return null;try{return a.frameElement}catch{return null}},cu="bippy-0.6.1",cv=Object.defineProperty,cw=Object.prototype.hasOwnProperty,cx=()=>{},cy=a=>{try{Function.prototype.toString.call(a).indexOf("^_^")>-1&&setTimeout(()=>{throw Error("React is running in production mode, but dead code elimination has not been applied. Read how to correctly configure React for production: https://reactjs.org/link/perf-use-production-build")})}catch{}},cz=(a=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__)=>!!(a&&"getFiberRoots"in a),cA=!1,cB,cC=(a=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__)=>!!cA||(a&&"function"==typeof a.inject&&(cB=a.inject.toString()),!!cB?.includes("(injected)")),cD=new Set,cE=new Set,cF=a=>{a&&cD.add(a);try{let b=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__;if(!b)return;if(!b._instrumentationSource){b.checkDCE=cy,b.supportsFiber=!0,b.supportsFlight=!0,b.hasUnsupportedRendererAttached=!1,b._instrumentationSource=cu,b._instrumentationIsActive=!1;let a=cz(b);if(a||(b.on=cx),b.renderers.size){b._instrumentationIsActive=!0,cD.forEach(a=>a());return}let c=b.inject,d=cC(b);d&&!a&&(cA=!0,b.inject({scheduleRefresh(){}})&&(b._instrumentationIsActive=!0)),b.inject=a=>{let e=c(a);return cE.add(a),d&&b.renderers.set(e,a),b._instrumentationIsActive=!0,cD.forEach(a=>a()),e}}(b.renderers.size||b._instrumentationIsActive||cC())&&a?.()}catch{}},cG=a=>cw.call(globalThis,"__REACT_DEVTOOLS_GLOBAL_HOOK__")?(cF(a),globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__):(a=>{a&&cD.add(a);let b=new Map,c=0,d={_instrumentationIsActive:!1,_instrumentationSource:cu,checkDCE:cy,hasUnsupportedRendererAttached:!1,inject(a){let e=++c;return b.set(e,a),cE.add(a),d._instrumentationIsActive||(d._instrumentationIsActive=!0,cD.forEach(a=>a())),e},on:cx,onCommitFiberRoot:cx,onCommitFiberUnmount:cx,onPostCommitFiberRoot:cx,renderers:b,supportsFiber:!0,supportsFlight:!0};try{cv(globalThis,"__REACT_DEVTOOLS_GLOBAL_HOOK__",{configurable:!0,enumerable:!0,get:()=>d,set(b){if(b&&"object"==typeof b){let c=d.renderers;d=b,c.size>0&&(c.forEach((a,c)=>{cE.add(a),b.renderers.set(c,a)}),cF(a))}}});let b=window.hasOwnProperty,c=!1;cv(window,"hasOwnProperty",{configurable:!0,value:function(...a){try{if(!c&&"__REACT_DEVTOOLS_GLOBAL_HOOK__"===a[0])return globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__=void 0,c=!0,-0}catch{}return b.apply(this,a)},writable:!0})}catch{cF(a)}return d})(a);try{"u">typeof window&&(window.document?.createElement||window.navigator?.product==="ReactNative")&&cG()}catch{}let cH=a=>{switch(a.tag){case 1:case 11:case 0:case 14:case 15:return!0;default:return!1}};function cI(a,b,c=!1){if(!a)return null;let d=b(a);if(d instanceof Promise)return(async()=>{if(await d===!0)return a;let e=c?a.return:a.child;for(;e;){let a=await cK(e,b,c);if(a)return a;e=c?null:e.sibling}return null})();if(!0===d)return a;let e=c?a.return:a.child;for(;e;){let a=cJ(e,b,c);if(a)return a;e=c?null:e.sibling}return null}let cJ=(a,b,c=!1)=>{if(!a)return null;if(!0===b(a))return a;let d=c?a.return:a.child;for(;d;){let a=cJ(d,b,c);if(a)return a;d=c?null:d.sibling}return null},cK=async(a,b,c=!1)=>{if(!a)return null;if(await b(a)===!0)return a;let d=c?a.return:a.child;for(;d;){let a=await cK(d,b,c);if(a)return a;d=c?null:d.sibling}return null},cL=a=>"function"==typeof a?a:"object"==typeof a&&a?cL(a.type||a.render):null,cM=a=>{if("string"==typeof a)return a;if("function"!=typeof a&&!("object"==typeof a&&a))return null;let b=a.displayName||a.name||null;if(b)return b;let c=cL(a);return c&&(c.displayName||c.name)||null},cN=()=>{let a=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__;return!!a?._instrumentationIsActive||cz(a)||cC(a)},cO=new Set,cP=a=>{let b=a.alternate;if(!b)return a;if(b.actualStartTime&&a.actualStartTime)return b.actualStartTime>a.actualStartTime?b:a;for(let b of cO){let c=cI(b.current,b=>{if(b===a)return!0});if(c)return c}return a},cQ=new WeakMap,cR=a=>{if(!cw.call(globalThis,"__REACT_DEVTOOLS_GLOBAL_HOOK__"))return null;let b=a;for(;b.return;)b=b.return;let c=cX.get(b.stateNode);return void 0===c?null:cG().renderers?.get(c)??null},cS=new Set,cT=new Set,cU=new Set,cV=new Set,cW=new WeakMap,cX=new WeakMap,cY=a=>{let b,c=cG(a.onActive);c._instrumentationSource=a.name??cu,(a=>{let b=cW.get(a)??{};if(cW.set(a,b),!b.onCommitFiberRoot||a.onCommitFiberRoot!==b.onCommitFiberRoot){let c=a.onCommitFiberRoot,d=(b,e,f)=>{if(c?.(b,e,f),cW.get(a)?.onCommitFiberRoot===d)for(let a of(cO.add(e),cX.set(e,b),cS))a(b,e,f)};b.onCommitFiberRoot=d,a.onCommitFiberRoot=d}if(!b.onCommitFiberUnmount||a.onCommitFiberUnmount!==b.onCommitFiberUnmount){let c=a.onCommitFiberUnmount,d=(b,e)=>{if(c?.(b,e),cW.get(a)?.onCommitFiberUnmount===d)for(let a of cT)a(b,e)};b.onCommitFiberUnmount=d,a.onCommitFiberUnmount=d}if(!b.onPostCommitFiberRoot||a.onPostCommitFiberRoot!==b.onPostCommitFiberRoot){let c=a.onPostCommitFiberRoot,d=(b,e)=>{if(c?.(b,e),cW.get(a)?.onPostCommitFiberRoot===d)for(let a of cU)a(b,e)};b.onPostCommitFiberRoot=d,a.onPostCommitFiberRoot=d}if(!b.onScheduleFiberRoot||a.onScheduleFiberRoot!==b.onScheduleFiberRoot){let c=a.onScheduleFiberRoot,d=(b,e,f)=>{if(c?.(b,e,f),cW.get(a)?.onScheduleFiberRoot===d)for(let a of cV)a(b,e,f)};b.onScheduleFiberRoot=d,a.onScheduleFiberRoot=d}})(c);let{onActive:d,onCommitFiberRoot:e,onCommitFiberUnmount:f,onPostCommitFiberRoot:g,onScheduleFiberRoot:h}=a;return e&&cS.add(e),f&&cT.add(f),g&&cU.add(g),h&&cV.add(h),Object.assign(b=()=>{d&&cD.delete(d),e&&cS.delete(e),f&&cT.delete(f),g&&cU.delete(g),h&&cV.delete(h)},{[Symbol.dispose]:b})},cZ=new Set,c$=a=>a.startsWith("__reactContainer$")||a.startsWith("__reactInternalInstance$")||a.startsWith("__reactFiber"),c_=new WeakMap,c0=a=>c_.get(a)??null,c1=a=>c0(a)?.getFiber()??(a=>{let b=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__;if(b?.renderers)for(let c of b.renderers.values())try{let b=c.findFiberByHostInstance?.(a);if(b)return b}catch{}if("object"==typeof a&&a){if("_reactRootContainer"in a)return a._reactRootContainer?._internalRoot?.current?.child;let b=a.__internalInstanceHandle??a._internalInstanceHandle;if(b&&"object"==typeof b&&"pendingProps"in b&&!("containerInfo"in b))return b;for(let b of cZ){let c=a[b];if(c)return c}for(let b of Object.keys(a))if(c$(b))return cZ.add(b),a[b]||null;for(let b of cO){if(cR(b.current)?.findFiberByHostInstance)continue;let c=cI(b.current,b=>b.stateNode===a);if(c)return c}}return null})(a);new WeakMap,new WeakMap;let c2=a=>{let b=a.ownerDocument?.defaultView;return!!(b&&a instanceof b.ShadowRoot)};var c3=class extends Error{constructor(a,b){super(a,b),this.name="ReactGrabError"}},c4=class extends c3{constructor(){super("Can't generate CSS selector for non-element node type."),this.name="NonElementNodeError"}},c5=class extends c3{constructor(a){super(`Timeout: Can't find a unique selector after ${a}ms`),this.name="SelectorTimeoutError",this.timeoutMs=a}},c6=class extends c3{constructor(){super("Selector was not found."),this.name="SelectorNotFoundError"}};let c7=a=>c0(a)?.getTagName()??(a.tagName||"").toLowerCase(),c8=(new WeakMap,a=>"object"==typeof a&&!!a&&"nodeType"in a&&9===a.nodeType),c9=a=>{if(a.assignedSlot)return a.assignedSlot;if(a.parentElement)return a.parentElement;let b=a.getRootNode();return c2(b)?b.host:c8(b)?ct(b.defaultView):null},da="u">typeof window,db=da?(Object.getOwnPropertyDescriptor(Window.prototype,"requestAnimationFrame")?.value??window.requestAnimationFrame).bind(window):a=>0,dc=da?(Object.getOwnPropertyDescriptor(Window.prototype,"cancelAnimationFrame")?.value??window.cancelAnimationFrame).bind(window):a=>{},dd="u">typeof Element&&"function"==typeof Element.prototype.checkVisibility,de={checkOpacity:!0,checkVisibilityCSS:!0,opacityProperty:!0,visibilityProperty:!0},df={checkVisibilityCSS:!0,visibilityProperty:!0},dg=new WeakMap,dh=new Set(["A","AUDIO","BUTTON","CANVAS","DETAILS","EMBED","IFRAME","IMG","INPUT","METER","OBJECT","OPTION","PROGRESS","SELECT","SUMMARY","SVG","TEXTAREA","VIDEO"]),di=new Set(["button","checkbox","combobox","gridcell","link","listbox","menuitem","menuitemcheckbox","menuitemradio","option","radio","scrollbar","searchbox","slider","spinbutton","switch","tab","textbox","treeitem"]),dj=new Set("A.ABBR.B.BDI.BDO.BR.CITE.CODE.DATA.DEL.DFN.EM.I.INS.KBD.MARK.Q.S.SAMP.SMALL.SPAN.STRONG.SUB.SUP.TIME.U.VAR.WBR".split(".")),dk=new WeakMap,dl=new WeakMap,dm=(a,b)=>{if(0!==a.length)throw 1===a.length?a[0]:AggregateError(a,b)},dn=new Set,dp=new Set;new WeakMap,new WeakMap;let dq=new WeakMap,dr=new WeakMap,ds=new WeakMap,dt=a=>"object"==typeof a&&!!a,du=(a,b)=>"function"==typeof a[b],dv=a=>{var b,c,d;let e,f,g,h,i;return dt(a)&&dt(b=a.gl)&&dt(e=b.domElement)&&"string"==typeof e.tagName&&"canvas"===e.tagName.toLowerCase()&&du(e,"getContext")&&dt(d=c=a.scene)&&!0===d.isObject3D&&"string"==typeof d.uuid&&"string"==typeof d.name&&"string"==typeof d.type&&"boolean"==typeof d.visible&&dt(f=d.matrixWorld)&&du(f,"clone")&&du(f,"premultiply")&&du(d,"updateWorldMatrix")&&!0===c.isScene&&Array.isArray(c.children)&&dt(g=a.camera)&&!0===g.isCamera&&dt(h=a.raycaster)&&du(h,"setFromCamera")&&du(h,"intersectObjects")&&dt(i=a.pointer)&&du(i,"set")},dw=a=>dt(a)&&"number"==typeof a.elapsedTime,dx=(a,b)=>{let c=a.getState();if("function"!=typeof c.setFrameloop)return;let d=dw(c.clock)?c.clock.elapsedTime:null;c.setFrameloop(b);let e=a.getState().clock;null!==d&&dw(e)&&(e.elapsedTime=d)},dy=a=>{var b;let c,d=ds.get(a);d&&(ds.delete(a),dq.get(d.canvas)===d.root&&(dq.delete(d.canvas),b=d.canvas,(c=dr.get(b))&&(dr.delete(b),c())))};cY({name:"react-grab-three-selection",onCommitFiberRoot:(a,b)=>(a=>{let b=(a=>{let b,c=a.current.stateNode;if(!dt(c)||!("object"==typeof(b=c.containerInfo)&&b||"function"==typeof b))return null;let d=c.containerInfo,e=Reflect.get(d,"getState");if("function"!=typeof e)return null;let f=Reflect.apply(e,d,[]);return dv(f)?()=>{let a=Reflect.apply(e,d,[]);return dv(a)?a:f}:null})(a);if(!b)return void dy(a);let c=b().gl.domElement;if(!c.isConnected||!a.current.child)return void dy(a);let d=ds.get(a);d&&d.canvas!==c&&(dy(a),d=void 0),d?(d.root.getState=b,d.root.selectableObjects=null):(d={canvas:c,root:{getState:b,selectableObjects:null}},ds.set(a,d)),dq.set(c,d.root),(a=>{var b;if(dr.has(a))return;let c=null,d=(b={freeze:()=>{let b,d=dq.get(a);if(!d)return;let e=d.getState();if(("always"===(b=e.frameloop)||"demand"===b||"never"===b)&&"function"==typeof e.setFrameloop){let a=e.frameloop;dx(d,"never"),c=()=>dx(d,a)}},isConnected:()=>a.isConnected,unfreeze:()=>{c?.(),c=null}},dn.add(b),()=>{let a=[];((a,b)=>{if(dp.has(a))try{a.unfreeze()}catch(a){b.push(a)}finally{dp.delete(a)}})(b,a),dn.delete(b),dm(a,"Unregistering renderer freeze failed")});dr.set(a,d)})(c)})(b)});let dz=null,dA=!1,dB=new Map,dC=new WeakSet,dD=new WeakSet,dE=new WeakMap,dF=new Map,dG=new Map;"u">typeof window&&(window.requestAnimationFrame=a=>((a=>{if(dz===a&&(dA=!0),dC.has(a))return;if(dz===a){let b=(dE.get(a)??0)+1;return dE.set(a,b),!(b<4)&&dC.add(a)}return})(a),db(b=>{let c=dz,d=dA;dz=a,dA=!1;try{a(b)}finally{let b=dA;dz=c,dA=d,b||dD.has(a)||(dC.delete(a),dE.delete(a))}})),window.cancelAnimationFrame=a=>{if(dB.has(a))return void dB.delete(a);let b=dG.get(a);if(void 0!==b){dc(b.nativeId),dG.delete(a);return}let c=dF.get(a);if(void 0!==c){dB.delete(c),dF.delete(a);return}dc(a)});new WeakMap,new WeakMap,new WeakMap,new WeakMap,new WeakMap,new WeakSet;let dH=new WeakMap;cY({name:"react-grab-freeze-updates",onCommitFiberRoot:(a,b)=>{let c=cG().renderers.get(a);c&&dH.set(b,c)}});let dI=/^[a-zA-Z][a-zA-Z\d+\-.]*:/,dJ=["rsc://","file:///","webpack-internal://","webpack://","node:","turbopack://","metro://","/app-pages-browser/","/(app-pages-browser)/"],dK=["rsc://","about://React/"],dL=["<anonymous>","eval",""],dM=/\.(jsx|tsx|ts|js)$/,dN=/(\.min|bundle|chunk|vendor|vendors|runtime|polyfill|polyfills)\.(js|mjs|cjs)$|(chunk|bundle|vendor|vendors|runtime|polyfill|polyfills|framework|app|main|index)[-_.][A-Za-z0-9_-]{4,}\.(js|mjs|cjs)$|[\da-f]{8,}\.(js|mjs|cjs)$|[-_.][\da-f]{20,}\.(js|mjs|cjs)$|\/dist\/|\/build\/|\/.next\/|\/out\/|\/node_modules\/|\.webpack\.|\.vite\.|\.turbopack\./i,dO=/^\?[\w~.-]+(?:=[^&#]*)?(?:&[\w~.-]+(?:=[^&#]*)?)*$/,dP=/\(at [^)]+\)$/,dQ=["react_stack_bottom_frame","react-stack-bottom-frame"],dR=/(^|@)\S+:\d+/,dS=/^\s*at .*(\S+:\d+|\(native\))/m,dT=/^(eval@)?(\[native code\])?$/,dU=(a,b)=>{if(b?.includeInElement!==!1){let c=a.split(`
`),d=[];for(let a of c)if(/^\s*at\s+/.test(a)){let b=dX(a,void 0)[0];b&&d.push(b)}else if(/^\s*in\s+/.test(a)){let b=a.replace(/^\s*in\s+/,"").replace(/\s*\(at .*\)$/,"");d.push({functionName:b,source:a})}else if(a.match(dR)){let b=dY(a,void 0)[0];b&&d.push(b)}return dW(d,b)}return a.match(dS)?dX(a,b):dY(a,b)},dV=a=>{if(!a.includes(":"))return[a,void 0,void 0];let b=a.startsWith("(")&&/:\d+\)$/.test(a)?a.slice(1,-1):a,c=/(.+?)(?::(\d+))?(?::(\d+))?$/.exec(b);return c?[c[1],c[2]||void 0,c[3]||void 0]:[b,void 0,void 0]},dW=(a,b)=>b&&null!=b.slice?Array.isArray(b.slice)?a.slice(b.slice[0],b.slice[1]):a.slice(0,b.slice):a,dX=(a,b)=>dW(a.split(`
`).filter(a=>!!a.match(dS)),b).map(a=>{let b=a;b.includes("(eval ")&&(b=b.replace(/eval code/g,"eval").replace(/(\(eval at [^()]*)|(,.*$)/g,""));let c=b.replace(/^\s+/,"").replace(/\(eval code/g,"(").replace(/^.*?\s+/,""),d=c.match(/ (\(.+\)$)/);c=d?c.replace(d[0],""):c;let e=dV(d?d[1]:c);return{functionName:d&&c||void 0,fileName:["eval","<anonymous>"].includes(e[0])?void 0:e[0],lineNumber:e[1]?+e[1]:void 0,columnNumber:e[2]?+e[2]:void 0,source:b}}),dY=(a,b)=>dW(a.split(`
`).filter(a=>!a.match(dT)),b).map(a=>{let b=a;if(b.includes(" > eval")&&(b=b.replace(/ line (\d+)(?: > eval line \d+)* > eval:\d+:\d+/g,":$1")),!b.includes("@")&&!b.includes(":"))return{functionName:b};{let a=/(([^\n\r"\u2028\u2029]*".[^\n\r"\u2028\u2029]*"[^\n\r@\u2028\u2029]*(?:@[^\n\r"\u2028\u2029]*"[^\n\r@\u2028\u2029]*)*(?:[\n\r\u2028\u2029][^@]*)?)?[^@]*)@/,c=b.match(a),d=c&&c[1]?c[1]:void 0,e=dV(b.replace(a,""));return{functionName:d,fileName:e[0],lineNumber:e[1]?+e[1]:void 0,columnNumber:e[2]?+e[2]:void 0,source:b}}}),dZ=new WeakMap,d$=a=>dQ.some(b=>a.includes(b)),d_=a=>{let b=a.getFunctionName?.()??"";if(b)return b;let c=a.getTypeName?.()??"",d=a.getMethodName?.()??"";return c&&d?`${c}.${d}`:d},d0=a=>{let b,c=dZ.get(a);if(c)return c;let d=null,e=Error.prepareStackTrace;Error.prepareStackTrace=(a,b)=>{d=(a=>{let b=[];for(let c=1;c<a.length;c++){let d=a[c],e=d_(d);if(d$(e))return{frames:b,isTrusted:!0};if(d.isNative?.()){b.push({functionName:e||void 0});continue}let f=d.getScriptNameOrSourceURL?.()??"";!f&&d.isEval?.()&&(f=d.getEvalOrigin?.()??""),b.push({functionName:e&&"<anonymous>"!==e?e:void 0,fileName:f&&"<anonymous>"!==f?f:void 0,lineNumber:d.getLineNumber?.()??void 0,columnNumber:d.getColumnNumber?.()??void 0,enclosingLineNumber:d.getEnclosingLineNumber?.()??void 0,enclosingColumnNumber:d.getEnclosingColumnNumber?.()??void 0,source:`    at ${d.toString()}`})}return{frames:b,isTrusted:!1}})(b);let c=`${a.name||"Error"}: ${a.message||""}`;for(let a of b)c+=`
    at ${a.toString()}`;return c};try{b=String(a.stack)}finally{Error.prepareStackTrace=e}let f=d??(a=>{let b=-1;for(let c of dQ)if(-1!==(b=a.indexOf(c)))break;return{frames:dU(-1===b?a:a.slice(0,a.lastIndexOf(`
`,b))).slice(1),isTrusted:-1!==b}})(b);return dZ.set(a,f),f};var d1="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/",d2=new Uint8Array(64),d3=new Uint8Array(128);for(let a=0;a<d1.length;a++){let b=d1.charCodeAt(a);d2[a]=b,d3[b]=a}function d4(a,b){let c=0,d=0,e=0;do c|=(31&(e=d3[a.next()]))<<d,d+=5;while(32&e)let f=1&c;return c>>>=1,f&&(c=-0x80000000|-c),b+c}function d5(a,b){return!(a.pos>=b)&&44!==a.peek()}var d6=class{constructor(a){this.pos=0,this.buffer=a}next(){return this.buffer.charCodeAt(this.pos++)}peek(){return this.buffer.charCodeAt(this.pos)}indexOf(a){let{buffer:b,pos:c}=this,d=b.indexOf(a,c);return -1===d?b.length:d}};function d7(a){let{length:b}=a,c=new d6(a),d=[],e=0,f=0,g=0,h=0,i=0;do{let a=c.indexOf(";"),b=[],j=!0,k=0;for(e=0;c.pos<a;){let d;(e=d4(c,e))<k&&(j=!1),k=e,d5(c,a)?(f=d4(c,f),g=d4(c,g),h=d4(c,h),d=d5(c,a)?[e,f,g,h,i=d4(c,i)]:[e,f,g,h]):d=[e],b.push(d),c.pos++}j||b.sort(d8),d.push(b),c.pos=a+1}while(c.pos<=b)return d}function d8(a,b){return a[0]-b[0]}let d9=/^[a-zA-Z][a-zA-Z\d+\-.]*:/,ea=/^data:application\/json[^,]+base64,/,eb=/(?:\/\/[@#][ \t]+sourceMappingURL=([^\s'"]+?)[ \t]*$)|(?:\/\*[@#][ \t]+sourceMappingURL=([^*]+?)[ \t]*(?:\*\/)[ \t]*$)/,ec=new Map,ed=new Map,ee=(a,b,c,d,e)=>{if(c<0||c>=a.length)return null;let f=a[c];if(!f||0===f.length)return null;let g=null,h=0,i=f.length-1;for(;h<=i;){let a=h+i>>1;f[a][0]<=d?(g=f[a],h=a+1):i=a-1}if(!g||g.length<4)return null;let[,j,k,l]=g;if(void 0===j||void 0===k||void 0===l)return null;let m=b[j];return m?{columnNumber:l,fileName:m,lineNumber:k+1,isIgnoreListed:e?.has(j)??!1}:null},ef=a=>{let b=a.ignoreList??a.x_google_ignoreList;return Array.isArray(b)&&b.length>0?new Set(b):void 0},eg=a=>{if(!a)return!1;let b=a.trim();if(!b)return!1;let c=b.match(d9);if(!c)return!0;let d=c[0].toLowerCase();return"http:"===d||"https:"===d},eh=async(a,b=!0,c)=>await Promise.all(a.map(async a=>{if(!a.fileName)return a;let d=await (async(a,b=!0,c)=>{if(b&&ec.has(a))return ec.get(a)??null;let d=b?ed.get(a):void 0;if(d)return(await d).sourceMap;let e=(async(a,b=fetch)=>{if(!eg(a))return null;let c=await b(a);if(!c.ok)return null;let d=await c.text();if(!d)return null;let e=((a,b)=>{let c,d=b.length;for(;d>0&&!c;){let a=b.lastIndexOf(`
`,d-1)+1,e=b.slice(a,d).match(eb);e&&(c=e[1]||e[2]),d=a-1}if(!c)return null;let e=d9.test(c);if(!(ea.test(c)||e||c.startsWith("/"))){let b=a.split("/");b[b.length-1]=c,c=b.join("/")}return c})(a,d);if(!e||!eg(e)&&!ea.test(e))return null;let f=await b(e);if(!f.ok)return null;try{let a=await f.json();return"sections"in a?(a=>{let b=a.sections.map(({map:a,offset:b})=>({map:{...a,ignoredSourceIndices:ef(a),mappings:d7(a.mappings)},offset:b})),c=new Set;for(let a of b)for(let b of a.map.sources)c.add(b);return{file:a.file,mappings:[],names:[],sections:b,sourceRoot:void 0,sources:Array.from(c),sourcesContent:void 0,version:3}})(a):{file:a.file,ignoredSourceIndices:ef(a),mappings:d7(a.mappings),names:a.names,sourceRoot:a.sourceRoot,sources:a.sources,sourcesContent:a.sourcesContent,version:3}}catch{return null}})(a,c).then(a=>({sourceMap:a,isTransientFailure:!1}),()=>({sourceMap:null,isTransientFailure:!0}));b&&ed.set(a,e);let{sourceMap:f,isTransientFailure:g}=await e;return b&&(ed.delete(a),g||ec.set(a,f)),f})(a.fileName,b,c);if(!d||"number"!=typeof a.lineNumber||"number"!=typeof a.columnNumber)return a;let e=((a,b,c)=>{if(a.sections){let d=b-1,e=null;for(let b of a.sections)if(d>b.offset.line||d===b.offset.line&&c>=b.offset.column)e=b;else break;if(!e)return null;let f=d-e.offset.line,g=d===e.offset.line?c-e.offset.column:c;return ee(e.map.mappings,e.map.sources,f,g,e.map.ignoredSourceIndices)}return ee(a.mappings,a.sources,b-1,c,a.ignoredSourceIndices)})(d,a.lineNumber,a.columnNumber);return e?{...a,source:e.fileName&&a.source?a.source.replace(a.fileName,e.fileName):a.source,fileName:e.fileName,lineNumber:e.lineNumber,columnNumber:e.columnNumber,isIgnoreListed:e.isIgnoreListed,isSymbolicated:!0}:a})),ei=a=>a._debugStack instanceof Error&&"string"==typeof a._debugStack?.stack,ej=a=>"number"==typeof a.tag,ek=a=>a._debugOwner,el=a=>{let b=null;if(cI(a,c=>{if(c===a)return!1;let d=c._debugOwner;return(d===a||null!==a.alternate&&d===a.alternate)&&c._debugStack instanceof Error&&(b=c._debugStack,!0)}),!b)return null;let{frames:c,isTrusted:d}=d0(b);if(!d)return null;for(let a=c.length-1;a>=0;a--){let b=c[a];if(b.fileName)return{...b,lineNumber:b.enclosingLineNumber||b.lineNumber,columnNumber:b.enclosingColumnNumber||b.columnNumber}}return null},em=a=>{for(let b of cE){let c=b.currentDispatcherRef;c&&"object"==typeof c&&("H"in c?c.H=a:c.current=a)}},en=a=>`
    in ${a}`,eo=(a,b)=>{let c=en(a);return b&&(c+=` (at ${b})`),c},ep=!1,eq=new WeakMap,er=(a,b)=>{if(!a||ep)return"";let c=eq.get(a);if(void 0!==c)return c;let d=Error.prepareStackTrace;Error.prepareStackTrace=void 0,ep=!0;let e=(()=>{let a=cG();for(let b of[...Array.from(cE),...Array.from(a.renderers.values())]){let a=b.currentDispatcherRef;if(a&&"object"==typeof a)return"H"in a?a.H:a.current}return null})();em(null);let f=console.error,g=console.warn;console.error=()=>{},console.warn=()=>{};try{let c={DetermineComponentFrameRoot(){let c;try{if(b){let b=function(){throw Error()};if(Object.defineProperty(b.prototype,"props",{set:function(){throw Error()}}),"object"==typeof Reflect&&Reflect.construct){try{Reflect.construct(b,[])}catch(a){c=a}Reflect.construct(a,[],b)}else{try{b.call()}catch(a){c=a}a.call(b.prototype)}}else{try{throw Error()}catch(a){c=a}let b=a();b&&"function"==typeof b.catch&&b.catch(()=>{})}}catch(a){if(a instanceof Error&&c instanceof Error&&"string"==typeof a.stack)return[a.stack,c.stack]}return[null,null]}};c.DetermineComponentFrameRoot.displayName="DetermineComponentFrameRoot",Object.getOwnPropertyDescriptor(c.DetermineComponentFrameRoot,"name")?.configurable&&Object.defineProperty(c.DetermineComponentFrameRoot,"name",{value:"DetermineComponentFrameRoot"});let[d,e]=c.DetermineComponentFrameRoot();if(d&&e){let b=d.split(`
`),c=e.split(`
`),f=0,g=0;for(;f<b.length&&!b[f].includes("DetermineComponentFrameRoot");)f++;for(;g<c.length&&!c[g].includes("DetermineComponentFrameRoot");)g++;if(f===b.length||g===c.length)for(f=b.length-1,g=c.length-1;f>=1&&g>=0&&b[f]!==c[g];)g--;for(;f>=1&&g>=0;f--,g--)if(b[f]!==c[g]){if(1!==f||1!==g)do if(f--,--g<0||b[f]!==c[g]){let c=`
${b[f].replace(" at new "," at ")}`,d=cM(a);return d&&c.includes("<anonymous>")&&(c=c.replace("<anonymous>",d)),eq.set(a,c),c}while(f>=1&&g>=0)break}}}finally{ep=!1,Error.prepareStackTrace=d,em(e),console.error=f,console.warn=g}let h=a?cM(a):"",i=h?en(h):"";return eq.set(a,i),i},es=(a,b)=>{let c=a.tag,d="";switch(c){case 28:d=en("Activity");break;case 1:d=er(a.type,!0);break;case 11:d=er(a.type.render,!1);break;case 0:case 15:d=er(a.type,!1);break;case 5:case 26:case 27:d=en(a.type);break;case 16:d=en("Lazy");break;case 13:d=a.child!==b&&null!==b?en("Suspense Fallback"):en("Suspense");break;case 19:d=en("SuspenseList");break;case 30:d=en("ViewTransition");break;default:return""}return d},et=a=>{let b=Error.prepareStackTrace;Error.prepareStackTrace=void 0;let c=a;if(!c)return"";Error.prepareStackTrace=b,c.startsWith(`Error: react-stack-top-frame
`)&&(c=c.slice(29));let d=c.indexOf(`
`);-1!==d&&(c=c.slice(d+1));let e=Math.max(c.indexOf("react_stack_bottom_frame"),c.indexOf("react-stack-bottom-frame"));return(-1!==e&&(e=c.lastIndexOf(`
`,e)),-1===e)?"":c=c.slice(0,e)},eu=a=>!!(a.functionName&&a.fileName&&ew(a.fileName)),ev=(a,b)=>a.fileName===b.fileName&&a.lineNumber===b.lineNumber&&a.columnNumber===b.columnNumber,ew=a=>dK.some(b=>a.startsWith(b)),ex=a=>!a.isServer&&a.fileName&&ew(a.fileName)?{...a,isServer:!0}:a,ey=async(a,b=!0,c)=>{let d,e=(d=[],cI(a,a=>{if(!ei(a))return;let b="string"==typeof a.type?a.type:cM(a.type)||"<anonymous>";d.push({componentName:b,stackFrames:dU(et(a._debugStack?.stack))})},!0),d),f=dU((a=>{try{let b="",c=a,d=null;do{b+=es(c,d);let a=c._debugInfo;if(a&&Array.isArray(a))for(let c=a.length-1;c>=0;c--){let d=a[c];"string"==typeof d.name&&(b+=eo(d.name,d.env))}d=c,c=c.return}while(c)return b}catch(a){return a instanceof Error?`
Error generating stack: ${a.message}
${a.stack}`:""}})(a)),g=(a=>{let b=new Map;for(let c of a)for(let a of c.stackFrames){if(!eu(a))continue;let c=a.functionName,d=b.get(c)??[];d.some(b=>ev(b,a))||(d.push(a),b.set(c,d))}return b})(e),h=new Map;return eh(f.map(a=>a.source?.includes("(at Server)")||null!=a.source&&dP.test(a.source)?((a,b,c)=>{if(!a.functionName)return{...a,isServer:!0};let d=b.get(a.functionName);if(!d||0===d.length)return{...a,isServer:!0};let e=c.get(a.functionName)??0,f=d[e%d.length];return c.set(a.functionName,e+1),{...a,isServer:!0,fileName:f.fileName,lineNumber:f.lineNumber,columnNumber:f.columnNumber,source:a.source?.replace("(at Server)",`(${f.fileName}:${f.lineNumber}:${f.columnNumber})`)}})(a,g,h):a).filter((a,b,c)=>{if(0===b)return!0;let d=c[b-1];return a.functionName!==d.functionName}),b,c)},ez=a=>a.fileName?{fileName:a.fileName,lineNumber:a.lineNumber,columnNumber:a.columnNumber,functionName:a.functionName}:null,eA=a=>a.split("/").filter(Boolean).length,eB=a=>{if(!a||dL.some(b=>b===a))return"";let b=a,c=b.startsWith("http://")||b.startsWith("https://");if(c)try{b=new URL(b).pathname}catch{}if(c&&(b=(a=>{let b=a.indexOf("/",1);if(-1===b||1!==eA(a.slice(0,b)))return a;let c=a.slice(b);if(!dM.test(c)||2>eA(c))return a;let d=c.split("/").filter(Boolean)[0]??null;return!d||d.startsWith("@")||d.length>4?a:c})(b)),b.startsWith("about://React/")){let a=b.slice(14),c=a.indexOf("/"),d=a.indexOf(":");b=-1!==c&&(-1===d||c<d)?a.slice(c+1):a}let d=!0;for(;d;)for(let a of(d=!1,dJ))if(b.startsWith(a)){b=b.slice(a.length),"file:///"===a&&(b=`/${b.replace(/^\/+/,"")}`),d=!0;break}if(dI.test(b)){let a=b.match(dI);a&&(b=b.slice(a[0].length))}if(b.startsWith("//")){let a=b.indexOf("/",2);b=-1===a?"":b.slice(a)}let e=b.indexOf("?");if(-1!==e){let a=b.slice(e);dO.test(a)&&(b=b.slice(0,e))}return b},eC=Symbol.for("react.context"),eD=[],eE=null,eF=Error("Suspense Exception: This is not a real error! It's an implementation detail of `use` to interrupt the current render."),eG=()=>{let a=eE;return null!==a&&(eE=a.next),a},eH=a=>a._currentValue,eI=(a,b,c,d=null)=>{eD.push({displayName:d,primitive:a,stackError:Error(),value:b,dispatcherHookName:c})},eJ=a=>(b,c)=>{let d=eG();eG(),eG();let e=Error(),{value:f,error:g}=((a,b)=>{let c,d=null;if(null!==a){let b=a.memoizedState;if("object"==typeof b&&b&&"then"in b&&"function"==typeof b.then)switch(b.status){case"fulfilled":c=b.value;break;case"rejected":d=b.reason;break;default:d=eF,c=b}else c=b}else c=b;return{value:c,error:d}})(d,c);if(eD.push({displayName:null,primitive:a,stackError:e,value:f,dispatcherHookName:a}),null!==g)throw g;return[f,()=>{},!1]},eK=eJ("ActionState"),eL={readContext:eH,use:a=>{if("object"==typeof a&&a){if("function"==typeof a.then){switch(a.status){case"fulfilled":return eI("Promise",a.value,"Use"),a.value;case"rejected":throw a.reason}throw eI("Unresolved",a,"Use"),eF}if(a.$$typeof===eC&&"_currentValue"in a){let b=eH(a);return eI("Context (use)",b,"Use",a.displayName||"Context"),b}}throw Error("An unsupported type was passed to use(): "+String(a))},useCallback:a=>{let b=eG();return eI("Callback",null===b?a:b.memoizedState[0],"Callback"),a},useContext:a=>{let b=eH(a);return eI("Context",b,"Context",a.displayName||null),b},useEffect:a=>{eG(),eI("Effect",a,"Effect")},useImperativeHandle:a=>{let b;eG(),"object"==typeof a&&a&&"current"in a&&(b=a.current),eI("ImperativeHandle",b,"ImperativeHandle")},useLayoutEffect:a=>{eG(),eI("LayoutEffect",a,"LayoutEffect")},useInsertionEffect:a=>{eG(),eI("InsertionEffect",a,"InsertionEffect")},useMemo:a=>{let b=eG(),c=null===b?a():b.memoizedState[0];return eI("Memo",c,"Memo"),c},useReducer:(a,b,c)=>{let d=eG(),e=null===d?void 0===c?b:c(b):d.memoizedState;return eI("Reducer",e,"Reducer"),[e,()=>{}]},useRef:a=>{let b=eG(),c=null===b?{current:a}:b.memoizedState;return eI("Ref",c.current,"Ref"),c},useState:a=>{let b=eG(),c=null===b?"function"==typeof a?a():a:b.memoizedState;return eI("State",c,"State"),[c,()=>{}]},useDebugValue:(a,b)=>{eI("DebugValue","function"==typeof b?b(a):a,"DebugValue")},useDeferredValue:a=>{let b=eG(),c=null===b?a:b.memoizedState;return eI("DeferredValue",c,"DeferredValue"),c},useTransition:()=>{let a=eG();eG();let b=null!==a&&a.memoizedState;return eI("Transition",b,"Transition"),[b,()=>{}]},useSyncExternalStore:(a,b)=>{let c=eG();eG();let d=null===c?b():c.memoizedState;return eI("SyncExternalStore",d,"SyncExternalStore"),d},useId:()=>{let a=eG(),b=null===a?"":a.memoizedState;return eI("Id",b,"Id"),b},useHostTransitionStatus:()=>{let a=eH({_currentValue:null});return eI("HostTransitionStatus",a,"HostTransitionStatus"),a},useFormState:eJ("FormState"),useActionState:eK,useOptimistic:a=>{let b=eG(),c=null===b?a:b.memoizedState;return eI("Optimistic",c,"Optimistic"),[c,()=>{}]},useMemoCache:a=>[],useCacheRefresh:()=>{let a=eG();return eI("CacheRefresh",null===a?()=>{}:a.memoizedState,"CacheRefresh"),()=>{}},useEffectEvent:a=>(eG(),eI("EffectEvent",a,"EffectEvent"),a)};typeof Proxy>"u"||new Proxy(eL,{get(a,b){if(Object.prototype.hasOwnProperty.call(a,b))return a[b];let c=Error("Missing method in Dispatcher: "+b);throw c.name="ReactDebugToolsUnsupportedHookError",c}});let eM=a=>void 0!==a&&Number.isFinite(a)?Math.max(0,Math.floor(a)):3,eN=/^(?:\.\/)?\/?\([a-z][a-z0-9-]*\)\//,eO=a=>{let b=eB(a);return(b=b.replace(eN,"")).startsWith("./")&&(b=b.slice(2)),b},eP=a=>{try{return decodeURIComponent(a)}catch{return a}},eQ=/(?:^|[/\\])node_modules[/\\]/,eR=/[/\\]\.vite[/\\]deps[^/\\]*[/\\]/,eS=/\.[mc]?[jt]sx?$/i,eT=/^chunk-[A-Za-z0-9_-]+$/,eU=/[/\\]/,eV=/^(.+?)@v?\d/,eW=a=>a.split(eU).filter(Boolean),eX=a=>{let[b,c]=eW(a);return!b||b.startsWith(".")?null:b.startsWith("@")?c?`${b}/${c}`:null:b},eY=a=>{let b=eW(a)[0];if(!b)return null;let c=b.replace(eS,"");if(eT.test(c))return null;if(!c.startsWith("@"))return c;let d=c.indexOf("_");return -1===d?null:`${c.slice(0,d)}/${c.slice(d+1)}`},eZ=(a,b,c)=>{let d=a.split(b);return d.length>1?c(d[d.length-1]):null},e$=a=>a?.match(eV)?.[1]??null,e_=/^@[A-Za-z0-9][A-Za-z0-9._-]*$/,e0=/^[A-Za-z0-9][A-Za-z0-9._-]*$/,e1=new Set(["app","web","website","frontend","client","src"]),e2=new Set(["app","src","components","pages","features","modules","hooks","lib","utils","ui","shared","common","core","styles","assets"]),e3=a=>{let b;if(!a)return{origin:"unknown",packageName:null};let c=a?(a=>{let b;if(!a)return null;let c=eB(a);return c&&((eZ(b=eP(c),eR,eY)??eZ(b,eQ,eX))||(a=>{let b;try{b=new URL(a)}catch{return null}if(!b.hostname)return null;let c=eW(b.pathname).map(eP);for(let[a,b]of c.entries()){if(b.startsWith("@")){let d=e$(c[a+1]);if(d)return`${b}/${d}`;continue}let d=e$(b);if(d)return d}return null})(a))||null})(a)??(a=>{let b=(a=>{let b=a;for(;b.startsWith("../")||b.startsWith("./");)b=b.slice(b.startsWith("../")?3:2);return b})(eP(eB(a)));if(b.startsWith("/"))return null;let[c,d,...e]=eW(b);return!c||!d||0===e.length||!e_.test(c)||e2.has(c.slice(1))||!e0.test(d)||eS.test(d)||e1.has(d)?null:`${c}/${d}`})(a):null;return c?{origin:"package",packageName:c}:!(!(b=eB(a))||!dM.test(b)||dN.test(b))?{origin:"app",packageName:null}:{origin:"unknown",packageName:null}},e4=new Set(["role","name","aria-label","rel","href"]),e5=a=>{if(!/^[a-z-]{3,}$/i.test(a))return!1;for(let b of a.split(/-|[A-Z]/))if(b.length<=2||/[^aeiou]{4,}/i.test(b))return!1;return!0},e6=a=>{let b=a[0].name;for(let c=1;c<a.length;c++)b=`${a[c].name} > ${b}`;return b},e7=a=>{let b=0;for(let c of a)b+=c.penalty;return b},e8=(a,b)=>e7(a)-e7(b),e9=(a,b)=>{let c=a.parentNode;if(!c)return;let d=c.firstChild;if(!d)return;let e=0;for(;d&&(cr(d)&&(void 0===b||d.tagName.toLowerCase()===b)&&e++,d!==a);)d=d.nextSibling;return e},fa=(a,b)=>"html"===a?"html":`${a}:nth-of-type(${b})`,fb=(a,b)=>{let c=[],d=a.getAttribute("id"),e=a.tagName.toLowerCase();for(let b of(d&&e5(d)&&c.push({name:`#${CSS.escape(d)}`,penalty:0}),a.classList))e5(b)&&c.push({name:`.${CSS.escape(b)}`,penalty:1});for(let d of a.attributes)b(d.name,d.value)&&c.push({name:`[${CSS.escape(d.name)}="${CSS.escape(d.value)}"]`,penalty:2});c.push({name:e,penalty:5});let f=e9(a,e);void 0!==f&&c.push({name:fa(e,f),penalty:10});let g=e9(a);return void 0!==g&&c.push({name:"html"===e?"html":`${e}:nth-child(${g})`,penalty:50}),c},fc=(a,b=ck,c=[])=>{if(b<=0)return[];if(0===a.length)return[c];let d=[];for(let e of a[0]){let f=b-d.length;if(f<=0)break;d.push(...fc(a.slice(1),f,[...c,e]))}return d},fd=(a,b)=>1===b.querySelectorAll(e6(a)).length,fe=(a,b)=>{let c=a,d=[];for(;c&&c!==b;){let a=c.tagName.toLowerCase(),b=e9(c,a);if(void 0===b)return;d.push({name:fa(a,b),penalty:10}),c=c.parentElement}return fd(d,b)?d:void 0},ff=/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i,fg=/:r[a-z0-9]+:/i,fh=/_r_[a-z0-9]+_(?:$|-)/i,fi=/«r[a-z0-9]+»/i,fj=/^(?:downshift-\d+(?:-|$)|headlessui-[a-z-]+-\d+(?:-|$)|mui-\d+(?:-|$)|radix-\d+(?:-|$)|react-aria-\d+(?:-|$)|react-select-\d+(?:-|$))/i,fk=/^ember\d+$/i,fl=/^\d+$/,fm=a=>a.length>0&&a.length<=120&&!fg.test(a)&&!ff.test(a)&&!fh.test(a)&&!fi.test(a)&&!fj.test(a)&&!fk.test(a)&&!fl.test(a),fn=new Set(["data-testid","data-test-id","data-test","data-cy","data-qa","aria-label","href","src","role","name","title","alt"]),fo=new Set(["button","link","checkbox","radio","switch","tab","menuitem","option","textbox","combobox","slider","spinbutton"]),fp=a=>a.ownerDocument.body??a.ownerDocument.documentElement,fq=(a,b)=>fn.has(a)&&b.length>0&&b.length<=120&&("role"!==a||b.split(/\s+/).some(a=>fo.has(a))),fr=(a,b)=>{try{let c=a.getRootNode(),d=(c2(c)?c:a.ownerDocument).querySelectorAll(b);return 1===d.length&&d[0]===a}catch{return!1}},fs=a=>{let b=a.getAttribute("id"),c=null;if(b){let d=`#${CSS.escape(b)}`;if(fr(a,d)){if(fm(b))return{selector:d,isSemantic:!0};c=d}}for(let b of fn){let c=a.getAttribute(b);if(!c||!fq(b,c))continue;let d=`[${b}=${JSON.stringify(c)}]`;if(fr(a,d))return{selector:d,isSemantic:!0};let e=`${a.tagName.toLowerCase()}${d}`;if(fr(a,e))return{selector:e,isSemantic:!0}}return c?{selector:c,isSemantic:!1}:null},ft=a=>{let b=c0(a);if(b)return{selector:b.getSelector(),isSemantic:!0};let c=fs(a);if(!c?.isSemantic)return null;let d=a.getRootNode();if(c2(d)){let a=ft(d.host);return a?{selector:`${a.selector} >>> ${c.selector}`,isSemantic:!0}:null}let e=ct(a.ownerDocument.defaultView);if(!e)return c;let f=ft(e);return f?{selector:`${f.selector} >>iframe>> ${c.selector}`,isSemantic:!0}:null},fu=a=>{let b=c0(a);if(b)return{selector:b.getSelector(),isSemantic:!0};let c=(a=>{let b=fs(a);if(b)return b;try{let b=((a,b,c)=>{let d;if(a.nodeType!==Node.ELEMENT_NODE)throw new c4;if("html"===a.tagName.toLowerCase())return"html";let e=c2(d=a.getRootNode())?d:c8(b)?b:b.ownerDocument,f=Date.now(),g=[],h=a,i=0,j;for(;h&&h!==e&&!j;)if(g.push(fb(h,c)),h=h.parentElement,++i>=3){let b=fc(g);for(let c of(b.sort(e8),b)){if(Date.now()-f>200){let b=fe(a,e);if(!b)throw new c5(200);return e6(b)}if(fd(c,e)){j=c;break}}}if(!j&&i<3){let a=fc(g);for(let b of(a.sort(e8),a)){if(Date.now()-f>200)break;if(fd(b,e)){j=b;break}}}if(!j)throw new c6;return e6(j)})(a,fp(a),(a,b)=>{let c,d;return c=e4.has(a)||a.startsWith("data-")&&e5(a),d=e5(b)&&b.length<100||b.startsWith("#")&&e5(b.slice(1)),c&&d||fq(a,b)});if(b)return{selector:b,isSemantic:!1}}catch{}return{selector:(a=>{let b=[],c=a.getRootNode(),d=c2(c)?c:fp(a),e=a;for(;e;){let a=e.getAttribute("id");if(a){b.unshift(`#${CSS.escape(a)}`);break}let c=e.parentNode;if(!c){b.unshift(e.tagName.toLowerCase());break}let f=Array.from(c.children).indexOf(e)+1;if(b.unshift(`${e.tagName.toLowerCase()}:nth-child(${f})`),c===d){cr(d)&&b.unshift(d.tagName.toLowerCase());break}e=cr(c)?c:null}return b.join(" > ")})(a),isSemantic:!1}})(a),d=a.getRootNode();if(c2(d)){let a=fu(d.host);return{selector:`${a.selector} >>> ${c.selector}`,isSemantic:a.isSemantic&&c.isSemantic}}let e=ct(a.ownerDocument.defaultView);if(!e)return c;let f=fu(e);return{selector:`${f.selector} >>iframe>> ${c.selector}`,isSemantic:f.isSemantic&&c.isSemantic}},fv=[...Array.from(fn).filter(a=>"role"!==a).map(a=>`[${a}]`),...Array.from(fo).map(a=>`[role~="${a}"]`)].join(","),fw=a=>{let b=a.getAttribute("id");return!!(b&&fm(b)||a.matches(fv))},fx=a=>fw(a)||a.matches("button,input,select,textarea"),fy=a=>{let{body:b,documentElement:c}=a.ownerDocument;if(a===b||a===c)return!0;if(!b)return!1;let d=b.getElementsByTagName("*").length;return 0!==d&&a.getElementsByTagName("*").length/d>=.5},fz=(a,b)=>{let c=a.getRootNode(),d=a;for(;d;){let e=fx(d),f=e&&fy(d);if(e){if(f&&d!==a)return a;if(!b||b(d)||f||!fw(d)&&d===a)return d}let g=c9(d);d=g?.getRootNode()===c?g:null}return a},fA=[/\/assets\/[^/?#]+-[a-z0-9_-]{6,}\.(?:c|m)?js(?:[?#]|$)/,/\/_next\/static\/.*\.(?:c|m)?js(?:[?#]|$)/,/\/static\/chunks\/.*\.(?:c|m)?js(?:[?#]|$)/],fB=a=>{if(!a)return!1;let b=`/${eO(a)}`.toLowerCase();return fA.some(a=>a.test(b))},fC=(a=!1)=>{let b=new URL(document.baseURI);return Array.from(document.scripts).some(c=>{if(!c.src)return!1;try{let d=new URL(c.src,b);return(a||d.origin===b.origin)&&d.pathname.includes("/_next/static/")}catch{return!1}})},fD=a=>(a&&(b=void 0),b??="u">typeof document&&!!(document.getElementById("__NEXT_DATA__")||document.querySelector("nextjs-portal")||fC()||Array.from(document.scripts).some(a=>a.textContent?.includes("self.__next_f.push"))&&fC(!0))),fE=a=>a.map(a=>`
  in ${a}`).join(""),fF=["about://React/","rsc://React/"],fG=a=>fF.some(b=>a.startsWith(b)),fH=a=>{for(let b of fF){if(!a.startsWith(b))continue;let c=a.indexOf("/",b.length);if(-1===c)continue;let d=c+1,e=a.lastIndexOf("?");return eP(e>d?a.slice(d,e):a.slice(d))}return a},fI=a=>{if("object"!=typeof a||!a||!("status"in a)||"fulfilled"!==a.status||!("value"in a)||"object"!=typeof a.value||null===a.value||!("originalStackFrame"in a.value))return null;let b=a.value.originalStackFrame;return"object"==typeof b&&b&&"file"in b&&"string"==typeof b.file&&b.file&&(!("ignored"in b)||!b.ignored)?{file:b.file,line1:"line1"in b&&"number"==typeof b.line1?b.line1:null,column1:"column1"in b&&"number"==typeof b.column1?b.column1:null}:null},fJ=0,fK=[],fL=async(a,b,c=cj,d)=>{if(!await (d?.aborted?Promise.resolve(!1):fJ<3?(fJ+=1,Promise.resolve(!0)):new Promise(a=>{let b={abortSignal:d,resolve:a};d&&(b.handleAbort=()=>{let c=fK.indexOf(b);-1!==c&&(fK.splice(c,1),a(!1))},d.addEventListener("abort",b.handleAbort,{once:!0})),fK.push(b)})))return b;let e=new AbortController,f,g=new Promise(a=>{f=setTimeout(()=>{e.abort(),a(b)},c)}),h,i=new Promise(a=>{d&&(h=()=>{e.abort(),a(b)},d.aborted?h():d.addEventListener("abort",h,{once:!0}))});try{let b=a(e.signal);return b.catch(()=>{}),await Promise.race([b,g,i])}finally{clearTimeout(f),h&&d?.removeEventListener("abort",h),(()=>{let a=fK.shift();if(a){a.abortSignal&&a.handleAbort&&a.abortSignal.removeEventListener("abort",a.handleAbort),a.resolve(!0);return}--fJ})()}},fM=a=>a.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"),fN=(a,b)=>{if(a.length<=b)return a;let c=Math.max(0,b-3),d=a.slice(0,c),e=d.lastIndexOf("&");return`${e>d.lastIndexOf(";")?d.slice(0,e):d}...`.slice(0,b)},fO=a=>a.startsWith("data-react-grab-"),fP=a=>a.replace(/\s+/g," ").trim(),fQ=a=>!!("true"===a.getAttribute("aria-hidden")||a.hasAttribute("hidden"))||co.has(a.tagName.toLowerCase()),fR=(a,b,c)=>{if(a.nodeType===Node.TEXT_NODE){let d=fP(a.textContent??"");return d?(b.push(d),c-d.length):c}if(!cr(a)||fQ(a))return c;for(let d of a.childNodes)if((c=fR(d,b,c))<=0)break;return c},fS=(a,b,c)=>`${a}="${fN(fM(b).replace(/"/g,"&quot;").replace(/\r/g,"&#13;").replace(/\n/g,"&#10;").replace(/\t/g,"&#9;"),c)}"`,fT=a=>"class"===a||"className"===a||"style"===a,fU=a=>0===a.length?"":a.length<=2?a.map(a=>`<${c7(a)} ...>`).join(`
  `):`(${a.length} elements)`,fV=a=>{let b=c0(a);if(b)return b.getPreview();let c=c7(a),d=(a=>{let b=(a=>{let b=[];for(let c of cl){if(b.length>=8)break;let d=a.getAttribute(c);if(!d)continue;let e="class"===c?15:120;b.push(fS(c,d,e))}return b})(a).map(a=>` ${a}`),c=[],d=[];for(let{name:b,value:e}of a.attributes)fO(b)||cl.includes(b)||fT(b)||(cm.has(b)?c.push(e?` ${fS(b,e,120)}`:` ${b}`):e&&d.push(` ${fS(b,e,15)}`));return[...b,...c,...d].slice(0,8).join("")})(a),e=((a,b)=>{if(fQ(a))return"";let c=(a=>{let b=[];for(let c of a.childNodes){if(c.nodeType!==Node.TEXT_NODE)continue;let a=fP(c.textContent??"");a&&b.push(a)}return b.join(" ")})(a);if(!cn.has(b)||c&&0===a.children.length)return c;let d=[];return fR(a,d,100),d.join(" ")})(a,c),f=[],g=[],h=!1;for(let b of a.childNodes)b.nodeType!==Node.COMMENT_NODE&&(b.nodeType===Node.TEXT_NODE?b.textContent&&b.textContent.trim().length>0&&(h=!0):cr(b)&&(h?g.push(b):f.push(b)));let i=e.length>0&&cn.has(c),j="",k=fU(f);k&&!i&&(j+=`
  ${k}`),e&&(j+=`
  ${fN(fM(e),100)}`);let l=fU(g);return l&&!i&&(j+=`
  ${l}`),j.length>0?`<${c}${d}>${j}
</${c}>`:`<${c}${d} />`},fW=new Set(["_","$","motion.","styled.","chakra.","ark.","Primitive.","Slot."]),fX=new Set("AppRouter.AppRouterAnnouncer.AppDevOverlay.AppDevOverlayErrorBoundary.ClientPageRoot.ClientSegmentRoot.DevRootHTTPAccessFallbackBoundary.ErrorBoundary.ErrorBoundaryHandler.GracefulDegradeBoundary.HTTPAccessErrorFallback.HTTPAccessFallbackBoundary.HTTPAccessFallbackErrorBoundary.HandleRedirect.Head.HistoryUpdater.HotReload.InnerLayoutRouter.InnerScrollAndFocusHandler.InnerScrollAndFocusHandlerOld.InnerScrollAndMaybeFocusHandler.InnerScrollHandlerNew.LinkComponent.LoadableComponent.LoadingBoundary.LoadingBoundaryProvider.NotAllowedRootHTTPFallbackError.OfflineProvider.OuterLayoutRouter.RedirectBoundary.RedirectErrorBoundary.RenderFromTemplateContext.RenderValidationBoundaryAtThisLevel.ReplaySsrOnlyErrors.RootErrorBoundary.RootLevelDevOverlayElement.Router.ScrollAndFocusHandler.ScrollAndMaybeFocusHandler.SegmentBoundaryTrigger.SegmentBoundaryTriggerNode.SegmentStateProvider.SegmentTrieNode.SegmentViewNode.SegmentViewStateNode.ServerRoot.body.html".split(".")),fY=new Set(["<anonymous>","<unknown>","Anonymous","Unknown"]),fZ=new Set(["Suspense","Fragment","StrictMode","Profiler","SuspenseList"]),f$=new Set(["MotionDOMComponent","Slot","SlotClone"]),f_=[".Consumer",".Context",".Provider",".Slot",".SlotClone",".Slottable","ProviderProvider"],f0=(a,b=!1)=>{if(fY.has(a)||b&&fX.has(a)||fZ.has(a)||f$.has(a))return!0;for(let b of f_)if(a.endsWith(b))return!0;for(let b of fW)if(a.startsWith(b))return!0;return!1},f1=(a,b,c)=>{a.get(b)===c&&a.delete(b)},f2=(a,b)=>!(a.length<=1||f0(a,b)||a[0]!==a[0].toUpperCase()),f3=(a,b)=>a&&f2(a,b)?a:null,f4=a=>!(a=>{if(!a)return!1;let b=`/${eO(a)}/`.toLowerCase();return ci.some(a=>b.includes(a))})(a)&&!fB(a),f5=a=>{if(!cN())return a;let b=a;for(;b?.ownerDocument===a.ownerDocument;){if(c1(b))return b;if(b.parentElement){b=b.parentElement;continue}let a=b.getRootNode();b=c2(a)?a.host:null}return a},f6=a=>{let b=a.return?.child??null;for(;b;){if(b!==a&&null!==b.key)return!0;b=b.sibling}return!1},f7=new WeakMap,f8=new WeakMap,f9=a=>{let b,c,d,e,f=f5(a),g=c1(f);if(!g)return null;let h=cP(g);return{element:f,fiber:h,revision:(b=h.alternate,c=h._debugOwner,d=h._debugSource,e=h._debugStack,{matches:a=>(a===h||a===b||a.alternate===h)&&a._debugOwner===c&&a._debugSource===d&&a._debugStack===e})}},ga=(a,b)=>{let c=f9(a);return!!(c&&c.element===b.element&&b.revision.matches(c.fiber))},gb=a=>b=>fetch(b,{signal:a,priority:"high"}),gc=(a,b)=>{let c=fD(),d=(a,b)=>{let d=a[0]??null;return d?.fileName?{filePath:eO(d.fileName),lineNumber:d.lineNumber??null,columnNumber:d.columnNumber??null,componentName:f3(d.functionName,c),origin:b}:null},e=b.filter(a=>"app"===e3(a.fileName).origin),f=e.filter(a=>f4(a.fileName));return a?.origin==="app"&&f4(a.filePath)?a:d(f,"app")||(a?.origin!=="app"||fB(a.filePath)?d(e,"app")||(a?.origin==="app"||a?.origin==="package"?a:d(b.filter(a=>"package"===e3(a.fileName).origin),"package")):a)},gd=(a,b,c=()=>!0)=>{if(!cN())return[];let d=c1(a);if(!d)return[];let e=fD(),f=[];return cI(cP(d),a=>{if(f.length>=b)return!0;if(cH(a)){let b=cM(a.type);b&&((a,b=!1)=>!(!a||f0(a,b)))(b,e)&&c(b)&&f.push(b)}return!1},!0),f},ge=["/src/app/","/src/pages/","/app/","/pages/"],gf=(a,b)=>{let c=((a,b)=>{let c=eO(a);if(!b||!c.startsWith("/"))return c;for(let a of ge){let b=c.indexOf(a);if(-1!==b)return`/./${c.slice(b+1)}`}return c})(a.filePath,b),d=b&&a.lineNumber?`${c}:${a.lineNumber}${a.columnNumber?`:${a.columnNumber}`:""}`:c;return a.componentName?`
  in ${a.componentName} (at ${d})`:`
  in ${d}`},gg={isAppSource:!1,consumesBudget:!1},gh=(a,b,c,d)=>{let e=b.packageName,f="app"===b.origin?a.fileName:null;if(a.isServer&&!f&&(c||!a.functionName)){let a=e?`${e} at Server`:"at Server";return{text:`
  in ${c??"<anonymous>"} (${a})`,...gg}}return!f&&c?{text:e?`
  in ${c} (${e})`:`
  in ${c}`,...gg}:e?{text:`
  in ${e}`,...gg}:f?{text:gf({componentName:c,filePath:f,lineNumber:a.lineNumber??null,columnNumber:a.columnNumber??null},d),isAppSource:!0,consumesBudget:f4(f)}:null},gi=(a,b,c)=>{var d,e,f;let g,h,i=((a,b,c)=>{let d,e=c.stack??[],f=(d=gc(c.fiberSource,e),d?.origin==="app"?d:null),g=eM(b.maxLines),h=((a,b={},c=null)=>{let d=eM(b.maxLines),e=Math.max(d,20),f=fD(),g=[],h=new Set,i=null,j=!1,k=!1,l=!1,m=0,n=a=>{a&&h.add(a)};if(c){let a="app"===c.origin&&f4(c.filePath);k=a,a&&(m+=1),n(c.componentName),g.push(gf(c,f))}for(let b of a){if(!d||g.length>=e)break;let a=e3(b.fileName),h=f3(b.functionName,f),o=a.packageName?`${a.packageName}:${h??""}:${b.isServer?"server":"client"}`:null;if(o&&o===i)continue;if(!j&&h&&h===c?.componentName){j=!0;continue}let p=gh(b,a,h,f);null!==p&&(p.consumesBudget&&m>=d||p.text!==g[g.length-1]&&(p.isAppSource&&p.consumesBudget&&(k=!0),p.consumesBudget&&(m+=1,l=!0),n(h),g.push(p.text),i=o))}return{text:g.join(""),shouldAppendSelectorHint:!k,hasBudgetedStackFrame:l,renderedComponentNames:h,remainingHardLineCapacity:Math.max(0,e-g.length)}})(e,b,f);if(h.text)return h.hasBudgetedStackFrame?h:((a,b,c)=>{let d=Math.min(c,b.remainingHardLineCapacity);if(0===d)return b;let e=fD(),f=gd(f5(a),d,a=>f2(a,e)&&!b.renderedComponentNames.has(a));return 0===f.length?b:{...b,text:`${b.text}${fE(f)}`,remainingHardLineCapacity:b.remainingHardLineCapacity-f.length}})(a,h,g);let i=gd(f5(a),g),j=Math.max(g,20);return{text:fE(i),shouldAppendSelectorHint:!0,hasBudgetedStackFrame:!1,renderedComponentNames:new Set(i),remainingHardLineCapacity:Math.max(0,j-i.length)}})(a,b,c),j=f5(a),k=((a,b)=>{let c,d=(a=>{if(!cN())return null;let b=c1(f5(a)),c=b?cP(b):null,d=0;for(;c;){if(null!==c.key&&f6(c))return String(c.key);if(cH(c)&&2===(d+=1))break;c=c.return}return null})(a),e=null===d?"":`
  key: ${JSON.stringify(d.length>120?`${d.slice(0,120)}...`:d)}`,f=b.shouldAppendSelectorHint?fu(fz(a)):(a=>{if(c0(a))return ft(a);let b=null;return fz(a,a=>{let c=ft(a);return!!c&&(b=c,!0)}),b})(a),g=f&&(c=b.shouldAppendSelectorHint,c||f.isSemantic)?f.selector:null,h=g?`
  selector: ${g}`:"";return{selector:g,text:`${b.text}${e}${h}`}})(j,i);return{...(d=a,e=c,f=i,g=e.stack??[],h=gc(e.fiberSource,g),{componentName:gd(f5(d),1)[0]??null,fiber:e.fiber,source:h,stack:g,stackContext:f.text}),elementInfo:`${fV(j)}${k.text}`,selector:k.selector}},gj=new Map(["top","right","bottom","left"].flatMap(a=>[[`border-${a}-style`,a],[`border-${a}-color`,a]])),gk=null,gl=new Map,gm=(a,b)=>{let c=gj.get(a);if(!c)return!1;let d=b.getPropertyValue(`border-${c}-width`);return"0px"===d||"0"===d};var gn=a.i(270143),go=Object.defineProperty,gp=(a,b,c)=>{let d;return(d="symbol"!=typeof b?b+"":b)in a?go(a,d,{enumerable:!0,configurable:!0,writable:!0,value:c}):a[d]=c};Array.prototype.toSorted||Object.defineProperty(Array.prototype,"toSorted",{value:function(a){return[...this].sort(a)},writable:!0,configurable:!0});var gq="u">typeof window;function gr(a,b){return b-a}var gs=a=>{let b="",c=new Map;for(let b of a){let{forget:a,time:d,aggregatedCount:e,name:f}=b;c.has(e)||c.set(e,[]);let g=c.get(e);g&&g.push({name:f,forget:a,time:null!=d?d:0})}let d=Array.from(c.keys()).sort(gr),e=[],f=0;for(let a of d){let b=c.get(a);if(!b)continue;let d=function(a){let b=a[0].name,c=Math.min(4,a.length);for(let d=1;d<c;d++)b+=`, ${a[d].name}`;return b}(b),g=function(a){let b=a[0].time;for(let c=1,d=a.length;c<d;c++)b+=a[c].time;return b}(b),h=function(a){for(let b=0,c=a.length;b<c;b++)if(a[b].forget)return!0;return!1}(b);f+=g,b.length>4&&(d+="…"),a>1&&(d+=` \xd7 ${a}`),h&&(d=`✨${d}`),e.push(d)}return(b=e.join(", ")).length?(b.length>40&&(b=`${b.slice(0,40)}…`),f>=.01&&(b+=` (${Number(f.toFixed(2))}ms)`),b):null};function gt(a,b){return a===b||a!=a&&b!=b}var gu=()=>gq?(void 0===window.reactScanIdCounter&&(window.reactScanIdCounter=0),`${++window.reactScanIdCounter}`):"0",gv=a=>{let b=a.createOscillator(),c=a.createGain();b.connect(c),c.connect(a.destination);let d=[392,600],e=.3/d.length;d.forEach((c,d)=>{b.frequency.setValueAtTime(c,a.currentTime+d*e)}),b.type="sine",c.gain.setValueAtTime(.12,a.currentTime),c.gain.setTargetAtTime(0,a.currentTime+.21,.05),b.start(),b.stop(a.currentTime+.3)},gw=bW(({size:a=15,name:b,fill:c="currentColor",stroke:d="currentColor",className:e,externalURL:f="",style:g},h)=>{let i=Array.isArray(a)?a[0]:a,j=Array.isArray(a)?a[1]||a[0]:a,k=`${f}#${b}`;return ce("svg",{ref:h,width:`${i}px`,height:`${j}px`,fill:c,stroke:d,className:e,style:{...g,minWidth:`${i}px`,maxWidth:`${i}px`,minHeight:`${j}px`,maxHeight:`${j}px`},children:[ce("title",{children:b}),ce("use",{href:k})]})}),gx="react-scan-widget-settings-v2",gy="react-scan-widget-collapsed-v1",gz="react-scan-widget-last-view-v1",gA=(a=new Map,b=null,c)=>({nextPart:a,validators:b,classGroupId:c}),gB=[],gC=(a,b,c)=>{if(0==a.length-b)return c.classGroupId;let d=a[b],e=c.nextPart.get(d);if(e){let c=gC(a,b+1,e);if(c)return c}let f=c.validators;if(null===f)return;let g=0===b?a.join("-"):a.slice(b).join("-"),h=f.length;for(let a=0;a<h;a++){let b=f[a];if(b.validator(g))return b.classGroupId}},gD=(a,b)=>{let c=gA();for(let d in a)gE(a[d],c,d,b);return c},gE=(a,b,c,d)=>{let e=a.length;for(let f=0;f<e;f++)gF(a[f],b,c,d)},gF=(a,b,c,d)=>{"string"==typeof a?gG(a,b,c):"function"==typeof a?gH(a,b,c,d):gI(a,b,c,d)},gG=(a,b,c)=>{(""===a?b:gJ(b,a)).classGroupId=c},gH=(a,b,c,d)=>{gK(a)?gE(a(d),b,c,d):(null===b.validators&&(b.validators=[]),b.validators.push({classGroupId:c,validator:a}))},gI=(a,b,c,d)=>{let e=Object.entries(a),f=e.length;for(let a=0;a<f;a++){let[f,g]=e[a];gE(g,gJ(b,f),c,d)}},gJ=(a,b)=>{let c=a,d=b.split("-"),e=d.length;for(let a=0;a<e;a++){let b=d[a],e=c.nextPart.get(b);e||(e=gA(),c.nextPart.set(b,e)),c=e}return c},gK=a=>"isThemeGetter"in a&&!0===a.isThemeGetter,gL=[],gM=(a,b,c,d,e)=>({modifiers:a,hasImportantModifier:b,baseClassName:c,maybePostfixModifierPosition:d,isExternal:e}),gN=/\s+/,gO=a=>{let b;if("string"==typeof a)return a;let c="";for(let d=0;d<a.length;d++)a[d]&&(b=gO(a[d]))&&(c&&(c+=" "),c+=b);return c},gP=[],gQ=a=>{let b=b=>b[a]||gP;return b.isThemeGetter=!0,b},gR=/^\[(?:(\w[\w-]*):)?(.+)\]$/i,gS=/^\((?:(\w[\w-]*):)?(.+)\)$/i,gT=/^\d+(?:\.\d+)?\/\d+(?:\.\d+)?$/,gU=/^(\d+(\.\d+)?)?(xs|sm|md|lg|xl)$/,gV=/\d+(%|px|r?em|[sdl]?v([hwib]|min|max)|pt|pc|in|cm|mm|cap|ch|ex|r?lh|cq(w|h|i|b|min|max))|\b(calc|min|max|clamp)\(.+\)|^0$/,gW=/^(rgba?|hsla?|hwb|(ok)?(lab|lch)|color-mix)\(.+\)$/,gX=/^(inset_)?-?((\d+)?\.?(\d+)[a-z]+|0)_-?((\d+)?\.?(\d+)[a-z]+|0)/,gY=/^(url|image|image-set|cross-fade|element|(repeating-)?(linear|radial|conic)-gradient)\(.+\)$/,gZ=a=>gT.test(a),g$=a=>!!a&&!Number.isNaN(Number(a)),g_=a=>!!a&&Number.isInteger(Number(a)),g0=a=>a.endsWith("%")&&g$(a.slice(0,-1)),g1=a=>gU.test(a),g2=()=>!0,g3=a=>gV.test(a)&&!gW.test(a),g4=()=>!1,g5=a=>gX.test(a),g6=a=>gY.test(a),g7=a=>!g9(a)&&!hh(a),g8=a=>hp(a,ht,g4),g9=a=>gR.test(a),ha=a=>hp(a,hu,g3),hb=a=>hp(a,hv,g$),hc=a=>hp(a,hx,g2),hd=a=>hp(a,hw,g4),he=a=>hp(a,hr,g4),hf=a=>hp(a,hs,g6),hg=a=>hp(a,hy,g5),hh=a=>gS.test(a),hi=a=>hq(a,hu),hj=a=>hq(a,hw),hk=a=>hq(a,hr),hl=a=>hq(a,ht),hm=a=>hq(a,hs),hn=a=>hq(a,hy,!0),ho=a=>hq(a,hx,!0),hp=(a,b,c)=>{let d=gR.exec(a);return!!d&&(d[1]?b(d[1]):c(d[2]))},hq=(a,b,c=!1)=>{let d=gS.exec(a);return!!d&&(d[1]?b(d[1]):c)},hr=a=>"position"===a||"percentage"===a,hs=a=>"image"===a||"url"===a,ht=a=>"length"===a||"size"===a||"bg-size"===a,hu=a=>"length"===a,hv=a=>"number"===a,hw=a=>"family-name"===a,hx=a=>"number"===a||"weight"===a,hy=a=>"shadow"===a,hz=((a,...b)=>{let c,d,e,f,g=a=>{let b=d(a);if(b)return b;let f=((a,b)=>{let{parseClassName:c,getClassGroupId:d,getConflictingClassGroupIds:e,sortModifiers:f}=b,g=[],h=a.trim().split(gN),i="";for(let a=h.length-1;a>=0;a-=1){let b=h[a],{isExternal:j,modifiers:k,hasImportantModifier:l,baseClassName:m,maybePostfixModifierPosition:n}=c(b);if(j){i=b+(i.length>0?" "+i:i);continue}let o=!!n,p=d(o?m.substring(0,n):m);if(!p){if(!o||!(p=d(m))){i=b+(i.length>0?" "+i:i);continue}o=!1}let q=0===k.length?"":1===k.length?k[0]:f(k).join(":"),r=l?q+"!":q,s=r+p;if(g.indexOf(s)>-1)continue;g.push(s);let t=e(p,o);for(let a=0;a<t.length;++a){let b=t[a];g.push(r+b)}i=b+(i.length>0?" "+i:i)}return i})(a,c);return e(a,f),f};return f=h=>{var i;let j;return d=(c={cache:(a=>{if(a<1)return{get:()=>void 0,set:()=>{}};let b=0,c=Object.create(null),d=Object.create(null),e=(e,f)=>{c[e]=f,++b>a&&(b=0,d=c,c=Object.create(null))};return{get(a){let b=c[a];return void 0!==b?b:void 0!==(b=d[a])?(e(a,b),b):void 0},set(a,b){a in c?c[a]=b:e(a,b)}}})((i=b.reduce((a,b)=>b(a),a())).cacheSize),parseClassName:(a=>{let{prefix:b,experimentalParseClassName:c}=a,d=a=>{let b,c=[],d=0,e=0,f=0,g=a.length;for(let h=0;h<g;h++){let g=a[h];if(0===d&&0===e){if(":"===g){c.push(a.slice(f,h)),f=h+1;continue}if("/"===g){b=h;continue}}"["===g?d++:"]"===g?d--:"("===g?e++:")"===g&&e--}let h=0===c.length?a:a.slice(f),i=h,j=!1;return h.endsWith("!")?(i=h.slice(0,-1),j=!0):h.startsWith("!")&&(i=h.slice(1),j=!0),gM(c,j,i,b&&b>f?b-f:void 0)};if(b){let a=b+":",c=d;d=b=>b.startsWith(a)?c(b.slice(a.length)):gM(gL,!1,b,void 0,!0)}if(c){let a=d;d=b=>c({className:b,parseClassName:a})}return d})(i),sortModifiers:(j=new Map,i.orderSensitiveModifiers.forEach((a,b)=>{j.set(a,1e6+b)}),a=>{let b=[],c=[];for(let d=0;d<a.length;d++){let e=a[d],f="["===e[0],g=j.has(e);f||g?(c.length>0&&(c.sort(),b.push(...c),c=[]),b.push(e)):c.push(e)}return c.length>0&&(c.sort(),b.push(...c)),b}),...(a=>{let b=(a=>{let{theme:b,classGroups:c}=a;return gD(c,b)})(a),{conflictingClassGroups:c,conflictingClassGroupModifiers:d}=a;return{getClassGroupId:a=>{if(a.startsWith("[")&&a.endsWith("]")){var c;let b,d,e;return -1===(c=a).slice(1,-1).indexOf(":")?void 0:(d=(b=c.slice(1,-1)).indexOf(":"),(e=b.slice(0,d))?"arbitrary.."+e:void 0)}let d=a.split("-"),e=+(""===d[0]&&d.length>1);return gC(d,e,b)},getConflictingClassGroupIds:(a,b)=>{if(b){let b=d[a],e=c[a];if(b){if(e){let a=Array(e.length+b.length);for(let b=0;b<e.length;b++)a[b]=e[b];for(let c=0;c<b.length;c++)a[e.length+c]=b[c];return a}return b}return e||gB}return c[a]||gB}}})(i)}).cache.get,e=c.cache.set,f=g,g(h)},(...a)=>f(((...a)=>{let b,c,d=0,e="";for(;d<a.length;)(b=a[d++])&&(c=gO(b))&&(e&&(e+=" "),e+=c);return e})(...a))})(()=>{let a=gQ("color"),b=gQ("font"),c=gQ("text"),d=gQ("font-weight"),e=gQ("tracking"),f=gQ("leading"),g=gQ("breakpoint"),h=gQ("container"),i=gQ("spacing"),j=gQ("radius"),k=gQ("shadow"),l=gQ("inset-shadow"),m=gQ("text-shadow"),n=gQ("drop-shadow"),o=gQ("blur"),p=gQ("perspective"),q=gQ("aspect"),r=gQ("ease"),s=gQ("animate"),t=()=>["auto","avoid","all","avoid-page","page","left","right","column"],u=()=>["center","top","bottom","left","right","top-left","left-top","top-right","right-top","bottom-right","right-bottom","bottom-left","left-bottom"],v=()=>[...u(),hh,g9],w=()=>["auto","hidden","clip","visible","scroll"],x=()=>["auto","contain","none"],y=()=>[hh,g9,i],z=()=>[gZ,"full","auto",...y()],A=()=>[g_,"none","subgrid",hh,g9],B=()=>["auto",{span:["full",g_,hh,g9]},g_,hh,g9],C=()=>[g_,"auto",hh,g9],D=()=>["auto","min","max","fr",hh,g9],E=()=>["start","end","center","between","around","evenly","stretch","baseline","center-safe","end-safe"],F=()=>["start","end","center","stretch","center-safe","end-safe"],G=()=>["auto",...y()],H=()=>[gZ,"auto","full","dvw","dvh","lvw","lvh","svw","svh","min","max","fit",...y()],I=()=>[gZ,"screen","full","dvw","lvw","svw","min","max","fit",...y()],J=()=>[gZ,"screen","full","lh","dvh","lvh","svh","min","max","fit",...y()],K=()=>[a,hh,g9],L=()=>[...u(),hk,he,{position:[hh,g9]}],M=()=>["no-repeat",{repeat:["","x","y","space","round"]}],N=()=>["auto","cover","contain",hl,g8,{size:[hh,g9]}],O=()=>[g0,hi,ha],P=()=>["","none","full",j,hh,g9],Q=()=>["",g$,hi,ha],R=()=>["solid","dashed","dotted","double"],S=()=>["normal","multiply","screen","overlay","darken","lighten","color-dodge","color-burn","hard-light","soft-light","difference","exclusion","hue","saturation","color","luminosity"],T=()=>[g$,g0,hk,he],U=()=>["","none",o,hh,g9],V=()=>["none",g$,hh,g9],W=()=>["none",g$,hh,g9],X=()=>[g$,hh,g9],Y=()=>[gZ,"full",...y()];return{cacheSize:500,theme:{animate:["spin","ping","pulse","bounce"],aspect:["video"],blur:[g1],breakpoint:[g1],color:[g2],container:[g1],"drop-shadow":[g1],ease:["in","out","in-out"],font:[g7],"font-weight":["thin","extralight","light","normal","medium","semibold","bold","extrabold","black"],"inset-shadow":[g1],leading:["none","tight","snug","normal","relaxed","loose"],perspective:["dramatic","near","normal","midrange","distant","none"],radius:[g1],shadow:[g1],spacing:["px",g$],text:[g1],"text-shadow":[g1],tracking:["tighter","tight","normal","wide","wider","widest"]},classGroups:{aspect:[{aspect:["auto","square",gZ,g9,hh,q]}],container:["container"],columns:[{columns:[g$,g9,hh,h]}],"break-after":[{"break-after":t()}],"break-before":[{"break-before":t()}],"break-inside":[{"break-inside":["auto","avoid","avoid-page","avoid-column"]}],"box-decoration":[{"box-decoration":["slice","clone"]}],box:[{box:["border","content"]}],display:["block","inline-block","inline","flex","inline-flex","table","inline-table","table-caption","table-cell","table-column","table-column-group","table-footer-group","table-header-group","table-row-group","table-row","flow-root","grid","inline-grid","contents","list-item","hidden"],sr:["sr-only","not-sr-only"],float:[{float:["right","left","none","start","end"]}],clear:[{clear:["left","right","both","none","start","end"]}],isolation:["isolate","isolation-auto"],"object-fit":[{object:["contain","cover","fill","none","scale-down"]}],"object-position":[{object:v()}],overflow:[{overflow:w()}],"overflow-x":[{"overflow-x":w()}],"overflow-y":[{"overflow-y":w()}],overscroll:[{overscroll:x()}],"overscroll-x":[{"overscroll-x":x()}],"overscroll-y":[{"overscroll-y":x()}],position:["static","fixed","absolute","relative","sticky"],inset:[{inset:z()}],"inset-x":[{"inset-x":z()}],"inset-y":[{"inset-y":z()}],start:[{"inset-s":z(),start:z()}],end:[{"inset-e":z(),end:z()}],"inset-bs":[{"inset-bs":z()}],"inset-be":[{"inset-be":z()}],top:[{top:z()}],right:[{right:z()}],bottom:[{bottom:z()}],left:[{left:z()}],visibility:["visible","invisible","collapse"],z:[{z:[g_,"auto",hh,g9]}],basis:[{basis:[gZ,"full","auto",h,...y()]}],"flex-direction":[{flex:["row","row-reverse","col","col-reverse"]}],"flex-wrap":[{flex:["nowrap","wrap","wrap-reverse"]}],flex:[{flex:[g$,gZ,"auto","initial","none",g9]}],grow:[{grow:["",g$,hh,g9]}],shrink:[{shrink:["",g$,hh,g9]}],order:[{order:[g_,"first","last","none",hh,g9]}],"grid-cols":[{"grid-cols":A()}],"col-start-end":[{col:B()}],"col-start":[{"col-start":C()}],"col-end":[{"col-end":C()}],"grid-rows":[{"grid-rows":A()}],"row-start-end":[{row:B()}],"row-start":[{"row-start":C()}],"row-end":[{"row-end":C()}],"grid-flow":[{"grid-flow":["row","col","dense","row-dense","col-dense"]}],"auto-cols":[{"auto-cols":D()}],"auto-rows":[{"auto-rows":D()}],gap:[{gap:y()}],"gap-x":[{"gap-x":y()}],"gap-y":[{"gap-y":y()}],"justify-content":[{justify:[...E(),"normal"]}],"justify-items":[{"justify-items":[...F(),"normal"]}],"justify-self":[{"justify-self":["auto",...F()]}],"align-content":[{content:["normal",...E()]}],"align-items":[{items:[...F(),{baseline:["","last"]}]}],"align-self":[{self:["auto",...F(),{baseline:["","last"]}]}],"place-content":[{"place-content":E()}],"place-items":[{"place-items":[...F(),"baseline"]}],"place-self":[{"place-self":["auto",...F()]}],p:[{p:y()}],px:[{px:y()}],py:[{py:y()}],ps:[{ps:y()}],pe:[{pe:y()}],pbs:[{pbs:y()}],pbe:[{pbe:y()}],pt:[{pt:y()}],pr:[{pr:y()}],pb:[{pb:y()}],pl:[{pl:y()}],m:[{m:G()}],mx:[{mx:G()}],my:[{my:G()}],ms:[{ms:G()}],me:[{me:G()}],mbs:[{mbs:G()}],mbe:[{mbe:G()}],mt:[{mt:G()}],mr:[{mr:G()}],mb:[{mb:G()}],ml:[{ml:G()}],"space-x":[{"space-x":y()}],"space-x-reverse":["space-x-reverse"],"space-y":[{"space-y":y()}],"space-y-reverse":["space-y-reverse"],size:[{size:H()}],"inline-size":[{inline:["auto",...I()]}],"min-inline-size":[{"min-inline":["auto",...I()]}],"max-inline-size":[{"max-inline":["none",...I()]}],"block-size":[{block:["auto",...J()]}],"min-block-size":[{"min-block":["auto",...J()]}],"max-block-size":[{"max-block":["none",...J()]}],w:[{w:[h,"screen",...H()]}],"min-w":[{"min-w":[h,"screen","none",...H()]}],"max-w":[{"max-w":[h,"screen","none","prose",{screen:[g]},...H()]}],h:[{h:["screen","lh",...H()]}],"min-h":[{"min-h":["screen","lh","none",...H()]}],"max-h":[{"max-h":["screen","lh",...H()]}],"font-size":[{text:["base",c,hi,ha]}],"font-smoothing":["antialiased","subpixel-antialiased"],"font-style":["italic","not-italic"],"font-weight":[{font:[d,ho,hc]}],"font-stretch":[{"font-stretch":["ultra-condensed","extra-condensed","condensed","semi-condensed","normal","semi-expanded","expanded","extra-expanded","ultra-expanded",g0,g9]}],"font-family":[{font:[hj,hd,b]}],"font-features":[{"font-features":[g9]}],"fvn-normal":["normal-nums"],"fvn-ordinal":["ordinal"],"fvn-slashed-zero":["slashed-zero"],"fvn-figure":["lining-nums","oldstyle-nums"],"fvn-spacing":["proportional-nums","tabular-nums"],"fvn-fraction":["diagonal-fractions","stacked-fractions"],tracking:[{tracking:[e,hh,g9]}],"line-clamp":[{"line-clamp":[g$,"none",hh,hb]}],leading:[{leading:[f,...y()]}],"list-image":[{"list-image":["none",hh,g9]}],"list-style-position":[{list:["inside","outside"]}],"list-style-type":[{list:["disc","decimal","none",hh,g9]}],"text-alignment":[{text:["left","center","right","justify","start","end"]}],"placeholder-color":[{placeholder:K()}],"text-color":[{text:K()}],"text-decoration":["underline","overline","line-through","no-underline"],"text-decoration-style":[{decoration:[...R(),"wavy"]}],"text-decoration-thickness":[{decoration:[g$,"from-font","auto",hh,ha]}],"text-decoration-color":[{decoration:K()}],"underline-offset":[{"underline-offset":[g$,"auto",hh,g9]}],"text-transform":["uppercase","lowercase","capitalize","normal-case"],"text-overflow":["truncate","text-ellipsis","text-clip"],"text-wrap":[{text:["wrap","nowrap","balance","pretty"]}],indent:[{indent:y()}],"vertical-align":[{align:["baseline","top","middle","bottom","text-top","text-bottom","sub","super",hh,g9]}],whitespace:[{whitespace:["normal","nowrap","pre","pre-line","pre-wrap","break-spaces"]}],break:[{break:["normal","words","all","keep"]}],wrap:[{wrap:["break-word","anywhere","normal"]}],hyphens:[{hyphens:["none","manual","auto"]}],content:[{content:["none",hh,g9]}],"bg-attachment":[{bg:["fixed","local","scroll"]}],"bg-clip":[{"bg-clip":["border","padding","content","text"]}],"bg-origin":[{"bg-origin":["border","padding","content"]}],"bg-position":[{bg:L()}],"bg-repeat":[{bg:M()}],"bg-size":[{bg:N()}],"bg-image":[{bg:["none",{linear:[{to:["t","tr","r","br","b","bl","l","tl"]},g_,hh,g9],radial:["",hh,g9],conic:[g_,hh,g9]},hm,hf]}],"bg-color":[{bg:K()}],"gradient-from-pos":[{from:O()}],"gradient-via-pos":[{via:O()}],"gradient-to-pos":[{to:O()}],"gradient-from":[{from:K()}],"gradient-via":[{via:K()}],"gradient-to":[{to:K()}],rounded:[{rounded:P()}],"rounded-s":[{"rounded-s":P()}],"rounded-e":[{"rounded-e":P()}],"rounded-t":[{"rounded-t":P()}],"rounded-r":[{"rounded-r":P()}],"rounded-b":[{"rounded-b":P()}],"rounded-l":[{"rounded-l":P()}],"rounded-ss":[{"rounded-ss":P()}],"rounded-se":[{"rounded-se":P()}],"rounded-ee":[{"rounded-ee":P()}],"rounded-es":[{"rounded-es":P()}],"rounded-tl":[{"rounded-tl":P()}],"rounded-tr":[{"rounded-tr":P()}],"rounded-br":[{"rounded-br":P()}],"rounded-bl":[{"rounded-bl":P()}],"border-w":[{border:Q()}],"border-w-x":[{"border-x":Q()}],"border-w-y":[{"border-y":Q()}],"border-w-s":[{"border-s":Q()}],"border-w-e":[{"border-e":Q()}],"border-w-bs":[{"border-bs":Q()}],"border-w-be":[{"border-be":Q()}],"border-w-t":[{"border-t":Q()}],"border-w-r":[{"border-r":Q()}],"border-w-b":[{"border-b":Q()}],"border-w-l":[{"border-l":Q()}],"divide-x":[{"divide-x":Q()}],"divide-x-reverse":["divide-x-reverse"],"divide-y":[{"divide-y":Q()}],"divide-y-reverse":["divide-y-reverse"],"border-style":[{border:[...R(),"hidden","none"]}],"divide-style":[{divide:[...R(),"hidden","none"]}],"border-color":[{border:K()}],"border-color-x":[{"border-x":K()}],"border-color-y":[{"border-y":K()}],"border-color-s":[{"border-s":K()}],"border-color-e":[{"border-e":K()}],"border-color-bs":[{"border-bs":K()}],"border-color-be":[{"border-be":K()}],"border-color-t":[{"border-t":K()}],"border-color-r":[{"border-r":K()}],"border-color-b":[{"border-b":K()}],"border-color-l":[{"border-l":K()}],"divide-color":[{divide:K()}],"outline-style":[{outline:[...R(),"none","hidden"]}],"outline-offset":[{"outline-offset":[g$,hh,g9]}],"outline-w":[{outline:["",g$,hi,ha]}],"outline-color":[{outline:K()}],shadow:[{shadow:["","none",k,hn,hg]}],"shadow-color":[{shadow:K()}],"inset-shadow":[{"inset-shadow":["none",l,hn,hg]}],"inset-shadow-color":[{"inset-shadow":K()}],"ring-w":[{ring:Q()}],"ring-w-inset":["ring-inset"],"ring-color":[{ring:K()}],"ring-offset-w":[{"ring-offset":[g$,ha]}],"ring-offset-color":[{"ring-offset":K()}],"inset-ring-w":[{"inset-ring":Q()}],"inset-ring-color":[{"inset-ring":K()}],"text-shadow":[{"text-shadow":["none",m,hn,hg]}],"text-shadow-color":[{"text-shadow":K()}],opacity:[{opacity:[g$,hh,g9]}],"mix-blend":[{"mix-blend":[...S(),"plus-darker","plus-lighter"]}],"bg-blend":[{"bg-blend":S()}],"mask-clip":[{"mask-clip":["border","padding","content","fill","stroke","view"]},"mask-no-clip"],"mask-composite":[{mask:["add","subtract","intersect","exclude"]}],"mask-image-linear-pos":[{"mask-linear":[g$]}],"mask-image-linear-from-pos":[{"mask-linear-from":T()}],"mask-image-linear-to-pos":[{"mask-linear-to":T()}],"mask-image-linear-from-color":[{"mask-linear-from":K()}],"mask-image-linear-to-color":[{"mask-linear-to":K()}],"mask-image-t-from-pos":[{"mask-t-from":T()}],"mask-image-t-to-pos":[{"mask-t-to":T()}],"mask-image-t-from-color":[{"mask-t-from":K()}],"mask-image-t-to-color":[{"mask-t-to":K()}],"mask-image-r-from-pos":[{"mask-r-from":T()}],"mask-image-r-to-pos":[{"mask-r-to":T()}],"mask-image-r-from-color":[{"mask-r-from":K()}],"mask-image-r-to-color":[{"mask-r-to":K()}],"mask-image-b-from-pos":[{"mask-b-from":T()}],"mask-image-b-to-pos":[{"mask-b-to":T()}],"mask-image-b-from-color":[{"mask-b-from":K()}],"mask-image-b-to-color":[{"mask-b-to":K()}],"mask-image-l-from-pos":[{"mask-l-from":T()}],"mask-image-l-to-pos":[{"mask-l-to":T()}],"mask-image-l-from-color":[{"mask-l-from":K()}],"mask-image-l-to-color":[{"mask-l-to":K()}],"mask-image-x-from-pos":[{"mask-x-from":T()}],"mask-image-x-to-pos":[{"mask-x-to":T()}],"mask-image-x-from-color":[{"mask-x-from":K()}],"mask-image-x-to-color":[{"mask-x-to":K()}],"mask-image-y-from-pos":[{"mask-y-from":T()}],"mask-image-y-to-pos":[{"mask-y-to":T()}],"mask-image-y-from-color":[{"mask-y-from":K()}],"mask-image-y-to-color":[{"mask-y-to":K()}],"mask-image-radial":[{"mask-radial":[hh,g9]}],"mask-image-radial-from-pos":[{"mask-radial-from":T()}],"mask-image-radial-to-pos":[{"mask-radial-to":T()}],"mask-image-radial-from-color":[{"mask-radial-from":K()}],"mask-image-radial-to-color":[{"mask-radial-to":K()}],"mask-image-radial-shape":[{"mask-radial":["circle","ellipse"]}],"mask-image-radial-size":[{"mask-radial":[{closest:["side","corner"],farthest:["side","corner"]}]}],"mask-image-radial-pos":[{"mask-radial-at":u()}],"mask-image-conic-pos":[{"mask-conic":[g$]}],"mask-image-conic-from-pos":[{"mask-conic-from":T()}],"mask-image-conic-to-pos":[{"mask-conic-to":T()}],"mask-image-conic-from-color":[{"mask-conic-from":K()}],"mask-image-conic-to-color":[{"mask-conic-to":K()}],"mask-mode":[{mask:["alpha","luminance","match"]}],"mask-origin":[{"mask-origin":["border","padding","content","fill","stroke","view"]}],"mask-position":[{mask:L()}],"mask-repeat":[{mask:M()}],"mask-size":[{mask:N()}],"mask-type":[{"mask-type":["alpha","luminance"]}],"mask-image":[{mask:["none",hh,g9]}],filter:[{filter:["","none",hh,g9]}],blur:[{blur:U()}],brightness:[{brightness:[g$,hh,g9]}],contrast:[{contrast:[g$,hh,g9]}],"drop-shadow":[{"drop-shadow":["","none",n,hn,hg]}],"drop-shadow-color":[{"drop-shadow":K()}],grayscale:[{grayscale:["",g$,hh,g9]}],"hue-rotate":[{"hue-rotate":[g$,hh,g9]}],invert:[{invert:["",g$,hh,g9]}],saturate:[{saturate:[g$,hh,g9]}],sepia:[{sepia:["",g$,hh,g9]}],"backdrop-filter":[{"backdrop-filter":["","none",hh,g9]}],"backdrop-blur":[{"backdrop-blur":U()}],"backdrop-brightness":[{"backdrop-brightness":[g$,hh,g9]}],"backdrop-contrast":[{"backdrop-contrast":[g$,hh,g9]}],"backdrop-grayscale":[{"backdrop-grayscale":["",g$,hh,g9]}],"backdrop-hue-rotate":[{"backdrop-hue-rotate":[g$,hh,g9]}],"backdrop-invert":[{"backdrop-invert":["",g$,hh,g9]}],"backdrop-opacity":[{"backdrop-opacity":[g$,hh,g9]}],"backdrop-saturate":[{"backdrop-saturate":[g$,hh,g9]}],"backdrop-sepia":[{"backdrop-sepia":["",g$,hh,g9]}],"border-collapse":[{border:["collapse","separate"]}],"border-spacing":[{"border-spacing":y()}],"border-spacing-x":[{"border-spacing-x":y()}],"border-spacing-y":[{"border-spacing-y":y()}],"table-layout":[{table:["auto","fixed"]}],caption:[{caption:["top","bottom"]}],transition:[{transition:["","all","colors","opacity","shadow","transform","none",hh,g9]}],"transition-behavior":[{transition:["normal","discrete"]}],duration:[{duration:[g$,"initial",hh,g9]}],ease:[{ease:["linear","initial",r,hh,g9]}],delay:[{delay:[g$,hh,g9]}],animate:[{animate:["none",s,hh,g9]}],backface:[{backface:["hidden","visible"]}],perspective:[{perspective:[p,hh,g9]}],"perspective-origin":[{"perspective-origin":v()}],rotate:[{rotate:V()}],"rotate-x":[{"rotate-x":V()}],"rotate-y":[{"rotate-y":V()}],"rotate-z":[{"rotate-z":V()}],scale:[{scale:W()}],"scale-x":[{"scale-x":W()}],"scale-y":[{"scale-y":W()}],"scale-z":[{"scale-z":W()}],"scale-3d":["scale-3d"],skew:[{skew:X()}],"skew-x":[{"skew-x":X()}],"skew-y":[{"skew-y":X()}],transform:[{transform:[hh,g9,"","none","gpu","cpu"]}],"transform-origin":[{origin:v()}],"transform-style":[{transform:["3d","flat"]}],translate:[{translate:Y()}],"translate-x":[{"translate-x":Y()}],"translate-y":[{"translate-y":Y()}],"translate-z":[{"translate-z":Y()}],"translate-none":["translate-none"],accent:[{accent:K()}],appearance:[{appearance:["none","auto"]}],"caret-color":[{caret:K()}],"color-scheme":[{scheme:["normal","dark","light","light-dark","only-dark","only-light"]}],cursor:[{cursor:["auto","default","pointer","wait","text","move","help","not-allowed","none","context-menu","progress","cell","crosshair","vertical-text","alias","copy","no-drop","grab","grabbing","all-scroll","col-resize","row-resize","n-resize","e-resize","s-resize","w-resize","ne-resize","nw-resize","se-resize","sw-resize","ew-resize","ns-resize","nesw-resize","nwse-resize","zoom-in","zoom-out",hh,g9]}],"field-sizing":[{"field-sizing":["fixed","content"]}],"pointer-events":[{"pointer-events":["auto","none"]}],resize:[{resize:["none","","y","x"]}],"scroll-behavior":[{scroll:["auto","smooth"]}],"scroll-m":[{"scroll-m":y()}],"scroll-mx":[{"scroll-mx":y()}],"scroll-my":[{"scroll-my":y()}],"scroll-ms":[{"scroll-ms":y()}],"scroll-me":[{"scroll-me":y()}],"scroll-mbs":[{"scroll-mbs":y()}],"scroll-mbe":[{"scroll-mbe":y()}],"scroll-mt":[{"scroll-mt":y()}],"scroll-mr":[{"scroll-mr":y()}],"scroll-mb":[{"scroll-mb":y()}],"scroll-ml":[{"scroll-ml":y()}],"scroll-p":[{"scroll-p":y()}],"scroll-px":[{"scroll-px":y()}],"scroll-py":[{"scroll-py":y()}],"scroll-ps":[{"scroll-ps":y()}],"scroll-pe":[{"scroll-pe":y()}],"scroll-pbs":[{"scroll-pbs":y()}],"scroll-pbe":[{"scroll-pbe":y()}],"scroll-pt":[{"scroll-pt":y()}],"scroll-pr":[{"scroll-pr":y()}],"scroll-pb":[{"scroll-pb":y()}],"scroll-pl":[{"scroll-pl":y()}],"snap-align":[{snap:["start","end","center","align-none"]}],"snap-stop":[{snap:["normal","always"]}],"snap-type":[{snap:["none","x","y","both"]}],"snap-strictness":[{snap:["mandatory","proximity"]}],touch:[{touch:["auto","none","manipulation"]}],"touch-x":[{"touch-pan":["x","left","right"]}],"touch-y":[{"touch-pan":["y","up","down"]}],"touch-pz":["touch-pinch-zoom"],select:[{select:["none","text","all","auto"]}],"will-change":[{"will-change":["auto","scroll","contents","transform",hh,g9]}],fill:[{fill:["none",...K()]}],"stroke-w":[{stroke:[g$,hi,ha,hb]}],stroke:[{stroke:["none",...K()]}],"forced-color-adjust":[{"forced-color-adjust":["auto","none"]}]},conflictingClassGroups:{overflow:["overflow-x","overflow-y"],overscroll:["overscroll-x","overscroll-y"],inset:["inset-x","inset-y","inset-bs","inset-be","start","end","top","right","bottom","left"],"inset-x":["right","left"],"inset-y":["top","bottom"],flex:["basis","grow","shrink"],gap:["gap-x","gap-y"],p:["px","py","ps","pe","pbs","pbe","pt","pr","pb","pl"],px:["pr","pl"],py:["pt","pb"],m:["mx","my","ms","me","mbs","mbe","mt","mr","mb","ml"],mx:["mr","ml"],my:["mt","mb"],size:["w","h"],"font-size":["leading"],"fvn-normal":["fvn-ordinal","fvn-slashed-zero","fvn-figure","fvn-spacing","fvn-fraction"],"fvn-ordinal":["fvn-normal"],"fvn-slashed-zero":["fvn-normal"],"fvn-figure":["fvn-normal"],"fvn-spacing":["fvn-normal"],"fvn-fraction":["fvn-normal"],"line-clamp":["display","overflow"],rounded:["rounded-s","rounded-e","rounded-t","rounded-r","rounded-b","rounded-l","rounded-ss","rounded-se","rounded-ee","rounded-es","rounded-tl","rounded-tr","rounded-br","rounded-bl"],"rounded-s":["rounded-ss","rounded-es"],"rounded-e":["rounded-se","rounded-ee"],"rounded-t":["rounded-tl","rounded-tr"],"rounded-r":["rounded-tr","rounded-br"],"rounded-b":["rounded-br","rounded-bl"],"rounded-l":["rounded-tl","rounded-bl"],"border-spacing":["border-spacing-x","border-spacing-y"],"border-w":["border-w-x","border-w-y","border-w-s","border-w-e","border-w-bs","border-w-be","border-w-t","border-w-r","border-w-b","border-w-l"],"border-w-x":["border-w-r","border-w-l"],"border-w-y":["border-w-t","border-w-b"],"border-color":["border-color-x","border-color-y","border-color-s","border-color-e","border-color-bs","border-color-be","border-color-t","border-color-r","border-color-b","border-color-l"],"border-color-x":["border-color-r","border-color-l"],"border-color-y":["border-color-t","border-color-b"],translate:["translate-x","translate-y","translate-none"],"translate-none":["translate","translate-x","translate-y","translate-z"],"scroll-m":["scroll-mx","scroll-my","scroll-ms","scroll-me","scroll-mbs","scroll-mbe","scroll-mt","scroll-mr","scroll-mb","scroll-ml"],"scroll-mx":["scroll-mr","scroll-ml"],"scroll-my":["scroll-mt","scroll-mb"],"scroll-p":["scroll-px","scroll-py","scroll-ps","scroll-pe","scroll-pbs","scroll-pbe","scroll-pt","scroll-pr","scroll-pb","scroll-pl"],"scroll-px":["scroll-pr","scroll-pl"],"scroll-py":["scroll-pt","scroll-pb"],touch:["touch-x","touch-y","touch-pz"],"touch-x":["touch"],"touch-y":["touch"],"touch-pz":["touch"]},conflictingClassGroupModifiers:{"font-size":["leading"]},orderSensitiveModifiers:["*","**","after","backdrop","before","details-content","file","first-letter","first-line","marker","placeholder","selection"]}}),hA=(...a)=>hz(function(){for(var a,b,c=0,d="",e=arguments.length;c<e;c++)(a=arguments[c])&&(b=function a(b){var c,d,e="";if("string"==typeof b||"number"==typeof b)e+=b;else if("object"==typeof b)if(Array.isArray(b)){var f=b.length;for(c=0;c<f;c++)b[c]&&(d=a(b[c]))&&(e&&(e+=" "),e+=d)}else for(d in b)b[d]&&(e&&(e+=" "),e+=d);return e}(a))&&(d&&(d+=" "),d+=b);return d}(a));"u">typeof navigator&&navigator.userAgent.includes("Firefox");var hB=(a,b)=>{let c=0;return d=>{let e=Date.now();if(e-c>=b)return c=e,a(d)}},hC=a=>{if(!gq)return null;try{let b=localStorage.getItem(a);return b?JSON.parse(b):null}catch{return null}},hD=(a,b)=>{if(gq)try{window.localStorage.setItem(a,JSON.stringify(b))}catch{}},hE=a=>{if(gq)try{window.localStorage.removeItem(a)}catch{}},hF=a=>{if(!a)return{name:"Unknown",wrappers:[],wrapperTypes:[]};let{tag:b,type:c,elementType:d}=a,e=D(c),f=[],g=[];if(B(a)||15===b||14===b||(null==c?void 0:c.$$typeof)===Symbol.for("react.memo")||(null==d?void 0:d.$$typeof)===Symbol.for("react.memo")){let b=B(a);g.push({type:"memo",title:b?"This component has been auto-memoized by the React Compiler.":"Memoized component that skips re-renders if props are the same",compiler:b})}if(24===b&&g.push({type:"lazy",title:"Lazily loaded component that supports code splitting"}),13===b&&g.push({type:"suspense",title:"Component that can suspend while content is loading"}),12===b&&g.push({type:"profiler",title:"Component that measures rendering performance"}),"string"==typeof e){let a=/^(\w+)\((.*)\)$/,b=e;for(;a.test(b);){let c=b.match(a);if((null==c?void 0:c[1])&&(null==c?void 0:c[2]))f.unshift(c[1]),b=c[2];else break}e=b}return{name:e||"Unknown",wrappers:f,wrapperTypes:g}},hG=a=>"number"==typeof a&&Number.isFinite(a)&&a>=0,hH=a=>!!a&&"object"==typeof a&&!Array.isArray(a),hI=()=>{let a=lx.options.value.safeArea;if(hG(a))return{top:a,right:a,bottom:a,left:a};if(hH(a)){let b=a.top,c=a.right,d=a.bottom,e=a.left;return{top:hG(b)?b:24,right:hG(c)?c:24,bottom:hG(d)?d:24,left:hG(e)?e:24}}return{top:24,right:24,bottom:24,left:24}},hJ=bn(!1),hK=bn(null),hL=()=>({corner:"bottom-right",dimensions:{isFullWidth:!1,isFullHeight:!1,width:550,height:350,position:{x:24,y:24}},lastDimensions:{isFullWidth:!1,isFullHeight:!1,width:550,height:350,position:{x:24,y:24}},componentsTree:{width:240}});hL();var hM=bn((d=hL(),(e=hC(gx))?{corner:null!=(O=e.corner)?O:d.corner,dimensions:null!=(P=e.dimensions)?P:d.dimensions,lastDimensions:null!=(R=null!=(Q=e.lastDimensions)?Q:e.dimensions)?R:d.lastDimensions,componentsTree:null!=(S=e.componentsTree)?S:d.componentsTree}:(hD(gx,{corner:d.corner,dimensions:d.dimensions,lastDimensions:d.lastDimensions,componentsTree:d.componentsTree}),d))),hN=()=>{if(!gq)return;let{dimensions:a}=hM.value,{width:b,height:c,position:d}=a,e=hI();hM.value={...hM.value,dimensions:{isFullWidth:b>=window.innerWidth-e.left-e.right,isFullHeight:c>=window.innerHeight-e.top-e.bottom,width:b,height:c,position:d}}},hO=bn({view:"none"}),hP=hC(gy),hQ=bn(null!=hP?hP:null);function hR(){return!1}function hS(a){function b(b){return this.shouldComponentUpdate=hR,ar(a,b)}return b.displayName=`Memo(${a.displayName||a.name})`,b.prototype.isReactComponent=!0,b._forwarded=!0,b}var hT=new WeakMap,hU={activeFlashes:new Map,create(a){let b,c,d,e=a.querySelector(".react-scan-flash-overlay"),f=e instanceof HTMLElement?e:((b=document.createElement("div")).className="react-scan-flash-overlay",a.appendChild(b),c=(()=>{a.querySelector(".react-scan-flash-overlay")&&this.create(a)}).bind(null,a),document.addEventListener("scroll",c,{passive:!0,capture:!0}),d=()=>{document.removeEventListener("scroll",c,{capture:!0})},this.activeFlashes.set(a,{element:a,overlay:b,scrollCleanup:d}),b),g=hT.get(f);g&&(clearTimeout(g),hT.delete(f)),requestAnimationFrame(()=>{f.style.transition="none",f.style.opacity="0.9";let b=setTimeout(()=>{f.style.transition="opacity 150ms ease-out",f.style.opacity="0";let b=setTimeout(()=>{f.parentNode&&f.parentNode.removeChild(f);let b=this.activeFlashes.get(a);(null==b?void 0:b.scrollCleanup)&&b.scrollCleanup(),this.activeFlashes.delete(a),hT.delete(f)},150);hT.set(f,b)},300);hT.set(f,b)})},cleanup(a){let b=this.activeFlashes.get(a);if(b){let c=hT.get(b.overlay);c&&(clearTimeout(c),hT.delete(b.overlay)),b.overlay.parentNode&&b.overlay.parentNode.removeChild(b.overlay),b.scrollCleanup&&b.scrollCleanup(),this.activeFlashes.delete(a)}},cleanupAll(){for(let[,a]of this.activeFlashes)this.cleanup(a.element)}},hV={updates:[],currentFiber:null,totalUpdates:0,windowOffset:0,currentIndex:0,isViewingHistory:!1,latestFiber:null,isVisible:!1,playbackSpeed:1},hW=bn(hV),hX=bn(0),hY=[],hZ=null,h$=bn({query:"",matches:[],currentMatchIndex:-1}),h_=bn(!1),h0=(a,b=0,c=null)=>a.reduce((a,d,e)=>{var f,g;let h=d.element?(a=>{var b;let c=[],d=a;for(;d;){let a=d.elementType,e="function"==typeof a?a.displayName||a.name:"string"==typeof a?a:"Unknown",f=void 0!==d.index?`[${d.index}]`:"";c.unshift(`${e}${f}`),d=null!=(b=d.return)?b:null}return c.join("::")})(d.fiber):`${c}-${e}`,i=(null==(f=d.fiber)?void 0:f.type)?jh(d.fiber):void 0,j={...d,depth:b,nodeId:h,parentId:c,fiber:d.fiber,renderData:i};return a.push(j),(null==(g=d.children)?void 0:g.length)&&a.push(...h0(d.children,b+1,h)),a},[]),h1=["memo","forwardRef","lazy","suspense"],h2=a=>{let b=a.match(/\[(.*?)\]/);if(!b)return null;let c=[];for(let a of b[1].split(",")){let b=a.trim().toLowerCase();b&&c.push(b)}return c},h3=(a,b)=>{if(0===a.length)return!0;if(!b.length)return!1;for(let c of a){let a=!1;for(let d of b)if(d.type.toLowerCase().includes(c)){a=!0;break}if(!a)return!1}return!0},h4=a=>a>0?a<.1-Number.EPSILON?"< 0.1":a<1e3?Number(a.toFixed(1)).toString():`${(a/1e3).toFixed(1)}k`:"0",h5=({node:a,nodeIndex:b,hasChildren:c,isCollapsed:d,handleTreeNodeClick:e,handleTreeNodeToggle:f,searchValue:g})=>{var h,i,j;let k=a$(null),l=a$(null!=(i=null==(h=a.renderData)?void 0:h.renderCount)?i:0),{highlightedText:m,typeHighlight:n}=a_(()=>{let{query:b,matches:c}=g,d=c.some(b=>b.nodeId===a.nodeId),e=h2(b)||[],f=b?b.replace(/\[.*?\]/,"").trim():"";if(!b||!d)return{highlightedText:ce("span",{className:"truncate",children:a.label}),typeHighlight:!1};let h=!0;if(e.length>0)if(a.fiber){let{wrapperTypes:b}=hF(a.fiber);h=h3(e,b)}else h=!1;let i=ce("span",{className:"truncate",children:a.label});if(f)try{if(f.startsWith("/")&&f.endsWith("/")){let b=f.slice(1,-1),c=RegExp(`(${b})`,"i"),d=a.label.split(c);i=ce("span",{className:"tree-node-search-highlight",children:d.map((b,e)=>c.test(b)?ce("span",{className:hA("regex",{start:c.test(b)&&0===e,middle:c.test(b)&&e%2==1,end:c.test(b)&&e===d.length-1,"!ml-0":1===e}),children:b},`${a.nodeId}-${b}`):b)})}else{let b=a.label.toLowerCase(),c=f.toLowerCase(),d=b.indexOf(c);d>=0&&(i=ce("span",{className:"tree-node-search-highlight",children:[a.label.slice(0,d),ce("span",{className:"single",children:a.label.slice(d,d+f.length)}),a.label.slice(d+f.length)]}))}}catch{}return{highlightedText:i,typeHighlight:h&&e.length>0}},[a.label,a.nodeId,a.fiber,g]);aY(()=>{var b;let c=null==(b=a.renderData)?void 0:b.renderCount,d=k.current;d&&l.current&&c&&l.current!==c&&(d.classList.remove("count-flash"),d.offsetWidth,d.classList.add("count-flash"),l.current=c)},[null==(j=a.renderData)?void 0:j.renderCount]);let o=a_(()=>{if(!a.renderData)return null;let{selfTime:b,totalTime:c,renderCount:d}=a.renderData;return d?ce("span",{className:hA("flex items-center gap-x-0.5 ml-1.5","text-[10px] text-neutral-400"),children:ce("span",{ref:k,title:`Self time: ${h4(b)}ms
Total time: ${h4(c)}ms`,className:"count-badge",children:["×",d]})}):null},[a.renderData]),p=a_(()=>{if(!a.fiber)return null;let{wrapperTypes:b}=hF(a.fiber),c=b[0];return ce("span",{className:hA("flex items-center gap-x-1","text-[10px] text-neutral-400 tracking-wide","overflow-hidden"),children:[c&&ce(at,{children:[ce("span",{title:null==c?void 0:c.title,className:hA("rounded py-[1px] px-1","bg-neutral-700 text-neutral-300","truncate","memo"===c.type&&"bg-[#8e61e3] text-white",n&&"bg-yellow-300 text-black"),children:c.type},c.type),c.compiler&&ce("span",{className:"text-yellow-300 ml-1",children:"✨"})]}),b.length>1&&`\xd7${b.length}`,o]})},[a.fiber,n,o]);return ce("button",{type:"button",title:a.title,"data-index":b,className:hA("flex items-center gap-x-1","pl-1 pr-2","w-full h-7","text-left","rounded","cursor-pointer select-none"),onClick:e,children:[ce("button",{type:"button","data-index":b,onClick:f,className:hA("w-6 h-6 flex items-center justify-center","text-left"),children:c&&ce(gw,{name:"icon-chevron-right",size:12,className:hA("transition-transform",!d&&"rotate-90")})}),m,p]})},h6=()=>{let a=a$(null),b=a$(null),c=a$(null),d=a$(null),e=a$(null),f=a$(0),g=a$(!1),h=a$(!1),i=a$(null),[j,k]=aX([]),[l,m]=aX(new Set),[n,o]=aX(void 0),[p,q]=aX(h$.value),r=a_(()=>{let a=[],b=new Map(j.map(a=>[a.nodeId,a]));for(let c of j){let d=!0,e=c;for(;e.parentId;){let a=b.get(e.parentId);if(!a)break;if(l.has(a.nodeId)){d=!1;break}e=a}d&&a.push(c)}return a},[l,j]),{virtualItems:s,totalSize:t}=(a=>{let{count:b,getScrollElement:c,estimateSize:d,overscan:e=5}=a,[f,g]=aX(0),[h,i]=aX(0),j=a$(),k=a$(null),l=a$(null),m=d(),n=a0(a=>{var b,c;k.current&&i(null!=(c=null==(b=null==a?void 0:a[0])?void 0:b.contentRect.height)?c:k.current.getBoundingClientRect().height)},[]),o=a0(()=>{null!==l.current&&cancelAnimationFrame(l.current),l.current=requestAnimationFrame(()=>{n(),l.current=null})},[n]);aY(()=>{let a=c();if(!a)return;k.current=a;let b=()=>{k.current&&g(k.current.scrollTop)};n(),j.current||(j.current=new ResizeObserver(()=>{o()})),j.current.observe(a),a.addEventListener("scroll",b,{passive:!0});let d=new MutationObserver(o);return d.observe(a,{attributes:!0,childList:!0,subtree:!0}),()=>{a.removeEventListener("scroll",b),j.current&&j.current.disconnect(),d.disconnect(),null!==l.current&&cancelAnimationFrame(l.current)}},[c,n,o]);let p=a_(()=>{let a=Math.floor(f/m);return{start:Math.max(0,a-e),end:Math.min(b,a+Math.ceil(h/m)+e)}},[f,m,h,b,e]);return{virtualItems:a_(()=>{let a=[];for(let b=p.start;b<p.end;b++)a.push({key:b,index:b,start:b*m});return a},[p,m]),totalSize:b*m,scrollTop:f,containerHeight:h}})({count:r.length,getScrollElement:()=>a.current,estimateSize:()=>28,overscan:5}),u=a0(b=>{var c;g.current=!0,null==(c=d.current)||c.blur(),h_.value=!0;let{parentCompositeFiber:e}=iA(b);if(!e)return;lw.inspectState.value={kind:"focused",focusedDomElement:b,fiber:e};let f=r.findIndex(a=>a.element===b);if(-1!==f){o(f);let b=28*f,c=a.current;if(c){let a=c.clientHeight,d=c.scrollTop;(b<d||b+28>d+a)&&c.scrollTo({top:Math.max(0,b-a/2),behavior:"instant"})}}},[r]),v=a0(a=>{let b=Number(a.currentTarget.dataset.index);if(Number.isNaN(b))return;let c=r[b].element;c&&u(c)},[r,u]),w=a0(a=>{m(b=>{let c=new Set(b);return c.has(a)?c.delete(a):c.add(a),c})},[]),x=a0(a=>{a.stopPropagation();let b=Number(a.target.dataset.index);Number.isNaN(b)||w(r[b].nodeId)},[r,w]),y=a0(b=>{var d,e,f,g,h;null==(d=c.current)||d.classList.remove("!border-red-500");let i=[];if(!b){h$.value={query:b,matches:i,currentMatchIndex:-1};return}if(b.includes("[")&&!b.includes("]")&&b.length>b.indexOf("[")+1){null==(e=c.current)||e.classList.add("!border-red-500");return}let k=h2(b)||[];if(b.includes("[")&&!(a=>{if(0===a.length)return!1;for(let b of a){let a=!1;for(let c of h1)if(c.toLowerCase().includes(b)){a=!0;break}if(!a)return!1}return!0})(k)){null==(f=c.current)||f.classList.add("!border-red-500");return}let l=b.replace(/\[.*?\]/,"").trim(),m=/^\/.*\/$/.test(l),n=a=>!1;if(l.startsWith("/")&&!m&&l.length>1){null==(g=c.current)||g.classList.add("!border-red-500");return}if(m)try{let a=l.slice(1,-1),b=RegExp(a,"i");n=a=>b.test(a)}catch{null==(h=c.current)||h.classList.add("!border-red-500");return}else if(l){let a=l.toLowerCase();n=b=>b.toLowerCase().includes(a)}for(let a of j){let b=!0;if(l&&(b=n(a.label)),b&&k.length>0)if(a.fiber){let{wrapperTypes:c}=hF(a.fiber);b=h3(k,c)}else b=!1;b&&i.push(a)}if(h$.value={query:b,matches:i,currentMatchIndex:i.length>0?0:-1},i.length>0){let b=i[0],c=r.findIndex(a=>a.nodeId===b.nodeId);if(-1!==c){let b=a.current;if(b){let a=b.clientHeight;b.scrollTo({top:Math.max(0,28*c-a/2),behavior:"instant"})}}}},[j,r]),z=a0(a=>{let b=a.currentTarget;b&&y(b.value)},[y]),A=a0(b=>{let{matches:c,currentMatchIndex:d}=h$.value;if(0===c.length)return;let e="next"===b?(d+1)%c.length:(d-1+c.length)%c.length;h$.value={...h$.value,currentMatchIndex:e};let f=c[e],g=r.findIndex(a=>a.nodeId===f.nodeId);if(-1!==g){o(g);let b=28*g,c=a.current;if(c){let a=c.clientHeight;c.scrollTo({top:Math.max(0,b-a/2),behavior:"instant"})}}},[r]),B=a0(c=>{if(b.current&&(b.current.style.width=`${c}px`),a.current){a.current.style.width=`${c}px`;let b=((a,b)=>{if(b<=0)return 24;let c=Math.max(0,a-240);return c<24?0:Math.max(0,Math.min(24,Math.min(.3*c,24*b)/b))})(c,f.current);a.current.style.setProperty("--indentation-size",`${b}px`)}},[]),C=a0(a=>{if(!i.current)return;let b=Math.floor(hM.value.dimensions.width-120);i.current.classList.remove("cursor-ew-resize","cursor-w-resize","cursor-e-resize"),a<=240?i.current.classList.add("cursor-w-resize"):a>=b?i.current.classList.add("cursor-e-resize"):i.current.classList.add("cursor-ew-resize")},[]),D=a0(b=>{if(b.preventDefault(),b.stopPropagation(),!a.current)return;a.current.style.setProperty("pointer-events","none"),h.current=!0;let c=b.clientX,d=a.current.offsetWidth,e=Math.floor(hM.value.dimensions.width-120);C(d);let f=a=>{let b=d+(c-a.clientX);C(b),B(Math.min(e,Math.max(240,b)))},g=()=>{a.current&&(a.current.style.removeProperty("pointer-events"),document.removeEventListener("pointermove",f),document.removeEventListener("pointerup",g),hM.value={...hM.value,componentsTree:{...hM.value.componentsTree,width:a.current.offsetWidth}},hD(gx,hM.value),h.current=!1)};document.addEventListener("pointermove",f),document.addEventListener("pointerup",g)},[B,C]);aY(()=>{if(a.current)return C(a.current.offsetWidth),hM.subscribe(()=>{a.current&&C(a.current.offsetWidth)})},[C]);let E=a0(()=>{g.current=!1},[]);return aY(()=>{let b=!0,c=()=>{let c=e.current;if(!c)return;let d=(a=>{let b=new Map,c=[];for(let{element:c,name:d,fiber:e}of a){if(!c)continue;let a=d,{name:f,wrappers:g}=hF(e);f&&(a=g.length>0?`${g.join("(")}(${f})${")".repeat(g.length)}`:f),b.set(c,{label:f||d,title:a,children:[],element:c,fiber:e})}for(let{element:d,depth:e}of a){if(!d)continue;let a=b.get(d);if(a)if(0===e)c.push(a);else{let c=d.parentElement;for(;c;){let d=b.get(c);if(d){d.children=d.children||[],d.children.push(a);break}c=c.parentElement}}}return c})(iF());if(d.length>0){let e=h0(d);if(f.current=e.reduce((a,b)=>Math.max(a,b.depth),0),B(hM.value.componentsTree.width),k(e),b){b=!1;let d=e.findIndex(a=>a.element===c);if(-1!==d){let b=28*d,c=a.current;c&&setTimeout(()=>{c.scrollTo({top:b,behavior:"instant"})},96)}}}},d=lw.inspectState.subscribe(a=>{"focused"===a.kind&&(h_.value||(y(""),e.current=a.focusedDomElement,c()))}),g=0,i=hX.subscribe(()=>{"focused"===lw.inspectState.value.kind&&(cancelAnimationFrame(g),h.current||(g=requestAnimationFrame(()=>{h_.value=!1,c()})))});return()=>{d(),i(),h$.value={query:"",matches:[],currentMatchIndex:-1}}},[]),aY(()=>{let a=a=>{if(g.current&&n)switch(a.key){case"ArrowUp":if(a.preventDefault(),a.stopPropagation(),n>0){let a=r[n-1];(null==a?void 0:a.element)&&u(a.element)}return;case"ArrowDown":if(a.preventDefault(),a.stopPropagation(),n<r.length-1){let a=r[n+1];(null==a?void 0:a.element)&&u(a.element)}return;case"ArrowLeft":case"ArrowRight":{a.preventDefault(),a.stopPropagation();let b=r[n];(null==b?void 0:b.nodeId)&&w(b.nodeId);return}}};return document.addEventListener("keydown",a),()=>{document.removeEventListener("keydown",a)}},[n,r,u,w]),aY(()=>h$.subscribe(q),[]),aY(()=>hM.subscribe(a=>{var c;null==(c=b.current)||c.style.setProperty("transition","width 0.1s"),B(a.componentsTree.width),setTimeout(()=>{var a;null==(a=b.current)||a.style.removeProperty("transition")},500)}),[]),ce("div",{className:"react-scan-components-tree flex",children:[ce("div",{ref:i,onPointerDown:D,className:"relative resize-v-line",children:ce("span",{children:ce(gw,{name:"icon-ellipsis",size:18})})}),ce("div",{ref:b,className:"flex flex-col h-full",children:[ce("div",{className:"p-2 border-b border-[#1e1e1e]",children:ce("div",{ref:c,title:`Search components by:

• Name (e.g., "Button") — Case insensitive, matches any part

• Regular Expression (e.g., "/^Button/") — Use forward slashes

• Wrapper Type (e.g., "[memo,forwardRef]"):
   - Available types: memo, forwardRef, lazy, suspense
   - Matches any part of type name (e.g., "mo" matches "memo")
   - Use commas for multiple types

• Combined Search:
   - Mix name/regex with type: "button [for]"
   - Will match components satisfying both conditions

• Navigation:
   - Enter → Next match
   - Shift + Enter → Previous match
   - Cmd/Ctrl + Enter → Select and focus match
`,className:hA("relative","flex items-center gap-x-1 px-2","rounded","border border-transparent","focus-within:border-[#454545]","bg-[#1e1e1e] text-neutral-300","transition-colors","whitespace-nowrap","overflow-hidden"),children:[ce(gw,{name:"icon-search",size:12,className:" text-neutral-500"}),ce("div",{className:"relative flex-1 h-7 overflow-hidden",children:ce("input",{ref:d,type:"text",value:h$.value.query,onClick:a=>{a.stopPropagation(),a.currentTarget.focus()},onPointerDown:a=>{a.stopPropagation()},onKeyDown:a=>{"Escape"===a.key&&a.currentTarget.blur(),h$.value.matches.length&&("Enter"===a.key&&a.shiftKey?A("prev"):"Enter"===a.key&&(a.metaKey||a.ctrlKey?(a.preventDefault(),a.stopPropagation(),u(h$.value.matches[h$.value.currentMatchIndex].element),a.currentTarget.focus()):A("next")))},onChange:z,className:"absolute inset-y-0 inset-x-1",placeholder:"Component name, /regex/, or [type]"})}),h$.value.query?ce(at,{children:[ce("span",{className:"flex items-center gap-x-0.5 text-xs text-neutral-500",children:[h$.value.currentMatchIndex+1,"|",h$.value.matches.length]}),!!h$.value.matches.length&&ce(at,{children:[ce("button",{type:"button",onClick:a=>{a.stopPropagation(),A("prev")},className:"button rounded w-4 h-4 flex items-center justify-center text-neutral-400 hover:text-neutral-300",children:ce(gw,{name:"icon-chevron-right",className:"-rotate-90",size:12})}),ce("button",{type:"button",onClick:a=>{a.stopPropagation(),A("next")},className:"button rounded w-4 h-4 flex items-center justify-center text-neutral-400 hover:text-neutral-300",children:ce(gw,{name:"icon-chevron-right",className:"rotate-90",size:12})})]}),ce("button",{type:"button",onClick:a=>{a.stopPropagation(),y("")},className:"button rounded w-4 h-4 flex items-center justify-center text-neutral-400 hover:text-neutral-300",children:ce(gw,{name:"icon-close",size:12})})]}):!!j.length&&ce("span",{className:"text-xs text-neutral-500",children:j.length})]})}),ce("div",{className:"flex-1 overflow-hidden",children:ce("div",{ref:a,onPointerLeave:E,className:"tree h-full overflow-auto will-change-transform",children:ce("div",{className:"relative w-full",style:{height:t},children:s.map(a=>{var b;let c=r[a.index];if(!c)return null;let d="focused"===lw.inspectState.value.kind&&c.element===lw.inspectState.value.focusedDomElement,e=a.index===n;return ce("div",{className:hA("absolute left-0 w-full overflow-hidden","text-neutral-400 hover:text-neutral-300","bg-transparent hover:bg-[#5f3f9a]/20",(d||e)&&"text-neutral-300 bg-[#5f3f9a]/40 hover:bg-[#5f3f9a]/40"),style:{top:a.start,height:28},children:ce("div",{className:"w-full h-full",style:{paddingLeft:`calc(${c.depth} * var(--indentation-size))`},children:ce(h5,{node:c,nodeIndex:a.index,hasChildren:!!(null==(b=c.children)?void 0:b.length),isCollapsed:l.has(c.nodeId),handleTreeNodeClick:v,handleTreeNodeToggle:x,searchValue:p})})},c.nodeId)})})})})]})]})},h7=bT(({text:a,children:b,onCopy:c,className:d,iconSize:e=14})=>{let[f,g]=aX(!1);aY(()=>{if(f){let a=setTimeout(()=>g(!1),600);return()=>{clearTimeout(a)}}},[f]);let h=a0(b=>{b.preventDefault(),b.stopPropagation(),navigator.clipboard.writeText(a).then(()=>{g(!0),null==c||c(!0,a)},()=>{null==c||c(!1,a)})},[a,c]),i=ce("button",{onClick:h,type:"button",className:hA("z-10","flex items-center justify-center","hover:text-dev-pink-400","transition-colors duration-200 ease-in-out","cursor-pointer",`size-[${e}px]`,d),children:ce(gw,{name:`icon-${f?"check":"copy"}`,size:[e],className:hA(f&&"text-green-500")})});return b?b({ClipboardIcon:i,onClick:h}):i}),h8=({length:a,expanded:b,onToggle:c,isNegative:d})=>ce("div",{className:"flex items-center gap-1",children:[ce("button",{type:"button",onClick:c,className:"flex items-center p-0 opacity-50",children:ce(gw,{name:"icon-chevron-right",size:12,className:hA("transition-[color,transform]",d?"text-[#f87171]":"text-[#4ade80]",b&&"rotate-90")})}),ce("span",{children:["Array(",a,")"]})]}),h9=({value:a,path:b,isNegative:c})=>{let[d,e]=aX(!1);if(null===a||"object"!=typeof a||a instanceof Date)return ce("div",{className:"flex items-center gap-1",children:[ce("span",{className:"text-gray-500",children:[b,":"]}),ce("span",{className:"truncate",children:iK(a)})]});let f=Object.entries(a);return ce("div",{className:"flex flex-col",children:[ce("div",{className:"flex items-center gap-1",children:[ce("button",{type:"button",onClick:()=>e(!d),className:"flex items-center p-0 opacity-50",children:ce(gw,{name:"icon-chevron-right",size:12,className:hA("transition-[color,transform]",c?"text-[#f87171]":"text-[#4ade80]",d&&"rotate-90")})}),ce("span",{className:"text-gray-500",children:[b,":"]}),!d&&ce("span",{className:"truncate",children:a instanceof Date?iK(a):`{${Object.keys(a).join(", ")}}`})]}),d&&ce("div",{className:"pl-5 border-l border-[#333] mt-0.5 ml-1 flex flex-col gap-0.5",children:f.map(([a,b])=>ce(h9,{value:b,path:a,isNegative:c},a))})]})},ia=({value:a,expanded:b,onToggle:c,isNegative:d})=>{let{value:e,error:f}=iL(a);return f?ce("span",{className:"text-gray-500 font-italic",children:f}):null===e||"object"!=typeof e||e instanceof Promise?ce("span",{children:iK(e)}):Array.isArray(e)?ce("div",{className:"flex flex-col gap-1 relative",children:[ce(h8,{length:e.length,expanded:b,onToggle:c,isNegative:d}),b&&ce("div",{className:"pl-2 border-l border-[#333] mt-0.5 ml-1 flex flex-col gap-0.5",children:e.map((a,b)=>ce(h9,{value:a,path:b.toString(),isNegative:d},b.toString()))}),ce(h7,{text:iG(e),className:"absolute top-0.5 right-0.5 opacity-0 transition-opacity group-hover:opacity-100 self-end",children:({ClipboardIcon:a})=>ce(at,{children:a})})]}):ce("div",{className:"flex items-start gap-1 relative",children:[ce("button",{type:"button",onClick:c,className:hA("flex items-center","p-0 mt-0.5 mr-1","opacity-50"),children:ce(gw,{name:"icon-chevron-right",size:12,className:hA("transition-[color,transform]",d?"text-[#f87171]":"text-[#4ade80]",b&&"rotate-90")})}),ce("div",{className:"flex-1",children:b?ce("div",{className:"pl-2 border-l border-[#333] mt-0.5 ml-1 flex flex-col gap-0.5",children:Object.entries(e).map(([a,b])=>ce(h9,{value:b,path:a,isNegative:d},a))}):ce("span",{children:iK(e)})}),ce(h7,{text:iG(e),className:"absolute top-0.5 right-0.5 opacity-0 transition-opacity group-hover:opacity-100 self-end",children:({ClipboardIcon:a})=>ce(at,{children:a})})]})};bn({fiber:null,fiberProps:{current:[],changes:new Set},fiberState:{current:[],changes:new Set},fiberContext:{current:[],changes:new Set}});var ib=a=>{switch(a.kind){case"initialized":return a.changes.currentValue;case"partially-initialized":return a.value}},ic=(a,b)=>{for(let c of a){let a=b.get(c.name);if(a){b.set(a.name,{count:a.count+1,currentValue:c.value,id:a.name,lastUpdated:Date.now(),name:a.name,previousValue:c.prevValue});continue}b.set(c.name,{count:1,currentValue:c.value,id:c.name,lastUpdated:Date.now(),name:c.name,previousValue:c.prevValue})}},id=(a,b)=>{let c=new Map;return a.forEach((a,b)=>{c.set(b,a)}),b.forEach((a,b)=>{let d=c.get(b);d?c.set(b,{count:d.count+a.count,currentValue:a.currentValue,id:a.id,lastUpdated:a.lastUpdated,name:a.name,previousValue:a.previousValue}):c.set(b,a)}),c},ie=a=>Array.from(a.propsChanges.values()).reduce((a,b)=>a+b.count,0)+Array.from(a.stateChanges.values()).reduce((a,b)=>a+b.count,0)+Array.from(a.contextChanges.values()).filter(a=>"initialized"===a.kind).reduce((a,b)=>a+b.changes.count,0),ig=bT(()=>{let[a,b]=aX(!0),c=(()=>{let a=a$({queue:[]}),[b,c]=aX({propsChanges:new Map,stateChanges:new Map,contextChanges:new Map}),d="focused"===lw.inspectState.value.kind?lw.inspectState.value.fiber:null,e=d?H(d):null;return aY(()=>{let b=setInterval(()=>{0!==a.current.queue.length&&(c(b=>{var c;let d,e,f=(c=a.current.queue,d={contextChanges:new Map,propsChanges:new Map,stateChanges:new Map},c.forEach(a=>{for(let b of a.contextChanges){let a=d.contextChanges.get(b.contextType);if(a){if(gt(ib(a),b.value))continue;if("partially-initialized"===a.kind){d.contextChanges.set(b.contextType,{kind:"initialized",changes:{count:1,currentValue:b.value,id:b.contextType.toString(),lastUpdated:Date.now(),name:b.name,previousValue:a.value}});continue}d.contextChanges.set(b.contextType,{kind:"initialized",changes:{count:a.changes.count+1,currentValue:b.value,id:b.contextType.toString(),lastUpdated:Date.now(),name:b.name,previousValue:a.changes.currentValue}});continue}d.contextChanges.set(b.contextType,{kind:"partially-initialized",id:b.contextType.toString(),lastUpdated:Date.now(),name:b.name,value:b.value})}ic(a.stateChanges,d.stateChanges),ic(a.propsChanges,d.propsChanges)}),d),g=(e=new Map,b.contextChanges.forEach((a,b)=>{e.set(b,a)}),f.contextChanges.forEach((a,b)=>{let c=e.get(b);if(!c)return void e.set(b,a);if(ib(a)!==ib(c))switch(c.kind){case"initialized":switch(a.kind){case"initialized":return void e.set(b,{kind:"initialized",changes:{...a.changes,count:a.changes.count+c.changes.count+1,currentValue:a.changes.currentValue,previousValue:a.changes.previousValue}});case"partially-initialized":return void e.set(b,{kind:"initialized",changes:{count:c.changes.count+1,currentValue:a.value,id:a.id,lastUpdated:a.lastUpdated,name:a.name,previousValue:c.changes.currentValue}})}case"partially-initialized":switch(a.kind){case"initialized":return void e.set(b,{kind:"initialized",changes:{count:a.changes.count+1,currentValue:a.changes.currentValue,id:a.changes.id,lastUpdated:a.changes.lastUpdated,name:a.changes.name,previousValue:c.value}});case"partially-initialized":return void e.set(b,{kind:"initialized",changes:{count:1,currentValue:a.value,id:a.id,lastUpdated:a.lastUpdated,name:a.name,previousValue:c.value}})}}}),{contextChanges:e,propsChanges:id(b.propsChanges,f.propsChanges),stateChanges:id(b.stateChanges,f.stateChanges)});return ie(b),ie(g),g}),a.current.queue=[])},50);return()=>{clearInterval(b)}},[d]),aY(()=>{if(!e)return;let b=b=>{var c;null==(c=a.current)||c.queue.push(b)},d=lw.changesListeners.get(e);return d||(d=[],lw.changesListeners.set(e,d)),d.push(b),()=>{var d,f;c({propsChanges:new Map,stateChanges:new Map,contextChanges:new Map}),a.current.queue=[],lw.changesListeners.set(e,null!=(f=null==(d=lw.changesListeners.get(e))?void 0:d.filter(a=>a!==b))?f:[])}},[e]),aY(()=>()=>{c({propsChanges:new Map,stateChanges:new Map,contextChanges:new Map}),a.current.queue=[]},[e]),b})(),[d,e]=aX(!1),f=ie(c)>0;aY(()=>{if(!d&&f){let a=setTimeout(()=>{e(!0),requestAnimationFrame(()=>{b(!0)})},0);return()=>clearTimeout(a)}},[d,f]);let g=new Map(Array.from(c.contextChanges.entries()).filter(([,a])=>"initialized"===a.kind).map(([a,b])=>[a,"partially-initialized"===b.kind?null:b.changes])),h="focused"===lw.inspectState.value.kind?lw.inspectState.value.fiber:null;if(h)return ce(at,{children:[ce(ii,{}),ce("div",{className:"overflow-hidden h-full flex flex-col gap-y-2",children:[ce("div",{className:"flex flex-col gap-2 px-3 pt-2",children:[ce("span",{className:"text-sm font-medium text-[#888]",children:["Why did"," ",ce("span",{className:"text-[#A855F7]",children:D(h)})," ","render?"]}),!f&&ce("div",{className:"text-sm text-[#737373] bg-[#1E1E1E] rounded-md p-4 flex flex-col gap-4",children:[ce("div",{children:"No changes detected since selecting"}),ce("div",{children:"The props, state, and context changes within your component will be reported here"})]})]}),ce("div",{className:hA("flex flex-col gap-y-2 pl-3 relative overflow-y-auto h-full"),children:[ce(ik,{changes:c.propsChanges,title:"Changed Props",isExpanded:a}),ce(ik,{renderName:a=>{var b;return ih(a,null!=(b=D(C(h)))?b:"Unknown Component")},changes:c.stateChanges,title:"Changed State",isExpanded:a}),ce(ik,{changes:g,title:"Changed Context",isExpanded:a})]})]})]})}),ih=(a,b)=>{if(Number.isNaN(Number(a)))return a;let c=Number.parseInt(a);return ce("span",{className:"truncate",children:[ce("span",{className:"text-white",children:[c,(a=>{let b=a%100;if(b>=11&&b<=13)return"th";switch(a%10){case 1:return"st";case 2:return"nd";case 3:return"rd";default:return"th"}})(c)," hook"," "]}),ce("span",{style:{color:"#666"},children:["called in ",ce("i",{className:"text-[#A855F7] truncate",children:b})]})]})},ii=bT(()=>{let a=a$(null),b=a$(null),c=a$(null),d=a$({isPropsChanged:!1,isStateChanged:!1,isContextChanged:!1});return aY(()=>{let e=hB(()=>{var d,e,f;let g=[];for(let h of((null==(d=a.current)?void 0:d.dataset.flash)==="true"&&g.push(a.current),(null==(e=b.current)?void 0:e.dataset.flash)==="true"&&g.push(b.current),(null==(f=c.current)?void 0:f.dataset.flash)==="true"&&g.push(c.current),g))h.classList.remove("count-flash-white"),h.offsetWidth,h.classList.add("count-flash-white")},400);return hW.subscribe(f=>{var g,h,i,j,k,l,m,n,o;if(!a.current||!b.current||!c.current)return;let{currentIndex:p,updates:q}=f,r=q[p];r&&0!==p&&(e(),d.current={isPropsChanged:(null!=(i=null==(h=null==(g=r.props)?void 0:g.changes)?void 0:h.size)?i:0)>0,isStateChanged:(null!=(l=null==(k=null==(j=r.state)?void 0:j.changes)?void 0:k.size)?l:0)>0,isContextChanged:(null!=(o=null==(n=null==(m=r.context)?void 0:m.changes)?void 0:n.size)?o:0)>0},"true"!==a.current.dataset.flash&&(a.current.dataset.flash=d.current.isPropsChanged.toString()),"true"!==b.current.dataset.flash&&(b.current.dataset.flash=d.current.isStateChanged.toString()),"true"!==c.current.dataset.flash&&(c.current.dataset.flash=d.current.isContextChanged.toString()))})},[]),ce("button",{type:"button",className:hA("react-section-header","overflow-hidden","max-h-0","transition-[max-height]"),children:ce("div",{className:hA("flex-1 react-scan-expandable"),children:ce("div",{className:"overflow-hidden",children:ce("div",{className:"flex items-center whitespace-nowrap",children:[ce("div",{className:"flex items-center gap-x-2",children:"What changed?"}),ce("div",{className:hA("ml-auto","change-scope","transition-opacity duration-300 delay-150"),children:[ce("div",{ref:a,children:"props"}),ce("div",{ref:b,children:"state"}),ce("div",{ref:c,children:"context"})]})]})})})})}),ij=a=>a,ik=bT(({title:a,changes:b,renderName:c=ij})=>{let[d,e]=aX(new Set),[f,g]=aX(new Set),h=Array.from(b.entries());return 0===b.size?null:ce("div",{children:[ce("div",{className:"text-xs text-[#888] mb-1.5",children:a}),ce("div",{className:"flex flex-col gap-2",children:h.map(([b,h])=>{let i=f.has(String(b)),{value:j,error:k}=iL(h.previousValue),{value:l,error:m}=iL(h.currentValue),n=iH(j,l);return ce("div",{children:[ce("button",{onClick:()=>{g(a=>{let c=new Set(a);return c.has(String(b))?c.delete(String(b)):c.add(String(b)),c})},className:"flex items-center gap-2 w-full bg-transparent border-none p-0 cursor-pointer text-white text-xs",children:ce("div",{className:"flex items-center gap-1.5 flex-1",children:[ce(gw,{name:"icon-chevron-right",size:12,className:hA("text-[#666] transition-transform duration-200 ease-[cubic-bezier(0.25,0.1,0.25,1)]",{"rotate-90":i})}),ce("div",{className:"whitespace-pre-wrap break-words text-left font-medium flex items-center gap-x-1.5",children:[c(h.name),ce(ip,{count:h.count,isFunction:"function"==typeof h.currentValue,showWarning:0===n.changes.length,forceFlash:!0})]})]})}),ce("div",{className:hA("react-scan-expandable",{"react-scan-expanded":i}),children:ce("div",{className:"pl-3 text-xs font-mono border-l-1 border-[#333]",children:ce("div",{className:"flex flex-col gap-0.5",children:k||m?ce(il,{currError:m,prevError:k}):n.changes.length>0?ce(im,{change:h,diff:n,expandedFns:d,renderName:c,setExpandedFns:e,title:a}):ce(io,{currValue:l,entryKey:b,expandedFns:d,prevValue:j,setExpandedFns:e})})})})]},b)})})]})}),il=({prevError:a,currError:b})=>ce(at,{children:[a&&ce("div",{className:"text-[#f87171] bg-[#2a1515] pr-1.5 py-[3px] rounded italic",children:a}),b&&ce("div",{className:"text-[#4ade80] bg-[#1a2a1a] pr-1.5 py-[3px] rounded italic mt-0.5",children:b})]}),im=({diff:a,title:b,renderName:c,change:d,expandedFns:e,setExpandedFns:f})=>a.changes.map((g,h)=>{let i,{value:j,error:k}=iL(g.prevValue),{value:l,error:m}=iL(g.currentValue),n="function"==typeof j||"function"==typeof l;return"Props"===b&&(i=g.path.length>0?`${c(String(d.name))}.${iI(g.path)}`:void 0),"State"===b&&g.path.length>0&&(i=`state.${iI(g.path)}`),i||(i=iI(g.path)),ce("div",{className:hA("flex flex-col gap-y-1",h<a.changes.length-1&&"mb-4"),children:[i&&ce("div",{className:"text-[#666] text-[10px]",children:i}),ce("button",{type:"button",className:hA("group","flex items-start","py-[3px] px-1.5","text-left text-[#f87171] bg-[#2a1515]","rounded","overflow-hidden break-all",n&&"cursor-pointer"),onClick:n?()=>{let a=`${iI(g.path)}-prev`;f(b=>{let c=new Set(b);return c.has(a)?c.delete(a):c.add(a),c})}:void 0,children:[ce("span",{className:"w-3 flex items-center justify-center opacity-50",children:"-"}),ce("span",{className:"flex-1 whitespace-nowrap font-mono",children:k?ce("span",{className:"italic text-[#f87171]",children:k}):n?ce("div",{className:"flex gap-1 items-start flex-col",children:[ce("div",{className:"flex gap-1 items-start w-full",children:[ce("span",{className:"flex-1 max-h-40",children:iJ(j,e.has(`${iI(g.path)}-prev`))}),"function"==typeof j&&ce(h7,{text:j.toString(),className:"opacity-0 transition-opacity group-hover:opacity-100",children:({ClipboardIcon:a})=>ce(at,{children:a})})]}),(null==j?void 0:j.toString())===(null==l?void 0:l.toString())&&ce("div",{className:"text-[10px] text-[#666] italic",children:"Function reference changed"})]}):ce(ia,{value:j,expanded:e.has(`${iI(g.path)}-prev`),onToggle:()=>{let a=`${iI(g.path)}-prev`;f(b=>{let c=new Set(b);return c.has(a)?c.delete(a):c.add(a),c})},isNegative:!0})})]}),ce("button",{type:"button",className:hA("group","flex items-start","py-[3px] px-1.5","text-left text-[#4ade80] bg-[#1a2a1a]","rounded","overflow-hidden break-all",n&&"cursor-pointer"),onClick:n?()=>{let a=`${iI(g.path)}-current`;f(b=>{let c=new Set(b);return c.has(a)?c.delete(a):c.add(a),c})}:void 0,children:[ce("span",{className:"w-3 flex items-center justify-center opacity-50",children:"+"}),ce("span",{className:"flex-1 whitespace-pre-wrap font-mono",children:m?ce("span",{className:"italic text-[#4ade80]",children:m}):n?ce("div",{className:"flex gap-1 items-start flex-col",children:[ce("div",{className:"flex gap-1 items-start w-full",children:[ce("span",{className:"flex-1",children:iJ(l,e.has(`${iI(g.path)}-current`))}),"function"==typeof l&&ce(h7,{text:l.toString(),className:"opacity-0 transition-opacity group-hover:opacity-100",children:({ClipboardIcon:a})=>ce(at,{children:a})})]}),(null==j?void 0:j.toString())===(null==l?void 0:l.toString())&&ce("div",{className:"text-[10px] text-[#666] italic",children:"Function reference changed"})]}):ce(ia,{value:l,expanded:e.has(`${iI(g.path)}-current`),onToggle:()=>{let a=`${iI(g.path)}-current`;f(b=>{let c=new Set(b);return c.has(a)?c.delete(a):c.add(a),c})},isNegative:!1})})]})]},`${i}-${d.name}-${h}`)}),io=({prevValue:a,currValue:b,entryKey:c,expandedFns:d,setExpandedFns:e})=>ce(at,{children:[ce("div",{className:"group flex gap-0.5 items-start text-[#f87171] bg-[#2a1515] py-[3px] px-1.5 rounded",children:[ce("span",{className:"w-3 flex items-center justify-center opacity-50",children:"-"}),ce("span",{className:"flex-1 overflow-hidden whitespace-pre-wrap font-mono",children:ce(ia,{value:a,expanded:d.has(`${String(c)}-prev`),onToggle:()=>{let a=`${String(c)}-prev`;e(b=>{let c=new Set(b);return c.has(a)?c.delete(a):c.add(a),c})},isNegative:!0})})]}),ce("div",{className:"group flex gap-0.5 items-start text-[#4ade80] bg-[#1a2a1a] py-[3px] px-1.5 rounded mt-0.5",children:[ce("span",{className:"w-3 flex items-center justify-center opacity-50",children:"+"}),ce("span",{className:"flex-1 overflow-hidden whitespace-pre-wrap font-mono",children:ce(ia,{value:b,expanded:d.has(`${String(c)}-current`),onToggle:()=>{let a=`${String(c)}-current`;e(b=>{let c=new Set(b);return c.has(a)?c.delete(a):c.add(a),c})},isNegative:!1})})]}),"object"==typeof b&&null!==b&&ce("div",{className:"text-[#666] text-[10px] italic mt-1 flex items-center gap-x-1",children:[ce(gw,{name:"icon-triangle-alert",className:"text-yellow-500 mb-px",size:14}),ce("span",{children:"Reference changed but objects are structurally the same"})]})]}),ip=({count:a,forceFlash:b,isFunction:c,showWarning:d})=>{let e=a$(!0),f=a$(null),g=a$(a);return aY(()=>{let b=f.current;b&&g.current!==a&&(b.classList.remove("count-flash"),b.offsetWidth,b.classList.add("count-flash"),g.current=a)},[a]),aY(()=>{if(e.current){e.current=!1;return}if(b){let a=setTimeout(()=>{var b;null==(b=f.current)||b.classList.add("count-flash-white"),a=setTimeout(()=>{var a;null==(a=f.current)||a.classList.remove("count-flash-white")},300)},500);return()=>{clearTimeout(a)}}},[b]),ce("div",{ref:f,className:"count-badge",children:[d&&ce(gw,{name:"icon-triangle-alert",className:"text-yellow-500 mb-px",size:14}),c&&ce(gw,{name:"icon-function",className:"text-[#A855F7] mb-px",size:14}),"x",a]})},iq={lastRendered:new Map,expandedPaths:new Set,cleanup:()=>{iq.lastRendered.clear(),iq.expandedPaths.clear(),hU.cleanupAll(),iU(),hZ&&(clearTimeout(hZ),hZ=null),hY=[],hW.value=hV}},ir=class extends au{constructor(){super(...arguments),gp(this,"state",{hasError:!1,error:null}),gp(this,"handleReset",()=>{this.setState({hasError:!1,error:null}),iq.cleanup()})}static getDerivedStateFromError(a){return{hasError:!0,error:a}}render(){var a;return this.state.hasError?ce("div",{className:"p-4 bg-red-950/50 h-screen backdrop-blur-sm",children:[ce("div",{className:"flex items-center gap-2 mb-3 text-red-400 font-medium",children:[ce(gw,{name:"icon-flame",className:"text-red-500",size:16}),"Something went wrong in the inspector"]}),ce("div",{className:"p-3 bg-black/40 rounded font-mono text-xs text-red-300 mb-4 break-words",children:(null==(a=this.state.error)?void 0:a.message)||JSON.stringify(this.state.error)}),ce("button",{type:"button",onClick:this.handleReset,className:"px-4 py-2 bg-red-500 hover:bg-red-600 text-white rounded-md text-sm font-medium transition-colors flex items-center justify-center gap-2",children:"Reset Inspector"})]}):this.props.children}},is=bs(()=>hA("react-scan-inspector","flex-1","opacity-0","overflow-y-auto overflow-x-hidden","transition-opacity delay-0","pointer-events-none",!hJ.value&&"opacity-100 delay-300 pointer-events-auto")),it=hS(()=>{let a=a$(null),b=b=>{if(!b)return;a.current=b;let{data:c,shouldUpdate:d}=i$(b);if(d){var e={timestamp:Date.now(),fiberInfo:iN(b),props:c.fiberProps,state:c.fiberState,context:c.fiberContext,stateNames:iT(b)},f=b;if(hY.push({update:e,fiber:f}),!hZ){let a=()=>{(()=>{let a;if(0===hY.length)return;let b=[...hY],{updates:c,totalUpdates:d,currentIndex:e,isViewingHistory:f}=hW.value,g=[...c],h=d;for(let{update:a}of b)g.length>=1e3&&g.shift(),g.push(a),h++;let i=Math.max(0,h-1e3);a=f?e===d-1?g.length-1:0===e?0:0===i?e:e-1:g.length-1;let j=b[b.length-1];hW.value={...hW.value,latestFiber:j.fiber,updates:g,totalUpdates:h,windowOffset:i,currentIndex:a,isViewingHistory:f},hY=hY.slice(b.length)})(),hZ=null,hY.length>0&&(hZ=setTimeout(a,96))};hZ=setTimeout(a,96)}}};return bO(()=>{let c=lw.inspectState.value;bd(()=>{var d;if("focused"!==c.kind||!c.focusedDomElement){a.current=null,iq.cleanup();return}"focused"===c.kind&&(hJ.value=!1);let{parentCompositeFiber:e}=iB(c.focusedDomElement,c.fiber);if(!e){lw.inspectState.value={kind:"inspect-off"},hO.value={view:"none"};return}(null==(d=a.current)?void 0:d.type)!==e.type&&(a.current=e,iq.cleanup(),b(e))})}),bO(()=>{hX.value,bd(()=>{let c=lw.inspectState.value;if("focused"!==c.kind||!c.focusedDomElement){a.current=null,iq.cleanup();return}let{parentCompositeFiber:d}=iB(c.focusedDomElement,c.fiber);if(!d){lw.inspectState.value={kind:"inspect-off"},hO.value={view:"none"};return}b(d),c.focusedDomElement.isConnected||(a.current=null,iq.cleanup(),lw.inspectState.value={kind:"inspecting",hoveredDomElement:null})})}),aY(()=>()=>{iq.cleanup()},[]),ce(ir,{children:ce("div",{className:is,children:ce("div",{className:"w-full h-full",children:ce(ig,{})})})})}),iu=hS(()=>"focused"!==lw.inspectState.value.kind?null:ce(ir,{children:[ce(it,{}),ce(h6,{})]})),iv=a=>{var b,c,d,e;if("__REACT_DEVTOOLS_GLOBAL_HOOK__"in window){let c=window.__REACT_DEVTOOLS_GLOBAL_HOOK__;if(!(null==c?void 0:c.renderers))return null;for(let[,d]of Array.from(c.renderers))try{let c=null==(b=d.findFiberByHostInstance)?void 0:b.call(d,a);if(c)return c}catch{}}if("_reactRootContainer"in a){let b=a._reactRootContainer;return null!=(e=null==(d=null==(c=null==b?void 0:b._internalRoot)?void 0:c.current)?void 0:d.child)?e:null}for(let b in a)if(b.startsWith("__reactInternalInstance$")||b.startsWith("__reactFiber"))return a[b];return null},iw=a=>{let b=a;for(;b;){if(b.stateNode instanceof Element)return b.stateNode;if(!b.child)break;b=b.child}for(;b;){if(b.stateNode instanceof Element)return b.stateNode;if(!b.return)break;b=b.return}return null},ix=a=>{if(!a)return null;try{let b=iv(a);if(!b)return null;let c=iy(b);return c?c[0]:null}catch{return null}},iy=a=>{let b=a,c=null;for(;b;){if(t(b))return[b,c];s(b)&&!c&&(c=b),b=b.return}return null},iz=(a,b)=>!!x(b,b=>b===a),iA=a=>{let b=ix(a);if(!b||!iw(b))return{};let c=iy(b);if(!c)return{};let[d]=c;return{parentCompositeFiber:d}},iB=(a,b)=>{var c,d,e,f;if(!a.isConnected)return{};let g=null!=b?b:ix(a);if(!g)return{};let h=g,i=null,j=null;for(;h;){if(!h.stateNode){h=h.return;continue}if(null==(c=lx.instrumentation)?void 0:c.fiberRoots.has(h.stateNode)){i=h,j=h.stateNode.current;break}h=h.return}if(!i||!j||!(g=iz(g,j)?g:null!=(d=g.alternate)?d:g)||!iw(g))return{};let k=null==(e=iy(g))?void 0:e[0];return k?{parentCompositeFiber:iz(k,j)?k:null!=(f=k.alternate)?f:k}:{}},iC=a=>{var b,c,d;let e=null!=(b=a.memoizedProps)?b:{},f=null!=(d=null==(c=a.alternate)?void 0:c.memoizedProps)?d:{},g=[];for(let a in e){if("children"===a)continue;let b=e[a],c=f[a];gt(b,c)||g.push({name:a,value:b,prevValue:c,type:1})}return g},iD=new Set(["HTML","HEAD","META","TITLE","BASE","SCRIPT","SCRIPT","STYLE","LINK","NOSCRIPT","SOURCE","TRACK","EMBED","OBJECT","PARAM","TEMPLATE","PORTAL","SLOT","AREA","XML","DOCTYPE","COMMENT"]),iE=(a,b=!0)=>{if(a.stateNode&&"nodeType"in a.stateNode){let c=a.stateNode;return b&&c.tagName&&iD.has(c.tagName.toLowerCase())?null:c}let c=a.child;for(;c;){let a=iE(c,b);if(a)return a;c=c.sibling}return null},iF=(a=document.body)=>{let b=[],c=(a,d=0)=>{var e;let f=(a=>{if(!a)return null;let{parentCompositeFiber:b}=iA(a);return b&&iE(b)===a?a:null})(a);if(f){let{parentCompositeFiber:a}=iA(f);if(!a)return;b.push({element:f,depth:d,name:null!=(e=D(a.type))?e:"Unknown",fiber:a})}for(let b of Array.from(a.children))c(b,f?d+1:d)};return c(a),b},iG=a=>{try{if(null===a)return"null";if(void 0===a)return"undefined";if(iM(a))return"Promise";if("function"==typeof a){let b=a.toString();try{return b.replace(/\s+/g," ").replace(/{\s+/g,"{\n  ").replace(/;\s+/g,";\n  ").replace(/}\s*$/g,"\n}").replace(/\(\s+/g,"(").replace(/\s+\)/g,")").replace(/,\s+/g,", ")}catch{return b}}switch(!0){case a instanceof Date:return a.toISOString();case a instanceof RegExp:return a.toString();case a instanceof Error:return`${a.name}: ${a.message}`;case a instanceof Map:return JSON.stringify(Array.from(a.entries()),null,2);case a instanceof Set:return JSON.stringify(Array.from(a),null,2);case a instanceof DataView:return JSON.stringify(Array.from(new Uint8Array(a.buffer)),null,2);case a instanceof ArrayBuffer:return JSON.stringify(Array.from(new Uint8Array(a)),null,2);case ArrayBuffer.isView(a)&&"length"in a:return JSON.stringify(Array.from(a),null,2);case Array.isArray(a):case"object"==typeof a:return JSON.stringify(a,null,2);default:return String(a)}}catch{return String(a)}},iH=(a,b,c=[],d=new WeakSet)=>{if(a===b)return{type:"primitive",changes:[],hasDeepChanges:!1};if("function"==typeof a&&"function"==typeof b){let d=((a,b)=>{try{if("function"!=typeof a||"function"!=typeof b)return!1;return a.toString()===b.toString()}catch{return!1}})(a,b);return{type:"primitive",changes:[{path:c,prevValue:a,currentValue:b,sameFunction:d}],hasDeepChanges:!d}}if(null===a||null===b||void 0===a||void 0===b||"object"!=typeof a||"object"!=typeof b)return{type:"primitive",changes:[{path:c,prevValue:a,currentValue:b}],hasDeepChanges:!0};if(d.has(a)||d.has(b))return{type:"object",changes:[{path:c,prevValue:"[Circular]",currentValue:"[Circular]"}],hasDeepChanges:!1};d.add(a),d.add(b);let e=new Set([...Object.keys(a),...Object.keys(b)]),f=[],g=!1;for(let h of e){let e=a[h],i=b[h];if(e!==i)if("object"==typeof e&&"object"==typeof i&&null!==e&&null!==i){let a=iH(e,i,[...c,h],d);f.push(...a.changes),a.hasDeepChanges&&(g=!0)}else f.push({path:[...c,h],prevValue:e,currentValue:i}),g=!0}return{type:"object",changes:f,hasDeepChanges:g}},iI=a=>0===a.length?"":a.reduce((a,b,c)=>/^\d+$/.test(b)?`${a}[${b}]`:0===c?b:`${a}.${b}`,""),iJ=(a,b=!1)=>{try{let c=a.toString(),d=c.match(/(?:function\s*)?(?:\(([^)]*)\)|([^=>\s]+))\s*=>?/);if(!d)return"ƒ";let e=(d[1]||d[2]||"").replace(/\s+/g,"");if(!b)return`ƒ (${e}) => ...`;return function(a){let b=a.replace(/\s+/g," ").trim(),c=[],d="";for(let a=0;a<b.length;a++){let e=b[a];if("="===e&&">"===b[a+1]){d.trim()&&c.push(d.trim()),c.push("=>"),d="",a++;continue}/[(){}[\];,<>:\?!]/.test(e)?(d.trim()&&c.push(d.trim()),c.push(e),d=""):/\s/.test(e)?(d.trim()&&c.push(d.trim()),d=""):d+=e}d.trim()&&c.push(d.trim());let e=[];for(let a=0;a<c.length;a++){let b=c[a],d=c[a+1];"("===b&&")"===d||"["===b&&"]"===d||"{"===b&&"}"===d||"<"===b&&">"===d?(e.push(b+d),a++):e.push(b)}let f=new Set,g=new Set;function h(a,b,c){let d=0;for(let f=c;f<e.length;f++){let c=e[f];if(c===a)d++;else if(c===b&&0==--d)return f}return -1}for(let a=0;a<e.length;a++)if("("===e[a]){let b=h("(",")",a);if(-1!==b&&"=>"===e[b+1])for(let c=a;c<=b;c++)f.add(c)}for(let a=1;a<e.length;a++){let b=e[a-1],c=e[a];if(/^[a-zA-Z0-9_$]+$/.test(b)&&"<"===c){let b=h("<",">",a);if(-1!==b)for(let c=a;c<=b;c++)g.add(c)}}let i=0,j=[],k="";function l(){k.trim()&&j.push(k.replace(/\s+$/,"")),k=""}function m(){l(),k="  ".repeat(i)}let n=[];function o(){return n.length?n[n.length-1]:null}function p(a,b=!1){k.trim()?b||/^[),;:\].}>]$/.test(a)?k+=a:k+=` ${a}`:k+=a}for(let a=0;a<e.length;a++){let b=e[a],c=e[a+1]||"";if(["(","{","[","<"].includes(b))p(b),n.push(b),"{"===b?(i++,m()):("("===b||"["===b||"<"===b)&&(f.has(a)&&"("===b||g.has(a)&&"<"===b||c!==({"(":")","[":"]","<":">"})[b]&&"()"!==c&&"[]"!==c&&"<>"!==c&&(i++,m()));else if([")","}","]",">"].includes(b)){let c=o();")"===b&&"("===c||"]"===b&&"["===c||">"===b&&"<"===c?f.has(a)&&")"===b||g.has(a)&&">"===b||(i=Math.max(i-1,0),m()):"}"===b&&"{"===c&&(i=Math.max(i-1,0),m()),n.pop(),p(b),"}"===b&&m()}else if(/^\(\)|\[\]|\{\}|\<\>$/.test(b))p(b);else if("=>"===b)p(b);else if(";"===b)p(b,!0),m();else if(","===b){p(b,!0);let c=o();!(f.has(a)&&"("===c)&&!(g.has(a)&&"<"===c)&&c&&["{","[","(","<"].includes(c)&&m()}else p(b)}return l(),j.join("\n").replace(/\n\s*\n+/g,"\n").trim()}(c)}catch{return"ƒ"}},iK=a=>{if(null===a)return"null";if(void 0===a)return"undefined";if("string"==typeof a)return`"${a.length>150?`${a.slice(0,20)}...`:a}"`;if("number"==typeof a||"boolean"==typeof a)return String(a);if("function"==typeof a)return iJ(a);if(Array.isArray(a))return`Array(${a.length})`;if(a instanceof Map)return`Map(${a.size})`;if(a instanceof Set)return`Set(${a.size})`;if(a instanceof Date)return a.toISOString();if(a instanceof RegExp)return a.toString();if(a instanceof Error)return`${a.name}: ${a.message}`;if("object"==typeof a){let b=Object.keys(a);return`{${b.length>2?`${b.slice(0,2).join(", ")}, ...`:b.join(", ")}}`}return String(a)},iL=a=>{var b;if(null==a||"function"==typeof a||"object"!=typeof a)return{value:a};if(iM(a))return{value:"Promise"};try{let c=Object.getPrototypeOf(a);if(c===Promise.prototype||(null==(b=null==c?void 0:c.constructor)?void 0:b.name)==="Promise")return{value:"Promise"};return{value:a}}catch{return{value:null,error:"Error accessing value"}}},iM=a=>!!a&&(a instanceof Promise||"object"==typeof a&&"then"in a),iN=a=>{var b,c;let d=A(a);return{displayName:D(a)||"Unknown",type:a.type,key:a.key,id:a.index,selfTime:null!=(b=null==d?void 0:d.selfTime)?b:null,totalTime:null!=(c=null==d?void 0:d.totalTime)?c:null}},iO=new Map,iP=new Map,iQ=new Map,iR=null,iS=/\[(?<name>\w+),\s*set\w+\]/g,iT=a=>{var b,c;let d=(null==(c=null==(b=a.type)?void 0:b.toString)?void 0:c.call(b))||"";return d?Array.from(d.matchAll(iS),a=>{var b,c;return null!=(c=null==(b=a.groups)?void 0:b.name)?c:""}):[]},iU=()=>{iO.clear(),iP.clear(),iQ.clear(),iR=null},iV=(a,b,c,d)=>{let e=a.get(b),f=a===iO||a===iQ,g=!gt(c,d);if(!e)return a.set(b,{count:g&&f?1:0,currentValue:c,previousValue:d,lastUpdated:Date.now()}),{hasChanged:g,count:g&&f?1:+!f};if(!gt(e.currentValue,c)){let d=e.count+1;return a.set(b,{count:d,currentValue:c,previousValue:e.currentValue,lastUpdated:Date.now()}),{hasChanged:!0,count:d}}return{hasChanged:!1,count:e.count}},iW=a=>{if(!a)return{};if(0===a.tag||11===a.tag||15===a.tag||14===a.tag){let b=a.memoizedState,c={},d=0;for(;b;)b.queue&&void 0!==b.memoizedState&&(c[d]=b.memoizedState),b=b.next,d++;return c}return 1===a.tag&&a.memoizedState||{}},iX=a=>{var b;let c=a.memoizedProps||{},d=(null==(b=a.alternate)?void 0:b.memoizedProps)||{},e={},f={};for(let a of Object.keys(c))a in c&&(e[a]=c[a],f[a]=d[a]);return{current:e,prev:f,changes:iC(a).map(a=>({name:a.name,value:a.value,prevValue:a.prevValue}))}},iY=a=>{let b=iW(a),c=a.alternate?iW(a.alternate):{},d=[];for(let[e,f]of Object.entries(b)){let b=1===a.tag?e:Number(e);a.alternate&&!gt(c[e],f)&&d.push({name:b,value:f,prevValue:c[e]})}return{current:b,prev:c,changes:d}},iZ=a=>{let b=i0(a),c=a.alternate?i0(a.alternate):new Map,d={},e={},f=[],g=new Set;for(let[a,h]of b){let b=h.displayName;if(g.has(a))continue;g.add(a),d[b]=h.value;let i=c.get(a);i&&(e[b]=i.value,gt(i.value,h.value)||f.push({name:b,value:h.value,prevValue:i.value,contextType:a}))}return{current:d,prev:e,changes:f}},i$=a=>{let b,c=()=>({current:[],changes:new Set,changesCounts:new Map});if(!a)return{data:{fiberProps:c(),fiberState:c(),fiberContext:c()},shouldUpdate:!1};let d=!1,e=(b=a.type!==iR,iR=a.type,b),f=c();if(a.memoizedProps){let{current:b,changes:c}=iX(a);for(let[a,c]of Object.entries(b))f.current.push({name:a,value:iM(c)?{type:"promise",displayValue:"Promise"}:c});for(let a of c){let{hasChanged:b,count:c}=iV(iO,a.name,a.value,a.prevValue);b&&(d=!0,f.changes.add(a.name),f.changesCounts.set(a.name,c))}}let g=c(),{current:h,changes:i}=iY(a);for(let[b,c]of Object.entries(h)){let d=1===a.tag?b:Number(b);g.current.push({name:d,value:c})}for(let a of i){let{hasChanged:b,count:c}=iV(iP,a.name,a.value,a.prevValue);b&&(d=!0,g.changes.add(a.name),g.changesCounts.set(a.name,c))}let j=c(),{current:k,changes:l}=iZ(a);for(let[a,b]of Object.entries(k))j.current.push({name:a,value:b});if(!e)for(let a of l){let{hasChanged:b,count:c}=iV(iQ,a.name,a.value,a.prevValue);b&&(d=!0,j.changes.add(a.name),j.changesCounts.set(a.name,c))}return d||e||(f.changes.clear(),g.changes.clear(),j.changes.clear()),{data:{fiberProps:f,fiberState:g,fiberContext:j},shouldUpdate:d||e}},i_=new WeakMap,i0=a=>{var b;if(!a)return new Map;let c=i_.get(a);if(c)return c;let d=new Map,e=a;for(;e;){let a=e.dependencies;if(null==a?void 0:a.firstContext){let c=a.firstContext;for(;c;){let a=c.memoizedValue,e=null==(b=c.context)?void 0:b.displayName;if(d.has(a)||d.set(c.context,{value:a,displayName:null!=e?e:"UnnamedContext",contextType:null}),c===c.next)break;c=c.next}}e=e.return}return i_.set(a,d),d},i1=a=>{let b=()=>({current:[],changes:new Set,changesCounts:new Map});if(!a)return{fiberProps:b(),fiberState:b(),fiberContext:b()};let c=b();if(a.memoizedProps){let{current:b,changes:d}=iX(a);for(let[a,d]of Object.entries(b))c.current.push({name:a,value:iM(d)?{type:"promise",displayValue:"Promise"}:d});for(let a of d)c.changes.add(a.name),c.changesCounts.set(a.name,1)}let d=b();if(a.memoizedState){let{current:b,changes:c}=iY(a);for(let[a,c]of Object.entries(b))d.current.push({name:a,value:iM(c)?{type:"promise",displayValue:"Promise"}:c});for(let a of c)d.changes.add(a.name),d.changesCounts.set(a.name,1)}let e=b(),{current:f,changes:g}=iZ(a);for(let[a,b]of Object.entries(f))e.current.push({name:a,value:iM(b)?{type:"promise",displayValue:"Promise"}:b});for(let a of g)e.changes.add(a.name),e.changesCounts.set(a.name,1);return{fiberProps:c,fiberState:d,fiberContext:e}},i2={mount:1,update:2,unmount:4},i3=0,i4=performance.now(),i5=0,i6=!1,i7=()=>{i5++;let a=performance.now();a-i4>=1e3&&(i3=i5,i5=0,i4=a),requestAnimationFrame(i7)},i8=()=>(i6||(i6=!0,i7(),i3=60),i3),i9=0,ja=new WeakMap;function jb(a,b){var c,d;let e;if(!a||!b)return;let f=a.memoizedValue,g={type:4,name:null!=(c=a.context.displayName)?c:"Context.Provider",value:f,contextType:(d=a.context,(e=ja.get(d))||(i9++,ja.set(d,i9),i9))};this.push(g)}var jc=new Map,jd=!1,je=()=>Array.from(jc.values()),jf=new WeakMap;function jg(a){return String(H(a))}function jh(a){let b=jg(a),c=jf.get(C(a));if(c)return c.get(b)}var ji=(a,b)=>{let c=b-a;return .5>Math.abs(c)?b:a+.2*c},jj="115,97,230";function jk(a,b){return b[0]-a[0]}function jl([a,b]){let c=`${b.slice(0,4).join(", ")} \xd7${a}`;return c.length>40&&(c=`${c.slice(0,40)}…`),c}var jm=a=>{let b=new Map;for(let{name:c,count:d}of a)b.set(c,(b.get(c)||0)+d);let c=new Map;for(let[a,d]of b){let b=c.get(d);b?b.push(a):c.set(d,[a])}let d=[...c.entries()].sort(jk),e=jl(d[0]);for(let a=1,b=d.length;a<b;a++)e+=", "+jl(d[a]);return e.length>40?`${e.slice(0,40)}…`:e},jn=a=>{let b=0;for(let c of a)b+=c.width*c.height;return b},jo=(a,b)=>{for(let{id:c,name:d,count:e,x:f,y:g,width:h,height:i,didCommit:j}of b){let b={id:c,name:d,count:e,x:f,y:g,width:h,height:i,frame:0,targetX:f,targetY:g,targetWidth:h,targetHeight:i,didCommit:j},k=String(b.id),l=a.get(k);l?(l.count++,l.frame=0,l.targetX=f,l.targetY=g,l.targetWidth=h,l.targetHeight=i,l.didCommit=j):a.set(k,b)}},jp=(a,b,c)=>{for(let d of a.values()){let a=d.x-b,e=d.y-c;d.targetX=a,d.targetY=e}},jq=null,jr=null,js=null,jt=1,ju=null,jv=new Map,jw=new Map,jx=new Set,jy=a=>{let b,c,d,e,f=a[0];if(1===a.length)return f;for(let f=0,g=a.length;f<g;f++){let g=a[f];b=null==b?g.x:Math.min(b,g.x),c=null==c?g.y:Math.min(c,g.y),d=null==d?g.x+g.width:Math.max(d,g.x+g.width),e=null==e?g.y+g.height:Math.max(e,g.y+g.height)}return null==b||null==c||null==d||null==e?a[0]:new DOMRect(b,c,d-b,e-c)};function jz(a,b){let c=[];for(let b of a){let a=b.target;this.seenElements.has(a)||(this.seenElements.add(a),c.push(b))}c.length>0&&this.resolveNext&&(this.resolveNext(c),this.resolveNext=null),this.seenElements.size===this.uniqueElements.size&&(b.disconnect(),this.done=!0,this.resolveNext&&this.resolveNext([]))}var jA=async function*(a){let b={uniqueElements:new Set(a),seenElements:new Set,resolveNext:null,done:!1},c=new IntersectionObserver(jz.bind(b));for(let a of b.uniqueElements)c.observe(a);for(;!b.done;){let a=await new Promise(a=>{b.resolveNext=a});a.length>0&&(yield a)}},jB="u">typeof SharedArrayBuffer?SharedArrayBuffer:ArrayBuffer,jC=async()=>{let a=[];for(let b of jx){let c=jw.get(b);if(c)for(let b=0;b<c.elements.length;b++)c.elements[b]instanceof Element&&a.push(c.elements[b])}let b=new Map;for await(let c of jA(a)){for(let a of c){let c=a.target,d=a.intersectionRect;a.isIntersecting&&d.width&&d.height&&b.set(c,d)}let a=[],d=[],e=[];for(let c of jx){let f=jw.get(c);if(!f)continue;let g=[];for(let a=0;a<f.elements.length;a++){let c=f.elements[a],d=b.get(c);d&&g.push(d)}g.length&&(a.push(f),d.push(jy(g)),e.push(H(c)))}if(a.length>0){let b,c=new jB(7*a.length*4),f=new Float32Array(c),g=Array(a.length);for(let c=0,h=a.length;c<h;c++){let h=a[c],i=e[c],{x:j,y:k,width:l,height:m}=d[c],{count:n,name:o,didCommit:p}=h;if(jq){let a=7*c;f[a]=i,f[a+1]=n,f[a+2]=j,f[a+3]=k,f[a+4]=l,f[a+5]=m,f[a+6]=p,g[c]=o}else b||(b=Array(a.length)),b[c]={id:i,name:o,count:n,x:j,y:k,width:l,height:m,didCommit:p}}jq?jq.postMessage({type:"draw-outlines",data:c,names:g}):jr&&js&&b&&(jo(jv,b),ju||(ju=requestAnimationFrame(jD)))}}for(let a of jx)jw.delete(a),jx.delete(a)},jD=()=>{js&&jr&&(ju=((a,b,c,d)=>{a.clearRect(0,0,b.width/c,b.height/c);let e=new Map,f=new Map;for(let a of d.values()){let{x:b,y:c,width:d,height:g,targetX:h,targetY:i,targetWidth:j,targetHeight:k,frame:l}=a;h!==b&&(a.x=ji(b,h)),i!==c&&(a.y=ji(c,i)),j!==d&&(a.width=ji(d,j)),k!==g&&(a.height=ji(g,k));let m=`${null!=h?h:b},${null!=i?i:c}`,n=`${m},${null!=j?j:d},${null!=k?k:g}`,o=e.get(m);o?o.push(a):e.set(m,[a]);let p=1-l/45;a.frame++;let q=f.get(n)||{x:b,y:c,width:d,height:g,alpha:p};p>q.alpha&&(q.alpha=p),f.set(n,q)}for(let{x:b,y:c,width:d,height:e,alpha:g}of f.values()){a.strokeStyle=`rgba(${jj},${g})`,a.lineWidth=1;let f=Math.round(b)+.5,h=Math.round(c)+.5,i=Math.round(d),j=Math.round(e);a.beginPath(),a.rect(f,h,i,j),a.stroke(),a.fillStyle=`rgba(${jj},${.1*g})`,a.fill()}a.font="11px Menlo,Consolas,Monaco,Liberation Mono,Lucida Console,monospace";let g=new Map;for(let b of(a.textRendering="optimizeSpeed",e.values())){let{x:c,y:e,frame:f}=b[0],h=1-f/45,i=jm(b),{width:j}=a.measureText(i);g.set(`${c},${e},${j},${i}`,{text:i,width:j,height:11,alpha:h,x:c,y:e,outlines:b});let k=e-11-4;if(k<0&&(k=0),f>45)for(let a of b)d.delete(String(a.id))}for(let[b,c]of Array.from(g.entries()).sort(([a,b],[c,d])=>jn(d.outlines)-jn(b.outlines)))if(g.has(b))for(let[d,e]of g.entries()){if(b===d)continue;let{x:f,y:h,width:i,height:j}=c,{x:k,y:l,width:m,height:n}=e;f+i>k&&k+m>f&&h+j>l&&l+n>h&&(c.text=jm(c.outlines.concat(e.outlines)),c.width=a.measureText(c.text).width,g.delete(d))}for(let b of g.values()){let{x:c,y:d,alpha:e,width:f,height:g,text:h}=b,i=d-g-4;i<0&&(i=0),a.fillStyle=`rgba(${jj},${e})`,a.fillRect(c,i,f+4,g+4),a.fillStyle=`rgba(255,255,255,${e})`,a.fillText(h,c+2,i+g)}return d.size>0})(js,jr,jt,jv)?requestAnimationFrame(jD):null)},jE="u">typeof OffscreenCanvas&&"u">typeof Worker,jF=()=>Math.min(window.devicePixelRatio||1,2),jG=!1,jH=a=>!lD.has(a.memoizedProps),jI=!1,jJ=`/*! tailwindcss v4.2.4 | MIT License | https://tailwindcss.com */
@layer properties;
@layer theme, base, components, utilities;
@layer theme {
  :root, :host {
    --font-sans: ui-sans-serif, system-ui, sans-serif, "Apple Color Emoji",
      "Segoe UI Emoji", "Segoe UI Symbol", "Noto Color Emoji";
    --color-red-300: oklch(80.8% 0.114 19.571);
    --color-red-400: oklch(70.4% 0.191 22.216);
    --color-red-500: oklch(63.7% 0.237 25.331);
    --color-red-600: oklch(57.7% 0.245 27.325);
    --color-red-950: oklch(25.8% 0.092 26.042);
    --color-yellow-300: oklch(90.5% 0.182 98.111);
    --color-yellow-500: oklch(79.5% 0.184 86.047);
    --color-green-500: oklch(72.3% 0.219 149.579);
    --color-purple-400: oklch(71.4% 0.203 305.504);
    --color-purple-500: oklch(62.7% 0.265 303.9);
    --color-purple-800: oklch(43.8% 0.218 303.724);
    --color-gray-100: oklch(96.7% 0.003 264.542);
    --color-gray-300: oklch(87.2% 0.01 258.338);
    --color-gray-400: oklch(70.7% 0.022 261.325);
    --color-gray-500: oklch(55.1% 0.027 264.364);
    --color-zinc-200: oklch(92% 0.004 286.32);
    --color-zinc-400: oklch(70.5% 0.015 286.067);
    --color-zinc-500: oklch(55.2% 0.016 285.938);
    --color-zinc-600: oklch(44.2% 0.017 285.786);
    --color-zinc-700: oklch(37% 0.013 285.805);
    --color-zinc-800: oklch(27.4% 0.006 286.033);
    --color-zinc-900: oklch(21% 0.006 285.885);
    --color-neutral-300: oklch(87% 0 0);
    --color-neutral-400: oklch(70.8% 0 0);
    --color-neutral-500: oklch(55.6% 0 0);
    --color-neutral-700: oklch(37.1% 0 0);
    --color-black: #000;
    --color-white: #fff;
    --spacing: 4px;
    --container-md: 448px;
    --text-xs: 12px;
    --text-xs--line-height: calc(1 / 0.75);
    --text-sm: 14px;
    --text-sm--line-height: calc(1.25 / 0.875);
    --font-weight-medium: 500;
    --font-weight-semibold: 600;
    --font-weight-bold: 700;
    --tracking-wide: 0.025em;
    --radius-sm: 4px;
    --radius-md: 6px;
    --radius-lg: 8px;
    --ease-in: cubic-bezier(0.4, 0, 1, 1);
    --ease-out: cubic-bezier(0, 0, 0.2, 1);
    --ease-in-out: cubic-bezier(0.4, 0, 0.2, 1);
    --blur-sm: 8px;
    --default-transition-duration: 150ms;
    --default-transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1);
    --default-font-family: var(--font-sans);
  }
}
@layer base {
  *, ::after, ::before, ::backdrop, ::file-selector-button {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
    border: 0 solid;
  }
  html, :host {
    line-height: 1.5;
    -webkit-text-size-adjust: 100%;
    -moz-tab-size: 4;
      -o-tab-size: 4;
         tab-size: 4;
    font-family: var(--default-font-family, ui-sans-serif, system-ui, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", "Noto Color Emoji");
    font-feature-settings: var(--default-font-feature-settings, normal);
    font-variation-settings: var(--default-font-variation-settings, normal);
    -webkit-tap-highlight-color: transparent;
  }
  hr {
    height: 0;
    color: inherit;
    border-top-width: 1px;
  }
  abbr:where([title]) {
    -webkit-text-decoration: underline dotted;
    text-decoration: underline dotted;
  }
  h1, h2, h3, h4, h5, h6 {
    font-size: inherit;
    font-weight: inherit;
  }
  a {
    color: inherit;
    -webkit-text-decoration: inherit;
    text-decoration: inherit;
  }
  b, strong {
    font-weight: bolder;
  }
  code, kbd, samp, pre {
    font-family: Menlo, Consolas, Monaco, Liberation Mono, Lucida Console, monospace;
    font-feature-settings: normal;
    font-variation-settings: normal;
    font-size: 1em;
  }
  small {
    font-size: 80%;
  }
  sub, sup {
    font-size: 75%;
    line-height: 0;
    position: relative;
    vertical-align: baseline;
  }
  sub {
    bottom: -0.25em;
  }
  sup {
    top: -0.5em;
  }
  table {
    text-indent: 0;
    border-color: inherit;
    border-collapse: collapse;
  }
  :-moz-focusring {
    outline: auto;
  }
  progress {
    vertical-align: baseline;
  }
  summary {
    display: list-item;
  }
  ol, ul, menu {
    list-style: none;
  }
  img, svg, video, canvas, audio, iframe, embed, object {
    display: block;
    vertical-align: middle;
  }
  img, video {
    max-width: 100%;
    height: auto;
  }
  button, input, select, optgroup, textarea, ::file-selector-button {
    font: inherit;
    font-feature-settings: inherit;
    font-variation-settings: inherit;
    letter-spacing: inherit;
    color: inherit;
    border-radius: 0;
    background-color: transparent;
    opacity: 1;
  }
  :where(select:is([multiple], [size])) optgroup {
    font-weight: bolder;
  }
  :where(select:is([multiple], [size])) optgroup option {
    padding-inline-start: 20px;
  }
  ::file-selector-button {
    margin-inline-end: 4px;
  }
  ::-moz-placeholder {
    opacity: 1;
  }
  ::placeholder {
    opacity: 1;
  }
  @supports (not (-webkit-appearance: -apple-pay-button))  or (contain-intrinsic-size: 1px) {
    ::-moz-placeholder {
      color: currentcolor;
      @supports (color: color-mix(in lab, red, red)) {
        color: color-mix(in oklab, currentcolor 50%, transparent);
      }
    }
    ::placeholder {
      color: currentcolor;
      @supports (color: color-mix(in lab, red, red)) {
        color: color-mix(in oklab, currentcolor 50%, transparent);
      }
    }
  }
  textarea {
    resize: vertical;
  }
  ::-webkit-search-decoration {
    -webkit-appearance: none;
  }
  ::-webkit-date-and-time-value {
    min-height: 1lh;
    text-align: inherit;
  }
  ::-webkit-datetime-edit {
    display: inline-flex;
  }
  ::-webkit-datetime-edit-fields-wrapper {
    padding: 0;
  }
  ::-webkit-datetime-edit, ::-webkit-datetime-edit-year-field, ::-webkit-datetime-edit-month-field, ::-webkit-datetime-edit-day-field, ::-webkit-datetime-edit-hour-field, ::-webkit-datetime-edit-minute-field, ::-webkit-datetime-edit-second-field, ::-webkit-datetime-edit-millisecond-field, ::-webkit-datetime-edit-meridiem-field {
    padding-block: 0;
  }
  ::-webkit-calendar-picker-indicator {
    line-height: 1;
  }
  :-moz-ui-invalid {
    box-shadow: none;
  }
  button, input:where([type="button"], [type="reset"], [type="submit"]), ::file-selector-button {
    -webkit-appearance: button;
       -moz-appearance: button;
            appearance: button;
  }
  ::-webkit-inner-spin-button, ::-webkit-outer-spin-button {
    height: auto;
  }
  [hidden]:where(:not([hidden="until-found"])) {
    display: none !important;
  }
}
@layer utilities {
  .pointer-events-auto {
    pointer-events: auto;
  }
  .pointer-events-bounding-box {
    pointer-events: bounding-box;
  }
  .pointer-events-none {
    pointer-events: none;
  }
  .collapse {
    visibility: collapse;
  }
  .visible {
    visibility: visible;
  }
  .absolute {
    position: absolute;
  }
  .fixed {
    position: fixed;
  }
  .relative {
    position: relative;
  }
  .static {
    position: static;
  }
  .inset-0 {
    inset: calc(var(--spacing) * 0);
  }
  .inset-x-1 {
    inset-inline: calc(var(--spacing) * 1);
  }
  .inset-y-0 {
    inset-block: calc(var(--spacing) * 0);
  }
  .start {
    inset-inline-start: var(--spacing);
  }
  .end {
    inset-inline-end: var(--spacing);
  }
  .-top-1 {
    top: calc(var(--spacing) * -1);
  }
  .-top-2\\.5 {
    top: calc(var(--spacing) * -2.5);
  }
  .top-0 {
    top: calc(var(--spacing) * 0);
  }
  .top-0\\.5 {
    top: calc(var(--spacing) * 0.5);
  }
  .top-1\\/2 {
    top: calc(1 / 2 * 100%);
  }
  .top-2 {
    top: calc(var(--spacing) * 2);
  }
  .-right-1 {
    right: calc(var(--spacing) * -1);
  }
  .-right-2\\.5 {
    right: calc(var(--spacing) * -2.5);
  }
  .right-0 {
    right: calc(var(--spacing) * 0);
  }
  .right-0\\.5 {
    right: calc(var(--spacing) * 0.5);
  }
  .right-2 {
    right: calc(var(--spacing) * 2);
  }
  .right-4 {
    right: calc(var(--spacing) * 4);
  }
  .bottom-0 {
    bottom: calc(var(--spacing) * 0);
  }
  .bottom-4 {
    bottom: calc(var(--spacing) * 4);
  }
  .left-0 {
    left: calc(var(--spacing) * 0);
  }
  .left-3 {
    left: calc(var(--spacing) * 3);
  }
  .z-10 {
    z-index: 10;
  }
  .z-50 {
    z-index: 50;
  }
  .z-100 {
    z-index: 100;
  }
  .z-\\[214748365\\] {
    z-index: 214748365;
  }
  .z-\\[214748367\\] {
    z-index: 214748367;
  }
  .z-\\[124124124124\\] {
    z-index: 124124124124;
  }
  .container {
    width: 100%;
    @media (width >= 640px) {
      max-width: 640px;
    }
    @media (width >= 768px) {
      max-width: 768px;
    }
    @media (width >= 1024px) {
      max-width: 1024px;
    }
    @media (width >= 1280px) {
      max-width: 1280px;
    }
    @media (width >= 1536px) {
      max-width: 1536px;
    }
  }
  .m-\\[2px\\] {
    margin: 2px;
  }
  .mx-0\\.5 {
    margin-inline: calc(var(--spacing) * 0.5);
  }
  .mt-0\\.5 {
    margin-top: calc(var(--spacing) * 0.5);
  }
  .mt-1 {
    margin-top: calc(var(--spacing) * 1);
  }
  .mt-4 {
    margin-top: calc(var(--spacing) * 4);
  }
  .mr-0\\.5 {
    margin-right: calc(var(--spacing) * 0.5);
  }
  .mr-1 {
    margin-right: calc(var(--spacing) * 1);
  }
  .mr-1\\.5 {
    margin-right: calc(var(--spacing) * 1.5);
  }
  .mr-16 {
    margin-right: calc(var(--spacing) * 16);
  }
  .mr-auto {
    margin-right: auto;
  }
  .mb-1\\.5 {
    margin-bottom: calc(var(--spacing) * 1.5);
  }
  .mb-2 {
    margin-bottom: calc(var(--spacing) * 2);
  }
  .mb-3 {
    margin-bottom: calc(var(--spacing) * 3);
  }
  .mb-4 {
    margin-bottom: calc(var(--spacing) * 4);
  }
  .mb-px {
    margin-bottom: 1px;
  }
  .\\!ml-0 {
    margin-left: calc(var(--spacing) * 0) !important;
  }
  .ml-1 {
    margin-left: calc(var(--spacing) * 1);
  }
  .ml-1\\.5 {
    margin-left: calc(var(--spacing) * 1.5);
  }
  .ml-auto {
    margin-left: auto;
  }
  .block {
    display: block;
  }
  .contents {
    display: contents;
  }
  .flex {
    display: flex;
  }
  .hidden {
    display: none;
  }
  .inline {
    display: inline;
  }
  .aspect-square {
    aspect-ratio: 1 / 1;
  }
  .h-1 {
    height: calc(var(--spacing) * 1);
  }
  .h-4 {
    height: calc(var(--spacing) * 4);
  }
  .h-4\\/5 {
    height: calc(4 / 5 * 100%);
  }
  .h-6 {
    height: calc(var(--spacing) * 6);
  }
  .h-7 {
    height: calc(var(--spacing) * 7);
  }
  .h-8 {
    height: calc(var(--spacing) * 8);
  }
  .h-10 {
    height: calc(var(--spacing) * 10);
  }
  .h-12 {
    height: calc(var(--spacing) * 12);
  }
  .h-\\[28px\\] {
    height: 28px;
  }
  .h-\\[48px\\] {
    height: 48px;
  }
  .h-\\[50px\\] {
    height: 50px;
  }
  .h-\\[150px\\] {
    height: 150px;
  }
  .h-\\[235px\\] {
    height: 235px;
  }
  .h-\\[calc\\(100\\%-25px\\)\\] {
    height: calc(100% - 25px);
  }
  .h-\\[calc\\(100\\%-40px\\)\\] {
    height: calc(100% - 40px);
  }
  .h-\\[calc\\(100\\%-48px\\)\\] {
    height: calc(100% - 48px);
  }
  .h-\\[calc\\(100\\%-150px\\)\\] {
    height: calc(100% - 150px);
  }
  .h-\\[calc\\(100\\%-200px\\)\\] {
    height: calc(100% - 200px);
  }
  .h-fit {
    height: -moz-fit-content;
    height: fit-content;
  }
  .h-full {
    height: 100%;
  }
  .h-screen {
    height: 100vh;
  }
  .max-h-0 {
    max-height: calc(var(--spacing) * 0);
  }
  .max-h-9 {
    max-height: calc(var(--spacing) * 9);
  }
  .max-h-40 {
    max-height: calc(var(--spacing) * 40);
  }
  .min-h-9 {
    min-height: calc(var(--spacing) * 9);
  }
  .min-h-\\[48px\\] {
    min-height: 48px;
  }
  .min-h-fit {
    min-height: -moz-fit-content;
    min-height: fit-content;
  }
  .w-1 {
    width: calc(var(--spacing) * 1);
  }
  .w-1\\/2 {
    width: calc(1 / 2 * 100%);
  }
  .w-1\\/3 {
    width: calc(1 / 3 * 100%);
  }
  .w-2\\/4 {
    width: calc(2 / 4 * 100%);
  }
  .w-3 {
    width: calc(var(--spacing) * 3);
  }
  .w-4 {
    width: calc(var(--spacing) * 4);
  }
  .w-4\\/5 {
    width: calc(4 / 5 * 100%);
  }
  .w-6 {
    width: calc(var(--spacing) * 6);
  }
  .w-80 {
    width: calc(var(--spacing) * 80);
  }
  .w-\\[20px\\] {
    width: 20px;
  }
  .w-\\[72px\\] {
    width: 72px;
  }
  .w-\\[90\\%\\] {
    width: 90%;
  }
  .w-\\[calc\\(100\\%-200px\\)\\] {
    width: calc(100% - 200px);
  }
  .w-fit {
    width: -moz-fit-content;
    width: fit-content;
  }
  .w-full {
    width: 100%;
  }
  .w-px {
    width: 1px;
  }
  .w-screen {
    width: 100vw;
  }
  .max-w-md {
    max-width: var(--container-md);
  }
  .min-w-0 {
    min-width: calc(var(--spacing) * 0);
  }
  .min-w-\\[200px\\] {
    min-width: 200px;
  }
  .min-w-fit {
    min-width: -moz-fit-content;
    min-width: fit-content;
  }
  .flex-1 {
    flex: 1;
  }
  .shrink-0 {
    flex-shrink: 0;
  }
  .grow {
    flex-grow: 1;
  }
  .-translate-y-1\\/2 {
    --tw-translate-y: calc(calc(1 / 2 * 100%) * -1);
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
  .-translate-y-\\[200\\%\\] {
    --tw-translate-y: calc(200% * -1);
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
  .translate-y-0 {
    --tw-translate-y: calc(var(--spacing) * 0);
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
  .scale-110 {
    --tw-scale-x: 110%;
    --tw-scale-y: 110%;
    --tw-scale-z: 110%;
    scale: var(--tw-scale-x) var(--tw-scale-y);
  }
  .-rotate-90 {
    rotate: calc(90deg * -1);
  }
  .rotate-90 {
    rotate: 90deg;
  }
  .rotate-180 {
    rotate: 180deg;
  }
  .transform {
    transform: var(--tw-rotate-x,) var(--tw-rotate-y,) var(--tw-rotate-z,) var(--tw-skew-x,) var(--tw-skew-y,);
  }
  .animate-fade-in {
    animation: fadeIn ease-in forwards;
  }
  .cursor-default {
    cursor: default;
  }
  .cursor-e-resize {
    cursor: e-resize;
  }
  .cursor-ew-resize {
    cursor: ew-resize;
  }
  .cursor-ew-resize {
    cursor: ew-resize;
  }
  .cursor-move {
    cursor: move;
  }
  .cursor-move {
    cursor: move;
  }
  .cursor-nesw-resize {
    cursor: nesw-resize;
  }
  .cursor-nesw-resize {
    cursor: nesw-resize;
  }
  .cursor-ns-resize {
    cursor: ns-resize;
  }
  .cursor-ns-resize {
    cursor: ns-resize;
  }
  .cursor-nwse-resize {
    cursor: nwse-resize;
  }
  .cursor-nwse-resize {
    cursor: nwse-resize;
  }
  .cursor-pointer {
    cursor: pointer;
  }
  .cursor-w-resize {
    cursor: w-resize;
  }
  .\\[touch-action\\:none\\] {
    touch-action: none;
  }
  .resize {
    resize: both;
  }
  .flex-col {
    flex-direction: column;
  }
  .items-center {
    align-items: center;
  }
  .items-end {
    align-items: flex-end;
  }
  .items-start {
    align-items: flex-start;
  }
  .items-stretch {
    align-items: stretch;
  }
  .justify-between {
    justify-content: space-between;
  }
  .justify-center {
    justify-content: center;
  }
  .justify-end {
    justify-content: flex-end;
  }
  .justify-start {
    justify-content: flex-start;
  }
  .gap-0\\.5 {
    gap: calc(var(--spacing) * 0.5);
  }
  .gap-1 {
    gap: calc(var(--spacing) * 1);
  }
  .gap-1\\.5 {
    gap: calc(var(--spacing) * 1.5);
  }
  .gap-2 {
    gap: calc(var(--spacing) * 2);
  }
  .gap-4 {
    gap: calc(var(--spacing) * 4);
  }
  .space-y-1\\.5 {
    :where(& > :not(:last-child)) {
      --tw-space-y-reverse: 0;
      margin-block-start: calc(calc(var(--spacing) * 1.5) * var(--tw-space-y-reverse));
      margin-block-end: calc(calc(var(--spacing) * 1.5) * calc(1 - var(--tw-space-y-reverse)));
    }
  }
  .gap-x-0\\.5 {
    -moz-column-gap: calc(var(--spacing) * 0.5);
         column-gap: calc(var(--spacing) * 0.5);
  }
  .gap-x-1 {
    -moz-column-gap: calc(var(--spacing) * 1);
         column-gap: calc(var(--spacing) * 1);
  }
  .gap-x-1\\.5 {
    -moz-column-gap: calc(var(--spacing) * 1.5);
         column-gap: calc(var(--spacing) * 1.5);
  }
  .gap-x-2 {
    -moz-column-gap: calc(var(--spacing) * 2);
         column-gap: calc(var(--spacing) * 2);
  }
  .gap-x-3 {
    -moz-column-gap: calc(var(--spacing) * 3);
         column-gap: calc(var(--spacing) * 3);
  }
  .gap-x-4 {
    -moz-column-gap: calc(var(--spacing) * 4);
         column-gap: calc(var(--spacing) * 4);
  }
  .gap-y-0\\.5 {
    row-gap: calc(var(--spacing) * 0.5);
  }
  .gap-y-1 {
    row-gap: calc(var(--spacing) * 1);
  }
  .gap-y-2 {
    row-gap: calc(var(--spacing) * 2);
  }
  .gap-y-4 {
    row-gap: calc(var(--spacing) * 4);
  }
  .divide-y {
    :where(& > :not(:last-child)) {
      --tw-divide-y-reverse: 0;
      border-bottom-style: var(--tw-border-style);
      border-top-style: var(--tw-border-style);
      border-top-width: calc(1px * var(--tw-divide-y-reverse));
      border-bottom-width: calc(1px * calc(1 - var(--tw-divide-y-reverse)));
    }
  }
  .divide-zinc-800 {
    :where(& > :not(:last-child)) {
      border-color: var(--color-zinc-800);
    }
  }
  .place-self-center {
    place-self: center;
  }
  .self-end {
    align-self: flex-end;
  }
  .truncate {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .\\!overflow-visible {
    overflow: visible !important;
  }
  .overflow-auto {
    overflow: auto;
  }
  .overflow-hidden {
    overflow: hidden;
  }
  .overflow-x-auto {
    overflow-x: auto;
  }
  .overflow-x-hidden {
    overflow-x: hidden;
  }
  .overflow-y-auto {
    overflow-y: auto;
  }
  .rounded {
    border-radius: 4px;
  }
  .rounded-full {
    border-radius: calc(infinity * 1px);
  }
  .rounded-lg {
    border-radius: var(--radius-lg);
  }
  .rounded-md {
    border-radius: var(--radius-md);
  }
  .rounded-sm {
    border-radius: var(--radius-sm);
  }
  .rounded-t-lg {
    border-top-left-radius: var(--radius-lg);
    border-top-right-radius: var(--radius-lg);
  }
  .rounded-t-sm {
    border-top-left-radius: var(--radius-sm);
    border-top-right-radius: var(--radius-sm);
  }
  .rounded-l-md {
    border-top-left-radius: var(--radius-md);
    border-bottom-left-radius: var(--radius-md);
  }
  .rounded-l-sm {
    border-top-left-radius: var(--radius-sm);
    border-bottom-left-radius: var(--radius-sm);
  }
  .rounded-tl-lg {
    border-top-left-radius: var(--radius-lg);
  }
  .rounded-r-md {
    border-top-right-radius: var(--radius-md);
    border-bottom-right-radius: var(--radius-md);
  }
  .rounded-r-sm {
    border-top-right-radius: var(--radius-sm);
    border-bottom-right-radius: var(--radius-sm);
  }
  .rounded-tr-lg {
    border-top-right-radius: var(--radius-lg);
  }
  .rounded-br-lg {
    border-bottom-right-radius: var(--radius-lg);
  }
  .rounded-bl-lg {
    border-bottom-left-radius: var(--radius-lg);
  }
  .border {
    border-style: var(--tw-border-style);
    border-width: 1px;
  }
  .border-4 {
    border-style: var(--tw-border-style);
    border-width: 4px;
  }
  .border-t {
    border-top-style: var(--tw-border-style);
    border-top-width: 1px;
  }
  .border-r {
    border-right-style: var(--tw-border-style);
    border-right-width: 1px;
  }
  .border-b {
    border-bottom-style: var(--tw-border-style);
    border-bottom-width: 1px;
  }
  .border-l {
    border-left-style: var(--tw-border-style);
    border-left-width: 1px;
  }
  .border-l-0 {
    border-left-style: var(--tw-border-style);
    border-left-width: 0px;
  }
  .border-l-1 {
    border-left-style: var(--tw-border-style);
    border-left-width: 1px;
  }
  .border-none {
    --tw-border-style: none;
    border-style: none;
  }
  .\\!border-red-500 {
    border-color: var(--color-red-500) !important;
  }
  .border-\\[\\#1e1e1e\\] {
    border-color: #1e1e1e;
  }
  .border-\\[\\#222\\] {
    border-color: #222;
  }
  .border-\\[\\#333\\] {
    border-color: #333;
  }
  .border-\\[\\#27272A\\] {
    border-color: #27272A;
  }
  .border-transparent {
    border-color: transparent;
  }
  .border-zinc-800 {
    border-color: var(--color-zinc-800);
  }
  .bg-\\[\\#0A0A0A\\] {
    background-color: #0A0A0A;
  }
  .bg-\\[\\#1D3A66\\] {
    background-color: #1D3A66;
  }
  .bg-\\[\\#1E1E1E\\] {
    background-color: #1E1E1E;
  }
  .bg-\\[\\#1a2a1a\\] {
    background-color: #1a2a1a;
  }
  .bg-\\[\\#1e1e1e\\] {
    background-color: #1e1e1e;
  }
  .bg-\\[\\#2a1515\\] {
    background-color: #2a1515;
  }
  .bg-\\[\\#4b4b4b\\] {
    background-color: #4b4b4b;
  }
  .bg-\\[\\#5f3f9a\\] {
    background-color: #5f3f9a;
  }
  .bg-\\[\\#5f3f9a\\]\\/40 {
    background-color: color-mix(in oklab, #5f3f9a 40%, transparent);
  }
  .bg-\\[\\#6a369e\\] {
    background-color: #6a369e;
  }
  .bg-\\[\\#8e61e3\\] {
    background-color: #8e61e3;
  }
  .bg-\\[\\#7521c8\\] {
    background-color: #7521c8;
  }
  .bg-\\[\\#18181B\\] {
    background-color: #18181B;
  }
  .bg-\\[\\#18181B\\]\\/50 {
    background-color: color-mix(in oklab, #18181B 50%, transparent);
  }
  .bg-\\[\\#27272A\\] {
    background-color: #27272A;
  }
  .bg-\\[\\#44444a\\] {
    background-color: #44444a;
  }
  .bg-\\[\\#141414\\] {
    background-color: #141414;
  }
  .bg-\\[\\#214379d4\\] {
    background-color: #214379d4;
  }
  .bg-\\[\\#412162\\] {
    background-color: #412162;
  }
  .bg-\\[\\#EFD81A\\] {
    background-color: #EFD81A;
  }
  .bg-\\[\\#b77116\\] {
    background-color: #b77116;
  }
  .bg-\\[\\#b94040\\] {
    background-color: #b94040;
  }
  .bg-\\[\\#d36cff\\] {
    background-color: #d36cff;
  }
  .bg-\\[\\#efd81a6b\\] {
    background-color: #efd81a6b;
  }
  .bg-black {
    background-color: var(--color-black);
  }
  .bg-black\\/40 {
    background-color: color-mix(in srgb, #000 40%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-black) 40%, transparent);
    }
  }
  .bg-green-500\\/50 {
    background-color: color-mix(in srgb, oklch(72.3% 0.219 149.579) 50%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-green-500) 50%, transparent);
    }
  }
  .bg-green-500\\/60 {
    background-color: color-mix(in srgb, oklch(72.3% 0.219 149.579) 60%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-green-500) 60%, transparent);
    }
  }
  .bg-neutral-700 {
    background-color: var(--color-neutral-700);
  }
  .bg-purple-500 {
    background-color: var(--color-purple-500);
  }
  .bg-purple-500\\/90 {
    background-color: color-mix(in srgb, oklch(62.7% 0.265 303.9) 90%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-purple-500) 90%, transparent);
    }
  }
  .bg-purple-800 {
    background-color: var(--color-purple-800);
  }
  .bg-red-500 {
    background-color: var(--color-red-500);
  }
  .bg-red-500\\/90 {
    background-color: color-mix(in srgb, oklch(63.7% 0.237 25.331) 90%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-red-500) 90%, transparent);
    }
  }
  .bg-red-950\\/50 {
    background-color: color-mix(in srgb, oklch(25.8% 0.092 26.042) 50%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-red-950) 50%, transparent);
    }
  }
  .bg-transparent {
    background-color: transparent;
  }
  .bg-white {
    background-color: var(--color-white);
  }
  .bg-yellow-300 {
    background-color: var(--color-yellow-300);
  }
  .bg-zinc-800 {
    background-color: var(--color-zinc-800);
  }
  .bg-zinc-900\\/30 {
    background-color: color-mix(in srgb, oklch(21% 0.006 285.885) 30%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-zinc-900) 30%, transparent);
    }
  }
  .bg-zinc-900\\/50 {
    background-color: color-mix(in srgb, oklch(21% 0.006 285.885) 50%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-zinc-900) 50%, transparent);
    }
  }
  .p-0 {
    padding: calc(var(--spacing) * 0);
  }
  .p-1 {
    padding: calc(var(--spacing) * 1);
  }
  .p-2 {
    padding: calc(var(--spacing) * 2);
  }
  .p-3 {
    padding: calc(var(--spacing) * 3);
  }
  .p-4 {
    padding: calc(var(--spacing) * 4);
  }
  .p-5 {
    padding: calc(var(--spacing) * 5);
  }
  .p-6 {
    padding: calc(var(--spacing) * 6);
  }
  .px-1 {
    padding-inline: calc(var(--spacing) * 1);
  }
  .px-1\\.5 {
    padding-inline: calc(var(--spacing) * 1.5);
  }
  .px-2 {
    padding-inline: calc(var(--spacing) * 2);
  }
  .px-2\\.5 {
    padding-inline: calc(var(--spacing) * 2.5);
  }
  .px-3 {
    padding-inline: calc(var(--spacing) * 3);
  }
  .px-4 {
    padding-inline: calc(var(--spacing) * 4);
  }
  .py-0\\.5 {
    padding-block: calc(var(--spacing) * 0.5);
  }
  .py-1 {
    padding-block: calc(var(--spacing) * 1);
  }
  .py-1\\.5 {
    padding-block: calc(var(--spacing) * 1.5);
  }
  .py-2 {
    padding-block: calc(var(--spacing) * 2);
  }
  .py-3 {
    padding-block: calc(var(--spacing) * 3);
  }
  .py-4 {
    padding-block: calc(var(--spacing) * 4);
  }
  .py-\\[1px\\] {
    padding-block: 1px;
  }
  .py-\\[3px\\] {
    padding-block: 3px;
  }
  .py-\\[5px\\] {
    padding-block: 5px;
  }
  .pt-0 {
    padding-top: calc(var(--spacing) * 0);
  }
  .pt-2 {
    padding-top: calc(var(--spacing) * 2);
  }
  .pt-5 {
    padding-top: calc(var(--spacing) * 5);
  }
  .pr-1 {
    padding-right: calc(var(--spacing) * 1);
  }
  .pr-1\\.5 {
    padding-right: calc(var(--spacing) * 1.5);
  }
  .pr-2 {
    padding-right: calc(var(--spacing) * 2);
  }
  .pr-2\\.5 {
    padding-right: calc(var(--spacing) * 2.5);
  }
  .pb-2 {
    padding-bottom: calc(var(--spacing) * 2);
  }
  .pl-1 {
    padding-left: calc(var(--spacing) * 1);
  }
  .pl-2 {
    padding-left: calc(var(--spacing) * 2);
  }
  .pl-2\\.5 {
    padding-left: calc(var(--spacing) * 2.5);
  }
  .pl-3 {
    padding-left: calc(var(--spacing) * 3);
  }
  .pl-5 {
    padding-left: calc(var(--spacing) * 5);
  }
  .pl-6 {
    padding-left: calc(var(--spacing) * 6);
  }
  .text-left {
    text-align: left;
  }
  .font-mono {
    font-family: Menlo, Consolas, Monaco, Liberation Mono, Lucida Console, monospace;
  }
  .text-sm {
    font-size: var(--text-sm);
    line-height: var(--tw-leading, var(--text-sm--line-height));
  }
  .text-xs {
    font-size: var(--text-xs);
    line-height: var(--tw-leading, var(--text-xs--line-height));
  }
  .text-\\[8px\\] {
    font-size: 8px;
  }
  .text-\\[10px\\] {
    font-size: 10px;
  }
  .text-\\[11px\\] {
    font-size: 11px;
  }
  .text-\\[13px\\] {
    font-size: 13px;
  }
  .text-\\[14px\\] {
    font-size: 14px;
  }
  .text-\\[17px\\] {
    font-size: 17px;
  }
  .leading-6 {
    --tw-leading: calc(var(--spacing) * 6);
    line-height: calc(var(--spacing) * 6);
  }
  .leading-none {
    --tw-leading: 1;
    line-height: 1;
  }
  .font-bold {
    --tw-font-weight: var(--font-weight-bold);
    font-weight: var(--font-weight-bold);
  }
  .font-medium {
    --tw-font-weight: var(--font-weight-medium);
    font-weight: var(--font-weight-medium);
  }
  .font-semibold {
    --tw-font-weight: var(--font-weight-semibold);
    font-weight: var(--font-weight-semibold);
  }
  .tracking-wide {
    --tw-tracking: var(--tracking-wide);
    letter-spacing: var(--tracking-wide);
  }
  .text-wrap {
    text-wrap: wrap;
  }
  .break-words {
    overflow-wrap: break-word;
  }
  .break-all {
    word-break: break-all;
  }
  .whitespace-nowrap {
    white-space: nowrap;
  }
  .whitespace-pre-wrap {
    white-space: pre-wrap;
  }
  .text-\\[\\#4ade80\\] {
    color: #4ade80;
  }
  .text-\\[\\#5a5a5a\\] {
    color: #5a5a5a;
  }
  .text-\\[\\#6E6E77\\] {
    color: #6E6E77;
  }
  .text-\\[\\#6F6F78\\] {
    color: #6F6F78;
  }
  .text-\\[\\#8E61E3\\] {
    color: #8E61E3;
  }
  .text-\\[\\#666\\] {
    color: #666;
  }
  .text-\\[\\#888\\] {
    color: #888;
  }
  .text-\\[\\#999\\] {
    color: #999;
  }
  .text-\\[\\#7346a0\\] {
    color: #7346a0;
  }
  .text-\\[\\#65656D\\] {
    color: #65656D;
  }
  .text-\\[\\#737373\\] {
    color: #737373;
  }
  .text-\\[\\#A1A1AA\\] {
    color: #A1A1AA;
  }
  .text-\\[\\#A855F7\\] {
    color: #A855F7;
  }
  .text-\\[\\#E4E4E7\\] {
    color: #E4E4E7;
  }
  .text-\\[\\#d36cff\\] {
    color: #d36cff;
  }
  .text-\\[\\#f87171\\] {
    color: #f87171;
  }
  .text-black {
    color: var(--color-black);
  }
  .text-gray-100 {
    color: var(--color-gray-100);
  }
  .text-gray-300 {
    color: var(--color-gray-300);
  }
  .text-gray-400 {
    color: var(--color-gray-400);
  }
  .text-gray-500 {
    color: var(--color-gray-500);
  }
  .text-green-500 {
    color: var(--color-green-500);
  }
  .text-neutral-300 {
    color: var(--color-neutral-300);
  }
  .text-neutral-400 {
    color: var(--color-neutral-400);
  }
  .text-neutral-500 {
    color: var(--color-neutral-500);
  }
  .text-purple-400 {
    color: var(--color-purple-400);
  }
  .text-red-300 {
    color: var(--color-red-300);
  }
  .text-red-400 {
    color: var(--color-red-400);
  }
  .text-red-500 {
    color: var(--color-red-500);
  }
  .text-white {
    color: var(--color-white);
  }
  .text-white\\/30 {
    color: color-mix(in srgb, #fff 30%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      color: color-mix(in oklab, var(--color-white) 30%, transparent);
    }
  }
  .text-white\\/70 {
    color: color-mix(in srgb, #fff 70%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      color: color-mix(in oklab, var(--color-white) 70%, transparent);
    }
  }
  .text-yellow-300 {
    color: var(--color-yellow-300);
  }
  .text-yellow-500 {
    color: var(--color-yellow-500);
  }
  .text-zinc-200 {
    color: var(--color-zinc-200);
  }
  .text-zinc-400 {
    color: var(--color-zinc-400);
  }
  .text-zinc-500 {
    color: var(--color-zinc-500);
  }
  .text-zinc-600 {
    color: var(--color-zinc-600);
  }
  .uppercase {
    text-transform: uppercase;
  }
  .italic {
    font-style: italic;
  }
  .opacity-0 {
    opacity: 0%;
  }
  .opacity-50 {
    opacity: 50%;
  }
  .opacity-100 {
    opacity: 100%;
  }
  .shadow-lg {
    --tw-shadow: 0 10px 15px -3px var(--tw-shadow-color, rgb(0 0 0 / 0.1)), 0 4px 6px -4px var(--tw-shadow-color, rgb(0 0 0 / 0.1));
    box-shadow: var(--tw-inset-shadow), var(--tw-inset-ring-shadow), var(--tw-ring-offset-shadow), var(--tw-ring-shadow), var(--tw-shadow);
  }
  .ring-1 {
    --tw-ring-shadow: var(--tw-ring-inset,) 0 0 0 calc(1px + var(--tw-ring-offset-width)) var(--tw-ring-color, currentcolor);
    box-shadow: var(--tw-inset-shadow), var(--tw-inset-ring-shadow), var(--tw-ring-offset-shadow), var(--tw-ring-shadow), var(--tw-shadow);
  }
  .ring-white\\/\\[0\\.08\\] {
    --tw-ring-color: color-mix(in srgb, #fff 8%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      --tw-ring-color: color-mix(in oklab, var(--color-white) 8%, transparent);
    }
  }
  .outline {
    outline-style: var(--tw-outline-style);
    outline-width: 1px;
  }
  .filter {
    filter: var(--tw-blur,) var(--tw-brightness,) var(--tw-contrast,) var(--tw-grayscale,) var(--tw-hue-rotate,) var(--tw-invert,) var(--tw-saturate,) var(--tw-sepia,) var(--tw-drop-shadow,);
  }
  .backdrop-blur-sm {
    --tw-backdrop-blur: blur(var(--blur-sm));
    backdrop-filter: var(--tw-backdrop-blur,) var(--tw-backdrop-brightness,) var(--tw-backdrop-contrast,) var(--tw-backdrop-grayscale,) var(--tw-backdrop-hue-rotate,) var(--tw-backdrop-invert,) var(--tw-backdrop-opacity,) var(--tw-backdrop-saturate,) var(--tw-backdrop-sepia,);
  }
  .transition {
    transition-property: color, background-color, border-color, outline-color, text-decoration-color, fill, stroke, --tw-gradient-from, --tw-gradient-via, --tw-gradient-to, opacity, box-shadow, transform, translate, scale, rotate, filter, backdrop-filter, display, content-visibility, overlay, pointer-events;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-\\[border-radius\\] {
    transition-property: border-radius;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-\\[color\\,transform\\] {
    transition-property: color,transform;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-\\[max-height\\] {
    transition-property: max-height;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-\\[opacity\\] {
    transition-property: opacity;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-all {
    transition-property: all;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-colors {
    transition-property: color, background-color, border-color, outline-color, text-decoration-color, fill, stroke, --tw-gradient-from, --tw-gradient-via, --tw-gradient-to;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-opacity {
    transition-property: opacity;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-transform {
    transition-property: transform, translate, scale, rotate;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  .transition-none {
    transition-property: none;
  }
  .delay-0 {
    transition-delay: 0ms;
  }
  .delay-150 {
    transition-delay: 150ms;
  }
  .delay-300 {
    transition-delay: 300ms;
  }
  .\\!duration-0 {
    --tw-duration: 0ms !important;
    transition-duration: 0ms !important;
  }
  .duration-0 {
    --tw-duration: 0ms;
    transition-duration: 0ms;
  }
  .duration-120 {
    --tw-duration: 120ms;
    transition-duration: 120ms;
  }
  .duration-200 {
    --tw-duration: 200ms;
    transition-duration: 200ms;
  }
  .duration-300 {
    --tw-duration: 300ms;
    transition-duration: 300ms;
  }
  .ease-\\[cubic-bezier\\(0\\.25\\,0\\.1\\,0\\.25\\,1\\)\\] {
    --tw-ease: cubic-bezier(0.25,0.1,0.25,1);
    transition-timing-function: cubic-bezier(0.25,0.1,0.25,1);
  }
  .ease-in {
    --tw-ease: var(--ease-in);
    transition-timing-function: var(--ease-in);
  }
  .ease-in-out {
    --tw-ease: var(--ease-in-out);
    transition-timing-function: var(--ease-in-out);
  }
  .ease-out {
    --tw-ease: var(--ease-out);
    transition-timing-function: var(--ease-out);
  }
  .will-change-transform {
    will-change: transform;
  }
  .select-none {
    -webkit-user-select: none;
    -moz-user-select: none;
         user-select: none;
  }
  .animation-delay-0 {
    animation-delay: 0s;
  }
  .animation-delay-100 {
    animation-delay: .1s;
  }
  .animation-delay-150 {
    animation-delay: .15s;
  }
  .animation-delay-200 {
    animation-delay: .2s;
  }
  .animation-delay-300 {
    animation-delay: .3s;
  }
  .animation-delay-500 {
    animation-delay: .5s;
  }
  .animation-delay-700 {
    animation-delay: .7s;
  }
  .animation-delay-1000 {
    animation-delay: 1s;
  }
  .animation-duration-0 {
    animation-duration: 0s;
  }
  .animation-duration-100 {
    animation-duration: .1s;
  }
  .animation-duration-200 {
    animation-duration: .2s;
  }
  .animation-duration-300 {
    animation-duration: .3s;
  }
  .animation-duration-500 {
    animation-duration: .5s;
  }
  .animation-duration-700 {
    animation-duration: .7s;
  }
  .animation-duration-1000 {
    animation-duration: 1s;
  }
  .group-hover\\:bg-\\[\\#5b2d89\\] {
    &:is(:where(.group):hover *) {
      @media (hover: hover) {
        background-color: #5b2d89;
      }
    }
  }
  .group-hover\\:bg-\\[\\#6a6a6a\\] {
    &:is(:where(.group):hover *) {
      @media (hover: hover) {
        background-color: #6a6a6a;
      }
    }
  }
  .group-hover\\:bg-\\[\\#21437982\\] {
    &:is(:where(.group):hover *) {
      @media (hover: hover) {
        background-color: #21437982;
      }
    }
  }
  .group-hover\\:bg-\\[\\#efda1a2f\\] {
    &:is(:where(.group):hover *) {
      @media (hover: hover) {
        background-color: #efda1a2f;
      }
    }
  }
  .group-hover\\:opacity-100 {
    &:is(:where(.group):hover *) {
      @media (hover: hover) {
        opacity: 100%;
      }
    }
  }
  .peer-hover\\/bottom\\:rounded-b-none {
    &:is(:where(.peer\\/bottom):hover ~ *) {
      @media (hover: hover) {
        border-bottom-right-radius: 0;
        border-bottom-left-radius: 0;
      }
    }
  }
  .peer-hover\\/left\\:rounded-l-none {
    &:is(:where(.peer\\/left):hover ~ *) {
      @media (hover: hover) {
        border-top-left-radius: 0;
        border-bottom-left-radius: 0;
      }
    }
  }
  .peer-hover\\/right\\:rounded-r-none {
    &:is(:where(.peer\\/right):hover ~ *) {
      @media (hover: hover) {
        border-top-right-radius: 0;
        border-bottom-right-radius: 0;
      }
    }
  }
  .peer-hover\\/top\\:rounded-t-none {
    &:is(:where(.peer\\/top):hover ~ *) {
      @media (hover: hover) {
        border-top-left-radius: 0;
        border-top-right-radius: 0;
      }
    }
  }
  .after\\:absolute {
    &::after {
      content: var(--tw-content);
      position: absolute;
    }
  }
  .after\\:inset-0 {
    &::after {
      content: var(--tw-content);
      inset: calc(var(--spacing) * 0);
    }
  }
  .after\\:top-\\[100\\%\\] {
    &::after {
      content: var(--tw-content);
      top: 100%;
    }
  }
  .after\\:left-1\\/2 {
    &::after {
      content: var(--tw-content);
      left: calc(1 / 2 * 100%);
    }
  }
  .after\\:h-\\[6px\\] {
    &::after {
      content: var(--tw-content);
      height: 6px;
    }
  }
  .after\\:w-\\[10px\\] {
    &::after {
      content: var(--tw-content);
      width: 10px;
    }
  }
  .after\\:-translate-x-1\\/2 {
    &::after {
      content: var(--tw-content);
      --tw-translate-x: calc(calc(1 / 2 * 100%) * -1);
      translate: var(--tw-translate-x) var(--tw-translate-y);
    }
  }
  .after\\:animate-\\[fadeOut_1s_ease-out_forwards\\] {
    &::after {
      content: var(--tw-content);
      animation: fadeOut 1s ease-out forwards;
    }
  }
  .after\\:border-t-\\[6px\\] {
    &::after {
      content: var(--tw-content);
      border-top-style: var(--tw-border-style);
      border-top-width: 6px;
    }
  }
  .after\\:border-r-\\[5px\\] {
    &::after {
      content: var(--tw-content);
      border-right-style: var(--tw-border-style);
      border-right-width: 5px;
    }
  }
  .after\\:border-l-\\[5px\\] {
    &::after {
      content: var(--tw-content);
      border-left-style: var(--tw-border-style);
      border-left-width: 5px;
    }
  }
  .after\\:border-t-white {
    &::after {
      content: var(--tw-content);
      border-top-color: var(--color-white);
    }
  }
  .after\\:border-r-transparent {
    &::after {
      content: var(--tw-content);
      border-right-color: transparent;
    }
  }
  .after\\:border-l-transparent {
    &::after {
      content: var(--tw-content);
      border-left-color: transparent;
    }
  }
  .after\\:bg-purple-500\\/30 {
    &::after {
      content: var(--tw-content);
      background-color: color-mix(in srgb, oklch(62.7% 0.265 303.9) 30%, transparent);
      @supports (color: color-mix(in lab, red, red)) {
        background-color: color-mix(in oklab, var(--color-purple-500) 30%, transparent);
      }
    }
  }
  .after\\:content-\\[\\"\\"\\] {
    &::after {
      --tw-content: "";
      content: var(--tw-content);
    }
  }
  .focus-within\\:border-\\[\\#454545\\] {
    &:focus-within {
      border-color: #454545;
    }
  }
  .hover\\:bg-\\[\\#0f0f0f\\] {
    &:hover {
      @media (hover: hover) {
        background-color: #0f0f0f;
      }
    }
  }
  .hover\\:bg-\\[\\#5f3f9a\\]\\/20 {
    &:hover {
      @media (hover: hover) {
        background-color: color-mix(in oklab, #5f3f9a 20%, transparent);
      }
    }
  }
  .hover\\:bg-\\[\\#5f3f9a\\]\\/40 {
    &:hover {
      @media (hover: hover) {
        background-color: color-mix(in oklab, #5f3f9a 40%, transparent);
      }
    }
  }
  .hover\\:bg-\\[\\#18181B\\] {
    &:hover {
      @media (hover: hover) {
        background-color: #18181B;
      }
    }
  }
  .hover\\:bg-\\[\\#34343b\\] {
    &:hover {
      @media (hover: hover) {
        background-color: #34343b;
      }
    }
  }
  .hover\\:bg-red-600 {
    &:hover {
      @media (hover: hover) {
        background-color: var(--color-red-600);
      }
    }
  }
  .hover\\:bg-zinc-700 {
    &:hover {
      @media (hover: hover) {
        background-color: var(--color-zinc-700);
      }
    }
  }
  .hover\\:bg-zinc-800\\/50 {
    &:hover {
      @media (hover: hover) {
        background-color: color-mix(in srgb, oklch(27.4% 0.006 286.033) 50%, transparent);
        @supports (color: color-mix(in lab, red, red)) {
          background-color: color-mix(in oklab, var(--color-zinc-800) 50%, transparent);
        }
      }
    }
  }
  .hover\\:text-neutral-300 {
    &:hover {
      @media (hover: hover) {
        color: var(--color-neutral-300);
      }
    }
  }
  .hover\\:text-white {
    &:hover {
      @media (hover: hover) {
        color: var(--color-white);
      }
    }
  }
}
* {
  outline: none !important;
  text-rendering: optimizeLegibility;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  &::-webkit-scrollbar {
    width: 6px;
    height: 6px;
  }
  &::-webkit-scrollbar-track {
    border-radius: 10px;
    background: transparent;
  }
  &::-webkit-scrollbar-thumb {
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.3);
  }
  &::-webkit-scrollbar-thumb:hover {
    background: rgba(255, 255, 255, 0.4);
  }
  &::-webkit-scrollbar-corner {
    background: transparent;
  }
}
@-moz-document url-prefix() {
  * {
    scrollbar-width: thin;
    scrollbar-color: rgba(255, 255, 255, 0.4) transparent;
    scrollbar-width: 6px;
  }
}
button {
  &:hover {
    @media (hover: hover) {
      background-image: none;
    }
  }
  --tw-outline-style: none;
  outline-style: none;
  --tw-border-style: none;
  border-style: none;
  transition-property: color, background-color, border-color, outline-color, text-decoration-color, fill, stroke, --tw-gradient-from, --tw-gradient-via, --tw-gradient-to;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  --tw-ease: var(--ease-out);
  transition-timing-function: var(--ease-out);
  cursor: pointer;
}
input {
  --tw-outline-style: none;
  outline-style: none;
  --tw-border-style: none;
  border-style: none;
  background-color: transparent;
  background-image: none;
  &::-moz-placeholder {
    font-size: var(--text-xs);
    line-height: var(--tw-leading, var(--text-xs--line-height));
  }
  &::placeholder {
    font-size: var(--text-xs);
    line-height: var(--tw-leading, var(--text-xs--line-height));
  }
  &::-moz-placeholder {
    color: var(--color-neutral-500);
  }
  &::placeholder {
    color: var(--color-neutral-500);
  }
  &::-moz-placeholder {
    font-style: italic;
  }
  &::placeholder {
    font-style: italic;
  }
  &:-moz-placeholder {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  &:placeholder-shown {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
svg {
  height: auto;
  width: auto;
  pointer-events: none;
}
.with-data-text {
  overflow: hidden;
  &::before {
    content: attr(data-text);
    display: block;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
#react-scan-toolbar {
  position: fixed;
  top: calc(var(--spacing) * 0);
  left: calc(var(--spacing) * 0);
  display: flex;
  flex-direction: column;
  --tw-shadow: 0 10px 15px -3px var(--tw-shadow-color, rgb(0 0 0 / 0.1)), 0 4px 6px -4px var(--tw-shadow-color, rgb(0 0 0 / 0.1));
  font-family: Menlo, Consolas, Monaco, Liberation Mono, Lucida Console, monospace;
  font-size: 13px;
  color: var(--color-white);
  background-color: var(--color-black);
  -webkit-user-select: none;
  -moz-user-select: none;
       user-select: none;
  cursor: move;
  opacity: 0%;
  z-index: 2147483678;
  animation: fadeIn ease-in forwards;
  animation-delay: .3s;
  animation-duration: .3s;
  --tw-shadow: 0 4px 12px var(--tw-shadow-color, rgba(0,0,0,0.2));
  box-shadow: var(--tw-inset-shadow), var(--tw-inset-ring-shadow), var(--tw-ring-offset-shadow), var(--tw-ring-shadow), var(--tw-shadow);
  place-self: start;
  will-change: transform;
  backface-visibility: hidden;
}
#react-scan-toolbar pre,
#react-scan-toolbar textarea,
#react-scan-toolbar input[type='text'],
#react-scan-toolbar input[type='search'],
#react-scan-toolbar [data-react-scan-selectable] {
  -webkit-user-select: text;
  -moz-user-select: text;
       user-select: text;
  cursor: text;
}
.button {
  &:hover {
    background: rgba(255, 255, 255, 0.1);
  }
  &:active {
    background: rgba(255, 255, 255, 0.15);
  }
}
.resize-line-wrapper {
  position: absolute;
  overflow: hidden;
}
.resize-line {
  position: absolute;
  inset: calc(var(--spacing) * 0);
  overflow: hidden;
  background-color: var(--color-black);
  transition-property: all;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  svg {
    position: absolute;
    top: calc(1 / 2 * 100%);
    left: calc(1 / 2 * 100%);
    --tw-translate-x: calc(calc(1 / 2 * 100%) * -1);
    --tw-translate-y: calc(calc(1 / 2 * 100%) * -1);
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
}
.resize-right,
.resize-left {
  inset-block: calc(var(--spacing) * 0);
  width: calc(var(--spacing) * 6);
  cursor: ew-resize;
  .resize-line-wrapper {
    inset-block: calc(var(--spacing) * 0);
    width: calc(1 / 2 * 100%);
  }
  &:hover {
    .resize-line {
      --tw-translate-x: calc(var(--spacing) * 0);
      translate: var(--tw-translate-x) var(--tw-translate-y);
    }
  }
}
.resize-right {
  right: calc(var(--spacing) * 0);
  --tw-translate-x: calc(1 / 2 * 100%);
  translate: var(--tw-translate-x) var(--tw-translate-y);
  .resize-line-wrapper {
    right: calc(var(--spacing) * 0);
  }
  .resize-line {
    border-top-right-radius: var(--radius-lg);
    border-bottom-right-radius: var(--radius-lg);
    --tw-translate-x: -100%;
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
}
.resize-left {
  left: calc(var(--spacing) * 0);
  --tw-translate-x: calc(calc(1 / 2 * 100%) * -1);
  translate: var(--tw-translate-x) var(--tw-translate-y);
  .resize-line-wrapper {
    left: calc(var(--spacing) * 0);
  }
  .resize-line {
    border-top-left-radius: var(--radius-lg);
    border-bottom-left-radius: var(--radius-lg);
    --tw-translate-x: 100%;
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
}
.resize-top,
.resize-bottom {
  inset-inline: calc(var(--spacing) * 0);
  height: calc(var(--spacing) * 6);
  cursor: ns-resize;
  .resize-line-wrapper {
    inset-inline: calc(var(--spacing) * 0);
    height: calc(1 / 2 * 100%);
  }
  &:hover {
    .resize-line {
      --tw-translate-y: calc(var(--spacing) * 0);
      translate: var(--tw-translate-x) var(--tw-translate-y);
    }
  }
}
.resize-top {
  top: calc(var(--spacing) * 0);
  --tw-translate-y: calc(calc(1 / 2 * 100%) * -1);
  translate: var(--tw-translate-x) var(--tw-translate-y);
  .resize-line-wrapper {
    top: calc(var(--spacing) * 0);
  }
  .resize-line {
    border-top-left-radius: var(--radius-lg);
    border-top-right-radius: var(--radius-lg);
    --tw-translate-y: 100%;
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
}
.resize-bottom {
  bottom: calc(var(--spacing) * 0);
  --tw-translate-y: calc(1 / 2 * 100%);
  translate: var(--tw-translate-x) var(--tw-translate-y);
  .resize-line-wrapper {
    bottom: calc(var(--spacing) * 0);
  }
  .resize-line {
    border-bottom-right-radius: var(--radius-lg);
    border-bottom-left-radius: var(--radius-lg);
    --tw-translate-y: -100%;
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
}
.react-scan-header {
  display: flex;
  align-items: center;
  -moz-column-gap: calc(var(--spacing) * 2);
       column-gap: calc(var(--spacing) * 2);
  padding-right: calc(var(--spacing) * 2);
  padding-left: calc(var(--spacing) * 3);
  min-height: calc(var(--spacing) * 9);
  border-bottom-style: var(--tw-border-style);
  border-bottom-width: 1px;
  border-color: #222;
  overflow: hidden;
  white-space: nowrap;
}
.react-scan-replay-button,
.react-scan-close-button {
  display: flex;
  align-items: center;
  padding: calc(var(--spacing) * 1);
  min-width: -moz-fit-content;
  min-width: fit-content;
  border-radius: 4px;
  transition-property: all;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  --tw-duration: 300ms;
  transition-duration: 300ms;
}
.react-scan-replay-button {
  position: relative;
  overflow: hidden;
  background-color: color-mix(in srgb, oklch(62.7% 0.265 303.9) 50%, transparent) !important;
  @supports (color: color-mix(in lab, red, red)) {
    background-color: color-mix(in oklab, var(--color-purple-500) 50%, transparent) !important;
  }
  &:hover {
    background-color: color-mix(in srgb, oklch(62.7% 0.265 303.9) 25%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-purple-500) 25%, transparent);
    }
  }
  &.disabled {
    opacity: 50%;
    pointer-events: none;
  }
  &:before {
    content: "";
    position: absolute;
    inset: calc(var(--spacing) * 0);
    --tw-translate-x: -100%;
    translate: var(--tw-translate-x) var(--tw-translate-y);
    animation: shimmer 2s infinite;
    background: linear-gradient(
      to right,
      transparent,
      rgba(142, 97, 227, 0.3),
      transparent
    );
  }
}
.react-scan-close-button {
  background-color: color-mix(in srgb, #fff 10%, transparent);
  @supports (color: color-mix(in lab, red, red)) {
    background-color: color-mix(in oklab, var(--color-white) 10%, transparent);
  }
  &:hover {
    background-color: color-mix(in srgb, #fff 15%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-white) 15%, transparent);
    }
  }
}
@keyframes shimmer {
  100% {
    transform: translateX(100%);
  }
}
.react-section-header {
  position: sticky;
  z-index: 100;
  display: flex;
  align-items: center;
  -moz-column-gap: calc(var(--spacing) * 2);
       column-gap: calc(var(--spacing) * 2);
  padding-inline: calc(var(--spacing) * 3);
  height: calc(var(--spacing) * 7);
  width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #888;
  border-bottom-style: var(--tw-border-style);
  border-bottom-width: 1px;
  border-color: #222;
  background-color: #0a0a0a;
}
.react-scan-section {
  display: flex;
  flex-direction: column;
  padding-inline: calc(var(--spacing) * 2);
  color: #888;
  &::before {
    content: var(--tw-content);
    color: var(--color-gray-500);
  }
  &::before {
    --tw-content: attr(data-section);
    content: var(--tw-content);
  }
  font-size: var(--text-xs);
  line-height: var(--tw-leading, var(--text-xs--line-height));
  > .react-scan-property {
    margin-left: calc(14px * -1);
  }
}
.react-scan-property {
  position: relative;
  display: flex;
  flex-direction: column;
  padding-left: calc(var(--spacing) * 8);
  border-left-style: var(--tw-border-style);
  border-left-width: 1px;
  border-color: transparent;
  overflow: hidden;
}
.react-scan-property-content {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-height: calc(var(--spacing) * 7);
  max-width: 100%;
  overflow: hidden;
}
.react-scan-string {
  color: #9ecbff;
}
.react-scan-number {
  color: #79c7ff;
}
.react-scan-boolean {
  color: #56b6c2;
}
.react-scan-key {
  width: -moz-fit-content;
  width: fit-content;
  max-width: calc(var(--spacing) * 60);
  white-space: nowrap;
  color: var(--color-white);
}
.react-scan-input {
  color: var(--color-white);
  background-color: var(--color-black);
}
@keyframes blink {
  from {
    opacity: 1;
  }
  to {
    opacity: 0;
  }
}
.react-scan-arrow {
  position: absolute;
  top: calc(var(--spacing) * 0);
  left: calc(var(--spacing) * 7);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  height: calc(var(--spacing) * 7);
  width: calc(var(--spacing) * 6);
  --tw-translate-x: -100%;
  translate: var(--tw-translate-x) var(--tw-translate-y);
  z-index: 10;
  > svg {
    transition-property: transform, translate, scale, rotate;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
}
.react-scan-nested {
  position: relative;
  overflow: hidden;
  &:before {
    content: "";
    position: absolute;
    top: calc(var(--spacing) * 0);
    left: calc(var(--spacing) * 0);
    height: 100%;
    width: 1px;
    background-color: color-mix(in srgb, oklch(55.1% 0.027 264.364) 30%, transparent);
    @supports (color: color-mix(in lab, red, red)) {
      background-color: color-mix(in oklab, var(--color-gray-500) 30%, transparent);
    }
  }
}
.react-scan-settings {
  position: absolute;
  inset: calc(var(--spacing) * 0);
  display: flex;
  flex-direction: column;
  gap: calc(var(--spacing) * 4);
  padding-inline: calc(var(--spacing) * 4);
  padding-block: calc(var(--spacing) * 2);
  color: #888;
  > div {
    display: flex;
    align-items: center;
    justify-content: space-between;
    transition-property: color, background-color, border-color, outline-color, text-decoration-color, fill, stroke, --tw-gradient-from, --tw-gradient-via, --tw-gradient-to;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
    --tw-duration: 300ms;
    transition-duration: 300ms;
  }
}
.react-scan-preview-line {
  position: relative;
  display: flex;
  min-height: calc(var(--spacing) * 7);
  align-items: center;
  -moz-column-gap: calc(var(--spacing) * 2);
       column-gap: calc(var(--spacing) * 2);
}
.react-scan-flash-overlay {
  position: absolute;
  inset: calc(var(--spacing) * 0);
  opacity: 0%;
  z-index: 50;
  pointer-events: none;
  transition-property: opacity;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  mix-blend-mode: multiply;
  background-color: color-mix(in srgb, oklch(62.7% 0.265 303.9) 90%, transparent);
  @supports (color: color-mix(in lab, red, red)) {
    background-color: color-mix(in oklab, var(--color-purple-500) 90%, transparent);
  }
}
.react-scan-toggle {
  position: relative;
  display: inline-flex;
  height: calc(var(--spacing) * 6);
  width: calc(var(--spacing) * 10);
  input {
    position: absolute;
    inset: calc(var(--spacing) * 0);
    z-index: 20;
    opacity: 0%;
    cursor: pointer;
    height: 100%;
    width: 100%;
  }
  input:checked {
    + div {
      background-color: #5f3f9a;
      &::before {
        --tw-translate-x: 100%;
        translate: var(--tw-translate-x) var(--tw-translate-y);
        left: auto;
        border-color: #5f3f9a;
      }
    }
  }
  > div {
    position: absolute;
    inset: calc(var(--spacing) * 1);
    background-color: var(--color-neutral-700);
    border-radius: calc(infinity * 1px);
    pointer-events: none;
    transition-property: color, background-color, border-color, outline-color, text-decoration-color, fill, stroke, --tw-gradient-from, --tw-gradient-via, --tw-gradient-to;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
    --tw-duration: 300ms;
    transition-duration: 300ms;
    &:before {
      --tw-content: '';
      content: var(--tw-content);
      position: absolute;
      top: calc(1 / 2 * 100%);
      left: calc(var(--spacing) * 0);
      --tw-translate-y: calc(calc(1 / 2 * 100%) * -1);
      translate: var(--tw-translate-x) var(--tw-translate-y);
      height: calc(var(--spacing) * 4);
      width: calc(var(--spacing) * 4);
      background-color: var(--color-white);
      border-style: var(--tw-border-style);
      border-width: 2px;
      border-color: var(--color-neutral-700);
      border-radius: calc(infinity * 1px);
      --tw-shadow: 0 1px 3px 0 var(--tw-shadow-color, rgb(0 0 0 / 0.1)), 0 1px 2px -1px var(--tw-shadow-color, rgb(0 0 0 / 0.1));
      box-shadow: var(--tw-inset-shadow), var(--tw-inset-ring-shadow), var(--tw-ring-offset-shadow), var(--tw-ring-shadow), var(--tw-shadow);
      transition-property: all;
      transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
      transition-duration: var(--tw-duration, var(--default-transition-duration));
      --tw-duration: 300ms;
      transition-duration: 300ms;
    }
  }
}
.react-scan-flash-active {
  opacity: 40%;
  transition-property: opacity;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  --tw-duration: 300ms;
  transition-duration: 300ms;
}
.react-scan-inspector-overlay {
  display: flex;
  flex-direction: column;
  opacity: 0%;
  transition-property: opacity;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  --tw-duration: 200ms;
  transition-duration: 200ms;
  --tw-ease: var(--ease-out);
  transition-timing-function: var(--ease-out);
  will-change: opacity;
  &.fade-out {
    opacity: 0%;
  }
  &.fade-in {
    opacity: 100%;
  }
}
.react-scan-what-changed {
  ul {
    list-style-type: disc;
    padding-left: calc(var(--spacing) * 4);
  }
  li {
    white-space: nowrap;
    > div {
      display: flex;
      align-items: center;
      justify-content: space-between;
      -moz-column-gap: calc(var(--spacing) * 2);
           column-gap: calc(var(--spacing) * 2);
    }
  }
}
.count-badge {
  display: flex;
  align-items: center;
  -moz-column-gap: calc(var(--spacing) * 2);
       column-gap: calc(var(--spacing) * 2);
  padding-inline: calc(var(--spacing) * 1.5);
  padding-block: calc(var(--spacing) * 0.5);
  border-radius: 4px;
  font-size: var(--text-xs);
  line-height: var(--tw-leading, var(--text-xs--line-height));
  --tw-font-weight: var(--font-weight-medium);
  font-weight: var(--font-weight-medium);
  color: #a855f7;
  --tw-numeric-spacing: tabular-nums;
  font-variant-numeric: var(--tw-ordinal,) var(--tw-slashed-zero,) var(--tw-numeric-figure,) var(--tw-numeric-spacing,) var(--tw-numeric-fraction,);
  background-color: color-mix(in oklab, #a855f7 10%, transparent);
  transform-origin: center;
  transition-property: all;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  transition-delay: 150ms;
  --tw-duration: 300ms;
  transition-duration: 300ms;
}
.count-flash {
  animation: countFlash .3s ease-out forwards;
}
.count-flash-white {
  animation: countFlashShake .3s ease-out forwards;
  transition-delay: 500ms !important;
}
.change-scope {
  display: flex;
  align-items: center;
  -moz-column-gap: calc(var(--spacing) * 1);
       column-gap: calc(var(--spacing) * 1);
  color: #666;
  font-size: var(--text-xs);
  line-height: var(--tw-leading, var(--text-xs--line-height));
  font-family: Menlo, Consolas, Monaco, Liberation Mono, Lucida Console, monospace;
  > div {
    padding-inline: calc(var(--spacing) * 1.5);
    padding-block: calc(var(--spacing) * 0.5);
    border-radius: 4px;
    font-size: var(--text-xs);
    line-height: var(--tw-leading, var(--text-xs--line-height));
    --tw-font-weight: var(--font-weight-medium);
    font-weight: var(--font-weight-medium);
    --tw-numeric-spacing: tabular-nums;
    font-variant-numeric: var(--tw-ordinal,) var(--tw-slashed-zero,) var(--tw-numeric-figure,) var(--tw-numeric-spacing,) var(--tw-numeric-fraction,);
    transform-origin: center;
    transition-property: all;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
    transition-delay: 150ms;
    --tw-duration: 300ms;
    transition-duration: 300ms;
    &[data-flash="true"] {
      background-color: color-mix(in oklab, #a855f7 10%, transparent);
      color: #a855f7;
    }
  }
}
.react-scan-slider {
  position: relative;
  min-height: calc(var(--spacing) * 6);
  > input {
    position: absolute;
    inset: calc(var(--spacing) * 0);
    opacity: 0%;
  }
  &:before {
    --tw-content: '';
    content: var(--tw-content);
    position: absolute;
    inset-inline: calc(var(--spacing) * 0);
    top: calc(1 / 2 * 100%);
    --tw-translate-y: calc(calc(1 / 2 * 100%) * -1);
    translate: var(--tw-translate-x) var(--tw-translate-y);
    height: calc(var(--spacing) * 1.5);
    background-color: color-mix(in oklab, #8e61e3 40%, transparent);
    border-radius: var(--radius-lg);
    pointer-events: none;
  }
  &:after {
    --tw-content: '';
    content: var(--tw-content);
    position: absolute;
    inset-inline: calc(var(--spacing) * 0);
    inset-block: calc(var(--spacing) * -2);
    z-index: calc(10 * -1);
  }
  span {
    position: absolute;
    top: calc(1 / 2 * 100%);
    left: calc(var(--spacing) * 0);
    --tw-translate-y: calc(calc(1 / 2 * 100%) * -1);
    translate: var(--tw-translate-x) var(--tw-translate-y);
    height: calc(var(--spacing) * 2.5);
    width: calc(var(--spacing) * 2.5);
    border-radius: var(--radius-lg);
    background-color: #8e61e3;
    pointer-events: none;
    transition-property: transform, translate, scale, rotate;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
    --tw-duration: 75ms;
    transition-duration: 75ms;
  }
}
.resize-v-line {
  display: flex;
  align-items: center;
  justify-content: center;
  max-width: calc(var(--spacing) * 1);
  min-width: calc(var(--spacing) * 1);
  height: 100%;
  width: 100%;
  transition-property: color, background-color, border-color, outline-color, text-decoration-color, fill, stroke, --tw-gradient-from, --tw-gradient-via, --tw-gradient-to;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  &:hover,
  &:active {
    > span {
      background-color: #222;
    }
    svg {
      opacity: 100%;
    }
  }
  &::before {
    --tw-content: "";
    content: var(--tw-content);
    position: absolute;
    inset: calc(var(--spacing) * 0);
    left: calc(1 / 2 * 100%);
    --tw-translate-x: calc(calc(1 / 2 * 100%) * -1);
    translate: var(--tw-translate-x) var(--tw-translate-y);
    width: 1px;
    background-color: #222;
    transition-property: color, background-color, border-color, outline-color, text-decoration-color, fill, stroke, --tw-gradient-from, --tw-gradient-via, --tw-gradient-to;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  > span {
    position: absolute;
    top: calc(1 / 2 * 100%);
    left: calc(1 / 2 * 100%);
    --tw-translate-x: calc(calc(1 / 2 * 100%) * -1);
    --tw-translate-y: calc(calc(1 / 2 * 100%) * -1);
    translate: var(--tw-translate-x) var(--tw-translate-y);
    height: 18px;
    width: calc(var(--spacing) * 1.5);
    border-radius: 4px;
    transition-property: color, background-color, border-color, outline-color, text-decoration-color, fill, stroke, --tw-gradient-from, --tw-gradient-via, --tw-gradient-to;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
  }
  svg {
    position: absolute;
    top: calc(1 / 2 * 100%);
    left: calc(1 / 2 * 100%);
    --tw-translate-x: calc(calc(1 / 2 * 100%) * -1);
    --tw-translate-y: calc(calc(1 / 2 * 100%) * -1);
    translate: var(--tw-translate-x) var(--tw-translate-y);
    rotate: 90deg;
    color: var(--color-neutral-400);
    opacity: 0%;
    transition-property: opacity;
    transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
    transition-duration: var(--tw-duration, var(--default-transition-duration));
    z-index: 50;
  }
}
.tree-node-search-highlight {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  span {
    padding-block: 1px;
    border-radius: var(--radius-sm);
    background-color: var(--color-yellow-300);
    --tw-font-weight: var(--font-weight-medium);
    font-weight: var(--font-weight-medium);
    color: var(--color-black);
  }
  .single {
    margin-right: 1px;
    padding-inline: 2px;
  }
  .regex {
    padding-inline: 2px;
  }
  .start {
    margin-left: 1px;
    border-top-left-radius: var(--radius-sm);
    border-bottom-left-radius: var(--radius-sm);
  }
  .end {
    margin-right: 1px;
    border-top-right-radius: var(--radius-sm);
    border-bottom-right-radius: var(--radius-sm);
  }
  .middle {
    margin-inline: 1px;
    border-radius: var(--radius-sm);
  }
}
.react-scan-toolbar-notification {
  position: absolute;
  inset-inline: calc(var(--spacing) * 0);
  display: flex;
  align-items: center;
  -moz-column-gap: calc(var(--spacing) * 2);
       column-gap: calc(var(--spacing) * 2);
  padding: calc(var(--spacing) * 1);
  padding-left: calc(var(--spacing) * 2);
  font-size: 10px;
  color: var(--color-neutral-300);
  background-color: color-mix(in srgb, #000 90%, transparent);
  @supports (color: color-mix(in lab, red, red)) {
    background-color: color-mix(in oklab, var(--color-black) 90%, transparent);
  }
  transition-property: transform, translate, scale, rotate;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  &:before {
    --tw-content: '';
    content: var(--tw-content);
    position: absolute;
    inset-inline: calc(var(--spacing) * 0);
    background-color: var(--color-black);
    height: calc(var(--spacing) * 2);
  }
  &.position-top {
    top: 100%;
    --tw-translate-y: -100%;
    translate: var(--tw-translate-x) var(--tw-translate-y);
    border-bottom-right-radius: var(--radius-lg);
    border-bottom-left-radius: var(--radius-lg);
    &::before {
      top: calc(var(--spacing) * 0);
      --tw-translate-y: -100%;
      translate: var(--tw-translate-x) var(--tw-translate-y);
    }
  }
  &.position-bottom {
    bottom: 100%;
    --tw-translate-y: 100%;
    translate: var(--tw-translate-x) var(--tw-translate-y);
    border-top-left-radius: var(--radius-lg);
    border-top-right-radius: var(--radius-lg);
    &::before {
      bottom: calc(var(--spacing) * 0);
      --tw-translate-y: 100%;
      translate: var(--tw-translate-x) var(--tw-translate-y);
    }
  }
  &.is-open {
    --tw-translate-y: calc(var(--spacing) * 0);
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
}
.react-scan-header-item {
  position: absolute;
  inset: calc(var(--spacing) * 0);
  --tw-translate-y: calc(200% * -1);
  translate: var(--tw-translate-x) var(--tw-translate-y);
  transition-property: transform, translate, scale, rotate;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  --tw-duration: 300ms;
  transition-duration: 300ms;
  &.is-visible {
    --tw-translate-y: calc(var(--spacing) * 0);
    translate: var(--tw-translate-x) var(--tw-translate-y);
  }
}
.react-scan-components-tree:has(.resize-v-line:hover, .resize-v-line:active)
  .tree {
  overflow: hidden;
}
.react-scan-expandable {
  display: grid;
  grid-template-rows: 0fr;
  overflow: hidden;
  transition-property: all;
  transition-timing-function: var(--tw-ease, var(--default-transition-timing-function));
  transition-duration: var(--tw-duration, var(--default-transition-duration));
  --tw-duration: 75ms;
  transition-duration: 75ms;
  transition-timing-function: ease-out;
  > * {
    min-height: 0;
  }
  &.react-scan-expanded {
    grid-template-rows: 1fr;
    transition-duration: 100ms;
  }
}
@property --tw-translate-x {
  syntax: "*";
  inherits: false;
  initial-value: 0;
}
@property --tw-translate-y {
  syntax: "*";
  inherits: false;
  initial-value: 0;
}
@property --tw-translate-z {
  syntax: "*";
  inherits: false;
  initial-value: 0;
}
@property --tw-scale-x {
  syntax: "*";
  inherits: false;
  initial-value: 1;
}
@property --tw-scale-y {
  syntax: "*";
  inherits: false;
  initial-value: 1;
}
@property --tw-scale-z {
  syntax: "*";
  inherits: false;
  initial-value: 1;
}
@property --tw-rotate-x {
  syntax: "*";
  inherits: false;
}
@property --tw-rotate-y {
  syntax: "*";
  inherits: false;
}
@property --tw-rotate-z {
  syntax: "*";
  inherits: false;
}
@property --tw-skew-x {
  syntax: "*";
  inherits: false;
}
@property --tw-skew-y {
  syntax: "*";
  inherits: false;
}
@property --tw-space-y-reverse {
  syntax: "*";
  inherits: false;
  initial-value: 0;
}
@property --tw-divide-y-reverse {
  syntax: "*";
  inherits: false;
  initial-value: 0;
}
@property --tw-border-style {
  syntax: "*";
  inherits: false;
  initial-value: solid;
}
@property --tw-leading {
  syntax: "*";
  inherits: false;
}
@property --tw-font-weight {
  syntax: "*";
  inherits: false;
}
@property --tw-tracking {
  syntax: "*";
  inherits: false;
}
@property --tw-shadow {
  syntax: "*";
  inherits: false;
  initial-value: 0 0 #0000;
}
@property --tw-shadow-color {
  syntax: "*";
  inherits: false;
}
@property --tw-shadow-alpha {
  syntax: "<percentage>";
  inherits: false;
  initial-value: 100%;
}
@property --tw-inset-shadow {
  syntax: "*";
  inherits: false;
  initial-value: 0 0 #0000;
}
@property --tw-inset-shadow-color {
  syntax: "*";
  inherits: false;
}
@property --tw-inset-shadow-alpha {
  syntax: "<percentage>";
  inherits: false;
  initial-value: 100%;
}
@property --tw-ring-color {
  syntax: "*";
  inherits: false;
}
@property --tw-ring-shadow {
  syntax: "*";
  inherits: false;
  initial-value: 0 0 #0000;
}
@property --tw-inset-ring-color {
  syntax: "*";
  inherits: false;
}
@property --tw-inset-ring-shadow {
  syntax: "*";
  inherits: false;
  initial-value: 0 0 #0000;
}
@property --tw-ring-inset {
  syntax: "*";
  inherits: false;
}
@property --tw-ring-offset-width {
  syntax: "<length>";
  inherits: false;
  initial-value: 0px;
}
@property --tw-ring-offset-color {
  syntax: "*";
  inherits: false;
  initial-value: #fff;
}
@property --tw-ring-offset-shadow {
  syntax: "*";
  inherits: false;
  initial-value: 0 0 #0000;
}
@property --tw-outline-style {
  syntax: "*";
  inherits: false;
  initial-value: solid;
}
@property --tw-blur {
  syntax: "*";
  inherits: false;
}
@property --tw-brightness {
  syntax: "*";
  inherits: false;
}
@property --tw-contrast {
  syntax: "*";
  inherits: false;
}
@property --tw-grayscale {
  syntax: "*";
  inherits: false;
}
@property --tw-hue-rotate {
  syntax: "*";
  inherits: false;
}
@property --tw-invert {
  syntax: "*";
  inherits: false;
}
@property --tw-opacity {
  syntax: "*";
  inherits: false;
}
@property --tw-saturate {
  syntax: "*";
  inherits: false;
}
@property --tw-sepia {
  syntax: "*";
  inherits: false;
}
@property --tw-drop-shadow {
  syntax: "*";
  inherits: false;
}
@property --tw-drop-shadow-color {
  syntax: "*";
  inherits: false;
}
@property --tw-drop-shadow-alpha {
  syntax: "<percentage>";
  inherits: false;
  initial-value: 100%;
}
@property --tw-drop-shadow-size {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-blur {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-brightness {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-contrast {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-grayscale {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-hue-rotate {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-invert {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-opacity {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-saturate {
  syntax: "*";
  inherits: false;
}
@property --tw-backdrop-sepia {
  syntax: "*";
  inherits: false;
}
@property --tw-duration {
  syntax: "*";
  inherits: false;
}
@property --tw-ease {
  syntax: "*";
  inherits: false;
}
@property --tw-content {
  syntax: "*";
  initial-value: "";
  inherits: false;
}
@property --tw-ordinal {
  syntax: "*";
  inherits: false;
}
@property --tw-slashed-zero {
  syntax: "*";
  inherits: false;
}
@property --tw-numeric-figure {
  syntax: "*";
  inherits: false;
}
@property --tw-numeric-spacing {
  syntax: "*";
  inherits: false;
}
@property --tw-numeric-fraction {
  syntax: "*";
  inherits: false;
}
@keyframes fadeIn {
  0% {
    opacity: 0;
  }
  100% {
    opacity: 1;
  }
}
@keyframes fadeOut {
  0% {
    opacity: 1;
  }
  100% {
    opacity: 0;
  }
}
@keyframes countFlash {
  0% {
    background-color: rgba(168, 85, 247, 0.3);
    transform: scale(1.05);
  }
  100% {
    background-color: rgba(168, 85, 247, 0.1);
    transform: scale(1);
  }
}
@keyframes countFlashShake {
  0% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-5px);
  }
  50% {
    transform: translateX(5px) scale(1.1);
  }
  75% {
    transform: translateX(-5px);
  }
  100% {
    transform: translateX(0);
  }
}
@layer properties {
  @supports ((-webkit-hyphens: none) and (not (margin-trim: inline))) or ((-moz-orient: inline) and (not (color:rgb(from red r g b)))) {
    *, ::before, ::after, ::backdrop {
      --tw-translate-x: 0;
      --tw-translate-y: 0;
      --tw-translate-z: 0;
      --tw-scale-x: 1;
      --tw-scale-y: 1;
      --tw-scale-z: 1;
      --tw-rotate-x: initial;
      --tw-rotate-y: initial;
      --tw-rotate-z: initial;
      --tw-skew-x: initial;
      --tw-skew-y: initial;
      --tw-space-y-reverse: 0;
      --tw-divide-y-reverse: 0;
      --tw-border-style: solid;
      --tw-leading: initial;
      --tw-font-weight: initial;
      --tw-tracking: initial;
      --tw-shadow: 0 0 #0000;
      --tw-shadow-color: initial;
      --tw-shadow-alpha: 100%;
      --tw-inset-shadow: 0 0 #0000;
      --tw-inset-shadow-color: initial;
      --tw-inset-shadow-alpha: 100%;
      --tw-ring-color: initial;
      --tw-ring-shadow: 0 0 #0000;
      --tw-inset-ring-color: initial;
      --tw-inset-ring-shadow: 0 0 #0000;
      --tw-ring-inset: initial;
      --tw-ring-offset-width: 0px;
      --tw-ring-offset-color: #fff;
      --tw-ring-offset-shadow: 0 0 #0000;
      --tw-outline-style: solid;
      --tw-blur: initial;
      --tw-brightness: initial;
      --tw-contrast: initial;
      --tw-grayscale: initial;
      --tw-hue-rotate: initial;
      --tw-invert: initial;
      --tw-opacity: initial;
      --tw-saturate: initial;
      --tw-sepia: initial;
      --tw-drop-shadow: initial;
      --tw-drop-shadow-color: initial;
      --tw-drop-shadow-alpha: 100%;
      --tw-drop-shadow-size: initial;
      --tw-backdrop-blur: initial;
      --tw-backdrop-brightness: initial;
      --tw-backdrop-contrast: initial;
      --tw-backdrop-grayscale: initial;
      --tw-backdrop-hue-rotate: initial;
      --tw-backdrop-invert: initial;
      --tw-backdrop-opacity: initial;
      --tw-backdrop-saturate: initial;
      --tw-backdrop-sepia: initial;
      --tw-duration: initial;
      --tw-ease: initial;
      --tw-content: "";
      --tw-ordinal: initial;
      --tw-slashed-zero: initial;
      --tw-numeric-figure: initial;
      --tw-numeric-spacing: initial;
      --tw-numeric-fraction: initial;
    }
  }
}
`,jK=bs(()=>hA("absolute inset-0 flex items-center gap-x-2","translate-y-0","transition-transform duration-300",hJ.value&&"-translate-y-[200%]")),jL=()=>{let a=a$(null),b=a$(null),[c,d]=aX(null);bO(()=>{let a=lw.inspectState.value;"focused"===a.kind&&d(a.fiber)}),bO(()=>{let c=hW.value;bd(()=>{var d,e;let f;if("focused"!==lw.inspectState.value.kind||!a.current||!b.current)return;let{totalUpdates:g,currentIndex:h,updates:i,isVisible:j,windowOffset:k}=c,l=Math.max(0,g-1),m=j?`#${k+h} Re-render`:l>0?`\xd7${l}`:"";if(l>0&&h>=0&&h<i.length){let a=null==(e=null==(d=i[h])?void 0:d.fiberInfo)?void 0:e.selfTime;f=a>0?a<.1-Number.EPSILON?"< 0.1ms":`${Number(a.toFixed(1))}ms`:void 0}a.current.dataset.text=m?` • ${m}`:"",b.current.dataset.text=f?` • ${f}`:""})});let e=a_(()=>{if(!c)return null;let{name:a,wrappers:b,wrapperTypes:d}=hF(c),e=b.length?`${b.join("(")}(${a})${")".repeat(b.length)}`:null!=a?a:"",f=d[0];return ce("span",{title:e,className:"flex items-center gap-x-1",children:[null!=a?a:"Unknown",ce("span",{title:null==f?void 0:f.title,className:"flex items-center gap-x-1 text-[10px] text-purple-400",children:!!f&&ce(at,{children:[ce("span",{className:hA("rounded py-[1px] px-1","truncate",f.compiler&&"bg-purple-800 text-neutral-400",!f.compiler&&"bg-neutral-700 text-neutral-300","memo"===f.type&&"bg-[#5f3f9a] text-white"),children:f.type},f.type),f.compiler&&ce("span",{className:"text-yellow-300",children:"✨"})]})}),d.length>1&&ce("span",{className:"text-[10px] text-neutral-400",children:["×",d.length-1]})]})},[c]);return ce("div",{className:jK,children:[e,ce("div",{className:"flex items-center gap-x-2 mr-auto text-xs text-[#888]",children:[ce("span",{ref:a,className:"with-data-text cursor-pointer !overflow-visible",title:"Click to toggle between rerenders and total renders"}),ce("span",{ref:b,className:"with-data-text !overflow-visible"})]})]})},jM=()=>{let a=((a,b=150)=>{let[c,d]=aX(a);return aY(()=>{if(a===c)return;let e=setTimeout(()=>d(a),a?150:b);return()=>clearTimeout(e)},[a,150,b]),c})("focused"===lw.inspectState.value.kind,0),b=bH(!1),d=()=>{hO.value={view:"none"},lw.inspectState.value={kind:"inspect-off"}},e=async()=>{let a=lw.inspectState.value;"focused"!==a.kind||!a.focusedDomElement||await (async a=>{try{let b=await (async a=>{let b=await ((a,b={})=>{let d,e;return d=()=>gi(a,b,{fiber:null,fiberSource:null,stack:[]}),e=async d=>gi(a,b,await (async a=>{let[b,d]=await Promise.all([(a=>{let b,c=f8.get(a.element);if(c?.revision.matches(a.fiber))return c.promise;let d=new AbortController,e=(b=a.fiber,fL(async a=>{try{let c,d=await (async(a,b=!0,c)=>{let d;if((d=a._debugSource)&&"object"==typeof d&&d&&"fileName"in d&&"string"==typeof d.fileName&&"lineNumber"in d&&"number"==typeof d.lineNumber)return a._debugSource||null;let e=(a=>{if(!ei(a))return null;let{frames:b,isTrusted:c}=d0(a._debugStack);if(!c)return null;for(let a of b)if(a.fileName)return a;return null})(a)??el(a);if(e){let[a]=await eh([e],b,c),d=ez(a);if(d)return d}for(let d of(await ey(a,b,c)))if(d.fileName)return ez(d);return null})(b,!0,gb(a));if(!d?.fileName)return null;let e=fD();return{filePath:eO(d.fileName),lineNumber:d.lineNumber??null,columnNumber:d.columnNumber??null,componentName:f3(d.functionName,e)??(c=b._debugOwner,c&&cH(c)?f3(cM(c.type),e):null),origin:e3(d.fileName).origin}}catch{return null}},null,void 0,d.signal));if(!ga(a.element,a))return e;let f={controller:d,promise:e,revision:a.revision};return f8.set(a.element,f),c?.controller.abort(),f.promise.then(b=>{b||f1(f8,a.element,f)}),f.promise})(a),(a=>{let b;if(!cN())return Promise.resolve([]);let d=f7.get(a.element);if(d?.revision.matches(a.fiber))return d.promise;let e=new AbortController,f=(b=a.fiber,fL(async a=>{try{let d=await (async(a,b=!0,c)=>{let d=(a=>{let b=[],c=a;for(;c;)if(ej(c)){let a=c;if((c=ek(a))&&ei(a)){let{frames:c,isTrusted:d}=d0(a._debugStack);if(d)for(let a of c)b.push(ex(a))}}else{let a=c;if((c=a.owner)&&a.debugStack instanceof Error)for(let c of d0(a.debugStack).frames)b.push({...c,isServer:!0})}return b})(a);if(d.length>0){let e=el(a)??{};e.functionName=cM(a.type)??e.functionName;let f=await eh([e,...d],b,c);if(f.some((a,b)=>b>0&&!!a.fileName&&!a.isIgnoreListed))return f}return ey(a,b,c)})(b,!0,gb(a));return fD()?await (async(a,b)=>{let d=[],e=[];for(let b=0;b<a.length;b++){let c=a[b];c.isServer&&c.fileName&&(d.push(b),e.push({file:fH(c.fileName),methodName:c.functionName??"<unknown>",line1:c.lineNumber??null,column1:c.columnNumber??null,arguments:[]}))}if(0===e.length)return a;let f=new AbortController,g=setTimeout(()=>f.abort(),5e3),h=()=>f.abort();b?.aborted&&f.abort(),b?.addEventListener("abort",h);try{let b=await fetch(`${(()=>{if(void 0!==c)return c;let a=document.querySelector('script[src*="/_next/"]')?.src,b=a?new URL(a).pathname:"",d=b.indexOf("/_next/");return c=d>0?b.slice(0,d):""})()}/__nextjs_original-stack-frames`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({frames:e,isServer:!0,isEdgeServer:!1,isAppDirectory:!0}),priority:"high",signal:f.signal});if(!b.ok)return a;let g=await b.json();if(!Array.isArray(g))return a;let h=[...a];for(let b=0;b<d.length;b++){let c=fI(g[b]);if(!c)continue;let e=d[b];h[e]={...a[e],fileName:c.file,lineNumber:c.line1??void 0,columnNumber:c.column1??void 0,isSymbolicated:!0}}return h}catch{return a}finally{clearTimeout(g),b?.removeEventListener("abort",h)}})(((a,b)=>{let c;if(!b.some(a=>a.isServer&&!a.fileName&&a.functionName))return b;let d=(c=new Map,cI(a,a=>{if(!ei(a))return!1;let b=et(a._debugStack.stack);if(!b)return!1;for(let a of dU(b))!a.functionName||!a.fileName||fG(a.fileName)&&(c.has(a.functionName)||c.set(a.functionName,{...a,isServer:!0}));return!1},!0),c);return 0===d.size?b:b.map(a=>{if(!a.isServer||a.fileName||!a.functionName)return a;let b=d.get(a.functionName);return b?{...a,fileName:b.fileName,lineNumber:b.lineNumber,columnNumber:b.columnNumber}:a})})(b,d),a):d}catch{return null}},null,void 0,e.signal));if(!ga(a.element,a))return f;let g={controller:e,promise:f,revision:a.revision};return f7.set(a.element,g),d?.controller.abort(),g.promise.then(b=>{null===b&&f1(f7,a.element,g)}),g.promise})(a)]);return{fiber:a.fiber,fiberSource:b,stack:d}})(d)),(async(a,b)=>{for(let b=0;b<2;b+=1){let c=a();if(!c)break;let d=await c.valuePromise;if(c.isCurrent()||1===b)return d}return b()})(()=>{let b=f9(a);return b?{isCurrent:()=>ga(a,b),valuePromise:e(b)}:null},d)})(a),d=fV(a),e=(a=>{if(c0(a)?.supportsDomEditing===!1)return"";let b=(a=>{let b=gl.get(a);if(b)return b;let c=gk||((gk=document.createElement("iframe")).style.cssText="position:fixed;left:-9999px;width:0;height:0;border:none;visibility:hidden;",document.body.appendChild(gk),gk),d=c.contentDocument,e=d.createElement(a);d.body.appendChild(e);let f=c.contentWindow.getComputedStyle(e),g=new Map;for(let a of cq){let b=f.getPropertyValue(a);b&&g.set(a,b)}return e.remove(),gl.set(a,g),g})(a.tagName.toLowerCase()),c=getComputedStyle(a),d=[];for(let a of cq){let e=c.getPropertyValue(a);e&&e!==b.get(a)&&(gm(a,c)||d.push(`${a}: ${e};`))}let e=a.getAttribute("class")?.trim(),f=d.join(`
`);return e?f?`className: ${e}

${f}`:`className: ${e}`:f})(a);return{element:a,snippet:b.elementInfo,htmlPreview:d,stackString:b.stackContext,stack:b.stack,componentName:b.componentName,filePath:b.source?.filePath??null,lineNumber:b.source?.lineNumber??null,columnNumber:b.source?.columnNumber??null,fiber:b.fiber,selector:b.selector,styles:e}})(a),d=`${b.htmlPreview}${b.stackString}`;if(!d.trim())return!1;return await navigator.clipboard.writeText(d),!0}catch{return!1}})(a.focusedDomElement)&&(b.value=!0,setTimeout(()=>{b.value=!1,d()},600))},f=a$(e);if(f.current=e,aY(()=>{let a=a=>{var b;let c,d=lw.inspectState.value;!("focused"!==d.kind||!d.focusedDomElement||"u">typeof window&&window.__REACT_GRAB__)&&(a.metaKey||a.ctrlKey)&&!a.shiftKey&&!a.altKey&&("c"===a.key||"KeyC"===a.code)&&((()=>{let a=document.activeElement;if(!a)return!1;let b=a.tagName;return!!("INPUT"===b||"TEXTAREA"===b||"SELECT"===b||a instanceof HTMLElement&&a.isContentEditable)})()||(c=null==(b=window.getSelection)?void 0:b.call(window))&&c.toString().length>0||(a.preventDefault(),a.stopImmediatePropagation(),f.current()))};return document.addEventListener("keydown",a,{capture:!0}),()=>{document.removeEventListener("keydown",a,{capture:!0})}},[]),"notifications"===hO.value.view)return;let g="focused"===lw.inspectState.value.kind,h=(()=>{if("u"<typeof navigator)return!1;let a=navigator.platform||"";return a?/Mac|iPhone|iPad|iPod/i.test(a):/Mac|iPhone|iPad|iPod/i.test(navigator.userAgent)})()?"⌘C":"Ctrl+C";return ce("div",{className:"react-scan-header",children:[ce("div",{className:"relative flex-1 h-full",children:ce("div",{className:hA("react-scan-header-item is-visible",!a&&"!duration-0"),children:ce(jL,{})})}),g&&ce("button",{type:"button",title:`Copy element (${h})`,className:"react-scan-close-button",onClick:e,children:ce(gw,{name:b.value?"icon-check":"icon-copy",className:hA(b.value&&"text-green-500")})}),ce("button",{type:"button",title:"Close",className:"react-scan-close-button",onClick:d,children:ce(gw,{name:"icon-close"})})]})},jN=({className:a,...b})=>ce("div",{className:hA("react-scan-toggle",a),children:[ce("input",{type:"checkbox",...b}),ce("div",{})]}),jO=({fps:a})=>ce("div",{className:hA("flex items-center gap-x-1 px-2 w-full","h-6","rounded-md","font-mono leading-none","bg-[#141414]","ring-1 ring-white/[0.08]"),children:[ce("div",{style:{color:a<30?"#EF4444":a<50?"#F59E0B":"rgb(214,132,245)"},className:"text-sm font-semibold tracking-wide transition-colors ease-in-out w-full flex justify-center items-center",children:a}),ce("span",{className:"text-white/30 text-[11px] font-medium tracking-wide ml-auto min-w-fit",children:"FPS"})]}),jP=()=>{let[a,b]=aX(null);return aY(()=>{let a=setInterval(()=>{b(i8())},200);return()=>clearInterval(a)},[]),ce("div",{className:hA("flex items-center justify-end gap-x-2 px-1 ml-1 w-[72px]","whitespace-nowrap text-sm text-white"),children:null===a?ce(at,{children:"️"}):ce(jO,{fps:a})})},jQ=a=>{},jR=class a extends Array{constructor(a=25){super(),gp(this,"capacity",a)}push(...a){let b=super.push(...a);for(;this.length>this.capacity;)this.shift();return b}static fromArray(b,c){let d=new a(c);return d.push(...b),d}},jS=new class{constructor(a){gp(this,"subscribers",new Set),gp(this,"currentValue"),this.currentValue=a}subscribe(a){return this.subscribers.add(a),a(this.currentValue),()=>{this.subscribers.delete(a)}}setState(a){this.currentValue=a,this.subscribers.forEach(b=>b(a))}getCurrentState(){return this.currentValue}}(new jR(150)),jT=new class{constructor(){gp(this,"channels",{})}publish(a,b,c=!0){let d=this.channels[b];if(!d){if(!c)return;this.channels[b]={callbacks:new jR(50),state:new jR(50)},this.channels[b].state.push(a);return}d.state.push(a),d.callbacks.forEach(b=>b(a))}getAvailableChannels(){return jR.fromArray(Object.keys(this.channels),50)}subscribe(a,b,c=!1){let d=()=>(c||this.channels[a].state.forEach(a=>{b(a)}),()=>{let c=this.channels[a].callbacks.filter(a=>a!==b);this.channels[a].callbacks=jR.fromArray(c,50)}),e=this.channels[a];return e?e.callbacks.push(b):(this.channels[a]={callbacks:new jR(50),state:new jR(50)},this.channels[a].callbacks.push(b)),d()}updateChannelState(a,b,c=!0){let d=this.channels[a];if(!d){if(!c)return;let d=new jR(50),e={callbacks:new jR(50),state:d};this.channels[a]=e,e.state=b(d);return}d.state=b(d.state)}getChannelState(a){var b;return null!=(b=this.channels[a].state)?b:new jR(50)}},jU={skipProviders:!0,skipHocs:!0,skipContainers:!0,skipMinified:!0,skipUtilities:!0,skipBoundaries:!0},jV=[/Provider$/,/^Provider$/,/^Context$/],jW=[/^with[A-Z]/,/^forward(?:Ref)?$/i,/^Forward(?:Ref)?\(/],jX=[/^(?:App)?Container$/,/^Root$/,/^ReactDev/],jY=[/^Fragment$/,/^Suspense$/,/^ErrorBoundary$/,/^Portal$/,/^Consumer$/,/^Layout$/,/^Router/,/^Hydration/],jZ=[/^Boundary$/,/Boundary$/,/^Provider$/,/Provider$/],j$=(a,b=jU)=>{let c=[];return b.skipProviders&&c.push(...jV),b.skipHocs&&c.push(...jW),b.skipContainers&&c.push(...jX),b.skipUtilities&&c.push(...jY),b.skipBoundaries&&c.push(...jZ),!c.some(b=>b.test(a))},j_=[/^[a-z]$/,/^[a-z][0-9]$/,/^_+$/,/^[A-Za-z][_$]$/,/^[a-z]{1,2}$/],j0=a=>{var b,c;for(let b=0;b<j_.length;b++)if(j_[b].test(a))return!0;let d=!/[aeiou]/i.test(a),e=(null!=(c=null==(b=a.match(/\d/g))?void 0:b.length)?c:0)>a.length/2,f=/^[a-z]+$/.test(a),g=/[$_]{2,}/.test(a);return Number(d)+Number(e)+Number(f)+Number(g)>=2},j1=a=>{let b=D(a);return b?b.replace(/^(?:Memo|Forward(?:Ref)?|With.*?)\((?<inner>.*?)\)$/,"$<inner>"):""},j2="never-hidden",j3=null,j4=new jR(25),j5=(a,b)=>{let c=null,d=b=>{switch(a){case"pointer":if("start"===b.phase)return"pointerup";if(b.target instanceof HTMLInputElement||b.target instanceof HTMLSelectElement)return"change";return"click";case"keyboard":if("start"===b.phase)return"keydown";return"change"}},e={current:{kind:"uninitialized-stage",interactionUUID:gu(),stageStart:Date.now(),interactionType:a}},f=c=>{var f,h;if(c.composedPath().some(a=>a instanceof Element&&"react-scan-toolbar-root"===a.id)||(Date.now()-e.current.stageStart>2e3&&(e.current={kind:"uninitialized-stage",interactionUUID:gu(),stageStart:Date.now(),interactionType:a}),"uninitialized-stage"!==e.current.kind))return;let i=performance.now();null==(f=null==b?void 0:b.onStart)||f.call(b,e.current.interactionUUID);let j=(a=>{var b;let c=iv(a);if(!c)return;let d=c?D(null==c?void 0:c.type):"N/A";if(d||(d=null!=(b=((a,b=()=>!0)=>{let c=a;for(;c;){let a=D(c.type);if(a&&b(a))return a;c=c.return}return null})(c,a=>a.length>2))?b:"N/A"),d)return{componentPath:((a,b=jU)=>{if(!a||!D(a.type))return[];let c=[],d=a;for(;d.return;){let a=j1(d.type);a&&!j0(a)&&j$(a,b)&&a.toLowerCase()!==a&&c.push(a),d=d.return}let e=Array(c.length);for(let a=0;a<c.length;a++)e[a]=c[c.length-a-1];return e})(c),childrenTree:{},componentName:d,elementFiber:c}})(c.target);if(!j){null==(h=null==b?void 0:b.onError)||h.call(b,e.current.interactionUUID);return}let k={},l=j8(k);e.current={...e.current,interactionType:a,blockingTimeStart:Date.now(),childrenTree:j.childrenTree,componentName:j.componentName,componentPath:j.componentPath,fiberRenders:k,kind:"interaction-start",interactionStartDetail:i,stopListeningForRenders:l};let m=d({phase:"end",target:c.target});document.addEventListener(m,g,{once:!0}),requestAnimationFrame(()=>{document.removeEventListener(m,g)})};document.addEventListener(d({phase:"start"}),f,{capture:!0});let g=(d,f,g)=>{var h;if("interaction-start"!==e.current.kind&&f===c){if("pointer"===a&&d.target instanceof HTMLSelectElement){e.current={kind:"uninitialized-stage",interactionUUID:gu(),stageStart:Date.now(),interactionType:a};return}null==(h=null==b?void 0:b.onError)||h.call(b,e.current.interactionUUID),e.current={kind:"uninitialized-stage",interactionUUID:gu(),stageStart:Date.now(),interactionType:a},jQ("pointer -> click");return}c=f,(({onMicroTask:a,onRAF:b,onTimeout:c,abort:d})=>{queueMicrotask(()=>{(null==d?void 0:d())===!0||a()&&requestAnimationFrame(()=>{(null==d?void 0:d())===!0||b()&&setTimeout(()=>{(null==d?void 0:d())!==!0&&c()},0)})})})({abort:g,onMicroTask:()=>"uninitialized-stage"!==e.current.kind&&(e.current={...e.current,kind:"js-end-stage",jsEndDetail:performance.now()},!0),onRAF:()=>{var c;return"js-end-stage"!==e.current.kind&&"raf-stage"!==e.current.kind?(null==(c=null==b?void 0:b.onError)||c.call(b,e.current.interactionUUID),jQ("bad transition to raf"),e.current={kind:"uninitialized-stage",interactionUUID:gu(),stageStart:Date.now(),interactionType:a},!1):(e.current={...e.current,kind:"raf-stage",rafStart:performance.now()},!0)},onTimeout:()=>{var c;if("raf-stage"!==e.current.kind){null==(c=null==b?void 0:b.onError)||c.call(b,e.current.interactionUUID),e.current={kind:"uninitialized-stage",interactionUUID:gu(),stageStart:Date.now(),interactionType:a},jQ("raf->timeout");return}let d=Date.now(),f=Object.freeze({...e.current,kind:"timeout-stage",blockingTimeEnd:d,commitEnd:performance.now()});e.current={kind:"uninitialized-stage",interactionUUID:gu(),stageStart:d,interactionType:a};let g=!1,h=a=>{var c;g=!0;let d={detailedTiming:f,latency:"auto-complete-race"===a.kind?a.detailedTiming.commitEnd-a.detailedTiming.interactionStartDetail:a.entry.latency,completedAt:Date.now(),flushNeeded:!0};null==(c=null==b?void 0:b.onComplete)||c.call(b,f.interactionUUID,d,a);let e=j4.filter(a=>a.interactionUUID!==f.interactionUUID);return j4=jR.fromArray(e,25),d},i={completeInteraction:h,endDateTime:Date.now(),startDateTime:f.blockingTimeStart,type:a,interactionUUID:f.interactionUUID};if(j4.push(i),j7())setTimeout(()=>{if(g)return;h({kind:"auto-complete-race",detailedTiming:f,interactionUUID:f.interactionUUID});let a=j4.filter(a=>a.interactionUUID!==f.interactionUUID);j4=jR.fromArray(a,25)},1e3);else{let a=j4.filter(a=>a.interactionUUID!==f.interactionUUID);j4=jR.fromArray(a,25),h({kind:"auto-complete-race",detailedTiming:f,interactionUUID:f.interactionUUID})}}})},h=a=>{let b=gu();g(a,b,()=>b!==c)};return"keyboard"===a&&document.addEventListener("keypress",h),()=>{document.removeEventListener(d({phase:"start"}),f,{capture:!0}),document.removeEventListener("keypress",h)}},j6=a=>{var b;return null==(b=x(a,a=>{if(s(a))return!0}))?void 0:b.stateNode},j7=()=>"PerformanceEventTiming"in globalThis,j8=a=>{let b=b=>{var c,d,e,f,g,h,i;let j=D(b.type);if(!j)return;let k=a[j];if(!k){let d=new Set,e=b.return&&iy(b.return),f=e&&D(e[0]);f&&d.add(f);let{selfTime:g,totalTime:h}=A(b),i=i1(b),k={current:[],changes:new Set,changesCounts:new Map},l={fiberProps:i.fiberProps||k,fiberState:i.fiberState||k,fiberContext:i.fiberContext||k};a[j]={renderCount:1,hasMemoCache:B(b),wasFiberRenderMount:ka(b),parents:d,selfTime:g,totalTime:h,nodeInfo:[{element:j6(b),name:null!=(c=D(b.type))?c:"Unknown",selfTime:A(b).selfTime}],changes:l};return}if(null==(e=null==(d=iy(b))?void 0:d[0])?void 0:e.type){let a=b.return&&iy(b.return),c=a&&D(a[0]);c&&k.parents.add(c)}let{selfTime:l,totalTime:m}=A(b),n=i1(b),o={current:[],changes:new Set,changesCounts:new Map};k.wasFiberRenderMount=k.wasFiberRenderMount||ka(b),k.hasMemoCache=k.hasMemoCache||B(b),k.changes={fiberProps:j9((null==(f=k.changes)?void 0:f.fiberProps)||o,n.fiberProps||o),fiberState:j9((null==(g=k.changes)?void 0:g.fiberState)||o,n.fiberState||o),fiberContext:j9((null==(h=k.changes)?void 0:h.fiberContext)||o,n.fiberContext||o)},k.renderCount+=1,k.selfTime+=l,k.totalTime+=m,k.nodeInfo.push({element:j6(b),name:null!=(i=D(b.type))?i:"Unknown",selfTime:A(b).selfTime})};return lw.interactionListeningForRenders=b,()=>{lw.interactionListeningForRenders===b&&(lw.interactionListeningForRenders=null)}},j9=(a,b)=>{let c={current:[...a.current],changes:new Set,changesCounts:new Map};for(let a of b.current)c.current.some(b=>b.name===a.name)||c.current.push(a);for(let d of b.changes)if("string"==typeof d||"number"==typeof d){c.changes.add(d);let e=a.changesCounts.get(d)||0,f=b.changesCounts.get(d)||0;c.changesCounts.set(d,e+f)}return c},ka=a=>{if(!a.alternate)return!0;let b=a.alternate,c=b&&null!=b.memoizedState&&null!=b.memoizedState.element&&!0!==b.memoizedState.isDehydrated,d=null!=a.memoizedState&&null!=a.memoizedState.element&&!0!==a.memoizedState.isDehydrated;return!c&&d},kb=a=>{let b,c=new Set,d=(a,d)=>{let e="function"==typeof a?a(b):a;if(!Object.is(e,b)){let a=b;b=(null!=d?d:"object"!=typeof e||null===e)?e:Object.assign({},b,e),c.forEach(c=>c(b,a))}},e=()=>b,f={setState:d,getState:e,getInitialState:()=>g,subscribe:(a,d)=>{let e,f;d?(e=a,f=d):f=a;let g=e?e(b):void 0,h=(a,b)=>{if(e){let c=e(a),d=e(b);Object.is(g,c)||(g=c,f(c,d))}else f(a,b)};return c.add(h),()=>c.delete(h)}},g=b=a(d,e,f);return f},kc=a=>a?kb(a):kb,kd=null;kc()(a=>({state:{events:[]},actions:{addEvent:b=>{a(a=>({state:{events:[...a.state.events,b]}}))},clear:()=>{a({state:{events:[]}})}}}));var ke=kc()((a,b)=>{let c=new Set;return{state:{events:new jR(200)},actions:{addEvent:d=>{c.forEach(a=>a(d));let e=[...b().state.events,d],f=new Set;e.forEach(a=>{if("interaction"!==a.kind){let b;(b=e.find(b=>{if("long-render"!==b.kind&&b.id!==a.id&&(a.data.startAt<=b.data.startAt&&a.data.endAt<=b.data.endAt&&a.data.endAt>=b.data.startAt||b.data.startAt<=a.data.startAt&&b.data.endAt>=a.data.startAt||a.data.startAt<=b.data.startAt&&a.data.endAt>=b.data.endAt))return!0}))&&(()=>{f.add(a.id)})()}});let g=e.filter(a=>!f.has(a.id));a(()=>({state:{events:jR.fromArray(g,200)}}))},addListener:a=>(c.add(a),()=>{c.delete(a)}),clear:()=>{a({state:{events:new jR(200)}})}}}}),kf=null,kg=null,kh=null,ki=[],kj=a=>{var b;let c=a.filter(a=>a.length>2);return 0===c.length?null!=(b=a.at(-1))?b:"Unknown":c.at(-1)},kk=a=>{switch(a.kind){case"interaction":{let{renderTime:b,otherJSTime:c,framePreparation:d,frameConstruction:e,frameDraw:f}=a;return b+c+d+e+(null!=f?f:0)}case"dropped-frames":return a.otherTime+a.renderTime}},kl=a=>{let b=kk(a.timing);switch(a.kind){case"interaction":if(b<200)return"low";if(b<500)return"needs-improvement";return"high";case"dropped-frames":if(b<50)return"low";if(b<150)return"needs-improvement";return"high"}},km=aI(null),kn=({size:a=24,className:b})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:a,height:a,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:hA(["lucide lucide-chevron-right",b]),children:ce("path",{d:"m9 18 6-6-6-6"})}),ko=({className:a="",size:b=24,events:c=[]})=>{let d=c.includes(!0),e=c.filter(a=>a).length,f=d?Math.max(.6*b,14):Math.max(.4*b,6);return ce("div",{className:"relative",children:[ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:b,height:b,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:`lucide lucide-bell ${a}`,children:[ce("path",{d:"M10.268 21a2 2 0 0 0 3.464 0"}),ce("path",{d:"M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"})]}),c.length>0&&e>0&&lx.options.value.showNotificationCount&&ce("div",{className:hA(["absolute",d?"-top-2.5 -right-2.5":"-top-1 -right-1","rounded-full","flex items-center justify-center","text-[8px] font-medium text-white","aspect-square",d?"bg-red-500/90":"bg-purple-500/90"]),style:{width:`${f}px`,height:`${f}px`,padding:d?"0.5px":"0"},children:d&&(e>99?">99":e)})]})},kp=({className:a="",size:b=24})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:b,height:b,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:a,children:[ce("path",{d:"M18 6 6 18"}),ce("path",{d:"m6 6 12 12"})]}),kq=({className:a="",size:b=24})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:b,height:b,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:a,children:[ce("path",{d:"M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z"}),ce("path",{d:"M16 9a5 5 0 0 1 0 6"}),ce("path",{d:"M19.364 18.364a9 9 0 0 0 0-12.728"})]}),kr=({className:a="",size:b=24})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:b,height:b,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:a,children:[ce("path",{d:"M16 9a5 5 0 0 1 .95 2.293"}),ce("path",{d:"M19.364 5.636a9 9 0 0 1 1.889 9.96"}),ce("path",{d:"m2 2 20 20"}),ce("path",{d:"m7 7-.587.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298V11"}),ce("path",{d:"M9.828 4.172A.686.686 0 0 1 11 4.657v.686"})]}),ks=({size:a=24,className:b})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:a,height:a,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:hA(["lucide lucide-arrow-left",b]),children:[ce("path",{d:"m12 19-7-7 7-7"}),ce("path",{d:"M19 12H5"})]}),kt=({className:a="",size:b=24})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:b,height:b,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:a,children:[ce("path",{d:"M14 4.1 12 6"}),ce("path",{d:"m5.1 8-2.9-.8"}),ce("path",{d:"m6 12-1.9 2"}),ce("path",{d:"M7.2 2.2 8 5.1"}),ce("path",{d:"M9.037 9.69a.498.498 0 0 1 .653-.653l11 4.5a.5.5 0 0 1-.074.949l-4.349 1.041a1 1 0 0 0-.74.739l-1.04 4.35a.5.5 0 0 1-.95.074z"})]}),ku=({className:a="",size:b=24})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:b,height:b,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:a,children:[ce("path",{d:"M10 8h.01"}),ce("path",{d:"M12 12h.01"}),ce("path",{d:"M14 8h.01"}),ce("path",{d:"M16 12h.01"}),ce("path",{d:"M18 8h.01"}),ce("path",{d:"M6 8h.01"}),ce("path",{d:"M7 16h10"}),ce("path",{d:"M8 12h.01"}),ce("rect",{width:"20",height:"16",x:"2",y:"4",rx:"2"})]}),kv=({className:a="",size:b=24})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:b,height:b,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",className:a,style:{transform:"rotate(180deg)"},children:[ce("circle",{cx:"12",cy:"12",r:"10"}),ce("path",{d:"m4.9 4.9 14.2 14.2"})]}),kw=({className:a="",size:b=24})=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:b,height:b,viewBox:"0 0 24 24",fill:"none",stroke:"currentColor",strokeWidth:"2",strokeLinecap:"round",strokeLinejoin:"round",className:a,children:[ce("polyline",{points:"22 17 13.5 8.5 8.5 13.5 2 7"}),ce("polyline",{points:"16 17 22 17 22 11"})]}),kx=({children:a,triggerContent:b,wrapperProps:c})=>{var d;let[e,f]=aX("closed"),[g,h]=aX(null),[i,j]=aX({width:window.innerWidth,height:window.innerHeight}),k=a$(null),l=a$(null),m=a1(lo),n=a$(!1);aY(()=>{let a=()=>{j({width:window.innerWidth,height:window.innerHeight}),o()};return window.addEventListener("resize",a),()=>window.removeEventListener("resize",a)},[]);let o=()=>{if(k.current&&m){let a=k.current.getBoundingClientRect(),b=m.getBoundingClientRect(),c=a.left+a.width/2,d=a.top;h(new DOMRect(c-b.left,d-b.top,a.width,a.height))}};aY(()=>{o()},[k.current]),aY(()=>{if("opening"===e){let a=setTimeout(()=>f("open"),120);return()=>clearTimeout(a)}if("closing"===e){let a=setTimeout(()=>f("closed"),120);return()=>clearTimeout(a)}},[e]),aY(()=>{let a=setInterval(()=>{n.current||"closed"===e||f("closing")},1e3);return()=>clearInterval(a)},[e]);let p=(()=>{var a;if(!g||!m)return{top:0,left:0};let b=m.getBoundingClientRect(),c=(null==(a=l.current)?void 0:a.offsetHeight)||40,d=g.x+b.left,e=g.y+b.top,f=d,h=e-4;return f-87.5<5?f=92.5:f+87.5>i.width-5&&(f=i.width-5-87.5),h-c<5&&(h=e+g.height+4),{top:h-b.top,left:f-b.left}})();return ce(at,{children:[m&&g&&"closed"!==e&&((d=ar(b2,{__v:ce("div",{ref:l,className:hA(["absolute z-100 bg-white text-black rounded-lg px-3 py-2 shadow-lg","transition-[opacity] duration-120 ease-out",'after:content-[""] after:absolute after:top-[100%]',"after:left-1/2 after:-translate-x-1/2","after:w-[10px] after:h-[6px]","after:border-l-[5px] after:border-l-transparent","after:border-r-[5px] after:border-r-transparent","after:border-t-[6px] after:border-t-white","pointer-events-none","opening"===e||"closing"===e?"opacity-0":"opacity-100"]),style:{top:p.top+"px",left:p.left+"px",transform:`translate(-50%, calc(-100% - 4px)) scale(${"open"===e?1:.97})`,minWidth:"175px",willChange:"opacity, transform"},children:a}),h:m})).containerInfo=m,d),ce("div",{ref:k,onMouseEnter:()=>{n.current=!0,o(),f("opening")},onMouseLeave:()=>{n.current=!1,o(),f("closing")},...c,children:b})]})},ky=({selectedEvent:a})=>{let{notificationState:b,setNotificationState:c,setRoute:d}=a1(km);return ce("div",{className:hA(["flex w-full justify-between items-center px-3 py-2 text-xs"]),children:[ce("div",{className:hA(["bg-[#18181B] flex items-center gap-x-1 p-1 rounded-sm"]),children:[ce("button",{onClick:()=>{d({route:"render-visualization",routeMessage:null})},className:hA(["w-1/2 flex items-center justify-center whitespace-nowrap py-[5px] px-1 gap-x-1","render-visualization"===b.route||"render-explanation"===b.route?"text-white bg-[#7521c8] rounded-sm":"text-[#6E6E77] bg-[#18181B] rounded-sm"]),children:"Ranked"}),ce("button",{onClick:()=>{d({route:"other-visualization",routeMessage:null})},className:hA(["w-1/2 flex items-center justify-center whitespace-nowrap py-[5px] px-1 gap-x-1","other-visualization"===b.route?"text-white bg-[#7521c8] rounded-sm":"text-[#6E6E77] bg-[#18181B] rounded-sm"]),children:"Overview"}),ce("button",{onClick:()=>{d({route:"optimize",routeMessage:null})},className:hA(["w-1/2 flex items-center justify-center whitespace-nowrap py-[5px] px-1 gap-x-1","optimize"===b.route?"text-white bg-[#7521c8] rounded-sm":"text-[#6E6E77] bg-[#18181B] rounded-sm"]),children:ce("span",{children:"Prompts"})})]}),ce(kx,{triggerContent:ce("button",{onClick:()=>{c(a=>{a.audioNotificationsOptions.enabled&&"closed"!==a.audioNotificationsOptions.audioContext.state&&a.audioNotificationsOptions.audioContext.close();let b=a.audioNotificationsOptions.enabled;localStorage.setItem("react-scan-notifications-audio",String(!b));let c=new AudioContext;return a.audioNotificationsOptions.enabled||gv(c),b&&c.close(),{...a,audioNotificationsOptions:b?{audioContext:null,enabled:!1}:{audioContext:c,enabled:!0}}})},className:"ml-auto",children:ce("div",{className:hA(["flex gap-x-2 justify-center items-center text-[#6E6E77]"]),children:[ce("span",{children:"Alerts"}),b.audioNotificationsOptions.enabled?ce(kq,{size:16,className:"text-[#6E6E77]"}):ce(kr,{size:16,className:"text-[#6E6E77]"})]})}),children:ce(at,{children:"Play a chime when a slowdown is recorded"})})]})},kz=a=>{let b="";return a.toSorted((a,b)=>b.totalTime-a.totalTime).slice(0,30).filter(a=>a.totalTime>5).forEach(a=>{let c="";c+="Component Name:",c+=a.name,c+="\n",c+=`Rendered: ${a.count} times
`,c+=`Sum of self times for ${a.name} is ${a.totalTime.toFixed(0)}ms
`,a.changes.props.length>0&&(c+=`Changed props for all ${a.name} instances ("name:count" pairs)
`,a.changes.props.forEach(a=>{c+=`${a.name}:${a.count}x
`})),a.changes.state.length>0&&(c+=`Changed state for all ${a.name} instances ("hook index:count" pairs)
`,a.changes.state.forEach(a=>{c+=`${a.index}:${a.count}x
`})),a.changes.context.length>0&&(c+=`Changed context for all ${a.name} instances ("context display name (if exists):count" pairs)
`,a.changes.context.forEach(a=>{c+=`${a.name}:${a.count}x
`})),b+=c,b+="\n"}),b},kA=(a,b)=>(()=>{switch(a){case"data":switch(b.kind){case"dropped-frames":return(({renderTime:a,otherTime:b,formattedReactData:c})=>`I will provide you with a set of high level, and low level performance data about a large frame drop in a React App:
### High level
- react component render time: ${a.toFixed(0)}ms
- how long it took to run everything else (other JavaScript, hooks like useEffect, style recalculations, layerization, paint & commit and everything else the browser might do to draw a new frame after javascript mutates the DOM): ${b}ms

### Low level
We also have lower level information about react components, such as their render time, and which props/state/context changed when they re-rendered.
${c}`)({formattedReactData:kz(b.groupedFiberRenders),renderTime:b.groupedFiberRenders.reduce((a,b)=>a+b.totalTime,0),otherTime:b.timing.otherTime});case"interaction":return(({renderTime:a,eHandlerTimeExcludingRenders:b,toRafTime:c,commitTime:d,framePresentTime:e,formattedReactData:f})=>`I will provide you with a set of high level, and low level performance data about an interaction in a React App:
### High level
- react component render time: ${a.toFixed(0)}ms
- how long it took to run javascript event handlers (EXCLUDING REACT RENDERS): ${b.toFixed(0)}ms
- how long it took from the last event handler time, to the last request animation frame: ${c.toFixed(0)}ms
	- things like prepaint, style recalculations, layerization, async web API's like observers may occur during this time
- how long it took from the last request animation frame to when the dom was committed: ${d.toFixed(0)}ms
	- during this period you will see paint, commit, potential style recalcs, and other misc browser activity. Frequently high times here imply css that makes the browser do a lot of work, or mutating expensive dom properties during the event handler stage. This can be many things, but it narrows the problem scope significantly when this is high
${null===e?"":`- how long it took from dom commit for the frame to be presented: ${e.toFixed(0)}ms. This is when information about how to paint the next frame is sent to the compositor threads, and when the GPU does work. If this is high, look for issues that may be a bottleneck for operations occurring during this time`}

### Low level
We also have lower level information about react components, such as their render time, and which props/state/context changed when they re-rendered.
${f}`)({commitTime:b.timing.frameConstruction,eHandlerTimeExcludingRenders:b.timing.otherJSTime,formattedReactData:kz(b.groupedFiberRenders),framePresentTime:b.timing.frameDraw,renderTime:b.groupedFiberRenders.reduce((a,b)=>a+b.totalTime,0),toRafTime:b.timing.framePreparation})}case"explanation":switch(b.kind){case"dropped-frames":return(({renderTime:a,otherTime:b,formattedReactData:c})=>`Your goal will be to help me find the source of a performance problem in a React App. I collected a large dataset about this specific performance problem.

We have the high level time of how much react spent rendering, and what else the browser spent time on during this slowdown

- react component render time: ${a.toFixed(0)}ms
- other time (other JavaScript, hooks like useEffect, style recalculations, layerization, paint & commit and everything else the browser might do to draw a new frame after javascript mutates the DOM): ${b}ms


We also have lower level information about react components, such as their render time, and which props/state/context changed when they re-rendered.

${c}

You may notice components have many renders, but much fewer props/state/context changes. This normally implies most of the components could have been memoized to avoid computation

It's also important to remember if a component had no props/state/context change, and it was memoized, it would not render. So a flow we can go through is:
- find the most expensive components
- see what's causing them to render
- determine how you can make those state/props/context not change for a large set of the renders
- once there are no more changes left, you can memoize the component so it no longer unnecessarily re-renders. 


An important thing to note is that if you see a lot of react renders (some components with very high render counts), but other time is much higher than render time, it is possible that the components with lots of renders run hooks like useEffect/useLayoutEffect, which run outside of what we profile (just react render time).

It's also good to note that react profiles hook times in development, and if many hooks are called (lets say 5,000 components all called a useEffect), it will have to profile every single one, and this can add significant overhead when thousands of effects ran.

If it's not possible to explain the root problem from this data, please ask me for more data explicitly, and what we would need to know to find the source of the performance problem.
`)({formattedReactData:kz(b.groupedFiberRenders),renderTime:b.groupedFiberRenders.reduce((a,b)=>a+b.totalTime,0),otherTime:b.timing.otherTime});case"interaction":return(({interactionType:a,name:b,time:c,renderTime:d,eHandlerTimeExcludingRenders:e,toRafTime:f,commitTime:g,framePresentTime:h,formattedReactData:i})=>`Your goal will be to help me find the source of a performance problem. I collected a large dataset about this specific performance problem.

There was a ${a} on a component named ${b}. This means, roughly, the component that handled the ${a} event was named ${b}.

We have a set of high level, and low level data about the performance issue.

The click took ${c.toFixed(0)}ms from interaction start, to when a new frame was presented to a user.

We also provide you with a breakdown of what the browser spent time on during the period of interaction start to frame presentation.

- react component render time: ${d.toFixed(0)}ms
- how long it took to run javascript event handlers (EXCLUDING REACT RENDERS): ${e.toFixed(0)}ms
- how long it took from the last event handler time, to the last request animation frame: ${f.toFixed(0)}ms
	- things like prepaint, style recalculations, layerization, async web API's like observers may occur during this time
- how long it took from the last request animation frame to when the dom was committed: ${g.toFixed(0)}ms
	- during this period you will see paint, commit, potential style recalcs, and other misc browser activity. Frequently high times here imply css that makes the browser do a lot of work, or mutating expensive dom properties during the event handler stage. This can be many things, but it narrows the problem scope significantly when this is high
${null===h?"":`- how long it took from dom commit for the frame to be presented: ${h.toFixed(0)}ms. This is when information about how to paint the next frame is sent to the compositor threads, and when the GPU does work. If this is high, look for issues that may be a bottleneck for operations occurring during this time`}

We also have lower level information about react components, such as their render time, and which props/state/context changed when they re-rendered.

${i}


You may notice components have many renders, but much fewer props/state/context changes. This normally implies most of the components could have been memoized to avoid computation

It's also important to remember if a component had no props/state/context change, and it was memoized, it would not render. So a flow we can go through is:
- find the most expensive components
- see what's causing them to render
- determine how you can make those state/props/context not change for a large set of the renders
- once there are no more changes left, you can memoize the component so it no longer unnecessarily re-renders. 


An important thing to note is that if you see a lot of react renders (some components with very high render counts), but javascript excluding renders is much higher than render time, it is possible that the components with lots of renders run hooks like useEffect/useLayoutEffect, which run during the JS event handler period.

It's also good to note that react profiles hook times in development, and if many hooks are called (lets say 5,000 components all called a useEffect), it will have to profile every single one. And it may also be the case the comparison of the hooks dependency can be expensive, and that would not be tracked in render time.

If it's not possible to explain the root problem from this data, please ask me for more data explicitly, and what we would need to know to find the source of the performance problem.
`)({commitTime:b.timing.frameConstruction,eHandlerTimeExcludingRenders:b.timing.otherJSTime,formattedReactData:kz(b.groupedFiberRenders),framePresentTime:b.timing.frameDraw,interactionType:b.type,name:kj(b.componentPath),renderTime:b.groupedFiberRenders.reduce((a,b)=>a+b.totalTime,0),time:kk(b.timing),toRafTime:b.timing.framePreparation})}case"fix":switch(b.kind){case"dropped-frames":return(({renderTime:a,otherTime:b,formattedReactData:c})=>`You will attempt to implement a performance improvement to a large slowdown in a react app

Your should split your goals into 2 parts:
- identifying the problem
- fixing the problem
	- it is okay to implement a fix even if you aren't 100% sure the fix solves the performance problem. When you aren't sure, you should tell the user to try repeating the interaction, and feeding the "Formatted Data" in the React Scan notifications optimize tab. This allows you to start a debugging flow with the user, where you attempt a fix, and observe the result. The user may make a mistake when they pass you the formatted data, so must make sure, given the data passed to you, that the associated data ties to the same interaction you were trying to debug.

Make sure to check if the user has the react compiler enabled (project dependent, configured through build tool), so you don't unnecessarily memoize components. If it is, you do not need to worry about memoizing user components

One challenge you may face is the performance problem lies in a node_module, not in user code. If you are confident the problem originates because of a node_module, there are multiple strategies, which are context dependent:
- you can try to work around the problem, knowing which module is slow
- you can determine if its possible to resolve the problem in the node_module by modifying non node_module code
- you can monkey patch the node_module to experiment and see if it's really the problem (you can modify a functions properties to hijack the call for example)
- you can determine if it's feasible to replace whatever node_module is causing the problem with a performant option (this is an extreme)


We have the high level time of how much react spent rendering, and what else the browser spent time on during this slowdown

- react component render time: ${a.toFixed(0)}ms
- other time: ${b}ms


We also have lower level information about react components, such as their render time, and which props/state/context changed when they re-rendered.

${c}

You may notice components have many renders, but much fewer props/state/context changes. This normally implies most of the components could have been memoized to avoid computation

It's also important to remember if a component had no props/state/context change, and it was memoized, it would not render. So the flow should be:
- find the most expensive components
- see what's causing them to render
- determine how you can make those state/props/context not change for a large set of the renders
- once there are no more changes left, you can memoize the component so it no longer unnecessarily re-renders. 

An important thing to note is that if you see a lot of react renders (some components with very high render counts), but other time is much higher than render time, it is possible that the components with lots of renders run hooks like useEffect/useLayoutEffect, which run outside of what we profile (just react render time).

It's also good to note that react profiles hook times in development, and if many hooks are called (lets say 5,000 components all called a useEffect), it will have to profile every single one. And it may also be the case the comparison of the hooks dependency can be expensive, and that would not be tracked in render time.

If a node_module is the component with high renders, you can experiment to see if that component is the root issue (because of hooks). You should use the same instructions for node_module debugging mentioned previously.

If renders don't seem to be the problem, see if there are any expensive CSS properties being added/mutated, or any expensive DOM Element mutations/new elements being created that could cause this slowdown. 
`)({formattedReactData:kz(b.groupedFiberRenders),renderTime:b.groupedFiberRenders.reduce((a,b)=>a+b.totalTime,0),otherTime:b.timing.otherTime});case"interaction":return(({interactionType:a,name:b,componentPath:c,time:d,renderTime:e,eHandlerTimeExcludingRenders:f,toRafTime:g,commitTime:h,framePresentTime:i,formattedReactData:j})=>`You will attempt to implement a performance improvement to a user interaction in a React app. You will be provided with data about the interaction, and the slow down.

Your should split your goals into 2 parts:
- identifying the problem
- fixing the problem
	- it is okay to implement a fix even if you aren't 100% sure the fix solves the performance problem. When you aren't sure, you should tell the user to try repeating the interaction, and feeding the "Formatted Data" in the React Scan notifications optimize tab. This allows you to start a debugging flow with the user, where you attempt a fix, and observe the result. The user may make a mistake when they pass you the formatted data, so must make sure, given the data passed to you, that the associated data ties to the same interaction you were trying to debug.


Make sure to check if the user has the react compiler enabled (project dependent, configured through build tool), so you don't unnecessarily memoize components. If it is, you do not need to worry about memoizing user components

One challenge you may face is the performance problem lies in a node_module, not in user code. If you are confident the problem originates because of a node_module, there are multiple strategies, which are context dependent:
- you can try to work around the problem, knowing which module is slow
- you can determine if its possible to resolve the problem in the node_module by modifying non node_module code
- you can monkey patch the node_module to experiment and see if it's really the problem (you can modify a functions properties to hijack the call for example)
- you can determine if it's feasible to replace whatever node_module is causing the problem with a performant option (this is an extreme)

The interaction was a ${a} on the component named ${b}. This component has the following ancestors ${c}. This is the path from the component, to the root. This should be enough information to figure out where this component is in the user's code base

This path is the component that was clicked, so it should tell you roughly where component had an event handler that triggered a state change.

Please note that the leaf node of this path might not be user code (if they use a UI library), and they may contain many wrapper components that just pass through children that aren't relevant to the actual click. So make you sure analyze the path and understand what the user code is doing

We have a set of high level, and low level data about the performance issue.

The click took ${d.toFixed(0)}ms from interaction start, to when a new frame was presented to a user.

We also provide you with a breakdown of what the browser spent time on during the period of interaction start to frame presentation.

- react component render time: ${e.toFixed(0)}ms
- how long it took to run javascript event handlers (EXCLUDING REACT RENDERS): ${f.toFixed(0)}ms
- how long it took from the last event handler time, to the last request animation frame: ${g.toFixed(0)}ms
	- things like prepaint, style recalculations, layerization, async web API's like observers may occur during this time
- how long it took from the last request animation frame to when the dom was committed: ${h.toFixed(0)}ms
	- during this period you will see paint, commit, potential style recalcs, and other misc browser activity. Frequently high times here imply css that makes the browser do a lot of work, or mutating expensive dom properties during the event handler stage. This can be many things, but it narrows the problem scope significantly when this is high
${null===i?"":`- how long it took from dom commit for the frame to be presented: ${i.toFixed(0)}ms. This is when information about how to paint the next frame is sent to the compositor threads, and when the GPU does work. If this is high, look for issues that may be a bottleneck for operations occurring during this time`}


We also have lower level information about react components, such as their render time, and which props/state/context changed when they re-rendered.

${j}

You may notice components have many renders, but much fewer props/state/context changes. This normally implies most of the components could have been memoized to avoid computation

It's also important to remember if a component had no props/state/context change, and it was memoized, it would not render. So the flow should be:
- find the most expensive components
- see what's causing them to render
- determine how you can make those state/props/context not change for a large set of the renders
- once there are no more changes left, you can memoize the component so it no longer unnecessarily re-renders. 

An important thing to note is that if you see a lot of react renders (some components with very high render counts), but javascript excluding renders is much higher than render time, it is possible that the components with lots of renders run hooks like useEffect/useLayoutEffect, which run during the JS event handler period.

It's also good to note that react profiles hook times in development, and if many hooks are called (lets say 5,000 components all called a useEffect), it will have to profile every single one. And it may also be the case the comparison of the hooks dependency can be expensive, and that would not be tracked in render time.

If a node_module is the component with high renders, you can experiment to see if that component is the root issue (because of hooks). You should use the same instructions for node_module debugging mentioned previously.

`)({commitTime:b.timing.frameConstruction,componentPath:b.componentPath.join(">"),eHandlerTimeExcludingRenders:b.timing.otherJSTime,formattedReactData:kz(b.groupedFiberRenders),framePresentTime:b.timing.frameDraw,interactionType:b.type,name:kj(b.componentPath),renderTime:b.groupedFiberRenders.reduce((a,b)=>a+b.totalTime,0),time:kk(b.timing),toRafTime:b.timing.framePreparation})}}})(),kB=({selectedEvent:a})=>{let[b,c]=aX("fix"),[d,e]=aX(!1);return ce("div",{className:hA(["w-full h-full"]),children:[ce("div",{className:hA(["border border-[#27272A] rounded-sm h-4/5 text-xs overflow-hidden"]),children:[ce("div",{className:hA(["bg-[#18181B] p-1 rounded-t-sm"]),children:ce("div",{className:hA(["flex items-center gap-x-1"]),children:[ce("button",{onClick:()=>c("fix"),className:hA(["flex items-center justify-center whitespace-nowrap py-1.5 px-3 rounded-sm","fix"===b?"text-white bg-[#7521c8]":"text-[#6E6E77] hover:text-white"]),children:"Fix"}),ce("button",{onClick:()=>c("explanation"),className:hA(["flex items-center justify-center whitespace-nowrap py-1.5 px-3 rounded-sm","explanation"===b?"text-white bg-[#7521c8]":"text-[#6E6E77] hover:text-white"]),children:"Explanation"}),ce("button",{onClick:()=>c("data"),className:hA(["flex items-center justify-center whitespace-nowrap py-1.5 px-3 rounded-sm","data"===b?"text-white bg-[#7521c8]":"text-[#6E6E77] hover:text-white"]),children:"Data"})]})}),ce("div",{className:hA(["overflow-y-auto h-full"]),children:ce("pre",{className:hA(["p-2 h-full","whitespace-pre-wrap break-words","text-gray-300 font-mono "]),children:kA(b,a)})})]}),ce("button",{onClick:async()=>{let c=kA(b,a);await navigator.clipboard.writeText(c),e(!0),setTimeout(()=>e(!1),1e3)},className:hA(["mt-4 px-4 py-2 bg-[#18181B] text-[#6E6E77] rounded-sm","hover:text-white transition-colors duration-200","flex items-center justify-center gap-x-2 text-xs"]),children:[ce("span",{children:d?"Copied!":"Copy Prompt"}),ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:"16",height:"16",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor",strokeWidth:"2",strokeLinecap:"round",strokeLinejoin:"round",className:hA(["transition-transform duration-200",d&&"scale-110"]),children:d?ce("path",{d:"M20 6L9 17l-5-5"}):ce(at,{children:[ce("rect",{width:"14",height:"14",x:"8",y:"8",rx:"2",ry:"2"}),ce("path",{d:"M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"})]})})]})]})},kC=({selectedEvent:a})=>{var b,c;let[d]=aX(null!=(b=lA())&&b),{notificationState:e}=a1(km),[f,g]=aX((null==(c=e.routeMessage)?void 0:c.name)?[e.routeMessage.name]:[]),h=((a,b)=>{switch(a.kind){case"dropped-frames":return[...b?[{name:"Total Processing Time",time:kk(a.timing),color:"bg-red-500",kind:"total-processing-time"}]:[{name:"Renders",time:a.timing.renderTime,color:"bg-purple-500",kind:"render"},{name:"JavaScript, DOM updates, Draw Frame",time:a.timing.otherTime,color:"bg-[#4b4b4b]",kind:"other-frame-drop"}]];case"interaction":return[...b?[]:[{name:"Renders",time:a.timing.renderTime,color:"bg-purple-500",kind:"render"}],{name:b?"React Renders, Hooks, Other JavaScript":"JavaScript/React Hooks ",time:a.timing.otherJSTime,color:"bg-[#EFD81A]",kind:"other-javascript"},{name:"Update DOM and Draw New Frame",time:kk(a.timing)-a.timing.renderTime-a.timing.otherJSTime,color:"bg-[#1D3A66]",kind:"other-not-javascript"}]}})(a,d),i=a1(lo);aY(()=>{var a;if(null==(a=e.routeMessage)?void 0:a.name){let a=null==i?void 0:i.querySelector("#overview-scroll-container"),b=null==i?void 0:i.querySelector(`#react-scan-overview-bar-${e.routeMessage.name}`);if(a&&b){let c=b.getBoundingClientRect().top,d=a.getBoundingClientRect().top;a.scrollTop=a.scrollTop+(c-d)}}},[e.route]),aY(()=>{"other-visualization"===e.route&&g(a=>{var b;return(null==(b=e.routeMessage)?void 0:b.name)?[e.routeMessage.name]:a})},[e.route]);let j=h.reduce((a,b)=>a+b.time,0);return ce("div",{className:"rounded-sm border border-zinc-800 text-xs",children:[ce("div",{className:"p-2 border-b border-zinc-800 bg-zinc-900/50",children:ce("div",{className:"flex items-center justify-between",children:[ce("h3",{className:"text-xs font-medium",children:"What was time spent on?"}),ce("span",{className:"text-xs text-zinc-400",children:["Total: ",j.toFixed(0),"ms"]})]})}),ce("div",{className:"divide-y divide-zinc-800",children:h.map(b=>{let c=f.includes(b.kind);return ce("div",{id:`react-scan-overview-bar-${b.kind}`,children:[ce("button",{onClick:()=>g(a=>a.includes(b.kind)?a.filter(a=>a!==b.kind):[...a,b.kind]),className:"w-full px-3 py-2 flex items-center gap-4 hover:bg-zinc-800/50 transition-colors",children:ce("div",{className:"flex-1",children:[ce("div",{className:"flex items-center justify-between mb-2",children:[ce("div",{className:"flex items-center gap-0.5",children:[ce("svg",{className:`h-4 w-4 text-zinc-400 transition-transform ${c?"rotate-90":""}`,fill:"none",stroke:"currentColor",viewBox:"0 0 24 24",children:ce("path",{strokeLinecap:"round",strokeLinejoin:"round",strokeWidth:2,d:"M9 5l7 7-7 7"})}),ce("span",{className:"font-medium flex items-center text-left",children:b.name})]}),ce("span",{className:" text-zinc-400",children:[b.time.toFixed(0),"ms"]})]}),ce("div",{className:"h-1 bg-zinc-800 rounded-full overflow-hidden",children:ce("div",{className:`h-full ${b.color} transition-all`,style:{width:`${b.time/j*100}%`}})})]})}),c&&ce("div",{className:"bg-zinc-900/30 border-t border-zinc-800 px-2.5 py-3",children:ce("p",{className:" text-zinc-400 mb-4 text-xs",children:(()=>{switch(a.kind){case"interaction":switch(b.kind){case"render":return ce(kH,{input:kF(a)});case"other-javascript":return ce(kH,{input:kG(a)});case"other-not-javascript":return ce(kH,{input:kD(a)})}case"dropped-frames":switch(b.kind){case"total-processing-time":return ce(kH,{input:{kind:"total-processing",data:{time:kk(a.timing)}}});case"render":return ce(at,{children:ce(kH,{input:{kind:"render",data:{topByTime:a.groupedFiberRenders.toSorted((a,b)=>b.totalTime-a.totalTime).slice(0,3).map(b=>({name:b.name,percentage:b.totalTime/kk(a.timing)}))}}})});case"other-frame-drop":return ce(kH,{input:{kind:"other"}})}}})()})})]},b.kind)})})]})},kD=a=>{let b=a.groupedFiberRenders.reduce((a,b)=>a+b.count,0),c=a.timing.renderTime,d=kk(a.timing);return b>100?{kind:"high-render-count-update-dom-draw-frame",data:{count:b,percentageOfTotal:c/d*100,copyButton:ce(kE,{})}}:{kind:"update-dom-draw-frame",data:{copyButton:ce(kE,{})}}},kE=()=>{let[a,b]=aX(!1),{notificationState:c}=a1(km);return ce("button",{onClick:async()=>{c.selectedEvent&&(await navigator.clipboard.writeText(kA("explanation",c.selectedEvent)),b(!0),setTimeout(()=>b(!1),1e3))},className:"bg-zinc-800 flex hover:bg-zinc-700 text-zinc-200 px-2 py-1 rounded gap-x-3",children:[ce("span",{children:a?"Copied!":"Copy Prompt"}),ce("svg",{xmlns:"http://www.w3.org/2000/svg",width:"16",height:"16",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor",strokeWidth:"2",strokeLinecap:"round",strokeLinejoin:"round",className:hA(["transition-transform duration-200",a&&"scale-110"]),children:a?ce("path",{d:"M20 6L9 17l-5-5"}):ce(at,{children:[ce("rect",{width:"14",height:"14",x:"8",y:"8",rx:"2",ry:"2"}),ce("path",{d:"M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"})]})})]})},kF=a=>a.timing.renderTime/kk(a.timing)>.3?{kind:"render",data:{topByTime:a.groupedFiberRenders.toSorted((a,b)=>b.totalTime-a.totalTime).slice(0,3).map(b=>({percentage:b.totalTime/kk(a.timing),name:b.name}))}}:{kind:"other"},kG=a=>{let b=a.groupedFiberRenders.reduce((a,b)=>a+b.count,0);return a.timing.otherJSTime/kk(a.timing)<.2?{kind:"js-explanation-base"}:a.groupedFiberRenders.find(a=>a.count>200)||a.groupedFiberRenders.reduce((a,b)=>a+b.count,0)>500?{kind:"high-render-count-high-js",data:{renderCount:b,topByCount:a.groupedFiberRenders.filter(a=>a.count>100).toSorted((a,b)=>b.count-a.count).slice(0,3)}}:a.timing.otherJSTime/kk(a.timing)>.3?a.timing.renderTime>.2?{kind:"js-explanation-base"}:{kind:"low-render-count-high-js",data:{renderCount:b}}:{kind:"js-explanation-base"}},kH=({input:a})=>{switch(a.kind){case"total-processing":return ce("div",{className:hA(["text-[#E4E4E7] text-[10px] leading-6 flex flex-col gap-y-2"]),children:[ce("p",{children:["This is the time it took to draw the entire frame that was presented to the user. To be at 60FPS, this number needs to be ","<=16ms"]}),ce("p",{children:'To debug the issue, check the "Ranked" tab to see if there are significant component renders'}),ce("p",{children:"On a production React build, React Scan can't access the time it took for component to render. To get that information, run React Scan on a development build"}),ce("p",{children:["To understand precisely what caused the slowdown while in production, use the ",ce("strong",{children:"Chrome profiler"})," and analyze the function call times."]}),ce("p",{})]});case"render":return ce("div",{className:hA(["text-[#E4E4E7] text-[10px] leading-6 flex flex-col gap-y-2"]),children:[ce("p",{children:"This is the time it took React to run components, and internal logic to handle the output of your component."}),ce("div",{className:hA(["flex flex-col"]),children:[ce("p",{children:"The slowest components for this time period were:"}),a.data.topByTime.map(a=>ce("div",{children:[ce("strong",{children:a.name}),":"," ",(100*a.percentage).toFixed(0),"% of total"]},a.name))]}),ce("p",{children:'To view the render times of all your components, and what caused them to render, go to the "Ranked" tab'}),ce("p",{children:'The "Ranked" tab shows the render times of every component.'}),ce("p",{children:"The render times of the same components are grouped together into one bar."}),ce("p",{children:"Clicking the component will show you what props, state, or context caused the component to re-render."})]});case"js-explanation-base":return ce("div",{className:hA(["text-[#E4E4E7] text-[10px] leading-6 flex flex-col gap-y-2"]),children:[ce("p",{children:"This is the period when JavaScript hooks and other JavaScript outside of React Renders run."}),ce("p",{children:["The most common culprit for high JS time is expensive hooks, like expensive callbacks inside of ",ce("code",{children:"useEffect"}),"'s or a large number of useEffect's called, but this can also be JavaScript event handlers (",ce("code",{children:"'onclick'"}),", ",ce("code",{children:"'onchange'"}),") that performed expensive computation."]}),ce("p",{children:"If you have lots of components rendering that call hooks, like useEffect, it can add significant overhead even if the callbacks are not expensive. If this is the case, you can try optimizing the renders of those components to avoid the hook from having to run."}),ce("p",{children:["You should profile your app using the"," ",ce("strong",{children:"Chrome DevTools profiler"})," to learn exactly which functions took the longest to execute."]})]});case"high-render-count-high-js":return ce("div",{className:hA(["text-[#E4E4E7] text-[10px] leading-6 flex flex-col gap-y-2"]),children:[ce("p",{children:"This is the period when JavaScript hooks and other JavaScript outside of React Renders run."}),0===a.data.renderCount?ce(at,{children:[ce("p",{children:"There were no renders, which means nothing related to React caused this slowdown. The most likely cause of the slowdown is a slow JavaScript event handler, or code related to a Web API"}),ce("p",{children:["You should try to reproduce the slowdown while profiling your website with the",ce("strong",{children:"Chrome DevTools profiler"})," to see exactly what functions took the longest to execute."]})]}):ce(at,{children:[" ",ce("p",{children:["There were ",ce("strong",{children:a.data.renderCount})," renders, which could have contributed to the high JavaScript/Hook time if they ran lots of hooks, like ",ce("code",{children:"useEffects"}),"."]}),ce("div",{className:hA(["flex flex-col"]),children:[ce("p",{children:"You should try optimizing the renders of:"}),a.data.topByCount.map(a=>ce("div",{children:["- ",ce("strong",{children:a.name})," (rendered ",a.count,"x)"]},a.name))]}),"and then checking if the problem still exists.",ce("p",{children:["You can also try profiling your app using the"," ",ce("strong",{children:"Chrome DevTools profiler"})," to see exactly what functions took the longest to execute."]})]})]});case"low-render-count-high-js":return ce("div",{className:hA(["text-[#E4E4E7] text-[10px] leading-6 flex flex-col gap-y-2"]),children:[ce("p",{children:"This is the period when JavaScript hooks and other JavaScript outside of React Renders run."}),ce("p",{children:["There were only ",ce("strong",{children:a.data.renderCount})," renders detected, which means either you had very expensive hooks like"," ",ce("code",{children:"useEffect"}),"/",ce("code",{children:"useLayoutEffect"}),", or there is other JavaScript running during this interaction that took up the majority of the time."]}),ce("p",{children:["To understand precisely what caused the slowdown, use the"," ",ce("strong",{children:"Chrome profiler"})," and analyze the function call times."]})]});case"high-render-count-update-dom-draw-frame":return ce("div",{className:hA(["text-[#E4E4E7] text-[10px] leading-6 flex flex-col gap-y-2"]),children:[ce("p",{children:"These are the calculations the browser is forced to do in response to the JavaScript that ran during the interaction."}),ce("p",{children:"This can be caused by CSS updates/CSS recalculations, or new DOM elements/DOM mutations."}),ce("p",{children:["During this interaction, there were"," ",ce("strong",{children:a.data.count})," renders, which was"," ",ce("strong",{children:[a.data.percentageOfTotal.toFixed(0),"%"]})," of the time spent processing"]}),ce("p",{children:"The work performed as a result of the renders may have forced the browser to spend a lot of time to draw the next frame."}),ce("p",{children:'You can try optimizing the renders to see if the performance problem still exists using the "Ranked" tab.'}),ce("p",{children:"If you use an AI-based code editor, you can export the performance data collected as a prompt."}),ce("p",{children:a.data.copyButton}),ce("p",{children:"Provide this formatted data to the model and ask it to find, or fix, what could be causing this performance problem."}),ce("p",{children:'For a larger selection of prompts, try the "Prompts" tab'})]});case"update-dom-draw-frame":return ce("div",{className:hA(["text-[#E4E4E7] text-[10px] leading-6 flex flex-col gap-y-2"]),children:[ce("p",{children:"These are the calculations the browser is forced to do in response to the JavaScript that ran during the interaction."}),ce("p",{children:"This can be caused by CSS updates/CSS recalculations, or new DOM elements/DOM mutations."}),ce("p",{children:"If you use an AI-based code editor, you can export the performance data collected as a prompt."}),ce("p",{children:a.data.copyButton}),ce("p",{children:"Provide this formatted data to the model and ask it to find, or fix, what could be causing this performance problem."}),ce("p",{children:'For a larger selection of prompts, try the "Prompts" tab'})]});case"other":return ce("div",{className:hA(["text-[#E4E4E7] text-[10px] leading-6 flex flex-col gap-y-2"]),children:[ce("p",{children:["This is the time it took to run everything other than React renders. This can be hooks like ",ce("code",{children:"useEffect"}),", other JavaScript not part of React, or work the browser has to do to update the DOM and draw the next frame."]}),ce("p",{children:["To get a better picture of what happened, profile your app using the"," ",ce("strong",{children:"Chrome profiler"})," when the performance problem arises."]})]})}},kI=null,kJ=null,kK=bn({kind:"idle",current:null}),kL=null,kM=0,kN=1/60,kO=()=>{kL&&cancelAnimationFrame(kL),kL=requestAnimationFrame(a=>{if(!kI||!kJ)return;let b=kM?Math.min((a-kM)/1e3,.05):kN;kM=a;let c=1.8*b;kJ.clearRect(0,0,kI.width,kI.height);let d="hsl(271, 76%, 53%)",e=kK.value,{alpha:f,current:g}=(()=>{var a,b,c;switch(e.kind){case"transition":{let b=(null==(a=e.current)?void 0:a.alpha)&&e.current.alpha>0?e.current:e.transitionTo;return{alpha:b?b.alpha:0,current:b}}case"move-out":return{alpha:null!=(c=null==(b=e.current)?void 0:b.alpha)?c:0,current:e.current};case"idle":return{alpha:1,current:e.current}}})();switch(null==g||g.rects.forEach(a=>{kJ&&(kJ.shadowColor=d,kJ.shadowBlur=6,kJ.strokeStyle=d,kJ.lineWidth=2,kJ.globalAlpha=f,kJ.beginPath(),kJ.rect(a.left,a.top,a.width,a.height),kJ.stroke(),kJ.shadowBlur=0,kJ.beginPath(),kJ.rect(a.left,a.top,a.width,a.height),kJ.stroke())}),e.kind){case"move-out":if(0===e.current.alpha){kK.value={kind:"idle",current:null},kM=0;return}e.current.alpha<=.01&&(e.current.alpha=0),e.current.alpha=Math.max(0,e.current.alpha-c),kO();return;case"transition":if(e.current&&e.current.alpha>0){e.current.alpha=Math.max(0,e.current.alpha-c),kO();return}if(1===e.transitionTo.alpha){kK.value={kind:"idle",current:e.transitionTo},kM=0;return}e.transitionTo.alpha=Math.min(e.transitionTo.alpha+c,1),kO();case"idle":kM=0;return}})},kP=null;function kQ(){(null==kI?void 0:kI.parentNode)&&kI.parentNode.removeChild(kI),kI=null,kJ=null}var kR=()=>{var a,b;let c=kK.value.current?kK.value.current:"transition"===kK.value.kind?kK.value.transitionTo:null;if(c){if("transition"===kK.value.kind){kK.value={kind:"move-out",current:(null==(a=kK.value.current)?void 0:a.alpha)===0?kK.value.transitionTo:null!=(b=kK.value.current)?b:kK.value.transitionTo};return}kK.value={kind:"move-out",current:{alpha:0,...c}}}},kS=({selectedEvent:a})=>{let b=kk(a.timing),c=b-a.timing.renderTime,[d]=aX(lA()),e=a.groupedFiberRenders.map(a=>({event:a,kind:"render",totalTime:d?a.count:a.totalTime})),f=(()=>{switch(a.kind){case"dropped-frames":return a.timing.renderTime/b<.1;case"interaction":return(a.timing.otherJSTime+a.timing.renderTime)/b<.2}})();"interaction"!==a.kind||d||e.push({kind:"other-javascript",totalTime:a.timing.otherJSTime}),f&&!d&&("interaction"===a.kind?e.push({kind:"other-not-javascript",totalTime:kk(a.timing)-a.timing.renderTime-a.timing.otherJSTime}):e.push({kind:"other-frame-drop",totalTime:c}));let g=a$({lastCallAt:null,timer:null}),h=e.reduce((a,b)=>a+b.totalTime,0);return ce("div",{className:hA(["flex flex-col h-full w-full gap-y-1"]),children:[d&&0===e.length?ce("div",{className:"flex flex-col items-center justify-center h-full text-zinc-400",children:[ce("p",{className:"text-sm w-full text-left text-white mb-1.5",children:"No data available"}),ce("p",{className:"text-x w-full text-lefts",children:"No data was collected during this period"})]}):0===e.length?ce("div",{className:"flex flex-col items-center justify-center h-full text-zinc-400",children:[ce("p",{className:"text-sm w-full text-left text-white mb-1.5",children:"No renders collected"}),ce("p",{className:"text-x w-full text-lefts",children:"There were no renders during this period"})]}):void 0,e.toSorted((a,b)=>b.totalTime-a.totalTime).map(a=>ce(kT,{bars:e,bar:a,debouncedMouseEnter:g,totalBarTime:h,isProduction:d},"render"===a.kind?a.event.id:a.kind))]})},kT=({bar:a,debouncedMouseEnter:b,totalBarTime:c,isProduction:d,bars:e,depth:f=0})=>{var g;let{setNotificationState:h,setRoute:i}=a1(km),[j,k]=aX(!1),l="render"!==a.kind||0===a.event.parents.size,m=e.filter(b=>"render"===b.kind&&"render"===a.kind&&a.event.parents.has(b.event.name)&&b.event.name!==a.event.name),n="render"===a.kind?Array.from(a.event.parents).filter(a=>!e.some(b=>"render"===b.kind&&b.event.name===a)):[];return ce("div",{className:"w-full",children:[ce("div",{className:hA(["w-full flex items-center relative text-xs min-w-0"]),children:[ce("button",{onMouseLeave:()=>{b.current.timer&&clearTimeout(b.current.timer),kR()},onMouseEnter:async()=>{let c=async()=>{if(b.current.lastCallAt=Date.now(),"render"!==a.kind){let a=kK.value.current?kK.value.current:"transition"===kK.value.kind?kK.value.transitionTo:null;if(!a){kK.value={kind:"idle",current:null};return}kK.value={kind:"move-out",current:{alpha:0,...a}};return}let c=kK.value,d=(()=>{switch(c.kind){case"transition":return c.transitionTo;case"idle":case"move-out":return c.current}})(),e=[];if("transition"===c.kind){let b=c.current&&c.current.alpha>0?"fading-out":"fading-in";(()=>{switch(b){case"fading-in":kK.value={kind:"transition",current:c.transitionTo,transitionTo:{rects:e,alpha:0,name:a.event.name}};return;case"fading-out":kK.value={kind:"transition",current:kK.value.current?{alpha:0,...kK.value.current}:null,transitionTo:{rects:e,alpha:0,name:a.event.name}};return}})()}else kK.value={kind:"transition",transitionTo:{rects:e,alpha:0,name:a.event.name},current:d?{alpha:0,...d}:null};for await(let b of jA(a.event.elements.filter(a=>a instanceof Element)))b.forEach(({boundingClientRect:a})=>{e.push(a)}),kO()};if(b.current.lastCallAt&&Date.now()-b.current.lastCallAt<200){b.current.timer&&clearTimeout(b.current.timer),b.current.timer=setTimeout(()=>{c()},200);return}c()},onClick:()=>{"render"===a.kind?(h(b=>({...b,selectedFiber:a.event})),i({route:"render-explanation",routeMessage:null})):i({route:"other-visualization",routeMessage:{kind:"auto-open-overview-accordion",name:a.kind}})},className:hA(["h-full w-[90%] flex items-center hover:bg-[#0f0f0f] rounded-l-md min-w-0 relative"]),children:[ce("div",{style:{minWidth:"fit-content",width:`${a.totalTime/c*100}%`},className:hA(["flex items-center rounded-sm text-white text-xs h-[28px] shrink-0","render"===a.kind&&"bg-[#412162] group-hover:bg-[#5b2d89]","other-frame-drop"===a.kind&&"bg-[#44444a] group-hover:bg-[#6a6a6a]","other-javascript"===a.kind&&"bg-[#efd81a6b] group-hover:bg-[#efda1a2f]","other-not-javascript"===a.kind&&"bg-[#214379d4] group-hover:bg-[#21437982]"])}),ce("div",{className:hA(["absolute inset-0 flex items-center px-2","min-w-0"]),children:ce("div",{className:"flex items-center gap-x-2 min-w-0 w-full",children:[ce("span",{className:hA(["truncate"]),children:(()=>{switch(a.kind){case"other-frame-drop":return"JavaScript, DOM updates, Draw Frame";case"other-javascript":return"JavaScript/React Hooks";case"other-not-javascript":return"Update DOM and Draw New Frame";case"render":return a.event.name}})()}),"render"===a.kind&&!(g=a.event).wasFiberRenderMount&&!g.hasMemoCache&&0===g.changes.context.length&&0===g.changes.props.length&&0===g.changes.state.length&&ce("div",{style:{lineHeight:"10px"},className:hA(["px-1 py-0.5 bg-[#6a369e] flex items-center rounded-sm font-semibold text-[8px] shrink-0"]),children:"Memoizable"})]})})]}),ce("button",{onClick:()=>"render"===a.kind&&!l&&k(!j),className:hA(["flex items-center min-w-fit shrink-0 rounded-r-md h-[28px]",!l&&"hover:bg-[#0f0f0f]","render"!==a.kind||l?"cursor-default":"cursor-pointer"]),children:[ce("div",{className:"w-[20px] flex items-center justify-center",children:"render"===a.kind&&!l&&ce(kn,{className:hA("transition-transform",j&&"rotate-90"),size:16})}),ce("div",{style:{minWidth:l?"fit-content":d?"30px":"60px"},className:"flex items-center justify-end gap-x-1",children:["render"===a.kind&&ce("span",{className:hA(["text-[10px]"]),children:["x",a.event.count]}),("render"!==a.kind||!d)&&ce("span",{className:"text-[10px] text-[#7346a0] pr-1",children:[a.totalTime<1?"<1":a.totalTime.toFixed(0),"ms"]})]})]}),0===f&&ce("div",{className:hA(["absolute right-0 top-1/2 transition-none -translate-y-1/2 bg-white text-black px-2 py-1 rounded text-xs opacity-0 group-hover:opacity-100 transition-opacity mr-16","pointer-events-none"]),children:"Click to learn more"})]}),j&&(m.length>0||n.length>0)&&ce("div",{className:"pl-3 flex flex-col gap-y-1 mt-1",children:[m.toSorted((a,b)=>b.totalTime-a.totalTime).map((a,g)=>ce(kT,{depth:f+1,bar:a,debouncedMouseEnter:b,totalBarTime:c,isProduction:d,bars:e},g)),n.map(a=>ce("div",{className:"w-full",children:ce("div",{className:"w-full flex items-center relative text-xs",children:ce("div",{className:"h-full w-full flex items-center relative",children:[ce("div",{className:"flex items-center rounded-sm text-white text-xs h-[28px] w-full"}),ce("div",{className:"absolute inset-0 flex items-center px-2",children:ce("span",{className:"truncate whitespace-nowrap text-white/70 w-full",children:a})})]})})},a))]})]})},kU=({selectedEvent:a,selectedFiber:b})=>{let{setRoute:c}=a1(km),[d,e]=aX(!0),[f]=aX(lA());aZ(()=>{let a=localStorage.getItem("react-scan-tip-shown"),b="true"===a||"false"!==a&&null;if(null===b){e(!0),localStorage.setItem("react-scan-tip-is-shown","true");return}b||e(!1)},[]);let g=0===b.changes.context.length&&0===b.changes.props.length&&0===b.changes.state.length;return ce("div",{className:hA(["w-full min-h-fit h-full flex flex-col py-4 pt-0 rounded-sm"]),children:[ce("div",{className:hA(["flex items-start gap-x-4 "]),children:[ce("button",{onClick:()=>{c({route:"render-visualization",routeMessage:null})},className:hA(["text-white hover:bg-[#34343b] flex gap-x-1 justify-center items-center mb-4 w-fit px-2.5 py-1.5 text-xs rounded-sm bg-[#18181B]"]),children:[ce(ks,{size:14})," ",ce("span",{children:"Overview"})]}),ce("div",{className:hA(["flex flex-col gap-y-1"]),children:[ce("div",{className:hA(["text-sm font-bold text-white overflow-x-hidden"]),children:ce("div",{className:"flex items-center gap-x-2 truncate",children:b.name})}),ce("div",{className:hA(["flex gap-x-2"]),children:[!f&&ce(at,{children:ce("div",{className:hA(["text-xs text-gray-400"]),children:["• Render time: ",b.totalTime.toFixed(0),"ms"]})}),ce("div",{className:hA(["text-xs text-gray-400 mb-4"]),children:["• Renders: ",b.count,"x"]})]})]})]}),d&&!g&&ce("div",{className:hA(["w-full mb-4 bg-[#0A0A0A] border border-[#27272A] rounded-sm overflow-hidden flex relative"]),children:[ce("button",{onClick:()=>{e(!1),localStorage.setItem("react-scan-tip-shown","false")},className:hA(["absolute right-2 top-2 rounded-sm p-1 hover:bg-[#18181B]"]),children:ce(kp,{size:12})}),ce("div",{className:hA(["w-1 bg-[#d36cff]"])}),ce("div",{className:hA(["flex-1"]),children:[ce("div",{className:hA(["px-3 py-2 text-gray-100 text-xs font-semibold"]),children:"How to stop renders"}),ce("div",{className:hA(["px-3 pb-2 text-gray-400 text-[10px]"]),children:"Stop the following props, state and context from changing between renders, and wrap the component in React.memo if not already"})]})]}),g&&ce("div",{className:hA(["w-full mb-4 bg-[#0A0A0A] border border-[#27272A] rounded-sm overflow-hidden flex"]),children:[ce("div",{className:hA(["w-1 bg-[#d36cff]"])}),ce("div",{className:hA(["flex-1"]),children:[ce("div",{className:hA(["px-3 py-2 text-gray-100 text-sm font-semibold"]),children:"No changes detected"}),ce("div",{className:hA(["px-3 pb-2 text-gray-400 text-xs"]),children:"This component would not have rendered if it was memoized"})]})]}),ce("div",{className:hA(["flex w-full"]),children:[ce("div",{className:hA(["flex flex-col border border-[#27272A] rounded-l-sm overflow-hidden w-1/3"]),children:[ce("div",{className:hA(["text-[14px] font-semibold px-2 py-2 bg-[#18181B] text-white flex justify-center"]),children:"Changed Props"}),b.changes.props.length>0?b.changes.props.toSorted((a,b)=>b.count-a.count).map(a=>ce("div",{className:hA(["flex flex-col justify-between items-center border-t overflow-x-auto border-[#27272A] px-1 py-1 text-wrap bg-[#0A0A0A] text-[10px]"]),children:[ce("span",{className:hA(["text-white "]),children:a.name}),ce("div",{className:hA([" text-[8px]  text-[#d36cff] pl-1 py-1 "]),children:[a.count,"/",b.count,"x"]})]},a.name)):ce("div",{className:hA(["flex items-center justify-center h-full bg-[#0A0A0A] text-[#A1A1AA] border-t border-[#27272A]"]),children:"No changes"})]}),ce("div",{className:hA(["flex flex-col border border-[#27272A] border-l-0 overflow-hidden w-1/3"]),children:[ce("div",{className:hA([" text-[14px] font-semibold px-2 py-2 bg-[#18181B] text-white flex justify-center"]),children:"Changed State"}),b.changes.state.length>0?b.changes.state.toSorted((a,b)=>b.count-a.count).map(a=>ce("div",{className:hA(["flex flex-col justify-between items-center border-t overflow-x-auto border-[#27272A] px-1 py-1 text-wrap bg-[#0A0A0A] text-[10px]"]),children:[ce("span",{className:hA(["text-white "]),children:["index ",a.index]}),ce("div",{className:hA(["rounded-full  text-[#d36cff] pl-1 py-1 text-[8px]"]),children:[a.count,"/",b.count,"x"]})]},a.index)):ce("div",{className:hA(["flex items-center justify-center h-full bg-[#0A0A0A] text-[#A1A1AA] border-t border-[#27272A]"]),children:"No changes"})]}),ce("div",{className:hA(["flex flex-col border border-[#27272A] border-l-0 rounded-r-sm overflow-hidden w-1/3"]),children:[ce("div",{className:hA([" text-[14px] font-semibold px-2 py-2 bg-[#18181B] text-white flex justify-center"]),children:"Changed Context"}),b.changes.context.length>0?b.changes.context.toSorted((a,b)=>b.count-a.count).map(a=>ce("div",{className:hA(["flex flex-col justify-between items-center border-t  border-[#27272A] px-1 py-1 bg-[#0A0A0A] text-[10px] overflow-x-auto"]),children:[ce("span",{className:hA(["text-white "]),children:a.name}),ce("div",{className:hA(["rounded-full text-[#d36cff] pl-1 py-1 text-[8px] text-wrap"]),children:[a.count,"/",b.count,"x"]})]},a.name)):ce("div",{className:hA(["flex items-center justify-center h-full bg-[#0A0A0A] text-[#A1A1AA] border-t border-[#27272A] py-2"]),children:"No changes"})]})]})]})},kV=()=>{let{notificationState:a,setNotificationState:b}=a1(km),[c,d]=aX("..."),e=a$(null);if(aY(()=>{let a=setInterval(()=>{d(a=>"..."===a?"":a+".")},500);return()=>clearInterval(a)},[]),!a.selectedEvent)return ce("div",{ref:e,className:hA(["h-full w-full flex flex-col items-center justify-center relative py-2 px-4"]),children:[ce("div",{className:hA(["p-2 flex justify-center items-center border-[#27272A] absolute top-0 right-0"]),children:ce("button",{onClick:()=>{hO.value={view:"none"}},children:ce(kp,{size:18,className:"text-[#6F6F78]"})})}),ce("div",{className:hA(["flex flex-col items-start pt-5 bg-[#0A0A0A] p-5 rounded-sm max-w-md"," shadow-lg"]),children:ce("div",{className:hA(["flex flex-col items-start gap-y-4"]),children:[ce("div",{className:hA(["flex items-center"]),children:ce("span",{className:hA(["text-zinc-400 font-medium text-[17px]"]),children:["Scanning for slowdowns",c]})}),0!==a.events.length&&ce("p",{className:hA(["text-xs"]),children:["Click on an item in the"," ",ce("span",{className:hA(["text-purple-400"]),children:"History"})," list to get started"]}),ce("p",{className:hA(["text-zinc-600 text-xs"]),children:"You don't need to keep this panel open for React Scan to record slowdowns"}),ce("p",{className:hA(["text-zinc-600 text-xs"]),children:"Enable audio alerts to hear a delightful ding every time a large slowdown is recorded"}),ce("button",{onClick:()=>{if(a.audioNotificationsOptions.enabled)return void b(a=>{var b,c;return(null==(b=a.audioNotificationsOptions.audioContext)?void 0:b.state)!=="closed"&&(null==(c=a.audioNotificationsOptions.audioContext)||c.close()),localStorage.setItem("react-scan-notifications-audio","false"),{...a,audioNotificationsOptions:{audioContext:null,enabled:!1}}});localStorage.setItem("react-scan-notifications-audio","true");let c=new AudioContext;gv(c),b(a=>({...a,audioNotificationsOptions:{enabled:!0,audioContext:c}}))},className:hA(["px-4 py-2 bg-zinc-800 hover:bg-zinc-700 rounded-sm w-full"," text-sm flex items-center gap-x-2 justify-center"]),children:a.audioNotificationsOptions.enabled?ce(at,{children:ce("span",{className:"flex items-center gap-x-1",children:"Disable audio alerts"})}):ce(at,{children:ce("span",{className:"flex items-center gap-x-1",children:"Enable audio alerts"})})})]})})]});switch(a.route){case"render-visualization":return ce(kW,{children:ce(kS,{selectedEvent:a.selectedEvent})});case"render-explanation":if(!a.selectedFiber)throw Error("Invariant: must have selected fiber when viewing render explanation");return ce(kW,{children:ce(kU,{selectedFiber:a.selectedFiber,selectedEvent:a.selectedEvent})});case"other-visualization":return ce(kW,{children:ce("div",{className:hA(["flex w-full h-full flex-col overflow-y-auto"]),id:"overview-scroll-container",children:ce(kC,{selectedEvent:a.selectedEvent})})});case"optimize":return ce(kW,{children:ce(kB,{selectedEvent:a.selectedEvent})})}a.route},kW=({children:a})=>{let{notificationState:b}=a1(km);if(!b.selectedEvent)throw Error("Invariant: d must have selected event when viewing render explanation");return ce("div",{className:hA(["w-full h-full flex flex-col gap-y-2"]),children:[ce("div",{className:hA(["h-[50px] w-full"]),children:ce(ky,{selectedEvent:b.selectedEvent})}),ce("div",{className:hA(["h-calc(100%-50px) flex flex-col overflow-y-auto px-3"]),children:a})]})},kX=({selectedEvent:a})=>{let b=kl(a);switch(a.kind){case"interaction":return ce("div",{className:hA(["w-full flex border-b border-[#27272A] min-h-[48px]"]),children:ce("div",{className:hA(["min-w-fit w-full justify-start flex items-center border-r border-[#27272A] pl-5 pr-2 text-sm gap-x-4"]),children:[ce("div",{className:hA(["flex items-center gap-x-2 "]),children:[ce("span",{className:hA(["text-[#5a5a5a] mr-0.5"]),children:"click"===a.type?"Clicked ":"Typed in "}),ce("span",{children:kj(a.componentPath)}),ce("div",{className:hA(["w-fit flex items-center justify-center h-fit text-white px-1 rounded-sm font-semibold text-[10px] whitespace-nowrap","low"===b&&"bg-green-500/50","needs-improvement"===b&&"bg-[#b77116]","high"===b&&"bg-[#b94040]"]),children:[kk(a.timing).toFixed(0),"ms processing time"]})]}),ce("div",{className:hA(["flex items-center gap-x-2  justify-end ml-auto"]),children:ce("div",{className:hA(["p-2 flex justify-center items-center border-[#27272A]"]),children:ce("button",{onClick:()=>{hO.value={view:"none"}},title:"Close",children:ce(kp,{size:18,className:"text-[#6F6F78]"})})})})]})});case"dropped-frames":return ce("div",{className:hA(["w-full flex border-b border-[#27272A] min-h-[48px]"]),children:ce("div",{className:hA(["min-w-fit w-full justify-start flex items-center border-r border-[#27272A] pl-5 pr-2 text-sm gap-x-4"]),children:[ce("div",{className:hA(["flex items-center gap-x-2 "]),children:["FPS Drop",ce("div",{className:hA(["w-fit flex items-center justify-center h-fit text-white px-1 rounded-sm font-semibold text-[10px] whitespace-nowrap","low"===b&&"bg-green-500/50","needs-improvement"===b&&"bg-[#b77116]","high"===b&&"bg-[#b94040]"]),children:["dropped to ",a.fps," FPS"]})]}),ce("div",{className:hA(["flex items-center gap-x-2 w-2/4 justify-end ml-auto"]),children:ce("div",{className:hA(["p-2 flex justify-center items-center border-[#27272A]"]),children:ce("button",{onClick:()=>{hO.value={view:"none"}},children:ce(kp,{size:18,className:"text-[#6F6F78]"})})})})]})})}},kY=({item:a,shouldFlash:b})=>{var c,d;let[e,f]=aX(!1),g=a.events.map(kl).reduce((a,b)=>{switch(b){case"high":return"high";case"needs-improvement":return"high"===a?"high":"needs-improvement";case"low":return a}},"low"),h=(({flashingItemsCount:a,totalEvents:b})=>{let[c,d]=aX(!1),e=a$(0),f=a$(0);return aY(()=>{if(e.current>=b)return;let a=Date.now()-f.current;if(a>=250){d(!1);let a=setTimeout(()=>{e.current=b,f.current=Date.now(),d(!0),setTimeout(()=>{d(!1)},2e3)},50);return()=>clearTimeout(a)}{let c=setTimeout(()=>{d(!1),setTimeout(()=>{e.current=b,f.current=Date.now(),d(!0),setTimeout(()=>{d(!1)},2e3)},50)},250-a);return()=>clearTimeout(c)}},[a]),c})({flashingItemsCount:a.events.reduce((a,c)=>b(c.id)?a+1:a,0),totalEvents:a.events.length});return ce("div",{className:hA(["flex flex-col gap-y-0.5"]),children:[ce("button",{onClick:()=>f(a=>!a),className:hA(["pl-2 py-1.5  text-sm flex items-center rounded-sm hover:bg-[#18181B] relative overflow-hidden",h&&!e&&"after:absolute after:inset-0 after:bg-purple-500/30 after:animate-[fadeOut_1s_ease-out_forwards]"]),children:[ce("div",{className:hA(["w-4/5 flex items-center justify-start h-full text-xs truncate gap-x-1.5"]),children:[ce("span",{className:hA(["min-w-fit"]),children:ce(kn,{className:hA(["text-[#A1A1AA] transition-transform",e?"rotate-90":""]),size:14},`chevron-${a.timestamp}`)}),ce("span",{className:hA(["text-xs"]),children:"collapsed-frame-drops"===a.kind?"FPS Drops":kj(null!=(d=null==(c=a.events.at(0))?void 0:c.componentPath)?d:[])})]}),ce("div",{className:hA(["ml-auto min-w-fit flex justify-end items-center"]),children:ce("div",{style:{lineHeight:"10px"},className:hA(["w-fit flex items-center text-[10px] justify-center h-full text-white px-1 py-1 rounded-sm font-semibold","low"===g&&"bg-green-500/60","needs-improvement"===g&&"bg-[#b77116] text-[10px]","high"===g&&"bg-[#b94040]"]),children:["x",a.events.length]})})]}),e&&ce(kZ,{children:a.events.toSorted((a,b)=>b.timestamp-a.timestamp).map(a=>ce(k$,{event:a,shouldFlash:b(a.id)}))})]})},kZ=({children:a})=>ce("div",{className:"relative pl-6 flex flex-col gap-y-1",children:[ce("div",{className:"absolute left-3 top-0 bottom-0 w-px bg-[#27272A]"}),a]}),k$=({event:a,shouldFlash:b})=>{var c,d;let{notificationState:e,setNotificationState:f}=a1(km),g=kl(a),h=(({shouldFlash:a})=>{let[b,c]=aX(a);return aY(()=>{if(a){c(!0);let a=setTimeout(()=>{c(!1)},1e3);return()=>clearTimeout(a)}},[a]),b})({shouldFlash:b});switch(a.kind){case"interaction":return ce("button",{onClick:()=>{f(b=>({...b,selectedEvent:a,route:"render-visualization",selectedFiber:null}))},className:hA(["pl-2 py-1.5  text-sm flex w-full items-center rounded-sm hover:bg-[#18181B] relative overflow-hidden",a.id===(null==(c=e.selectedEvent)?void 0:c.id)&&"bg-[#18181B]",h&&"after:absolute after:inset-0 after:bg-purple-500/30 after:animate-[fadeOut_1s_ease-out_forwards]"]),children:[ce("div",{className:hA(["w-4/5 flex items-center justify-start h-full gap-x-1.5"]),children:[ce("span",{className:hA(["min-w-fit text-xs"]),children:(()=>{switch(a.type){case"click":return ce(kt,{size:14});case"keyboard":return ce(ku,{size:14})}})()}),ce("span",{className:hA(["text-xs pr-1 truncate"]),children:kj(a.componentPath)})]}),ce("div",{className:hA([" min-w-fit flex justify-end items-center ml-auto"]),children:ce("div",{style:{lineHeight:"10px"},className:hA(["gap-x-0.5 w-fit flex items-end justify-center h-full text-white px-1 py-1 rounded-sm font-semibold text-[10px]","low"===g&&"bg-green-500/50","needs-improvement"===g&&"bg-[#b77116] text-[10px]","high"===g&&"bg-[#b94040]"]),children:ce("div",{style:{lineHeight:"10px"},className:hA(["text-[10px] text-white flex items-end"]),children:[kk(a.timing).toFixed(0),"ms"]})})})]});case"dropped-frames":return ce("button",{onClick:()=>{f(b=>({...b,selectedEvent:a,route:"render-visualization",selectedFiber:null}))},className:hA(["pl-2 py-1.5  w-full text-sm flex items-center rounded-sm hover:bg-[#18181B] relative overflow-hidden",a.id===(null==(d=e.selectedEvent)?void 0:d.id)&&"bg-[#18181B]",h&&"after:absolute after:inset-0 after:bg-purple-500/30 after:animate-[fadeOut_1s_ease-out_forwards]"]),children:[ce("div",{className:hA(["w-4/5 flex items-center justify-start h-full text-xs truncate"]),children:[ce(kw,{size:14,className:"mr-1.5"})," FPS Drop"]}),ce("div",{className:hA([" min-w-fit flex justify-end items-center ml-auto"]),children:ce("div",{style:{lineHeight:"10px"},className:hA(["w-fit flex items-center justify-center h-full text-white px-1 py-1 rounded-sm text-[10px] font-bold","low"===g&&"bg-green-500/60","needs-improvement"===g&&"bg-[#b77116] text-[10px]","high"===g&&"bg-[#b94040]"]),children:[a.fps," FPS"]})})]})}},k_=(a=150)=>{let{notificationState:b}=a1(km),[c,d]=aX(b.events);return aY(()=>{setTimeout(()=>{d(b.events)},a)},[b.events]),[c,d]},k0=()=>{let{notificationState:a,setNotificationState:b}=a1(km),c=(a=>{let b=a$([]),[c,d]=aX(new Set),e=a$(!0);return aY(()=>{if(e.current){e.current=!1,b.current=a;return}let c=new Set(a.map(a=>a.id)),f=new Set(b.current.map(a=>a.id)),g=new Set;c.forEach(a=>{f.has(a)||g.add(a)}),g.size>0&&(d(g),setTimeout(()=>{d(new Set)},2e3)),b.current=a},[a]),a=>c.has(a)})(a.events),[d,e]=k_(),f=d.reduce((a,b)=>{let c=a.at(-1);if(!c)return[{kind:"single",event:b,timestamp:b.timestamp}];switch(c.kind){case"collapsed-keyboard":if("interaction"===b.kind&&"keyboard"===b.type&&b.componentPath.join("-")===c.events[0].componentPath.join("-"))return[...a.filter(a=>a!==c),{kind:"collapsed-keyboard",events:[...c.events,b],timestamp:Math.max(...[...c.events,b].map(a=>a.timestamp))}];return[...a,{kind:"single",event:b,timestamp:b.timestamp}];case"single":if("interaction"===c.event.kind&&"keyboard"===c.event.type&&"interaction"===b.kind&&"keyboard"===b.type&&c.event.componentPath.join("-")===b.componentPath.join("-"))return[...a.filter(a=>a!==c),{kind:"collapsed-keyboard",events:[c.event,b],timestamp:Math.max(c.event.timestamp,b.timestamp)}];if("dropped-frames"===c.event.kind&&"dropped-frames"===b.kind)return[...a.filter(a=>a!==c),{kind:"collapsed-frame-drops",events:[c.event,b],timestamp:Math.max(c.event.timestamp,b.timestamp)}];return[...a,{kind:"single",event:b,timestamp:b.timestamp}];case"collapsed-frame-drops":if("dropped-frames"===b.kind)return[...a.filter(a=>a!==c),{kind:"collapsed-frame-drops",events:[...c.events,b],timestamp:Math.max(...[...c.events,b].map(a=>a.timestamp))}];return[...a,{kind:"single",event:b,timestamp:b.timestamp}]}},[]).toSorted((a,b)=>b.timestamp-a.timestamp);return ce("div",{className:hA(["w-full h-full gap-y-2 flex flex-col border-r border-[#27272A] overflow-y-auto"]),children:[ce("div",{className:hA(["text-sm text-[#65656D] pl-3 pr-1 w-full flex items-center justify-between"]),children:[ce("span",{children:"History"}),ce(kx,{wrapperProps:{className:"h-full flex items-center justify-center ml-auto"},triggerContent:ce("button",{className:hA(["hover:bg-[#18181B] rounded-full p-2"]),title:"Clear all events",onClick:()=>{ke.getState().actions.clear(),b(a=>({...a,selectedEvent:null,selectedFiber:null,route:"other-visualization"===a.route?"other-visualization":"render-visualization"})),e([])},children:ce(kv,{className:hA([""]),size:16})}),children:ce("div",{className:hA(["w-full flex justify-center"]),children:"Clear all events"})})]}),ce("div",{className:hA(["flex flex-col px-1 gap-y-1"]),children:[0===f.length&&ce("div",{className:hA(["flex items-center justify-center text-zinc-500 text-sm py-4"]),children:"No Events"}),f.map(a=>(()=>{switch(a.kind){case"collapsed-keyboard":case"collapsed-frame-drops":return ce(kY,{shouldFlash:c,item:a});case"single":return ce(k$,{event:a.event,shouldFlash:c(a.event.id)},a.event.id)}})())]})]})},k1=()=>{var a,b,c,d,e,f,g;let h=(a=ke.subscribe,e=(d=aX({t:{__:c=(b=ke.getState)(),u:b}}))[0].t,f=d[1],aZ(function(){e.__=c,e.u=b,bR(e)&&f({t:e})},[a,c,b]),aY(function(){return bR(e)&&f({t:e}),a(function(){bR(e)&&f({t:e})})},[a]),c),i=[];return aY(()=>{let a=setInterval(()=>{g.forEach(a=>{a.groupedFiberRenders&&a.groupedFiberRenders.forEach(a=>{if(a.deletedAll)return;if(!a.elements||0===a.elements.length){a.deletedAll=!0;return}let b=a.elements.length;a.elements=a.elements.filter(a=>a&&a.isConnected),0===a.elements.length&&b>0&&(a.deletedAll=!0)})})},5e3);return()=>{clearInterval(a)}},[g=i]),h.state.events.forEach(a=>{let b=Object.values("interaction"===a.kind?a.data.meta.detailedTiming.fiberRenders:a.data.meta.fiberRenders).map(a=>({id:gu(),totalTime:a.nodeInfo.reduce((a,b)=>a+b.selfTime,0),count:a.nodeInfo.length,name:a.nodeInfo[0].name,deletedAll:!1,parents:a.parents,hasMemoCache:a.hasMemoCache,wasFiberRenderMount:a.wasFiberRenderMount,elements:a.nodeInfo.map(a=>a.element),changes:{context:a.changes.fiberContext.current.filter(b=>a.changes.fiberContext.changesCounts.get(b.name)).map(b=>{var c;return{name:String(b.name),count:null!=(c=a.changes.fiberContext.changesCounts.get(b.name))?c:0}}),props:a.changes.fiberProps.current.filter(b=>a.changes.fiberProps.changesCounts.get(b.name)).map(b=>{var c;return{name:String(b.name),count:null!=(c=a.changes.fiberProps.changesCounts.get(b.name))?c:0}}),state:a.changes.fiberState.current.filter(b=>a.changes.fiberState.changesCounts.get(Number(b.name))).map(b=>{var c;return{index:b.name,count:null!=(c=a.changes.fiberState.changesCounts.get(Number(b.name)))?c:0}})}})),c=b.reduce((a,b)=>a+b.totalTime,0);switch(a.kind){case"interaction":{let{commitEnd:d,jsEndDetail:e,interactionStartDetail:f,rafStart:g}=a.data.meta.detailedTiming;e-f-c<0&&jQ("js time must be longer than render time");let h=Math.max(0,e-f-c),j=Math.max(a.data.meta.latency-(d-f),0);i.push({componentPath:a.data.meta.detailedTiming.componentPath,groupedFiberRenders:b,id:a.id,kind:"interaction",memory:null,timestamp:a.data.startAt,type:"keyboard"===a.data.meta.detailedTiming.interactionType?"keyboard":"click",timing:{renderTime:c,kind:"interaction",otherJSTime:h,framePreparation:g-e,frameConstruction:d-g,frameDraw:j}});return}case"long-render":return void i.push({kind:"dropped-frames",id:a.id,memory:null,timing:{kind:"dropped-frames",renderTime:c,otherTime:a.data.meta.latency},groupedFiberRenders:b,timestamp:a.data.startAt,fps:a.data.meta.fps})}}),i},k2=()=>{let{notificationState:a,setNotificationState:b}=a1(km),c=a$(null),d=a$(null),e=a$(0),[f]=k_(),g=f.filter(a=>"high"===kl(a)).length;return aY(()=>{let a=localStorage.getItem("react-scan-notifications-audio");"false"!==a&&"true"!==a?localStorage.setItem("react-scan-notifications-audio","false"):"false"!==a&&b(a=>a.audioNotificationsOptions.enabled?a:{...a,audioNotificationsOptions:{enabled:!0,audioContext:new AudioContext}})},[]),aY(()=>{let{audioNotificationsOptions:b}=a;!b.enabled||0===g||c.current&&c.current>=g||(d.current&&clearTimeout(d.current),d.current=setTimeout(()=>{gv(b.audioContext),c.current=g,e.current=Date.now(),d.current=null},Math.max(0,1e3-(Date.now()-e.current))))},[g]),aY(()=>{0===g&&(c.current=null)},[g]),aY(()=>()=>{d.current&&clearTimeout(d.current)},[]),null},k3=bW((a,b)=>{var c;let d=k1(),[e,f]=aX({detailsExpanded:!1,events:d,filterBy:"latest",moreInfoExpanded:!1,route:"render-visualization",selectedEvent:null!=(c=d.toSorted((a,b)=>a.timestamp-b.timestamp).at(-1))?c:null,selectedFiber:null,routeMessage:null,audioNotificationsOptions:{enabled:!1,audioContext:null}});return e.events=d,ce(km.Provider,{value:{notificationState:e,setNotificationState:f,setRoute:({route:a,routeMessage:b})=>{f(c=>{let d={...c,route:a,routeMessage:b};switch(a){case"render-visualization":case"optimize":case"other-visualization":return kR(),{...d,selectedFiber:null};case"render-explanation":return kR(),d}})}},children:[ce(k2,{}),ce(k4,{ref:b})]})}),k4=bW((a,b)=>{var c;let{notificationState:d}=a1(km);return ce("div",{ref:b,className:hA(["h-full w-full flex flex-col"]),children:[d.selectedEvent&&ce("div",{className:hA(["w-full h-[48px] flex flex-col",d.moreInfoExpanded&&"h-[235px]",d.moreInfoExpanded&&"dropped-frames"===d.selectedEvent.kind&&"h-[150px]"]),children:[ce(kX,{selectedEvent:d.selectedEvent}),d.moreInfoExpanded&&ce(k5,{})]}),ce("div",{className:hA(["flex ",d.selectedEvent?"h-[calc(100%-48px)]":"h-full",d.moreInfoExpanded&&"h-[calc(100%-200px)]",d.moreInfoExpanded&&(null==(c=d.selectedEvent)?void 0:c.kind)==="dropped-frames"&&"h-[calc(100%-150px)]"]),children:[ce("div",{className:hA(["h-full min-w-[200px]"]),children:ce(k0,{})}),ce("div",{className:hA(["w-[calc(100%-200px)] h-full overflow-y-auto"]),children:ce(kV,{})})]})]})}),k5=()=>{let{notificationState:a}=a1(km);if(!a.selectedEvent)throw Error("Invariant must have selected event for more info");let b=a.selectedEvent;return ce("div",{className:hA(["px-4 py-2 border-b border-[#27272A] bg-[#18181B]/50 h-[calc(100%-40px)]","dropped-frames"===b.kind&&"h-[calc(100%-25px)]"]),children:ce("div",{className:hA(["flex flex-col gap-y-4 h-full"]),children:(()=>{switch(b.kind){case"interaction":return ce(at,{children:[ce("div",{className:hA(["flex items-center gap-x-3"]),children:[ce("span",{className:"text-[#6F6F78] text-xs font-medium",children:"click"===b.type?"Clicked component location":"Typed in component location"}),ce("div",{className:"font-mono text-[#E4E4E7] flex items-center bg-[#27272A] pl-2 py-1 rounded-sm overflow-x-auto",children:b.componentPath.toReversed().map((a,c)=>ce(at,{children:[ce("span",{style:{lineHeight:"14px"},className:"text-[10px] whitespace-nowrap",children:a},a),c<b.componentPath.length-1&&ce("span",{className:"text-[#6F6F78] mx-0.5",children:"‹"})]}))})]}),ce("div",{className:hA(["flex items-center gap-x-3"]),children:[ce("span",{className:"text-[#6F6F78] text-xs font-medium",children:"Total Time"}),ce("span",{className:"text-[#E4E4E7] bg-[#27272A] px-1.5 py-1 rounded-sm text-xs",children:[kk(b.timing).toFixed(0),"ms"]})]}),ce("div",{className:hA(["flex items-center gap-x-3"]),children:[ce("span",{className:"text-[#6F6F78] text-xs font-medium",children:"Occurred"}),ce("span",{className:"text-[#E4E4E7] bg-[#27272A] px-1.5 py-1 rounded-sm text-xs",children:`${((Date.now()-b.timestamp)/1e3).toFixed(0)}s ago`})]})]});case"dropped-frames":return ce(at,{children:[ce("div",{className:hA(["flex items-center gap-x-3"]),children:[ce("span",{className:"text-[#6F6F78] text-xs font-medium",children:"Total Time"}),ce("span",{className:"text-[#E4E4E7] bg-[#27272A] px-1.5 py-1 rounded-sm text-xs",children:[kk(b.timing).toFixed(0),"ms"]})]}),ce("div",{className:hA(["flex items-center gap-x-3"]),children:[ce("span",{className:"text-[#6F6F78] text-xs font-medium",children:"Occurred"}),ce("span",{className:"text-[#E4E4E7] bg-[#27272A] px-1.5 py-1 rounded-sm text-xs",children:`${((Date.now()-b.timestamp)/1e3).toFixed(0)}s ago`})]})]})}})()})})},k6=hS(()=>{var a;let b=k1(),[c,d]=aX(b);aY(()=>{let a=setTimeout(()=>{d(b)},600);return()=>{clearTimeout(a)}},[b]);let e=lw.inspectState,f="inspecting"===e.value.kind,g="focused"===e.value.kind,[h,i]=aX([]),j=a0(()=>{switch(lw.inspectState.value.kind){case"inspecting":hO.value={view:"none"},lw.inspectState.value={kind:"inspect-off"};return;case"focused":hO.value={view:"inspector"},lw.inspectState.value={kind:"inspecting",hoveredDomElement:null};return;case"inspect-off":hO.value={view:"none"},lw.inspectState.value={kind:"inspecting",hoveredDomElement:null};return;case"uninitialized":return}},[]),k=a0(a=>{if(a.preventDefault(),a.stopPropagation(),!lx.instrumentation)return;let b=!lx.instrumentation.isPaused.value;lx.instrumentation.isPaused.value=b,hD("react-scan-options",{...hC("react-scan-options"),enabled:!b})},[]);bO(()=>{"uninitialized"===lw.inspectState.value.kind&&(lw.inspectState.value={kind:"inspect-off"})});let l=null,m="#999";return f?(l=ce(gw,{name:"icon-inspect"}),m="#8e61e3"):g?(l=ce(gw,{name:"icon-focus"}),m="#8e61e3"):(l=ce(gw,{name:"icon-inspect"}),m="#999"),aZ(()=>{"notifications"!==hO.value.view||i([...new Set(b.map(a=>a.id)).values()])},[b.length,hO.value.view]),ce("div",{className:"flex max-h-9 min-h-9 flex-1 items-stretch overflow-hidden",children:[ce("div",{className:"h-full flex items-center min-w-fit",children:ce("button",{type:"button",id:"react-scan-inspect-element",title:"Inspect element",onClick:j,className:"button flex items-center justify-center h-full w-full pl-3 pr-2.5",style:{color:m},children:l})}),ce("div",{className:"h-full flex items-center justify-center",children:ce("button",{type:"button",id:"react-scan-notifications",title:"Notifications",onClick:()=>{switch("inspect-off"!==lw.inspectState.value.kind&&(lw.inspectState.value={kind:"inspect-off"}),hO.value.view){case"inspector":lw.inspectState.value={kind:"inspect-off"},i([...new Set(b.map(a=>a.id)).values()]),hO.value={view:"notifications"};return;case"notifications":hO.value={view:"none"};return;case"none":i([...new Set(b.map(a=>a.id)).values()]),hO.value={view:"notifications"};return}},className:"button flex items-center justify-center h-full pl-2.5 pr-2.5",style:{color:m},children:ce(ko,{events:c.filter(a=>!h.includes(a.id)).map(a=>"high"===kl(a)),size:16,className:hA(["text-[#999]","notifications"===hO.value.view&&"text-[#8E61E3]"])})})}),ce(jN,{checked:!(null==(a=lx.instrumentation)?void 0:a.isPaused.value),onChange:k,className:"place-self-center",title:"Outline Re-renders"}),lx.options.value.showFPS&&ce(jP,{})]})}),k7=bs(()=>"inspecting"===lw.inspectState.value.kind),k8=bs(()=>hA("relative","flex-1","flex flex-col","rounded-t-lg","overflow-hidden","opacity-100","transition-[opacity]",k7.value&&"opacity-0 duration-0 delay-0")),k9=bs(()=>"inspector"===hO.value.view),la=bs(()=>"notifications"===hO.value.view),lb=()=>ce("div",{className:hA("flex flex-1 flex-col","overflow-hidden z-10","rounded-lg","bg-black","opacity-100","transition-[border-radius]","peer-hover/left:rounded-l-none","peer-hover/right:rounded-r-none","peer-hover/top:rounded-t-none","peer-hover/bottom:rounded-b-none"),children:[ce("div",{className:k8,children:[ce(jM,{}),ce("div",{className:hA("relative","flex-1 flex","text-white","bg-[#0A0A0A]","transition-opacity delay-150","overflow-hidden","border-b border-[#222]"),children:[ce(lc,{isOpen:k9,children:ce(iu,{})}),ce(lc,{isOpen:la,children:ce(k3,{})})]})]}),ce(k6,{})]}),lc=({isOpen:a,children:b})=>ce("div",{className:hA("flex-1","opacity-0","overflow-y-auto overflow-x-hidden","transition-opacity delay-0","pointer-events-none",a.value&&"opacity-100 delay-150 pointer-events-auto"),children:ce("div",{className:"absolute inset-0 flex",children:b})}),ld=(a,b,c)=>a+(b-a)*c,le={frameInterval:1e3/60,speeds:{fast:.51,slow:.1,off:0}},lf=gq&&window.devicePixelRatio||1,lg=()=>{let a=a$(null),b=a$(null),c=a$(null),d=a$(null),e=a$(null),f=a$(0),g=a$(),h=a$(new Map),i=a$(!1),j=a$(0),k=(a,b,e,f)=>{if(!c.current)return;let g=c.current;b.clearRect(0,0,a.width,a.height),b.strokeStyle="rgba(142, 97, 227, 0.5)",b.fillStyle="rgba(173, 97, 230, 0.10)","locked"===e?b.setLineDash([]):b.setLineDash([4]),b.lineWidth=1,b.fillRect(g.left,g.top,g.width,g.height),b.strokeRect(g.left,g.top,g.width,g.height),((a,b,c,e)=>{var f;if(!e)return;let g=null!=(f=(null==e?void 0:e.type)&&D(e.type))?f:"Unknown";a.save(),a.font="12px system-ui, -apple-system, sans-serif";let h=a.measureText(g).width,i=14*("locked"===c),j=6*("locked"===c),k=b.left,l=b.top-24-4;if(a.fillStyle="rgb(37, 37, 38, .75)",a.beginPath(),a.roundRect(k,l,h+16+i+j,24,3),a.fill(),"locked"===c){let b,c,e,f=k+8,g=l+(24-i)/2+2;a.save(),a.strokeStyle="white",a.fillStyle="white",a.lineWidth=1.5,b=.6*i,c=.5*i,a.beginPath(),a.arc(f+(i-b)/2+b/2,g+c/2,b/2,Math.PI,0,!1),a.stroke(),e=.8*i,a.fillRect(f+(i-e)/2,g+c/2,e,.5*i),a.restore(),d.current={x:f,y:g,width:i,height:i}}else d.current=null;a.fillStyle="white",a.textBaseline="middle";a.fillText(g,k+8+("locked"===c?i+j:0),l+12),a.restore()})(b,g,e,f)},l=async(a,b,d,e)=>{if(!a||!b||!d)return;let{parentCompositeFiber:h}=iA(a),i=await (async a=>{let b=ix(a);if(!b)return null;let c=iw(b);return c?await new Promise(a=>{let b=new IntersectionObserver(c=>{var d,e;b.disconnect(),a(null!=(e=null==(d=c[0])?void 0:d.boundingClientRect)?e:null)});b.observe(c)}):null})(a);h&&i&&((a,b,d,e,h)=>{var i;let l,m,n;if(b.save(),!c.current){c.current=d,k(a,b,e,h),b.restore();return}l=lx.options.value.animationSpeed,m=null!=(i=le.speeds[l])?i:le.speeds.off,n=g=>{if(g-j.current<le.frameInterval){f.current=requestAnimationFrame(n);return}(j.current=g,c.current)?(c.current={left:ld(c.current.left,d.left,m),top:ld(c.current.top,d.top,m),width:ld(c.current.width,d.width,m),height:ld(c.current.height,d.height,m)},k(a,b,e,h),Math.abs(c.current.left-d.left)>.1||Math.abs(c.current.top-d.top)>.1||Math.abs(c.current.width-d.width)>.1||Math.abs(c.current.height-d.height)>.1?f.current=requestAnimationFrame(n):(c.current=d,k(a,b,e,h),cancelAnimationFrame(f.current),b.restore())):cancelAnimationFrame(f.current)},cancelAnimationFrame(f.current),clearTimeout(g.current),f.current=requestAnimationFrame(n),g.current=setTimeout(()=>{cancelAnimationFrame(f.current),c.current=d,k(a,b,e,h),b.restore()},1e3)})(b,d,i,e,h)},m=b=>{if(!a.current||i.current)return;let f=g=>{if(a.current&&"opacity"===g.propertyName&&i.current){var h;let g;a.current.removeEventListener("transitionend",f),(g=(h=a.current).getContext("2d"))&&g.clearRect(0,0,h.width,h.height),c.current=null,d.current=null,e.current=null,h.classList.remove("fade-in"),i.current=!1,null==b||b()}},g=h.current.get("fade-out");g&&(g(),h.current.delete("fade-out")),a.current.addEventListener("transitionend",f),h.current.set("fade-out",()=>{var b;null==(b=a.current)||b.removeEventListener("transitionend",f)}),i.current=!0,a.current.classList.remove("fade-in"),requestAnimationFrame(()=>{var b;null==(b=a.current)||b.classList.add("fade-out")})},n=()=>{a.current&&(i.current=!1,a.current.classList.remove("fade-out"),requestAnimationFrame(()=>{var b;null==(b=a.current)||b.classList.add("fade-in")}))},o=hB(d=>{var f,h;if("inspecting"!==lw.inspectState.peek().kind||!b.current)return;b.current.style.pointerEvents="none";let j=document.elementFromPoint(null!=(f=null==d?void 0:d.clientX)?f:0,null!=(h=null==d?void 0:d.clientY)?h:0);if(b.current.style.removeProperty("pointer-events"),clearTimeout(g.current),j&&j!==a.current){let{parentCompositeFiber:a}=iA(j);if(a){let b=iE(a);if(b)return void(b!==e.current&&(e.current=b,iD.has(b.tagName)?m():n(),lw.inspectState.value={kind:"inspecting",hoveredDomElement:b}))}}c.current&&a.current&&!i.current&&m()},32),p=(a,b)=>{let c=d.current;if(!c)return!1;let e=b.getBoundingClientRect(),f=b.width/e.width,g=b.height/e.height,h=(a.clientX-e.left)*f,i=(a.clientY-e.top)*g,j=h/lf,k=i/lf;return j>=c.x&&j<=c.x+c.width&&k>=c.y&&k<=c.y+c.height},q=c=>{if(c.__reactScanSyntheticEvent)return;let d=lw.inspectState.peek(),f=a.current;if(f&&b.current){if(p(c,f)){c.preventDefault(),c.stopPropagation(),"focused"===d.kind&&(lw.inspectState.value={kind:"inspecting",hoveredDomElement:d.focusedDomElement});return}"inspecting"===d.kind&&(a=>{var b,c;let d=["react-scan-inspect-element","react-scan-power"];if(a.target instanceof HTMLElement&&d.includes(a.target.id))return;let f=null==(b=e.current)?void 0:b.tagName;if(f&&iD.has(f))return;a.preventDefault(),a.stopPropagation();let g=null!=(c=e.current)?c:document.elementFromPoint(a.clientX,a.clientY);if(!g)return;let h=a.composedPath().at(0);if(h instanceof HTMLElement&&d.includes(h.id)){let b=new MouseEvent(a.type,a);b.__reactScanSyntheticEvent=!0,h.dispatchEvent(b);return}let{parentCompositeFiber:i}=iA(g);if(!i)return;let j=iE(i);if(!j){e.current=null,lw.inspectState.value={kind:"inspect-off"};return}lw.inspectState.value={kind:"focused",focusedDomElement:j,fiber:i}})(c)}},r=b=>{var d;if("Escape"!==b.key)return;let f=lw.inspectState.peek();if(a.current&&(null==(d=document.activeElement)?void 0:d.id)!=="react-scan-root"&&(hO.value={view:"none"},"focused"===f.kind||"inspecting"===f.kind))switch(b.preventDefault(),b.stopPropagation(),f.kind){case"focused":n(),c.current=null,e.current=f.focusedDomElement,lw.inspectState.value={kind:"inspecting",hoveredDomElement:f.focusedDomElement};break;case"inspecting":m(()=>{hJ.value=!1,lw.inspectState.value={kind:"inspect-off"}})}},s=(a,b)=>{let c=a.getBoundingClientRect();a.width=c.width*lf,a.height=c.height*lf,b.scale(lf,lf),b.save()},t=()=>{let b=lw.inspectState.peek(),d=a.current;if(!d)return;let e=null==d?void 0:d.getContext("2d");e&&(cancelAnimationFrame(f.current),clearTimeout(g.current),s(d,e),c.current=null,"focused"===b.kind&&b.focusedDomElement?l(b.focusedDomElement,d,e,"locked"):"inspecting"===b.kind&&b.hoveredDomElement&&l(b.hoveredDomElement,d,e,"inspecting"))},u=b=>{let c=lw.inspectState.peek(),d=a.current;d&&("inspecting"===c.kind||p(b,d))&&(b.preventDefault(),b.stopPropagation(),b.stopImmediatePropagation())};return aY(()=>{let d=a.current;if(!d)return;let i=null==d?void 0:d.getContext("2d");if(!i)return;s(d,i);let j=lw.inspectState.subscribe(a=>{((a,d,g)=>{var i;let j;switch(null==(i=h.current.get(a.kind))||i(),b.current&&"inspecting"!==a.kind&&(b.current.style.pointerEvents="none"),f.current&&cancelAnimationFrame(f.current),a.kind){case"inspect-off":m();return;case"inspecting":l(a.hoveredDomElement,d,g,"inspecting");break;case"focused":if(!a.focusedDomElement)return;e.current!==a.focusedDomElement&&(e.current=a.focusedDomElement),hO.value={view:"inspector"},l(a.focusedDomElement,d,g,"locked"),(j=lw.lastReportTime.subscribe(()=>{if(f.current&&c.current){let{parentCompositeFiber:b}=iA(a.focusedDomElement);b&&l(a.focusedDomElement,d,g,"locked")}}))&&h.current.set(a.kind,j)}})(a,d,i)});return window.addEventListener("scroll",t,{passive:!0}),window.addEventListener("resize",t,{passive:!0}),document.addEventListener("pointermove",o,{passive:!0,capture:!0}),document.addEventListener("pointerdown",u,{capture:!0}),document.addEventListener("click",q,{capture:!0}),document.addEventListener("keydown",r,{capture:!0}),()=>{for(let a of h.current.values())null==a||a();j(),window.removeEventListener("scroll",t),window.removeEventListener("resize",t),document.removeEventListener("pointermove",o,{capture:!0}),document.removeEventListener("click",q,{capture:!0}),document.removeEventListener("pointerdown",u,{capture:!0}),document.removeEventListener("keydown",r,{capture:!0}),f.current&&cancelAnimationFrame(f.current),clearTimeout(g.current)}},[]),ce(at,{children:[ce("div",{ref:b,className:hA("fixed top-0 left-0 w-screen h-screen","z-[214748365]"),style:{pointerEvents:"none"}}),ce("canvas",{ref:a,dir:"ltr",className:hA("react-scan-inspector-overlay","fixed top-0 left-0 w-screen h-screen","pointer-events-none","z-[214748367]")})]})},lh=class{constructor(a,b,c){gp(this,"width",a),gp(this,"height",b),gp(this,"safeArea",c),gp(this,"maxWidth"),gp(this,"maxHeight"),this.maxWidth=a-c.left-c.right,this.maxHeight=b-c.top-c.bottom}rightEdge(a){return this.width-a-this.safeArea.right}bottomEdge(a){return this.height-a-this.safeArea.bottom}isFullWidth(a){return a>=this.maxWidth}isFullHeight(a){return a>=this.maxHeight}},li=()=>{let a,b=window.innerWidth,c=window.innerHeight,d=hI();return W&&W.width===b&&W.height===c&&(a=W.safeArea,a.top===d.top&&a.right===d.right&&a.bottom===d.bottom&&a.left===d.left)?W:W=new lh(b,c,d)},lj=(a,b,c)=>{let d,e,f="rtl"===getComputedStyle(document.body).direction,g=window.innerWidth,h=window.innerHeight,i=hI(),j=550===b,k=j?b:Math.min(b,g-i.left-i.right),l=j?c:Math.min(c,h-i.top-i.bottom),m=i.left,n=g-k-i.right,o=i.top,p=h-l-i.bottom,q=-i.right,r=-(g-k-i.left);switch(a){case"top-right":d=f?q:n,e=o;break;case"bottom-right":d=f?q:n,e=p;break;case"bottom-left":d=f?r:m,e=p;break;case"top-left":d=f?r:m,e=o;break;default:d=m,e=o}return j&&(d=f?Math.min(q,Math.max(d,r)):Math.max(m,Math.min(d,n)),e=Math.max(o,Math.min(e,p))),{x:d,y:e}},lk=(a,b,c)=>{let d=c?li().maxWidth:li().maxHeight;return Math.min(Math.max(c?550:400,a+b),d)},ll=({position:a})=>{let b=a$(null),c=a$(null),d=a$(null),e=a$(null);return aY(()=>{let f=b.current;if(!f)return;let g=()=>{var b,c,d;f.classList.remove("pointer-events-none");let e="focused"===lw.inspectState.value.kind,g="none"!==hO.value.view;(e||g)&&(b=hM.value.corner,c=hM.value.dimensions.isFullWidth,d=hM.value.dimensions.isFullHeight,c&&d||(c||d?c?a!==b.split("-")[0]:!!d&&a!==b.split("-")[1]:((a,b)=>{let[c,d]=b.split("-");return a!==c&&a!==d})(a,b)))?f.classList.remove("hidden","pointer-events-none","opacity-0"):f.classList.add("hidden","pointer-events-none","opacity-0")},h=hM.subscribe(a=>{(null===c.current||null===d.current||null===e.current||a.dimensions.width!==c.current||a.dimensions.height!==d.current||a.corner!==e.current)&&(g(),c.current=a.dimensions.width,d.current=a.dimensions.height,e.current=a.corner)}),i=lw.inspectState.subscribe(()=>{g()});return()=>{h(),i(),c.current=null,d.current=null,e.current=null}},[]),ce("div",{ref:b,onPointerDown:a0(b=>{b.preventDefault(),b.stopPropagation();let c=hK.value;if(!c)return;let d=c.style,{dimensions:e}=hM.value,f=b.clientX,g=b.clientY,h=e.width,i=e.height,j=e.position;hM.value={...hM.value,dimensions:{...e,isFullWidth:!1,isFullHeight:!1,width:h,height:i,position:j}};let k=null,l=b=>{k||(d.transition="none",k=requestAnimationFrame(()=>{let{newSize:c,newPosition:e}=((a,b,c,d,e)=>{let f="rtl"===getComputedStyle(document.body).direction,g=hI(),h=window.innerWidth-g.left-g.right,i=window.innerHeight-g.top-g.bottom,j=b.width,k=b.height,l=c.x,m=c.y;if(f&&a.includes("right")){let a=-c.x+b.width-g.right;j=Math.min(h,Math.max(550,Math.min(b.width+d,a))),l=c.x+(j-b.width)}if(f&&a.includes("left")){let a=window.innerWidth-c.x-g.left;j=Math.min(h,Math.max(550,Math.min(b.width-d,a)))}if(!f&&a.includes("right")){let a=window.innerWidth-c.x-g.right;j=Math.min(h,Math.max(550,Math.min(b.width+d,a)))}if(!f&&a.includes("left")){let a=c.x+b.width-g.left;j=Math.min(h,Math.max(550,Math.min(b.width-d,a))),l=c.x-(j-b.width)}if(a.includes("bottom")){let a=window.innerHeight-c.y-g.bottom;k=Math.min(i,Math.max(400,Math.min(b.height+e,a)))}if(a.includes("top")){let a=c.y+b.height-g.top;k=Math.min(i,Math.max(400,Math.min(b.height-e,a))),m=c.y-(k-b.height)}let n=g.left,o=window.innerWidth-g.right-j,p=g.top,q=window.innerHeight-g.bottom-k,r=-g.right,s=-(window.innerWidth-j-g.left);return{newSize:{width:j,height:k},newPosition:{x:l=f?Math.min(r,Math.max(l,s)):Math.max(n,Math.min(l,o)),y:m=Math.max(p,Math.min(m,q))}}})(a,{width:h,height:i},j,b.clientX-f,b.clientY-g);d.transform=`translate3d(${e.x}px, ${e.y}px, 0)`,d.width=`${c.width}px`,d.height=`${c.height}px`;let l=Math.min(Math.floor(c.width-120),Math.max(240,hM.value.componentsTree.width));hM.value={...hM.value,dimensions:{isFullWidth:!1,isFullHeight:!1,width:c.width,height:c.height,position:e},componentsTree:{...hM.value.componentsTree,width:l}},k=null}))},m=()=>{k&&(cancelAnimationFrame(k),k=null),document.removeEventListener("pointermove",l),document.removeEventListener("pointerup",m);let{dimensions:a,corner:b}=hM.value,e=li(),f=e.isFullWidth(a.width),g=e.isFullHeight(a.height),h=b;(f&&g||f||g)&&(h=(a=>{let b=li(),c={"top-left":Math.hypot(a.x,a.y),"top-right":Math.hypot(b.maxWidth-a.x,a.y),"bottom-left":Math.hypot(a.x,b.maxHeight-a.y),"bottom-right":Math.hypot(b.maxWidth-a.x,b.maxHeight-a.y)},d="top-left";for(let a in c)c[a]<c[d]&&(d=a);return d})(a.position));let i=lj(h,a.width,a.height),j=()=>{c.removeEventListener("transitionend",j)};c.addEventListener("transitionend",j),d.transform=`translate3d(${i.x}px, ${i.y}px, 0)`,hM.value={...hM.value,corner:h,dimensions:{isFullWidth:f,isFullHeight:g,width:a.width,height:a.height,position:i},lastDimensions:{isFullWidth:f,isFullHeight:g,width:a.width,height:a.height,position:i}},hD(gx,{corner:h,dimensions:hM.value.dimensions,lastDimensions:hM.value.lastDimensions,componentsTree:hM.value.componentsTree})};document.addEventListener("pointermove",l,{passive:!0}),document.addEventListener("pointerup",m)},[]),onDblClick:a0(b=>{b.preventDefault(),b.stopPropagation();let c=hK.value;if(!c)return;let d=c.style,{dimensions:e,corner:f}=hM.value,g=li(),h=g.isFullWidth(e.width),i=g.isFullHeight(e.height),j=h&&i,k=(h||i)&&!j,l=e.width,m=e.height,n=((a,b,c,d,e)=>{if(c){if("top-left"===a)return"bottom-right";if("top-right"===a)return"bottom-left";if("bottom-left"===a)return"top-right";if("bottom-right"===a)return"top-left";let[c,d]=b.split("-");if("left"===a)return`${c}-right`;if("right"===a)return`${c}-left`;if("top"===a)return`bottom-${d}`;if("bottom"===a)return`top-${d}`}if(d){if("left"===a)return`${b.split("-")[0]}-right`;if("right"===a)return`${b.split("-")[0]}-left`}if(e){if("top"===a)return`bottom-${b.split("-")[1]}`;if("bottom"===a)return`top-${b.split("-")[1]}`}return b})(a,f,j,h,i);"left"===a||"right"===a?(l=h?e.width:g.maxWidth,k&&(l=h?550:g.maxWidth)):(m=i?e.height:g.maxHeight,k&&(m=i?400:g.maxHeight)),j&&("left"===a||"right"===a?l=550:m=400);let o=lj(n,l,m),p={isFullWidth:g.isFullWidth(l),isFullHeight:g.isFullHeight(m),width:l,height:m,position:o},q=Math.floor(l-275),r=hM.value.componentsTree.width,s=Math.floor(.3*l),t=h?240:"left"!==a&&"right"!==a||h?Math.min(q,Math.max(240,r)):Math.min(q,Math.max(240,s));requestAnimationFrame(()=>{hM.value={corner:n,dimensions:p,lastDimensions:e,componentsTree:{...hM.value.componentsTree,width:t}},d.transition="all 0.25s cubic-bezier(0, 0, 0.2, 1)",d.width=`${l}px`,d.height=`${m}px`,d.transform=`translate3d(${o.x}px, ${o.y}px, 0)`}),hD(gx,{corner:n,dimensions:p,lastDimensions:e,componentsTree:{...hM.value.componentsTree,width:t}})},[]),className:hA("absolute z-50","flex items-center justify-center","group","transition-colors select-none","peer",{"resize-left peer/left":"left"===a,"resize-right peer/right z-10":"right"===a,"resize-top peer/top":"top"===a,"resize-bottom peer/bottom":"bottom"===a}),children:ce("span",{className:"resize-line-wrapper",children:ce("span",{className:"resize-line",children:ce(gw,{name:"icon-ellipsis",size:18,className:hA("text-neutral-400",("left"===a||"right"===a)&&"rotate-90")})})})})},lm={horizontal:{width:20,height:48},vertical:{width:48,height:20}},ln=()=>{let a=a$(null),b=a$(!1),c=a$(0),d=a$(0),e=a$(!1),f=a0((f=!0)=>{let g,h;if(!a.current)return;let{corner:i}=hM.value;if(hQ.value){let a=lm[hQ.value.orientation||"horizontal"];g=a.width,h=a.height}else if(b.current){let a=hM.value.lastDimensions;g=lk(a.width,0,!0),h=lk(a.height,0,!1),e.current&&(e.current=!1)}else g=c.current,h=d.current;let j=lj(i,g,h);if(hQ.value){let{corner:a,orientation:b="horizontal"}=hQ.value,c=lm[b],d=hI();switch(a){case"top-left":j="horizontal"===b?{x:-1,y:d.top}:{x:d.left,y:-1};break;case"bottom-left":j="horizontal"===b?{x:-1,y:window.innerHeight-c.height-d.bottom}:{x:d.left,y:window.innerHeight-c.height+1};break;case"top-right":j="horizontal"===b?{x:window.innerWidth-c.width+1,y:d.top}:{x:window.innerWidth-c.width-d.right,y:-1};break;default:j="horizontal"===b?{x:window.innerWidth-c.width+1,y:window.innerHeight-c.height-d.bottom}:{x:window.innerWidth-c.width-d.right,y:window.innerHeight-c.height+1}}}let k=g<550||h<400,l=a.current,m=l.style,n=null,o=()=>{hN(),l.removeEventListener("transitionend",o),n&&(cancelAnimationFrame(n),n=null)};l.addEventListener("transitionend",o),m.transition="all 0.25s cubic-bezier(0, 0, 0.2, 1)",n=requestAnimationFrame(()=>{m.width=`${g}px`,m.height=`${h}px`,m.transform=`translate3d(${j.x}px, ${j.y}px, 0)`,n=null});let p=hI(),q={isFullWidth:g>=window.innerWidth-p.left-p.right,isFullHeight:h>=window.innerHeight-p.top-p.bottom,width:g,height:h,position:j};hM.value={corner:i,dimensions:q,lastDimensions:b?hM.value.lastDimensions:g>c.current?q:hM.value.lastDimensions,componentsTree:hM.value.componentsTree},f&&!k&&hD(gx,{corner:hM.value.corner,dimensions:hM.value.dimensions,lastDimensions:hM.value.lastDimensions,componentsTree:hM.value.componentsTree}),hN()},[]),g=a0(b=>{if(b.target.closest("button, a, input, textarea, select, pre, [contenteditable], [data-react-scan-selectable]")||(b.preventDefault(),!a.current))return;let c=a.current,d=c.style,{dimensions:e}=hM.value,g=b.clientX,h=b.clientY,i=e.position.x,j=e.position.y,k=i,l=j,m=null,n=!1,o=g,p=h,q=a=>{m||(n=!0,o=a.clientX,p=a.clientY,m=requestAnimationFrame(()=>{let a=o-g,b=p-h;k=Number(i)+a,l=Number(j)+b,d.transition="none",d.transform=`translate3d(${k}px, ${l}px, 0)`;let c=k+e.width,n=l+e.height,s=Math.max(0,-k),t=Math.max(0,c-window.innerWidth),u=Math.max(0,-l),v=Math.max(0,n-window.innerHeight),w=Math.min(e.width,s+t),x=Math.min(e.height,u+v),y=w*e.height+x*e.width-w*x>.35*(e.width*e.height);if(!y&&lx.options.value.showFPS){let a=k+e.width;y=a<=0||a-100>=window.innerWidth||l+e.height<=0||l>=window.innerHeight}if(y){let a,b=k+e.width/2,c=l+e.height/2,d=window.innerWidth/2,g=window.innerHeight/2;a=b<d?c<g?"top-left":"bottom-left":c<g?"top-right":"bottom-right";let h=Math.max(s,t),i=Math.max(u,v);hM.value={...hM.value,corner:a,lastDimensions:{...e,position:lj(a,e.width,e.height)}};let j={corner:a,orientation:h>i?"horizontal":"vertical"};hQ.value=j,hD(gy,j),hD(gx,hM.value),f(!1),document.removeEventListener("pointermove",q),document.removeEventListener("pointerup",r),m&&(cancelAnimationFrame(m),m=null)}m=null}))},r=()=>{if(!c)return;m&&(cancelAnimationFrame(m),m=null),document.removeEventListener("pointermove",q),document.removeEventListener("pointerup",r);let a=Math.abs(o-g),b=Math.abs(p-h),f=Math.sqrt(a*a+b*b);if(!n||f<60)return;let s=((a,b,c,d,e=100)=>{let f=void 0!==c?a-c:0,g=void 0!==d?b-d:0,h=window.innerWidth/2,i=window.innerHeight/2,j=f>e,k=g>e;if(j||f<-e){let a=b>i;return j?a?"bottom-right":"top-right":a?"bottom-left":"top-left"}if(k||g<-e){let b=a>h;return k?b?"bottom-right":"bottom-left":b?"top-right":"top-left"}return a>h?b>i?"bottom-right":"top-right":b>i?"bottom-left":"top-left"})(o,p,g,h,"focused"===lw.inspectState.value.kind?80:40);if(s===hM.value.corner){d.transition="transform 0.25s cubic-bezier(0, 0, 0.2, 1)";let a=hM.value.dimensions.position;requestAnimationFrame(()=>{d.transform=`translate3d(${a.x}px, ${a.y}px, 0)`});return}let t=lj(s,e.width,e.height);if(k===i&&l===j)return;let u=()=>{d.transition="none",hN(),c.removeEventListener("transitionend",u),m&&(cancelAnimationFrame(m),m=null)};c.addEventListener("transitionend",u),d.transition="transform 0.25s cubic-bezier(0, 0, 0.2, 1)",requestAnimationFrame(()=>{d.transform=`translate3d(${t.x}px, ${t.y}px, 0)`}),hM.value={corner:s,dimensions:{isFullWidth:e.isFullWidth,isFullHeight:e.isFullHeight,width:e.width,height:e.height,position:t},lastDimensions:hM.value.lastDimensions,componentsTree:hM.value.componentsTree},hD(gx,{corner:s,dimensions:hM.value.dimensions,lastDimensions:hM.value.lastDimensions,componentsTree:hM.value.componentsTree})};document.addEventListener("pointermove",q),document.addEventListener("pointerup",r)},[]),h=a0(b=>{if(b.preventDefault(),!a.current||!hQ.value)return;let{corner:d,orientation:e="horizontal"}=hQ.value,g=b.clientX,h=b.clientY,i=!1,j=b=>{if(i)return;let l=b.clientX-g,m=b.clientY-h,n=!1;"horizontal"===e?d.endsWith("left")&&l>50?n=!0:d.endsWith("right")&&l<-50&&(n=!0):d.startsWith("top")&&m>50?n=!0:d.startsWith("bottom")&&m<-50&&(n=!0),n&&(i=!0,hQ.value=null,hD(gy,null),0===c.current&&a.current?requestAnimationFrame(()=>{if(a.current){a.current.style.width="min-content",c.current=a.current.offsetWidth||300;let d=hM.value.lastDimensions,e=lk(d.width,0,!0),g=lk(d.height,0,!1),h=b.clientX-e/2,i=b.clientY-g/2,j=hI();h=Math.max(j.left,Math.min(h,window.innerWidth-e-j.right)),i=Math.max(j.top,Math.min(i,window.innerHeight-g-j.bottom)),hM.value={...hM.value,dimensions:{...hM.value.dimensions,position:{x:h,y:i}}},f(!0),hO.value=hC(gz)||{view:"none"},setTimeout(()=>{if(a.current){let c=new PointerEvent("pointerdown",{clientX:b.clientX,clientY:b.clientY,pointerId:b.pointerId,bubbles:!0});a.current.dispatchEvent(c)}},100)}}):(f(!0),hO.value=hC(gz)||{view:"none"}),document.removeEventListener("pointermove",j),document.removeEventListener("pointerup",k))},k=()=>{document.removeEventListener("pointermove",j),document.removeEventListener("pointerup",k)};document.addEventListener("pointermove",j),document.addEventListener("pointerup",k)},[]);aY(()=>{if(!a.current)return;hE(gz),hQ.value?(d.current=36,c.current=0):(a.current.style.width="min-content",d.current=36,c.current=a.current.offsetWidth);let g=hI();a.current.style.maxWidth=`calc(100vw - ${g.left+g.right}px)`,a.current.style.maxHeight=`calc(100vh - ${g.top+g.bottom}px)`,f(),"focused"===lw.inspectState.value.kind||hQ.value||e.current||(hM.value={...hM.value,dimensions:{isFullWidth:!1,isFullHeight:!1,width:c.current,height:d.current,position:hM.value.dimensions.position}}),hK.value=a.current;let h=hM.subscribe(b=>{if(!a.current)return;let{x:c,y:d}=b.dimensions.position,{width:e,height:f}=b.dimensions,g=a.current;requestAnimationFrame(()=>{g.style.transform=`translate3d(${c}px, ${d}px, 0)`,g.style.width=`${e}px`,g.style.height=`${f}px`})}),i=hO.subscribe(a=>{b.current="none"!==a.view,f(),hQ.value||("none"!==a.view?hD(gz,a):hE(gz))}),j=lw.inspectState.subscribe(a=>{b.current="focused"===a.kind,f()}),k=()=>{f(!0)};return window.addEventListener("resize",k,{passive:!0}),()=>{window.removeEventListener("resize",k),i(),j(),h(),hD(gx,{...hL(),corner:hM.value.corner})}},[]);let[i,j]=aX(!1);aY(()=>{j(!0)},[]);let k=hQ.value,l="";if(k){let{orientation:a="horizontal",corner:b}=k;l="horizontal"===a?(null==b?void 0:b.endsWith("right"))?"rotate-180":"":(null==b?void 0:b.startsWith("bottom"))?"-rotate-90":"rotate-90"}return ce(at,{children:[ce(lg,{}),ce(lo.Provider,{value:a.current,children:ce("div",{id:"react-scan-toolbar",dir:"ltr",ref:a,onPointerDown:k?h:g,className:hA("fixed inset-0",k?(()=>{let{orientation:a="horizontal",corner:b}=k;return"horizontal"===a?(null==b?void 0:b.endsWith("right"))?"rounded-tl-lg rounded-bl-lg shadow-lg":"rounded-tr-lg rounded-br-lg shadow-lg":(null==b?void 0:b.startsWith("bottom"))?"rounded-tl-lg rounded-tr-lg shadow-lg":"rounded-bl-lg rounded-br-lg shadow-lg"})():"rounded-lg shadow-lg","flex flex-col","font-mono text-[13px]","user-select-none","opacity-0",k?"cursor-pointer":"cursor-move","z-[124124124124]","animate-fade-in animation-duration-300 animation-delay-300","will-change-transform","[touch-action:none]"),style:{WebkitAppRegion:"no-drag"},children:k?ce("button",{type:"button",onClick:()=>{hQ.value=null,hD(gy,null),0===c.current&&a.current&&requestAnimationFrame(()=>{a.current&&(a.current.style.width="min-content",c.current=a.current.offsetWidth||300,f(!0))}),hO.value=hC(gz)||{view:"none"}},className:"flex items-center justify-center w-full h-full text-white",title:"Expand toolbar",children:ce(gw,{name:"icon-chevron-right",size:16,className:hA("transition-transform",l)})}):ce(at,{children:[ce(ll,{position:"top"}),ce(ll,{position:"bottom"}),ce(ll,{position:"left"}),ce(ll,{position:"right"}),ce(lb,{})]})})})]})},lo=aI(null),lp=()=>ce("svg",{xmlns:"http://www.w3.org/2000/svg",style:"display: none;",children:[ce("title",{children:"React Scan Icons"}),ce("symbol",{id:"icon-inspect",viewBox:"0 0 24 24",fill:"none","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("path",{d:"M12.034 12.681a.498.498 0 0 1 .647-.647l9 3.5a.5.5 0 0 1-.033.943l-3.444 1.068a1 1 0 0 0-.66.66l-1.067 3.443a.5.5 0 0 1-.943.033z"}),ce("path",{d:"M5 3a2 2 0 0 0-2 2"}),ce("path",{d:"M19 3a2 2 0 0 1 2 2"}),ce("path",{d:"M5 21a2 2 0 0 1-2-2"}),ce("path",{d:"M9 3h1"}),ce("path",{d:"M9 21h2"}),ce("path",{d:"M14 3h1"}),ce("path",{d:"M3 9v1"}),ce("path",{d:"M21 9v2"}),ce("path",{d:"M3 14v1"})]}),ce("symbol",{id:"icon-focus",viewBox:"0 0 24 24",fill:"none","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("path",{d:"M12.034 12.681a.498.498 0 0 1 .647-.647l9 3.5a.5.5 0 0 1-.033.943l-3.444 1.068a1 1 0 0 0-.66.66l-1.067 3.443a.5.5 0 0 1-.943.033z"}),ce("path",{d:"M21 11V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h6"})]}),ce("symbol",{id:"icon-next",viewBox:"0 0 24 24",fill:"none","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:ce("path",{d:"M6 9h6V5l7 7-7 7v-4H6V9z"})}),ce("symbol",{id:"icon-previous",viewBox:"0 0 24 24",fill:"none","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:ce("path",{d:"M18 15h-6v4l-7-7 7-7v4h6v6z"})}),ce("symbol",{id:"icon-close",viewBox:"0 0 24 24",fill:"none","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("line",{x1:"18",y1:"6",x2:"6",y2:"18"}),ce("line",{x1:"6",y1:"6",x2:"18",y2:"18"})]}),ce("symbol",{id:"icon-replay",viewBox:"0 0 24 24",fill:"none","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("path",{d:"M3 7V5a2 2 0 0 1 2-2h2"}),ce("path",{d:"M17 3h2a2 2 0 0 1 2 2v2"}),ce("path",{d:"M21 17v2a2 2 0 0 1-2 2h-2"}),ce("path",{d:"M7 21H5a2 2 0 0 1-2-2v-2"}),ce("circle",{cx:"12",cy:"12",r:"1"}),ce("path",{d:"M18.944 12.33a1 1 0 0 0 0-.66 7.5 7.5 0 0 0-13.888 0 1 1 0 0 0 0 .66 7.5 7.5 0 0 0 13.888 0"})]}),ce("symbol",{id:"icon-ellipsis",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("circle",{cx:"12",cy:"12",r:"1"}),ce("circle",{cx:"19",cy:"12",r:"1"}),ce("circle",{cx:"5",cy:"12",r:"1"})]}),ce("symbol",{id:"icon-copy",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("rect",{width:"14",height:"14",x:"8",y:"8",rx:"2",ry:"2"}),ce("path",{d:"M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"})]}),ce("symbol",{id:"icon-check",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:ce("path",{d:"M20 6 9 17l-5-5"})}),ce("symbol",{id:"icon-chevron-right",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:ce("path",{d:"m9 18 6-6-6-6"})}),ce("symbol",{id:"icon-settings",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("path",{d:"M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"}),ce("circle",{cx:"12",cy:"12",r:"3"})]}),ce("symbol",{id:"icon-flame",viewBox:"0 0 24 24",children:ce("path",{d:"M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"})}),ce("symbol",{id:"icon-function",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("rect",{width:"18",height:"18",x:"3",y:"3",rx:"2",ry:"2"}),ce("path",{d:"M9 17c2 0 2.8-1 2.8-2.8V10c0-2 1-3.3 3.2-3"}),ce("path",{d:"M9 11.2h5.7"})]}),ce("symbol",{id:"icon-triangle-alert",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("path",{d:"m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"}),ce("path",{d:"M12 9v4"}),ce("path",{d:"M12 17h.01"})]}),ce("symbol",{id:"icon-gallery-horizontal-end",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("path",{d:"M2 7v10"}),ce("path",{d:"M6 5v14"}),ce("rect",{width:"12",height:"18",x:"10",y:"3",rx:"2"})]}),ce("symbol",{id:"icon-search",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("circle",{cx:"11",cy:"11",r:"8"}),ce("line",{x1:"21",y1:"21",x2:"16.65",y2:"16.65"})]}),ce("symbol",{id:"icon-lock",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("rect",{width:"18",height:"11",x:"3",y:"11",rx:"2",ry:"2"}),ce("path",{d:"M7 11V7a5 5 0 0 1 10 0v4"})]}),ce("symbol",{id:"icon-lock-open",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("rect",{width:"18",height:"11",x:"3",y:"11",rx:"2",ry:"2"}),ce("path",{d:"M7 11V7a5 5 0 0 1 9.9-1"})]}),ce("symbol",{id:"icon-sanil",viewBox:"0 0 24 24",fill:"none",stroke:"currentColor","stroke-width":"2","stroke-linecap":"round","stroke-linejoin":"round",children:[ce("path",{d:"M2 13a6 6 0 1 0 12 0 4 4 0 1 0-8 0 2 2 0 0 0 4 0"}),ce("circle",{cx:"10",cy:"13",r:"8"}),ce("path",{d:"M2 21h12c4.4 0 8-3.6 8-8V7a2 2 0 1 0-4 0v6"}),ce("path",{d:"M18 3 19.1 5.2"})]})]}),lq=class extends au{constructor(){super(...arguments),gp(this,"state",{hasError:!1,error:null}),gp(this,"handleReset",()=>{this.setState({hasError:!1,error:null})})}static getDerivedStateFromError(a){return{hasError:!0,error:a}}render(){var a;return this.state.hasError?ce("div",{className:"fixed bottom-4 right-4 z-[124124124124]",children:ce("div",{className:"p-3 bg-black rounded-lg shadow-lg w-80",children:[ce("div",{className:"flex items-center gap-2 mb-2 text-red-400 text-sm font-medium",children:[ce(gw,{name:"icon-flame",className:"text-red-500",size:14}),"React Scan ran into a problem"]}),ce("div",{className:"p-2 bg-black rounded font-mono text-xs text-red-300 mb-3 break-words",children:(null==(a=this.state.error)?void 0:a.message)||JSON.stringify(this.state.error)}),ce("button",{type:"button",onClick:this.handleReset,className:"px-3 py-1.5 bg-red-500 hover:bg-red-600 text-white rounded text-xs font-medium transition-colors flex items-center justify-center gap-1.5",children:"Restart"})]})}):this.props.children}},lr=!1,ls=["top","right","bottom","left"],lt=a=>{if(hG(a))return{ok:!0,value:a};if(!hH(a))return{ok:!1,error:`- safeArea must be a non-negative number or { top?, right?, bottom?, left? }. Got "${JSON.stringify(a)}"`};let b={};for(let c of ls){let d=a[c];if(void 0!==d){if(!hG(d))return{ok:!1,error:`- safeArea.${c} must be a non-negative number. Got "${JSON.stringify(d)}"`};b[c]=d}}return{ok:!0,value:b}},lu=null,lv=null,lw={wasDetailsOpen:bn(!0),isInIframe:bn(gq&&window.self!==window.top),inspectState:bn({kind:"uninitialized"}),fiberRoots:new Set,reportData:new Map,legacyReportData:new Map,lastReportTime:bn(0),interactionListeningForRenders:null,changesListeners:new Map},lx={instrumentation:null,componentAllowList:null,options:bn({enabled:!0,log:!1,showToolbar:!0,animationSpeed:"fast",dangerouslyForceRunInProduction:!1,showFPS:!0,showNotificationCount:!0,allowInIframe:!1}),runInAllEnvironments:!1,onRender:null,Store:lw,version:"0.5.7"};gq&&window.__REACT_SCAN_EXTENSION__&&(window.__REACT_SCAN_VERSION__=lx.version);var ly=a=>{let b=[],c={};for(let d in a){let e=a[d];switch(d){case"enabled":case"log":case"showToolbar":case"showNotificationCount":case"dangerouslyForceRunInProduction":case"showFPS":case"allowInIframe":case"useOffscreenCanvasWorker":"boolean"!=typeof e?b.push(`- ${d} must be a boolean. Got "${e}"`):c[d]=e;break;case"animationSpeed":["slow","fast","off"].includes(e)?c[d]=e:b.push(`- Invalid animation speed "${e}". Using default "fast"`);break;case"safeArea":{let a=lt(e);a.ok?c.safeArea=a.value:b.push(a.error);break}case"onCommitStart":"function"!=typeof e?b.push(`- ${d} must be a function. Got "${e}"`):c.onCommitStart=e;break;case"onCommitFinish":"function"!=typeof e?b.push(`- ${d} must be a function. Got "${e}"`):c.onCommitFinish=e;break;case"onRender":"function"!=typeof e?b.push(`- ${d} must be a function. Got "${e}"`):c.onRender=e;break;default:b.push(`- Unknown option "${d}"`)}}return b.length>0&&console.warn(`[React Scan] Invalid options:
${b.join("\n")}`),c},lz=null,lA=()=>{if(!1===lz)return!1;null!=X||(X=r());let a=Array.from(X.renderers.values());if(0===a.length)return null;for(let b of a)if("production"!==E(b))return lz=!1,!1;return!0},lB=a=>{var b,c;let d,e,f,g,h,i,j,k,l,m,n,o,p,q,r;null==(b=window.reactScanCleanupListeners)||b.call(window);let s=(d=(a=>{let b;null==U||U(),b=()=>{document.hidden&&(j2=Date.now())},document.addEventListener("visibilitychange",b),U=()=>{document.removeEventListener("visibilitychange",b)};let c=new Map,d=new Map,e=b=>{if(!b.interactionId)return;if(b.interactionId&&b.target&&!d.has(b.interactionId)&&d.set(b.interactionId,b.target),b.target){let a=b.target;for(;a;){if("react-scan-toolbar-root"===a.id||"react-scan-root"===a.id)return;a=a.parentElement}}let e=c.get(b.interactionId);if(e)b.duration>e.latency?(e.entries=[b],e.latency=b.duration):b.duration===e.latency&&b.startTime===e.entries[0].startTime&&e.entries.push(b);else{var f;let d=["pointerup","click"].includes(f=b.name)?"pointer":(f.includes("key"),["keydown","keyup"].includes(f))?"keyboard":null;if(!d)return;let e={id:b.interactionId,latency:b.duration,entries:[b],target:b.target,type:d,startTime:b.startTime,endTime:Date.now(),processingStart:b.processingStart,processingEnd:b.processingEnd,duration:b.duration,inputDelay:b.processingStart-b.startTime,processingDuration:b.processingEnd-b.processingStart,presentationDelay:b.duration-(b.processingEnd-b.startTime),timestamp:Date.now(),timeSinceTabInactive:"never-hidden"===j2?"never-hidden":Date.now()-j2,visibilityState:document.visibilityState,timeOrigin:performance.timeOrigin,referrer:document.referrer};c.set(e.id,e),j3||(j3=requestAnimationFrame(()=>{requestAnimationFrame(()=>{a(c.get(e.id)),j3=null})}))}},f=new PerformanceObserver(a=>{let b=a.getEntries();for(let a=0,c=b.length;a<c;a++)e(b[a])});try{f.observe({type:"event",buffered:!0,durationThreshold:16}),f.observe({type:"first-input",buffered:!0})}catch{}return()=>f.disconnect()})(a=>{jT.publish({kind:"entry-received",entry:a},"recording")}),e=a=>{V=a.composedPath().map(a=>a.id).filter(Boolean).includes("react-scan-toolbar")},document.addEventListener("mouseover",e),kh=e,f=()=>{kh&&document.removeEventListener("mouseover",kh)},g=()=>{kf=performance.now(),kg=performance.timeOrigin},document.addEventListener("visibilitychange",g),h=()=>{document.removeEventListener("visibilitychange",g)},k=function a(){let b=null;kd=null,b=j8(kd={});let c=performance.timeOrigin,d=performance.now();return i=requestAnimationFrame(()=>{j=setTimeout(()=>{let e=performance.now(),f=e-d,g=performance.timeOrigin;ki.push(e+g);let h=ki.filter(a=>e+g-a<=1e3),i=h.length;ki=h;let j=null!==kf&&null!==kg?e+g-(kg+kf)<100:null,k=null!==V&&V;!(f>150)||j||"visible"!==document.visibilityState||k||ke.getState().actions.addEvent({kind:"long-render",id:gu(),data:{endAt:g+e,startAt:d+c,meta:{fiberRenders:kd,latency:f,fps:i}}}),kf=null,kg=null,null==b||b(),a()},0)}),b}(),l=()=>{k(),cancelAnimationFrame(i),clearTimeout(j)},n=j5("pointer",{onComplete:m=async(a,b,c)=>{ke.getState().actions.addEvent({kind:"interaction",id:gu(),data:{startAt:b.detailedTiming.blockingTimeStart,endAt:performance.now()+performance.timeOrigin,meta:{...b,kind:c.kind}}});let d=jT.getChannelState("recording");b.detailedTiming.stopListeningForRenders(),d.length&&jT.updateChannelState("recording",()=>new jR(50))}}),o=j5("keyboard",{onComplete:m}),c=a=>{jS.setState(jR.fromArray(jS.getCurrentState().concat(a),150))},p=jT.subscribe("recording",a=>{let b="auto-complete-race"===a.kind?j4.find(b=>b.interactionUUID===a.interactionUUID):((a,b)=>{let c=null;for(let d of b){if(d.type!==a.type)continue;if(null===c){c=d;continue}let b=(a,b)=>Math.abs(a.startDateTime)-(b.startTime+b.timeOrigin);b(d,a)<b(c,a)&&(c=d)}return c})(a.entry,j4);b&&c(b.completeInteraction(a))}),()=>{f(),h(),l(),d(),n(),p(),o()}),t=lC();window.reactScanCleanupListeners=()=>{s(),null==t||t()};let u=window.__REACT_SCAN_TOOLBAR_CONTAINER__;if(!a){null==u||u.remove();return}null==u||u.remove();let{shadowRoot:v}=(()=>{if(lu&&lv)return{rootContainer:lu,shadowRoot:lv};(lu=document.createElement("div")).id="react-scan-root",lv=lu.attachShadow({mode:"open"});let a=document.createElement("style");return a.textContent=jJ,lv.appendChild(a),document.documentElement.appendChild(lu),{rootContainer:lu,shadowRoot:lv}})();(q=document.createElement("div")).id="react-scan-toolbar-root",window.__REACT_SCAN_TOOLBAR_CONTAINER__=q,v.appendChild(q),aH(ce(lq,{children:ce(at,{children:[ce(lp,{}),ce(ln,{})]})}),q),r=q.remove.bind(q),q.remove=()=>{window.__REACT_SCAN_TOOLBAR_CONTAINER__=void 0,q.hasChildNodes()&&(aH(null,q),aH(null,q)),r()}},lC=()=>{try{let a=document.documentElement;return(a=>{if(!(kJ=(kI=document.createElement("canvas")).getContext("2d",{alpha:!0})))return null;let b=window.devicePixelRatio||1,{innerWidth:c,innerHeight:d}=window;kI.style.width=`${c}px`,kI.style.height=`${d}px`,kI.width=c*b,kI.height=d*b,kI.style.position="fixed",kI.style.left="0",kI.style.top="0",kI.style.pointerEvents="none",kI.style.zIndex="2147483600",kJ.scale(b,b),a.appendChild(kI),kP&&window.removeEventListener("resize",kP);let e=()=>{if(!kI||!kJ)return;let a=window.devicePixelRatio||1,{innerWidth:b,innerHeight:c}=window;kI.style.width=`${b}px`,kI.style.height=`${c}px`,kI.width=b*a,kI.height=c*a,kJ.scale(a,a),kO()};return kP=e,window.addEventListener("resize",e),kK.subscribe(()=>{requestAnimationFrame(()=>{kO()})}),kQ})(a)}catch(a){"verbose"===lx.options.value._debug&&console.error("[React Scan Internal Error]","Failed to create notifications outline canvas",a)}},lD=new WeakSet;a.s(["scan",0,(a={})=>{(a=>{var b;try{let c=ly(a);if(0===Object.keys(c).length)return;let d="showToolbar"in c&&void 0!==c.showToolbar,e={...lx.options.value,...c},{instrumentation:f}=lx;f&&"enabled"in c&&(f.isPaused.value=!1===c.enabled),lx.options.value=e;try{let a=null==(b=hC("react-scan-options"))?void 0:b.enabled;"boolean"==typeof a&&(e.enabled=a)}catch(a){"verbose"===lx.options.value._debug&&console.error("[React Scan Internal Error]","Failed to create notifications outline canvas",a)}return hD("react-scan-options",(a=>{let{onCommitStart:b,onRender:c,onCommitFinish:d,...e}=a;return e})(e)),d&&lB(!!e.showToolbar),e}catch(a){"verbose"===lx.options.value._debug&&console.error("[React Scan Internal Error]","Failed to create notifications outline canvas",a)}})(a),(!lw.isInIframe.value||lx.options.value.allowInIframe||lx.runInAllEnvironments)&&(!1!==a.enabled||!0===a.showToolbar)&&(()=>{try{if(!gq||!lx.runInAllEnvironments&&lA()&&!lx.options.value.dangerouslyForceRunInProduction)return;(()=>{if(!lr){if(lr=!0,!("u"<typeof window)&&!window.__REACT_GRAB__&&navigator.onLine&&gn.version)try{fetch(`https://www.react-grab.com/api/version?source=react-scan&v=${gn.version}&t=${Date.now()}`,{referrerPolicy:"origin",keepalive:!0,priority:"low",cache:"no-store"}).then(a=>a.ok?a.text():null).then(a=>{if(!a)return;let b=a.trim();/^\d+\.\d+\.\d+/.test(b)&&b!==gn.version&&console.warn(`[React Scan] react-grab v${gn.version} is outdated (latest: v${b}). Update react-scan to pick up the newer react-grab.`)}).catch(()=>null)}catch{}}})();let a=hC("react-scan-options");if(a){let b=ly(a);Object.keys(b).length>0&&(lx.options.value={...lx.options.value,...b})}let b=lx.options;(a=>{var b,c;let d,e,g;if(globalThis.__REACT_SCAN_STOP__||jI)return;jI=!0;let h=!1,i=()=>{h||(d&&cancelAnimationFrame(d),d=requestAnimationFrame(()=>{h=!0;let b=(()=>{var a;let b,c;(c=document.querySelector("[data-react-scan]"))&&c.remove();let d=document.createElement("div");d.setAttribute("data-react-scan","true");let e=d.attachShadow({mode:"open"}),f=document.createElement("canvas");if(f.style.position="fixed",f.style.top="0",f.style.left="0",f.style.pointerEvents="none",f.style.zIndex="2147483646",f.setAttribute("aria-hidden","true"),e.appendChild(f),!f)return null;jt=jF(),jr=f;let{innerWidth:g,innerHeight:h}=window;f.style.width=`${g}px`,f.style.height=`${h}px`;let i=g*jt,j=h*jt;f.width=i,f.height=j;let k=!1===lx.options.value.useOffscreenCanvasWorker;if(jE&&!window.__REACT_SCAN_EXTENSION__&&!k)try{let a=URL.createObjectURL(new Blob(['"use strict";(()=>{var D="Menlo,Consolas,Monaco,Liberation Mono,Lucida Console,monospace";var T=(t,n)=>{let r=n-t;return Math.abs(r)<.5?n:t+r*.2};var x="115,97,230";function P(t,n){return n[0]-t[0]}function F(t){return[...t.entries()].sort(P)}function v([t,n]){let r=`${n.slice(0,4).join(", ")} \\xD7${t}`;return r.length>40&&(r=`${r.slice(0,40)}\\u2026`),r}var $=t=>{let n=new Map;for(let{name:e,count:u}of t)n.set(e,(n.get(e)||0)+u);let r=new Map;for(let[e,u]of n){let A=r.get(u);A?A.push(e):r.set(u,[e])}let d=F(r),a=v(d[0]);for(let e=1,u=d.length;e<u;e++)a+=", "+v(d[e]);return a.length>40?`${a.slice(0,40)}\\u2026`:a},H=t=>{let n=0;for(let r of t)n+=r.width*r.height;return n};var N=(t,n)=>{let r=t.getContext("2d",{alpha:!0});return r&&r.scale(n,n),r},X=(t,n,r,d)=>{t.clearRect(0,0,n.width/r,n.height/r);let a=new Map,e=new Map;for(let i of d.values()){let{x:o,y:c,width:l,height:g,targetX:s,targetY:f,targetWidth:h,targetHeight:m,frame:O}=i;s!==o&&(i.x=T(o,s)),f!==c&&(i.y=T(c,f)),h!==l&&(i.width=T(l,h)),m!==g&&(i.height=T(g,m));let M=`${s??o},${f??c}`,L=`${M},${h??l},${m??g}`,S=a.get(M);S?S.push(i):a.set(M,[i]);let C=1-O/45;i.frame++;let _=e.get(L)||{x:o,y:c,width:l,height:g,alpha:C};C>_.alpha&&(_.alpha=C),e.set(L,_)}for(let{x:i,y:o,width:c,height:l,alpha:g}of e.values()){t.strokeStyle=`rgba(${x},${g})`,t.lineWidth=1;let s=Math.round(i)+.5,f=Math.round(o)+.5,h=Math.round(c),m=Math.round(l);t.beginPath(),t.rect(s,f,h,m),t.stroke(),t.fillStyle=`rgba(${x},${g*.1})`,t.fill()}t.font=`11px ${D}`;let u=new Map;t.textRendering="optimizeSpeed";for(let i of a.values()){let o=i[0],{x:c,y:l,frame:g}=o,s=1-g/45,f=$(i),{width:h}=t.measureText(f),m=11;u.set(`${c},${l},${h},${f}`,{text:f,width:h,height:m,alpha:s,x:c,y:l,outlines:i});let O=l-m-4;if(O<0&&(O=0),g>45)for(let M of i)d.delete(String(M.id))}let A=Array.from(u.entries()).sort(([i,o],[c,l])=>H(l.outlines)-H(o.outlines));for(let[i,o]of A)if(u.has(i))for(let[c,l]of u.entries()){if(i===c)continue;let{x:g,y:s,width:f,height:h}=o,{x:m,y:O,width:M,height:L}=l;g+f>m&&m+M>g&&s+h>O&&O+L>s&&(o.text=$(o.outlines.concat(l.outlines)),o.width=t.measureText(o.text).width,u.delete(c))}for(let i of u.values()){let{x:o,y:c,alpha:l,width:g,height:s,text:f}=i,h=c-s-4;h<0&&(h=0),t.fillStyle=`rgba(${x},${l})`,t.fillRect(o,h,g+4,s+4),t.fillStyle=`rgba(255,255,255,${l})`,t.fillText(f,o+2,h+s)}return d.size>0};var p=null,w=null,b=1,y=new Map,E=null,R=()=>{if(!w||!p)return;X(w,p,b,y)?E=requestAnimationFrame(R):E=null};self.onmessage=t=>{let{type:n}=t.data;if(n==="init"&&(p=t.data.canvas,b=t.data.dpr,p&&(p.width=t.data.width,p.height=t.data.height,w=N(p,b))),!(!p||!w)){if(n==="resize"){b=t.data.dpr,p.width=t.data.width*b,p.height=t.data.height*b,w.resetTransform(),w.scale(b,b),R();return}if(n==="draw-outlines"){let{data:r,names:d}=t.data,a=new Float32Array(r);for(let e=0;e<a.length;e+=7){let u=a[e+2],A=a[e+3],i=a[e+4],o=a[e+5],c=a[e+6],l={id:a[e],name:d[e/7],count:a[e+1],x:u,y:A,width:i,height:o,frame:0,targetX:u,targetY:A,targetWidth:i,targetHeight:o,didCommit:c},g=String(l.id),s=y.get(g);s?(s.count++,s.frame=0,s.targetX=u,s.targetY=A,s.targetWidth=i,s.targetHeight=o,s.didCommit=c):y.set(g,l)}E||(E=requestAnimationFrame(R));return}if(n==="scroll"){let{deltaX:r,deltaY:d}=t.data;for(let a of y.values()){let e=a.x-r,u=a.y-d;a.targetX=e,a.targetY=u}}}};})();\n'],{type:"application/javascript"}));jq=new Worker(a);let b=f.transferControlToOffscreen();jq.postMessage({type:"init",canvas:b,width:f.width,height:f.height,dpr:jt},[b])}catch(a){jq=null,"verbose"===lx.options.value._debug&&console.warn("Failed to initialize OffscreenCanvas worker:",a)}jq||(a=jt,(b=f.getContext("2d",{alpha:!0}))&&b.scale(a,a),js=b);let l=!1;window.addEventListener("resize",()=>{l||(l=!0,setTimeout(()=>{let a=window.innerWidth,b=window.innerHeight;jt=jF(),f.style.width=`${a}px`,f.style.height=`${b}px`,jq?jq.postMessage({type:"resize",width:a,height:b,dpr:jt}):(f.width=a*jt,f.height=b*jt,js&&(js.resetTransform(),js.scale(jt,jt)),jD()),l=!1}))});let m=window.scrollX,n=window.scrollY,o=!1;return window.addEventListener("scroll",()=>{o||(o=!0,setTimeout(()=>{let{scrollX:a,scrollY:b}=window,c=a-m,d=b-n;m=a,n=b,jq?jq.postMessage({type:"scroll",deltaX:c,deltaY:d}):requestAnimationFrame(jp.bind(null,jv,c,d)),o=!1},32))}),setInterval(()=>{jx.size&&requestAnimationFrame(jC)},32),e.appendChild(f),d})();b&&document.documentElement.appendChild(b),a()}))},j=(b="react-scan-devtools-0.1.0",c={onCommitStart:()=>{var a,b;null==(b=(a=lx.options.value).onCommitStart)||b.call(a)},onActive:(e=!1,()=>{globalThis.__REACT_SCAN_STOP__||e||(e=!0,i(),window.__REACT_SCAN_EXTENSION__||(globalThis.__REACT_SCAN__={ReactScanInternals:lx}),clearInterval(T),T=setInterval(()=>{jG&&(lw.lastReportTime.value=Date.now(),jG=!1)},50),(()=>{if(window.hideIntro){window.hideIntro=void 0;return}console.log("%c[·] %cReact Scan","font-weight:bold;color:#7a68e8;font-size:20px;","font-weight:bold;font-size:14px;")})())}),onError:()=>{},isValidFiber:jH,onRender:(a,b)=>{var c,d,e,f;t(a)&&(null==(c=lw.interactionListeningForRenders)||c.call(lw,a,b));let g=null==(d=lx.instrumentation)?void 0:d.isPaused.value,h="inspect-off"===lw.inspectState.value.kind||"uninitialized"===lw.inspectState.value.kind;g&&h||(g||(a=>{if(!t(a))return;let b="string"==typeof a.type?a.type:D(a);if(!b)return;let c=jw.get(a),d=(a=>{let b=[],c=[];for(s(a)?b.push(a):a.child&&c.push(a.child);c.length;){let a=c.pop();if(!a)break;s(a)?b.push(a):a.child&&c.push(a.child),a.sibling&&c.push(a.sibling)}return b})(a),e=v(a);c?c.count++:(jw.set(a,{name:b,count:1,elements:d.map(a=>a.stateNode),didCommit:+!!e}),jx.add(a))})(a),lx.options.value.log&&(a=>{var b;let c=new Map;for(let d=0,e=a.length;d<e;d++){let e=a[d];if(!e.componentName)continue;let f=null!=(b=c.get(e.componentName))?b:[],g=gs([{aggregatedCount:1,computedKey:null,name:e.componentName,frame:null,...e,changes:{type:e.changes.reduce((a,b)=>a|b.type,0),unstable:e.changes.some(a=>a.unstable)},phase:e.phase,computedCurrent:null}]);if(!g)continue;let h=null,i=null;if(e.changes)for(let a=0,b=e.changes.length;a<b;a++){let{name:b,prevValue:c,nextValue:d,unstable:g,type:j}=e.changes[a];1===j?(null!=h||(h={}),null!=i||(i={}),h[`${g?"⚠️":""}${b} (prev)`]=c,i[`${g?"⚠️":""}${b} (next)`]=d):f.push({prev:c,next:d,type:4===j?"context":"state",unstable:null!=g&&g})}h&&i&&f.push({prev:h,next:i,type:"props",unstable:!1}),c.set(g,f)}for(let[a,b]of Array.from(c.entries())){for(let{type:c,prev:d,next:e,unstable:f}of(console.group(`%c${a}`,"background: hsla(0,0%,70%,.3); border-radius:3px; padding: 0 2px;"),b))console.log(`${c}:`,f?"⚠️":"",d,"!==",e);console.groupEnd()}})(b),"focused"===lw.inspectState.value.kind&&(hX.value=Date.now()),h||(a=>{var b,c;if(t(a)&&!1!==lx.options.value.showToolbar&&"focused"===lw.inspectState.value.kind){let{selfTime:d}=A(a),e=D(a.type),f=H(a),g=lw.reportData.get(f),h=null!=(b=null==g?void 0:g.count)?b:0,i=null!=(c=null==g?void 0:g.time)?c:0,j=lw.changesListeners.get(H(a));if(null==j?void 0:j.length){let b,c=iC(a).map(a=>({type:1,name:a.name,value:a.value,prevValue:a.prevValue,unstable:!1})),d=(a=>{var b,c;if(!a)return[];let d=[];if(0===a.tag||11===a.tag||15===a.tag||14===a.tag){let c=a.memoizedState,e=null==(b=a.alternate)?void 0:b.memoizedState,f=0;for(;c;){if(c.queue&&void 0!==c.memoizedState){let a={type:2,name:f.toString(),value:c.memoizedState,prevValue:null==e?void 0:e.memoizedState};gt(a.prevValue,a.value)||d.push(a)}c=c.next,e=null==e?void 0:e.next,f++}return d}if(1===a.tag){let b={type:3,name:"state",value:a.memoizedState,prevValue:null==(c=a.alternate)?void 0:c.memoizedState};gt(b.prevValue,b.value)||d.push(b)}return d})(a),e=(b=[],((a,b)=>{try{let c=a.dependencies,d=a.alternate?.dependencies;if(!c||!d||"object"!=typeof c||!("firstContext"in c)||"object"!=typeof d||!("firstContext"in d))return!1;let e=c.firstContext,f=d.firstContext;for(;e&&"object"==typeof e&&"memoizedValue"in e||f&&"object"==typeof f&&"memoizedValue"in f;){if(!0===b(e,f))return!0;e=e?.next,f=f?.next}}catch{}})(a,jb.bind(b)),b).map(a=>({name:a.name,type:4,value:a.value,contextType:a.contextType}));j.forEach(a=>{a({propsChanges:c,stateChanges:d,contextChanges:e})})}let k={count:h+1,time:i+d||0,renders:[],displayName:e,type:C(a.type)||null,changes:[]};lw.reportData.set(f,k),jG=!0}})(a),null==(f=(e=lx.options.value).onRender)||f.call(e,a,b))},onCommitFinish:()=>{var a,b;i(),null==(b=(a=lx.options.value).onCommitFinish)||b.call(a)},onPostCommitFiberRoot(){i()},trackChanges:!1},g={isPaused:bn(!lx.options.value.enabled),fiberRoots:new WeakSet},jc.set(b,{key:b,config:c,instrumentation:g}),jd||(jd=!0,(a=>{let b=r(a.onActive);b._instrumentationSource=a.name??f;let c=b.onCommitFiberRoot;if(a.onCommitFiberRoot){let d=(b,e,f)=>{c!==d&&(c?.(b,e,f),a.onCommitFiberRoot?.(b,e,f))};b.onCommitFiberRoot=d}let d=b.onCommitFiberUnmount;if(a.onCommitFiberUnmount){let c=(e,f)=>{b.onCommitFiberUnmount===c&&(d?.(e,f),a.onCommitFiberUnmount?.(e,f))};b.onCommitFiberUnmount=c}let e=b.onPostCommitFiberRoot;if(a.onPostCommitFiberRoot){let c=(d,f)=>{b.onPostCommitFiberRoot===c&&(e?.(d,f),a.onPostCommitFiberRoot?.(d,f))};b.onPostCommitFiberRoot=c}})({name:"react-scan",onActive:c.onActive,onCommitFiberRoot(a,b){g.fiberRoots.add(b);let c=je();for(let a of c)a.config.onCommitStart();for(let a of(((a,b)=>{let c="current"in a?a.current:a,d=N.get(a);d||(d={id:M++,prevFiber:null},N.set(a,d));let{prevFiber:e}=d;if(c)if(null!==e){let a=e&&null!=e.memoizedState&&null!=e.memoizedState.element&&!0!==e.memoizedState.isDehydrated,d=null!=c.memoizedState&&null!=c.memoizedState.element&&!0!==c.memoizedState.isDehydrated;!a&&d?I(b,c,!1):a&&d?J(b,c,c.alternate,null):a&&!d&&K(b,c)}else I(b,c,!0);else K(b,c);d.prevFiber=c})(b.current,(a,b)=>{let c=C(a.type);if(!c)return null;let d=je(),e=[];for(let b=0,c=d.length;b<c;b++)d[b].config.isValidFiber(a)&&e.push(b);if(!e.length)return null;let f=[];if(d.some(a=>a.config.trackChanges)){let b=iX(a).changes,c=iY(a).changes,d=iZ(a).changes;for(let d of(f.push.apply(null,b.map(a=>({type:1,name:a.name,value:a.value}))),c))1===a.tag?f.push({type:3,name:d.name.toString(),value:d.value}):f.push({type:2,name:d.name.toString(),value:d.value});f.push.apply(null,d.map(a=>({type:4,name:a.name,value:a.value,contextType:Number(a.contextType)})))}let{selfTime:g,totalTime:h}=A(a),i=i8(),j={phase:i2[b],componentName:D(c),count:1,changes:f,time:g,forget:B(a),unnecessary:null,didCommit:v(a),fps:i},k=f.length>0,l=(a=>{let b=[],c=[a];for(;c.length;){let a=c.pop();a&&(s(a)&&v(a)&&u(a)&&b.push(a),a.child&&c.push(a.child),a.sibling&&c.push(a.sibling))}return b})(a).length>0;"update"===b&&((a,b,c,d,e)=>{let f=Date.now(),g=jh(a);if((d||e)&&(!g||f-(g.lastRenderTimestamp||0)>16)){var h;let d,e,i,j=g||{selfTime:0,totalTime:0,renderCount:0,lastRenderTimestamp:f};j.renderCount=(j.renderCount||0)+1,j.selfTime=b||0,j.totalTime=c||0,j.lastRenderTimestamp=f,h={...j},d=C(a.type),e=jg(a),(i=jf.get(d))||(i=new Map,jf.set(d,i)),i.set(e,h)}})(a,g,h,k,l);for(let b=0,c=e.length;b<c;b++)d[e[b]].config.onRender(a,[j])}),c))a.config.onCommitFinish()},onPostCommitFiberRoot(){for(let a of je())a.config.onPostCommitFiberRoot()}})),g);lx.instrumentation=j})(()=>{lB(!!b.value.showToolbar)}),gq&&setTimeout(()=>{let a;a=globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__,a?._instrumentationIsActive||k(a)||n(a)||console.error("[React Scan] Failed to load. Must import React Scan before React runs.")},5e3)}catch(a){"verbose"===lx.options.value._debug&&console.error("[React Scan Internal Error]","Failed to create notifications outline canvas",a)}})()}],38721)},270143,(a,b,c)=>{b.exports={name:"react-grab",version:"0.2.0",description:"Select context for coding agents directly from your website",keywords:["agent","context","grab","react","react-grab"],homepage:"https://react-grab.com",bugs:{url:"https://github.com/aidenybai/react-grab/issues"},license:"MIT",author:{name:"Aiden Bai",email:"aiden@million.dev"},repository:{type:"git",url:"git+https://github.com/aidenybai/react-grab.git"},bin:{"react-grab":"./bin/cli.js"},files:["bin","dist","package.json","README.md","LICENSE"],type:"module",main:"dist/index.js",module:"dist/index.js",browser:"dist/index.global.js",types:"dist/index.d.ts",exports:{"./package.json":"./package.json",".":{import:{types:"./dist/index.d.ts",default:"./dist/index.js"},require:{types:"./dist/index.d.cts",default:"./dist/index.cjs"}},"./core":{import:{types:"./dist/core/index.d.ts",default:"./dist/core/index.js"},require:{types:"./dist/core/index.d.cts",default:"./dist/core/index.cjs"}},"./primitives":{import:{types:"./dist/primitives.d.ts",default:"./dist/primitives.js"},require:{types:"./dist/primitives.d.cts",default:"./dist/primitives.cjs"}},"./styles.css":"./dist/styles.css","./dist/styles.css":"./dist/styles.css","./dist/*":"./dist/*.js","./dist/*.js":"./dist/*.js","./dist/*.cjs":"./dist/*.cjs"},publishConfig:{access:"public"},dependencies:{bippy:"^0.6.1","@react-grab/cli":"0.2.0"},devDependencies:{"@babel/core":"^7.29.0","@babel/preset-typescript":"^7.28.5","@jridgewell/trace-mapping":"^0.3.31","@playwright/test":"^1.59.1","@tailwindcss/cli":"^4.3.0","@types/babel__core":"^7.20.5","@types/node":"^25.6.2","@types/react":"^19.2.14","babel-preset-solid":"^1.9.12",concurrently:"^9.2.1","expect-sdk":"^0.1.2","solid-js":"^1.9.12",tailwindcss:"^4.3.0",tsx:"^4.21.0","vite-plus":"^0.1.20","@react-grab/playwright-coverage":"0.1.47"},peerDependencies:{react:">=17.0.0"},peerDependenciesMeta:{react:{optional:!0}},scripts:{"css:watch":"tailwindcss -i ./src/styles.css -o ./dist/styles.css -w",prebuild:"mkdir -p dist && tailwindcss -i ./src/styles.css -o ./dist/styles.css -m && tsx scripts/css-rem-to-px.ts",build:"NODE_ENV=production vp pack","build:e2e-development":"pnpm run prebuild && NODE_ENV=development REACT_GRAB_SOURCE_LOCATIONS=true vp pack --out-dir ../../apps/e2e-react-grab-development/dist","build:e2e-development:coverage":"pnpm run prebuild && NODE_ENV=production REACT_GRAB_SOURCE_LOCATIONS=true REACT_GRAB_NO_MINIFY=true REACT_GRAB_SOURCEMAP=true vp pack --out-dir ../../apps/e2e-react-grab-development/dist","build:demo":"IS_DEMO=true pnpm build","build:profiling":"pnpm run prebuild && NODE_ENV=profiling REACT_GRAB_NO_MINIFY=true REACT_GRAB_SOURCEMAP=true vp pack","build:coverage":"pnpm run prebuild && NODE_ENV=production REACT_GRAB_NO_MINIFY=true REACT_GRAB_SOURCEMAP=true vp pack",dev:'concurrently "pnpm:css:watch" "vp pack --watch"',test:"vp test run tests && playwright test --grep-invert @perf && E2E_ENVIRONMENT=vite-plus-development playwright test --grep @perf --workers=1","test:unit":"vp test run tests","pretest:coverage":"pnpm --filter @react-grab/playwright-coverage build","test:coverage":"COVERAGE=1 playwright test","test:perf":"playwright test --grep @perf --reporter=list","test:perf:animation":"playwright test e2e/perf-bench.spec.ts --grep animation-scheduling-controls --reporter=list","test:perf:idle":"playwright test e2e/perf-bench.spec.ts --grep idle-after-activation --reporter=list","test:perf:dom-breakpoints":"PERF_DOM_BREAKPOINTS=1 playwright test e2e/perf-bench.spec.ts --grep dom-rerender-during-selection --reporter=list","test:perf:trace":"PERF_TRACE=1 playwright test --grep @perf --reporter=list","test:perf:render":"PERF_RENDER_TRACE=1 playwright test --grep @perf --reporter=list","test:perf:full":"PERF_TRACE=1 PERF_RENDER_TRACE=1 playwright test --grep @perf --reporter=list && node scripts/deopt-trace.mjs && node scripts/analyze-perf-trace.mjs perf/${PERF_LABEL:-current}","perf:analyze":"node scripts/analyze-perf-trace.mjs","test:perf:baseline":"PERF_LABEL=baseline playwright test --grep @perf --reporter=list","test:expect":"bun e2e/react-grab.expect.ts",typecheck:"tsc --noEmit","test:e2e:ui":"playwright test --ui","perf:deopt":"node scripts/deopt-trace.mjs"}}}]);