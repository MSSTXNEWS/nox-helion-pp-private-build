# -*- coding: utf-8 -*-
"""Веб-пакет (канон): V10E-08-01/02/03. Реестр vendor-компонентов и маршрутов, читалка/закладки/версии, HOLD-страницы, уведомления, давность телеметрии.
Серверная/логическая часть (UI рисует дизайнер). Живой браузер офлайн-профиль = HOLD:browser."""
import hashlib, json, os, time
from common import hold
VENDORS = ["Web Awesome", "Motion", "uPlot", "marked", "DOMPurify", "epub.js", "PDF.js", "Dexie", "Tiptap", "Excalidraw", "ECharts"]
def inventory(vendor_dir):
    """Локальные версии, лицензии и отпечатки. Нет в vendor/ -> HOLD по компоненту (сеть не используется)."""
    out = {}
    for v in VENDORS:
        d = os.path.join(vendor_dir, v.lower().replace(" ", "_").replace(".", ""))
        if not os.path.isdir(d): out[v] = hold("нет %s в vendor/" % v); continue
        fs = sorted(f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f))); h = hashlib.sha256()
        for f in fs: h.update(open(os.path.join(d, f), "rb").read())
        meta = {}
        try: meta = json.load(open(os.path.join(d, "meta.json")))
        except Exception: pass
        out[v] = dict(status="OK" if meta.get("version") and meta.get("license") else "PARTIAL", version=meta.get("version"), license=meta.get("license"), sha256=h.hexdigest()[:16], files=len(fs))
    return out
class Atlas:
    """route_id -> backend, статус, последняя проверка; уникальные маршруты считаются реестром (оценка ~151 — не истина). Пустые панели не засчитываются."""
    def __init__(s): s.r = {}
    def add(s, route_id, backend=None, status="OK", checked=None, hold_reason=None, panels=1, alias_of=None):
        if alias_of: s.r[route_id] = dict(status="DUP", alias_of=alias_of); return
        if status == "OK" and (panels < 1): status = "EMPTY"            # пустая кликабельная панель
        if status == "HOLD" and not hold_reason: status = "INVALID"
        s.r[route_id] = dict(backend=backend, status=status, checked=checked, hold=hold_reason)
    def resolve(s, rid):
        r = s.r.get(rid)
        if not r: return dict(known=False)
        return dict(known=True, **r) if r["status"] != "DUP" else s.resolve(r["alias_of"])
    def stats(s):
        u = {k for k, v in s.r.items() if v["status"] != "DUP"}; c = {}
        for k in u: c[s.r[k]["status"]] = c.get(s.r[k]["status"], 0) + 1
        return dict(unique=len(u), by_status=c, counted_as_done=c.get("OK", 0))
class Reader:
    """Позиция/закладки EPUB/PDF, версии документа и холста по ID; переживает перезапуск (файл)."""
    def __init__(s, path): s.p = path; s.d = json.load(open(path)) if os.path.exists(path) else dict(pos={}, marks={}, docs={}, canvas={})
    def _s(s): json.dump(s.d, open(s.p, "w"), ensure_ascii=False)
    def set_pos(s, book, page): s.d["pos"][book] = page; s._s()
    def bookmark(s, book, page, bid=None): bid = bid or "bm-%s-%d" % (book, page); s.d["marks"].setdefault(book, {})[bid] = page; s._s(); return bid
    def save_doc(s, doc_id, text): v = s.d["docs"].setdefault(doc_id, []); v.append(dict(v=len(v) + 1, text=text, sha=hashlib.sha1(text.encode()).hexdigest()[:8])); s._s(); return v[-1]
    def save_canvas(s, cid, objects): s.d["canvas"][cid] = {o["id"]: o for o in objects}; s._s()
    def share_link(s, doc_id, version=None): v = s.d["docs"][doc_id]; ver = version or len(v); return "nox://artifact/%s@%d#%s" % (doc_id, ver, v[ver - 1]["sha"])
    def quote_target(s, fragment): return dict(open="right_panel", page=fragment["page"], span=fragment["span"])
def service_status(online, saved): return dict(online=online, banner=None if online else "сервис недоступен — показан сохранённый материал", material=saved)
HOLD_PAGES = ["PC CONTROL", "Security", "Evidence", "Release Truth"]
def page_actions(page, route_approval=None):
    """HOLD-страница не инициирует незаявленное действие, пока для конкретного маршрута нет подтверждения допуска И результата."""
    if page not in HOLD_PAGES: return dict(actions=["*"])
    ok = route_approval and route_approval.get("admitted") and route_approval.get("result")
    return dict(actions=list(route_approval.get("declared", [])) if ok else [], hold=not ok)
def freshness(ts, now, ttl_s):
    """Давность/неизвестность вместо фиксированных 98,7 %/87 %/7,83 Гц."""
    if ts is None: return dict(state="unknown", label="нет данных")
    age = now - ts; return dict(state="stale" if age > ttl_s else "fresh", age_s=age, label=("устарело: %ds назад" % age) if age > ttl_s else "актуально")
class Notices:
    """Центр уведомлений: повтор события = одно уведомление со счётчиком."""
    def __init__(s): s.n = {}
    def push(s, key, text, now=None):
        e = s.n.setdefault(key, dict(text=text, count=0, first=now)); e["count"] += 1; e["last"] = now; return e
    def visible(s): return list(s.n.values())
def orb_state(queue_len, running, telemetry_fresh): return "unknown" if not telemetry_fresh else "busy" if running or queue_len > 3 else "active" if queue_len else "idle"
