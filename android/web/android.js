/* NOX · Android-адаптер. JS-моста нет: натив узнаёт о событиях только по переходу на nox-app:* из главного фрейма. */
(function () {
  var T = window.top;
  try { void T.location.href; } catch (e) { return; }

  /* выгрузка файлов: WebView сам не сохраняет blob:/data: */
  function grab(a) {
    var h = a.href || '';
    if (!a.hasAttribute('download') || !/^(blob:|data:)/.test(h)) return false;
    var name = a.getAttribute('download') || 'nox-file';
    fetch(h).then(function (r) { return r.blob(); }).then(function (b) {
      var f = new FileReader();
      f.onload = function () {
        (T.__noxDl = T.__noxDl || []).push({ n: name, t: b.type, d: String(f.result).split(',')[1] || '' });
        T.location.href = 'nox-app:download';
      };
      f.readAsDataURL(b);
    });
    return true;
  }
  /* detached <a> с dispatchEvent(click) до документа не доходит */
  var dispatch = HTMLAnchorElement.prototype.dispatchEvent;
  HTMLAnchorElement.prototype.dispatchEvent = function (e) { if (e && e.type === 'click' && !this.isConnected && grab(this)) return true; return dispatch.call(this, e); };
  var click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () { if (!grab(this)) click.call(this); };
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest && e.target.closest('a[download]');
    if (a && grab(a)) e.preventDefault();
  }, true);

  window.__NOX_ANDROID = true;
  /* «Поделиться»: в WebView нет navigator.share */
  var share = function (d) {
    var t = [d && d.title, d && d.text, d && d.url].filter(Boolean);
    if (d && d.files) return Promise.reject(new TypeError('files'));
    if (!t.length) return Promise.reject(new TypeError('empty'));
    T.location.href = 'nox-app:share?t=' + encodeURIComponent(t.join('\n').slice(0, 100000));
    return Promise.resolve();
  };
  try { Object.defineProperty(navigator, 'share', { value: share, configurable: true }); Object.defineProperty(navigator, 'canShare', { value: function (d) { return !(d && d.files); }, configurable: true }); } catch (e) {}

  if (window !== T) return;

  /* кнопка «назад» — в src/app/app.js; это запасной вариант, пока он не загрузился */
  window.__noxBack = function () {
    var d = document.querySelector('wa-dialog[open],wa-drawer[open],dialog[open]');
    if (!d) return false;
    if (d.tagName === 'DIALOG') d.close(); else d.open = false;
    return true;
  };
})();
