/* NOX · Музыка на ПК (ref02): мозаика плиток вокруг большой сцены с чёрным солнцем. Отдаёт music.js те же узлы, что прежний каркас; звук и волна — WaveSurfer. */
import { frame, title } from './pk.js';

/* ползунок и тумблер — разметка glasskit */
const range = (id, label, _a, _b, _v, out) => `<div class="glass-range-group"><div class="glass-range-header"><label for="${id}">${label}</label><output class="glass-range-value" id="${out}"></output></div><input class="glass-range" type="range" id="${id}"></div>`;
const toggle = (id, label, hint) => `<label class="glass-toggle" title="${hint || ''}"><input class="glass-toggle__input" type="checkbox" id="${id}"><span class="glass-toggle__track"><span class="glass-toggle__thumb"></span></span><span class="glass-toggle__label">${label}</span></label>`;
export function musicFrame(el) {
  const root = frame(el, 'music', 'canyon_night', `${title('music', 'Музыка', 'файлы остаются в этом браузере · на сервер не уходят', '<button type="button" id="msAdd" class="hot">+ Файлы</button><input id="msFile" type="file" accept="audio/*" multiple hidden>')}
    <div class="ms pk-in">
      <aside class="pk-p ms-side"><h2>Плейлисты</h2><div id="msPl"></div><div id="msL" class="wow-list"></div></aside>
      <section class="ms-mid ws-c">
        <div class="ms-hero"><div class="ms-sun" aria-hidden="true"><i></i><i></i><i></i></div><h2 id="msT">Трек не выбран</h2><div id="msW" class="ms-wave" aria-label="Волна трека"></div></div>
        <div class="ms-play"><button type="button" id="msB" disabled aria-label="Назад на 10 секунд">−10</button><button type="button" id="msPv" aria-label="Предыдущий">⏮</button><button type="button" id="msPlay" disabled>Играть</button><button type="button" id="msNx" aria-label="Следующий">⏭</button><button type="button" id="msF" disabled aria-label="Вперёд на 10 секунд">+10</button></div>
        <div id="msSp" class="ms-spec" hidden></div><p id="msM" class="ms-msg" role="status"></p>
      </section>
      <aside class="pk-p ms-insp"><span id="msTm">0:00 / 0:00</span></aside>
      <div class="pk-p ms-ridge"><h2>Спектр</h2><div id="msV" role="img" aria-label="Анализатор спектра (только от реального звука)">${'<i></i>'.repeat(32)}</div></div>
    </div>`);
  const q = (s) => root.querySelector(s);
  const v = q('#msPlay'); // подпись меняет music.js; состояние — по ней
  new MutationObserver(() => root.classList.toggle('playing', v.textContent === 'Пауза')).observe(v, { childList: true });
  return { root, side: q('.ms-side'), canvas: q('.ms-mid'), insp: q('.ms-insp'), U: { range, toggle } };
}
