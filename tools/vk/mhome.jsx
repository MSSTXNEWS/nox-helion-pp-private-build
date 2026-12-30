/* Мобильная главная целиком на готовом: VKUI (официальный набор ВК, MIT): Search, HorizontalScroll/HorizontalCell, Tabs, Group, Header,
   CardGrid + ContentCard, ModalPage, Placeholder, Skeleton, PullToRefresh. Своё здесь только данные и цвета NOX. */
import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { AdaptivityProvider, ConfigProvider, AppRoot, Search, HorizontalScroll, Image, Tabs, TabsItem, Group, Header, CardGrid, ContentCard, SimpleCell, ModalRoot, ModalPage, ModalPageHeader, Div, Button, ButtonGroup, Placeholder, Skeleton, PullToRefresh } from '@vkontakte/vkui';
import vkuiCss from '@vkontakte/vkui/dist/vkui.css';
import uPlot from '../../vendor/uplot/uPlot.esm.js';
import uplotCss from './uplot.css';
import css from './mhome.css';

const ROOT = new URL('../../', import.meta.url).href;
const CAT = [['work', 'Работа'], ['create', 'Творчество'], ['know', 'Знания'], ['mind', 'Интеллект'], ['people', 'Общение'], ['biz', 'Бизнес'], ['study', 'Обучение'], ['fun', 'Развлечения'], ['world', 'Мир'], ['pc', 'ПК · NOX']];
/* плитки сервисов: [маршрут, название, картинка, подпись к числу] */
const SERV = [['chat', 'Резонанс', 'chat', 'диалогов'], ['board', 'Доска', 'board', 'задач в работе'], ['memory', 'Память', 'memory', 'к повтору'], ['notes', 'Заметки', 'notes', 'заметок'], ['dispatcher', 'Диспетчер', 'dispatcher', 'записей журнала'], ['voice', 'Голос', 'voice'], ['studio', 'Студия', 'studio'], ['consilium', 'Консилиум', 'consilium'], ['code', 'Код', 'code']];
/* кадры, которые реально есть в vendor/pics; для прочих маршрутов — стабильная замена по имени, а не битая картинка */
const HAVE = 'arena_night bastion_ash bastion_dusk board bridge bridge_ash canyon_night chat city_giedi code colonnade_night consilium dispatcher docs forge forge_night gate_night home legal memory music notes photo projects research rings spire spire_giedi spire_night studio studios throne throne_dusk training translate video voice wall wall_dusk writer ziggurat_dusk'.split(' ');
const pic = (a) => `${ROOT}vendor/pics/${!a ? 'home' : HAVE.includes(a) ? a : HAVE[[...a].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7) % HAVE.length]}.webp`;
const go = (h) => { location.hash = h; };

/* сторис — готовый zuck.js (MIT, vendor/zuck) */
const css$ = (h) => new Promise((ok) => { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = h; l.onload = l.onerror = ok; document.head.append(l); });
let zuck;
const loadZuck = () => (zuck ||= new Promise((ok, no) => { const s = document.createElement('script'); s.src = ROOT + 'vendor/zuck/zuck.min.js'; s.onload = () => ok(window.Zuck); s.onerror = no; document.head.append(s); css$(ROOT + 'vendor/zuck/zuck.min.css').then(() => css$(ROOT + 'vendor/zuck/snapgram.min.css')); }));
const STORY = [['chat', 'Что нового'], ['studios', 'Студии'], ['research', 'Поиск'], ['training', 'Обучение'], ['projects', 'Проекты'], ['notes', 'Заметки']];
const Stories = React.memo(function Stories() {
  const ref = React.useRef(null);
  useEffect(() => { let live = true; loadZuck().then((Z) => { if (!live || !ref.current || ref.current.dataset.on) return; ref.current.dataset.on = '1';
    const blank = { ago: '', hour: '', hours: '', minute: '', minutes: '', fromnow: '', seconds: '', yesterday: '', tomorrow: '', days: '' };
    Z(ref.current, { backNative: false, avatars: true, localStorage: true, stories: STORY.map(([id, n]) => ({ id, photo: pic(id), name: n, items: [{ id: id + '-1', type: 'photo', length: 5, src: pic(id), preview: pic(id), link: '#/' + id, linkText: 'Открыть' }] })), language: { unmute: 'Включить звук', keyboardTip: 'Пробел — дальше', visitLink: 'Открыть', time: blank } }); }).catch(() => {}); return () => { live = false; }; }, []);
  return <div ref={ref} id="nf-stories" className="stories" />;
});

