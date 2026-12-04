# -*- coding: utf-8 -*-
"""Служба разума NOX (stdlib): :8790  POST /chat {q[,stream,id]} | POST /chat/stop {id} | POST /svod {q,cands} | POST /reflex {text,source}
POST /memory/add | GET /memory/recall?q= | POST /memory/sleep | POST /council {q,profile} (SSE) | GET /work[?detail=1] | GET /health"""
import json, os, sys, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import selfimprove, smart_chat, reflex, svod as S, council_bridge, integrate_work
try:                                        # NOX_STYLE_P1: манера ответа / веб-исследование / презентации (сбой импорта -> HOLD, готовое не ломается)
    import answer_style, web_research, deck_builder, dialog_ctx
except Exception as _e:
    answer_style = web_research = deck_builder = dialog_ctx = None
from common import ask, sys_msg
import common as C

PORT = int(os.environ.get("NOX_RAZUM_PORT", "8790"))
STREAM_ON = os.environ.get("NOX_STREAM", "1") != "0"   # PERF-02: потоковый /chat (выкл -> как раньше)
def _sum(lines):
    return ask("body", [sys_msg(), {"role": "user", "content": "Сожми в 3-5 предложений:\n" + "\n".join(lines)[:6000]}], 300)

def brain_status():
    """Компактный живой статус мозга: роли ACTIVE/HOLD, докачка, свободно ГБ, совет. Нет данных -> честный HOLD."""
    import shutil
    def jl(p):
        try: return json.load(open(p, encoding="utf-8"))
        except Exception: return None
    rep = jl(os.environ.get("NOX_INTEGRATION_REPORT") or (C.STATE + "/integration_report.json"))
    if not rep: return {"state": "HOLD", "advice": "нет integration_report: запусти deploy/nox_bringup.sh"}
    closed = rep.get("roles_closed") or {}; missing = rep.get("roles_missing") or []; wait = rep.get("waiting_for_download") or []
    roles = {k: "ACTIVE" for k in closed}; roles.update({k: "HOLD" for k in missing})
    try: free = round(shutil.disk_usage(C.ROOT if os.path.isdir(C.ROOT) else "/").free / 1e9, 1)
    except Exception: free = None
    if rep.get("swap") != "up": advice = "swap не отвечает: nox_bringup.sh (рестарт swap)"
    elif missing: advice = "нет моделей ролей %s: докачка/вытеснение (nox_bringup.sh)" % ",".join(missing[:5])
    elif wait: advice = "ждут докачки: %d" % len(wait)
    else: advice = "всё закрыто"
    return {"state": "ACTIVE" if rep.get("swap") == "up" and rep.get("body") == "up" else "HOLD", "body": rep.get("body"), "swap": rep.get("swap"),
            "roles": roles, "active": len(closed), "hold": len(missing), "waiting_download": len(wait), "waiting_first": [w.get("name") for w in wait[:5]],
            "free_gb": free, "advice": advice, "ts": rep.get("ts")}

# ---- канон v10 P1: подключение библиотек (ledger/Guard/свод/reasoning); любая ошибка импорта -> HOLD, готовое не ломается ------------
CANON_MODS = ("reasoning", "reasoning2", "provenance", "svod_nli", "svod_ext", "actions", "ledger", "passport", "passk", "cancel", "council_events", "planner", "selfcore", "depgraph", "evals", "projmem", "forecast_p03", "council_run", "longctx", "abilities_reason", "abilities_memory", "abilities_plan", "abilities_self", "abilities_reason2", "abilities_mem2", "abilities_selfbuild", "abilities_soul", "abilities_mind4", "abilities_mind5", "abilities_soul3", "abilities_registry")
def _ledger():
    import ledger
    return ledger.OpLedger(os.environ.get("NOX_LEDGER_DIR") or (C.STATE + "/ledger"))
def canon_status():
    import importlib
    mods = {}
    for m in CANON_MODS:
        try: importlib.import_module(m); mods[m] = "ok"
        except Exception as e: mods[m] = "HOLD:" + type(e).__name__
    out = {"modules": mods}
    try:
        lg = _ledger(); rec = lg.recover(); out["ledger"] = {"ok": len(rec["ok"]), "corrupt": rec["corrupt"], "unknown_to_reconcile": rec["unknown"]}; lg.close()
    except Exception as e: out["ledger"] = "HOLD:" + type(e).__name__
    return out
