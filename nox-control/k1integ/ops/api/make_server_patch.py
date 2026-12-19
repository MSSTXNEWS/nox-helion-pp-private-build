#!/usr/bin/env python3
"""make_server_patch.py <server_file.py> [--out X.patch] — ГЕНЕРИРУЕТ unified-diff патч подключения nox_v7_readonly к серверу K1. Целевой файл НЕ меняется.
Распознаёт: http.server (class ...BaseHTTPRequestHandler с def do_GET), FastAPI (app = FastAPI(...)), Flask (app = Flask(...)). Иное — HOLD (патч не выдумываем).
Применение (отдельное решение): patch -p0 --dry-run < X.patch; затем patch; модуль положить рядом: cp ops/api/nox_v7_readonly.py /workspace/nox/ops/api/.
"""
import difflib, re, sys

PRE = 'import sys as _s; _s.path.insert(0, "/workspace/nox/ops/api")'


def build(src):
    lines = src.splitlines(keepends=True); out = list(lines); kind = None
    for i, ln in enumerate(lines):
        m = re.match(r"^(\s*)def do_GET\(self\):\s*$", ln)
        if m and any(re.match(r"\s*class .*(BaseHTTPRequestHandler|SimpleHTTPRequestHandler)", l) for l in lines[:i]):
            ind = m.group(1) + "    "
            block = [f"{ind}# nox_v7_readonly (read-only /v7/*): добавлено патчем K1\n", f"{ind}{PRE}\n", f"{ind}try:\n", f"{ind}    from nox_v7_readonly import maybe_handle as _v7h\n",
                     f"{ind}    _v7r = _v7h(self.path)\n", f"{ind}except Exception:\n", f"{ind}    _v7r = None\n", f"{ind}if _v7r is not None:\n",
                     f"{ind}    self.send_response(_v7r[0]); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Content-Length', str(len(_v7r[1])))\n",
                     f"{ind}    self.end_headers(); self.wfile.write(_v7r[1]); return\n"]
            out[i + 1:i + 1] = block; kind = "http.server"; break
        m = re.match(r"^(\s*)app\s*=\s*(FastAPI|Flask)\(", ln)
        if m and ln.count("(") == ln.count(")"):
            ind, fw = m.group(1), m.group(2)
            fn = "app.include_router(_v7m.fastapi_router())" if fw == "FastAPI" else "_v7m.register_flask(app)"
            out[i + 1:i + 1] = [f"{ind}{PRE}\n", f"{ind}try:\n", f"{ind}    import nox_v7_readonly as _v7m; {fn}\n", f"{ind}except Exception as _e:\n", f"{ind}    print('nox_v7_readonly hook failed:', _e)\n"]
            kind = fw.lower(); break
    if not kind: return None, None
    return kind, "".join(out)


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    src = open(a[0], encoding="utf-8").read(); kind, new = build(src)
    if kind is None:
        print('{"status":"HOLD","why":"каркас сервера не распознан (нет do_GET/FastAPI/Flask в одну строку) — нужен ручной разбор"}'); return 3
    diff = "".join(difflib.unified_diff(src.splitlines(keepends=True), new.splitlines(keepends=True), a[0], a[0]))
    if "--out" in a: open(a[a.index("--out") + 1], "w").write(diff); print('{"status":"OK","kind":"%s","patch":"%s"}' % (kind, a[a.index("--out") + 1]))
    else: sys.stdout.write(diff)
    return 0


if __name__ == "__main__":
    sys.exit(main())
