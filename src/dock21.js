/* Нижняя панель ПК по ТЗ И-1.2: один ряд, 10 кнопок-картинок + полукруг «Резонанс» + 10; подпись при наведении. */
import { icon } from './icons.js';
const L = [['writer','Писатель','writer','edit'],['p/UNV-06','Идеи','forge','sparkles'],['finance','Бизнес','parade','chart-line'],['news-content','Контент','docs','notes'],['studio/design','Дизайн','studios','palette'],['photo','Фото','photo','color-swatch'],['video','Видеостудия','video','movie'],['app-montage','Монтаж','bridge','route'],['music','Музыка','music','music'],['cinema','Кинотеатр','colonnade_night','player-play']];
const R = [['translate','Переводчик','translate','messages'],['legal','Юр-студия','legal','scale'],['app-game2048','Игры','arena_night','bolt'],['app-sitebuilder','Сайты','city_giedi','external-link'],['p/UNV-08','Мобильные приложения','board','layout-dashboard'],['app-code','Код','code','terminal'],['training','Академия','training','school'],['app-news','Новости','dispatcher','bell'],['app-weather','Погода','spire','sun'],['app-rates','Курсы','rings','database']];
const btn = ([h,t,p,i]) => `<a class="d21-b" href="#/${h}" aria-label="${t}" data-t="${t}" style="background-image:url(./vendor/pics/t/${p}.webp)"><i>${icon(i) || icon('star')}</i></a>`;
const L2 = L.map((x) => x[0] === 'news-content' ? ['app-docs', x[1], x[2], x[3]] : x);
const hot = document.createElement('div'); hot.id = 'd21hot';
const top = document.createElement('div'); top.id = 'd21top'; document.body.append(top);
const nav = document.createElement('nav'); nav.id = 'd21'; nav.setAttribute('aria-label', 'Нижняя панель');
nav.innerHTML = L2.map(btn).join('') + `<a class="d21-rez" href="#/chat" aria-label="Резонанс" data-t="Резонанс"><span></span><b></b></a>` + R.map(btn).join('');
document.body.append(hot, nav);
const mark = () => nav.querySelectorAll('a').forEach((a) => a.toggleAttribute('aria-current', a.getAttribute('href') === location.hash));
addEventListener('hashchange', () => { mark(); document.activeElement?.closest?.('#d21') && document.activeElement.blur(); }); mark();

/* ТЗ TOP-16 и TOP-18: индикатор модерации и переключатель качества в верхней панели. */
const Q = [['auto','АВТО'],['eco','ECO'],['on','BAL'],['high','MAX']];
const qi = () => Math.max(0, Q.findIndex((x) => x[0] === (localStorage.getItem('nox.quality') || 'auto')));
function extras() {
  const bar = document.querySelector('nox-topbar'), stop = bar?.querySelector('.tb-stop');
  if (!stop || bar.querySelector('#d21x')) return;
  const box = document.createElement('span'); box.id = 'd21x';
  box.innerHTML = `<span class="d21-mod" role="status" title="Индикатор модерации. Сервер сейчас не сообщает состояние.">${icon('lock')}<small>н/д</small></span><button type="button" class="d21-q" title="Качество эффектов">${Q[qi()][1]}</button><button type="button" class="d21-q d21-snd" title="Фоновый звук" aria-pressed="false">Звук выкл</button>`;
  stop.before(box);
  box.querySelector('.d21-snd').addEventListener('click', (e) => { const on = drone(); e.currentTarget.setAttribute('aria-pressed', on); e.currentTarget.textContent = on ? 'Звук вкл' : 'Звук выкл'; });
  box.querySelector('button').addEventListener('click', (e) => { const n = Q[(qi() + 1) % Q.length]; localStorage.setItem('nox.quality', n[0]); document.dispatchEvent(new CustomEvent('nox:quality', { detail: n[0] })); e.currentTarget.textContent = n[1]; });
}
new MutationObserver(extras).observe(document.querySelector('nox-topbar') || document.body, { childList: true, subtree: true }); extras();

/* Звук по ТЗ: выключен, пока владелец не включит. Тихий низкий гул пустыни на WebAudio, без файлов. */
let ac = null;
function drone() {
  if (ac) { ac.close(); ac = null; return false; }
  ac = new AudioContext(); const out = ac.createGain(); out.gain.setValueAtTime(0, ac.currentTime); out.gain.linearRampToValueAtTime(.09, ac.currentTime + 3); out.connect(ac.destination);
  const lp = ac.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 220; lp.connect(out);
  for (const [f, v] of [[41.2, .5], [61.9, .25], [82.6, .12]]) { const o = ac.createOscillator(), g = ac.createGain(); o.type = 'sawtooth'; o.frequency.value = f; g.gain.value = v; o.connect(g).connect(lp); o.start(); }
  const len = ac.sampleRate * 4, buf = ac.createBuffer(1, len, ac.sampleRate), d = buf.getChannelData(0); let last = 0;
  for (let i = 0; i < len; i++) { last = (last + .02 * (Math.random() * 2 - 1)) / 1.02; d[i] = last * 3; }
  const wind = ac.createBufferSource(); wind.buffer = buf; wind.loop = true; wind.connect(lp); wind.start();
  return true;
}
