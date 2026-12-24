/* d07-toast.js — адаптер всплывающих уведомлений (Notyf 3.10.0, MIT, vendor/notyf/).
 * Честность: действие без сервера не отмечается как успешное — только «нужен сервер». */
(function (W) {
  'use strict';
  var inst = null;
  var fallbackTimer = null;

  function clean(text) {
    return String(text == null ? '' : text).replace(/[<>&]/g, '').trim();
  }

  function getNotyf() {
    if (inst) return inst;
    if (typeof W.Notyf !== 'function') return null;
    inst = new W.Notyf({
      duration: 3800,
      ripple: false,
      dismissible: true,
      position: { x: 'right', y: 'bottom' },
      types: [
        { type: 'info', background: '#6b5a3e', icon: false },
        { type: 'warn', background: '#8a4b1c', icon: false }
      ]
    });
    return inst;
  }

  // Запасной вариант, если vendor/notyf не загрузился: простая строка с role=status.
  function fallback(message) {
    var box = document.getElementById('nox-d07-fallback');
    if (!box) {
      box = document.createElement('div');
      box.id = 'nox-d07-fallback';
      box.setAttribute('role', 'status');
      document.body.appendChild(box);
    }
    box.textContent = message;
    box.hidden = false;
    clearTimeout(fallbackTimer);
    fallbackTimer = setTimeout(function () { box.hidden = true; }, 3800);
  }

  function show(type, text) {
    var msg = clean(text);
    if (!msg) return;
    var n = getNotyf();
    if (n) n.open({ type: type, message: msg });
    else fallback(msg);
  }

  var api = {
    ok: function (text) { show('success', text); },
    error: function (text) { show('error', text); },
    info: function (text) { show('info', text); },
    /* Действие требует сервера: показываем, что не выполнено. Успеха не заявляем. */
    needServer: function (action) {
      show('warn', (action ? clean(action) + ': ' : '') + 'нужен сервер — действие не выполнено');
    }
  };

  W.NOXd07 = api;
  if (W.NOXx) W.NOXx.toast = function (text) {
    var t = String(text == null ? '' : text);
    if (/нужен сервер|HOLD|не подключ/i.test(t)) show('warn', t); else api.info(t);
  };
})(window);
