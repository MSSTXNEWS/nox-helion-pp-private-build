/* d01 — тонкий адаптер: наклон стеклянных карточек через vendor/tilt (vanilla-tilt, MIT).
   Цель: .d01-card. Только мышь (pointer:fine), без наклона при reduced-motion. Без CDN. */
(function(){
  'use strict';
  var SRC = 'vendor/tilt/vanilla-tilt.min.js';
  var SEL = '.d01-card';
  var FINE = window.matchMedia ? window.matchMedia('(pointer:fine)') : {matches:false};
  var RM = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : {matches:true};

  function loadLib(cb){
    if (window.VanillaTilt) return cb();
    var s = document.querySelector('script[src="'+SRC+'"]');
    if (s) { s.addEventListener('load', function(){cb();}); return; }
    s = document.createElement('script');
    s.src = SRC;
    s.onload = function(){ cb(); };
    document.head.appendChild(s);
  }

  function init(){
    if (!FINE.matches || RM.matches || !window.VanillaTilt) return;
    var els = document.querySelectorAll(SEL);
    for (var i = 0; i < els.length; i++){
      var el = els[i];
      if (el.dataset.d01 || el.vanillaTilt) continue; // уже инициализирован (в т.ч. r1-fx)
      el.dataset.d01 = '1';
      window.VanillaTilt.init(el, {max:4, speed:500, scale:1.01, perspective:1000, glare:true, 'max-glare':.12, reset:true});
    }
  }

  function start(){
    loadLib(function(){
      init();
      var t = null;
      new MutationObserver(function(){ clearTimeout(t); t = setTimeout(init, 300); })
        .observe(document.body, {childList:true, subtree:true});
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
