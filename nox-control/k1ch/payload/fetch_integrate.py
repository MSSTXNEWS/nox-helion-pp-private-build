#!/usr/bin/env python3
"""NOX fetch_integrate v1 (канон v9.1, часть XXXIV): скачать готовое -> проверить -> самоинтегрировать.
Только staging. Ничего не ставит, не запускает чужой код, не трогает живое дерево/модели/warm/каскад.
Конвейер на компонент: preflight -> git clone --depth 1 -> лицензия -> размер -> gitleaks/semgrep (если есть)
-> py_compile -> манифест точек входа -> need для selfloop (тонкий адаптер = предложение) -> квитанция.
Выкладка в живой сайт/сервисы: только лидер K1 (NOX_ROLE=leader). Откат: --rollback NAME.
Запуск:  python3 fetch_integrate.py --once [--only a,b] | --discover | --loop | --rollback NAME
"""
import json, os, re, shutil, subprocess, sys, time, hashlib, urllib.request

VERSION = "1.2"
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
ST = os.path.join(ROOT, "staging")
VENDOR = os.path.join(ST, "vendor")
RCPT = os.path.join(ST, "receipts")
NEEDS = os.path.join(ST, "needs")
STATE = os.path.join(ST, "state")
for d in (VENDOR, RCPT, NEEDS, STATE):
    os.makedirs(d, exist_ok=True)

MIN_SSD_GIB = float(os.environ.get("FI_MIN_SSD_GIB", "22"))      # резерв канона
MAX_REPO_MB = int(os.environ.get("FI_MAX_REPO_MB", "400"))
CLONE_TIMEOUT = int(os.environ.get("FI_CLONE_TIMEOUT", "240"))
PAUSE_S = float(os.environ.get("FI_PAUSE_S", "5"))

ALLOW = re.compile(r"(\bMIT License\b|Permission is hereby granted, free of charge|Apache License|Apache-2\.0|Redistribution and use in source and binary forms|\bISC License\b|Mozilla Public License|MPL-2\.0|The Unlicense)", re.I)
DENY = re.compile(r"(GNU AFFERO|AGPL|SSPL|Server Side Public|Business Source|BUSL|Elastic License|Commons Clause|"
                  r"non-?commercial|source-available|Polyform|GNU GENERAL PUBLIC LICENSE\s+Version 3)", re.I)
