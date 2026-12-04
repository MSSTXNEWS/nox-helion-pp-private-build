# -*- coding: utf-8 -*-
"""NOX deck_builder: «NOX собирает презентацию» из УДЕРЖАННОГО контекста диалога (dialog_ctx: сводка, ходы, закреплённые условия, источники).
Шаги: структура (план слайдов) -> контент по слайдам (параллельно) -> визуалы (график/таблица только при реальных числах) -> выходы:
  deck.md (Marp), index.html (reveal.js, если vendor найден; иначе встроенный плеер), deck.json (модель), deck.pptx (python-pptx, если установлен).
Модель не вернула валидный JSON -> детерминированный план из сводки (честно помечено). Числа не выдумываются: график строится только из значений, пришедших со слайдом.
Весь текст экранируется; JS из модели не исполняется. stdlib (+ опционально python-pptx)."""
import html, json, os, re, shutil, threading, time, uuid
import concurrent.futures as cf

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"

def _cfg():
    try:
        import answer_style; return answer_style.cfg().get("deck") or {}
    except Exception: return {}

def _ask(msgs, max_tokens=900, temp=0.3, timeout=120):
    from common import ask
    return ask("body", msgs, max_tokens=max_tokens, temp=temp, timeout=timeout)

def _json_of(txt):
    """Достаёт JSON-объект из ответа модели (даже в ```json или с мусором вокруг). -> dict | None."""
    if not txt: return None
    t = re.sub(r"(?is)<think>.*?</think>", "", txt)
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", t, re.S) or re.search(r"(\{.*\})", t, re.S)
    if not m: return None
    try: return json.loads(m.group(1))
    except Exception:
        try: return json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(1)))
        except Exception: return None

# ───────────── материалы из контекста ─────────────
def materials(sid):
    import dialog_ctx
    s = dialog_ctx.snapshot(sid)
    parts = []
    if s["summary"]: parts.append("СВОДКА ДИАЛОГА:\n" + s["summary"])
    if s["pins"]: parts.append("УСЛОВИЯ ПОЛЬЗОВАТЕЛЯ:\n" + "\n".join("- " + p for p in s["pins"]))
    if s["turns"]:
        parts.append("ПОСЛЕДНИЕ РЕПЛИКИ:\n" + "\n\n".join("Пользователь: %s\nNOX: %s" % (t["q"], t["a"]) for t in s["turns"][-6:]))
    if s["sources"]:
        parts.append("ИСТОЧНИКИ:\n" + "\n".join("[%d] %s — %s" % (i + 1, x.get("title", ""), x.get("url", "")) for i, x in enumerate(s["sources"][:20])))
    return {"text": "\n\n".join(parts), "snapshot": s}

def _clip(t, n): t = (t or "").strip(); return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"

# ───────────── план ─────────────
def _fallback_outline(mat, topic, n):
    s = mat["snapshot"]; title = _clip(re.sub(r"(?i)^(сделай|собери|создай|подготовь|сгенерируй|построй|оформи)\s+(мне\s+)?презентаци[юя]\s*(по|на тему|про|из)?\s*", "", topic or "").strip() or "Презентация", 70)
    lines = [l.strip("- ").strip() for l in (s["summary"] or "").split("\n") if l.strip()]
    if not lines:
        lines = [re.split(r"(?<=[.!?])\s", t["a"], 1)[0] for t in s["turns"]]
    slides = [{"title": title, "kind": "title", "message": "", "needs": ""}]
    for l in lines[:max(1, n - 2)]:
        slides.append({"title": _clip(l, 70), "kind": "bullets", "message": l, "needs": l})
    if s["sources"]: slides.append({"title": "Источники", "kind": "sources", "message": "", "needs": ""})
    return {"title": title, "subtitle": time.strftime("%d.%m.%Y"), "slides": slides}

