"""IMP-VIBE-011: быстрые гейты ruff + pyright. Готовность: TL1 (клон; сами инструменты на K1 не запускались).

Модуль строит argv, разбирает JSON-вывод и выносит вердикт. Исполнение — инъектируемый runner(argv, files)->(rc, stdout, stderr);
в проде это nox.safety.sandbox.run_isolated (закрыт refonly). Инструмент не найден/вывод не разобрался/runner упал -> HOLD_UNKNOWN, НИКОГДА не PASS.
Установка ruff/pyright — владелец/K1 (TODO).
"""
from __future__ import annotations
import json, shutil
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class GateResult:
    tool: str
    verdict: str                    # PASS | FAIL | HOLD_UNKNOWN
    findings: list = field(default_factory=list)
    note: str = ""


def ruff_argv(path: str = ".") -> list:
    exe = shutil.which("ruff") or "ruff"
    return [exe, "check", "--output-format=json", "--no-cache", path]


def pyright_argv(path: str = ".") -> list:
    exe = shutil.which("pyright") or "pyright"
    return [exe, "--outputjson", path]


def parse_ruff(rc: int, out: str) -> GateResult:
    try: items = json.loads(out or "[]")
    except ValueError: return GateResult("ruff", "HOLD_UNKNOWN", note="UNPARSEABLE")
    if not isinstance(items, list): return GateResult("ruff", "HOLD_UNKNOWN", note="BAD_SHAPE")
    f = [f"{i.get('code')}@{i.get('filename')}:{(i.get('location') or {}).get('row')}" for i in items]
    return GateResult("ruff", "FAIL" if f else ("PASS" if rc == 0 else "HOLD_UNKNOWN"), f, "" if (f or rc == 0) else f"RC={rc}")


def parse_pyright(rc: int, out: str) -> GateResult:
    try: d = json.loads(out or "{}")
    except ValueError: return GateResult("pyright", "HOLD_UNKNOWN", note="UNPARSEABLE")
    if not isinstance(d, dict) or "generalDiagnostics" not in d: return GateResult("pyright", "HOLD_UNKNOWN", note="BAD_SHAPE")
    errs = [f"{x.get('rule', 'error')}@{x.get('file')}:{(x.get('range') or {}).get('start', {}).get('line')}" for x in d["generalDiagnostics"] if x.get("severity") == "error"]
    return GateResult("pyright", "FAIL" if errs else "PASS", errs)


Runner = Callable[[list, dict], tuple]


def run_gates(files: dict, runner: Optional[Runner]) -> dict:
    """Итог: PASS только если ОБА инструмента дали PASS. Любой HOLD_UNKNOWN -> итог HOLD_UNKNOWN; любой FAIL -> FAIL."""
    if runner is None:
        return {"verdict": "HOLD_UNKNOWN", "results": [], "note": "NO_RUNNER"}
    res = []
    for argv, parse in ((ruff_argv(), parse_ruff), (pyright_argv(), parse_pyright)):
        try:
            rc, out, _ = runner(argv, files)
            res.append(parse(rc, out))
        except Exception as e:
            res.append(GateResult(argv[0], "HOLD_UNKNOWN", note="RUNNER_ERROR:" + type(e).__name__))
    vs = {r.verdict for r in res}
    return {"verdict": "FAIL" if "FAIL" in vs else ("HOLD_UNKNOWN" if "HOLD_UNKNOWN" in vs else "PASS"), "results": res}
