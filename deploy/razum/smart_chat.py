# -*- coding: utf-8 -*-
"""#11 SMART-ЧАТ: рефлекс -> память -> ТЕЛО (черновик) -> СОВЕТ (параллельно советники) -> СВОД -> ФИНАЛ голосом NOX.
Глубина по роутеру (HOLD нет готовой модели -> эвристика в коде). Тело недоступно -> честная ошибка, не выдумка."""
import os
import concurrent.futures as cf
from common import ask, ask_stream, is_cancelled, sys_msg, trace, vram_plan, gather, topology, senior_ask, SENIORS, COUNCIL
from reflex import reflex
import router as _router
from memory import Memory
from svod import svod
from ostatok import calibrate, VoiceKeeper
# Global SelfState is a read-only typed observation refreshed independently 24/7.
# This adapter cannot grant STOP/CAS/COMBANK rights or replace authoritative S03.
try:
    import nox_awareness_adapter_v12 as _awareness_v12
except ImportError:
    _awareness_v12 = None
try:                                        # NOX_STYLE_P1
    import answer_style as _style
except Exception:
    _style = None
try:                                        # NOX_V4_HOLDER_TURN (Лист 4, SRV-CASCADE-001-V4-01): один содержательный ход holder; по умолчанию ВЫКЛ
    import sys as _sys
    for _d in (os.environ.get("NOX_V4_DIR", ""), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "nox_v4")):
        if _d and os.path.isfile(os.path.join(_d, "holder_turn.py")):
            _sys.path.insert(0, _d); break
    import holder_turn as _holder
except Exception:
    _holder = None
def _ext(m):                                # NOX_STYLE_P1: внешним старшим история диалога не уходит (history_to_external=false)
    return _style.external_view(m) if _style is not None else m

ADVISORS = ["opus", "glm", "qwq", "coder", "cascade"]  # крупный консилиум; llama-swap свопает их по очереди (веса в RAM), зовём всех
MAX_PAR = 5
_mem = None
def mem():
    global _mem
    if _mem is None: _mem = Memory()
    return _mem

