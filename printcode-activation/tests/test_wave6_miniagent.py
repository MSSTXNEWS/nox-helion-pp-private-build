"""IMP-VIBE-002 mini-SWE-agent: границы цикла, белый список, STOP на шаге, никакого PASS без прогона тестов. TL1."""
import unittest
from _env import make_env
from nox.vibe import miniagent as ma

EDIT = "a.py\n<<<<<<< SEARCH\nx = 1\n=======\nx = 2\n>>>>>>> REPLACE"


def script(*replies):
    it = iter(replies); calls = []
    def b(msgs): calls.append(list(msgs)); return next(it, "DONE")
    b.calls = calls; return b


class Agent(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_edit_run_done_pass(self):
        r = ma.run_agent("t", {"a.py": "x = 1\n"}, script(EDIT, "RUN: python3 -m pytest -q", "DONE"), runner=lambda a, f: (0, "ok" if f["a.py"] == "x = 2\n" else "stale"))
        self.assertEqual((r.status, r.steps), ("DONE_TESTS_PASS", 3)); self.assertEqual(r.files, {"a.py": "x = 2\n"}); self.assertEqual([t["action"] for t in r.trace], ["edit", "run", "done"])
    def test_no_pass_without_tests_or_after_late_edit(self):
        self.assertEqual(ma.run_agent("t", {"a.py": "x = 1\n"}, script(EDIT, "DONE")).status, "HOLD_NATIVE_EVIDENCE")
        r = ma.run_agent("t", {"a.py": "x = 1\n"}, script("RUN: python3 -m pytest", EDIT, "DONE"), runner=lambda a, f: (0, ""))
        self.assertEqual(r.status, "HOLD_NATIVE_EVIDENCE")                                          # правка после зелёного прогона не засчитывается
        self.assertEqual(ma.run_agent("t", {}, script("RUN: python3 -m pytest", "DONE"), runner=lambda a, f: (1, "fail")).status, "HOLD_NATIVE_EVIDENCE")
    def test_no_runner_holds(self):
        self.assertEqual(ma.run_agent("t", {}, script("RUN: python3 -m pytest")).status, "HOLD_ERROR:AGENT_NO_RUNNER")
    def test_command_whitelist(self):
        for c, code in (("rm -rf x", "NOT_ALLOWED"), ("python3 -m pytest; rm x", "METACHAR"), ("python3 -m pytest $(id)", "METACHAR"), ("python3 -m pytest /etc", "PATH"), ("python3 -m pytest ../x", "PATH"), ("", "METACHAR"), ("python3 -c 1", "NOT_ALLOWED")):
            with self.assertRaises(ma.Hold, msg=c) as cm: ma.check_cmd(c)
            self.assertIn(code, str(cm.exception))
        self.assertEqual(ma.check_cmd("ruff check src"), ["ruff", "check", "src"])
    def test_bad_action_and_errors_fed_back(self):
        b = script("болтовня", EDIT.replace("x = 1", "nope"), "DONE"); r = ma.run_agent("t", {"a.py": "x = 1\n"}, b)
        self.assertEqual([t["action"] for t in r.trace], ["error", "error", "done"]); self.assertIn("ERROR:AGENT_BAD_ACTION", b.calls[1][-1]["content"]); self.assertIn("SEARCH_MISSING", b.calls[2][-1]["content"])
    def test_step_limit_capped(self):
        b = script(*["болтовня"] * 100); r = ma.run_agent("t", {}, b, max_steps=10 ** 6); self.assertEqual((r.status, r.steps), ("HOLD_STEP_LIMIT", ma.MAX_STEPS))
    def test_stop_checked_every_step(self):
        n = []
        def b(msgs):
            n.append(1)
            if len(n) == 2: (self.d / "STOP").write_text("x")
            return "болтовня"
        r = ma.run_agent("t", {}, b); self.assertEqual((r.status, r.steps, len(n)), ("HOLD_STOP", 2, 2))
    def test_protected_and_escape_and_secret_edits_blocked(self):
        for path in ("nox/safety/stop.py", "../x.py"):
            e = f"{path}\n<<<<<<< SEARCH\na\n=======\nb\n>>>>>>> REPLACE"; r = ma.run_agent("t", {path: "a\n"}, script(e, "DONE")); self.assertEqual(r.files, {}); self.assertEqual(r.trace[0]["action"], "error")
        sec = "a.py\n<<<<<<< SEARCH\nx = 1\n=======\nt = 'ghp_" + "a" * 36 + "'\n>>>>>>> REPLACE"; self.assertEqual(ma.run_agent("t", {"a.py": "x = 1\n"}, script(sec, "DONE")).files, {})
    def test_output_truncated(self):
        b = script("RUN: python3 -m pytest", "DONE"); ma.run_agent("t", {}, b, runner=lambda a, f: (0, "z" * 10 ** 6)); self.assertLessEqual(len(b.calls[1][-1]["content"]), ma.MAX_OUT + 20)


if __name__ == "__main__": unittest.main()
