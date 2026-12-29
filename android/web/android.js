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
  var click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () { if (!grab(this)) click.call(this); };
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest && e.target.closest('a[download]');
    if (a && grab(a)) e.preventDefault();
  }, true);

  if (window !== T) return;

  /* кнопка «назад»: сначала закрыть открытое окно */
  window.__noxBack = function () {
    var d = document.querySelector('wa-dialog[open],wa-drawer[open],dialog[open]');
    if (!d) return false;
    if (d.tagName === 'DIALOG') d.close(); else d.open = false;
    return true;
  };

  /* вход в настройку адреса сервера — только на странице настроек */
  addEventListener('DOMContentLoaded', function () {
    var b = document.createElement('a');
    b.href = 'nox-app:settings';
    b.textContent = 'Сервер NOX';
    b.style.cssText = 'position:fixed;right:12px;top:64px;z-index:2147483000;padding:10px 14px;border:1px solid #ff7a3a;border-radius:10px;background:#0a0506;color:#f4e9e4;font:14px system-ui;text-decoration:none';
    function sync() { b.style.display = /^#\/settings/.test(location.hash) ? '' : 'none'; }
    document.body.appendChild(b);
    addEventListener('hashchange', sync);
    sync();
  });
})();
