#!/usr/bin/env python3
"""Проверка всех страниц из data/sitemap.json (Playwright, Chromium).

Что ловится на каждой странице и каждом размере (1440x900, 390x844):
  - ошибки консоли (console.error), необработанные исключения (pageerror)
  - ответы HTTP >= 400 и упавшие запросы к своему серверу
  - горизонтальная прокрутка документа (scrollWidth > clientWidth)
  - пустой экран (мало текста и нет видимых картинок/canvas/svg)
  - битые картинки (complete && naturalWidth == 0)
  - ссылки: пустые href/#/javascript:, ссылки на #/маршрут, которого нет в routes.js,
    локальные относительные ссылки (проверяются HEAD-запросом после прохода)
  - текст мельче 11px (видимые элементы с computed font-size < 11px)

Работа: один браузер, одна вкладка. Смена страницы внутри одного HTML-документа
идёт через location.hash; новый документ (apps/studio/index.html) — через goto.

Запуск:  python3 tools/check/pages.py [--limit N] [--only-id ID] [--port P]
Вывод:   tools/check/report.md (отчёт) и /tmp/haiku4/result.json (сырые данные).
Сервер статики поднимается этим скриптом на свободном порту и гасится в конце.
"""
import argparse
import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SITEMAP = os.path.join(ROOT, "data", "sitemap.json")
ROUTES_JS = os.path.join(ROOT, "src", "routes.js")
REPORT = os.path.join(HERE, "report.md")
RAW_DIR = "/tmp/haiku4"
RAW = os.path.join(RAW_DIR, "result.json")

VIEWPORTS = [(1440, 900), (390, 844)]
SETTLE_MS = 1200          # ожидание отрисовки после перехода
SMALL_PX = 11

JS_CHECK = r"""
() => {
  const vis = el => {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return false;
    const s = getComputedStyle(el);
    return s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05;
  };
  const sel = el => {
    let s = el.tagName.toLowerCase();
    if (el.id) s += '#' + el.id;
    const c = (typeof el.className === 'string' ? el.className : '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
    if (c.length) s += '.' + c.join('.');
    return s;
  };
  const res = {};
  const de = document.documentElement;
  res.sw = de.scrollWidth; res.cw = de.clientWidth; res.iw = window.innerWidth;
  res.hscroll = de.scrollWidth > de.clientWidth + 1;
  res.wideEls = [];
  if (res.hscroll) {
    for (const el of document.querySelectorAll('body *')) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.right > window.innerWidth + 1 && vis(el)) {
        res.wideEls.push(sel(el) + ' right=' + Math.round(r.right));
        if (res.wideEls.length >= 3) break;
      }
    }
  }
  const txt = ((document.body && document.body.innerText) || '').trim();
  const media = [...document.querySelectorAll('img,canvas,svg,video')].filter(vis).length;
  res.textLen = txt.length; res.media = media;
  res.empty = txt.length < 10 && media === 0;
  const imgs = [...document.images];
  res.brokenImgs = imgs.filter(i => i.complete && i.naturalWidth === 0 && (i.getAttribute('src') || '').length > 0)
                       .map(i => i.getAttribute('src').slice(0, 160)).slice(0, 20);
  res.notLoadedImgs = imgs.filter(i => !i.complete).length;
  const seen = new Set(); const small = [];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    const t = n.nodeValue.trim(); if (!t) continue;
    const p = n.parentElement; if (!p || seen.has(p)) continue;
    if (['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(p.tagName)) continue;
    seen.add(p);
    const fs = parseFloat(getComputedStyle(p).fontSize);
    if (fs < 11 && vis(p)) small.push({ fs: Math.round(fs * 10) / 10, sel: sel(p), t: t.slice(0, 40) });
  }
  res.smallCount = small.length; res.small = small.slice(0, 6);
  const links = [...document.querySelectorAll('a[href]')];
  res.links = [...new Set(links.map(a => a.getAttribute('href')))].slice(0, 400);
  res.emptyLinks = links.filter(a => { const h = a.getAttribute('href').trim();
    return h === '' || h === '#' || h.startsWith('javascript:'); }).length;
  return res;
}
"""


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def start_server(port):
    proc = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/index.html", timeout=2)
            return proc
        except Exception:
            time.sleep(0.2)
    proc.kill()
    raise SystemExit("сервер статики не поднялся")


