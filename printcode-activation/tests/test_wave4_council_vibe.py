"""WAVE-4: консилиум (IMP-CONS-001/007/008/009) и вайб-кодинг (IMP-VIBE-001/006/010/011). Сборочная проверка в клоне (TL1)."""
import json, unittest
from _env import make_env


class SelfConsistency(unittest.TestCase):
    def test_majority_answer(self):
        from nox.council.selfconsistency import self_consistent
        seq = ["4", "4", "5", "4", "4"]; r = self_consistent(lambda i: seq[i], 5)
        self.assertEqual((r.status, r.answer), ("ANSWER", "4")); self.assertGreater(r.agreement, 0.7)
    def test_tie_is_hold_unknown(self):
        from nox.council.selfconsistency import self_consistent
        seq = ["a", "b", "a", "b"]; r = self_consistent(lambda i: seq[i], 4); self.assertEqual((r.status, r.reason), ("HOLD_UNKNOWN", "TIE"))
    def test_verify_filters_unverified(self):
        from nox.council.selfconsistency import self_consistent
        seq = ["x", "x", "x", "7", "7"]
        r = self_consistent(lambda i: seq[i], 5, verify=lambda a: a == "7"); self.assertEqual(r.answer, "7")     # частый, но непроверенный «x» не побеждает
    def test_nothing_verified_hold(self):
        from nox.council.selfconsistency import self_consistent
        r = self_consistent(lambda i: "z", 4, verify=lambda a: None); self.assertEqual((r.status, r.reason), ("HOLD_UNKNOWN", "NOT_ENOUGH_VALID_SAMPLES"))
    def test_errors_counted_and_low_agreement(self):
        from nox.council.selfconsistency import self_consistent
        def f(i):
            if i == 0: raise RuntimeError()
            return ["a", "b", "c", "d", "e"][i]
        r = self_consistent(f, 5, min_agreement=0.5); self.assertEqual(r.errors, 1); self.assertEqual(r.status, "HOLD_UNKNOWN")
    def test_normalize(self):
        from nox.council.selfconsistency import self_consistent
        seq = [" Да", "да ", "ДА", "нет"]; r = self_consistent(lambda i: seq[i], 4, normalize=lambda s: s.strip().lower()); self.assertEqual(r.status, "ANSWER")


def _judge(truth_pref="longer", bias=None):
    """Детерминированный судья: предпочитает ответ с «OK»; bias='first' всегда выбирает первый."""
    def fn(task, a, b):
        if bias == "first": return "A"
        return "A" if "OK" in a and "OK" not in b else "B" if "OK" in b and "OK" not in a else "TIE"
    return fn

GOLD = [("t1", "OK x", "bad", "A"), ("t2", "bad", "OK y", "B"), ("t3", "OK z", "meh", "A"), ("t4", "meh", "OK w", "B")]

class Poll(unittest.TestCase):
    def _panel(self, fams=("f1", "f2", "f3", "f4")):
        from nox.council.poll import Judge, Panel
        js = [Judge(f"j{i}", f, _judge()) for i, f in enumerate(fams)]
        return Panel(js), js
    def test_verify_judge_accepts_and_rejects(self):
        from nox.council.poll import Judge, verify_judge
        good = Judge("g", "f", _judge()); bad = Judge("b", "f", _judge(bias="first"))
        self.assertEqual(verify_judge(good, GOLD), 1.0); self.assertTrue(good.calibrated)
        self.assertLess(verify_judge(bad, GOLD), 0.8); self.assertFalse(bad.calibrated)
    def test_too_few_golden_cases_not_calibrated(self):
        from nox.council.poll import Judge, verify_judge
        j = Judge("g", "f", _judge()); verify_judge(j, GOLD[:2]); self.assertFalse(j.calibrated)
    def test_uncalibrated_panel_hold(self):
        p, _ = self._panel(); v = p.judge_pair("t", "OK a", "bad"); self.assertEqual(v.status, "HOLD_UNKNOWN"); self.assertIn("PANEL_BELOW_MIN", v.flags)
    def test_panel_winner(self):
        p, _ = self._panel(); p.calibrate(GOLD); v = p.judge_pair("t", "OK a", "bad"); self.assertEqual((v.status, v.winner), ("WINNER", "A"))
    def test_self_preference_excluded(self):
        p, _ = self._panel(("f1", "f2", "f3", "f4")); p.calibrate(GOLD)
        v = p.judge_pair("t", "OK a", "bad", author_families=("f1",)); self.assertEqual(v.excluded.get("j0"), "SELF_PREFERENCE_FAMILY"); self.assertEqual(v.status, "WINNER")
        v2 = p.judge_pair("t", "OK a", "bad", author_families=("f1", "f2")); self.assertEqual(v2.status, "HOLD_UNKNOWN")       # осталось <3 семейств
    def test_position_bias_becomes_tie_vote(self):
        from nox.council.poll import Judge, Panel
        js = [Judge(f"j{i}", f"f{i}", _judge(bias="first")) for i in range(3)]
        for j in js: j.calibrated = True                 # принудительно (в обход calibrate) для проверки именно позиционной защиты
        v = Panel(js).judge_pair("t", "x", "y"); self.assertEqual(v.status, "TIE"); self.assertTrue(any(f.startswith("POSITION_BIAS") for f in v.flags))
    def test_length_bias_flag_only_on_narrow_margin(self):
        from nox.council.poll import Judge, Panel
        inv = lambda t, a, b: {"A": "B", "B": "A"}.get(_judge()(t, a, b), "TIE")
        js = [Judge(f"j{i}", f"f{i}", _judge()) for i in range(3)] + [Judge(f"i{i}", f"g{i}", inv) for i in range(2)]
        for j in js: j.calibrated = True
        v = Panel(js).judge_pair("t", "OK " + "слово " * 200, "bad"); self.assertEqual(v.winner, "A"); self.assertIn("LENGTH_BIAS_SUSPECT", v.flags)
        p, _ = self._panel(("f1", "f2", "f3")); p.calibrate(GOLD)
        self.assertNotIn("LENGTH_BIAS_SUSPECT", p.judge_pair("t", "OK " + "слово " * 200, "bad").flags)       # единогласие — не флаг
    def test_judge_error_excluded(self):
        from nox.council.poll import Judge, Panel
        def boom(*a): raise RuntimeError()
        js = [Judge(f"j{i}", f"f{i}", _judge()) for i in range(3)] + [Judge("jx", "f9", boom)]
        for j in js: j.calibrated = True
        v = Panel(js).judge_pair("t", "OK a", "bad"); self.assertEqual(v.excluded["jx"], "ERROR"); self.assertEqual(v.status, "WINNER")


