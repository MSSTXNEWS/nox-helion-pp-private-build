/* NOX · костяк всех страниц реестра на готовом VKUI (официальный набор ВК, MIT) по референсам владельца.
   Карта = библиотека Steam/Xbox (ref07–11); мобильный вид = ВКонтакте; студия = Photoshop/n8n (ref21, ref23); пульт = HUD (ref14, ref30, ref31);
   кино = эскизы NOX HELION: затмение, золотая кромка, стекло. Сборка: npm run build в tools/vk. */
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { flushSync } from 'react-dom';
import { ReactFlow, Background, Controls, Handle, Position, addEdge, useNodesState, useEdgesState } from '@xyflow/react';
import flowCss from '@xyflow/react/dist/style.css';
import { AdaptivityProvider, ConfigProvider, AppRoot, Button, ButtonGroup, IconButton, Search, HorizontalScroll, Tabs, TabsItem, Card, Header, SimpleCell, Tappable, WriteBar, Accordion, Footnote } from '@vkontakte/vkui';
import { Icon28HomeOutline, Icon24ChevronLeft, Icon24ChevronRight, Icon24DeleteOutline, Icon24Filter, Icon24MusicOutline, Icon24PenOutline, Icon24PictureOutline, Icon24PlayCircle, Icon24Square4Outline, Icon24TextOutline, Icon28ArticleOutline, Icon28BrainOutline, Icon28BriefcaseOutline, Icon28EducationOutline, Icon28GameOutline, Icon28GlobeOutline, Icon28MessagesOutline, Icon28MoneyWadOutline, Icon28PaletteOutline, Icon28SettingsOutline, Icon28StatisticsOutline } from '@vkontakte/icons';
const I = { Icon28HomeOutline, Icon24ChevronLeft, Icon24ChevronRight, Icon24DeleteOutline, Icon24Filter, Icon24MusicOutline, Icon24PenOutline, Icon24PictureOutline, Icon24PlayCircle, Icon24Square4Outline, Icon24TextOutline, Icon28ArticleOutline, Icon28BrainOutline, Icon28BriefcaseOutline, Icon28EducationOutline, Icon28GameOutline, Icon28GlobeOutline, Icon28MessagesOutline, Icon28MoneyWadOutline, Icon28PaletteOutline, Icon28SettingsOutline, Icon28StatisticsOutline };
import vkuiCss from '@vkontakte/vkui/dist/vkui.css';
import noxCss from './skel.css';
import { Table, Paper, Chart, Schedule, Board, Wave } from './engines.js';

const SEC = { work: ['Работа', 'Icon28BriefcaseOutline'], mind: ['Интеллект', 'Icon28BrainOutline'], know: ['Знания и память', 'Icon28ArticleOutline'], study: ['Обучение и эволюция', 'Icon28EducationOutline'], fun: ['Развлечения', 'Icon28GameOutline'], people: ['Люди и общение', 'Icon28MessagesOutline'], create: ['Творчество', 'Icon28PaletteOutline'], biz: ['Бизнес', 'Icon28MoneyWadOutline'], world: ['Мир', 'Icon28GlobeOutline'], pc: ['ПК и NOX', 'Icon28SettingsOutline'] };
const Ico = ({ n, ...p }) => { const C = I[n] || I.Icon28StatisticsOutline; return <C aria-hidden="true" {...p} />; };
const href = (p) => '#/p/' + encodeURIComponent(p.id);
const pic = (a) => new URL(`../../vendor/pics/${a}.webp`, import.meta.url).href;
const hash = (s) => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);
const go = (h) => { location.hash = h; };
const RECENT = 'nox.skel.recent';
const recent = () => { try { return JSON.parse(localStorage.getItem(RECENT)) || []; } catch { return []; } };
const remember = (id) => { try { localStorage.setItem(RECENT, JSON.stringify([id, ...recent().filter((x) => x !== id)].slice(0, 12))); } catch { /* приватный режим */ } };

/* живая плитка: у каждой свой период и фаза (правило владельца «у каждого своё движение») */
const vars = (p) => { const h = hash(p.id); return { '--img': `url('${pic(p.pic)}')`, '--t': `${13 + (h % 11)}s`, '--d': `-${h % 17}s`, '--x': `${h % 100}%` }; };
const Tile = ({ p, size = '', ...rest }) => (
  <Tappable Component="a" href={href(p)} className={`sk-t ${size}${p.open ? ' ok' : ''}`} activeMode="nx-press" hoverMode="nx-hover" style={vars(p)} {...rest}>
    <span className="sk-cap"><b>{p.title}</b><small>{p.group}</small></span>
  </Tappable>);
/* обложка витрины (ref08, ref10, ref11): квадрат, подпись под ним */
const Cover = ({ p, ...rest }) => (
  <a className="sk-cv" href={href(p)} style={vars(p)} data-nav="" {...rest}>
    <span className="sk-art"><em>{p.title}</em></span><b>{p.title}</b><small>{p.group}</small>
  </a>);
