# -*- coding: utf-8 -*-
"""web_smoke: смок-тест веба (redesign на staging-порту) против НАСТОЯЩЕГО мозга. stdlib + (ОБЯЗАТЕЛЬНО) playwright для браузерной проверки.
Использование: python3 -I web_smoke.py --base http://127.0.0.1:8081 [--baseline http://127.0.0.1:8080] [--out report.json] [--mode think] [--timeout 150] [--require-browser] [--require-stream]
Код выхода: 0 = PASS (можно переключать живой веб), 1 = FAIL (живой веб НЕ трогать), 2 = ошибка запуска.
ЛОЖНЫЙ PASS НЕВОЗМОЖЕН ПО ПОСТРОЕНИЮ: браузерная проверка ОБЯЗАТЕЛЬНА всегда (нет playwright/браузера = FAIL, не skip; --require-browser принимается для явности и ничего не ослабляет). Режима «пропустить браузер» нет.
Проверки (любой fail блокирует переключение):
  index      GET / -> 200, не пустая оболочка
  assets     все локальные <script src>/<link href> отдаются 200 (до 60 шт.)
  turn_diagram  РЕАЛЬНЫЙ содержательный ход (карточки: заголовки/таблица + диаграмма ```mermaid|echarts, >=300 симв., >=40 слов) через /api/turn -> мозг; NDJSON t=delta + t=done status=ok
  turn_photo    РЕАЛЬНЫЙ ход с запросом фото: в ответе есть ![alt](https://...) (иллюстрация illustrate.py)
  stream     число delta-кадров (>=2 обязательно только с --require-stream; иначе warn — адаптер в JSON-режиме шлёт один delta)
  baseline   тот же короткий ход на baseline (живой :8080): не отвечает -> brain_down -> FAIL, переключение запрещено
  v7health   GET /v7/health: 200, JSON-объект, ok=true, ключей больше чем {"ok"} и ответ ОТЛИЧАЕТСЯ от ответа на заведомо несуществующий /v7/* (иначе это заглушка {"ok":true})
  browser    ОБЯЗАТЕЛЬНО (Chromium/playwright): до ввода нет pageerror; поле ввода есть; ход 1 -> .cb карточек >=2 и .cb[data-type=diagram|chart]; ход 2 -> .cb[data-type=photo] figure.ph (photo_loaded в отчёте); композер в пределах окна; нет pageerror за всё время
Предупреждения (warn, не блокируют): /api/... и /v7/... пути из JS-бандла, которых адаптер не обслуживает.
NB: селекторы .cb[data-type=...] — DOM редизайна (src/cards.js, ветка web-live-redesign)."""
import sys, os, re, json, time, argparse, urllib.request, urllib.error, urllib.parse

KNOWN_API = ("/api/turn", "/api/turn/stop", "/api/draft", "/api/feedback", "/feedback", "/api/conv", "/v7/", "/voice", "/studio", "/legal", "/media", "/sensorium",
             "/persona", "/council", "/svod", "/canon", "/memory", "/reflex", "/soznanie", "/integration", "/work", "/status", "/absorb", "/topology", "/abilities")
MSG = "Ответь одним словом: проверка"      # только для baseline (живой мозг отвечает вообще)
MSG_DIAGRAM = ("Объясни, как работает каскад советников в NOX. Формат ответа строго такой: ## Кратко (3-4 предложения), "
               "## Схема — блок ```mermaid с flowchart из 5-6 узлов, ## Сравнение — таблица markdown из 3 строк и 3 столбцов, "
               "## Вывод (2-3 предложения). Пиши развёрнуто, не меньше 120 слов.")
MSG_PHOTO = "Покажи фото Эйфелевой башни и расскажи в 4-5 предложениях, когда и зачем её построили."

