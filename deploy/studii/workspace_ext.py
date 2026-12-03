# -*- coding: utf-8 -*-
"""Рабочее пространство (канон): I37 команды страницы, I38 доска мира, I39 события->эффект, I42 темы, I47 исследование, I50/I51 объекты+команды,
I52 эскиз, I55 книга-собеседник, C10G-1U0RFX4 резонанс, -1CYI6Z1 WORK, -1DCYB4Z порядок чтения, -S7V7AK учебник, -UJM03J визуальный бюджет.
Чистая логика/состояние (UI рисует дизайнер; живой браузер/экранный диктор = HOLD:browser). Только stdlib."""
import json, os, re
from common import hold
def _rj(p):
    if not os.path.exists(p): return {}
    with open(p, encoding="utf-8") as f: return json.load(f)
# ---- I37 + Ctrl+K: страница публикует команды вместе с выбранным объектом; доступность = действующий обработчик ----
class CommandBus:
    def __init__(s): s.handlers = {}; s.page = None
    def register(s, cmd, available=lambda sel: True): s.handlers[cmd] = available
    def unregister(s, cmd): s.handlers.pop(cmd, None)
    def publish(s, page_id, commands, selected=None): s.page = dict(page=page_id, commands=list(commands), selected=selected)   # новая страница ЗАМЕНЯЕТ старую
    def available(s):
        if not s.page: return []
        out = []
        for c in s.page["commands"]:
            h = s.handlers.get(c)
            ok = bool(h and h(s.page["selected"]))
            out.append(dict(cmd=c, enabled=ok, selected=s.page["selected"], reason=None if ok else ("нет обработчика" if not h else "не применима к выбранному")))
        return out
    def palette(s, query):
        q = (query or "").lower().strip(); return [c for c in s.available() if q in c["cmd"].lower()]
# ---- I38: доска мира, постоянные идентификаторы ----
class WorldBoard:
    def __init__(s): s.obj = {}; s.links = {}; s.n = 0; s.m = 0; s.journal = []
    def add(s, kind, title): s.n += 1; i = "o-%d" % s.n; s.obj[i] = dict(kind=kind, title=title); return i
    def link(s, a, b, kind="rel"):
        if a not in s.obj or b not in s.obj: raise KeyError("связь на несуществующий объект")
        s.m += 1; i = "l-%d" % s.m; s.links[i] = dict(a=a, b=b, kind=kind); return i
    def remove(s, oid):
        gone = [l for l, v in s.links.items() if oid in (v["a"], v["b"])]
        for l in gone: del s.links[l]
        del s.obj[oid]; s.journal.append(dict(removed=oid, links=gone)); return gone         # идентификаторы не переиспользуются (счётчик растёт)
    def dump(s): return json.dumps(dict(obj=s.obj, links=s.links, n=s.n, m=s.m, journal=s.journal), ensure_ascii=False)
    @classmethod
    def load(c, txt): d = json.loads(txt); b = c(); b.obj, b.links, b.n, b.m, b.journal = d["obj"], d["links"], d["n"], d["m"], d["journal"]; return b
# ---- I39: визуальный эффект подписан на событие с меткой времени ----
class EventEffect:
    def __init__(s, event_type, ttl_s=30): s.t = event_type; s.ttl = ttl_s; s.last = None
    def feed(s, ev):
        if ev.get("type") != s.t or ev.get("ts") is None: return False      # чужой тип/без метки — не анимируем
        s.last = ev; return True
    def state(s, now):
        if s.last is None: return dict(state="no_data", animate=False, label="нет событий")
        age = now - s.last["ts"]; return dict(state="stale" if age > s.ttl else "live", animate=age <= s.ttl, ts=s.last["ts"], age_s=age)
# ---- I42: пять тем с общим набором настроек ----
THEMES = ["theme1", "theme2", "theme3", "theme4", "theme5"]; SETTINGS = dict(color=("base", "contrast", "mono"), density=("compact", "normal", "roomy"), motion=("full", "reduced", "off"))
class ThemeControl:
    def __init__(s): s.cfg = dict(color="base", density="normal", motion="full"); s.theme = THEMES[0]; s.os_reduced = False
    def set(s, key, val):
        if key not in SETTINGS or val not in SETTINGS[key]: raise ValueError("неизвестная настройка %s=%s" % (key, val))
        s.cfg[key] = val
    def switch(s, theme):
        if theme not in THEMES: raise ValueError(theme)
        s.theme = theme                                                     # настройки общие: смена темы их не сбрасывает
    def effective(s): c = dict(s.cfg, theme=s.theme); c["motion"] = "off" if s.os_reduced else c["motion"]; return c
