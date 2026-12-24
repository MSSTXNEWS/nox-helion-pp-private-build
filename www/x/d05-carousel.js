/* NOX · d05 — ленты полок на Swiper (MIT, vendor/swiper). Монтаж при появлении на экране; стоп под курсором, вне экрана, при паузе и reduced-motion. */
(function () {
  'use strict';
  var RM = matchMedia('(prefers-reduced-motion: reduce)');
  function halted() { return RM.matches || (window.OPT && OPT.still) || /\b(paused|covered)\b/.test(document.body.className) || document.hidden; }
  function sync(el) {
    var s = el._d05; if (!s || !s.autoplay) return;
    var go = el._vis && !el._hold && !halted() && !s.isLocked;
    if (go) { if (!s.autoplay.running) s.autoplay.start(); }
    else if (s.autoplay.running) { s.autoplay.stop(); var m = new DOMMatrix(getComputedStyle(s.wrapperEl).transform).m41; s.setTransition(0); s.setTranslate(m); s.animating = false; }
  }
  function unmount(el) {
    if (!el._d05) return;
    el._d05.destroy(true, true); el._d05 = null; el.classList.remove('swiper', 'd05-rail');
    var w = el.querySelector(':scope>.swiper-wrapper'); if (!w) return;
    while (w.firstChild) { w.firstChild.classList.remove('swiper-slide'); el.appendChild(w.firstChild); }
    w.remove();
  }
  function mount(el) {
    if (typeof window.Swiper !== 'function' || el.closest('.shelf.grid')) return;
    if (el._d05) { if (el.querySelector(':scope>.swiper-wrapper')) return sync(el); el._d05.destroy(true, false); el._d05 = null; }
    var w = document.createElement('div'); w.className = 'swiper-wrapper';
    while (el.firstChild) w.appendChild(el.firstChild);
    el.appendChild(w);
    Array.prototype.forEach.call(w.children, function (c) { c.classList.add('swiper-slide'); });
    el.classList.add('swiper', 'd05-rail');
    var total = 0; Array.prototype.forEach.call(w.children, function (c) { total += c.offsetWidth + 10; });
    var room = total - el.clientWidth > 2 * (w.children[0] ? w.children[0].offsetWidth : 0);
    el._d05 = new Swiper(el, {
      slidesPerView: 'auto', spaceBetween: 10, loop: room, speed: 6000, grabCursor: true, watchOverflow: true,
      freeMode: { enabled: true, momentum: true }, mousewheel: false,
      autoplay: { delay: 0, disableOnInteraction: false, reverseDirection: el.dataset.dir === '-1' && room }
    });
    el._d05.autoplay.stop();
    sync(el);
  }
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { e.target._vis = e.isIntersecting; if (e.isIntersecting) mount(e.target); else sync(e.target); });
  }, { rootMargin: '200px' });
  function watch(el) {
    if (el._d05w) return; el._d05w = 1; io.observe(el);
    function hold(v) { el._hold = v; sync(el); }
    el.addEventListener('pointerenter', function () { hold(1); });
    el.addEventListener('pointerleave', function () { hold(0); });
    el.addEventListener('focusin', function (e) { if (e.target.matches(':focus-visible')) hold(1); });
    el.addEventListener('focusout', function (e) { if (!el.contains(e.relatedTarget)) hold(0); });
    var shelf = el.closest('.shelf');
    if (shelf) new MutationObserver(function () { if (shelf.classList.contains('grid')) unmount(el); else mount(el); }).observe(shelf, { attributes: true, attributeFilter: ['class'] });
  }
  function all() { return document.querySelectorAll('[data-d05-rail]'); }
  function boot() { all().forEach(watch); }
  function syncAll() { all().forEach(sync); }
  new MutationObserver(syncAll).observe(document.body, { attributes: true, attributeFilter: ['class'] });
  document.addEventListener('visibilitychange', syncAll);
  window.NOXd05 = { mount: mount, boot: boot };
  boot();
})();
