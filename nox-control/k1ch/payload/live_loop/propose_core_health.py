#!/usr/bin/env python3
"""Готовит предложение-патч core.ok. Живой web_server.py только читается."""
import difflib, hashlib, json, os, py_compile, re
SRC = "/workspace/nox/web/pkg/server/web_server.py"; H = "/workspace/nox/staging/live_loop/proposal"
src = open(SRC, encoding="utf-8").read()
old_url = '        raw = urllib.request.urlopen("http://127.0.0.1:8090/health", timeout=timeout).read()\n'
old_parse = '        health = _j.loads(raw)\n'
out = {"src_sha256": hashlib.sha256(src.encode()).hexdigest()}
a = src.find("def _core_health_fast(")
b = src.find('return {"ok": False, "source": "core/health"', a)
fn = src[a:b] if a >= 0 and b > a else ""
if fn.count(old_url) != 1 or fn.count(old_parse) != 1:
    out["result"] = "ANCHOR_NOT_FOUND (уже исправлено или код изменился)"
else:
    new_url = ('        _fc = CC._FGC.config() if CC._FGC is not None else {}\n'
               '        host = "127.0.0.1:8104" if (CC._k1_fast_ok("") or _fc.get("enabled") is True) else CORE   # тот же выбор, что в CC.health()\n'
               '        raw = urllib.request.urlopen("http://%s/health" % host, timeout=timeout).read()\n')
    new_parse = ('        health = _j.loads(raw) if raw.lstrip().startswith(b"{") else {"status": raw.decode("utf-8", "replace").strip()}\n'
                 '        if str(health.get("status", "")).strip().lower() != "ok": raise RuntimeError("core not ready")\n')
    new = src[:a] + fn.replace(old_url, new_url).replace(old_parse, new_parse) + src[b:]
    os.makedirs(H, exist_ok=True)
    cand = H + "/web_server.candidate.py"
    open(cand, "w", encoding="utf-8").write(new)
    py_compile.compile(cand, cfile=H + "/candidate.pyc", doraise=True)
    d = "".join(difflib.unified_diff(src.splitlines(True), new.splitlines(True), "a/web_server.py", "b/web_server.py"))
    open(H + "/core_health_8104.patch", "w", encoding="utf-8").write(d)
    out.update(result="PROPOSAL_WRITTEN_NOT_APPLIED", py_compile=True, patch=H + "/core_health_8104.patch", diff=d)
    # проба новой логики без изменения сервиса
    import urllib.request
    try: out["probe_8104_health"] = urllib.request.urlopen("http://127.0.0.1:8104/health", timeout=2).read()[:80].decode("utf-8", "replace")
    except Exception as e: out["probe_8104_health"] = repr(e)[:100]
print(json.dumps(out, ensure_ascii=False))