def make_outline(mat, topic, n, audience=None, ask_fn=None):
    c = _cfg(); ask_fn = ask_fn or _ask
    p = c.get("outline_instruction", "Верни JSON плана презентации.")
    u = "ТЕМА/ЗАПРОС: %s\nЧИСЛО СЛАЙДОВ: около %d\n%s\n\nМАТЕРИАЛЫ:\n%s" % (topic, n, ("АУДИТОРИЯ: " + audience) if audience else "", mat["text"][:9000])
    try: d = _json_of(ask_fn([{"role": "system", "content": p}, {"role": "user", "content": u}], 1400, 0.3, 150))
    except Exception: d = None
    ok = isinstance(d, dict) and isinstance(d.get("slides"), list) and len(d["slides"]) >= 3 and all(isinstance(x, dict) and x.get("title") for x in d["slides"])
    if not ok: return _fallback_outline(mat, topic, n), "fallback"
    lo, hi = c.get("min_slides", 5), c.get("max_slides", 14)
    sl = [{"title": _clip(str(x.get("title")), 90), "kind": x.get("kind") if x.get("kind") in ("title", "bullets", "compare", "chart", "steps", "quote", "sources") else "bullets",
           "message": _clip(str(x.get("message", "")), 300), "needs": _clip(str(x.get("needs", "")), 300)} for x in d["slides"]][:hi]
    if sl[0]["kind"] != "title": sl.insert(0, {"title": _clip(str(d.get("title") or topic), 90), "kind": "title", "message": "", "needs": ""})
    if mat["snapshot"]["sources"] and not any(x["kind"] == "sources" for x in sl): sl.append({"title": "Источники", "kind": "sources", "message": "", "needs": ""})
    return {"title": _clip(str(d.get("title") or sl[0]["title"]), 90), "subtitle": _clip(str(d.get("subtitle") or ""), 120), "slides": sl[:hi]}, "model"

# ───────────── слайды ─────────────
def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) < 1e15
def _sanitize_slide(d, base, nsrc):
    out = {"title": _clip(str(d.get("title") or base["title"]), 90), "bullets": [], "notes": _clip(str(d.get("notes") or ""), 800), "chart": None, "table": None, "citations": []}
    for b in d.get("bullets") or []:
        if isinstance(b, str) and b.strip(): out["bullets"].append(_clip(b.strip(), 160))
    out["bullets"] = out["bullets"][:6]
    ch = d.get("chart")
    if isinstance(ch, dict) and ch.get("type") in ("bar", "line", "pie") and isinstance(ch.get("labels"), list) and isinstance(ch.get("values"), list):
        labs = [str(x)[:30] for x in ch["labels"]]; vals = ch["values"]
        if len(labs) == len(vals) and 2 <= len(vals) <= 24 and all(_num(v) for v in vals) and (ch["type"] != "pie" or all(v >= 0 for v in vals)):
            out["chart"] = {"type": ch["type"], "title": _clip(str(ch.get("title") or ""), 80), "labels": labs, "values": vals, "unit": _clip(str(ch.get("unit") or ""), 12)}
    tb = d.get("table")
    if isinstance(tb, dict) and isinstance(tb.get("head"), list) and isinstance(tb.get("rows"), list) and tb["rows"]:
        w = len(tb["head"])
        rows = [[_clip(str(c), 60) for c in r][:w] for r in tb["rows"][:8] if isinstance(r, list) and len(r) >= w]
        if 1 <= w <= 5 and rows: out["table"] = {"head": [_clip(str(h), 40) for h in tb["head"]], "rows": rows}
    out["citations"] = [int(x) for x in (d.get("citations") or []) if isinstance(x, (int, float)) and 1 <= int(x) <= nsrc][:5]
    return out

def make_slide(base, mat, ask_fn=None):
    c = _cfg(); ask_fn = ask_fn or _ask; nsrc = len(mat["snapshot"]["sources"])
    u = "СЛАЙД: %s\nТИП: %s\nГЛАВНАЯ МЫСЛЬ: %s\nНУЖНО: %s\n\nМАТЕРИАЛЫ:\n%s" % (base["title"], base["kind"], base["message"], base["needs"], mat["text"][:7000])
    try: d = _json_of(ask_fn([{"role": "system", "content": c.get("slide_instruction", "Верни JSON слайда.")}, {"role": "user", "content": u}], 700, 0.3, 120))
    except Exception: d = None
    if isinstance(d, dict) and (d.get("bullets") or d.get("chart") or d.get("table")):
        s = _sanitize_slide(d, base, nsrc); s["source"] = "model"
    else:
        s = {"title": base["title"], "bullets": [_clip(base["message"] or base["needs"], 160)] if (base["message"] or base["needs"]) else [], "notes": "", "chart": None, "table": None, "citations": [], "source": "fallback"}
    s["kind"] = base["kind"]
    return s

