(() => {
  const state = document.getElementById('netState');
  const detail = document.getElementById('netDetail');
  const retry = document.getElementById('retry');
  function render() {
    if (navigator.onLine === false) {
      state.textContent = 'Устройство офлайн';
      detail.textContent = 'Браузер сообщает об отсутствии сети. Подключитесь к Wi-Fi или мобильной сети и нажмите «Повторить».';
    } else {
      state.textContent = 'Сеть есть, сервер недоступен';
      detail.textContent = 'Браузер видит сеть, но запрос к серверу NOX не прошёл. Нажмите «Повторить» позже.';
    }
  }
  retry.addEventListener('click', () => { location.reload(); });
  window.addEventListener('online', render);
  window.addEventListener('offline', render);
  render();
})();