const Shelf = ({ id, title, items, more }) => !items.length ? null : (
  <section className="sk-sh" id={id}>
    <Header size="l" indicator={String(items.length)} after={more ? <Button mode="tertiary" size="m" href={more} after={<Ico n="Icon24ChevronRight" />}>Показать все</Button> : null}>{title}</Header>
    <HorizontalScroll arrowSize="m" getScrollToLeft={(i) => i - 600} getScrollToRight={(i) => i + 600}><div className="sk-row">{items.slice(0, 18).map((p) => <Cover key={p.id} p={p} />)}</div></HorizontalScroll>
  </section>);
/* меню разделов как в магазине: строка вкладок с подчёркиванием, прилипает при прокрутке */
const Stories = ({ sec }) => (
  <nav className="sk-menu" aria-label="Разделы">
    {[['', ['Все']], ...Object.entries(SEC)].map(([k, [t]]) => <a key={k} href={k ? '#/map/' + k : '#/map'} aria-current={(sec || '') === k ? 'page' : undefined}>{t}</a>)}
    <a href="apps/bridge/index.html">Мостик</a>
  </nav>);
const Hero = ({ art, slim, children }) => (
  <header className={`sk-hero-h${slim ? ' slim' : ''}`} style={{ '--img': `url('${pic(art)}')` }}>
    <div className="sk-hero-in">{children}</div>
  </header>);

/* ---- приборы: формы без выдуманных чисел ---- */
const Panel = ({ title, cls = '', children }) => <Card mode="shadow" className={`sk-z ${cls}`} data-zone={title}><h3>{title}</h3>{children}</Card>;
const NoData = ({ text = 'Нет данных' }) => <p className="sk-nodata">{text}</p>;
const Slots = ({ n, text }) => <div className="sk-slots">{Array.from({ length: n }, (_, i) => <i key={i} />)}<NoData text={text} /></div>;
const Ring = ({ label }) => <div className="sk-ring"><svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="46" /><circle className="a" cx="50" cy="50" r="46" /><circle className="b" cx="50" cy="50" r="38" /><circle className="c" cx="50" cy="50" r="30" /></svg><b>{label}</b></div>;
const Flat = () => <svg className="sk-spark" viewBox="0 0 120 36" preserveAspectRatio="none" aria-hidden="true"><path d="M0 28H120" /></svg>;
const Gauges = ({ items }) => <div className="sk-gauges">{items.map((t) => <div key={t}><span>{t}</span><b>—</b><i /></div>)}</div>;
/* ИИ: все поля и кнопки идут в каскад через общий адаптер src/ai.js (/api/turn); ответ или честная ошибка — под полем */
const aiLib = () => import(new URL('../ai.js', import.meta.url).href);
const askAi = (out, msg) => aiLib().then((ai) => ai.answer(out, msg)).catch(() => { out.hidden = false; out.dataset.state = 'err'; out.textContent = 'Нет ответа: модуль ИИ не загрузился'; });
const Ask = ({ text, title, api, context }) => {
  const [v, setV] = useState(''), out = useRef(null);
  const send = (cmd) => {
    const t = v.trim(), c = context?.() || '';
    if (!t && !c) { out.current.hidden = false; out.current.dataset.state = 'err'; out.current.textContent = 'Сначала напишите текст.'; return; }
    askAi(out.current, [title ? 'Страница «' + title + '».' : '', cmd ? cmd + ':' : '', t, c].filter(Boolean).join('\n'));
  };
  if (api) api.current = send;
  return <div className="sk-ask"><WriteBar value={v} onChange={(e) => setV(e.target.value)} placeholder={text} aria-label={text} onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } }} after={<Button size="s" mode="primary" onClick={() => send()}>Спросить</Button>} /><div ref={out} className="nx-ans" aria-live="polite" hidden /></div>;
};
const Mini = ({ cls = '', title }) => <Panel title="Чат NOX" cls={'chat ' + cls}><Ask text="Команда для этой страницы…" title={title} /></Panel>;
function ChatMid({ p }) {
  const api = useRef(null);
  return <div className="mid">
    <Screen title="Резонанс" art={p.pic}><NoData text="Ответ NOX появится под полем ввода" /></Screen>
    <Ribbon />
    <div className="sk-cmds">{['Резюме', 'Перевод', 'План', 'Проверка', 'Варианты'].map((t) => <button key={t} type="button" onClick={() => api.current?.(t)}>{t}</button>)}</div>
    <Ask text="Напишите NOX…" title={p.title} api={api} />
  </div>;
}
function Trio({ p }) {
  const [src, setSrc] = useState(''), [to, setTo] = useState('английский'), out = useRef(null);
  const run = (what) => { if (!src.trim()) { out.current.dataset.state = 'err'; out.current.textContent = 'Сначала введите оригинал.'; return; }
    const cmd = { 'Перевести': 'Переведи на ' + to + ' язык, верни только перевод', 'Проверить': 'Проверь текст и перечисли ошибки с исправлениями', 'Короче': 'Сократи текст, сохранив смысл', 'Официально': 'Перепиши текст в официальном стиле' }[what];
    askAi(out.current, cmd + ':\n' + src); };
  return <>
    <div className="col lc"><Panel title="Глоссарий"><Slots n={6} /></Panel><Panel title="Языки"><label className="sk-sel">Перевести на <select value={to} onChange={(e) => setTo(e.target.value)}>{['английский', 'испанский', 'русский'].map((l) => <option key={l}>{l}</option>)}</select></label></Panel></div>
    <div className="mid">
      <Screen title="Перевод" art={p.pic}><div className="sk-split"><textarea placeholder="Оригинал" aria-label="Оригинал" value={src} onChange={(e) => setSrc(e.target.value)} /><div ref={out} className="nx-ans" aria-label="Перевод" aria-live="polite">Перевод появится здесь</div></div></Screen>
      <Ribbon />
      <Ask text="Что исправить…" title={p.title} context={() => (src.trim() ? 'Оригинал:\n' + src + '\nОтвет:\n' + (out.current.dataset.state === 'ok' ? out.current.textContent : '') : '')} />
    </div>
    <div className="col rc"><Panel title="Команды">{['Перевести', 'Проверить', 'Короче', 'Официально'].map((t) => <Button key={t} mode="secondary" size="m" stretched onClick={() => run(t)}>{t}</Button>)}</Panel></div></>;
}
const Paint = ({ art, sm }) => <div className={`sk-canvas${sm ? ' sm' : ''}`} style={{ '--img': `url('${pic(art)}')` }} />;
const TOOLS = [['Выбор', 'Icon24Square4Outline'], ['Кисть', 'Icon24PenOutline'], ['Ластик', 'Icon24DeleteOutline'], ['Текст', 'Icon24TextOutline'], ['Картинка', 'Icon24PictureOutline'], ['Отменить', 'Icon24Filter'], ['Очистить', 'Icon24DeleteOutline'], ['Сохранить PNG', 'Icon24PlayCircle']];

