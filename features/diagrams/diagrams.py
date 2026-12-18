"""Диаграммы: D2 (серверный рендер через /workspace/nox/bin/d2 -> SVG); mermaid/echarts рисуются на клиенте (features/web/nox-viz.js)."""
import subprocess, tempfile, os
D2 = os.environ.get("NOX_D2", "/workspace/nox/bin/d2")
def d2_svg(src, theme="0", layout="dagre", timeout=30):
    with tempfile.TemporaryDirectory() as td:
        i, o = os.path.join(td, "a.d2"), os.path.join(td, "a.svg"); open(i, "w", encoding="utf-8").write(src)
        r = subprocess.run([D2, "--theme", theme, "--layout", layout, i, o], capture_output=True, text=True, timeout=timeout)
        if r.returncode: raise RuntimeError(r.stderr[:300])
        return open(o, encoding="utf-8").read()
