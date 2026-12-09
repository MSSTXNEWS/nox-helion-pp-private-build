"""IMP-VIBE-001 + CAN-LOOP-002: тесты как ТЗ (test-first). Готовность: TL1 (клон).

Пакет задачи = тесты. Приёмка: (1) тесты содержат реальные проверки (assert/assertX) и негативный случай (raises/UNKNOWN/Hold);
(2) RED: на пустой/прежней реализации тесты ПАДАЮТ (иначе тест ничего не проверяет); (3) GREEN: на новой реализации проходят.
Исполнение тестов — инъектируемый runner(impl_src, tests_src)->(ok, log): в проде это sandbox.run_isolated (под refonly); здесь исполнение НЕ делается.
Нет runner/ошибка runner -> HOLD_UNKNOWN (не PASS).
"""
from __future__ import annotations
import ast
from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass
class SpecVerdict:
    status: str                    # SPEC_OK | SPEC_WEAK | RED_GREEN_OK | NOT_RED | NOT_GREEN | HOLD_UNKNOWN
    findings: list = field(default_factory=list)


_NEG = ("assertRaises", "assertRaisesRegex", "raises", "HoldUnknown", "Hold", "UNKNOWN", "HOLD_UNKNOWN")


def analyze_tests(tests_src: str) -> SpecVerdict:
    try: tree = ast.parse(tests_src)
    except SyntaxError as e: return SpecVerdict("SPEC_WEAK", [f"SYNTAX:{e.lineno}"])
    tests = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test")]
    f = []
    if not tests: f.append("NO_TESTS")
    for t in tests:
        has = any(isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and getattr(n.func, "attr", "").startswith("assert")) or
                  (isinstance(n, ast.With)) for n in ast.walk(t))
        if not has: f.append(f"NO_ASSERT:{t.name}")
        if all(isinstance(b, (ast.Pass, ast.Expr)) and (isinstance(b, ast.Pass) or isinstance(getattr(b, "value", None), ast.Constant)) for b in t.body):
            f.append(f"EMPTY_TEST:{t.name}")
    if tests and not any(w in tests_src for w in _NEG): f.append("NO_NEGATIVE_CASE")
    if "assert True" in tests_src or "assertTrue(True)" in tests_src: f.append("TAUTOLOGY")
    return SpecVerdict("SPEC_WEAK" if f else "SPEC_OK", f)


Runner = Callable[[str, str], tuple]


def red_green(tests_src: str, before_impl: str, after_impl: str, runner: Optional[Runner]) -> SpecVerdict:
    spec = analyze_tests(tests_src)
    if spec.status != "SPEC_OK": return spec
    if runner is None: return SpecVerdict("HOLD_UNKNOWN", ["NO_RUNNER"])
    try:
        ok_before, _ = runner(before_impl, tests_src)
        ok_after, log = runner(after_impl, tests_src)
    except Exception as e:
        return SpecVerdict("HOLD_UNKNOWN", ["RUNNER_ERROR:" + type(e).__name__])
    if ok_before is None or ok_after is None: return SpecVerdict("HOLD_UNKNOWN", ["RUNNER_UNKNOWN"])
    if ok_before: return SpecVerdict("NOT_RED", ["TESTS_PASS_WITHOUT_IMPLEMENTATION"])
    if not ok_after: return SpecVerdict("NOT_GREEN", [str(log)[-200:]])
    return SpecVerdict("RED_GREEN_OK")