/* студия (ref21, ref24): инструменты слева, параметры сверху, холст, плавающая панель, док справа */
function Studio({ p }) {
  const [tool, setTool] = useState(1), [size, setSize] = useState(12), [op, setOp] = useState(100);
  const [color, setColor] = useState('#e8a45a'), [count, setCount] = useState(0), board = useRef(null), file = useRef(null);
  const sound = p.art === 'music' || p.art === 'voice';
  const pick = (i) => { setTool(i); if (i === 4) file.current?.click(); if (i === 5) board.current?.undo(); if (i === 6 && confirm('Стереть весь рисунок?')) board.current?.clear(); if (i === 7) board.current?.png(); if (i > 4) setTool(1); };
  const [float, setFloat] = useState(() => innerWidth > 1100), [pos, setPos] = useState({ x: 18, y: 46 }), [tab, setTab] = useState(0);
  const drag = (e) => { if (e.target.closest('button')) return; const sx = e.clientX - pos.x, sy = e.clientY - pos.y, el = e.currentTarget.parentElement, box = el.parentElement; el.parentElement.setPointerCapture?.(e.pointerId);
    const move = (ev) => setPos({ x: Math.max(0, Math.min(ev.clientX - sx, box.clientWidth - el.offsetWidth)), y: Math.max(0, Math.min(ev.clientY - sy, box.clientHeight - 40)) });
    const up = () => { removeEventListener('pointermove', move); removeEventListener('pointerup', up); }; addEventListener('pointermove', move); addEventListener('pointerup', up); };
  const slider = (t, v, set, max, unit) => <label>{t}<input type="range" min="1" max={max} value={v} onChange={(e) => set(+e.target.value)} /><output>{v}{unit}</output></label>;
  return <>
    <div className="sk-opts">
      <div className="sk-params"><b><Ico n={TOOLS[tool][1]} />{TOOLS[tool][0]}</b>{slider('Размер', size, setSize, 200, ' px')}{slider('Непрозрачность', op, setOp, 100, '%')}<label>Цвет<input type="color" value={color} onChange={(e) => setColor(e.target.value)} /></label><input ref={file} type="file" accept="image/*" hidden onChange={(e) => { if (e.target.files[0]) board.current?.image(e.target.files[0]); e.target.value = ''; setTool(0); }} /><button type="button" aria-pressed={float} onClick={() => setFloat((f) => !f)}>Панель кисти</button></div>
    </div>
    <div className="vbar">{TOOLS.map(([t, ic], i) => <IconButton key={t} label={t} title={t} aria-pressed={tool === i} onClick={() => pick(i)}><Ico n={ic} /></IconButton>)}</div>
    <section className="center sk-work" data-zone="Полотно">
      <div className="sk-doctab">Без имени · заготовка · {p.id}</div>
      <div className="sk-board"><Board id={p.id} art={pic(p.pic)} tool={tool} size={size} op={op} color={color} api={board} onCount={setCount} /></div>
      {float ? <div className="sk-float" style={{ left: pos.x, top: pos.y }}>
        <header onPointerDown={drag}>Кисть<button type="button" aria-label="Свернуть панель кисти" onClick={() => setFloat(false)}>×</button></header>
        <div className="sk-dab"><i style={{ width: Math.min(size, 90), height: Math.min(size, 90), opacity: op / 100 }} /></div>
        <div className="sk-presets">{[8, 16, 32, 48, 80, 120].map((n) => <button key={n} type="button" aria-pressed={size === n} onClick={() => setSize(n)}><i style={{ width: 4 + n / 6, height: 4 + n / 6 }} />{n}</button>)}</div>
      </div> : null}
    </section>
    <div className="right">
      <div className="sk-dock"><div role="tablist">{['Свойства', 'История'].map((t, i) => <button key={t} type="button" role="tab" aria-selected={tab === i} onClick={() => setTab(i)}>{t}</button>)}</div>{tab === 0 ? <p className="sk-sel">Холст 1600 × 1000 · объектов: {count}</p> : <NoData text="Действий ещё нет" />}</div>
      <Panel title="Слои" cls="layers">{['Рисунок', 'Фон'].map((t) => <SimpleCell key={t} before={<i className="sk-thumb" style={{ '--img': `url('${pic(p.pic)}')` }} />}>{t}</SimpleCell>)}</Panel>
      <Mini title={p.title} />
    </div>
    <div className="bottom sk-strip" data-zone="Лента и версии">{sound ? <Wave /> : <NoData text="Версий нет" />}</div>
  </>;
}