def canon_ledger(b):
    """Идемпотентная запись под ключом операции: повтор -> та же квитанция, один эффект; тот же ключ с иным содержимым -> CONFLICT."""
    key, payload = b.get("key"), b.get("payload")
    if not key or payload is None: return {"error": "нужны key и payload"}
    lg = _ledger()
    try: return lg.run(str(key), payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False, sort_keys=True))
    finally: lg.close()
def canon_guard(b):
    """Проверка прав/проекта/версии БЕЗ исполнения (сухой прогон Guard.check): отказ -> причина, допуск -> allow."""
    import actions
    g = actions.Guard(b.get("project"), b.get("version"), b.get("granted") or ()); g.stopped = bool(b.get("stopped"))
    why = g.check(b.get("task") or {}); return {"allow": why is None, "why": why, "effects": 0}

def canon_panel(b):
    """Панель консилиума: проверка модели×волны (2..10 × 1..20) и ёмкость; стейтлесс, 0 эффектов."""
    import council_run; return council_run.panel(b.get("models"), b.get("waves"))
def canon_next_wave(b):
    """Решение о следующей волне по списку пробелов (стейтлесс, 0 эффектов)."""
    import council_run
    r = council_run.Run(b.get("q", ""), sources=b.get("sources") or ())
    for q in b.get("closed") or (): r.close_question(q)
    return r.next_wave(b.get("gaps") or [], b.get("budget_left", 0), b.get("rights") or ())

def canon_ability(name, b):
    """Стейтлесс-ворота самодописания/ума (0 побочных эффектов, кроме проверки зон): gate M121, zone M128 (только проверка), consistency M006, totals M200."""
    if name == "gate":
        import abilities_selfbuild as X; return X.gate(b["candidate"], b.get("threshold", 0.85), b.get("required", ()), b.get("baseline"), b.get("max_drop", 0.0))
    if name == "zone":
        import abilities_selfbuild as X; return X.zone_check(b["path"], b.get("allowed", []), b.get("denied", []))
    if name == "consistency":
        import abilities_reason2 as X; return X.consistency(b["passes"])
    if name == "totals":
        import abilities_mem2 as X; return X.check_totals([tuple(r) for r in b["rows"]], b.get("text", ""))
    T = _CANON_STATELESS.get(name)
    if T: return T(b)
    return {"error": "неизвестная способность"}

def _cs():
    """Стейтлесс-ручки M/S заходa 3 (0 эффектов): /canon/ability/<имя>."""
    import abilities_mind3 as X, abilities_soul2 as Y
    return {
        "numbers": lambda b: X.audit_numbers(b["answer"], b.get("given", ""), b.get("computed", ()), b.get("ranges", ())),
        "layout": lambda b: {"text": X.fix_layout(b["text"])},
        "ambiguity": lambda b: X.ambiguity_decision(b["kind"], b.get("reversible", True), b.get("candidates", 1), b.get("external", False)),
        "questions": lambda b: X.owner_questions(b["required"], b.get("approved", {}), b.get("requested", {}), b.get("defaults", {})),
        "stake": lambda b: X.stake(b),
        "canon_check": lambda b: X.canon_check(b["requirements"], b.get("tags", ())),
        "attention": lambda b: X.attention_pack(b["items"], b["budget"]),
        "profile": lambda b: X.profile(b["stages"], b.get("wall_ms"), b.get("sequential", True)),
        "identity": lambda b: X.identity_guard(b["original"], b["rewritten"], b.get("evidence_numbers", ())),
        "passport": lambda b: X.decision_passport(b.get("choice"), b.get("alternatives"), b.get("argument"), b.get("owner"), b.get("review_when")),
        "fact_for_date": lambda b: X.fact_for_date(b["editions"], b["date"]),
        "anomaly": lambda b: X.detect_anomaly({k: [tuple(p) for p in v] for k, v in b["series"].items()}, b["limit"]),
        "subgoals": lambda b: X.subgoals(b["request"]),
        "presend": lambda b: X.presend_check(b["candidate"], b.get("required", ())),
        "path": lambda b: X.diagnose_path(b["generation_ok"], b.get("receipt")),
        "disagree": lambda b: Y.disagree_check(b["claim"]),
        "drift": lambda b: Y.drift_guard(b["old"], b["new"]),
        "verdict": lambda b: X.selfplay_verdict(b["claim"], b.get("a"), b.get("b")),
    }
