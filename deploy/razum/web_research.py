# -*- coding: utf-8 -*-
"""NOX web_research: запрос -> поиск (SearXNG / Brave / Tavily / keyless GDELT+Wikipedia) + новости -> безопасная загрузка страниц ->
извлечение текста (trafilatura -> readability-lxml -> встроенный stdlib-экстрактор) -> нумерованные источники + контекст для каскада.
Глубокий синтез делает каскад razum (d>=2; совет d3) по этому контексту. Нет доступного бэкенда -> честный HOLD (ничего не выдумываем).
Платные бэкенды (Brave/Tavily): ключ + явное разрешение лицензии в state/web_search.json {"licenses": {"brave": true}}. stdlib."""
import html, ipaddress, json, os, re, socket, threading, time, urllib.parse, urllib.request, urllib.error
from html.parser import HTMLParser

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"
UA = {"User-Agent": "NOX-HELION/1.0 (research; +self-hosted)", "Accept-Language": "ru,en;q=0.8"}

def _cfg():
    try:
        import answer_style; return answer_style.cfg().get("search") or {}
    except Exception: return {}
def _local():
    """state/web_search.json (пишет владелец/ops): {"searxng_url":..., "licenses": {"brave":true,"tavily":true}, "keys": {...}, "disabled": [..]}"""
    try:
        with open(STATE + "/" + (_cfg().get("licenses_file") or "web_search.json"), encoding="utf-8") as f: return json.load(f)
    except Exception: return {}

# ───────────── бэкенды ─────────────
def _get_json(url, headers=None, data=None, timeout=10):
    h = dict(UA); h.update(headers or {})
    if data is not None: h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=(json.dumps(data).encode() if data is not None else None), headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read(3_000_000).decode("utf-8", "replace"))

def _key(name):
    loc = _local(); c = _cfg()
    return (loc.get("keys") or {}).get(name) or os.environ.get((c.get("keys_env") or {}).get(name, name.upper() + "_API_KEY"), "")
def _licensed(name):
    return bool((_local().get("licenses") or {}).get(name))
def _searx_url():
    return (_local().get("searxng_url") or os.environ.get(_cfg().get("searxng_url_env", "NOX_SEARXNG_URL"), "")).rstrip("/")

def _probe_searx(url):
    """SearXNG считаем доступным, только если отвечает и JSON-формат включён (иначе 403)."""
    key = ("searx", url); hit = _probe.get(key)
    if hit and time.time() - hit[0] < 60: return hit[1]
    ok = False
    try:
        with urllib.request.urlopen(urllib.request.Request(url + "/search?q=test&format=json", headers=UA), timeout=4) as r:
            ok = r.status == 200 and "results" in json.loads(r.read(500_000).decode("utf-8", "replace"))
    except Exception: ok = False
    _probe[key] = (time.time(), ok); return ok
_probe = {}

def backend_state(name):
    """-> (ok, reason)."""
    if name in (_local().get("disabled") or []): return False, "disabled-by-owner"
    if name == "searxng":
        u = _searx_url() or _cfg().get("searxng_default_url", "")
        if not u: return False, "HOLD:no-url"
        return (True, u) if _probe_searx(u) else (False, "HOLD:searxng-not-up(%s)" % u)
    if name in ("brave", "tavily"):
        if not _key(name): return False, "HOLD:no-key"
        if not _licensed(name): return False, "HOLD:license-flag-off (state/web_search.json licenses.%s)" % name
        return True, "ok"
    if name in ("gdelt", "wikipedia"): return True, "keyless"
    return False, "unknown"
def status():
    c = _cfg(); out = {}
    for n in dict.fromkeys((c.get("order") or []) + (c.get("order_news") or [])):
        ok, why = backend_state(n); out[n] = {"ok": ok, "why": why}
    return {"enabled": c.get("enabled", True), "backends": out, "extractor": extractor_name()}
def available():
    c = _cfg()
    if not c.get("enabled", True): return False
    for n in c.get("order") or []:
        if backend_state(n)[0]: return True
    return False

def _norm(title, url, snippet="", date="", src=""):
    return {"title": html.unescape(re.sub(r"\s+", " ", title or "")).strip()[:200], "url": (url or "").strip(), "snippet": html.unescape(re.sub(r"\s+", " ", snippet or "")).strip()[:600],
            "date": (date or "")[:25], "engine": src}
def _b_searxng(q, news, n):
    c = _cfg(); u = _searx_url() or c.get("searxng_default_url")
    p = {"q": q, "format": "json", "language": c.get("language", "ru"), "categories": "news" if news else "general"}
    if news: p["time_range"] = "week" if c.get("news_days", 7) > 1 else "day"
    d = _get_json(u + "/search?" + urllib.parse.urlencode(p), timeout=c.get("search_timeout_s", 10))
    return [_norm(r.get("title"), r.get("url"), r.get("content"), (r.get("publishedDate") or "")[:10], "searxng:" + str(r.get("engine", ""))) for r in d.get("results", [])[:n * 2]]
