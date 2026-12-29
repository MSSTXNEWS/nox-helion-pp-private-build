/* NOX · Шаблоны и бренд-ассеты (3.4.3): резюме / карточка / пост 1080 + бренд-кит. Всё в браузере, без сервера.
   Готовое: PptxGenJS 4 (MIT, vendor/pptxgenjs) — PPTX с настоящими текстовыми блоками; qrcode-generator 2 (MIT, vendor/qrcode) — QR;
   PDF — системная печать браузера (вектор, шрифты встраивает браузер); PNG/SVG — рендер самого превью.
   Честно: переносы строк считаются здесь (canvas.measureText), шрифт в файлах — системный sans/serif/mono, не веб-шрифт NOX. */
import { ws as workspace } from '../kits/ws.js';
import { dropzone } from '../kits/dropzone.js';
import { studioSkin } from '../lib/studio-skin.js';
import { esc, loadScript, fmtBytes, toastUndo } from '../lib/db.js';
import { sfbSkin, holdBtn } from '../lib/sfb-skin.js';

export const BRAND_COLORS = { gold: '#E9B465', copper: '#F17C4D', glacier: '#BFAF92', ion: '#C8704E', amethyst: '#A996B4', platinum: '#E6E1D8' }; /* палитры V29.3; холодные приглушены — ТЗ: без неона cyan/blue */
export const FONTS = { sans: 'Segoe UI, Arial, Helvetica, sans-serif', serif: 'Georgia, Times New Roman, serif', mono: 'Consolas, Courier New, monospace' };
const PPT_FONT = { sans: 'Arial', serif: 'Georgia', mono: 'Courier New' };
const LS = { g: (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, s: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* нет хранилища */ } } };
const hexOk = (h) => /^#[0-9a-f]{6}$/i.test(h);
/* контраст WCAG 2: понимаем, какой цвет текста брать на фоне бренда */
export const lum = (h) => { const c = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((v) => (v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };
export const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
export const readable = (bg) => (contrast(bg, '#0b0d12') >= contrast(bg, '#ffffff') ? '#0b0d12' : '#ffffff');

const mctx = document.createElement('canvas').getContext('2d');
export function wrap(text, size, bold, family, maxW) {
  mctx.font = `${bold ? '700 ' : ''}${size}px ${family}`; const out = [];
  for (const para of String(text ?? '').split('\n')) { if (!para.trim()) { out.push(''); continue; } let cur = '';
    for (const w of para.split(/\s+/)) { const t = cur ? cur + ' ' + w : w; if (cur && mctx.measureText(t).width > maxW) { out.push(cur); cur = w; } else cur = t; } out.push(cur); }
  return out; }

/* Модель: items = rect | text(block: lines[]) | qr | img. Одно описание → SVG, PNG, PPTX, печать. */
export class Doc {
  constructor(w, h, brand) { this.w = w; this.h = h; this.b = brand; this.items = []; this.fam = FONTS[brand.font] || FONTS.sans; }
  rect(x, y, w, h, fill, r = 0) { this.items.push({ t: 'rect', x, y, w, h, fill, r }); }
  text(x, y, w, txt, { size = 16, bold = false, color = '#111', align = 'left', lh = 1.35, max = 99 } = {}) {
    let lines = wrap(txt, size, bold, this.fam, w); if (lines.length > max) { lines = lines.slice(0, max); lines[max - 1] = lines[max - 1].replace(/.{0,2}$/, '…'); }
    const step = Math.round(size * lh); if (lines.length) this.items.push({ t: 'text', x, y, w, h: step * lines.length, lines, size, bold, color, align, step }); return y + step * lines.length; }
  qr(x, y, s, data, fg, bg) { this.items.push({ t: 'qr', x, y, s, data, fg, bg }); }
  img(x, y, w, h, href) { if (href) this.items.push({ t: 'img', x, y, w, h, href }); }
}
const qrMods = (data) => { const q = window.qrcode(0, 'M'); q.addData(String(data).slice(0, 300), 'Byte'); q.make(); const n = q.getModuleCount(); return { n, at: (r, c) => q.isDark(r, c) }; };

/* ---------- шаблоны ---------- */
const TPL = {
  resume: { name: 'Резюме (A4)', w: 794, h: 1123, f: [['name', 'Имя', 'Анна Пример'], ['title', 'Должность', 'Продуктовый дизайнер'], ['email', 'E-mail', 'anna@example.com'], ['phone', 'Телефон', '+7 900 000-00-00'], ['city', 'Город', 'Москва'], ['about', 'О себе', 'Проектирую интерфейсы для сложных систем. Люблю данные, доступность и аккуратные детали.', 1], ['skills', 'Навыки (через запятую)', 'Figma, UX-исследования, дизайн-системы, HTML/CSS, A11y'], ['exp', 'Опыт (по строке на место)', '2022–н.в. · Дизайнер, Пример Лабс — дизайн-система, 40 компонентов\n2019–2022 · Дизайнер, Студия Икс — мобильные приложения для финтеха\n2017–2019 · Джуниор, Агентство Игрек — лендинги и айдентика', 1]],
    build(d, v) { const b = d.b, ink = '#14161c', mut = '#555b66', on = readable(b.color); d.rect(0, 0, d.w, 150, b.color); d.img(d.w - 130, 30, 90, 90, b.logo);
      d.text(48, 34, d.w - 200, v.name, { size: 38, bold: true, color: on, max: 1 }); d.text(48, 90, d.w - 200, v.title, { size: 20, color: on, max: 1 });
      d.rect(0, 150, 250, d.h - 150, '#f3f4f7'); let y = 180; const L = (k, t) => { y = d.text(28, y, 200, k, { size: 12, bold: true, color: mut }); y = d.text(28, y, 200, t, { size: 14, color: ink }) + 12; };
      L('E-MAIL', v.email); L('ТЕЛЕФОН', v.phone); L('ГОРОД', v.city); y = d.text(28, y + 6, 200, 'НАВЫКИ', { size: 12, bold: true, color: mut });
      for (const s of String(v.skills).split(',').map((x) => x.trim()).filter(Boolean).slice(0, 14)) { d.rect(28, y + 4, 8, 8, b.color, 4); y = d.text(44, y, 190, s, { size: 14, color: ink }) + 2; }
      let r = 180; r = d.text(282, r, 464, 'О СЕБЕ', { size: 13, bold: true, color: mut }); r = d.text(282, r, 464, v.about, { size: 15, color: ink }) + 22; r = d.text(282, r, 464, 'ОПЫТ', { size: 13, bold: true, color: mut });
      for (const l of String(v.exp).split('\n').filter((x) => x.trim()).slice(0, 10)) { d.rect(282, r + 7, 6, 6, b.color, 3); r = d.text(298, r, 448, l, { size: 15, color: ink }) + 8; }
      d.text(282, d.h - 48, 464, b.name + (b.tag ? ' · ' + b.tag : ''), { size: 11, color: mut, max: 1 }); } },
  card: { name: 'Карточка / визитка', w: 1050, h: 600, f: [['name', 'Имя', 'Анна Пример'], ['title', 'Должность', 'Продуктовый дизайнер'], ['email', 'E-mail', 'anna@example.com'], ['phone', 'Телефон', '+7 900 000-00-00'], ['url', 'Сайт (в QR)', 'https://example.com/anna']],
    build(d, v) { const b = d.b; d.rect(0, 0, d.w, d.h, '#0f1218'); d.rect(0, 0, 26, d.h, b.color); d.img(70, 56, 90, 90, b.logo);
      d.text(70, 200, 640, v.name, { size: 56, bold: true, color: '#ffffff', max: 1 }); d.text(70, 276, 640, v.title, { size: 28, color: b.color, max: 1 });
      d.text(70, 400, 640, v.email, { size: 26, color: '#d7dbe3', max: 1 }); d.text(70, 444, 640, v.phone, { size: 26, color: '#d7dbe3', max: 1 }); d.text(70, 520, 640, b.name + (b.tag ? ' · ' + b.tag : ''), { size: 18, color: '#8a93a3', max: 1 });
      d.rect(740, 270, 260, 260, '#ffffff', 14); d.qr(760, 290, 220, v.url, '#0b0d12', '#ffffff'); } },
  qr: { name: 'QR-код', w: 800, h: 900, f: [['data', 'Ссылка или текст (в QR)', 'https://example.com'], ['cap', 'Подпись', 'Наведите камеру', 1]],
    build(d, v) { const b = d.b, on = readable(b.color); d.rect(0, 0, d.w, d.h, '#ffffff'); d.rect(0, 0, d.w, 120, b.color); d.img(d.w - 110, 14, 92, 92, b.logo); d.text(40, 36, d.w - 180, b.name, { size: 40, bold: true, color: on, max: 1 }); d.rect(80, 190, 640, 640, '#ffffff', 18); d.qr(100, 210, 600, v.data, '#0b0d12', '#ffffff'); d.rect(80, 190, 640, 8, b.color, 4); d.text(60, 842, 680, v.cap, { size: 28, bold: true, color: '#14161c', align: 'center', max: 1 }); } },
  post: { name: 'Пост 1080×1080', w: 1080, h: 1080, f: [['head', 'Заголовок', 'Новая версия вышла'], ['sub', 'Подзаголовок', 'Быстрее, тише и без лишних запросов. Всё работает офлайн.', 1], ['cta', 'Призыв', 'Подробнее — по ссылке в профиле']],
    build(d, v) { const b = d.b, on = readable(b.color); d.rect(0, 0, d.w, d.h, '#0d1016'); d.rect(0, 0, d.w, 18, b.color); d.rect(80, 150, 12, 360, b.color, 6);
      let y = d.text(124, 140, 880, v.head, { size: 96, bold: true, color: '#ffffff', lh: 1.1, max: 4 }); y = d.text(124, y + 36, 860, v.sub, { size: 40, color: '#c8cdd8', max: 5 });
      d.rect(80, d.h - 250, 640, 96, b.color, 48); d.text(116, d.h - 250 + 26, 570, v.cta, { size: 34, bold: true, color: on, max: 1 }); d.img(d.w - 200, d.h - 200, 120, 120, b.logo);
      d.text(80, d.h - 100, 700, b.name + (b.tag ? ' · ' + b.tag : ''), { size: 26, color: '#8a93a3', max: 1 }); } }
};

/* ---------- рендер: SVG (источник для превью, SVG, PNG, печати) ---------- */
export function toSVG(d) {
  const p = [`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${d.w} ${d.h}" width="${d.w}" height="${d.h}" font-family="${esc(d.fam)}"><rect width="${d.w}" height="${d.h}" fill="#fff"/>`];
  for (const i of d.items) {
    if (i.t === 'rect') p.push(`<rect x="${i.x}" y="${i.y}" width="${i.w}" height="${i.h}" rx="${i.r}" fill="${i.fill}"/>`);
    else if (i.t === 'text') { const ax = i.align === 'center' ? i.x + i.w / 2 : i.align === 'right' ? i.x + i.w : i.x, an = i.align === 'center' ? 'middle' : i.align === 'right' ? 'end' : 'start';
      p.push(`<text fill="${i.color}" font-size="${i.size}" font-weight="${i.bold ? 700 : 400}" text-anchor="${an}">${i.lines.map((l, k) => `<tspan x="${ax}" y="${i.y + k * i.step + i.size * 1.0 + (i.step - i.size) / 2 - 2}">${esc(l)}</tspan>`).join('')}</text>`); }
    else if (i.t === 'img') p.push(`<image x="${i.x}" y="${i.y}" width="${i.w}" height="${i.h}" href="${esc(i.href)}" preserveAspectRatio="xMidYMid meet"/>`);
    else if (i.t === 'qr') { const q = qrMods(i.data), m = i.s / (q.n + 0); const cells = []; for (let r = 0; r < q.n; r++) for (let c = 0; c < q.n; c++) if (q.at(r, c)) cells.push(`M${(c * m).toFixed(2)} ${(r * m).toFixed(2)}h${m.toFixed(2)}v${m.toFixed(2)}h-${m.toFixed(2)}z`); p.push(`<g transform="translate(${i.x} ${i.y})"><rect width="${i.s}" height="${i.s}" fill="${i.bg}"/><path d="${cells.join('')}" fill="${i.fg}" shape-rendering="crispEdges"/></g>`); }
  } p.push('</svg>'); return p.join('');
}
const dl = (name, blob) => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 3000); };
export async function toPNG(svg, w, h, scale = 2) { const img = new Image(); img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg); await img.decode(); const c = document.createElement('canvas'); c.width = w * scale; c.height = h * scale; const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(img, 0, 0, c.width, c.height); return new Promise((ok) => c.toBlob(ok, 'image/png')); }
export async function toPPTX(d) {
  await loadScript('./vendor/pptxgenjs/pptxgen.bundle.js'); const P = new window.PptxGenJS(), I = (px) => px / 96, ff = PPT_FONT[d.b.font] || 'Arial';
  P.defineLayout({ name: 'NOX', width: I(d.w), height: I(d.h) }); P.layout = 'NOX'; P.title = 'NOX · ' + d.b.name; P.author = d.b.name; const s = P.addSlide(), hx = (c) => c.replace('#', '').toUpperCase();
  for (const i of d.items) {
    if (i.t === 'rect') s.addShape(i.r ? P.ShapeType.roundRect : P.ShapeType.rect, { x: I(i.x), y: I(i.y), w: I(i.w), h: I(i.h), fill: { color: hx(i.fill) }, line: { color: hx(i.fill), width: 0 }, ...(i.r ? { rectRadius: Math.min(I(i.r), I(Math.min(i.w, i.h)) / 2) } : {}) });
    else if (i.t === 'text') s.addText(i.lines.join('\n'), { x: I(i.x), y: I(i.y), w: I(i.w), h: I(i.h), fontFace: ff, fontSize: i.size * .75, bold: i.bold, color: hx(i.color), align: i.align, valign: 'top', margin: 0, wrap: false, lineSpacing: i.step * .75, fit: 'none' });
    else if (i.t === 'img') s.addImage({ data: i.href, x: I(i.x), y: I(i.y), w: I(i.w), h: I(i.h), sizing: { type: 'contain', w: I(i.w), h: I(i.h) } });
    else if (i.t === 'qr') { const q = qrMods(i.data), m = I(i.s) / q.n; s.addShape(P.ShapeType.rect, { x: I(i.x), y: I(i.y), w: I(i.s), h: I(i.s), fill: { color: hx(i.bg) }, line: { color: hx(i.bg), width: 0 } }); for (let r = 0; r < q.n; r++) for (let c = 0; c < q.n; c++) if (q.at(r, c)) s.addShape(P.ShapeType.rect, { x: I(i.x) + c * m, y: I(i.y) + r * m, w: m, h: m, fill: { color: hx(i.fg) }, line: { color: hx(i.fg), width: 0 } }); }
  }
  return P.write({ outputType: 'blob' });
}