class TestFirst(unittest.TestCase):
    GOOD = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertEqual(add(1,2),3)\n    def test_neg(self):\n        with self.assertRaises(ValueError): add('x',1)\n"
    def test_good_spec(self):
        from nox.vibe.testfirst import analyze_tests; self.assertEqual(analyze_tests(self.GOOD).status, "SPEC_OK")
    def test_weak_specs(self):
        from nox.vibe.testfirst import analyze_tests
        for src, code in (("def test_a():\n    pass\n", "NO_ASSERT"), ("x = 1\n", "NO_TESTS"), ("def test_a():\n    assert True\n", "TAUTOLOGY"), ("def test_a():\n    assert add(1,2)==3\n", "NO_NEGATIVE_CASE"), ("def test_(:\n", "SYNTAX")):
            r = analyze_tests(src); self.assertEqual(r.status, "SPEC_WEAK"); self.assertTrue(any(code in f for f in r.findings), (src, r.findings))
    def test_red_green(self):
        from nox.vibe.testfirst import red_green
        runner = lambda impl, tests: ("return a + b" in impl, "log")
        self.assertEqual(red_green(self.GOOD, "def add(a,b): pass", "def add(a,b): return a + b", runner).status, "RED_GREEN_OK")
    def test_not_red_not_green_unknown(self):
        from nox.vibe.testfirst import red_green
        always = lambda impl, tests: (True, ""); never = lambda impl, tests: (False, "x")
        self.assertEqual(red_green(self.GOOD, "a", "b", always).status, "NOT_RED"); self.assertEqual(red_green(self.GOOD, "a", "b", never).status, "NOT_GREEN")
        self.assertEqual(red_green(self.GOOD, "a", "b", None).status, "HOLD_UNKNOWN"); self.assertEqual(red_green(self.GOOD, "a", "b", lambda i, t: (None, "")).status, "HOLD_UNKNOWN")
        def boom(i, t): raise RuntimeError()
        self.assertEqual(red_green(self.GOOD, "a", "b", boom).status, "HOLD_UNKNOWN")


FILES = {"m.py": "def f(x):\n    return x + 1\n\ndef g():\n    return f(2)\n"}
BLOCK = "m.py\n<<<<<<< SEARCH\n    return x + 1\n=======\n    return x + 2\n>>>>>>> REPLACE\n"