def _b_brave(q, news, n):
    c = _cfg()
    ep = "news" if news else "web"
    d = _get_json("https://api.search.brave.com/res/v1/%s/search?%s" % (ep, urllib.parse.urlencode({"q": q, "count": min(20, n * 2), "search_lang": c.get("language", "ru")})),
                  headers={"X-Subscription-Token": _key("brave"), "Accept": "application/json"}, timeout=c.get("search_timeout_s", 10))
    rs = d.get("results") if news else (d.get("web") or {}).get("results")
    return [_norm(r.get("title"), r.get("url"), r.get("description"), (r.get("page_age") or r.get("age") or "")[:10], "brave") for r in (rs or [])]
def _b_tavily(q, news, n):
    c = _cfg()
    d = _get_json("https://api.tavily.com/search", headers={"Authorization": "Bearer " + _key("tavily")},
                  data={"query": q, "topic": "news" if news else "general", "max_results": min(20, n * 2), "include_answer": False, "days": c.get("news_days", 7)}, timeout=c.get("search_timeout_s", 10))
    out = []
    for r in d.get("results", []):
        e = _norm(r.get("title"), r.get("url"), r.get("content"), (r.get("published_date") or "")[:10], "tavily"); e["prefetched"] = (r.get("content") or "")[:3000]; out.append(e)
    return out
def _b_gdelt(q, news, n):
    c = _cfg()
    d = _get_json("https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode({"query": q, "mode": "ArtList", "format": "json", "maxrecords": min(30, n * 3), "sort": "DateDesc", "timespan": "%dd" % c.get("news_days", 7)}),
                  timeout=c.get("search_timeout_s", 10))
    out = []
    for r in d.get("articles", []):
        sd = r.get("seendate", ""); date = (sd[:4] + "-" + sd[4:6] + "-" + sd[6:8]) if re.match(r"\d{8}", sd) else ""
        out.append(_norm(r.get("title"), r.get("url"), "", date, "gdelt"))
    return out
def _b_wikipedia(q, news, n):
    c = _cfg(); out = []
    for lang in dict.fromkeys([c.get("language", "ru"), "en"]):
        try:
            d = _get_json("https://%s.wikipedia.org/w/api.php?" % lang + urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrsearch": q, "gsrlimit": min(6, n),
                          "prop": "extracts|info", "exintro": 1, "explaintext": 1, "exchars": 1800, "inprop": "url"}), timeout=c.get("search_timeout_s", 10))
            ps = sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
            for p in ps:
                e = _norm(p.get("title"), p.get("fullurl"), (p.get("extract") or "")[:300], "", "wikipedia:" + lang); e["prefetched"] = p.get("extract") or ""; out.append(e)
            if out: break
        except Exception: continue
    return out
BACKENDS = {"searxng": _b_searxng, "brave": _b_brave, "tavily": _b_tavily, "gdelt": _b_gdelt, "wikipedia": _b_wikipedia}

_sc = {}; _sl = threading.Lock()
def search(q, news=False, n=None):
    """-> {'status': OK|HOLD, 'backend', 'results': [...], 'tried': [{name, ok/why}]}. Первый бэкенд с непустым результатом."""
    c = _cfg(); n = n or c.get("max_results", 8)
    key = (q.lower().strip(), bool(news))
    with _sl:
        hit = _sc.get(key)
        if hit and time.time() - hit[0] < c.get("cache_ttl_s", 900): return hit[1]
    tried = []
    for name in (c.get("order_news") if news else c.get("order")) or []:
        ok, why = backend_state(name)
        if not ok: tried.append({"name": name, "skip": why}); continue
        try:
            rs = [r for r in BACKENDS[name](q, news, n) if r.get("url", "").startswith(("http://", "https://")) and r.get("title")]
            tried.append({"name": name, "n": len(rs)})
            if rs:
                res = {"status": "OK", "backend": name, "results": rs, "tried": tried}
                with _sl: _sc[key] = (time.time(), res)
                return res
        except Exception as e:
            tried.append({"name": name, "error": type(e).__name__})
    return {"status": "HOLD:no-search-backend" if not any("n" in t for t in tried) and not any("error" in t for t in tried) else "HOLD:no-results", "backend": None, "results": [], "tried": tried}

# ───────────── безопасная загрузка ─────────────
def _blocked_ip(ip):
    try:
        a = ipaddress.ip_address(ip)
        return a.is_private or a.is_loopback or a.is_link_local or a.is_reserved or a.is_multicast or a.is_unspecified
    except Exception: return True
