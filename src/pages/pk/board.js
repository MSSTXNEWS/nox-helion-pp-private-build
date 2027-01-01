/* NOX · Доска на ПК (ref16 + ТЗ: рельса инструментов слева, полотно по центру, приборный док справа). Логика и перетаскивание — в pages/board.js (pdnd); тут только каркас и приборы (ECharts). */
import { frame, title, glass, charts, gauge, glow, fade, DIM, LINE, INK, HI, SAND, RED } from './pk.js';

export function boardFrame(el) {
  const root = frame(el, 'board', 'board', `${title('board', 'Доска', 'карточки хранятся только в этом браузере', '<nox-seal status="HOLD" text label="move на сервер" reason="POST /v7/act/move (квитанция move) не подключён: перемещения остаются локальными" source="/v7/act/move"></nox-seal>')}
    <div class="bk pk-in">
      <aside class="pk-p bk-rail"><h2>Инструменты</h2><textarea id="bdT" class="bd-in-t" rows="3" placeholder="Новая карточка…" aria-label="Заголовок карточки"></textarea><button type="button" id="bdAdd" class="hot">Добавить</button>
        <input id="bdF" placeholder="Фильтр" aria-label="Фильтр карточек"><hr><button type="button" id="bdExp">Экспорт JSON</button><label class="pk-btn bk-file">Импорт JSON<input id="bdImp" type="file" accept="application/json,.json" aria-label="Импорт доски из JSON"></label><button type="button" id="bdClr">Убрать «Готово»</button><p id="bdM" role="status"></p></aside>
      <div class="bd-cols" id="bdC"></div>
      <aside class="pk-p bk-dock"><h2>Ход работы <em id="bkN"></em></h2><div id="bkRing"></div><h2>Новые карточки <em>14 дней</em></h2><div id="bkFlow"></div><h2>Очередь сервера <nox-seal id="bdS" text size="14"></nox-seal></h2><div id="bdQ"></div></aside>
    </div>`);
  const $ = (s) => root.querySelector(s);
  let E, last, dead = false;
  /* свет по краю карточки идёт за указателем */
  $('#bdC').addEventListener('pointermove', (e) => { const c = e.target.closest('.bd-card'); if (!c) return; const r = c.getBoundingClientRect(); c.style.setProperty('--mx', e.clientX - r.left + 'px'); c.style.setProperty('--my', e.clientY - r.top + 'px'); });
  $('#bdT').addEventListener('keydown', (e) => { if (e.key === 'Enter') e.preventDefault(); });
  const instruments = () => {
    const B = last; if (!B) return;
    const cards = B.cols.flatMap((c) => c.cards.map((k) => ({ ...k, col: c.id }))), done = cards.filter((k) => k.col === 'done').length;
    $('#bkN').textContent = cards.length ? `${done} из ${cards.length}` : '';
    if (!E) return;
    E.set($('#bkRing'), gauge(cards.length ? done / cards.length : null, cards.length ? Math.round(done / cards.length * 100) + '%' : '—', 'сделано', HI, 28));
    const days = Array.from({ length: 14 }, (_, i) => { const d = new Date(); d.setDate(d.getDate() - 13 + i); return d; });
    E.set($('#bkFlow'), {
      grid: { left: 4, right: 4, top: 8, bottom: 18 },
      tooltip: { trigger: 'axis', backgroundColor: 'rgba(16,12,10,.94)', borderColor: LINE, textStyle: { color: INK } },
      xAxis: { type: 'category', boundaryGap: false, data: days.map((d) => d.getDate()), axisLine: { lineStyle: { color: LINE } }, axisTick: { show: false }, axisLabel: { color: DIM, fontSize: 9 } },
      yAxis: { type: 'value', show: false, minInterval: 1 },
      series: [{ name: 'создано', type: 'line', smooth: .35, smoothMonotone: 'x', showSymbol: false, data: days.map((d) => cards.filter((k) => k.ts && new Date(k.ts).toDateString() === d.toDateString()).length), lineStyle: { color: SAND, width: 2, ...glow(HI) }, areaStyle: { color: fade(HI, .5) } }]
    });
  };
  /* виды, фильтр колонок и карточка добавляет слой ТЗ (src/tz/pages.js) — им тоже общее стекло */
  const mo = new MutationObserver(() => { const l = root.querySelectorAll('.tz-rail:not(.gl), .tz-dock:not(.gl)'); if (!l.length) return; l.forEach((n) => { n.classList.remove('panel'); n.classList.add('pk-p'); }); glass(l[0].parentNode); });
  mo.observe($('.bk'), { childList: true, subtree: true });
  charts().then((c) => { if (dead || !root.isConnected) return c.dispose(); E = c; instruments(); });
  return {
    paint(B) { last = B; for (const c of $('#bdC').querySelectorAll('.bd-col')) { c.classList.remove('panel'); c.classList.add('pk-p'); } glass($('#bdC').parentNode); instruments(); },
    dispose() { dead = true; mo.disconnect(); E?.dispose(); }
  };
}
