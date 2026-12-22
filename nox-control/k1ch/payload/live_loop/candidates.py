#!/usr/bin/env python3
"""Строит кандидаты web_server.py (core.ok) и chat_core.py (крючок) из ЖИВОГО кода. Живое только читает."""
import difflib, hashlib, json, os, py_compile, sys
SRV = "/workspace/nox/web/pkg/server"; OUT = "/workspace/nox/staging/live_loop/candidate"
HOOK = ('def _ll_hook(t, text, fields):   # live_loop: пакет контекста под флагом\n'
        '    try:\n        import ll_hook\n        ll_hook.apply(t, text, fields, _speaker(t))\n'
        '    except Exception:\n        pass\n\n\n')

def core(src):
    if 'urlopen("http://%s/health" % host' in src: return src, "ALREADY"
    old_u = '        raw = urllib.request.urlopen("http://127.0.0.1:8090/health", timeout=timeout).read()\n'
    old_p = '        health = _j.loads(raw)\n'
    a = src.find("def _core_health_fast("); b = src.find('return {"ok": False, "source": "core/health"', a)
    fn = src[a:b] if 0 <= a < b else ""
    if fn.count(old_u) != 1 or fn.count(old_p) != 1: return None, "ANCHOR_NOT_FOUND"
    new_u = ('        _fc = CC._FGC.config() if CC._FGC is not None else {}\n'
             '        host = "127.0.0.1:8104" if (CC._k1_fast_ok("") or _fc.get("enabled") is True) else CORE\n'
             '        raw = urllib.request.urlopen("http://%s/health" % host, timeout=timeout).read()\n')
    new_p = ('        health = _j.loads(raw) if raw.lstrip().startswith(b"{") else {"status": raw.decode("utf-8", "replace").strip()}\n'
             '        if str(health.get("status", "")).strip().lower() != "ok": raise RuntimeError("core not ready")\n')
    return src[:a] + fn.replace(old_u, new_u).replace(old_p, new_p) + src[b:], "PATCHED"

def chat(src):
    if "def _ll_hook(" in src: return src, "ALREADY"
    d = "def _turn_payload(t, text, *, fast=False"; v = "        values = _iq_tail(text)\n"
    if src.count(d) != 1 or src.count(v) != 1 or src.find(v) < src.find(d): return None, "ANCHOR_NOT_FOUND"
    s = src.replace(v, "        if not private:\n            _ll_hook(t, text, fields)\n" + v)
    i = s.find(d)
    return s[:i] + HOOK + s[i:], "PATCHED"

def build(name):
    fn, f = {"web_server.py": (core, "core"), "chat_core.py": (chat, "wcp")}[name]
    src = open(os.path.join(SRV, name), encoding="utf-8").read()
    new, res = fn(src)
    r = {"file": name, "step": f, "result": res, "src_sha256": hashlib.sha256(src.encode()).hexdigest()}
    if new is not None:
        os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, name)
        open(p, "w", encoding="utf-8").write(new)
        py_compile.compile(p, cfile=p + "c", doraise=True)
        d = "".join(difflib.unified_diff(src.splitlines(True), new.splitlines(True), "a/" + name, "b/" + name))
        open(p + ".patch", "w", encoding="utf-8").write(d)
        r.update(py_compile=True, sha256=hashlib.sha256(new.encode()).hexdigest(), added=sum(l.startswith("+") and not l.startswith("+++") for l in d.splitlines()))
    return r

if __name__ == "__main__":
    res = [build(n) for n in (sys.argv[1:] or ["web_server.py", "chat_core.py"])]
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(1 if any(r["result"] == "ANCHOR_NOT_FOUND" for r in res) else 0)