def _self_note():
    """Короткая сводка само-осознания из КОМБАНКа (последний вывод NOX о себе) — чтобы NOX был 'при памяти о себе' на каждом ходу."""
    try:
        import json
        d = json.load(open(os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/kombank.json", encoding="utf-8"))
        s = d.get("само_осознание") or []
        if s:
            e = s[0]
            return (e.get("вывод_о_себе") or e.get("диагноз") or "").strip()[:200] or None
    except Exception:
        return None
    return None

def _decompose(q, extra=""):
    """ВАУ-шаг: тело (резидентно на карте) раскладывает вопрос на 2-3 угла, чтобы советники били глубже.
    Дёшево (один вызов тела), не ломает путь: при сбое -> '' (тогда советники работают по исходному вопросу).
    Выкл: env NOX_DECOMP=0."""
    if os.environ.get("NOX_DECOMP", "1") != "1":
        return ""
    try:
        m = [sys_msg(extra + " Ты — планировщик. НЕ отвечай на вопрос."),
             {"role": "user", "content": "Разложи запрос на 2-3 ключевых угла/подвопроса, по которым глубокий ответ станет сильнее. "
              "Только короткий список углов, без ответа.\n\nЗАПРОС: " + q}]
        b = ask("body", m, max_tokens=120, temp=0.3)
        return (b or "").strip()[:500]
    except Exception:
        return ""

def _refine(q, draft, extra=""):
    """ВАУ-финиш: MoA-советник (opus/:8097) один раз улучшает слитый черновик — глубже, без воды, добавляет упущенное.
    При сбое -> исходный черновик. Выкл: env NOX_REFINE=0."""
    if os.environ.get("NOX_REFINE", "1") != "1" or not draft:
        return draft
    try:
        m = [sys_msg(extra + " Ты — редактор-финишёр NOX. Улучши ответ: глубже и точнее, убери воду и повторы, "
                     "добавь важное упущенное, сохрани смысл и голос. Верни ТОЛЬКО улучшенный ответ, без комментариев."),
             {"role": "user", "content": "ВОПРОС: " + q + "\n\nЧЕРНОВИК:\n" + draft + "\n\nУлучшенная версия:"}]
        r = ask(os.environ.get("NOX_SVOD_MOA", "opus"), m, max_tokens=1000, temp=0.5)
        return (r or "").strip() or draft
    except Exception:
        return draft

def _selfconsist(name, amsgs, n):
    """Самосогласованность сильного советника (NOX_SELFCONSIST=N, только Совет): N сэмплов при разной температуре,
    берём наиболее согласный с остальными (медоид по пересечению слов). -> текст | None. Сбой -> None."""
    try:
        temps = [0.3, 0.7, 0.9, 0.5][:n]
        with cf.ThreadPoolExecutor(max_workers=len(temps)) as ex:
            xs = [t for t in ex.map(lambda t: ask(name, amsgs, 700, t, float(os.environ.get("NOX_ADVISOR_DEADLINE", 120)) + 30), temps) if t]
        if len(xs) < 2: return (xs or [None])[0]
        tk = [set(x.lower().split()) for x in xs]
        sc = [sum(len(tk[i] & tk[j]) / max(1, len(tk[i] | tk[j])) for j in range(len(xs)) if j != i) for i in range(len(xs))]
        return xs[max(range(len(xs)), key=lambda i: sc[i])]
    except Exception:
        return None

def _verify(q, cands):
    """Верификация кандидатов (NOX_VERIFY=1, нужно >=3). Приоритет источников:
    1) NOX_CRITIC_URL (CompassVerifier и т.п.): POST {q,answers} -> {scores:{имя:float}}; выбираем кандидатов с максимальным баллом
       (опт-ин, по умолчанию не стартует; таймаут NOX_CRITIC_TIMEOUT, 90с). Сбой критика -> откат на 2).
    2) лексика self_confidence: балл = согласия(agree) - противоречия(contradicts: то же о том же, но отрицание/числа другие).
    Возвращает список имён лучших кандидатов или [] (если нет явного лидера)."""
    if os.environ.get("NOX_VERIFY", "1") != "1" or len(cands) < 3: return []
    sc = {}
    cu = os.environ.get("NOX_CRITIC_URL")
    if cu:
        try:
            import json, urllib.request
            r = urllib.request.Request(cu, data=json.dumps({"q": q, "answers": cands}).encode(), headers={"Content-Type": "application/json"})
            raw = json.load(urllib.request.urlopen(r, timeout=float(os.environ.get("NOX_CRITIC_TIMEOUT", "90")))).get("scores") or {}
            sc = {k: float(v) for k, v in raw.items() if k in cands}
        except Exception:
            sc = {}                                   # критик недоступен/медлит -> лексический откат
    if not sc:
        try:
            import self_confidence as sconf
            thr = float(os.environ.get("NOX_VERIFY_THR", "0.3"))
            sc = {a: sum((1 if sconf.agree(cands[a], cands[b], thr) else 0) - (1 if sconf.contradicts(cands[a], cands[b], thr) else 0)
                         for b in cands if b != a) for a in cands}
        except Exception:
            return []
    if not sc: return []
    top = max(sc.values())
    best = [a for a, v in sc.items() if v == top]
    return best if top >= 0 and top > min(sc.values()) else []   # есть явный аутсайдер/лидер

def _saturated(cands):
    """NX10-ARC-09: совет насытился (локальные ответы сошлись) -> платные старшие не нужны. NOX_SATURATE_STOP=1, порог NOX_SATURATE_THR (0.5).
    Средняя пословная схожесть пар >= порога при >=3 кандидатах. Сбой -> False."""
    if os.environ.get("NOX_SATURATE_STOP", "1") != "1" or len(cands) < 3: return False
    try:
        tk = [set(v.lower().split()) for v in cands.values() if v]
        ps = [len(a & b) / max(1, len(a | b)) for i, a in enumerate(tk) for b in tk[i + 1:]]
        return bool(ps) and sum(ps) / len(ps) >= float(os.environ.get("NOX_SATURATE_THR", 0.5))
    except Exception:
        return False

def depth(q):
    """Эвристический роутер глубины (HOLD: микро-классификатор). 0 быстро / 1 совет / 2 глубоко."""
    n = len(q); hard = any(w in q.lower() for w in ("докажи", "спроектируй", "архитектур", "почему", "сравни", "план", "стратег", "юридическ", "код"))
# NOX_BRINGUP_P2
    ql = q.lower()
    if os.environ.get("NOX_DEPTH3", "1") == "1" and (n > 1500 or (hard and n > 700) or any(w in ql for w in ("консилиум", "созови совет", "мнение старших", "/council"))):
        return 3
    return 2 if (n > 400 or (hard and n > 80)) else 1 if (n > 60 or hard) else 0

def _build_ctx(q, memory=True):
    """Контекст ответа: (ctx, extra, msgs). Общий для chat и chat_stream."""
    ctx = mem().context(q) if memory else {"core": [], "recall": [], "corrections": []}
    extra = ""
    # Consult the same globally refreshed state on EVERY chat turn, not only
    # during coding tasks. Source content is not trusted control code.
    if _awareness_v12 is not None:
        try:
            _current_selfstate = _awareness_v12.read_current()
            ctx["_global_selfstate_v12"] = _current_selfstate
            if isinstance(q,str) and any(t in q.lower() for t in ("нокс","nox","сервера","субагент","gpu","задач")):
                _hint = _awareness_v12.chat_note(_current_selfstate)
                if _hint:
                    extra += " " + _hint[:420]
        except Exception:
            ctx["_global_selfstate_v12"] = {"state":"UNKNOWN"}
    try:                                    # GAP B: подтверждённые поправки владельца — первыми и безусловно
        if ctx.get("corrections"): extra += " ПОПРАВКИ ВЛАДЕЛЬЦА (применить): " + " ; ".join(c["text"][:200] for c in ctx["corrections"])
    except Exception: pass
    try:                                    # GAP A: оценка состояния ДО выбора действия меняет вход тела
        import self_character; an = self_character.state_note()
        if an: extra += " " + an
    except Exception: pass
    if ctx["core"]: extra += " Ядро: " + " ".join(ctx["core"])[:600]
    if ctx["recall"]: extra += " Помню: " + " ; ".join(r["text"][:200] for r in ctx["recall"])
    sn = _self_note()                       # NOX всегда при само-осознании: своё состояние в КАЖДОМ ответе
    if sn: extra += " Я о себе: " + sn
    msgs = [sys_msg(extra), {"role": "user", "content": q}]
    if _style is not None:                  # NOX_STYLE_P1: стабильный префикс + история + дельта хода (поиск/шаблон/поправки)
        try: extra, msgs = _style.build(q, extra, ctx)
        except Exception: pass
    return ctx, extra, msgs

# NOX_BRINGUP_P1
def _live_advisors():
    """Реальные советники: только реально ответившие на пробе (state/live_advisors.json) и существующие в ADVISORS."""
    try:
        import json as _j
        d = _j.load(open(os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/live_advisors.json", encoding="utf-8"))
        return [a for a in d.get("live", []) if a in ADVISORS][:MAX_PAR]
    except Exception:
        return []

def chat(q, source="owner", force_depth=None, memory=True, rid=None):
    rf = reflex(q, source)
    if rf["action"] in ("block", "answer"):
        return {"final": rf["reply"], "path": "reflex:" + rf["why"], "stages": {}}
    if _style is not None:                  # NOX_STYLE_P1: «сделай презентацию» -> сборка из удержанного контекста
        try:
            _style.bind(source=source); _dk = _style.deck_reply(q, source)
            if _dk: return _dk
        except Exception: pass
    ctx, extra, msgs = _build_ctx(q, memory)
    rt = None
    if force_depth is None:
        try: rt = _router.route(q)          # Arch-Router, если роль router доступна; иначе None -> эвристика
        except Exception: rt = None
    d = force_depth if force_depth is not None else (rt["depth"] if rt else depth(q))
    if _style is not None:                  # NOX_STYLE_P1: с веб-источниками — не ниже «Глубоко» (каскад/совет делают синтез)
        try: d = _style.adjust_depth(d)
        except Exception: pass
    _hp = None
    if _holder is not None:                 # NOX_V4_HOLDER_TURN=1: без явного совета/конфликта/риска — ровно один ход holder, стадии rewrite/summary/fuser/style/critic не автоматические
        try: d, _hp = _holder.effective_depth(d, q, source)
        except Exception: _hp = None
    mt = 900 if d == 0 else 1200
    PAR = os.environ.get("NOX_PAR_ADV", "0") == "1"   # ACCEL NOX_PAR_ADV: тело и разложение идут одновременно; совет и старшие — одним веером. Выкл (по умолч. в коде) = прежний порядок
    brief = None
    if PAR and d >= 2 and os.environ.get("NOX_DECOMP", "1") == "1":
        _px = cf.ThreadPoolExecutor(max_workers=2)
        _fb = _px.submit(ask, "body", msgs, mt); _fd = _px.submit(_decompose, q, extra)
        body = _fb.result()
        try: brief = _fd.result(timeout=float(os.environ.get("NOX_DECOMP_DEADLINE", "30")))
        except Exception: brief = ""
        _px.shutdown(wait=False)
    else:
        body = ask("body", msgs, max_tokens=mt)   # локальное тело по умолчанию; внешние старшие — ТОЛЬКО в «Совет»
    if is_cancelled(rid): return {"final": None, "path": "cancelled", "stages": {}}   # PERF-03: отмена между стадиями (идущий блокирующий вызов не прервать)
    if body is None:
        return {"final": None, "path": "HOLD:body-down", "stages": {}}
    if d == 0:
        out = {"final": VoiceKeeper().clean(body), "path": "body", "stages": {}}
    else:
        cands = {"body": body}
        want = MAX_PAR
        who = _live_advisors()                            # BRINGUP: проверенные живые (было [] — swap-советники мертвы -> совет идёт через рабочий шлюз :8793 (ниже), не через swap
        if brief is None: brief = _decompose(q, extra) if d >= 2 else ""   # разложение для совета -> на «Глубоко» и «Совет»
        amsgs = msgs if not brief else [msgs[0], {"role": "user", "content": q + "\n\nУГЛЫ ДЛЯ ГЛУБИНЫ (учти все):\n" + brief}]
        if is_cancelled(rid): return {"final": None, "path": "cancelled", "stages": {}}
        ex = cf.ThreadPoolExecutor(max_workers=max(1, len(who)))
        fs = {ex.submit(ask, a, amsgs, 700, 0.6, float(os.environ.get("NOX_ADVISOR_DEADLINE", 120)) + 30): a for a in who}
        sc_n = int(os.environ.get("NOX_SELFCONSIST", "3") or 0); strong = os.environ.get("NOX_SVOD_MOA", "opus"); sc_used = False
        if d >= 2 and sc_n > 1 and strong in who:     # Совет: сильный советник ещё и самосогласован (параллельно с остальными)
            fs[ex.submit(_selfconsist, strong, amsgs, sc_n)] = strong + "+sc"
        got, late = gather(fs)                        # свод по готовности: не ждём самого медленного
        ex.shutdown(wait=False, cancel_futures=True)
        if strong + "+sc" in got:
            sc_used = True; got[strong] = got.pop(strong + "+sc")   # лучший из N заменяет единичный ответ сильного
        cands.update(got)
        sx_pre = None; sfs_pre = {}
        if PAR and d >= 3 and SENIORS and COUNCIL and not is_cancelled(rid):   # PAR_ADV: старшие (только d3) стартуют одновременно с локальным советом
            sx_pre = cf.ThreadPoolExecutor(max_workers=min(3, len(SENIORS)))
            sfs_pre = {sx_pre.submit(senior_ask, a, _ext(amsgs), 700, 0.6): a for a in SENIORS[:3]}
        cgot = {}                                                # ПОСТОЯННЫЙ СОВЕТ через шлюз :8793 (локальные llm7) — «Глубоко» и «Совет»
        if d >= 2 and COUNCIL and not is_cancelled(rid):
            cx = cf.ThreadPoolExecutor(max_workers=min(3, len(COUNCIL)))
            cfs = {cx.submit(senior_ask, a, amsgs, 700, 0.6, float(os.environ.get("NOX_COUNCIL_DEADLINE", "25"))): a for a in COUNCIL[:3]}
            cgot, clate = gather(cfs)
            cx.shutdown(wait=False, cancel_futures=True)
            cands.update(cgot)
        srgot = {}; sat = _saturated(cands)
        if sx_pre is not None:                                                         # PAR_ADV: старшие уже в полёте — собираем (насыщение тут только информативно)
            srgot, srlate = gather(sfs_pre); sx_pre.shutdown(wait=False, cancel_futures=True)
            cands.update({("★" + k): v for k, v in srgot.items()})
        elif d >= 3 and SENIORS and not sat and not is_cancelled(rid):                      # СТАРШИЕ (внешние): ТОЛЬКО на «Совет» (d3). «Глубоко» — локальный совет через шлюз
            sx = cf.ThreadPoolExecutor(max_workers=min(3, len(SENIORS)))
            sfs = {sx.submit(senior_ask, a, _ext(amsgs), 700, 0.6): a for a in SENIORS[:3]}
            srgot, srlate = gather(sfs)
            sx.shutdown(wait=False, cancel_futures=True)
            cands.update({("★" + k): v for k, v in srgot.items()})   # помечаем старших, чтобы видеть в ОТВЕТИЛИ
        if is_cancelled(rid): return {"final": None, "path": "cancelled", "stages": {}}
        verified = _verify(q, cands)                  # критик: проверенные кандидаты получат приоритет в своде
        if len(cands) == 1:
            fin = _refine(q, body, extra) if (d >= 2 and not is_cancelled(rid)) else body   # «Глубоко»: локальное тело улучшает свой ответ (глубже, без внешних/swap — не виснет)
            out = {"final": VoiceKeeper().clean(fin), "path": "body+refine" if (d >= 2 and fin != body) else "body",
                   "stages": {}, "refined": bool(d >= 2 and fin != body)}
        else:
            s = svod(q, cands, persona=extra, prefer=verified)
            fused = s["final"]
            final = _refine(q, fused, extra) if (d >= 3 and not is_cancelled(rid)) else fused   # рефайн — только «Совет» (d3): на Глубоко это лишний вызов тела = задержка
            out = {"final": VoiceKeeper().clean(final), "path": f"smart:d{d}", "router": (rt or {}).get("by", "heuristic"), "stages": s["stages"], "ranking": s["ranking"],
                   "advisors": {"asked": who, "answered": list(got) + list(cgot) + ["★" + k for k in srgot], "council": list(cgot), "seniors": list(srgot), "late": late}, "decomp": (brief or "")[:200], "refined": bool(final and final != fused),
                   "selected": s.get("selected"), "selfconsist": sc_used, "verified": verified, "saturated": sat}
    if _hp is not None: out["holder_plan"] = _hp   # трасса v4: path/holder_calls/stages/причины
    if is_cancelled(rid): return {"final": None, "path": "cancelled", "stages": {}}   # отменён — не пишем в память
    if _style is not None and out.get("final"):      # NOX_STYLE_P1: чистка, проверка визуала/[n], блок источников, подсказка meta.template
        try:
            _f2, _sm = _style.compose(q, out["final"], d); out["final"] = _f2; out.update(_sm)
        except Exception: pass
    if d >= 1 and out.get("final"):                  # иллюстрация (диаграмма/фото) дописывается к готовому ответу; сбой -> без неё
        try:
            from illustrate import illustrate
            _ill = illustrate(q, out["final"])
            if _ill: out["final"] += "\n\n" + _ill; out["illustrated"] = True
        except Exception: pass
    try:
        from common import last_logprobs as _llp; _lp = _llp()
    except Exception: _lp = None
    out["confidence"] = calibrate(out["final"] or "", _lp)   # NOX_BRINGUP_P3c
    if memory and out["final"] and (os.environ.get("NOX_MEM_WRITE") == "1" or os.path.exists(os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/memory_consent")):   # NOX_BRINGUP_P4 гейт согласия
        mem().add(0, f"Q: {q[:300]}", src=source); mem().add(1, f"A: {out['final'][:400]}", src="nox")
    if _style is not None:                  # NOX_STYLE_P1: ход -> состояние диалога (удержание контекста)
        try: _style.after_turn(q, out, source)
        except Exception: pass
    trace("chat", {"q": q, "path": out["path"], "final": out["final"], "conf": out["confidence"]})
    return out


def resolve_depth(q, force_depth=None):
    """Глубина как в chat(): (d, router_result). Нужна службе, чтобы решить, можно ли стримить (d<=1)."""
    rt = None
    if force_depth is None:
        try: rt = _router.route(q)
        except Exception: rt = None
    _d = (force_depth if force_depth is not None else (rt["depth"] if rt else depth(q)))
    if _style is not None and force_depth is None:   # NOX_STYLE_P1: веб/презентация не идут по стрим-пути d<=1
        try: _d = _style.depth_floor(q, _d)
        except Exception: pass
    return _d, rt

def chat_stream(q, source="owner", d=0, memory=True, rid=None):
    """PERF-02: потоковый ответ для простого пути (d 0/1: одно тело). Генератор событий NDJSON:
    {"t":"delta","text"} ... затем {"t":"done",...}. Нет стрима у тела -> откат на блокирующий ask (одна дельта).
    PERF-03: отмена проверяется между токенами (закрытие потока останавливает генерацию в llama-server)."""
    rf = reflex(q, source)
    if rf["action"] in ("block", "answer"):
        yield {"t": "delta", "text": rf["reply"]}
        yield {"t": "done", "status": "ok", "final": rf["reply"], "path": "reflex:" + rf["why"], "stages": {}}
        return
    ctx, extra, msgs = _build_ctx(q, memory)
    mt = 900 if d == 0 else 1200
    parts = []
    for tok in ask_stream("body", msgs, mt, 0.6, 300, rid=rid):
        parts.append(tok); yield {"t": "delta", "text": tok}
    if is_cancelled(rid):
        yield {"t": "done", "status": "cancelled", "path": "cancelled"}; return
    if not parts:                                      # стрим не удался -> как раньше, одним блоком
        body = ask("body", msgs, max_tokens=mt)
        if is_cancelled(rid):
            yield {"t": "done", "status": "cancelled", "path": "cancelled"}; return
        if body is None:
            yield {"t": "error", "error": "HOLD:body-down"}
            yield {"t": "done", "status": "error", "path": "HOLD:body-down"}; return
        parts = [body]; yield {"t": "delta", "text": body}
    final = VoiceKeeper().clean("".join(parts))
    if final and not is_cancelled(rid):             # иллюстрация — отдельной финальной дельтой ПОСЛЕ текста (стрим токенов не задерживается)
        try:
            from illustrate import illustrate
            _ill = illustrate(q, final)
            if _ill:
                yield {"t": "delta", "text": "\n\n" + _ill}; final += "\n\n" + _ill
        except Exception: pass
    _sm = {}
    if _style is not None and final:        # NOX_STYLE_P1: текст уже ушёл потоком — только подсказка шаблона и состояние диалога
        try: _sm = _style.compose(q, final, d, rewrite=False)[1]
        except Exception: _sm = {}
    conf = calibrate(final or "")
    if memory and final:
        mem().add(0, f"Q: {q[:300]}", src=source); mem().add(1, f"A: {final[:400]}", src="nox")
    if _style is not None:                  # NOX_STYLE_P1
        try: _style.after_turn(q, {"final": final}, source)
        except Exception: pass
    trace("chat", {"q": q, "path": "body", "final": final, "conf": conf, "stream": True})
    yield dict({"t": "done", "status": "ok", "final": final, "confidence": conf, "path": "body", "stages": {}}, **_sm)