# каждый элемент: name, repo, role, note. Лицензия НЕ принимается на веру: проверяется по файлу LICENSE при скачивании.
MANIFEST = [
 # --- Anthropic / открытые стандарты ---
 ("anthropic-skills", "anthropics/skills", "skills", "примеры скиллов; docx/pdf/pptx/xlsx — source-available, исключаются"),
 ("claude-cookbooks", "anthropics/claude-cookbooks", "reference", "рецепты: tool use, RAG, агенты, evals"),
 ("claude-agent-sdk-python", "anthropics/claude-agent-sdk-python", "agent", "агентный цикл, хуки, MCP"),
 ("mcp-python-sdk", "modelcontextprotocol/python-sdk", "bus", "MCP-клиент/сервер для шины nox_codec"),
 ("mcp-servers", "modelcontextprotocol/servers", "bus", "эталонные MCP-серверы (fs, git, fetch, memory)"),
 ("claude-code-security-review", "anthropics/claude-code-security-review", "gate", "идеи защитного ревью патчей"),
 ("anthropic-quickstarts", "anthropics/anthropic-quickstarts", "reference", "заготовки агентов/computer-use"),
 ("prompt-eng-tutorial", "anthropics/prompt-eng-interactive-tutorial", "reference", "основа для самооценки промптов"),
 # --- самоэволюция (названы в каноне, часть XIV) ---
 ("openevolve", "codelion/openevolve", "evolve", "эволюция кода по метрике"),
 ("shinka-evolve", "SakanaAI/ShinkaEvolve", "evolve", "эволюция программ"),
 ("gepa", "gepa-ai/gepa", "evolve", "рефлективная эволюция промптов"),
 # --- память и агенты ---
 ("letta", "letta-ai/letta", "memory", "постоянная память агентов"),
 ("mem0", "mem0ai/mem0", "memory", "слой памяти"),
 ("langgraph", "langchain-ai/langgraph", "agent", "графы агентов с состоянием"),
 ("openhands", "All-Hands-AI/OpenHands", "agent", "кодовый агент (enterprise-каталог исключить)"),
 ("goose", "block/goose", "agent", "локальный агент, MCP"),
 # --- защита, качество, наблюдаемость ---
 ("claude-plugins-official", "anthropics/claude-plugins-official", "reference", "официальный каталог плагинов; без LICENSE у плагина -> HOLD по папке"),
 ("anthropic-sdk-python", "anthropics/anthropic-sdk-python", "agent", "официальный SDK (клиент API), MIT"),
 ("anthropic-sdk-typescript", "anthropics/anthropic-sdk-typescript", "agent", "официальный SDK (TypeScript), MIT"),
 ("claude-code-action", "anthropics/claude-code-action", "gate", "паттерн GitHub Action: ревью/патч; только паттерны"),
 ("knowledge-work-plugins", "anthropics/knowledge-work-plugins", "reference", "наборы навыков по доменам; лицензии по каталогам проверять"),
 ("gitleaks", "gitleaks/gitleaks", "gate", "поиск секретов (бинарь уже на K1)"),
 ("langfuse", "langfuse/langfuse", "obs", "трассировка вызовов моделей"),
 # --- вывод и данные ---
 ("vllm", "vllm-project/vllm", "serve", "референс батч-инференса; только изучение, не замена каскада"),
 ("sglang", "sgl-project/sglang", "serve", "референс структурированного вывода"),
 ("markitdown", "microsoft/markitdown", "ingest", "файлы -> markdown для базы знаний"),
 ("crawl4ai", "unclecode/crawl4ai", "ingest", "сбор страниц для рефреша знаний"),
 ("browser-use", "browser-use/browser-use", "agent", "управление браузером"),
]
EXCLUDE_DIRS = {"anthropic-skills": ["skills/docx", "skills/pdf", "skills/pptx", "skills/xlsx"],
                "openhands": ["enterprise"]}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def stopped():
    for p in ("/workspace/nox/state/STOP", os.path.join(ROOT, "state", "STOP"), os.path.join(ST, "STOP")):
        if os.path.exists(p):
            return p
    return None


def ssd_free_gib():
    s = os.statvfs(ROOT if os.path.isdir(ROOT) else "/")
    return s.f_bavail * s.f_frsize / 2**30


def body():
    try:
        return json.load(open(os.path.join(STATE, "body_state.json")))
    except Exception:
        return {}


def receipt(name, status, reason, extra=None):
    r = {"kind": "fetch_integrate", "v": VERSION, "name": name, "status": status, "reason": reason, "ts": now()}
    r.update(extra or {})
    json.dump(r, open(os.path.join(RCPT, "FI-%s-%s.json" % (time.strftime("%Y%m%d%H%M%S"), re.sub(r"\W", "_", name))), "w"),
              ensure_ascii=False, indent=1)
    return r


def sh(cmd, timeout=120, cwd=None):
    try:
        p = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout, cwd=cwd,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
        return p.returncode, (p.stdout + p.stderr)[-4000:]
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    except Exception as e:
        return 1, repr(e)


def dir_mb(path):
    t = 0
    for dp, _, fs in os.walk(path):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return t / 2**20


def _lic_file(fp):
    head = open(fp, errors="ignore").read(6000)
    if DENY.search(head):
        return "DENY", head[:100]
    m = ALLOW.search(head)
    return ("ALLOW", m.group(0)) if m else ("UNKNOWN", head[:100])