# ───────────── рендер ─────────────
def _esc(t): return html.escape(str(t), quote=True)
def svg_chart(ch, w=640, h=300):
    """Встроенный SVG-график (bar/line/pie) без JS и вендоров. Значения только из ch."""
    vals, labs = ch["values"], ch["labels"]; pal = ["#4f8cff", "#34c38f", "#f5a524", "#e5484d", "#8e6cef", "#2bb6c4", "#c9774a", "#7a8699"]
    t = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' role='img' aria-label='%s' style='max-width:100%%;height:auto'>" % (w, h, _esc(ch.get("title") or "график"))
    if ch["type"] == "pie":
        import math
        tot = sum(vals) or 1; a0 = -math.pi / 2; cx, cy, r = 150, h / 2, min(110, h / 2 - 10)
        for i, v in enumerate(vals):
            a1 = a0 + 2 * math.pi * v / tot; lg = 1 if a1 - a0 > math.pi else 0
            if len(vals) == 1: t += "<circle cx='%d' cy='%d' r='%d' fill='%s'/>" % (cx, cy, r, pal[0])
            else: t += "<path d='M%.1f %.1f L%.1f %.1f A%d %d 0 %d 1 %.1f %.1f Z' fill='%s'/>" % (cx, cy, cx + r * math.cos(a0), cy + r * math.sin(a0), r, r, lg, cx + r * math.cos(a1), cy + r * math.sin(a1), pal[i % len(pal)])
            a0 = a1
        for i, (l, v) in enumerate(zip(labs, vals)):
            t += "<rect x='300' y='%d' width='12' height='12' fill='%s'/><text x='320' y='%d' font-size='14' fill='currentColor'>%s — %s%s (%.0f%%)</text>" % (30 + i * 22, pal[i % len(pal)], 41 + i * 22, _esc(l), _esc(v), _esc(ch.get("unit", "")), 100 * v / tot)
        return t + "</svg>"
    mx, mn = max(vals + [0]), min(vals + [0]); rng = (mx - mn) or 1; L, B, T = 50, h - 40, 20; pw, ph = w - L - 20, B - T
    y = lambda v: B - (v - mn) / rng * ph
    t += "<line x1='%d' y1='%d' x2='%d' y2='%d' stroke='currentColor' opacity='.4'/>" % (L, y(0), w - 20, y(0))
    n = len(vals); step = pw / n
    if ch["type"] == "bar":
        for i, v in enumerate(vals):
            x = L + i * step + step * 0.15; bw = step * 0.7; yy = min(y(v), y(0)); hh = abs(y(v) - y(0))
            t += "<rect x='%.1f' y='%.1f' width='%.1f' height='%.1f' fill='%s'/><text x='%.1f' y='%.1f' font-size='12' text-anchor='middle' fill='currentColor'>%s</text>" % (x, yy, bw, hh, pal[0], x + bw / 2, yy - 4, _esc(v))
    else:
        pts = " ".join("%.1f,%.1f" % (L + i * step + step / 2, y(v)) for i, v in enumerate(vals))
        t += "<polyline points='%s' fill='none' stroke='%s' stroke-width='3'/>" % (pts, pal[0])
        for i, v in enumerate(vals): t += "<circle cx='%.1f' cy='%.1f' r='4' fill='%s'/><text x='%.1f' y='%.1f' font-size='12' text-anchor='middle' fill='currentColor'>%s</text>" % (L + i * step + step / 2, y(v), pal[0], L + i * step + step / 2, y(v) - 8, _esc(v))
    for i, l in enumerate(labs): t += "<text x='%.1f' y='%d' font-size='12' text-anchor='middle' fill='currentColor'>%s</text>" % (L + i * step + step / 2, h - 18, _esc(l[:14]))
    if ch.get("unit"): t += "<text x='4' y='14' font-size='12' fill='currentColor'>%s</text>" % _esc(ch["unit"])
    return t + "</svg>"

def echarts_block(ch):
    o = {"title": {"text": ch.get("title", "")}, "tooltip": {}}
    if ch["type"] == "pie": o["series"] = [{"type": "pie", "data": [{"name": l, "value": v} for l, v in zip(ch["labels"], ch["values"])]}]
    else: o.update({"xAxis": {"type": "category", "data": ch["labels"]}, "yAxis": {"type": "value", "name": ch.get("unit", "")}, "series": [{"type": ch["type"], "data": ch["values"]}]})
    return "```echarts\n" + json.dumps(o, ensure_ascii=False) + "\n```"

