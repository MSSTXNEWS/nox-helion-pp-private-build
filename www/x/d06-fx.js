/* d06-fx: лёгкие живые эффекты фона (искры/дым вокруг ядра) на tsParticles slim (MIT).
   Адаптер тонкий: ядро и фон не трогает. Без CDN, библиотека грузится из vendor/tsparticles.
   Уважает prefers-reduced-motion, ставит на паузу на скрытой вкладке. */
(function () {
  'use strict';
  if (window.__d06fx) return;
  window.__d06fx = true;

  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
  if (reduce && reduce.matches) return;

  var host = document.createElement('div');
  host.id = 'd06-fx';
  host.setAttribute('aria-hidden', 'true');
  document.body.insertBefore(host, document.body.firstChild);

  var options = {
    fpsLimit: 30,
    detectRetina: false,
    background: { color: { value: 'transparent' } },
    fullScreen: { enable: false },
    interactivity: { events: { onHover: { enable: false }, onClick: { enable: false } } },
    particles: {
      number: { value: 18, density: { enable: true, width: 1200, height: 800 } },
      color: { value: ['#eadfcb', '#d9a441', '#b8742e'] },
      shape: { type: 'circle' },
      opacity: { value: { min: 0.05, max: 0.35 }, animation: { enable: true, speed: 0.4, sync: false, startValue: 'random', destroy: 'none' } },
      size: { value: { min: 0.6, max: 2.2 } },
      move: {
        enable: true,
        direction: 'top',
        speed: { min: 0.2, max: 0.7 },
        straight: false,
        outModes: { default: 'out' },
        random: true
      }
    }
  };

  var container = null;

  function start() {
    if (!window.tsParticles || typeof window.tsParticles.load !== 'function') return;
    window.tsParticles.load({ id: 'd06-fx', options: options }).then(function (c) {
      container = c || null;
      var sync = function () {
        if (!container) return;
        if (document.hidden || /\b(paused|covered|eco)\b/.test(document.body.className)) container.pause(); else container.play();
      };
      new MutationObserver(sync).observe(document.body, { attributes: true, attributeFilter: ['class'] });
      document.addEventListener('visibilitychange', sync);
      sync();
    }).catch(function () { /* фон необязателен: без него страница работает */ });
  }

  if (reduce && reduce.addEventListener) {
    reduce.addEventListener('change', function (e) {
      if (e.matches && container) { container.stop && container.stop(); container = null; host.remove(); }
    });
  }

  if (window.tsParticles) start();
  else window.addEventListener('load', start, { once: true });
})();