def license_of(path):
    """(verdict, spdx_guess, head). Верхний LICENSE; если нет — все LICENSE в подкаталогах (глубина<=3) должны быть ALLOW."""
    for n in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "LICENCE"):
        fp = os.path.join(path, n)
        if os.path.isfile(fp):
            v, g = _lic_file(fp)
            return v, g if v == "ALLOW" else n, g
    found = []
    base = path.rstrip(os.sep).count(os.sep)
    for dp, dn, fs in os.walk(path):
        if dp.count(os.sep) - base >= 3:
            dn[:] = []
        for f in fs:
            if f.upper().startswith(("LICENSE", "COPYING")) and "THIRD" not in f.upper():
                found.append(os.path.join(dp, f))
    if not found:
        return "UNKNOWN", "no-license-file", ""
    vs = [_lic_file(f) for f in found[:60]]
    if any(v == "DENY" for v, _ in vs):
        return "DENY", "per-folder", ""
    if all(v == "ALLOW" for v, _ in vs):
        return "ALLOW", "per-folder(%d files)" % len(vs), ""
    return "UNKNOWN", "per-folder mixed", ""


def entry_points(path):
    ep = {}
    for f in ("pyproject.toml", "setup.py", "package.json", "Cargo.toml", "go.mod", "README.md", "SKILL.md"):
        if os.path.isfile(os.path.join(path, f)):
            ep[f] = hashlib.sha256(open(os.path.join(path, f), "rb").read()).hexdigest()[:16]
    skills = []
    for dp, _, fs in os.walk(path):
        if "SKILL.md" in fs:
            skills.append(os.path.relpath(dp, path))
        if len(skills) >= 200:
            break
    if skills:
        ep["skills_found"] = len(skills)
    return ep


def static_gates(path):
    """Находки не блокируют скачивание (код не исполняется), а отправляют компонент в карантин с цифрами."""
    res = {}
    if shutil.which("gitleaks"):
        rp = os.path.join(STATE, "gl_%d.json" % os.getpid())
        rc, out = sh(["gitleaks", "detect", "--no-git", "--source", path, "--redact", "--exit-code", "7",
                      "--report-format", "json", "--report-path", rp], 180)
        n = 0
        try:
            n = len(json.load(open(rp)) or [])
            os.remove(rp)
        except Exception:
            pass
        res["gitleaks"] = "PASS" if rc == 0 else ("FINDINGS:%d" % n if rc == 7 else "ERROR:" + out[-100:])
    else:
        res["gitleaks"] = "UNAVAILABLE"
    if shutil.which("semgrep"):
        rc, out = sh(["semgrep", "--config", "auto", "--json", "--quiet", "--timeout", "10", "--max-target-bytes", "1000000", path], 300)
        try:
            j = json.loads(out[out.index("{"):]) if "{" in out else {}
        except Exception:
            j = {}
        rs = j.get("results")
        if rs is None:
            res["semgrep"] = "UNAVAILABLE_OR_ERROR"
        else:
            err = sum(1 for r in rs if (r.get("extra", {}).get("severity") == "ERROR"))
            res["semgrep"] = "PASS" if not rs else "FINDINGS:%d(error:%d)" % (len(rs), err)
    else:
        res["semgrep"] = "UNAVAILABLE"
    bad = 0
    n = 0
    for dp, _, fs in os.walk(path):
        for f in fs:
            if f.endswith(".py") and n < 400:
                n += 1
                rc, _ = sh([sys.executable, "-I", "-m", "py_compile", os.path.join(dp, f)], 20)
                bad += rc != 0
    res["py_compile"] = {"checked": n, "failed": bad}
    return res


def write_need(name, role, note, entry, sha):
    need = {"id": "INT-" + name, "kind": "plan", "title": "Тонкий адаптер NOX для готового компонента «%s» (%s)" % (name, role),
            "category": "integration", "priority": "P2",
            "acceptance": "файл-адаптер в ops/generated/integrations/%s.md: как подключить, какой интерфейс NOX вызывает "
                          "компонент, как откатить; без выдумок, только по реальным точкам входа" % name,
            "steps": ["прочитать staging/vendor/%s/MANIFEST.json" % name, "описать тонкий адаптер (вызов из шины nox_codec)",
                      "указать ресурсные ограничения: nice 19, уступка чату, STOP"],
            "mechanism": "%s; commit %s; точки входа: %s; гейты/карантин: см. MANIFEST.json (находки разобрать до подключения)" % (note, sha, ", ".join(sorted(entry)) or "нет"),
            "target": "ops/generated/integrations/%s.md" % name,
            "style": "краткий проверяемый план: файлы, шаги, критерий приёмки; без выдумок"}
    fp = os.path.join(NEEDS, "INT-%s.json" % re.sub(r"\W", "_", name))
    json.dump(need, open(fp, "w", encoding="utf-8"), ensure_ascii=False)
    return fp