def to_markdown(deck):
    """Marp-совместимый markdown (marp: true; разделитель ---)."""
    out = ["---", "marp: true", "theme: default", "paginate: true", "title: %s" % json.dumps(deck["title"], ensure_ascii=False), "---", ""]
    for i, s in enumerate(deck["slides"]):
        if i: out += ["---", ""]
        if s["kind"] == "title":
            out += ["# " + s["title"], "", deck.get("subtitle", ""), ""]
        elif s["kind"] == "sources":
            out += ["## " + s["title"], ""] + ["%d. [%s](%s)" % (j + 1, (x.get("title") or x.get("url"))[:100].replace("[", "(").replace("]", ")"), x.get("url")) for j, x in enumerate(deck.get("sources", [])[:14])] + [""]
        else:
            out += ["## " + s["title"], ""] + ["- " + b + ("" if not s["citations"] or b != s["bullets"][-1] else " " + "".join("[%d]" % c for c in s["citations"])) for b in s["bullets"]] + [""]
            if s.get("table"):
                t = s["table"]; out += ["| " + " | ".join(t["head"]) + " |", "|" + "---|" * len(t["head"])] + ["| " + " | ".join(r) + " |" for r in t["rows"]] + [""]
            if s.get("chart"): out += [echarts_block(s["chart"]), ""]
        if s.get("notes"): out += ["<!--", s["notes"].replace("-->", "—>"), "-->", ""]
    return "\n".join(out)

_CSS = """*{box-sizing:border-box}body{margin:0;font:20px/1.45 system-ui,sans-serif;background:#0e1116;color:#e8ecf2}
.deck{height:100vh;overflow-y:scroll;scroll-snap-type:y mandatory}.s{min-height:100vh;scroll-snap-align:start;padding:6vh 8vw;display:flex;flex-direction:column;justify-content:center;border-bottom:1px solid #222a35}
h1{font-size:3rem;margin:.2em 0}h2{font-size:2rem;margin:.1em 0 .6em}li{margin:.35em 0}.sub{opacity:.7}.n{position:fixed;right:2vw;bottom:2vh;opacity:.5;font-size:.8rem}
table{border-collapse:collapse}td,th{border:1px solid #394456;padding:.35em .8em;text-align:left}svg{color:#cfd6e2;margin-top:1em}.notes{display:none}.cite{opacity:.6;font-size:.8em}a{color:#7db0ff}
@media print{.s{min-height:auto;page-break-after:always}body{background:#fff;color:#000}}"""
_JS = "var d=document.querySelector('.deck'),S=[].slice.call(document.querySelectorAll('.s')),i=0,n=document.querySelector('.n');function g(k){i=Math.max(0,Math.min(S.length-1,k));S[i].scrollIntoView({behavior:'smooth'});n.textContent=(i+1)+' / '+S.length}document.addEventListener('keydown',function(e){if(['ArrowRight','ArrowDown','PageDown',' '].indexOf(e.key)>=0){e.preventDefault();g(i+1)}if(['ArrowLeft','ArrowUp','PageUp'].indexOf(e.key)>=0){e.preventDefault();g(i-1)}});d.addEventListener('scroll',function(){var k=Math.round(d.scrollTop/innerHeight);if(k!==i){i=k;n.textContent=(i+1)+' / '+S.length}});n.textContent='1 / '+S.length;"

def _slide_html(s, deck, reveal=False):
    b = ""
    if s["kind"] == "title": b = "<h1>%s</h1><p class='sub'>%s</p>" % (_esc(s["title"]), _esc(deck.get("subtitle", "")))
    elif s["kind"] == "sources":
        b = "<h2>%s</h2><ol>%s</ol>" % (_esc(s["title"]), "".join("<li><a href='%s' rel='noopener noreferrer'>%s</a></li>" % (_esc(x.get("url", "")), _esc((x.get("title") or x.get("url", ""))[:110])) for x in deck.get("sources", [])[:14] if str(x.get("url", "")).startswith(("http://", "https://"))))
    else:
        b = "<h2>%s</h2>" % _esc(s["title"])
        if s["bullets"]: b += "<ul>%s</ul>" % "".join("<li>%s</li>" % _esc(x) for x in s["bullets"])
        if s.get("table"):
            t = s["table"]; b += "<table><tr>%s</tr>%s</table>" % ("".join("<th>%s</th>" % _esc(h) for h in t["head"]), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % _esc(c) for c in r) for r in t["rows"]))
        if s.get("chart"): b += svg_chart(s["chart"])
        if s["citations"]: b += "<div class='cite'>Источники: %s</div>" % ", ".join("[%d]" % c for c in s["citations"])
    nt = ("<aside class='notes'>%s</aside>" % _esc(s["notes"])) if s.get("notes") else ""
    return ("<section>%s%s</section>" if reveal else "<section class='s'>%s%s</section>") % (b, nt)

