# -*- coding: utf-8 -*-
"""NOX answer_style: манера ответа «как у сильного ассистента» (НАСТРОЙКА ПОВЕДЕНИЯ, не обучение весов).
Слои: (1) стабильный префикс (голос+манера+ядро M5) -> KV-кэш; (2) история диалога append-only + сводка; (3) дельта хода
(поправки, память, веб-источники, форма карточки); (4) выбор шаблона по содержанию; (5) compose(): чистка, валидация визуала,
[n]<->источники, блок «Источники»; (6) веб-поиск (web_research) и презентации (deck_builder). Только stdlib.
Любая ошибка -> стиль молча отключается на этом ходу, мозг отвечает как прежде. Конфиг: answer_style.json (нет -> HOLD:no-config)."""
import json, os, re, threading, time, hashlib
from urllib.parse import urlparse

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"
_HERE = os.path.dirname(os.path.abspath(__file__))
_L = threading.local()
_lock = threading.RLock()

# ───────────────────────── конфиг ─────────────────────────
_cfg = {"mtime": None, "path": None, "data": None}
def cfg_paths():
    out = []
    if os.environ.get("NOX_STYLE_CONFIG"): out.append(os.environ["NOX_STYLE_CONFIG"])
    out += [STATE + "/answer_style.json", _HERE + "/answer_style.json", ROOT + "/control_repo/deploy/razum/answer_style.json"]
    return out
def cfg():
    """Конфиг (dict) или {} если не найден/битый. Перечитывается по mtime."""
    for p in cfg_paths():
        try:
            mt = os.path.getmtime(p)
            if _cfg["path"] != p or _cfg["mtime"] != mt:
                with open(p, encoding="utf-8") as f: d = json.load(f)
                if not isinstance(d, dict) or not d.get("voice"): continue      # не конфиг манеры (напр. чужой json) -> следующий кандидат
                _cfg["data"] = d; _cfg["mtime"] = mt; _cfg["path"] = p
                _cache.clear()
            return _cfg["data"] or {}
        except Exception:
            continue
    _cfg["data"] = None; _cfg["path"] = None
    return {}
_cache = {}
def _rx(pat):
    r = _cache.get(pat)
    if r is None:
        try: r = re.compile(pat, re.I | re.S)
        except re.error: r = re.compile(r"(?!x)x")
        _cache[pat] = r
    return r
def _any(pats, text):
    return any(_rx(p).search(text) for p in pats or ())
def enabled():
    if os.environ.get("NOX_STYLE", "1") == "0" or os.path.exists(STATE + "/style_off"): return False
    return bool(cfg().get("voice"))
def status():
    c = cfg()
    return {"enabled": enabled(), "config": _cfg["path"] or "HOLD:no-config", "version": c.get("version"),
            "unfold": unfold(), "prefix_sha": prefix_sha(), "templates": [k for k in (c.get("templates") or {}) if not k.startswith("_")],
            "weights_training": "OFF"}

# ───────────────────────── привязка запроса ─────────────────────────
_UNSET = object()
def bind(session=_UNSET, source=None):
    """session=None очищает сессию (веб без id), опущен — оставляет прежнюю."""
    if session is not _UNSET: _L.session = str(session)[:80] if session else None
    if source is not None: _L.source = str(source)
    _L.st = None; _L.research = None
def session_id():
    """id диалога. Без явного session: owner -> общий 'owner'; web без сессии -> None (история не ведётся, чужие диалоги не смешиваем)."""
    s = getattr(_L, "session", None)
    if s: return re.sub(r"[^\w.-]", "_", s)[:64]
    src = getattr(_L, "source", "owner")
    if src == "owner" or cfg().get("context", {}).get("anonymous_web_history"): return "owner"
    return None

# ───────────────────────── префикс / sys_msg ─────────────────────────
def unfold():
    """Профиль развёртывания ответа: 'gpt' | 'claude'. env NOX_STYLE_UNFOLD > config.unfold > 'gpt'. Неизвестное значение -> 'gpt'."""
    c = cfg(); profs = (c.get("voice") or {}).get("profiles") or {}
    u = (os.environ.get("NOX_STYLE_UNFOLD") or c.get("unfold") or "gpt").strip().lower()
    return u if (u in profs or not profs) else ("gpt" if "gpt" in profs else next(iter(profs)))