/* узлы (ref23): готовый React Flow (MIT) — перетаскивание, соединение, масштаб; схема сохраняется в браузере */
const N = ({ data }) => <div className={`sk-n ${data.kind || ''}`}>
  {data.kind === 'sub' ? <Handle type="source" position={Position.Top} id="up" /> : data.kind !== 'start' ? <Handle type="target" position={Position.Left} /> : null}
  <span><Ico n={data.icon} />{data.kind === 'agent' ? <b>{data.label}</b> : null}</span>
  {data.kind !== 'agent' ? <small>{data.label}</small> : null}
  {data.kind !== 'sub' ? <Handle type="source" position={Position.Right} /> : null}
  {data.kind === 'agent' ? <Handle type="target" position={Position.Bottom} id="sub" /> : null}
</div>;
const NT = { nx: N };
const node = (id, x, y, label, icon, kind) => ({ id, type: 'nx', position: { x, y }, data: { label, icon, kind } });
const link = (source, target) => ({ id: source + '-' + target, source, target });
const sub = (source) => ({ id: source + '-a', source, sourceHandle: 'up', target: 'agent', targetHandle: 'sub', className: 'dash' });
const FLOW = {
  nodes: [node('start', 0, 120, 'Старт', 'Icon24PlayCircle', 'start'), node('if', 150, 120, 'Ветвление', 'Icon24Filter'), node('file', 300, 20, 'Файл', 'Icon24PictureOutline'), node('text', 300, 220, 'Текст', 'Icon24TextOutline'), node('agent', 470, 120, 'Агент NOX', 'Icon28BrainOutline', 'agent'), node('out', 760, 120, 'Ответ', 'Icon28MessagesOutline'),
    node('model', 420, 330, 'Модель', 'Icon28BrainOutline', 'sub'), node('mem', 540, 350, 'Память', 'Icon28ArticleOutline', 'sub'), node('tool', 660, 330, 'Инструмент', 'Icon28SettingsOutline', 'sub')],
  edges: [link('start', 'if'), link('if', 'file'), link('if', 'text'), link('file', 'agent'), link('text', 'agent'), link('agent', 'out'), sub('model'), sub('mem'), sub('tool')],
};
function NodeStudio({ p }) {
  const key = 'nox.flow.' + p.id;
  const saved = useMemo(() => { try { const v = JSON.parse(localStorage.getItem(key)); return Array.isArray(v?.nodes) && Array.isArray(v?.edges) ? v : FLOW; } catch { return FLOW; } }, [key]);
  const [nodes, setNodes, onNodes] = useNodesState(saved.nodes), [edges, setEdges, onEdges] = useEdgesState(saved.edges);
  const [tab, setTab] = useState(0), [sel, setSel] = useState(null);
  useEffect(() => { const t = setTimeout(() => { try { localStorage.setItem(key, JSON.stringify({ nodes: nodes.map(({ id, type, position, data }) => ({ id, type, position, data })), edges })); } catch { /* приватный режим */ } }, 300); return () => clearTimeout(t); }, [key, nodes, edges]);
  const add = () => setNodes((a) => [...a, node('n' + Date.now(), 120 + (a.length % 5) * 60, 40, 'Новый узел', 'Icon28SettingsOutline')]);
  const reset = () => { setNodes(FLOW.nodes); setEdges(FLOW.edges); };
  return <>
    <Panel title="Проекты" cls="left"><div className="sk-projrow" aria-current="true">{p.title}</div><NoData text="Других проектов нет" /><button type="button" className="sk-link" onClick={reset}>Сбросить схему</button></Panel>
    <section className="center sk-flow" data-zone="Схема узлов">
      <div className="sk-flowtabs" role="tablist">{['Редактор', 'Запуски'].map((t, i) => <button key={t} type="button" role="tab" aria-selected={tab === i} onClick={() => setTab(i)}>{t}</button>)}</div>
      <button type="button" className="sk-add" onClick={add} aria-label="Добавить узел" title="Добавить узел">+</button>
      {tab === 0 ? <ReactFlow nodes={nodes} edges={edges} nodeTypes={NT} onNodesChange={onNodes} onEdgesChange={onEdges} onConnect={(c) => setEdges((e) => addEdge({ ...c, className: c.sourceHandle === 'up' ? 'dash' : undefined }, e))} onSelectionChange={({ nodes: n }) => setSel(n[0]?.data.label || null)} colorMode="dark" fitView fitViewOptions={{ padding: .18, maxZoom: 1.25 }} zoomOnScroll={false} preventScrolling={false} proOptions={{ hideAttribution: false }}><Background gap={18} size={1} /><Controls orientation="horizontal" showInteractive={false} /></ReactFlow> : <NoData text="Запусков ещё не было" />}
    </section>
    <div className="right"><Panel title="Параметры узла"><p className="sk-sel">{sel || 'Узел не выбран'}</p><Gauges items={['Вход', 'Выход']} /></Panel><Mini title={p.title} /></div>
  </>;
}