def find_vendor(kind):
    c = _cfg()
    for rel in c.get({"reveal": "reveal_candidates", "echarts": "echarts_candidates"}[kind], []):
        for base in (ROOT, ROOT + "/control_repo"):
            p = os.path.join(base, rel)
            if os.path.exists(p): return p
    return None

def to_html(deck, out_dir):
    """reveal.js (если локальный vendor найден; копируется в папку презентации, без CDN) иначе встроенный плеер."""
    rv = find_vendor("reveal"); mode = "builtin"
    if rv:
        try:
            dist = rv + "/dist" if os.path.isdir(rv + "/dist") else rv
            need = ["reveal.js", "reveal.css", "theme/black.css"]
            if all(os.path.exists(os.path.join(dist, f)) for f in need):
                os.makedirs(out_dir + "/reveal/theme", exist_ok=True)
                for f in need: shutil.copy(os.path.join(dist, f), out_dir + "/reveal/" + f)
                body = "".join(_slide_html(s, deck, True) for s in deck["slides"])
                h = ("<!doctype html><html lang='ru'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>%s</title>"
                     "<link rel='stylesheet' href='reveal/reveal.css'><link rel='stylesheet' href='reveal/theme/black.css'><style>.reveal svg{color:#cfd6e2}.reveal table{font-size:.7em}.cite{opacity:.6;font-size:.6em}</style>"
                     "<div class='reveal'><div class='slides'>%s</div></div><script src='reveal/reveal.js'></script><script>Reveal.initialize({hash:true,controls:true,progress:true,slideNumber:'c/t'})</script></html>") % (_esc(deck["title"]), body)
                mode = "reveal"; return h, mode
        except Exception: pass
    body = "".join(_slide_html(s, deck) for s in deck["slides"])
    return ("<!doctype html><html lang='ru'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>%s</title><style>%s</style>"
            "<div class='deck'>%s</div><div class='n'></div><script>%s</script></html>") % (_esc(deck["title"]), _CSS, body, _JS), mode

def to_pptx(deck, path):
    """python-pptx (если установлен): заголовки, пункты, заметки докладчика, нативные графики/таблицы. -> True/причина."""
    try:
        from pptx import Presentation
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE
        from pptx.util import Inches, Pt
    except Exception as e: return "HOLD:no-python-pptx"
    try:
        pr = Presentation(); pr.slide_width, pr.slide_height = Inches(13.333), Inches(7.5)
        for s in deck["slides"]:
            if s["kind"] == "title":
                sl = pr.slides.add_slide(pr.slide_layouts[0]); sl.shapes.title.text = s["title"]; sl.placeholders[1].text = deck.get("subtitle", "")
            else:
                sl = pr.slides.add_slide(pr.slide_layouts[5]); sl.shapes.title.text = s["title"]
                has_vis = bool(s.get("chart") or s.get("table"))
                items = s["bullets"] if s["kind"] != "sources" else ["%s — %s" % ((x.get("title") or "")[:90], x.get("url")) for x in deck.get("sources", [])[:14]]
                if items:
                    tb = sl.shapes.add_textbox(Inches(0.7), Inches(1.5), Inches(6.2 if has_vis else 11.9), Inches(5.2)); tf = tb.text_frame; tf.word_wrap = True
                    for j, it in enumerate(items):
                        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph(); p.text = "• " + it; p.font.size = Pt(20 if has_vis else 22)
                if s.get("chart"):
                    ch = s["chart"]; cd = CategoryChartData(); cd.categories = ch["labels"]; cd.add_series(ch.get("title") or "Значения", ch["values"])
                    kind = {"bar": XL_CHART_TYPE.COLUMN_CLUSTERED, "line": XL_CHART_TYPE.LINE_MARKERS, "pie": XL_CHART_TYPE.PIE}[ch["type"]]
                    sl.shapes.add_chart(kind, Inches(7.1), Inches(1.5), Inches(5.6), Inches(5.0), cd)
                elif s.get("table"):
                    t = s["table"]; gt = sl.shapes.add_table(len(t["rows"]) + 1, len(t["head"]), Inches(7.1), Inches(1.5), Inches(5.6), Inches(0.5 * (len(t["rows"]) + 1))).table
                    for j, h in enumerate(t["head"]): gt.cell(0, j).text = h
                    for i, r in enumerate(t["rows"]):
                        for j, cv in enumerate(r): gt.cell(i + 1, j).text = cv
            if s.get("notes"): sl.notes_slide.notes_text_frame.text = s["notes"]
        pr.save(path); return True
    except Exception as e: return "HOLD:pptx-" + type(e).__name__

