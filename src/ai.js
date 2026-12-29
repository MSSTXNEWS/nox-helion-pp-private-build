/* NOX · единый адаптер ИИ-функций страниц → каскад через /api/turn (api.js::streamTurn). Ничего не имитирует:
   нет сервера или ответа — честная ошибка с причиной. STOP прерывает любой вызов (реестр в api.js). */
import { streamTurn } from './api.js';

export function why(e) {
  if (e?.name === 'AbortError') return 'остановлено';
  if ([404, 405, 501].includes(e?.http)) return 'каскад не подключён на этом сервере (код ' + e.http + ')';
  if (e?.http === 503) return 'HOLD: ' + (e.message || 'сервис отключён');
  if (e?.http === 401) return 'сервер требует токен NOX (401)';
  if ([502, 504].includes(e?.http)) return 'сервер не отвечает (' + e.http + ')';
  if (e?.http) return 'ошибка сервера: ' + e.message;
  if (e instanceof TypeError) return 'нет связи с сервером NOX';
  return e?.message || 'ошибка';
}

/** ответ в элемент out (текстом, без HTML); возвращает полный текст либо null при ошибке */
export async function answer(out, message, { cid = 'page-' + (location.hash.replace(/^#\/?/, '') || 'home'), mode = 'auto', length = 'normal' } = {}) {
  out._ctl?.abort(); const ctl = (out._ctl = new AbortController());
  let acc = '', late = false; const wd = setTimeout(() => { if (!acc) { late = true; ctl.abort(); } }, 60000);
  out.hidden = false; out.dataset.state = 'busy'; out.textContent = 'NOX отвечает…';
  try {
    await streamTurn({ cid: cid.slice(0, 120), message, mode, length, signal: ctl.signal, onDelta: (t) => { acc += t; out.textContent = acc; } });
    out.dataset.state = acc ? 'ok' : 'err'; out.textContent = acc || 'Ответа нет: сервер завершил ход без текста.';
    return acc || null;
  } catch (e) {
    if (out._ctl !== ctl) return null;
    const msg = late ? 'ядро не ответило за 60 с' : why(e);
    out.dataset.state = 'err'; out.textContent = (acc || e.partial ? (acc || e.partial) + '\n\n' : '') + 'Нет ответа: ' + msg;
    return null;
  } finally { clearTimeout(wd); }
}