# ---- UJM03J: MAX/ECO/reduced motion, размеры кликабельных областей ----
def render_plan(mode, reduced_motion=False, frame_ms=None, budget_ms=16.7):
    plan = dict(mode=mode, scene="quality" if mode == "MAX" else "light", continuous_motion=not reduced_motion and mode != "ECO", reason=None)
    if mode == "MAX" and frame_ms is not None and frame_ms > budget_ms: plan.update(mode="ECO", scene="light", continuous_motion=False, reason="кадр %.1f мс > бюджета %.1f" % (frame_ms, budget_ms))
    if reduced_motion: plan["continuous_motion"] = False
    return plan
def hit_targets(items, min_px=44): return [i for i, w, h in items if w < min_px or h < min_px]
# ---- I47: исследовательское пространство ----
class ResearchSpace:
    def __init__(s, question): s.q = question; s.src = {}; s.ex = {}; s.hyp = {}
    def source(s, sid, title, text): s.src[sid] = dict(title=title, text=text)
    def excerpt(s, eid, sid, quote):
        if sid not in s.src or quote not in s.src[sid]["text"]: raise ValueError("выдержки нет дословно в источнике")
        s.ex[eid] = dict(src=sid, quote=quote)
    def hypothesis(s, hid, text, pro=(), con=()):
        for e in list(pro) + list(con):
            if e not in s.ex: raise KeyError(e)
        s.hyp[hid] = dict(text=text, pro=list(pro), con=list(con))
    def status(s, hid):
        h = s.hyp[hid]; return "unsupported" if not h["pro"] else "contested" if h["con"] else "supported"
# ---- I50/I51: объекты с содержанием и действиями; команда привязана к ID ----
OPS = dict(doc=("edit", "export", "share"), image=("crop", "export"), table=("filter", "export"))
class Objects:
    def __init__(s): s.o = {}; s.n = 0
    def create(s, typ, content, title=""): s.n += 1; i = "obj-%d" % s.n; s.o[i] = dict(type=typ, title=title, content=content, history=[], ver=1); return i
    def ops(s, oid): return OPS.get(s.o[oid]["type"], ())
    def run(s, oid, op, expect_ver=None, content=None):
        o = s.o.get(oid)
        if o is None: return dict(ok=False, why="объект удалён или неизвестен")                 # имя не ищем: только ID
        if op not in s.ops(oid): return dict(ok=False, why="операция недоступна для типа %s" % o["type"])
        if expect_ver is not None and expect_ver != o["ver"]: return dict(ok=False, why="устаревшая версия", current=o["ver"])
        if content is not None: o["history"].append(o["content"]); o["content"] = content; o["ver"] += 1
        return dict(ok=True, ver=o["ver"])
# ---- I52: эскиз как постановка задачи ----
def sketch_to_requirements(regions, canvas_w, canvas_h):
    req = []; ask = []
    for i, r in enumerate(regions):
        x, y, w, h, lab = r["x"], r["y"], r["w"], r["h"], (r.get("label") or "").strip()
        if x < 0 or y < 0 or x + w > canvas_w or y + h > canvas_h or w <= 0 or h <= 0: ask.append(dict(region=i, why="вне холста/пустая область")); continue
        if not lab: ask.append(dict(region=i, why="нет подписи — уточнить назначение")); continue
        req.append(dict(id="REQ-%d" % (i + 1), label=lab, box=dict(x=x, y=y, w=w, h=h), norm=dict(x=round(x / canvas_w, 4), y=round(y / canvas_h, 4), w=round(w / canvas_w, 4), h=round(h / canvas_h, 4))))
    ov = [(a["id"], b["id"]) for k, a in enumerate(req) for b in req[k + 1:] if a["box"]["x"] < b["box"]["x"] + b["box"]["w"] and b["box"]["x"] < a["box"]["x"] + a["box"]["w"] and a["box"]["y"] < b["box"]["y"] + b["box"]["h"] and b["box"]["y"] < a["box"]["y"] + a["box"]["h"]]
    return dict(requirements=req, clarify=ask, overlaps=ov)
