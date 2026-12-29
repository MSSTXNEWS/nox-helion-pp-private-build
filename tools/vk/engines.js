/* NOX · настоящие движки вместо нарисованных заготовок. Всё готовое из vendor/ (MIT/BSD), грузится только на своей странице.
   Tabulator (таблицы) · Tiptap (документ) · ECharts (графики) · FullCalendar (расписание) · Konva (холст) · WaveSurfer (звук).
   Данные — только то, что человек ввёл сам (localStorage); пустое честно подписано. */
import { useEffect, useRef, useState, createElement as h } from 'react';

const V = (p) => new URL('../../vendor/' + p, import.meta.url).href;
const get = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const put = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* приватный режим или нет места */ } };
const once = {};
const script = (src) => (once[src] ??= new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => { delete once[src]; no(new Error(src)); }; document.head.append(s); }));
const css = (href) => { if (!document.querySelector(`link[href="${href}"]`)) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; document.head.append(l); } };

/* общий крючок: mount(узел) возвращает разборку */
function useEngine(mount, deps) {
  const ref = useRef(null), [err, setErr] = useState('');
  useEffect(() => { let off, dead = false; const el = ref.current;
    mount(el).then((f) => { if (dead) f?.(); else off = f; }).catch((e) => !dead && setErr(e.message));
    return () => { dead = true; off?.(); el.replaceChildren(); }; }, deps);
  return [ref, err];
}
const host = (cls, ref, err, extra) => h('div', { className: cls }, h('div', { ref, className: 'nx-eng' }), err ? h('p', { className: 'sk-nodata' }, 'Не загрузилось: ' + err) : null, extra);

export function Table({ id }) {
  const api = useRef(null), key = 'nox.table.' + id;
  const [ref, err] = useEngine(async (el) => {
    css(V('tabulator/tabulator_midnight.min.css'));
    const { TabulatorFull } = await import('../../vendor/tabulator/tabulator_esm.min.js');
    const col = (title, field, more) => ({ title, field, editor: 'input', headerFilter: 'input', headerFilterPlaceholder: 'фильтр', ...more });
    const t = new TabulatorFull(el, { data: get(key, []), layout: 'fitColumns', height: '100%', placeholder: 'Записей нет', movableColumns: true,
      columns: [col('Название', 'name', { widthGrow: 3 }), col('Статус', 'state', { editor: 'list', editorParams: { values: ['новое', 'в работе', 'готово'] } }), col('Заметка', 'note', { widthGrow: 2 }),
        { title: '', width: 44, hozAlign: 'center', headerSort: false, formatter: () => '×', cellClick: (_, c) => c.getRow().delete() }] });
    const save = () => put(key, t.getData()); t.on('dataChanged', save); t.on('rowDeleted', save); t.on('cellEdited', save);
    api.current = t; return () => { api.current = null; t.destroy(); };
  }, [key]);
  const btn = (t, f) => h('button', { type: 'button', onClick: f }, t);
  return host('nx-table', ref, err, h('div', { className: 'nx-bar' }, btn('+ Запись', () => api.current?.addRow({ name: '', state: 'новое' })), btn('Скачать CSV', () => api.current?.download('csv', id + '.csv'))));
}

export function Paper({ id }) {
  const ed = useRef(null), key = 'nox.doc.' + id, [, tick] = useState(0);
  const [ref, err] = useEngine(async (el) => {
    const { Editor, StarterKit, Placeholder, TaskList, TaskItem, Highlight } = await import('../../vendor/tiptap/tiptap.js');
    let t = 0;
    const e = new Editor({ element: el, extensions: [StarterKit, Placeholder.configure({ placeholder: 'Начните писать…' }), TaskList, TaskItem.configure({ nested: true }), Highlight], content: get(key, ''),
      editorProps: { attributes: { class: 'sk-paper', 'aria-label': 'Текст документа' } },
      onUpdate: () => { clearTimeout(t); t = setTimeout(() => put(key, e.getHTML()), 300); }, onTransaction: () => tick((n) => n + 1) });
    ed.current = e; return () => { clearTimeout(t); put(key, e.getHTML()); ed.current = null; e.destroy(); };
  }, [key]);
  const acts = [['Ж', 'bold', 'toggleBold'], ['К', 'italic', 'toggleItalic'], ['Заголовок', 'heading', 'toggleHeading', { level: 2 }], ['Список', 'bulletList', 'toggleBulletList'], ['Задачи', 'taskList', 'toggleTaskList'], ['Маркер', 'highlight', 'toggleHighlight']];
  return host('nx-doc', ref, err, h('div', { className: 'nx-bar' }, acts.map(([t, n, f, o]) => h('button', { key: n, type: 'button', 'aria-pressed': !!ed.current?.isActive(n), onClick: () => ed.current?.chain().focus()[f](o).run() }, t))));
}

const DAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
export function Chart() {
  const [ref, err] = useEngine(async (el) => {
    await script(V('echarts/echarts.min.js'));
    const c = window.echarts.init(el, null, { renderer: 'canvas' }), line = { lineStyle: { color: 'rgba(232,200,165,.16)' } };
    c.setOption({ grid: { left: 30, right: 8, top: 10, bottom: 22 }, tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: DAYS, axisLabel: { color: '#a8927c' }, axisLine: line },
      yAxis: { type: 'value', min: 0, max: 100, axisLabel: { color: '#a8927c' }, splitLine: line },
      series: [{ type: 'line', data: [], smooth: true }],
      graphic: { type: 'text', left: 'center', top: 'middle', style: { text: 'Нет данных', fill: '#c9b098', font: '13px sans-serif' } } });
    const ro = new ResizeObserver(() => c.resize()); ro.observe(el);
    return () => { ro.disconnect(); c.dispose(); };
  }, []);
  return host('nx-chart', ref, err);
}

export function Schedule({ id }) {
  const key = 'nox.cal.' + id;
  const [ref, err] = useEngine(async (el) => {
    await script(V('fullcalendar/index.global.min.js'));
    const c = new window.FullCalendar.Calendar(el, { initialView: 'listWeek', firstDay: 1, height: '100%', noEventsContent: 'Записей нет',
      headerToolbar: { left: 'prev,next', center: 'title', right: 'add' },
      customButtons: { add: { text: '+', hint: 'Добавить запись на сегодня', click: () => { const title = prompt('Что запланировать на сегодня?')?.trim(); if (!title) return; c.addEvent({ id: String(Date.now()), title, start: new Date(), allDay: true }); put(key, c.getEvents().map((e) => ({ id: e.id, title: e.title, start: e.startStr, allDay: true }))); } } },
      events: get(key, []) });
    c.setOption('locale', { code: 'ru', week: { dow: 1 } }); c.render();
    const ro = new ResizeObserver(() => c.updateSize()); ro.observe(el);
    return () => { ro.disconnect(); c.destroy(); };
  }, [key]);
  return host('nx-cal', ref, err);
}