class DiffEdit(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_apply_with_shas(self):
        from nox.vibe.diffedit import parse_blocks, apply_edits
        out = apply_edits(FILES, parse_blocks(BLOCK)); self.assertIn("x + 2", out["m.py"]["text"]); self.assertNotEqual(out["m.py"]["base_sha"], out["m.py"]["result_sha"])
    def test_ambiguous_missing_and_syntax(self):
        from nox.vibe.diffedit import parse_blocks, apply_edits, Edit; from nox.common import Hold
        with self.assertRaises(Hold): apply_edits({"m.py": "a=1\na=1\n"}, [Edit("m.py", "a=1", "a=2")])
        with self.assertRaises(Hold): apply_edits(FILES, [Edit("m.py", "нет такого", "x")])
        with self.assertRaises(Hold): apply_edits(FILES, [Edit("m.py", "return x + 1", "return (")])
        with self.assertRaises(Hold): parse_blocks("просто текст")
    def test_protected_path_and_escape_and_secret(self):
        from nox.vibe.diffedit import apply_edits, Edit; from nox.common import Hold
        for p in ("nox/safety/stop.py", "../etc/passwd", "/abs.py"):
            with self.assertRaises(Hold): apply_edits({p: "x = 1\n"}, [Edit(p, "x = 1", "x = 2")])
        with self.assertRaises(Hold): apply_edits(FILES, [Edit("m.py", "return x + 1", "return 'ghp_" + "c" * 36 + "'")])
    def test_repo_map(self):
        from nox.vibe.diffedit import repo_map
        m = repo_map({"a.py": "class A:\n    def m(self, x): pass\ndef f(a, b): pass\n", "b.py": "def (:"}); self.assertIn("class A", m); self.assertIn("def f(a, b)", m); self.assertIn("syntax error", m)


class Structural(unittest.TestCase):
    SRC = "def old(x):\n    return x\n\nclass C:\n    def m(self):\n        return old(1)  # old stays in comment\n\nS = 'old'\n"
    def test_find_defs(self):
        from nox.vibe.structural import find_defs; self.assertEqual([d[1] for d in find_defs(self.SRC)], ["old", "C", "m"])
    def test_rename_structural_leaves_strings_and_comments(self):
        from nox.vibe.structural import rename_def
        out = rename_def(self.SRC, "old", "new"); self.assertIn("def new(x)", out); self.assertIn("return new(1)", out); self.assertIn("S = 'old'", out); self.assertIn("# old stays", out)
    def test_bad_ident_and_syntax(self):
        from nox.vibe.structural import rename_def; from nox.common import Hold
        with self.assertRaises(Hold): rename_def(self.SRC, "old", "1bad")
        with self.assertRaises(Hold): rename_def("def (:", "a", "b")
    def test_availability_and_astgrep_hold_when_absent(self):
        from nox.vibe import structural; from nox.common import Hold
        self.assertEqual(set(structural.available()), {"tree_sitter", "ast_grep"})
        if not structural.available()["ast_grep"]:
            with self.assertRaises(Hold): structural.astgrep_argv("print($A)")
        with self.assertRaises(Hold): structural.astgrep_argv("x", lang="cobol")


class Gates(unittest.TestCase):
    RUFF_FAIL = json.dumps([{"code": "F401", "filename": "a.py", "location": {"row": 1}}])
    PYR_OK = json.dumps({"generalDiagnostics": []}); PYR_ERR = json.dumps({"generalDiagnostics": [{"severity": "error", "rule": "reportX", "file": "a.py", "range": {"start": {"line": 3}}}]})
    def test_parsers(self):
        from nox.vibe.gates import parse_ruff, parse_pyright
        self.assertEqual(parse_ruff(0, "[]").verdict, "PASS"); self.assertEqual(parse_ruff(1, self.RUFF_FAIL).verdict, "FAIL")
        self.assertEqual(parse_ruff(2, "[]").verdict, "HOLD_UNKNOWN"); self.assertEqual(parse_ruff(0, "не json").verdict, "HOLD_UNKNOWN")
        self.assertEqual(parse_pyright(0, self.PYR_OK).verdict, "PASS"); self.assertEqual(parse_pyright(1, self.PYR_ERR).verdict, "FAIL"); self.assertEqual(parse_pyright(0, "{}").verdict, "HOLD_UNKNOWN")
    def test_run_gates_matrix(self):
        from nox.vibe.gates import run_gates
        def mk(r, p): return lambda argv, files: (0, "[]" if "ruff" in argv[0] and r else self.RUFF_FAIL if "ruff" in argv[0] else self.PYR_OK if p else self.PYR_ERR, "")
        self.assertEqual(run_gates({}, mk(True, True))["verdict"], "PASS"); self.assertEqual(run_gates({}, mk(False, True))["verdict"], "FAIL"); self.assertEqual(run_gates({}, mk(True, False))["verdict"], "FAIL")
    def test_no_runner_and_runner_error_never_pass(self):
        from nox.vibe.gates import run_gates
        r0 = run_gates({}, None); self.assertEqual(r0["verdict"], "HOLD_UNKNOWN"); self.assertEqual(r0["note"], "NO_RUNNER"); self.assertEqual(r0["results"], [])
        def boom(a, f): raise OSError()
        self.assertEqual(run_gates({}, boom)["verdict"], "HOLD_UNKNOWN")
    def test_argv_has_no_shell(self):
        from nox.vibe.gates import ruff_argv, pyright_argv
        self.assertIsInstance(ruff_argv(), list); self.assertIn("--output-format=json", ruff_argv()); self.assertIn("--outputjson", pyright_argv())


if __name__ == "__main__": unittest.main()