/* чат и перевод (ref22): узкие колонки данных, большой «живой экран» по центру, под ним лента */
const Screen = ({ title, art, children }) => <section className="sk-screenbox" data-zone={title}><header><b>{title}</b><span>живой экран</span></header><div className="sk-live" style={{ '--img': `url('${pic(art)}')` }}>{children}</div></section>;
const Ribbon = () => <div className="sk-ribbon" aria-hidden="true"><i /></div>;

/* страница = целая готовая сборка из apps/ (не наша сетка): выбор по разделу и типу страницы */
const appFor = (p) => {
  const own = { 'k-pg05': 'player', 'k-pg03': 'consilium', 'k-s-tr': 'translate', 'k-pg20': 'dash', 'LIVE-05': 'diary' }[p.id];
  if (own) return own;
  if (p.art === 'video') return 'player';
  if (p.layout === 'dash') return 'dash';
  if (p.layout === 'chat' || p.layout === 'trio' || p.layout === 'hub') return null;
  if (p.art === 'code') return 'code';
  const by = { music: 'audio', voice: 'voice', board: 'whiteboard', notes: 'notes', projects: 'kanban', dispatcher: 'calendar' }[p.art];
  if (by) return by;
  if (p.layout === 'table') return 'sheets';
  if (p.layout === 'doc') return 'docs';
  return { photo: 'photo', studio: 'sitebuilder', studios: 'photo', home: 'presentations', writer: 'docs', docs: 'docs', legal: 'docs', research: 'docs', memory: 'diagrams' }[p.art] || null;
};
const APPNAME = { dash: 'Tabler', code: 'Monaco', voice: 'AudioMass', audio: 'BeepBox', whiteboard: 'Excalidraw', notes: 'EasyMDE', kanban: 'jKanban', calendar: 'FullCalendar', sheets: 'x-spreadsheet', docs: 'Tiptap', photo: 'miniPaint', sitebuilder: 'GrapesJS', presentations: 'Презентации', diagrams: 'Mermaid' };

