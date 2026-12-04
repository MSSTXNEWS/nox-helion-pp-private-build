# -*- coding: utf-8 -*-
"""web_smoke: смок-тест веба (redesign на staging-порту) против НАСТОЯЩЕГО мозга. stdlib; браузерная проверка — опционально (playwright, если есть).
Использование: python3 -I web_smoke.py --base http://127.0.0.1:8081 [--baseline http://127.0.0.1:8080] [--out report.json] [--mode instant] [--timeout 150]
Код выхода: 0 = PASS (можно переключать живой веб), 1 = FAIL (живой веб НЕ трогать), 2 = ошибка запуска.
Проверки (fail = блокирует переключение):
  index      GET / -> 200, есть <script>/<div id=...> (не пустая оболочка)
  assets     все локальные <script src>/<link href> из index отдаются 200 (до 60 шт.)
  turn       POST /api/turn (реальный ход через адаптер -> мозг :8790): NDJSON с t=delta (непустой текст) и t=done status=ok
  baseline   тот же ход на baseline (живой :8080): если baseline сам не отвечает — это проблема мозга, а не редизайна -> FAIL с пометкой brain_down (не переключаем)
  v7health   GET /v7/health -> 200
  browser    (опц.) загрузка страницы, ввод сообщения, ответ появился в DOM, нет необработанных JS-ошибок. Нет playwright/браузера -> skipped (не fail)
Предупреждения (warn, не блокируют): /api/... и /v7/... пути из JS-бандла, которых адаптер не обслуживает (контракт редизайна шире адаптера)."""
import sys, os, re, json, time, argparse, urllib.request, urllib.error, urllib.parse

KNOWN_API = ("/api/turn", "/api/turn/stop", "/api/draft", "/api/feedback", "/feedback", "/api/conv", "/v7/", "/voice", "/studio", "/legal", "/media", "/sensorium",
             "/persona", "/council", "/svod", "/canon", "/memory", "/reflex", "/soznanie", "/integration", "/work", "/status", "/absorb", "/topology", "/abilities")
MSG = "Ответь одним словом: проверка"

def http(method, url, body=None, timeout=20, ctype="application/json"):
    req = urllib.request.Request(url, data=(json.dumps(body).encode() if body is not None else None), method=method, headers={"Content-Type": ctype} if body is not None else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e: return e.code, (e.read() or b""), {}
    except Exception as e: return 0, str(e).encode()[:200], {}

def turn(base, mode, timeout):
    """реальный ход: читаем NDJSON-поток до t=done. -> dict(ok, text, events, secs, err)"""
    t0 = time.time(); text = []; ev = 0; done = None; err = None
    req = urllib.request.Request(base + "/api/turn", data=json.dumps({"message": MSG, "mode": mode, "cid": "smoke-%d" % int(t0)}).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status != 200: return dict(ok=False, err="http %s" % r.status, secs=round(time.time() - t0, 1))
            for raw in r:
                try: e = json.loads(raw.decode("utf-8"))
                except Exception: continue
                ev += 1
                if e.get("t") == "delta": text.append(e.get("text") or "")
                if e.get("t") == "error": err = str(e.get("error"))[:160]
                if e.get("t") == "done": done = e; break
                if time.time() - t0 > timeout: err = "timeout"; break
    except Exception as ex: err = str(ex)[:160]
    full = "".join(text).strip() or ((done or {}).get("final") or "").strip()
    ok = bool(done) and done.get("status") == "ok" and len(full) > 0 and not err
    return dict(ok=ok, text=full[:200], events=ev, status=(done or {}).get("status"), err=err, secs=round(time.time() - t0, 1))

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

def browser(base, timeout):
    try: from playwright.sync_api import sync_playwright
    except Exception: return dict(status="skipped", why="playwright не установлен")
    errs = []
    try:
        with sync_playwright() as p:
            try: b = p.chromium.launch(args=["--no-sandbox"])
            except Exception as e: return dict(status="skipped", why="нет браузера: %s" % str(e)[:100])
            pg = b.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.goto(base + "/", wait_until="load", timeout=60000); time.sleep(2)
            inp = pg.query_selector("textarea") or pg.query_selector("[contenteditable='true']") or pg.query_selector("input[type='text']")
            if not inp: b.close(); return dict(status="fail", why="не найдено поле ввода", errors=errs[:3])
            before = len(pg.inner_text("body")); inp.click(); inp.type(MSG, delay=5); pg.keyboard.press("Enter")
            t0 = time.time(); grew = False
            while time.time() - t0 < timeout:
                time.sleep(2); n = len(pg.inner_text("body"))
                if n > before + len(MSG) + 15: grew = True; time.sleep(3); break
            txt = pg.inner_text("body")[-400:]; b.close()
            return dict(status="pass" if (grew and not errs) else "fail", answer_rendered=grew, js_errors=errs[:3], tail=txt[-160:])
    except Exception as e: return dict(status="skipped", why="playwright сбой: %s" % str(e)[:120])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", required=True); ap.add_argument("--baseline", default="")
    ap.add_argument("--out", default=""); ap.add_argument("--mode", default="instant"); ap.add_argument("--timeout", type=float, default=150)
    ap.add_argument("--require-browser", action="store_true"); a = ap.parse_args()
    base = a.base.rstrip("/"); rep = dict(base=base, ts=time.strftime("%F %T"), checks={}, warn=[], verdict="FAIL")
    C = rep["checks"]
    st, b, h = http("GET", base + "/", timeout=20); html = b.decode("utf-8", "ignore")
    C["index"] = dict(ok=(st == 200 and bool(re.search(r"<script|<div[^>]+id=", html, re.I))), http=st, bytes=len(b))
    n, bad, js = assets(base, html) if st == 200 else (0, ["index недоступен"], [])
    C["assets"] = dict(ok=(not bad and n > 0), checked=n, bad=bad[:5])
    st, b, h = http("GET", base + "/v7/health", timeout=15); C["v7health"] = dict(ok=(st == 200), http=st)
    if a.baseline:
        bl = turn(a.baseline.rstrip("/"), a.mode, a.timeout); C["baseline"] = dict(ok=bl["ok"], **{k: bl.get(k) for k in ("secs", "err", "status")})
        if not bl["ok"]: C["baseline"]["note"] = "brain_down: живой :8080 сам не отвечает на ход — проблема не в редизайне; переключение запрещено"
    rep["warn"] = ["JS-бандл ссылается на путь, которого адаптер не обслуживает: " + p for p in contract_warn(js)][:12]
    t = turn(base, a.mode, a.timeout); C["turn"] = dict(ok=t["ok"], **{k: t.get(k) for k in ("secs", "events", "status", "err", "text")})
    br = browser(base, min(90, a.timeout)); C["browser"] = br
    ok = all(C[k]["ok"] for k in ("index", "assets", "v7health", "turn")) and (C.get("baseline", {"ok": True})["ok"]) and br["status"] != "fail"
    if a.require_browser and br["status"] == "skipped": ok = False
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