const NODATA = 'Нет данных';
const gbs = (b) => (b / 1073741824).toLocaleString('ru-RU', { maximumFractionDigits: 1 });
/* график активности — готовый uPlot; значения только из записей этого браузера */
function Graph({ days }) {
  const ref = React.useRef(null);
  useEffect(() => {
    const el = ref.current; if (!el) return;
    const d0 = new Date().setHours(12, 0, 0, 0) / 1000, xs = days.map((_, i) => d0 - (13 - i) * 86400);
    const u = new uPlot({ width: el.clientWidth || 320, height: 130, legend: { show: false }, cursor: { show: false },
      axes: [{ stroke: '#b7a28c', grid: { show: false }, ticks: { show: false }, values: (_, v) => v.map((t) => new Date(t * 1000).getDate()), size: 22 }, { stroke: '#b7a28c', grid: { stroke: 'rgba(232,162,84,.14)' }, ticks: { show: false }, size: 28, incrs: [1, 2, 5, 10, 20, 50, 100, 200, 500] }],
      scales: { y: { range: (_, lo, hi) => [0, Math.max(1, hi)] } },
      series: [{}, { stroke: '#e8a254', width: 2, fill: (p) => { const g = p.ctx.createLinearGradient(0, 0, 0, p.bbox.height); g.addColorStop(0, 'rgba(232,162,84,.6)'); g.addColorStop(1, 'rgba(232,162,84,0)'); return g; }, paths: uPlot.paths.spline(), points: { show: false } }] }, [xs, days], el);
    const size = () => el.clientWidth && u.setSize({ width: el.clientWidth, height: 130 });
    addEventListener('resize', size);
    return () => { removeEventListener('resize', size); u.destroy(); };
  }, [days]);
  return <div className="mh-graph" ref={ref} role="img" aria-label={'Записи по дням за 14 суток: ' + days.join(', ')} />;
}
function Ring({ label, pct, text, sub }) {
  const ok = Number.isFinite(pct);
  return <div className={'mh-card mh-ring' + (ok ? '' : ' mh-empty')}>
    <svg viewBox="0 0 120 120" aria-hidden="true"><circle className="mh-trk" cx="60" cy="60" r="50" pathLength="100" />{ok && <circle className="mh-val" cx="60" cy="60" r="50" pathLength="100" style={{ strokeDasharray: `${Math.max(1, Math.min(100, pct))} 100` }} />}</svg>
    <b>{ok ? text : '—'}</b><span>{label}</span><small>{ok ? sub : NODATA}</small></div>;
}
const Bars = ({ values }) => {
  if (!values || !values.some(Boolean)) return <span className="mh-flat" aria-hidden="true" />;
  const max = Math.max(...values);
  return <span className="mh-bars" aria-hidden="true">{values.map((v, i) => <i key={i} style={{ height: `${Math.max(6, v / max * 100)}%`, animationDelay: `${i * 0.12}s` }} />)}</span>;
};
/* декоративная волна без цифр (ref25): когда записей нет, рядом всегда подпись «Нет данных» */
const Wave = () => <svg className="mh-wave" viewBox="0 0 400 90" preserveAspectRatio="none" aria-hidden="true">
  <path className="a" d="M0 70 C30 40 55 85 90 55 S150 10 190 45 S260 80 300 38 S370 55 400 20 V90 H0Z" />
  <path className="b" d="M0 80 C40 62 70 88 120 66 S200 40 240 68 S330 74 400 46 V90 H0Z" /></svg>;