def _cs4():
    """Стейтлесс-ручки M/S захода 4 (0 эффектов): /canon/ability/<имя>. Сбой импорта -> пусто, готовое не ломается."""
    try:
        import abilities_mind4 as A, abilities_mind5 as B, abilities_soul3 as C
    except Exception: return {}
    def _t(x): return {k: tuple(v) for k, v in x.items()}
    return {
        "analogy": lambda b: A.analogize(b["source_roles"], b["target_roles"], b.get("conditions")),
        "spatial": lambda b: (lambda o, e, f: {"adjacency": sorted(A.adjacency(o)), "rel": {n: A.relative_to_entrance(o, e, tuple(b["facing"]), n) for n in o}})({k: tuple(v) for k, v in b["objects"].items()}, tuple(b["entrance"]), None),
        "consolidate": lambda b: A.consolidate(b["episodes"]),
        "recover": lambda b: A.recover_submission(b["receipt"], b.get("remote", [])),
        "describe": lambda b: A.self_describe(b["sensors"], b["now"], b.get("max_age", 60)),
        "load": lambda b: A.classify_load([tuple(x) for x in b["samples"]], b["thr"], b["sustain_s"]),
        "cogstate": lambda b: A.cognitive_state(b["conflicts"], b.get("cpu")),
        "introspect": lambda b: A.introspect(b["state"], b.get("secrets", []), b["now"], b.get("max_age", 30)),
        "distill": lambda b: B.distill_verdict({int(k) if str(k).isdigit() else k: tuple(v) for k, v in b["fast"].items()}, {int(k) if str(k).isdigit() else k: tuple(v) for k, v in b["slow"].items()}, [int(x) if str(x).isdigit() else x for x in b.get("train_ids", [])]),
        "param": lambda b: B.accept_param(b["name"], tuple(b["base"]), tuple(b["cand"]), b["hard_base"], b["hard_cand"]),
        "citation": lambda b: B.verify_citation({(d["doc"], d["edition"]): d["pages"] for d in b["docs"]}, b["citation"]),
        "toolpolicy": lambda b: B.tool_policy(b["intent"], b.get("calls", [])),
        "judge": lambda b: B.pick_judge(b["task"]),
        "translate": lambda b: B.translate_guard(b["src"], b["back"], b.get("protected", ())),
        "pronoun": lambda b: B.resolve_pronoun(b["mentions"], b.get("active_project")),
        "turn": lambda b: B.classify_turn(b["text"], b.get("doc_open", False)),
        "genparams": lambda b: B.gen_params(b["kind"]),
        "variants": lambda b: B.check_variants(b["variants"], b.get("locked", [])),
        "staledate": lambda b: B.fix_stale_date(b["text"], b["pointer"], b.get("agreed")),
        "triage": lambda b: B.triage(b),
        "modulate": lambda b: B.modulate(b["facts"], b.get("affect", {})),
        "admit": lambda b: B.admit_advisor([tuple(x) for x in b["profiles"]], b["free_gb"]),
        "cores": lambda b: B.core_availability(b["deps"], b.get("down", [])),
        "trace": lambda b: B.reconstruct(b["events"], b["trace"]),
        "route": lambda b: B.route_chat(b["slots"], b["now"], b.get("max_age", 30)),
        "initiative": lambda b: C.initiative(b["hour"], b.get("enabled", True), b.get("proposal")),
        "resume": lambda b: C.resume(b["tasks"], set(b.get("done_keys", []))),
        "critic": lambda b: C.critic(b["draft"]),
        "moral": lambda b: C.moral_verdict(b["action"], b.get("grants", {}), b.get("effect")),
        "narrate": lambda b: C.narrate(b["capability"], b["series"]),
        "legacy": lambda b: C.verify_legacy(b["package"], b["events"]),
        "consciousness": lambda b: C.consciousness_reply(b.get("logs", {})),
        "guard": lambda b: C.guard_request(b.get("urgent", False), b.get("short", False), b.get("wants_report", False), b.get("recipients_confirmed", False), b.get("recipients", ())),
        "meaning": lambda b: C.meaning(b["task"], b.get("goal_links", {})),
        "limits": lambda b: C.limits(b["required"], b.get("available", []), b.get("parts", {})),
        "candidate": lambda b: C.candidate_decision(b["candidate"], b["baseline"], []),
    }