def style_text():
    """Стабильный префикс: header + профиль unfold + общие правила (честность/источники/контекст/язык). Легаси voice.system_lines поддержан."""
    v = cfg().get("voice") or {}
    if not v.get("profiles"): return " ".join(v.get("system_lines") or [])
    return " ".join([v.get("header", "МАНЕРА ОТВЕТА.")] + list(v["profiles"].get(unfold()) or []) + list(v.get("common_lines") or []))
def prefix_sha():
    t = style_text()
    return hashlib.sha1(t.encode()).hexdigest()[:10] if t else None
def sys_msg(voice, extra=""):
    """Заменитель common.sys_msg: VOICE + манера (стабильно) + extra (переменное, в конце -> не ломает общий префикс)."""
    st = style_text() if enabled() else ""
    base = voice + (" " + st if st else "")
    return {"role": "system", "content": base + (" " + extra if extra else "")}

# ───────────────────────── выбор шаблона ─────────────────────────
def select_template(q, has_sources=False):
    """-> {'name', 'score', 'scores', 'reason'}. По содержанию запроса; plain = сухой текст (карточка не нужна)."""
    c = cfg(); sel = c.get("selector") or {}; q = (q or "").strip()
    if has_sources and sel.get("research_when_sources", True):
        sc = _scores(q, sel)
        # источники + явный жанр запроса (шаги/сравнение/сводка) -> жанр, иначе статья-исследование
        top = max(sc, key=sc.get) if sc else None
        if top in ("summary", "compare") and sc[top] >= sel.get("min_score", 2):
            return {"name": top, "score": sc[top], "scores": sc, "reason": "sources+" + top}
        return {"name": "research", "score": 9, "scores": sc, "reason": "sources"}
    if (len(q) <= sel.get("plain_max_len", 28) and "?" not in q and not _any(sum((v["patterns"] for v in (sel.get("scores") or {}).values()), []), q)) \
            or _any(sel.get("plain_patterns"), q):
        return {"name": "plain", "score": 0, "scores": {}, "reason": "plain-pattern/short"}
    sc = _scores(q, sel)
    lb = sel.get("long_query_boost") or {}
    if lb and len(q) >= lb.get("min_len", 10 ** 9): sc[lb["template"]] = sc.get(lb["template"], 0) + lb.get("weight", 1)
    if not sc: return {"name": "plain", "score": 0, "scores": {}, "reason": "no-scores"}
    order = ["steps", "compare", "data", "summary", "explain"]          # при равенстве — более специфичный жанр
    top = max(sc, key=lambda k: (sc[k], -order.index(k) if k in order else -9))
    if sc[top] < sel.get("min_score", 2): return {"name": "plain", "score": sc[top], "scores": sc, "reason": "below-min"}
    return {"name": top, "score": sc[top], "scores": sc, "reason": "content"}
def _scores(q, sel):
    out = {}
    for name, spec in (sel.get("scores") or {}).items():
        n = sum(1 for p in spec.get("patterns", ()) if _rx(p).search(q))
        if n: out[name] = n * spec.get("weight", 1)
    return out
def template_instruction(name):
    t = (cfg().get("templates") or {}).get(name) or {}
    return t.get("instruction_" + unfold()) or t.get("instruction", "")

# ───────────────────────── веб-намерение ─────────────────────────
def web_intent(q):
    """-> (wants_web, news). Дёшево, без сети. Решает только намерение; доступность бэкенда проверяет web_research."""
    s = cfg().get("search") or {}
    if not s.get("enabled", True) or os.environ.get("NOX_WEB_SEARCH", "1") == "0": return False, False
    q = q or ""
    if not _any(s.get("web_intent_patterns"), q): return False, False
    return True, _any(s.get("news_patterns"), q)
def _web_available():
    try:
        import web_research; return web_research.available()
    except Exception: return False
def depth_floor(q, d):
    """Для resolve_depth: веб-запрос/презентация идут обычным (не стрим) путём с глубиной >= min_depth_with_sources."""
    if not enabled(): return d
    try:
        w, _ = web_intent(q)
        if (w and _web_available()) or deck_intent(q):
            return max(d, int((cfg().get("search") or {}).get("min_depth_with_sources", 2)))
    except Exception: pass
    return d