/* два циферблата на настоящих данных: доля прошедших суток и года по часам устройства */
function Clocks() {
  const [t, setT] = useState(new Date());
  useEffect(() => { const i = setInterval(() => setT(new Date()), 30000); return () => clearInterval(i); }, []);
  const day = (t.getHours() * 60 + t.getMinutes()) / 1440, y0 = new Date(t.getFullYear(), 0, 1), yr = (t - y0) / (new Date(t.getFullYear() + 1, 0, 1) - y0);
  const dial = (label, v, sub) => <div className="mh-card mh-dial"><svg viewBox="0 0 120 120" aria-hidden="true">
    <circle cx="60" cy="60" r="54" className="tk" /><circle cx="60" cy="60" r="44" className="trk" pathLength="100" /><circle cx="60" cy="60" r="44" className="val" pathLength="100" style={{ strokeDasharray: `${v * 100} 100` }} />
    <line x1="60" y1="60" x2="90" y2="60" className="hand" style={{ transform: `rotate(${v * 360}deg)` }} /><circle cx="60" cy="60" r="5" className="hub" /></svg>
    <span>{label}</span><b>{Math.floor(v * 100)}%</b><small>{sub}</small></div>;
  return <div className="mh-metrics">{dial('Сутки прошли', day, t.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }))}{dial('Год прошёл', yr, String(t.getFullYear()))}</div>;
}
const QUICK = [['writer', 'Писатель', 'writer'], ['photo', 'Фото', 'photo'], ['video', 'Видео', 'video'], ['music', 'Музыка', 'music'], ['translate', 'Перевод', 'translate'], ['legal', 'Юр', 'legal'], ['research', 'Поиск', 'research'], ['training', 'Учёба', 'training']];
const Quick = () => <div className="mh-card mh-wide mh-quick">{QUICK.map(([id, n, art]) => <a key={id} href={'#/' + id}><i style={{ backgroundImage: `url(${pic(art)})` }} aria-hidden="true" /><span>{n}</span></a>)}</div>;
function Now({ greet, name }) {
  const [t, setT] = useState(new Date());
  useEffect(() => { const i = setInterval(() => setT(new Date()), 10000); return () => clearInterval(i); }, []);
  return <section className="mh-card mh-hero">
    <div className="mh-hero-bg" style={{ backgroundImage: `url(${pic('spire')})` }} aria-hidden="true" />
    <div className="mh-hero-in"><time>{t.toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long' })}</time>
      <b>{t.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}</b><h1>{greet}, {name}</h1>
      <button type="button" onClick={() => go('#/chat')}>Спросить NOX</button></div>
  </section>;
}
function Dash({ data, extra }) {
  const [a, setA] = useState(null);
  useEffect(() => { let live = true; extra.then((v) => live && setA(v)); return () => { live = false; }; }, [extra]);
  const st = a?.storage, stPct = st ? st.used / st.quota * 100 : NaN;
  const value = (id) => ({ chat: data.threads || null, notes: data.notes || null, dispatcher: data.journal || null, board: a?.tasks || null, memory: a?.due || null })[id];
  const bars = (id) => (id === 'board' ? a?.cols : data.series[id]);
  const week = data.days ? data.days.slice(7).reduce((x, y) => x + y, 0) : null, total = data.days ? data.days.reduce((x, y) => x + y, 0) : 0;
  return <>
    <div className="mh-metrics">
      <Ring label="Хранилище" pct={stPct} text={stPct < 1 ? '<1%' : Math.round(stPct) + '%'} sub={st ? `${gbs(st.used)} из ${gbs(st.quota)} ГБ` : ''} />
      <Ring label="Активность 7 дн" pct={week != null && total ? week / total * 100 : NaN} text={String(week)} sub={`из ${total} за 14 дн`} />
    </div>
    <section className="mh-card mh-wide"><h2>Записи по дням · 14 суток</h2>{data.days ? <Graph days={data.days} /> : <div className="mh-wavebox"><Wave /><p className="mh-none">{NODATA}</p></div>}</section>
    <Clocks />
    <Quick />
    <section className="mh-back"><h2>Продолжить</h2>
      {data.recent.length ? <div className="mh-scroll">{data.recent.map((r) => <a key={r.id} href={'#/' + r.id}><img src={pic(r.id)} alt="" /><b>{r.title}</b><small>{r.ago}</small></a>)}</div>
        : <p className="mh-card mh-none">{NODATA}: история этого браузера пуста</p>}
    </section>
    <div className="mh-tiles">{SERV.map(([id, n, art, what], i) => {
      const v = value(id), r = data.recent.find((x) => x.id === id);
      return <a key={id} href={'#/' + id} className={'mh-card mh-tile' + (i === 0 ? ' mh-tile-wide' : '')} style={{ '--i': i }}>
        <img src={pic(art)} alt="" loading="lazy" />
        <span className="mh-tile-in"><b>{n}</b>{what && <em>{v != null ? <><strong>{v}</strong> {what}</> : NODATA}</em>}{!what && <em>{r ? 'открыт ' + r.ago : NODATA}</em>}{what && id !== 'memory' && <Bars values={bars(id)} />}</span>
      </a>;
    })}</div>
  </>;
}

function Home({ data, extra, greet, name }) {
  const [all, setAll] = useState(null), [err, setErr] = useState(''), [q, setQ] = useState(''), [cat, setCat] = useState('work'), [sheet, setSheet] = useState(null), [busy, setBusy] = useState(false);
  const load = () => fetch(ROOT + 'data/sitemap.json').then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then((d) => { setAll(Array.isArray(d) ? d : d.pages); setErr(''); }).catch((e) => setErr(e.message)).finally(() => setBusy(false));
  useEffect(() => { load(); }, []);
  const hits = useMemo(() => (q.trim() && all ? all.filter((p) => p.title.toLowerCase().includes(q.trim().toLowerCase())).slice(0, 40) : null), [q, all]);
  const card = (p) => <ContentCard key={p.id} className="nf-card" mode="shadow" src={pic(p.art)} alt="" maxHeight={120} title={p.title} titleComponent="h3" onClick={() => go('#/p/' + p.id)} onContextMenu={(e) => { e.preventDefault(); setSheet(p); }} />;
  const list = all?.filter((p) => p.sec === cat) || [];
  return <>
    <PullToRefresh isFetching={busy} onRefresh={() => { setBusy(true); load(); }}>
      {!q.trim() && <Now greet={greet} name={name} />}
      <Search value={q} onChange={(e) => setQ(e.target.value)} placeholder="Найти раздел или студию" />
      {hits ? (hits.length ? <CardGrid size="m">{hits.map(card)}</CardGrid> : <Placeholder title="Ничего не найдено">Измените запрос</Placeholder>) : <>
        <Dash data={data} extra={extra} />
        <Stories />
        <div className="mh-tabs"><Tabs mode="secondary"><HorizontalScroll>{CAT.map(([k, n]) => <TabsItem key={k} selected={cat === k} onClick={() => setCat(k)}>{n}</TabsItem>)}</HorizontalScroll></Tabs></div>
        <Group mode="plain" header={<Header indicator={all ? String(list.length) : ''}>{CAT.find(([k]) => k === cat)[1]}</Header>}>
          {err ? <Placeholder title="Нет данных" action={<Button onClick={load}>Повторить</Button>}>Список разделов не загрузился: {err}</Placeholder>
            : !all ? <CardGrid size="m">{[0, 1, 2, 3].map((i) => <Skeleton key={i} height={170} borderRadius={12} />)}</CardGrid>
              : <><CardGrid size="m">{list.slice(0, 8).map(card)}</CardGrid>{list.slice(8).map((p) => <SimpleCell key={p.id} multiline subtitle={p.group} onClick={() => go('#/p/' + p.id)} before={<Image size={44} borderRadius="m" src={pic(p.art)} alt="" />}>{p.title}</SimpleCell>)}</>}
        </Group>
      </>}
    </PullToRefresh>
    <ModalRoot activeModal={sheet ? 'p' : null} onClose={() => setSheet(null)}>
      <ModalPage id="p" header={<ModalPageHeader>{sheet?.title}</ModalPageHeader>}>
        {sheet ? <Div><img className="mh-big" src={pic(sheet.art)} alt="" /><p className="mh-sub">{sheet.group}</p><ButtonGroup mode="vertical" stretched><Button size="l" stretched onClick={() => { setSheet(null); go('#/p/' + sheet.id); }}>Открыть</Button><Button size="l" stretched mode="secondary" onClick={() => setSheet(null)}>Закрыть</Button></ButtonGroup></Div> : null}
      </ModalPage>
    </ModalRoot>
  </>;
}

const EMPTY = { recent: [], threads: 0, notes: 0, journal: 0, days: null, series: {} };
export function mountFeed(el, { data = EMPTY, extra = Promise.resolve({}), greet = 'Здравствуйте', name = 'Создатель' } = {}) {
  if (!document.getElementById('mh-css')) { const s = document.createElement('style'); s.id = 'mh-css'; s.textContent = vkuiCss + uplotCss + css; document.head.append(s); }
  const box = document.createElement('div'); box.className = 'nf mh vkui--vkBase--dark'; el.prepend(box);
  createRoot(box).render(<ConfigProvider colorScheme="dark" platform="android" locale="ru"><AdaptivityProvider sizeX="compact"><AppRoot mode="embedded" disableSettingVKUITokensOnDocument scroll="contain"><Home data={data} extra={extra} greet={greet} name={name} /></AppRoot></AdaptivityProvider></ConfigProvider>);
}