class _Lazy(dict):
    def get(self, k, d=None):
        if not self: self.update(_cs()); self.update(_cs4())
        return dict.get(self, k, d)
_CANON_STATELESS = _Lazy()

class H(BaseHTTPRequestHandler):
    def _j(self, o, code=200):
        b = json.dumps(o, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")
    def log_message(self, *a): pass
    def _stream_chat(self, b, rid, d):
        """NDJSON-поток событий smart_chat.chat_stream. Обрыв клиента -> отмена генерации."""
        self.send_response(200); self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache"); self.send_header("X-Accel-Buffering", "no"); self.end_headers()
        g = smart_chat.chat_stream(b.get("q", ""), b.get("source", "owner"), d, rid=rid)
        try:
            for ev in g:
                self.wfile.write((json.dumps(ev, ensure_ascii=False) + "\n").encode()); self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            C.cancel(rid)
        except Exception as e:
            try: self.wfile.write((json.dumps({"t": "error", "error": str(e)[:140]}) + "\n" + json.dumps({"t": "done", "status": "error"}) + "\n").encode())
            except Exception: pass
        finally: g.close()
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/health": return self._j({"ok": True, "ts": time.time(), "brain": brain_status()})
        if u.path == "/work":
            q = parse_qs(u.query)
            return self._j(integrate_work.view(int(q.get("limit", ["50"])[0]), q.get("detail", ["0"])[0] == "1"))
        if u.path == "/topology":
            from common import topology; return self._j(topology() or {"status": "HOLD:no-topology (запусти brain_boot.py)"})
        if u.path == "/integration":
            try:
                r = json.load(open(os.environ.get("NOX_INTEGRATION_REPORT") or (C.STATE + "/integration_report.json"), encoding="utf-8")); r["brain"] = brain_status(); return self._j(r)
            except Exception: return self._j({"status": "HOLD:no-integration-report (запусти brain_boot.py)"})
        if u.path == "/canon/abilities":
            try:
                import abilities_registry as AR
                return self._j({"summary": AR.summary(), "abilities": AR.registry(), "soul": AR.s_registry()})
            except Exception as e: return self._j({"error": "HOLD:" + type(e).__name__})
        if u.path == "/canon/status":
            try: return self._j(canon_status())
            except Exception as e: return self._j({"status": "HOLD", "why": str(e)})
        if u.path == "/style/status" and answer_style is not None:    # NOX_STYLE_P1
            try: return self._j(dict(answer_style.status(), web=web_research.status()))
            except Exception as e: return self._j({"status": "HOLD", "why": type(e).__name__})
        if u.path == "/decks" and deck_builder is not None: return self._j({"decks": deck_builder.list_decks()})
        if u.path == "/dialog" and dialog_ctx is not None:
            sid = parse_qs(u.query).get("session", ["owner"])[0]; return self._j(dialog_ctx.snapshot(sid))
        if u.path == "/absorb": return self._j(selfimprove.absorb())
        if u.path == "/memory/recall":
            return self._j(smart_chat.mem().context(parse_qs(u.query).get("q", [""])[0]))
        self._j({"error": "not found"}, 404)
    def do_POST(self):
        try: b = self._body()
        except Exception: return self._j({"error": "bad json"}, 400)
        p = urlparse(self.path).path
        if p in ("/chat", "/council"): C.touch_chat()
        if p == "/chat" and answer_style is not None:     # NOX_STYLE_P1: сессия диалога для удержания контекста
            try: answer_style.bind(session=b.get("session") or b.get("sid"), source=b.get("source", "owner"))
            except Exception: pass
        try:
            if p == "/chat/stop":                       # PERF-03: выставить флаг отмены по id запроса
                return self._j({"ok": bool(C.cancel(b.get("id") or b.get("rid"))), "id": b.get("id") or b.get("rid")})
            if p == "/chat":
                rid = str(b.get("id") or b.get("rid") or uuid.uuid4().hex[:12]); fd = b.get("depth")
                try:
                    if b.get("stream") and STREAM_ON:   # PERF-02: простой путь (d 0/1) — NDJSON-поток; глубже — обычный JSON
                        d, _rt = smart_chat.resolve_depth(b.get("q", ""), fd)
                        if d <= 1: return self._stream_chat(b, rid, d)
                        fd = d                          # глубина уже решена роутером — не гоняем его второй раз
                    return self._j(smart_chat.chat(b.get("q", ""), b.get("source", "owner"), fd, rid=rid))
                finally: C.cancel_clear(rid)
            if answer_style is not None and p == "/style/preview":     # NOX_STYLE_P1: без LLM и сети — что выберет селектор
                return self._j(answer_style.preview(b.get("q", ""), bool(b.get("has_sources"))))
            if web_research is not None and p == "/research":
                _w, _n = answer_style.web_intent(b.get("q", "")) if answer_style is not None else (True, False)
                return self._j(web_research.research(b.get("q", ""), news=bool(b.get("news", _n))))
            if deck_builder is not None and p == "/deck":
                return self._j(deck_builder.build(str(b.get("session") or "owner"), b.get("topic", ""), b.get("slides"), b.get("audience")))
            if dialog_ctx is not None and p == "/dialog/pin":
                dialog_ctx.get(str(b.get("session") or "owner")).pin(str(b.get("text", ""))); return self._j({"ok": True})
            if p == "/svod":
                c = b.get("cands") or b.get("candidates") or {}
                if isinstance(c, list): c = {f"c{i+1}": t for i, t in enumerate(c)}
                return self._j(S.svod(b.get("q", ""), c))
            if p == "/canon/ledger": return self._j(canon_ledger(b))
            if p == "/canon/guard": return self._j(canon_guard(b))
            if p == "/canon/panel": return self._j(canon_panel(b))
            if p == "/canon/next_wave": return self._j(canon_next_wave(b))
            if p.startswith("/canon/ability/"):
                try: return self._j(canon_ability(p.rsplit("/", 1)[1], b))
                except Exception as e: return self._j({"error": "HOLD:" + type(e).__name__, "detail": str(e)[:200]})
            if p == "/feedback": return self._j(selfimprove.feedback(b.get("q", ""), b.get("answer", ""), b.get("vote"), b.get("better"), b.get("source", "web")))
            if p == "/reflex": return self._j(reflex.reflex(b.get("text", ""), b.get("source", "owner")))
            if p == "/memory/add": return self._j({"id": smart_chat.mem().add(int(b.get("lvl", 1)), b.get("text", ""), b.get("tags", ""), float(b.get("w", 1)), "api")})
            if p == "/memory/sleep": return self._j(smart_chat.mem().sleep(_sum))
            if p == "/council":
                self.send_response(200); self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache"); self.end_headers()
                for ev in council_bridge.run(b.get("q", ""), b.get("profile", "fast")):
                    self.wfile.write(ev.encode()); self.wfile.flush()
                return
        except (BrokenPipeError, ConnectionResetError): return
        except Exception as e: return self._j({"error": str(e)}, 500)
        self._j({"error": "not found"}, 404)

SEED_KEYS = ("кто_я", "цель_L0", "три_запрета")
def seed_ya(mem=None, path=None):
    """Сид «Я»: state/soznanie.json -> M5 (ядро Создателя). Идемпотентно (не дублирует). Нет файла -> 0."""
    from common import STATE
    p = path or STATE + "/soznanie.json"
    try: soz = json.load(open(p, encoding="utf-8"))
    except Exception: return 0
    m = mem or smart_chat.mem(); n = 0
    for k in SEED_KEYS:
        v = soz.get(k)
        if not v: continue
        t = f"{k}: {v}"
        if not m.c.execute("SELECT 1 FROM m WHERE lvl=5 AND text=?", (t,)).fetchone():
            m.add(5, t, tags="soznanie", w=3.0, src="soznanie.json"); n += 1
    return n

def nightly():
    while True:  # сон раз в сутки ~04:00 локально; обучение НЕ трогаем
        t = time.localtime()
        if t.tm_hour == 4 and t.tm_min < 5:
            try: smart_chat.mem().sleep(_sum); selfimprove.absorb()   # поглощение — GATED без state/TRAIN_OK
            except Exception: pass
            time.sleep(600)
        time.sleep(60)

if __name__ == "__main__":
    try:  # авто-разводка: если топологии нет — собрать (нет сервисов -> down, не выдумываем)
        from common import TOPO_FILE
        if not os.path.exists(TOPO_FILE): import brain_boot; brain_boot.main()
    except Exception: pass
    try: seed_ya()
    except Exception: pass
    threading.Thread(target=nightly, daemon=True).start()
    ThreadingHTTPServer((os.environ.get("NOX_RAZUM_HOST", "127.0.0.1"), PORT), H).serve_forever()