def adjust_depth(d):
    st = getattr(_L, "st", None) or {}
    if st.get("sources"): return max(d, int((cfg().get("search") or {}).get("min_depth_with_sources", 2)))
    return d

# ───────────────────────── контекст диалога ─────────────────────────
def _dlg():
    import dialog_ctx; return dialog_ctx
def _standalone_query(q, dlg):
    """Follow-up («а что с ценой?») -> самостоятельный поисковый запрос с учётом диалога."""
    s = cfg().get("search") or {}
    last = dlg.last_user(2) if dlg else []
    if not last: return q
    short = len(q) <= s.get("followup_max_len", 70)
    if not (short and _any(s.get("followup_pronouns"), q)): return q
    try:
        from common import ask
        r = ask("body", [{"role": "system", "content": "Переформулируй последнюю реплику пользователя в ОДИН самостоятельный поисковый запрос (до 12 слов), подставив из контекста то, на что она ссылается. Верни только запрос."},
                         {"role": "user", "content": "Контекст: " + " | ".join(last)[:600] + "\nРеплика: " + q}], max_tokens=40, temp=0.1, timeout=20)
        r = (r or "").strip().strip('"\'«»`')
        if 3 <= len(r) <= 160 and "\n" not in r: return r
    except Exception: pass
    return (last[-1][:120] + " " + q)[:200]

def build(q, extra, ctx):
    """Вызывается из smart_chat._build_ctx. -> (extra2, msgs). Порядок: [system стабильный] + [сводка] + [история] + [user: q + ДЕЛЬТА]."""
    if not enabled(): raise RuntimeError("style-off")
    c = cfg(); cc = c.get("context") or {}
    sid = session_id(); dlg = _dlg().get(sid) if sid else None
    delta = []
    if dlg and dlg.pins: delta.append("Условия пользователя (закреплены в диалоге): " + " ; ".join(dlg.pins[-cc.get("pin_max", 12):]))
    if dlg and (getattr(_L, "source", "owner") == "owner"): _maybe_pin(q, dlg)
    if extra: delta.append(extra.strip())
    # веб
    st = {"template": None, "sources": [], "web": None}
    w, news = web_intent(q)
    if w:
        try:
            import web_research
            sq = _standalone_query(q, dlg)
            r = web_research.research(sq, news=news)
            st["web"] = {"status": r["status"], "backend": r.get("backend"), "query": sq, "news": news, "note": r.get("note")}
            if r["status"] == "OK" and r["sources"]:
                st["sources"] = r["sources"]
                delta.append(r["context"])
            else:
                delta.append("ВЕБ-ПОИСК: нет данных (%s). Не выдумывай актуальные факты, цифры и ссылки; прямо скажи, что актуальных источников получить не удалось, и ответь лишь тем, что знаешь без привязки к дате, с пометкой об этом." % (r.get("note") or r["status"]))
        except Exception as e:
            st["web"] = {"status": "HOLD:" + type(e).__name__}
    tpl = select_template(q, bool(st["sources"])); st["template"] = tpl
    ti = template_instruction(tpl["name"])
    if ti: delta.append(ti)
    st["session"] = sid; _L.st = st
    dtxt = (cc.get("delta_header", "НОВОЕ В ЭТОМ ХОДЕ:") + "\n" + "\n".join(delta)) if delta else ""
    # стабильное ядро: M5 (ctx['core']) уезжает в системное сообщение -> оно меняется только при изменении ядра
    core = (" Ядро: " + " ".join(ctx.get("core") or [])[:600]) if ctx and ctx.get("core") else ""
    msgs = [sys_msg(_voice(), core.strip())]
    if dlg:
        msgs += dlg.messages(cc)
    msgs.append({"role": "user", "content": q + (("\n\n" + dtxt) if dtxt else "")})
    # extra для svod/refine: переменная часть + форма (стиль уже в sys_msg через VOICE)
    extra2 = " ".join(x for x in [extra.strip(), ti, (st["sources"] and _src_note(st["sources"])) or ""] if x)
    if st["sources"]: extra2 += " " + (c.get("search") or {}).get("injection_note", "")
    return extra2.strip(), msgs