async function mountTpl(el) { sfbSkin(el);
  
  await loadScript('./vendor/qrcode/qrcode.js'); await loadScript('./vendor/qrcode/qrcode_UTF8.js'); window.qrcode.stringToBytes = window.qrcode.stringToBytesFuncs['UTF-8'];
  let brand = { name: 'NOX', tag: '', color: BRAND_COLORS.gold, font: 'sans', logo: '', ...LS.g('nox.brand', {}) }; if (!hexOk(brand.color)) brand.color = BRAND_COLORS.gold;
  let tid = LS.g('nox.studio.tpl', 'resume'); if (!TPL[tid]) tid = 'resume'; const vals = LS.g('nox.studio.vals', {});
  const W = await workspace(el, { title: 'Шаблоны и бренд', sideW: '400px', sideTitle: 'Бренд и шаблон', badges: `<span class="sfb-loc">локально</span><nox-state status="LIVE" reason="сборка файлов локально в браузере; ничего не уходит на сервер" source="PptxGenJS 4 · qrcode-generator 2" compact></nox-state>`, side: `
   <section class="panel" aria-labelledby="stB"><h2 id="stB" style="font-size:17px">Бренд-кит</h2>
    <div class="wow-bar"><label class="dim" for="stBn">Название</label><input id="stBn" class="mono" maxlength="40" style="min-width:140px"><label class="dim" for="stBt">Слоган</label><input id="stBt" class="mono" maxlength="60" style="min-width:160px"></div>
    <div class="wow-bar" id="stBc" role="group" aria-label="Цвет бренда">${Object.entries(BRAND_COLORS).map(([k, c]) => `<button type="button" class="tile ctile" data-k="${k}" data-c="${c}" style="--ch:0;min-width:92px" aria-pressed="false"><span class="sw" style="background:${c}"></span><b>${k}</b></button>`).join('')}<label class="dim" for="stBx">свой</label><input id="stBx" type="color" aria-label="Свой цвет бренда"></div>
    <div class="wow-bar"><label class="dim" for="stBf">Шрифт</label><select id="stBf" class="mono"><option value="sans">Sans</option><option value="serif">Serif</option><option value="mono">Mono</option></select><label class="dim" for="stBl">Логотип (PNG/JPG/SVG ≤ 1 МБ)</label><input id="stBl" type="file" accept="image/png,image/jpeg,image/svg+xml"><wa-button id="stBr" size="s" appearance="outlined">Убрать логотип</wa-button></div>
    <p class="mono dim" id="stBk" role="status" aria-live="polite"></p>
    <div class="wow-bar"><wa-button id="stBe" size="s" appearance="outlined">Скачать бренд-кит .json</wa-button><label class="dim" for="stBi">Импорт</label><input id="stBi" type="file" accept="application/json"></div></section>
   <section class="panel" style="margin-top:14px" aria-labelledby="stT"><h2 id="stT" style="font-size:17px">Шаблон</h2>
    <div class="wow-bar" id="stTs" role="group" aria-label="Шаблоны">${Object.entries(TPL).map(([k, t]) => `<wa-button data-t="${k}" size="s" appearance="outlined">${t.name}</wa-button>`).join('')}</div>
    <div id="stF" style="display:grid;gap:8px;margin-top:8px"></div></section>`, canvas: `<section class="panel" aria-labelledby="stP"><h2 id="stP" style="font-size:17px">Превью <span class="dim mono" id="stSz"></span></h2><div id="stPv" style="max-width:100%;overflow:auto;background:#fff;border-radius:6px" role="img" aria-label="Превью шаблона"></div>
    <div class="wow-bar" style="margin-top:10px"><wa-button id="stXs" size="s" appearance="outlined">SVG</wa-button><wa-button id="stXp" size="s" appearance="outlined">PNG</wa-button><wa-button id="stXx" size="s" variant="brand">PPTX</wa-button><wa-button id="stXd" size="s" appearance="outlined">PDF (печать)</wa-button><wa-button id="stXz" size="s" appearance="outlined">ZIP: всё сразу</wa-button><wa-button id="stXc" size="s" appearance="outlined">tokens.css</wa-button><wa-button id="stRs" size="s" appearance="plain">Сбросить шаблон</wa-button>${holdBtn('Векторный PDF', 'векторный PDF-студио со встраиванием веб-шрифтов не подключён; PDF = печать браузера')}</div><p class="mono dim" id="stM" role="status" aria-live="polite"></p></section>
    <section class="panel" style="margin-top:14px"><nox-state status="HOLD" reason="векторный PDF-студио с собственным встраиванием веб-шрифтов NOX и серверный рендер — не подключены; PDF = печать браузера" source="inventory 3.4.3" compact></nox-state></section>` });
  const $ = (s) => el.querySelector(s), ac = new AbortController(), on = (n, e, f) => n.addEventListener(e, f, { signal: ac.signal }), msg = (t) => ($('#stM').textContent = t); let cur = null;
  const vOf = () => Object.fromEntries(TPL[tid].f.map(([k, , d]) => [k, (vals[tid] || {})[k] ?? d]));
  const kit = () => { const on_ = readable(brand.color); $('#stBk').textContent = `контраст текста на цвете бренда: ${contrast(brand.color, on_).toFixed(1)}:1 (${on_ === '#ffffff' ? 'белый' : 'тёмный'} текст) · ${contrast(brand.color, '#0f1218').toFixed(1)}:1 цвет на тёмном фоне${contrast(brand.color, '#0f1218') < 4.5 ? ' — НИЖЕ 4.5:1 (WCAG AA)' : ''}`; };
  const paint = () => { const t = TPL[tid], d = new Doc(t.w, t.h, brand); try { t.build(d, vOf()); } catch (e) { msg('FAIL сборка: ' + e.message); return; } cur = d; const svg = toSVG(d); $('#stPv').innerHTML = svg.replace(/width="\d+" height="\d+" font-family/, `style="display:block;margin:0 auto;width:min(100%,${Math.min(t.w, 760)}px);height:auto;aspect-ratio:${t.w}/${t.h}" font-family`); $('#stSz').textContent = `${t.w}×${t.h}`; };
  const fields = () => { $('#stF').innerHTML = TPL[tid].f.map(([k, l, d, ml]) => `<label class="dim" for="sf_${k}">${l}</label>${ml ? `<textarea id="sf_${k}" data-k="${k}" rows="3" maxlength="800" class="mono"></textarea>` : `<input id="sf_${k}" data-k="${k}" maxlength="120" class="mono">`}`).join(''); const v = vOf(); el.querySelectorAll('#stF [data-k]').forEach((n) => (n.value = v[n.dataset.k])); };
  const sync = () => { $('#stBn').value = brand.name; $('#stBt').value = brand.tag; $('#stBf').value = brand.font; $('#stBx').value = brand.color; el.querySelectorAll('#stBc [data-k]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.c.toLowerCase() === brand.color.toLowerCase()))); el.querySelectorAll('#stTs [data-t]').forEach((b) => b.setAttribute('variant', b.dataset.t === tid ? 'brand' : 'neutral')); kit(); };
  const save = () => { LS.s('nox.brand', brand); LS.s('nox.studio.vals', vals); LS.s('nox.studio.tpl', tid); }; const all = () => { sync(); fields(); paint(); save(); };
  on($('#stBn'), 'input', (e) => { brand.name = e.target.value || 'NOX'; paint(); save(); }); on($('#stBt'), 'input', (e) => { brand.tag = e.target.value; paint(); save(); });
  on($('#stBf'), 'change', (e) => { brand.font = e.target.value; paint(); save(); }); on($('#stBx'), 'input', (e) => { brand.color = e.target.value; sync(); paint(); save(); });
  on($('#stBc'), 'click', (e) => { const b = e.target.closest('[data-c]'); if (b) { brand.color = b.dataset.c; sync(); paint(); save(); } });
  dropzone($('#stBl').closest('.wow-bar'), { input: $('#stBl'), accept: 'image/png,image/jpeg,image/svg+xml', multiple: false, label: 'Перетащите логотип или нажмите', hint: 'PNG · JPG · SVG, до 1 МБ', before: $('#stBl').closest('.wow-bar'), sig: ac.signal });
  dropzone($('#stBi').closest('.wow-bar'), { input: $('#stBi'), accept: '.json,application/json', multiple: false, label: 'Перетащите бренд-кит .json или нажмите', before: $('#stBi').closest('.wow-bar'), sig: ac.signal });
  on($('#stBl'), 'change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; if (f.size > 1048576) return msg('логотип больше 1 МБ — отклонён'); if (!/^image\/(png|jpeg|svg\+xml)$/.test(f.type)) return msg('формат не поддержан'); brand.logo = await new Promise((ok) => { const r = new FileReader(); r.onload = () => ok(r.result); r.readAsDataURL(f); }); msg('логотип загружен (' + fmtBytes(f.size) + ')'); paint(); save(); });
  on($('#stBr'), 'click', () => { brand.logo = ''; paint(); save(); });
  on($('#stBe'), 'click', () => dl('nox-brand-kit.json', new Blob([JSON.stringify({ nox_brand: 1, ...brand }, null, 1)], { type: 'application/json' })));
  on($('#stBi'), 'change', async (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; try { const j = JSON.parse(await f.text()); if (j.nox_brand !== 1 || !hexOk(j.color) || !FONTS[j.font]) throw new Error('не бренд-кит NOX'); if (typeof j.logo === 'string' && j.logo && !/^data:image\/(png|jpeg|svg\+xml);base64,/.test(j.logo)) throw new Error('логотип: недопустимый формат'); const { NoxConsent } = await import('../components/nox-consent.js'); const r = await NoxConsent.ask({ category: 'other', title: 'Заменить бренд-кит?', preview: `Файл: ${f.name}\nНазвание: ${String(j.name || 'NOX').slice(0, 40)}\nЦвет: ${j.color}\nШрифт: ${j.font}\nЛоготип: ${j.logo ? 'есть' : 'нет'}\nТекущий бренд будет заменён.` }); if (!r?.confirmed) return msg('импорт отменён'); const old = { ...brand }; brand = { name: String(j.name || 'NOX').slice(0, 40), tag: String(j.tag || '').slice(0, 60), color: j.color, font: j.font, logo: j.logo || '' }; all(); msg('бренд-кит импортирован'); toastUndo('Бренд-кит заменён.', () => { brand = old; all(); }); } catch (er) { msg('FAIL импорт: ' + er.message); } });
  on($('#stTs'), 'click', (e) => { const b = e.target.closest('[data-t]'); if (b) { tid = b.dataset.t; all(); } });
  on($('#stF'), 'input', (e) => { const k = e.target.dataset.k; if (!k) return; (vals[tid] ||= {})[k] = e.target.value; paint(); save(); });
  const base = () => `nox-${tid}`;
  on($('#stXs'), 'click', () => { dl(base() + '.svg', new Blob([toSVG(cur)], { type: 'image/svg+xml' })); msg('SVG сохранён'); });
  on($('#stXp'), 'click', async () => { try { const b = await toPNG(toSVG(cur), cur.w, cur.h, 2); dl(base() + '.png', b); msg('PNG ' + cur.w * 2 + '×' + cur.h * 2 + ', ' + fmtBytes(b.size)); } catch (e) { msg('FAIL PNG: ' + e.message); } });
  on($('#stXx'), 'click', async () => { msg('сборка PPTX…'); try { const b = await toPPTX(cur); dl(base() + '.pptx', b); msg('PPTX ' + fmtBytes(b.size) + ' · текст редактируется, переносы строк зафиксированы'); } catch (e) { msg('FAIL PPTX: ' + e.message); } });
  on($('#stXd'), 'click', () => { let r = document.getElementById('noxPrint'); r?.remove(); r = document.createElement('div'); r.id = 'noxPrint'; r.innerHTML = toSVG(cur).replace(/width="\d+" height="\d+" font-family/, 'style="width:100%;height:auto" font-family'); const st = document.createElement('style'); st.id = 'noxPrintCss'; st.textContent = `@page{size:${cur.w}px ${cur.h}px;margin:0}@media screen{#noxPrint{display:none}}@media print{body>*:not(#noxPrint){display:none!important}#noxPrint{display:block;position:static}#noxPrint svg{width:${cur.w}px;height:${cur.h}px}}`; document.body.append(r, st); const done = () => { r.remove(); st.remove(); removeEventListener('afterprint', done); }; addEventListener('afterprint', done); msg('откройте «Сохранить как PDF» в окне печати'); setTimeout(() => print(), 50); });
  on($('#stXz'), 'click', async () => { try { msg('сборка ZIP…'); await loadScript('./vendor/jszip/jszip.min.js'); const z = new window.JSZip(), svg = toSVG(cur); z.file(base() + '.svg', svg); z.file(base() + '.png', await toPNG(svg, cur.w, cur.h, 2)); z.file(base() + '.pptx', await toPPTX(cur)); z.file('brand-kit.json', JSON.stringify({ nox_brand: 1, ...brand }, null, 1)); const b = await z.generateAsync({ type: 'blob' }); dl(base() + '-pack.zip', b); msg('ZIP: SVG + PNG + PPTX + бренд-кит, ' + fmtBytes(b.size)); } catch (e) { msg('FAIL ZIP: ' + e.message); } });
  on($('#stXc'), 'click', () => { const c = brand.color, on_ = readable(c); dl('brand-tokens.css', new Blob([`:root {\n  --brand-name: "${brand.name.replace(/"/g, '')}";\n  --brand: ${c};\n  --brand-on: ${on_};\n  --brand-font: ${FONTS[brand.font]};\n${Object.entries(BRAND_COLORS).map(([k, v]) => `  --nox-${k}: ${v};`).join('\n')}\n}\n`.replace(/\\n/g, '\n')], { type: 'text/css' })); msg('tokens.css сохранён'); });
  on($('#stRs'), 'click', () => { const old = JSON.stringify(vals[tid] || {}); delete vals[tid]; all(); toastUndo('Поля шаблона сброшены.', () => { vals[tid] = JSON.parse(old); all(); }); });
  all();
  return () => { ac.abort(); document.getElementById('noxPrint')?.remove(); document.getElementById('noxPrintCss')?.remove(); };
}

/* «Дизайн» = три вкладки: Шаблоны и бренд (выше) · Свободный холст · Из текста (design-extra.js, D-A g1) */
export async function mount(el) {
  const tabs = [['tpl', 'Шаблоны и бренд'], ['cv', 'Свободный холст'], ['tx', 'Из текста']]; let cur = null, tab = 'tpl', seq = 0;
  el.innerHTML = `<div style="display:flex;flex-direction:column;height:100%;min-height:0"><wa-tab-group id="dgTabs" class="dg-tabs" active="tpl" aria-label="Дизайн">${tabs.map(([k, n]) => `<wa-tab slot="nav" panel="${k}" data-dt="${k}">${n}</wa-tab>`).join('')}</wa-tab-group><div id="dgH" style="flex:1;min-height:0;overflow:auto"></div></div>`;
  const host = el.querySelector('#dgH');
  async function go(t) { const my = ++seq; tab = t; cur?.(); cur = null; host.replaceChildren(); const h = document.createElement('div'); h.style.cssText = 'height:100%;padding:' + (t === 'tpl' ? '0' : '12px'); host.append(h);
    const g = el.querySelector('#dgTabs'); if (g && g.active !== t) g.show?.(t);
    const c = t === 'tpl' ? await mountTpl(h) : t === 'cv' ? await (await import('../studios/design-extra.js')).canvasTab(h) : (await import('../studios/design-extra.js')).textTab(h); if (my !== seq) { c?.(); return; } cur = c; }
  const ac = new AbortController(); el.addEventListener('wa-tab-show', (e) => { const n = e.detail?.name; if (n && n !== tab) go(n); }, { signal: ac.signal }); document.addEventListener('nox:design-tab', (e) => go(e.detail), { signal: ac.signal });
  await go('tpl'); return () => { ac.abort(); seq++; cur?.(); };
}
