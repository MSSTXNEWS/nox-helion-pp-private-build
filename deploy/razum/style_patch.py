# -*- coding: utf-8 -*-
"""Идемпотентный патчер хуков answer_style в живые модули razum (маркер NOX_STYLE_P1). Использование:
  python3 style_patch.py <dir_with_razum_py> [--check]
Каждый патч: (имя, старый фрагмент, новый фрагмент, обязательный). Нет якоря и нет маркера -> обязательный патч = отказ всей установки (ничего не пишем),
необязательный = SKIP с причиной. Результат: JSON-отчёт в stdout. stdlib."""
import json, os, sys

M = "NOX_STYLE_P1"
PATCHES = {
 "common.py": [
  ("sys_msg", '''def sys_msg(extra=""):
    return {"role": "system", "content": VOICE + (" " + extra if extra else "")}
''', '''def sys_msg(extra=""):
    try:                                   # NOX_STYLE_P1: манера ответа из answer_style.json (стабильный префикс; extra — в конце)
        import answer_style as _as
        return _as.sys_msg(VOICE, extra)
    except Exception:
        return {"role": "system", "content": VOICE + (" " + extra if extra else "")}
''', True)],
 "smart_chat.py": [
  ("import", '''from ostatok import calibrate, VoiceKeeper
''', '''from ostatok import calibrate, VoiceKeeper
try:                                        # NOX_STYLE_P1
    import answer_style as _style
except Exception:
    _style = None
def _ext(m):                                # NOX_STYLE_P1: внешним старшим история диалога не уходит (history_to_external=false)
    return _style.external_view(m) if _style is not None else m
''', True),
  ("build_ctx", '''    msgs = [sys_msg(extra), {"role": "user", "content": q}]
    return ctx, extra, msgs
''', '''    msgs = [sys_msg(extra), {"role": "user", "content": q}]
    if _style is not None:                  # NOX_STYLE_P1: стабильный префикс + история + дельта хода (поиск/шаблон/поправки)
        try: extra, msgs = _style.build(q, extra, ctx)
        except Exception: pass
    return ctx, extra, msgs
''', True),
  ("deck_intent", '''    ctx, extra, msgs = _build_ctx(q, memory)
    rt = None
    if force_depth is None:
        try: rt = _router.route(q)''', '''    if _style is not None:                  # NOX_STYLE_P1: «сделай презентацию» -> сборка из удержанного контекста
        try:
            _style.bind(source=source); _dk = _style.deck_reply(q, source)
            if _dk: return _dk
        except Exception: pass
    ctx, extra, msgs = _build_ctx(q, memory)
    rt = None
    if force_depth is None:
        try: rt = _router.route(q)''', True),
  ("adjust_depth", '''    d = force_depth if force_depth is not None else (rt["depth"] if rt else depth(q))
    mt = 900 if d == 0 else 1200
    PAR =''', '''    d = force_depth if force_depth is not None else (rt["depth"] if rt else depth(q))
    if _style is not None:                  # NOX_STYLE_P1: с веб-источниками — не ниже «Глубоко» (каскад/совет делают синтез)
        try: d = _style.adjust_depth(d)
        except Exception: pass
    mt = 900 if d == 0 else 1200
    PAR =''', True),
  ("ext_pre", "sx_pre.submit(senior_ask, a, amsgs, 700, 0.6)", "sx_pre.submit(senior_ask, a, _ext(amsgs), 700, 0.6)", False),
  ("ext_main", "sx.submit(senior_ask, a, amsgs, 700, 0.6)", "sx.submit(senior_ask, a, _ext(amsgs), 700, 0.6)", False),
  ("compose", '''    if d >= 1 and out.get("final"):                  # иллюстрация (диаграмма/фото) дописывается к готовому ответу; сбой -> без неё''',
   '''    if _style is not None and out.get("final"):      # NOX_STYLE_P1: чистка, проверка визуала/[n], блок источников, подсказка meta.template
        try:
            _f2, _sm = _style.compose(q, out["final"], d); out["final"] = _f2; out.update(_sm)
        except Exception: pass
    if d >= 1 and out.get("final"):                  # иллюстрация (диаграмма/фото) дописывается к готовому ответу; сбой -> без неё''', True),
  ("after_turn", '''    trace("chat", {"q": q, "path": out["path"], "final": out["final"], "conf": out["confidence"]})''',
   '''    if _style is not None:                  # NOX_STYLE_P1: ход -> состояние диалога (удержание контекста)
        try: _style.after_turn(q, out, source)
        except Exception: pass
    trace("chat", {"q": q, "path": out["path"], "final": out["final"], "conf": out["confidence"]})''', True),
  ("resolve_depth", '''    return (force_depth if force_depth is not None else (rt["depth"] if rt else depth(q))), rt''',
   '''    _d = (force_depth if force_depth is not None else (rt["depth"] if rt else depth(q)))
    if _style is not None and force_depth is None:   # NOX_STYLE_P1: веб/презентация не идут по стрим-пути d<=1
        try: _d = _style.depth_floor(q, _d)
        except Exception: pass
    return _d, rt''', True),
  ("stream_meta", '''    conf = calibrate(final or "")
    if memory and final:''', '''    _sm = {}
    if _style is not None and final:        # NOX_STYLE_P1: текст уже ушёл потоком — только подсказка шаблона и состояние диалога
        try: _sm = _style.compose(q, final, d, rewrite=False)[1]
        except Exception: _sm = {}
    conf = calibrate(final or "")
    if memory and final:''', True),
  ("stream_done", '''    trace("chat", {"q": q, "path": "body", "final": final, "conf": conf, "stream": True})
    yield {"t": "done", "status": "ok", "final": final, "confidence": conf, "path": "body", "stages": {}}''',
   '''    if _style is not None:                  # NOX_STYLE_P1
        try: _style.after_turn(q, {"final": final}, source)
        except Exception: pass
    trace("chat", {"q": q, "path": "body", "final": final, "conf": conf, "stream": True})
    yield dict({"t": "done", "status": "ok", "final": final, "confidence": conf, "path": "body", "stages": {}}, **_sm)''', True)],
 "razum_service.py": [
  ("import", '''import selfimprove, smart_chat, reflex, svod as S, council_bridge, integrate_work
''', '''import selfimprove, smart_chat, reflex, svod as S, council_bridge, integrate_work
try:                                        # NOX_STYLE_P1: манера ответа / веб-исследование / презентации (сбой импорта -> HOLD, готовое не ломается)
    import answer_style, web_research, deck_builder, dialog_ctx
except Exception as _e:
    answer_style = web_research = deck_builder = dialog_ctx = None
''', True),
  ("bind", '''        if p in ("/chat", "/council"): C.touch_chat()
''', '''        if p in ("/chat", "/council"): C.touch_chat()
        if p == "/chat" and answer_style is not None:     # NOX_STYLE_P1: сессия диалога для удержания контекста
            try: answer_style.bind(session=b.get("session") or b.get("sid"), source=b.get("source", "owner"))
            except Exception: pass
''', True),
  ("get_routes", '''        if u.path == "/absorb": return self._j(selfimprove.absorb())
''', '''        if u.path == "/style/status" and answer_style is not None:    # NOX_STYLE_P1
            try: return self._j(dict(answer_style.status(), web=web_research.status()))
            except Exception as e: return self._j({"status": "HOLD", "why": type(e).__name__})
        if u.path == "/decks" and deck_builder is not None: return self._j({"decks": deck_builder.list_decks()})
        if u.path == "/dialog" and dialog_ctx is not None:
            sid = parse_qs(u.query).get("session", ["owner"])[0]; return self._j(dialog_ctx.snapshot(sid))
        if u.path == "/absorb": return self._j(selfimprove.absorb())
''', True),
  ("post_routes", '''            if p == "/svod":
''', '''            if answer_style is not None and p == "/style/preview":     # NOX_STYLE_P1: без LLM и сети — что выберет селектор
                return self._j(answer_style.preview(b.get("q", ""), bool(b.get("has_sources"))))
            if web_research is not None and p == "/research":
                _w, _n = answer_style.web_intent(b.get("q", "")) if answer_style is not None else (True, False)
                return self._j(web_research.research(b.get("q", ""), news=bool(b.get("news", _n))))
            if deck_builder is not None and p == "/deck":
                return self._j(deck_builder.build(str(b.get("session") or "owner"), b.get("topic", ""), b.get("slides"), b.get("audience")))
            if dialog_ctx is not None and p == "/dialog/pin":
                dialog_ctx.get(str(b.get("session") or "owner")).pin(str(b.get("text", ""))); return self._j({"ok": True})
            if p == "/svod":
''', True)],
 "web_bridge.py": [
  ("session", '''body = json.dumps({"q": q, "source": payload.get("source", "web"), "depth": payload.get("depth")}).encode()''',
   '''body = json.dumps({"q": q, "source": payload.get("source", "web"), "depth": payload.get("depth"), "session": payload.get("session")}).encode()   # NOX_STYLE_P1''', False)],
 "illustrate.py": [
  ("echarts_skip", '''    if len(a) < 200 or "```mermaid" in a or "![" in a: return None''',
   '''    if len(a) < 200 or "```mermaid" in a or "```echarts" in a or "![" in a: return None   # NOX_STYLE_P1''', False)],
}