def rel_src(url, base):
    if not url:
        return ""
    if url.startswith(base):
        return url[len(base):].split("#")[0].split("?")[0]
    return url[:160]


def route_ids():
    try:
        txt = open(ROUTES_JS, encoding="utf-8").read()
        return set(re.findall(r"\bid\s*:\s*['\"]([^'\"]+)['\"]", txt))
    except OSError:
        return set()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="проверить только первые N записей (отладка)")
    ap.add_argument("--only-id", default="")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--report-only", action="store_true", help="пересобрать отчёт из сырых данных без браузера")
    args = ap.parse_args()
    if args.report_only:
        res = json.load(open(RAW, encoding="utf-8"))
        st = dt.datetime.fromisoformat(res["started_utc"]); en = dt.datetime.fromisoformat(res["ended_utc"])
        write_report(res, st, en)
        print("отчёт пересобран:", REPORT)
        return

    os.makedirs(RAW_DIR, exist_ok=True)
    started = dt.datetime.now(dt.timezone.utc)
    sitemap = json.load(open(SITEMAP, encoding="utf-8"))
    entries = sitemap
    if args.only_id:
        entries = [e for e in entries if e["id"] == args.only_id]
    if args.limit:
        entries = entries[: args.limit]
    no_addr = [e for e in entries if not e.get("open")]
    todo = [e for e in entries if e.get("open")]

    port = args.port or free_port()
    srv = start_server(port)
    base = f"http://127.0.0.1:{port}/"
    rids = route_ids()
    results = {"started_utc": started.isoformat(), "base": "server-local", "viewports": VIEWPORTS,
               "total_sitemap": len(sitemap), "no_address": [e["id"] for e in no_addr],
               "visits": []}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
            ctx = browser.new_context(service_workers="block", viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            page.set_default_timeout(30000)
            # внешние хосты не открываем (сеть песочницы их всё равно режет; ожидание зря тормозит прогон)
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith((base, "data:", "blob:")) else route.abort())
            buf = {"console": [], "pageerror": [], "resp": [], "reqfail": []}
            page.on("console", lambda m: buf["console"].append(
                {"type": m.type, "text": m.text[:300],
                 "src": rel_src((m.location or {}).get("url", ""), base)}) if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: buf["pageerror"].append(
                {"text": str(e.message)[:300], "stack": (e.stack or "")[:400]}))
            page.on("response", lambda r: buf["resp"].append({"status": r.status, "url": rel_src(r.url, base)})
                    if r.status >= 400 and r.url.startswith(base) else None)
            page.on("requestfailed", lambda r: buf["reqfail"].append(
                {"url": rel_src(r.url, base), "err": (r.failure or "")[:120]}) if r.url.startswith(base) else None)

            for vw, vh in VIEWPORTS:
                page.set_viewport_size({"width": vw, "height": vh})
                cur_doc = None
                page.goto("about:blank")
                print(f"== viewport {vw}x{vh} ({len(todo)} адресов)", flush=True)
                for i, e in enumerate(todo, 1):
                    doc, _, frag = e["open"].partition("#")
                    for k in buf:
                        buf[k].clear()
                    rec = {"id": e["id"], "title": e.get("title", ""), "group": e.get("group", ""),
                           "open": e["open"], "vp": f"{vw}x{vh}", "err": None}
                    try:
                        if doc != cur_doc:
                            page.goto(base + e["open"], wait_until="domcontentloaded")
                            cur_doc = doc
                        else:
                            page.evaluate("h => { location.hash = h; }", "#" + frag)
                        time.sleep(SETTLE_MS / 1000)
                        chk = page.evaluate(JS_CHECK)
                    except Exception as ex:  # таймаут/падение страницы — тоже находка
                        rec["err"] = str(ex).splitlines()[0][:200]
                        chk = {}
                        cur_doc = None
                    rec.update(chk)
                    rec["console"] = list(buf["console"])
                    rec["pageerror"] = list(buf["pageerror"])
                    rec["resp"] = list(buf["resp"])
                    rec["reqfail"] = list(buf["reqfail"])
                    results["visits"].append(rec)
                    if i % 25 == 0 or i == len(todo):
                        print(f"  {vw}: {i}/{len(todo)}", flush=True)
            browser.close()
    finally:
        srv.kill()

    # локальные относительные ссылки: HEAD на сервере (после прохода, без нагрузки на браузер)
    local_links = set()
    hash_targets = set()
    for v in results["visits"]:
        for h in v.get("links", []) or []:
            if h.startswith("#/"):
                hash_targets.add(h[2:].split("?")[0].split("/")[0])
            elif h and not re.match(r"^(https?:|mailto:|tel:|data:|blob:|#|javascript:)", h):
                local_links.add(h)
    dead_local = {}
    with_srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                                cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    try:
        for lk in sorted(local_links):
            target = base + urllib.parse.quote(lk.split("#")[0].lstrip("./"), safe="/:?=&%")
            try:
                req = urllib.request.Request(target, method="HEAD")
                urllib.request.urlopen(req, timeout=5)
            except urllib.error.HTTPError as he:
                dead_local[lk] = he.code
            except Exception as ex:
                dead_local[lk] = str(ex)[:60]
    finally:
        with_srv.kill()
    results["local_links_checked"] = len(local_links)
    results["dead_local_links"] = dead_local
    results["hash_targets_unknown"] = sorted(t for t in hash_targets if rids and t not in rids)
    ended = dt.datetime.now(dt.timezone.utc)
    results["ended_utc"] = ended.isoformat()
    json.dump(results, open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_report(results, started, ended)
    print("готово:", REPORT, flush=True)


def issues_of(v):
    """Список (категория, файл-виновник или '—', описание) для визита."""
    out = []
    for c in v.get("console", []):
        if c["type"] == "error":
            out.append(("консоль: ошибка", c["src"] or "—", c["text"]))
    for pe in v.get("pageerror", []):
        m2 = re.search(r"127\.0\.0\.1:\d+/([^\s)?:]+)", pe.get("stack", ""))
        src = m2.group(1) if m2 else "—"
        out.append(("необработанное исключение", src, pe["text"]))
    for r in v.get("resp", []):
        last = r["url"].rstrip("/").split("/")[-1]
        cat = "HTTP ≥400" if "." in last else "HTTP ≥400: путь без файла (API; сервера в прогоне нет)"
        out.append((cat, r["url"], str(r["status"])))
    for r in v.get("reqfail", []):
        if r["err"] != "net::ERR_ABORTED":  # отмены при переходе между страницами — не замечание
            out.append(("запрос упал", r["url"], r["err"]))
    if v.get("err"):
        out.append(("визит не удался", "—", v["err"]))
    if v.get("hscroll"):
        out.append(("горизонтальная прокрутка", "—",
                    f"scrollWidth {v['sw']} > clientWidth {v['cw']}; " + "; ".join(v.get("wideEls", []))))
    if v.get("empty"):
        out.append(("пустой экран", "—", f"текста {v.get('textLen')} симв., видимых медиа {v.get('media')}"))
    for s in v.get("brokenImgs", []):
        out.append(("битая картинка", s.split("?")[0], s))
    if v.get("smallCount"):
        sm = "; ".join(f"{s['fs']}px «{s['t']}» [{s['sel']}]" for s in v.get("small", [])[:3])
        out.append(("текст мельче 11px", "—", f"{v['smallCount']} эл.; {sm}"))
    if v.get("emptyLinks"):
        out.append(("пустые ссылки", "—", f"{v['emptyLinks']} шт."))
    return out


def write_report(res, started, ended):
    visits = res["visits"]
    vps = [f"{w}x{h}" for w, h in VIEWPORTS]
    dur = (ended - started).total_seconds()
    local = started.astimezone()
    lines = []
    A = lines.append
    A("# Отчёт: проверка страниц (tools/check/pages.py)")
    A("")
    A(f"- Прогон: начат {started.strftime('%Y-%m-%d %H:%M:%S')} UTC ({local.strftime('%H:%M:%S %Z')}), "
      f"закончен {ended.strftime('%H:%M:%S')} UTC, длительность {int(dur // 60)} мин {int(dur % 60)} с.")
    A(f"- Записей в data/sitemap.json: {res['total_sitemap']}. С адресом проверено визитов: "
      f"{len(visits)} ({len(visits)//len(vps)} адресов × {len(vps)} размера).")
    A(f"- Без адреса (поле open пустое, страницу по ссылке не открыть): {len(res['no_address'])} — "
      "не проверены: " + ", ".join(res["no_address"][:80]) + (" …" if len(res["no_address"]) > 80 else ""))
    A("- Размеры: 1440x900 и 390x844. Одна вкладка, переходы по hash; ожидание отрисовки 1,2 с.")
    A("- Отчёт фиксирует состояние кода на момент прогона; другие исполнители меняют файлы параллельно.")
    A("- Внешние адреса (сайты, API, шрифты) прогон блокирует сам (route.abort): такие запросы в отчёт не входят. "
      "Ошибки «путь без файла» (например `presence/state`, `v7/health`) — это запросы к бэкенду, которого на статике нет; "
      "они не означают поломку страницы, но в проде нужно смотреть отдельно.")
    aborted = sum(1 for v in visits for r in v.get("reqfail", []) if r["err"] == "net::ERR_ABORTED")
    A(f"- Отменённых same-origin запросов (net::ERR_ABORTED, в основном при смене страницы): {aborted}; в замечания не включены.")
    A("")

    # сводка
    cats = Counter()
    per_vp = defaultdict(Counter)
    pages_with = defaultdict(set)
    blame = Counter()
    blame_ex = defaultdict(list)
    for v in visits:
        for cat, f, desc in issues_of(v):
            cats[cat] += 1
            per_vp[v["vp"]][cat] += 1
            pages_with[cat].add((v["id"], v["vp"]))
            if f != "—":
                blame[f] += 1
                if len(blame_ex[f]) < 3:
                    blame_ex[f].append(f"{v['id']} ({v['vp']}): {cat}")
    A("## Сводка")
    A("")
    A("| Категория | " + " | ".join(vps) + " | всего визитов с проблемой |")
    A("|---|" + "---|" * (len(vps) + 1))
    all_cats = sorted(set(cats))
    for c in all_cats:
        A(f"| {c} | " + " | ".join(str(per_vp[vp][c]) for vp in vps) + f" | {len(pages_with[c])} |")
    if not all_cats:
        A("| проблем не найдено | | | |")
    A("")
    clean = sum(1 for v in visits if not issues_of(v))
    A(f"Визитов без замечаний: {clean} из {len(visits)}.")
    A("")

    small_sel = Counter(s["sel"] for v in visits for s in v.get("small", []))
    if small_sel:
        A("Самые частые элементы мельче 11px (выборка до 6 на страницу): " +
          ", ".join(f"`{k}` ×{n}" for k, n in small_sel.most_common(6)) + ".")
        A("")
    A("## Виновники по файлам (где видна ошибка в источнике)")
    A("")
    A("Файлы, которые меняли другие исполнители, — ими и исправлять. Пустой список здесь означает, что "
      "источник ошибки не указан браузером; тогда см. страницы ниже.")
    A("")
    if blame:
        A("| Файл | Количество | Пример |")
        A("|---|---|---|")
        for f, n in blame.most_common(60):
            A(f"| `{f}` | {n} | {blame_ex[f][0]} |")
    else:
        A("Нет ошибок с указанным файлом.")
    A("")

    A("## Битые ссылки")
    A("")
    dead = res.get("dead_local_links", {})
    A(f"- Локальных относительных ссылок проверено HEAD-запросом: {res.get('local_links_checked', 0)}; "
      f"битых: {len(dead)}" + ("" if not dead else ":"))
    for k, code in list(dead.items())[:40]:
        A(f"  - `{k}` → {code}")
    A("- Внешние http(s) ссылки не открывались (сеть прогона и внешние сайты не входят в проверку).")
    hu = res.get("hash_targets_unknown", [])
    A(f"- Ссылки `#/маршрут` на id, которых нет в src/routes.js: {len(hu)}" + (": " + ", ".join(f"`{x}`" for x in hu[:40]) if hu else ""))
    A("")

    A("## Страницы с замечаниями")
    A("")
    for v in visits:
        iss = issues_of(v)
        if not iss:
            continue
        A(f"### {v['id']} · {v['title']} · {v['vp']}")
        A(f"адрес `{v['open']}`; группа: {v.get('group', '')}")
        for cat, f, desc in iss[:12]:
            A(f"- **{cat}** — `{f}` — {desc}")
        if len(iss) > 12:
            A(f"- …ещё {len(iss) - 12}")
        A("")
    if not any(issues_of(v) for v in visits):
        A("Замечаний нет.")
    open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