def process(name, repo, role, note, url=None, trusted=True):
    if stopped():
        return receipt(name, "HOLD", "STOP:" + stopped())
    b = body()
    if b.get("mode") == "YIELD":
        return receipt(name, "HOLD", "governor_yield:" + str(b.get("reason")))
    free = ssd_free_gib()
    if free < MIN_SSD_GIB + 1:
        return receipt(name, "HOLD", "ssd_reserve free=%.1f GiB < %.0f+1" % (free, MIN_SSD_GIB))
    dst = os.path.join(VENDOR, name)
    tmp = dst + ".tmp%d" % os.getpid()
    shutil.rmtree(tmp, ignore_errors=True)
    src = url or "https://github.com/%s.git" % repo
    rc, out = sh(["git", "clone", "--depth", "1", "--single-branch", "--no-tags", src, tmp], CLONE_TIMEOUT)
    if rc != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        return receipt(name, "FAIL", "clone_rc=%s %s" % (rc, out[-160:]))
    _, sha = sh(["git", "rev-parse", "HEAD"], 20, tmp)
    sha = sha.strip()[:12]
    shutil.rmtree(os.path.join(tmp, ".git"), ignore_errors=True)
    for ex in EXCLUDE_DIRS.get(name, []):
        shutil.rmtree(os.path.join(tmp, ex), ignore_errors=True)
    mb = dir_mb(tmp)
    if mb > MAX_REPO_MB:
        shutil.rmtree(tmp, ignore_errors=True)
        return receipt(name, "HOLD", "too_big %.0f MB > %d" % (mb, MAX_REPO_MB), {"commit": sha})
    verdict, spdx, head = license_of(tmp)
    if verdict != "ALLOW":
        shutil.rmtree(tmp, ignore_errors=True)
        return receipt(name, "HOLD", "license_%s (%s) — решение владельца" % (verdict, spdx), {"commit": sha})
    gates = static_gates(tmp)
    quarantine = any(str(v).startswith("FINDINGS") for v in gates.values())
    ep = entry_points(tmp)
    man = {"name": name, "repo": repo, "role": role, "note": note, "commit": sha, "license": spdx, "size_mb": round(mb, 1),
           "entry": ep, "gates": gates, "trusted_manifest": trusted, "fetched": now(),
           "state": "VENDORED_QUARANTINE" if quarantine else "VENDORED_NOT_INSTALLED", "install": "нет: ставит только лидер после адаптера и гейтов"}
    json.dump(man, open(os.path.join(tmp, "MANIFEST.json"), "w"), ensure_ascii=False, indent=1)
    shutil.rmtree(dst, ignore_errors=True)
    os.rename(tmp, dst)
    nf = write_need(name, role, note, ep, sha)
    return receipt(name, "PASS", "vendored+need" + ("+QUARANTINE" if quarantine else ""), {"quarantine": quarantine, "commit": sha, "license": spdx, "size_mb": round(mb, 1), "gates": gates,
                                                    "need": os.path.basename(nf), "dir": dst})