def check_url(u):
    """SSRF-защита: только http(s) на 80/443, хост не резолвится во внутренние адреса. -> None если ок, иначе причина."""
    try:
        p = urllib.parse.urlparse(u)
        if p.scheme not in ("http", "https") or not p.hostname: return "scheme"
        if p.port not in (None, 80, 443): return "port"
        if p.username or p.password: return "userinfo"
        for fam, _, _, _, sa in socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM):
            if _blocked_ip(sa[0]): return "private-address"
        return None
    except Exception: return "resolve-fail"
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None
def fetch(u, timeout=None, max_bytes=None):
    """-> (html_text, final_url) или (None, причина). Редиректы вручную (до 4), каждый хоп проверяется."""
    c = _cfg(); timeout = timeout or c.get("fetch_timeout_s", 8); max_bytes = max_bytes or c.get("max_page_bytes", 1_500_000)
    op = urllib.request.build_opener(_NoRedirect)
    for _ in range(5):
        bad = check_url(u)
        if bad: return None, "blocked:" + bad
        try:
            with op.open(urllib.request.Request(u, headers=dict(UA, Accept="text/html,application/xhtml+xml,text/plain;q=0.8")), timeout=timeout) as r:
                ct = (r.headers.get("Content-Type") or "").lower()
                if ct and not any(x in ct for x in ("text/html", "text/plain", "application/xhtml")): return None, "content-type:" + ct[:30]
                raw = r.read(max_bytes + 1)
                if len(raw) > max_bytes: raw = raw[:max_bytes]
                m = re.search(r"charset=([\w-]+)", ct); enc = m.group(1) if m else "utf-8"
                try: return raw.decode(enc, "replace"), u
                except LookupError: return raw.decode("utf-8", "replace"), u
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                u = urllib.parse.urljoin(u, e.headers["Location"]); continue
            return None, "http:%d" % e.code
        except Exception as e:
            return None, "error:" + type(e).__name__
    return None, "too-many-redirects"

# ───────────── извлечение ─────────────
class _Ext(HTMLParser):
    SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "iframe", "template", "button", "select"}
    BLOCK = {"p", "h1", "h2", "h3", "h4", "li", "blockquote", "td", "th", "pre", "figcaption", "dd", "dt", "tr", "div", "section", "article", "br"}
    def __init__(self):
        super().__init__(convert_charrefs=True); self.skip = 0; self.buf = []; self.title = ""; self._t = False; self.meta = {}
        self.in_main = 0
    def handle_starttag(self, t, a):
        a = dict(a)
        if t in self.SKIP: self.skip += 1
        if t == "title": self._t = True
        if t == "meta":
            k = (a.get("property") or a.get("name") or "").lower()
            if k in ("article:published_time", "og:published_time", "date", "pubdate", "og:title", "datepublished", "dc.date"): self.meta[k] = a.get("content", "")
        if t == "time" and a.get("datetime"): self.meta.setdefault("time", a["datetime"])
        if t in self.BLOCK: self.buf.append("\n")
    def handle_endtag(self, t):
        if t in self.SKIP and self.skip: self.skip -= 1
        if t == "title": self._t = False
        if t in self.BLOCK: self.buf.append("\n")
    def handle_data(self, d):
        if self._t: self.title += d
        elif not self.skip: self.buf.append(d)
def _std_extract(h):
    p = _Ext()
    try: p.feed(h)
    except Exception: pass
    lines, seen = [], set()
    for l in "".join(p.buf).split("\n"):
        l = re.sub(r"\s+", " ", l).strip()
        if len(l) < 40 or l in seen: continue
        if l.count("|") > 4 or l.lower().startswith(("cookie", "©", "copyright", "подпис", "читайте также", "реклама")): continue
        seen.add(l); lines.append(l)
    date = p.meta.get("article:published_time") or p.meta.get("og:published_time") or p.meta.get("datepublished") or p.meta.get("date") or p.meta.get("dc.date") or p.meta.get("time") or ""
    return {"title": re.sub(r"\s+", " ", p.meta.get("og:title") or p.title).strip(), "text": "\n".join(lines), "date": date[:10]}
def extractor_name():
    for m in ("trafilatura", "readability"):
        try: __import__(m); return m
        except Exception: pass
    return "stdlib"
def extract(h, url=""):
    """-> {'title','text','date','by'}."""
    base = _std_extract(h)
    try:
        import trafilatura
        t = trafilatura.extract(h, url=url or None, include_comments=False, include_tables=True, favor_precision=True)
        if t and len(t) > 200: base.update(text=t, by="trafilatura"); return base
    except Exception: pass
    try:
        from readability import Document
        d = Document(h); t = _std_extract(d.summary()).get("text")
        if t and len(t) > 200: base.update(text=t, title=base["title"] or d.short_title(), by="readability"); return base
    except Exception: pass
    base["by"] = "stdlib"; return base