def _voice():
    try:
        import common; return common.VOICE
    except Exception: return "Ты — NOX."
def _src_note(srcs):
    return "ИСТОЧНИКИ ХОДА (цитируй только их номерами [n]): " + "; ".join("[%d] %s" % (s["n"], s["title"][:80]) for s in srcs)

def _maybe_pin(q, dlg):
    for p in (cfg().get("context") or {}).get("pin_patterns", ()):
        m = _rx(p).search(q or "")
        if m:
            txt = (m.groups()[-1] or "").strip()
            if len(txt) >= 3: dlg.pin(txt[:300]); return True
    return False

def external_view(msgs):
    """Для внешних старших: без истории диалога (только system + последнее user), если history_to_external=false."""
    try:
        if (cfg().get("context") or {}).get("history_to_external"): return msgs
        if len(msgs) <= 2: return msgs
        return [msgs[0], msgs[-1]]
    except Exception: return msgs

# ───────────────────────── compose ─────────────────────────
_ECH = re.compile(r"```echarts\s*\n(.*?)```", re.S)
_MER = re.compile(r"```mermaid\s*\n(.*?)```", re.S)
def _valid_echarts(src, vr):
    try:
        if any(_rx(p).search(src) for p in vr.get("forbid_in_echarts", ())): return False
        o = json.loads(src)
        if not isinstance(o, dict): return False
        sers = o.get("series"); sers = [sers] if isinstance(sers, dict) else sers
        if not sers: return False
        pts = 0
        for s in sers:
            d = s.get("data") or []
            vals = [(x.get("value") if isinstance(x, dict) else x) for x in d]
            vals = [v[-1] if isinstance(v, list) and v else v for v in vals]
            if not vals or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals): return False
            pts = max(pts, len(vals))
        return vr.get("echarts_min_points", 3) <= pts <= vr.get("echarts_max_points", 60)
    except Exception:
        return False
def _valid_mermaid(src, vr):
    head = src.strip().split("\n", 1)[0].strip()
    ok = any(head.startswith(h) for h in vr.get("mermaid_heads", ()))
    return ok and len(src) < 2500 and not re.search(r"(?i)<script|javascript:|click\s|%%\{|href", src)

def clean_text(t):
    c = cfg().get("cleanup") or {}
    for p in c.get("opener_patterns", ()):
        t2 = _rx(p).sub("", t, count=1)
        if t2 != t and t2.strip():
            t = t2[:1].upper() + t2[1:] if t2 and t2[0].islower() else t2
    for p in c.get("closer_patterns", ()):
        t = _rx(p).sub("", t)
    return t.strip()

def _fix_citations(text, n_sources):
    """[n] с несуществующим номером удаляем (не придумываем источники); без источников — убираем все [n]."""
    def sub(m):
        nums = [int(x) for x in re.findall(r"\d+", m.group(0))]
        keep = [x for x in nums if 1 <= x <= n_sources]
        return ("[" + "][".join(str(x) for x in keep) + "]") if keep else ""
    return re.sub(r"\[(\d{1,2})(?:\s*[,;]\s*\d{1,2})*\]", sub, text)

def sources_block(srcs):
    sb = cfg().get("sources_block") or {}
    if not srcs: return ""
    lines = []
    for s in srcs[:sb.get("max_items", 10)]:
        host = s.get("host") or urlparse(s.get("url", "")).netloc
        date = (" · " + s["date"]) if s.get("date") else ""
        title = re.sub(r"[\[\]\n]", " ", s.get("title") or host)[:120]
        lines.append((sb.get("format") or "{n}. [{title}]({url}) — {host}{date}").format(n=s["n"], title=title, url=s["url"], host=host, date=date))
    return "**" + sb.get("heading", "Источники") + "**\n\n" + "\n".join(lines)