# ---- I55: книга-собеседник ----
def book_answer(edition, passages, reader_chapter=None, mode="chapters"):
    """passages: [{chapter, offset, quote, kind: 'verbatim'|'interpretation'}]. Цитата должна совпадать с изданием; в режиме по главам — без «спойлеров»."""
    out = dict(edition=edition["id"], verbatim=[], interpretation=[], dropped=[])
    for p in passages:
        if mode == "chapters" and reader_chapter is not None and p["chapter"] > reader_chapter: out["dropped"].append(dict(p, why="глава впереди читателя")); continue
        text = edition["chapters"].get(p["chapter"], "")
        if p.get("kind") == "interpretation": out["interpretation"].append(dict(chapter=p["chapter"], text=p["quote"], label="толкование, не цитата")); continue
        if p["quote"] not in text: out["dropped"].append(dict(p, why="нет дословно в издании")); continue
        out["verbatim"].append(dict(chapter=p["chapter"], offset=text.index(p["quote"]), quote=p["quote"]))
    return out
# ---- C10G-1U0RFX4: резонанс — переход сохраняет исходный вопрос и возвращает ----
class Resonance:
    KINDS = ("file", "studio", "worker")
    def __init__(s, bus=None): s.stack = []; s.bus = bus
    def go(s, question, kind, target, anchor=None):
        if kind not in s.KINDS: return dict(ok=False, why="неизвестный тип перехода")
        s.stack.append(dict(question=question, anchor=anchor, kind=kind, target=target)); return dict(ok=True, at=target, question=question)
    def back(s):
        if not s.stack: return dict(ok=False, why="некуда возвращаться")
        e = s.stack.pop(); return dict(ok=True, question=e["question"], anchor=e["anchor"])
# ---- C10G-1CYI6Z1: WORK — карточки, версии, конфликт, перезагрузка ----
class WorkBoard:
    COLS = ("todo", "doing", "done")
    def __init__(s, path): s.p = path; s.c = _rj(path)
    def _s(s):
        with open(s.p + ".tmp", "w", encoding="utf-8") as f: json.dump(s.c, f, ensure_ascii=False)
        os.replace(s.p + ".tmp", s.p)
    def add(s, cid, title, owner, file=None): s.c[cid] = dict(title=title, owner=owner, file=file, result=None, col="todo", ver=1); s._s()
    def move(s, cid, col, expect_ver):
        c = s.c[cid]
        if col not in s.COLS: return dict(ok=False, why="нет такой колонки")
        if expect_ver != c["ver"]: return dict(ok=False, conflict=True, current=dict(c))     # два редактора: второй видит конфликт версий
        c["col"] = col; c["ver"] += 1; s._s(); return dict(ok=True, ver=c["ver"])
    def finish(s, cid, result, file, expect_ver):
        r = s.move(cid, "done", expect_ver)
        if r["ok"]: s.c[cid].update(result=result, file=file); s._s()
        return r
# ---- C10G-1DCYB4Z: порядок чтения (экранный диктор), связь ячейки с заголовком, порядок Tab ----
def reading_order(blocks):
    """blocks: [{id,col,y,kind:'p'|'footnote'|'table'|'link'}]. Колонки слева направо, внутри — сверху вниз; сноски — в конце своей колонки."""
    key = lambda b: (b["col"], 1 if b["kind"] == "footnote" else 0, b["y"]); return [b["id"] for b in sorted(blocks, key=key)]
def cell_headers(table):
    """table: {headers:[..], rows:[[..]]} -> [(ячейка, заголовок колонки)] — чтобы диктор озвучивал связь."""
    return [(v, table["headers"][j]) for r in table["rows"] for j, v in enumerate(r)]
def tab_order_check(blocks, dom_order):
    exp = [i for i in reading_order(blocks) if next(b for b in blocks if b["id"] == i)["kind"] == "link"]; got = [i for i in dom_order if i in exp]
    return dict(ok=exp == got, expected=exp, got=got)
def screen_reader_live(): return hold("HOLD:browser+audio-live — реальный экранный диктор (NVDA/VoiceOver) и браузер")
# ---- C10G-S7V7AK: учебник — подсказка по месту, изменение таблицы по инициативе системы отдельно ----
def tutor_step(step, first_time, rows=None, auto_change=None):
    out = dict(step=step, question=None, hint=None, proposal=None, applied=False)
    if step == "filter" and first_time: out["question"] = "Какой набор строк должен остаться после фильтра?"
    if step == "filter" and not first_time and rows is not None: out["hint"] = "Подсказка по месту: условие фильтра отбирает %d из %d строк" % (rows[0], rows[1])
    if auto_change: out["proposal"] = auto_change                          # правка таблицы — предложение, применяется только по явному согласию
    return out
def tutor_apply(out, owner_consent): out["applied"] = bool(owner_consent and out.get("proposal")); return out