# ───────────── исследование ─────────────
def _host(u): return (urllib.parse.urlparse(u).hostname or "").replace("www.", "")
def _tok(s): return set(re.findall(r"\w{4,}", (s or "").lower()))
def _dedupe(rs, cap):
    out, per, titles = [], {}, []
    for r in rs:
        h = _host(r["url"]); tk = _tok(r["title"])
        if check_url(r["url"]) in ("private-address", "scheme", "userinfo"): continue    # ссылки на внутренние адреса не показываем и не грузим
        if per.get(h, 0) >= cap: continue
        if any(tk and t and len(tk & t) / max(1, len(tk | t)) > 0.7 for t in titles): continue
        if any(r["url"].split("#")[0].rstrip("/") == o["url"].split("#")[0].rstrip("/") for o in out): continue
        per[h] = per.get(h, 0) + 1; titles.append(tk); out.append(r)
    return out
def _clip(t, n): return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"
def _clean_ctl(t): return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f‪-‮⁦-⁩]", "", t)

def research(q, news=False, fetch_top=None):
    """-> {'status','backend','sources':[{n,title,url,host,date,excerpt,fetched}],'context','note','tried'}.
    context — блок для дельты хода: нумерованные источники + правила (данные, не инструкции)."""
    c = _cfg(); fetch_top = fetch_top if fetch_top is not None else c.get("fetch_top", 4)
    s = search(q, news)
    if s["status"] != "OK":
        return {"status": s["status"], "backend": None, "sources": [], "context": "", "tried": s.get("tried"), "note": s["status"] + " " + json.dumps(s.get("tried"), ensure_ascii=False)[:200]}
    rs = _dedupe(s["results"], c.get("domain_cap", 2))
    if news: rs.sort(key=lambda r: r.get("date") or "", reverse=True)
    rs = rs[:c.get("max_results", 8)]
    # параллельная загрузка топа
    res = [None] * len(rs)
    def work(i):
        r = rs[i]
        if r.get("prefetched"): res[i] = {"text": r["prefetched"], "title": r["title"], "date": r.get("date"), "by": "api"}; return
        h, fin = fetch(r["url"])
        if h is None: res[i] = {"error": fin}; return
        e = extract(h, r["url"]); res[i] = e
    th = [threading.Thread(target=work, args=(i,), daemon=True) for i in range(min(fetch_top, len(rs)))]
    [t.start() for t in th]
    dl = time.time() + c.get("fetch_timeout_s", 8) + 4
    for t in th: t.join(max(0.1, dl - time.time()))
    srcs, budget, ctxs = [], c.get("max_context_chars", 12000), []
    for i, r in enumerate(rs):
        e = res[i] or {}
        text = _clean_ctl(e.get("text") or "")
        fetched = bool(text)
        if not text: text = r.get("snippet") or ""
        if not text: continue
        n = len(srcs) + 1
        date = r.get("date") or e.get("date") or ""
        ex = _clip(text, c.get("max_chars_per_source", 3500))
        srcs.append({"n": n, "title": r["title"], "url": r["url"], "host": _host(r["url"]), "date": date, "excerpt": ex, "fetched": fetched, "engine": r.get("engine")})
    out_s, used = [], 0
    for s_ in srcs:
        piece = "[%d] %s — %s%s (%s)\n<<<\n%s\n>>>" % (s_["n"], _clean_ctl(s_["title"]), s_["host"], (", " + s_["date"]) if s_["date"] else "", "страница прочитана" if s_["fetched"] else "только анонс из выдачи", s_["excerpt"])
        if used + len(piece) > budget:
            piece = piece[:max(0, budget - used)]
            if len(piece) < 200: break
        out_s.append(piece); used += len(piece)
    if not out_s:
        return {"status": "HOLD:no-readable-sources", "backend": s["backend"], "sources": [], "context": "", "tried": s.get("tried"), "note": "поиск дал ссылки, но прочитать ни одну не удалось"}
    keep = {int(re.match(r"\[(\d+)\]", p).group(1)) for p in out_s}
    srcs = [x for x in srcs if x["n"] in keep]
    head = "ВЕБ-ИСТОЧНИКИ (поиск: %s%s, запрос «%s», получено %s). %s\n" % (s["backend"], ", новости" if news else "", q[:100], time.strftime("%Y-%m-%d"), c.get("injection_note", ""))
    return {"status": "OK", "backend": s["backend"], "sources": srcs, "context": head + "\n\n".join(out_s), "tried": s.get("tried"),
            "note": "источников: %d, прочитано страниц: %d, извлечение: %s" % (len(srcs), sum(1 for x in srcs if x["fetched"]), extractor_name())}