def compose(q, final, d, rewrite=True):
    """Пост-обработка готового ответа. -> (final2, meta). Не добавляет выдуманного: чистит, проверяет визуал и ссылки, дописывает блок источников.
    rewrite=False (стрим): текст не меняем, только meta."""
    if not enabled() or not final: return final, {}
    st = getattr(_L, "st", None) or {}
    srcs = st.get("sources") or []
    tpl = (st.get("template") or select_template(q, bool(srcs)))["name"]
    if d == 0 and not srcs and tpl not in ("steps", "compare"): tpl = "plain" if tpl in ("explain", "data", "summary") and len(final) < 600 else tpl
    vr = cfg().get("visual_rules") or {}
    out = final; notes = []
    if rewrite:
        out = clean_text(out)
        # визуал: невалидное убираем; в plain-карточке графики не нужны
        def ech(m):
            if tpl == "plain" and vr.get("strip_echarts_if_plain", True): notes.append("echarts:plain"); return ""
            if _valid_echarts(m.group(1).strip(), vr): return m.group(0)
            notes.append("echarts:invalid"); return ""
        out = _ECH.sub(ech, out)
        out = _MER.sub(lambda m: m.group(0) if _valid_mermaid(m.group(1), vr) else (notes.append("mermaid:invalid") or ""), out)
        # не больше max_visuals
        vis = list(_ECH.finditer(out)) + list(_MER.finditer(out))
        if len(vis) > vr.get("max_visuals", 2):
            for m in sorted(vis, key=lambda m: m.start(), reverse=True)[:len(vis) - vr.get("max_visuals", 2)]:
                out = out[:m.start()] + out[m.end():]; notes.append("visual:trimmed")
        out = _fix_citations(out, len(srcs))
        out = re.sub(r"\n{3,}", "\n\n", out).strip()
        if srcs and not re.search(r"(?im)^\W*" + re.escape((cfg().get("sources_block") or {}).get("heading", "Источники")) + r"\W*$", out):
            cited = {int(x) for g in re.findall(r"\[(\d{1,2})\]", out) for x in [g]}
            use = [s for s in srcs if s["n"] in cited] or srcs[:5]
            out = out.rstrip() + "\n\n" + sources_block(use)
    meta = {"template": tpl, "meta": {"template": tpl, "unfold": unfold(), "style": prefix_sha(), "notes": notes}}
    if srcs: meta["sources"] = [{k: s.get(k) for k in ("n", "title", "url", "host", "date")} for s in srcs]
    if st.get("web"): meta["web"] = st["web"]
    return out, meta

# ───────────────────────── после хода ─────────────────────────
def after_turn(q, out, source="owner"):
    """Запомнить ход в диалоге (RAM; диск — только при memory_consent) и при необходимости свернуть историю."""
    try:
        if not enabled() or not out or not out.get("final"): return
        sid = session_id()
        if not sid: return
        st = getattr(_L, "st", None) or {}
        _dlg().get(sid).add_turn(q, out["final"], {"template": (st.get("template") or {}).get("name"), "sources": out.get("sources") or []})
    except Exception: pass

# ───────────────────────── презентации ─────────────────────────
def deck_intent(q):
    return _any((cfg().get("deck") or {}).get("intent_patterns"), q or "")
def deck_reply(q, source="owner"):
    """chat(): запрос «сделай презентацию» -> сборка из удержанного контекста. -> dict ответа или None."""
    if not enabled() or not deck_intent(q): return None
    try:
        import deck_builder
        sid = session_id() or "owner"
        r = deck_builder.build(sid, topic=q)
        return {"final": deck_builder.summary_text(r), "path": "deck", "stages": {}, "deck": {k: r.get(k) for k in ("id", "status", "files", "slides", "outline_source")}, "template": "plain"}
    except Exception as e:
        return {"final": "Не смог собрать презентацию: %s. Контекст диалога сохранён; повтори запрос или уточни тему." % type(e).__name__, "path": "HOLD:deck", "stages": {}}

def preview(q, has_sources=False):
    """Без LLM и сети: что выберет селектор + веб-намерение + длина стабильного префикса. Для проверки через мост."""
    w, news = web_intent(q)
    return {"template": select_template(q, has_sources), "web_intent": w, "news": news, "web_backends": (lambda: __import__("web_research").status())() if w else None,
            "deck_intent": deck_intent(q), "unfold": unfold(), "instruction": template_instruction(select_template(q, has_sources)["name"])[:160], "prefix_sha": prefix_sha(), "prefix_chars": len(style_text()), "config": _cfg["path"]}