def http(method, url, body=None, timeout=20, ctype="application/json"):
    req = urllib.request.Request(url, data=(json.dumps(body).encode() if body is not None else None), method=method, headers={"Content-Type": ctype} if body is not None else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e: return e.code, (e.read() or b""), {}
    except Exception as e: return 0, str(e).encode()[:200], {}

def turn(base, mode, timeout, msg=None):
    """реальный ход: читаем NDJSON-поток до t=done. -> dict(ok, text, events, secs, err)"""
    t0 = time.time(); text = []; ev = 0; nd = 0; done = None; err = None
    req = urllib.request.Request(base + "/api/turn", data=json.dumps({"message": msg or MSG, "mode": mode, "cid": "smoke-%d" % int(t0)}).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status != 200: return dict(ok=False, err="http %s" % r.status, secs=round(time.time() - t0, 1))
            for raw in r:
                try: e = json.loads(raw.decode("utf-8"))
                except Exception: continue
                ev += 1
                if e.get("t") == "delta": text.append(e.get("text") or ""); nd += 1
                if e.get("t") == "error": err = str(e.get("error"))[:160]
                if e.get("t") == "done": done = e; break
                if time.time() - t0 > timeout: err = "timeout"; break
    except Exception as ex: err = str(ex)[:160]
    full = "".join(text).strip() or ((done or {}).get("final") or "").strip()
    ok = bool(done) and done.get("status") == "ok" and len(full) > 0 and not err
    return dict(ok=ok, full=full, text=full[:200], deltas=nd, events=ev, status=(done or {}).get("status"), err=err, secs=round(time.time() - t0, 1))

def assets(base, html):
    refs = re.findall(r'''<(?:script|link)[^>]+(?:src|href)\s*=\s*["']([^"']+)["']''', html, re.I)
    loc = []
    for r in refs:
        if r.startswith(("http://", "https://", "//", "data:", "#", "mailto:")): continue
        loc.append(r)
    bad = []; js = []
    for r in loc[:60]:
        u = urllib.parse.urljoin(base + "/", r); st, b, h = http("GET", u, timeout=30)
        if st != 200 or len(b) == 0: bad.append("%s -> %s" % (r, st))
        elif r.split("?")[0].endswith((".js", ".mjs")): js.append(b.decode("utf-8", "ignore"))
    return len(loc), bad, js

def contract_warn(js_texts):
    paths = set()
    for t in js_texts:
        for m in re.findall(r'''["'`](/(?:api|v7)/[A-Za-z0-9_\-/]*)''', t): paths.add(m.rstrip("/") or m)
    return sorted(p for p in paths if not any(p == k.rstrip("/") or p.startswith(k) for k in KNOWN_API))

def _analyse(full, kind):
    """-> (ok, problems[]) для содержимого ответа."""
    pr = []
    words = len(re.findall(r"\w+", full))
    if len(full) < 300 or words < 40: pr.append("ответ слишком короткий (%d симв., %d слов) — не multi-token/не содержательный" % (len(full), words))
    if kind == "diagram":
        if not re.search(r"```\s*(mermaid|echarts)\b", full): pr.append("нет блока диаграммы ```mermaid|echarts")
        if not (len(re.findall(r"(?m)^#{1,4}\s+\S", full)) >= 2 or re.search(r"(?m)^\s*\|.*\|\s*\n\s*\|?\s*:?-{2,}", full)): pr.append("нет структуры карточек (>=2 заголовков или таблицы)")
    else:
        if not re.search(r"!\[[^\]]*\]\(https?://[^)\s]+\)", full): pr.append("нет фото ![alt](https://...)")
    return (not pr), pr

def v7_health(base):
    st, b, h = http("GET", base + "/v7/health", timeout=15); why = []
    try: j = json.loads(b.decode("utf-8", "ignore"))
    except Exception: j = None
    if st != 200: why.append("http %s" % st)
    if not isinstance(j, dict): why.append("не JSON-объект")
    else:
        if j.get("ok") is not True: why.append("ok!=true")
        if not (set(j) - {"ok"}): why.append("только {ok} — заглушка, не состояние мозга")
        r = j.get("roles")
        if isinstance(r, dict) and r and not any(v == "ACTIVE" for v in r.values()): why.append("ни одной ACTIVE роли")
        st2, b2, _ = http("GET", base + "/v7/__nox_smoke_nonexistent_%d" % int(time.time()), timeout=15)
        try: j2 = json.loads(b2.decode("utf-8", "ignore"))
        except Exception: j2 = None
        if j2 == j: why.append("ответ идентичен ответу на несуществующий /v7/* — blanket-заглушка")
    return dict(ok=not why, http=st, why=why, keys=sorted(j)[:12] if isinstance(j, dict) else None)

DEEP_TEXT_LEN = """() => { let n = 0; const w = (r) => { for (const e of r.querySelectorAll('*')) { if (e.shadowRoot) w(e.shadowRoot); } n += (r.textContent || '').length; }; w(document); return n; }"""

def browser(base, timeout, need_stream=False):
    """ОБЯЗАТЕЛЬНАЯ проверка. Любая невозможность проверить = fail (никогда skipped)."""
    try: from playwright.sync_api import sync_playwright
    except Exception as e: return dict(status="fail", why="playwright не установлен — браузерная проверка обязательна (pip install playwright && playwright install chromium): %s" % str(e)[:80])
    errs = []; R = {}
    try:
        with sync_playwright() as p:
            try: b = p.chromium.launch(args=["--no-sandbox"])
            except Exception as e: return dict(status="fail", why="браузер не запускается (обязателен): %s" % str(e)[:140])
            pg = b.new_page(viewport={"width": 1280, "height": 800}); pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.goto(base + "/#/chat", wait_until="load", timeout=60000); time.sleep(3)    # редизайн: чат = маршрут #/chat; устаревший веб игнорирует хеш
            R["pageerrors_before_input"] = errs[:3]
            if errs: b.close(); return dict(status="fail", why="JS-ошибки до ввода", **R)
            sel = "#inp, textarea, [contenteditable='true']"
            inp = pg.query_selector(sel)
            if not inp: b.close(); return dict(status="fail", why="не найдено поле ввода", **R)
            def ask(msg, css, label):
                inp = pg.query_selector(sel); inp.click(); inp.fill(msg) if inp.evaluate("e=>e.tagName") != "DIV" else inp.type(msg, delay=2)
                pg.keyboard.press("Enter"); t0 = time.time(); lens = set(); ok = False
                while time.time() - t0 < timeout:
                    time.sleep(0.5); lens.add(pg.evaluate(DEEP_TEXT_LEN) // 40)
                    if pg.query_selector(css): ok = True; break
                if ok: time.sleep(3)      # дать дорисоваться (поток/mermaid)
                R[label + "_found"] = ok; R[label + "_secs"] = round(time.time() - t0, 1); R[label + "_progress_samples"] = len(lens)
                return ok
            ok1 = ask(MSG_DIAGRAM, ".cb[data-type='diagram'], .cb[data-type='chart']", "diagram")
            R["cards_count"] = len(pg.query_selector_all(".cb")); R["diagram_blocks"] = len(pg.query_selector_all(".cb[data-type='diagram'], .cb[data-type='chart']"))
            ok2 = ask(MSG_PHOTO, ".cb[data-type='photo'] figure.ph", "photo")
            R["photo_figures"] = len(pg.query_selector_all(".cb[data-type='photo'] figure.ph")); R["photo_loaded"] = len(pg.query_selector_all(".cb[data-type='photo'] .ph-frame.loaded"))    # loaded=0 -> сеть до источника фото недоступна (не ошибка рендера)
            try: bb = pg.query_selector(sel).bounding_box(); R["composer_in_viewport"] = bool(bb and bb["y"] >= 0 and bb["y"] + bb["height"] <= 800 + 1)
            except Exception: R["composer_in_viewport"] = False
            b.close()
    except Exception as e: return dict(status="fail", why="playwright сбой (проверка обязательна): %s" % str(e)[:140])
    R["js_errors"] = errs[:3]; why = []
    if not R.get("diagram_found"): why.append("после хода 1 нет .cb диаграммы/графика")
    if R.get("cards_count", 0) < 2: why.append("карточек .cb < 2 (%s)" % R.get("cards_count"))
    if not R.get("photo_found"): why.append("после хода 2 нет .cb[data-type=photo] figure.ph")
    if not R.get("composer_in_viewport"): why.append("композер вне окна (не закреплён)")
    if errs: why.append("pageerror: %s" % errs[0])
    if need_stream and R.get("diagram_progress_samples", 0) < 3: why.append("нет прогрессивного вывода (<3 срезов роста текста)")
    return dict(status="fail" if why else "pass", why=why, **R)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", required=True); ap.add_argument("--baseline", default="")
    ap.add_argument("--out", default=""); ap.add_argument("--mode", default="think"); ap.add_argument("--timeout", type=float, default=150)
    ap.add_argument("--require-browser", action="store_true", help="принимается для явности; браузер обязателен ВСЕГДА")
    ap.add_argument("--require-stream", action="store_true", help="требовать >=2 delta-кадров и прогрессивный вывод (когда NOX_STREAMING=1)"); a = ap.parse_args()
    base = a.base.rstrip("/"); rep = dict(base=base, ts=time.strftime("%F %T"), checks={}, warn=[], verdict="FAIL")
    C = rep["checks"]
    st, b, h = http("GET", base + "/", timeout=20); html = b.decode("utf-8", "ignore")
    C["index"] = dict(ok=(st == 200 and bool(re.search(r"<script|<div[^>]+id=", html, re.I))), http=st, bytes=len(b))
    n, bad, js = assets(base, html) if st == 200 else (0, ["index недоступен"], [])
    C["assets"] = dict(ok=(not bad and n > 0), checked=n, bad=bad[:5])
    C["v7health"] = v7_health(base)
    if a.baseline:
        bl = turn(a.baseline.rstrip("/"), "instant", a.timeout); C["baseline"] = dict(ok=bl["ok"], **{k: bl.get(k) for k in ("secs", "err", "status")})
        if not bl["ok"]: C["baseline"]["note"] = "brain_down: живой :8080 сам не отвечает на ход — проблема не в редизайне; переключение запрещено"
    rep["warn"] = ["JS-бандл ссылается на путь, которого адаптер не обслуживает: " + p for p in contract_warn(js)][:12]
    for key, msg, kind in (("turn_diagram", MSG_DIAGRAM, "diagram"), ("turn_photo", MSG_PHOTO, "photo")):
        t = turn(base, a.mode, a.timeout, msg); okc, pr = _analyse(t.get("full", ""), kind)
        C[key] = dict(ok=(t["ok"] and okc), problems=pr, **{k: t.get(k) for k in ("secs", "events", "deltas", "status", "err", "text")})
    nd = C["turn_diagram"].get("deltas") or 0
    C["stream"] = dict(ok=(nd >= 2 or not a.require_stream), deltas=nd, required=a.require_stream)
    if nd < 2 and not a.require_stream: rep["warn"].append("только %d delta-кадр: потоковый вывод не подтверждён (NOX_STREAMING выключен?)" % nd)
    C["browser"] = browser(base, min(120, a.timeout), a.require_stream)
    ok = all(v["ok"] for k, v in C.items() if k != "browser") and C["browser"]["status"] == "pass"
    rep["verdict"] = "PASS" if ok else "FAIL"
    s = json.dumps(rep, ensure_ascii=False, indent=1); print(s)
    if a.out:
        try: open(a.out, "w", encoding="utf-8").write(s)
        except Exception: pass
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    try: main()
    except SystemExit: raise
    except Exception as e: print(json.dumps({"verdict": "FAIL", "error": str(e)[:200]})); sys.exit(2)