def discover(limit=10):
    """Поиск новых готовых репозиториев. Только кандидаты: статус UNVERIFIED, чужой код не исполняется."""
    q = "topic:llm-agents license:mit pushed:>%s stars:>800" % time.strftime("%Y-%m-%d", time.gmtime(time.time() - 60 * 86400))
    u = "https://api.github.com/search/repositories?per_page=%d&sort=stars&q=%s" % (limit, urllib.request.quote(q))
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "nox-fi", "Accept": "application/vnd.github+json"})
        items = json.load(urllib.request.urlopen(req, timeout=30)).get("items", [])
    except Exception as e:
        return receipt("discover", "FAIL", "search_error " + repr(e)[:160])
    known = {m[1].lower() for m in MANIFEST}
    cand = [{"repo": i["full_name"], "stars": i["stargazers_count"], "license": (i.get("license") or {}).get("spdx_id"),
             "pushed": i["pushed_at"][:10], "desc": (i.get("description") or "")[:140]}
            for i in items if i["full_name"].lower() not in known and not i.get("archived")]
    json.dump({"ts": now(), "status": "UNVERIFIED", "candidates": cand}, open(os.path.join(STATE, "fi_candidates.json"), "w"),
              ensure_ascii=False, indent=1)
    return receipt("discover", "PASS", "%d candidates (UNVERIFIED)" % len(cand), {"top": [c["repo"] for c in cand[:5]]})


def run_discovered(limit=3):
    try:
        c = json.load(open(os.path.join(STATE, "fi_candidates.json")))["candidates"]
    except Exception:
        return []
    out = []
    for x in c[:limit]:
        if x.get("license") not in ("MIT", "Apache-2.0", "BSD-3-Clause", "BSD-2-Clause", "ISC"):
            continue
        nm = "x-" + re.sub(r"\W", "_", x["repo"].split("/")[1])
        out.append(process(nm, x["repo"], "discovered", x["desc"], trusted=False))
        time.sleep(PAUSE_S)
    return out


def rollback(name):
    d = os.path.join(VENDOR, name)
    if os.path.realpath(d).startswith(os.path.realpath(VENDOR) + os.sep):
        shutil.rmtree(d, ignore_errors=True)
        fp = os.path.join(NEEDS, "INT-%s.json" % re.sub(r"\W", "_", name))
        if os.path.exists(fp):
            os.remove(fp)
        return receipt(name, "ROLLBACK", "vendor+need removed")
    return receipt(name, "FAIL", "bad_path")


def once(only=None, disc=False):
    try:
        os.nice(19)
    except OSError:
        pass
    sh("ionice -c3 -p %d" % os.getpid(), 5)
    res = []
    try: _skip = set(json.load(open(os.path.join(ST, "state", "fi_skip.json"))))  # владелец 22.12: убранное не скачивать повторно
    except Exception: _skip = set()
    for name, repo, role, note in MANIFEST:
        if name in _skip and not (only and name in only):
            continue
        if only and name not in only:
            continue
        if os.path.isfile(os.path.join(VENDOR, name, "MANIFEST.json")):
            continue
        r = process(name, repo, role, note)
        res.append((name, r["status"], r["reason"][:70]))
        if r["reason"].startswith(("STOP", "governor_yield", "ssd_reserve")):
            break
        time.sleep(PAUSE_S)
    if disc:
        discover()
        for r in run_discovered():
            res.append((r["name"], r["status"], r["reason"][:70]))
    json.dump({"ts": now(), "v": VERSION, "results": res}, open(os.path.join(STATE, "fi_last.json"), "w"), ensure_ascii=False)
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--rollback" in a:
        print(rollback(a[a.index("--rollback") + 1])); sys.exit(0)
    only = set(a[a.index("--only") + 1].split(",")) if "--only" in a else None
    if "--discover" in a:
        print(discover()); sys.exit(0)
    if "--loop" in a:
        m0 = os.path.getmtime(__file__)
        while not stopped():
            print(json.dumps(once(only, disc=True), ensure_ascii=False), flush=True)
            for _ in range(6 * 3600 // 60):
                time.sleep(60)
                if os.path.getmtime(__file__) != m0 or stopped():
                    break
            if os.path.getmtime(__file__) != m0:
                os.execv(sys.executable, [sys.executable] + sys.argv)
        sys.exit(0)
    for row in once(only, disc="--with-discover" in a):
        print("%-26s %-8s %s" % row)