def apply(d, check=False):
    rep = {"dir": d, "files": {}, "ok": True, "errors": []}
    new = {}
    for fn, plist in PATCHES.items():
        p = os.path.join(d, fn)
        if not os.path.exists(p):
            rep["files"][fn] = "absent"
            if fn in ("common.py", "smart_chat.py", "razum_service.py"): rep["ok"] = False; rep["errors"].append("нет файла " + fn)
            continue
        src = open(p, encoding="utf-8").read(); out = src; res = {}
        for name, old, newt, req in plist:
            if newt in out or (M in old and old in out): res[name] = "already"; continue
            if old in out:
                if out.count(old) > 1 and name not in ("ext_pre", "ext_main"): res[name] = "ambiguous"; (rep["errors"].append("%s:%s неоднозначный якорь" % (fn, name)), rep.update(ok=False)) if req else None; continue
                out = out.replace(old, newt); res[name] = "applied"
            else:
                res[name] = "ANCHOR-MISSING"
                if req: rep["ok"] = False; rep["errors"].append("%s:%s якорь не найден" % (fn, name))
        rep["files"][fn] = res
        if out != src: new[p] = out
    if rep["ok"] and not check:
        for p, t in new.items():
            tmp = p + ".style_tmp"; open(tmp, "w", encoding="utf-8").write(t); os.replace(tmp, p)
    rep["changed"] = sorted(os.path.basename(p) for p in new) if rep["ok"] else []
    return rep

if __name__ == "__main__":
    r = apply(sys.argv[1], "--check" in sys.argv)
    print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(0 if r["ok"] else 2)