/* холст: фон-кадр + слой рисунка; инструменты и ползунки берёт из панели студии */
export function Board({ id, art, tool, size, op, color, api, onCount }) {
  const live = useRef({}); live.current = { tool, size, op, color, onCount };
  const key = 'nox.board.' + id;
  const [ref, err] = useEngine(async (el) => {
    await script(V('konva/konva.min.js'));
    const K = window.Konva, W = 1600, H = 1000;
    const stage = new K.Stage({ container: el, width: 10, height: 10 }), bg = new K.Layer({ listening: false }), ink = new K.Layer();
    stage.add(bg, ink);
    const img = new Image(); img.onload = () => bg.add(new K.Image({ image: img, width: W, height: H })); img.src = art;
    const fit = () => { const k = Math.min(el.clientWidth / W, el.clientHeight / H) || 0.3; stage.size({ width: W * k, height: H * k }); stage.scale({ x: k, y: k }); };
    const ro = new ResizeObserver(fit); ro.observe(el); fit();
    const save = () => { put(key, ink.getChildren().map((n) => n.toObject())); live.current.onCount?.(ink.getChildren().length); };
    for (const o of get(key, [])) if (o.className !== 'Image') ink.add(K.Node.create(o));
    live.current.onCount?.(ink.getChildren().length);
    let line = null;
    const at = () => ink.getRelativePointerPosition();
    stage.on('pointerdown', () => {
      const s = live.current, p = at(); if (!p) return;
      if (s.tool === 1 || s.tool === 2) { line = new K.Line({ points: [p.x, p.y, p.x, p.y], stroke: s.color, strokeWidth: s.size, opacity: s.op / 100, lineCap: 'round', lineJoin: 'round', tension: .4, globalCompositeOperation: s.tool === 2 ? 'destination-out' : 'source-over' }); ink.add(line); }
      else if (s.tool === 3) { const text = prompt('Текст на холсте'); if (text) { ink.add(new K.Text({ x: p.x, y: p.y, text, fontSize: Math.max(18, s.size), fill: s.color, opacity: s.op / 100, draggable: true })); save(); } }
    });
    stage.on('pointermove', () => { if (!line) return; const p = at(); if (p) line.points(line.points().concat(p.x, p.y)); });
    const up = () => { if (line) { line = null; save(); } }; addEventListener('pointerup', up);
    ink.on('dragend', save);
    api.current = {
      undo: () => { const c = ink.getChildren(); c[c.length - 1]?.destroy(); save(); },
      clear: () => { ink.destroyChildren(); save(); },
      draggable: (on) => ink.getChildren().forEach((n) => n.draggable(on)),
      image: (file) => { const i = new Image(); i.onload = () => { const k = Math.min(1, 800 / i.width); ink.add(new K.Image({ image: i, x: 100, y: 100, width: i.width * k, height: i.height * k, draggable: true })); live.current.onCount?.(ink.getChildren().length); }; i.src = URL.createObjectURL(file); },
      png: () => { const a = document.createElement('a'); a.href = stage.toDataURL({ pixelRatio: 1 / stage.scaleX() }); a.download = id + '.png'; a.click(); },
    };
    return () => { removeEventListener('pointerup', up); ro.disconnect(); api.current = null; stage.destroy(); };
  }, [key, art]);
  useEffect(() => { api.current?.draggable(tool === 0); }, [tool]);
  return host('nx-board', ref, err);
}

/* звук: запись с микрофона и прослушивание; запись живёт до ухода со страницы */
export function Wave() {
  const api = useRef({}), [rec, setRec] = useState(false), [has, setHas] = useState(false), [msg, setMsg] = useState('');
  const [ref, err] = useEngine(async (el) => {
    const [{ default: WaveSurfer }, { default: Record }] = await Promise.all([import('../../vendor/wavesurfer/wavesurfer.esm.js'), import('../../vendor/wavesurfer/record.esm.js')]);
    const ws = WaveSurfer.create({ container: el, height: 90, waveColor: '#c78a4a', progressColor: '#ffd9a6', cursorColor: '#fff0dc', barWidth: 2, barGap: 1 });
    const r = ws.registerPlugin(Record.create({ scrollingWaveform: true }));
    r.on('record-end', (blob) => { ws.load(URL.createObjectURL(blob)); setHas(true); setRec(false); });
    api.current = { ws, r, open: (f) => { ws.load(URL.createObjectURL(f)); setHas(true); } };
    return () => { r.stopMic(); api.current = {}; ws.destroy(); };
  }, []);
  const toggle = async () => { const { r } = api.current; if (!r) return; if (rec) return r.stopRecording(); try { setMsg(''); await r.startRecording(); setRec(true); } catch { setMsg('Микрофон недоступен'); } };
  return host('nx-wave', ref, err, h('div', { className: 'nx-bar' },
    h('button', { type: 'button', onClick: toggle, 'aria-pressed': rec }, rec ? '■ Стоп' : '● Запись'),
    h('button', { type: 'button', disabled: !has, onClick: () => api.current.ws?.playPause() }, '▶ Слушать'),
    h('label', { className: 'nx-file' }, 'Открыть файл', h('input', { type: 'file', accept: 'audio/*', onChange: (e) => e.target.files[0] && api.current.open?.(e.target.files[0]) })),
    h('span', { className: 'sk-nodata' }, msg || (has ? '' : 'Записи нет'))));
}