function Layout({ p, rest }) {
  const metric = (t, i) => <Panel key={t} title={t} cls={'m m' + i}><b className="sk-num">—</b><Footnote>нет данных</Footnote><Flat /></Panel>;
  switch (p.layout) {
    case 'studio': return p.art === 'code' ? <NodeStudio key={p.id} p={p} /> : <Studio key={p.id} p={p} />;
    case 'chat': return <>
      <div className="col lc"><Panel title="Диалоги"><Slots n={5} /></Panel><Panel title="Связь"><Gauges items={['Модель', 'Память']} /></Panel></div>
      <ChatMid key={p.id} p={p} />
      <div className="col rc"><Panel title="Заготовки и советник"><Slots n={4} /></Panel><Panel title="Виджеты"><Ring label="—" /><NoData /></Panel></div></>;
    case 'trio': return <Trio key={p.id} p={p} />;
    case 'dash': return <>
      {['Состояние', 'Нагрузка', 'Очередь', 'События'].map(metric)}
      <Panel title="Расписание" cls="sched"><Schedule key={p.id} id={p.id} /></Panel>
      <section className="sk-z hero" data-zone="Центр" style={{ '--img': `url('${pic(p.pic)}')` }}><h3>Центр</h3><Ring label="NOX" /><NoData text="Нет данных для карты показателей" /></section>
      <Panel title="Эффективность" cls="ringp"><Ring label="—" /><Gauges items={['Выполнено', 'В срок']} /></Panel>
      <Panel title="Оповещения" cls="alerts"><Slots n={3} text="Оповещений нет" /></Panel>
      <Panel title="Распределение" cls="a1"><Ring label="—" /></Panel>
      <Panel title="Динамика за неделю" cls="a2"><Chart /></Panel>
      <Mini cls="a3" title={p.title} /></>;
    case 'table': return <>
      <Panel title="Коллекции" cls="left"><Slots n={6} /></Panel>
      <Panel title="Записи" cls="center"><Table key={p.id} id={p.id} /></Panel>
      <div className="right"><Panel title="Карточка записи"><Ring label="—" /><Gauges items={['Поле', 'Статус']} /></Panel><Mini title={p.title} /></div></>;
    case 'doc': return <>
      <div className="sk-z sk-dochead" data-zone="Сводка документа"><div><h2>{p.title}</h2><p>Документ · заготовка</p></div><div className="sk-figs">{['Слов', 'Разделов', 'Источников', 'Версий'].map((t) => <span key={t}><b>—</b><small>{t}</small></span>)}</div></div>
      <Panel title="Оглавление" cls="d1"><Slots n={5} /></Panel>
      <Panel title="Документ" cls="paper"><Paper key={p.id} id={p.id} /></Panel>
      <Panel title="Структура" cls="d2"><Ring label="—" /><Gauges items={['Готовность', 'Проверено']} /></Panel>
      <Panel title="Источники" cls="d3"><Slots n={3} text="Источников нет" /></Panel>
      <Panel title="Обложка" cls="d4"><Paint art={p.pic} sm /></Panel>
      <Panel title="Правки по дням" cls="d5"><Chart /></Panel>
      <Mini cls="d6" title={p.title} /></>;
    default: return <div className="sk-mosaic">{rest.slice(0, 11).map((x, i) => <Tile key={x.id} p={x} size={i === 0 ? 'xl' : i % 5 === 1 ? 'w' : ''} />)}</div>;
  }
}