# ───────────── главный вход ─────────────
def build(sid, topic="", n_slides=None, audience=None, ask_fn=None, out_root=None):
    """Собирает презентацию из удержанного контекста диалога sid. -> {id,status,files,slides,outline_source,notes}."""
    c = _cfg(); ask_fn = ask_fn or _ask
    mat = materials(sid)
    if not mat["text"].strip() and not (topic or "").strip():
        return {"status": "HOLD:no-context", "note": "в диалоге нет материала для презентации: задай тему или сначала обсуди её"}
    n = max(c.get("min_slides", 5), min(c.get("max_slides", 14), int(n_slides or c.get("default_slides", 8))))
    mt = re.search(r"(\d{1,2})\s*слайд", topic or "")
    if mt and not n_slides: n = max(c.get("min_slides", 5), min(c.get("max_slides", 14), int(mt.group(1))))
    outline, osrc = make_outline(mat, topic, n, audience, ask_fn)
    base = outline["slides"]; res = [None] * len(base)
    def one(i):
        b = base[i]
        if b["kind"] in ("title", "sources"): return {"title": b["title"], "bullets": [], "notes": "", "chart": None, "table": None, "citations": [], "kind": b["kind"], "source": "static"}
        return make_slide(b, mat, ask_fn)
    with cf.ThreadPoolExecutor(max_workers=max(1, int(c.get("per_slide_workers", 3)))) as ex:
        for i, r in enumerate(ex.map(one, range(len(base)))): res[i] = r
    deck = {"title": outline["title"], "subtitle": outline.get("subtitle", ""), "slides": res, "sources": mat["snapshot"]["sources"][:20],
            "outline_source": osrc, "built": time.strftime("%Y-%m-%dT%H:%M:%S"), "session": sid}
    did = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]
    out_dir = (out_root or (STATE + "/" + c.get("out_dir", "decks"))) + "/" + did
    os.makedirs(out_dir, exist_ok=True); files = {}
    open(out_dir + "/deck.json", "w", encoding="utf-8").write(json.dumps(deck, ensure_ascii=False, indent=1)); files["json"] = out_dir + "/deck.json"
    open(out_dir + "/deck.md", "w", encoding="utf-8").write(to_markdown(deck)); files["marp_md"] = out_dir + "/deck.md"
    h, mode = to_html(deck, out_dir); open(out_dir + "/index.html", "w", encoding="utf-8").write(h); files["html"] = out_dir + "/index.html"
    pp = to_pptx(deck, out_dir + "/deck.pptx")
    if pp is True: files["pptx"] = out_dir + "/deck.pptx"
    notes = [] if osrc == "model" else [c.get("fallback_note", "план собран без модели")]
    bad = [i + 1 for i, s in enumerate(res) if s.get("source") == "fallback"]
    if bad: notes.append("слайды без контента от модели (минимальный текст): %s" % bad)
    if pp is not True: notes.append(pp)
    return {"id": did, "status": "OK", "files": files, "html_mode": mode, "slides": [{"n": i + 1, "title": s["title"], "kind": s["kind"], "chart": bool(s.get("chart")), "table": bool(s.get("table"))} for i, s in enumerate(res)],
            "outline_source": osrc, "notes": notes, "sources": len(deck["sources"])}

def summary_text(r):
    if r.get("status") != "OK": return "Презентацию не собрал: %s." % (r.get("note") or r.get("status"))
    lines = ["Собрал презентацию: %d слайдов%s." % (len(r["slides"]), "" if r["outline_source"] == "model" else " (структура упрощённая — модель не вернула валидный план)"), ""]
    lines += ["%d. %s%s" % (s["n"], s["title"], " (график)" if s["chart"] else " (таблица)" if s["table"] else "") for s in r["slides"]]
    lines += ["", "Файлы: " + "; ".join("%s — %s" % (k, v) for k, v in r["files"].items())]
    if r["notes"]: lines += ["Примечания: " + " ".join(r["notes"])]
    return "\n".join(lines)

def list_decks():
    base = STATE + "/" + _cfg().get("out_dir", "decks")
    try: return sorted(d for d in os.listdir(base) if os.path.isdir(base + "/" + d))[-30:]
    except Exception: return []