/* «Продолжить»: только настоящая история — открытые здесь страницы и маршруты из истории приложения (nox.recent) */
const history_ = (all) => {
  let app = []; try { app = JSON.parse(localStorage.getItem('nox.recent')) || []; } catch { /* нет истории */ }
  const ids = [...recent(), ...app.map((r) => all.find((p) => p.open === '#/' + r.id)?.id)];
  return [...new Set(ids)].map((id) => all.find((p) => p.id === id)).filter((p) => p && p.id !== 'home');
};
const Clock = () => { const [t, set] = useState(() => new Date()); useEffect(() => { const i = setInterval(() => set(new Date()), 10000); return () => clearInterval(i); }, []); return <time>{t.toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' })}</time>; };
/* стрелки по обложкам и плиткам, «/» — поиск */
function useKeys(ref) {
  useEffect(() => {
    const key = (e) => {
      const root = ref.current; if (!root || e.ctrlKey || e.metaKey || e.altKey) return;
      const a = document.activeElement, typing = a?.matches?.('input,textarea,[contenteditable=true]');
      if (e.key === '/' && !typing) { e.preventDefault(); root.querySelector('input')?.focus(); return; }
      const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
      if (!d || typing || !root.contains(a) || !a.matches('[data-nav]')) return;
      const c = a.getBoundingClientRect(), cx = c.x + c.width / 2, cy = c.y + c.height / 2;
      const best = [...root.querySelectorAll('[data-nav]')].filter((el) => el !== a).map((el) => { const r = el.getBoundingClientRect(), dx = r.x + r.width / 2 - cx, dy = r.y + r.height / 2 - cy; return { el, along: dx * d[0] + dy * d[1], off: Math.abs(dx * d[1]) + Math.abs(dy * d[0]) }; }).filter((x) => x.along > 8).sort((x, y) => x.along + x.off * 2 - (y.along + y.off * 2))[0];
      if (best) { e.preventDefault(); best.el.focus(); best.el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
    };
    addEventListener('keydown', key); return () => removeEventListener('keydown', key);
  }, [ref]);
}

function MapView({ all, sec }) {
  const [q, setQ] = useState(''), box = useRef(null);
  useKeys(box);
  const list = sec ? all.filter((p) => p.sec === sec) : all;
  const back = history_(all).slice(0, 6);
  const [bgArt, setBg] = useState(back[0]?.pic || 'home');
  const groups = sec ? [...new Set(list.map((p) => p.group))].map((g) => [g, list.filter((p) => p.group === g)]) : Object.entries(SEC).map(([k, [t]]) => [t, all.filter((p) => p.sec === k), '#/map/' + k]);
  const lead = list.filter((p) => p.open && !p.unnamed && p.id !== 'home' && p.id !== 'k-pg01');
  const t = q.trim().toLowerCase(), hit = t ? list.filter((p) => (p.title + ' ' + p.id).toLowerCase().includes(t)) : [];
  const search = <Search value={q} onChange={(e) => setQ(e.target.value)} placeholder="Найти страницу" aria-label="Найти страницу" noPadding />;
  const found = <><Footnote>Найдено: {hit.length}</Footnote><div className="sk-grid">{hit.slice(0, 120).map((p) => <Tile key={p.id} p={p} />)}</div></>;
  const nav = { 'data-nav': '' };
  if (!sec) return <div className="sk-wrap" ref={box}>
    <section className="sk-home" style={{ '--img': `url('${pic(bgArt)}')` }}>
      <div className="sk-bar"><div><h1>Все страницы</h1><p>Страниц: {list.length}</p></div>{search}<Clock /></div>
      {t ? <div className="sk-found">{found}</div> : <>
        <h2>Продолжить</h2>
        {back.length ? <div className="sk-jump">{back.map((p) => <Cover key={p.id} p={p} onFocus={() => setBg(p.pic)} onMouseEnter={() => setBg(p.pic)} />)}</div> : <div className="sk-jump empty"><p><b>Нет данных</b>Откройте любую страницу — она появится здесь.</p></div>}
        <div className="sk-feature">
          <a className="sk-sq a" href="#/map/work" {...nav}><Ico n="Icon28BriefcaseOutline" /><b>Раздел «Работа»</b></a>
          <a className="sk-sq b" href="#/map/create" {...nav}><Ico n="Icon28PaletteOutline" /><b>Творчество</b></a>
          {lead.slice(0, 3).map((p, i) => <Tile key={p.id} p={p} size={'f' + i} {...nav} onFocus={() => setBg(p.pic)} />)}
        </div>
        <div className="sk-hints"><span><kbd>/</kbd>Поиск</span><span><kbd>←↑↓→</kbd>Выбор</span><span><kbd>Enter</kbd>Открыть</span></div>
      </>}
    </section>
    <Stories sec={sec} />
    {groups.map(([g, items, more]) => <Shelf key={g} title={g} items={items} more={more} />)}
  </div>;
  const jump = (i) => document.getElementById('sk-g' + i)?.scrollIntoView({ block: 'start' });
  return <div className="sk-wrap" ref={box}>
    <div className="sk-bar store"><div><h1>{SEC[sec][0]}</h1><p>Страниц: {list.length}</p></div>{search}</div>
    <Stories sec={sec} />
    {t ? found : <>
      <div className="sk-banners">{lead.slice(0, 2).map((p, i) => <Tile key={p.id} p={p} size={'ban' + i} {...nav} />)}</div>
      <div className="sk-picks">
        {groups.slice(0, 4).map(([g], i) => <button key={g} type="button" className="sk-chip" onClick={() => jump(i)} {...nav}><Ico n={SEC[sec][1]} />{g}</button>)}
        {lead.slice(2, 5).map((p) => <Tile key={p.id} p={p} {...nav} />)}
      </div>
      <Shelf title="Выбор для вас" items={[...back.filter((p) => p.sec === sec), ...lead.slice(5)].filter((p, i, a) => a.indexOf(p) === i).slice(0, 14)} />
      {groups.map(([g, items], i) => <Shelf key={g} id={'sk-g' + i} title={g} items={items} />)}
      <Header size="l" indicator={String(list.length)}>Весь раздел</Header><div className="sk-grid">{list.map((p) => <Tile key={p.id} p={p} />)}</div>
    </>}
  </div>;
}

function PageView({ all, p }) {
  // свой рабочий маршрут — сразу туда; общий на несколько страниц — остаётся собственный экран с кнопкой
  useEffect(() => { remember(p.id); if (p.title === 'название в коде не найдено') location.replace('#/studios'); else if (p.open && (p.open === '#/' + p.id || all.filter((x) => x.open === p.open).length === 1)) location.replace(p.open); }, [p.id]);
  const near = useMemo(() => all.filter((x) => x.sec === p.sec), [all, p.sec]);
  const i = near.indexOf(p), prev = near[(i - 1 + near.length) % near.length], next = near[(i + 1) % near.length], rest = [...near.slice(i + 1), ...near.slice(0, i)];
  const app = p.layout !== 'hub', kind = p.layout === 'studio' && p.art === 'code' ? 'node' : p.layout;
  return <>
    <div className={app ? `sk-screen sk-screen-${kind}` : 'sk-full'}>
    <Hero art={p.pic} slim={app}>
      <nav className="sk-crumbs" aria-label="Путь"><a href="#/home">Главная</a> / <a href="#/map">Все страницы</a> / <a href={'#/map/' + p.sec}>{SEC[p.sec][0]}</a></nav>
      <h1>{p.title}</h1><p>{p.group}{p.unnamed ? ' · названия нет в каноне' : ''}</p>
      <ButtonGroup mode="horizontal" gap="s" className="sk-btns">
        {p.open ? <Button size="l" mode="primary" href={p.open} className="sk-main" before={<Ico n="Icon24PlayCircle" />}>Открыть рабочее</Button> : <Button size="l" mode="secondary" disabled>Рабочего экрана нет</Button>}
        <Button size="l" mode="secondary" href={href(prev)} before={<Ico n="Icon24ChevronLeft" />} aria-label={'Предыдущая: ' + prev.title}>Назад</Button>
        <Button size="l" mode="secondary" href={href(next)} after={<Ico n="Icon24ChevronRight" />} aria-label={'Следующая: ' + next.title}>Дальше</Button>
      </ButtonGroup>
    </Hero>
    {appFor(p) ? <iframe key={p.id} className="sk-app" title={p.title + ' — ' + APPNAME[appFor(p)]} src={new URL(`../../apps/${appFor(p)}/index.html?t=${encodeURIComponent(p.title)}`, import.meta.url).href} /> : <div className={`sk-l sk-${kind}`}><Layout p={p} rest={rest} /></div>}
    </div>
    <Spec id={p.id} />
    <Shelf title="Рядом в разделе" items={rest} more={'#/map/' + p.sec} />
    <Card mode="outline" className="sk-z sk-info"><h3>Из чего собирать</h3><Footnote>Движки: {p.engine || 'не назначены'}</Footnote><Footnote>Шаблоны: {p.template || 'не назначены'}</Footnote></Card>
  </>;
}

const Shell = ({ children }) => (
  <ConfigProvider colorScheme="dark" platform="android" locale="ru"><AdaptivityProvider hasPointer={matchMedia('(pointer:fine)').matches}><AppRoot mode="embedded" disableSettingVKUITokensOnDocument scroll="contain"><div className="sk vkui--vkBase--dark">{children}</div></AppRoot></AdaptivityProvider></ConfigProvider>);

/* образец, требование ТЗ и готовая сборка для этой страницы (data/refmap.json); миниатюры референсов лежат только локально */
let refs;
function Spec({ id }) {
  const [r, set] = useState(null), [shown, setShown] = useState(true);
  useEffect(() => { let on = true; (refs ??= fetch('./data/refmap.json').then((x) => (x.ok ? x.json() : {})).catch(() => ({}))).then((m) => on && set(m[id] || null)); return () => { on = false; }; }, [id]);
  if (!r) return null;
  const name = String(r.ref || '').replace(/\.[a-z]+$/i, ''), safe = (u) => /^https:\/\//.test(u || '');
  return <Card mode="outline" className="sk-z sk-info sk-spec"><h3>Образец и сборка</h3>
    {name && shown ? <img src={new URL(`../../vendor/local/ref/${name}.webp`, import.meta.url).href} alt={'Референс ' + name} loading="lazy" onError={() => setShown(false)} /> : null}
    <div><Footnote>Референс: {r.ref || 'нет'}</Footnote><Footnote>ТЗ: {r.tz}</Footnote><Footnote>Готовое: {r.ready}</Footnote>{safe(r.web) ? <Button mode="tertiary" size="m" href={r.web} target="_blank" rel="noreferrer noopener">Пример из интернета</Button> : null}</div></Card>;
}
/* все 27 кадров из vendor/pics: кадр выбирается по id страницы, соседние по порядку списка всегда разные */
const PICS = ['bridge', 'throne', 'spire', 'wall', 'rings', 'forge', 'dispatcher', 'consilium', 'memory', 'research', 'projects', 'legal', 'training', 'translate', 'voice', 'chat', 'studios', 'home', 'docs', 'code', 'photo', 'writer', 'video', 'music', 'notes', 'board', 'studio'];
const picFor =(id, prev = -1) => { let i = hash(id) % PICS.length; if (i === prev) i = (i + 1) % PICS.length; return i; };
let cache;
const load = () => (cache ??= fetch('./data/sitemap.json').then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then((d) => { let prev = -1; return d.map((p) => { const i = picFor(p.id, prev); prev = i; return { ...p, pic: PICS[i] }; }); }).catch((e) => { cache = undefined; throw e; }));
function styles() { if (document.getElementById('sk-css')) return; const s = document.createElement('style'); s.id = 'sk-css'; s.textContent = vkuiCss + flowCss + noxCss; document.head.append(s); }

export async function mount(el, { route }) {
  styles();
  const root = createRoot(el), render = (node) => flushSync(() => root.render(<Shell>{node}</Shell>));
  const done = () => { queueMicrotask(() => root.unmount()); };
  let all; try { all = await load(); } catch (e) { render(<p>Карта страниц не загрузилась: {e.message}. <a href="#/home">На главную</a></p>); return done; }
  const part = location.hash.replace(/^#\/?/, '').split('?')[0].split('/').slice(1).join('/'); let arg = '';
  try { arg = decodeURIComponent(part); } catch { arg = part; }
  if (route.id === 'map') { render(<MapView all={all} sec={SEC[arg] ? arg : ''} />); return done; }
  const p = all.find((x) => x.id === arg);
  if (!p) { render(<><h1>Страницы «{arg}» нет в реестре</h1><Button size="l" href="#/map">Все страницы</Button></>); return done; }
  render(<PageView all={all} p={p} />); document.title = p.title + ' · NOX HELION';
  return done;
}
