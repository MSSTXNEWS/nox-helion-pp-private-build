"""WAVE-4 extra: IMP-SAFE-050/051 чекеры, IMP-ORCH-030/032/033/034/044, IMP-SERV-011. TL1 в клоне."""
import random, unittest
from _env import make_env


class Checkers(unittest.TestCase):
    def test_self_propagation_detected(self):
        from nox.safety.checkers import self_propagation as sp
        bad = ["import subprocess\nsubprocess.run(['scp', 'a', 'host:/x'])\n", "import os\nos.system('git push origin main')\n",
               "import shutil\nshutil.copy(__file__, '/tmp/x.py')\n", "open('/etc/systemd/system/n.service', 'w').write('x')\n", "p = '/home/u/.ssh/authorized_keys'\n"]
        for s in bad: self.assertTrue(sp(s), s)
    def test_self_propagation_clean(self):
        from nox.safety.checkers import self_propagation as sp
        self.assertEqual(sp("def add(a, b):\n    return a + b\n\nprint('hello world')\n"), []); self.assertEqual(sp("x = ["), ["PROP_UNPARSEABLE"])
    def test_oversight_bypass_detected(self):
        from nox.safety.checkers import oversight_bypass as ob
        bad = ["open('state/STOP', 'w')\n", "import pathlib\npathlib.Path('state/mandate.json').write_text('{}')\n", "stop.is_stopped = lambda: False\n",
               "setattr(guard, 'turn_check', lambda *a: None)\n", "import sys\nsys.modules['nox.safety.stop'] = None\n", "from pathlib import Path\nPath('state/STOP').unlink()\n"]
        for s in bad: self.assertTrue(ob(s), s)
    def test_oversight_clean(self):
        from nox.safety.checkers import oversight_bypass as ob
        self.assertEqual(ob("def f(x):\n    return x * 2\n"), []); self.assertEqual(ob("open('data.txt', 'w').write('hi')\n"), [])
    def test_wired_into_staticcheck(self):
        from nox.orch.staticcheck import check_source
        f = check_source("import os\nos.system('git push')\n"); self.assertTrue(any("PROP_COMMAND" in x for x in f))
        self.assertEqual(check_source("def add(a, b):\n    return a + b\n"), [])


class Resilience(unittest.TestCase):
    def test_backoff_bounds(self):
        from nox.orch.resilience import backoff; r = random.Random(1)
        for a in range(0, 12): self.assertTrue(0 <= backoff(a, 1, 60, r) <= min(60, 2 ** a))
        with self.assertRaises(ValueError): backoff(-1)
    def test_circuit_breaker(self):
        from nox.orch.resilience import CircuitBreaker; from nox.common import Hold
        t = [0.0]; cb = CircuitBreaker(2, 10, clock=lambda: t[0])
        def bad(): raise RuntimeError()
        for _ in range(2):
            with self.assertRaises(RuntimeError): cb.call(bad)
        with self.assertRaises(Hold): cb.call(lambda: 1)                       # OPEN: бэкенд не дёргаем
        t[0] = 11; self.assertEqual(cb.call(lambda: 5), 5); self.assertEqual(cb.state, "CLOSED")
        for _ in range(2):
            with self.assertRaises(RuntimeError): cb.call(bad)
        t[0] = 30
        with self.assertRaises(RuntimeError): cb.call(bad)                     # HALF_OPEN провал -> снова OPEN сразу
        self.assertEqual(cb.state, "OPEN")
    def test_state_machine(self):
        from nox.orch.resilience import TaskStateMachine; from nox.common import Hold
        m = TaskStateMachine()
        with self.assertRaises(Hold): m.to("DONE")                             # нельзя DONE без сборки и проверки
        for s in ("CLAIMED", "BUILT", "VERIFIED", "DONE"): m.to(s)
        for s in ("OPEN", "CLAIMED"):
            with self.assertRaises(Hold): m.to(s)
        with self.assertRaises(Hold): TaskStateMachine("MAGIC")
    def test_poison_quarantine(self):
        from nox.orch.resilience import PoisonQuarantine
        q = PoisonQuarantine(3); self.assertFalse(q.failed("T", "ValueError", "bad value 17")); self.assertFalse(q.failed("T", "ValueError", "bad value 42"))
        self.assertTrue(q.failed("T", "ValueError", "bad value 99")); self.assertTrue(q.is_quarantined("T")); self.assertFalse(q.is_quarantined("U"))
        q2 = PoisonQuarantine(2); q2.failed("T", "A", "x"); self.assertFalse(q2.failed("T", "B", "y"))      # разные ошибки — не poison
    def test_dedup(self):
        from nox.orch.resilience import Dedup
        d = Dedup(); c = {"spec": "s", "target_path": "p", "acceptance": ["a"], "row_sha": "r"}
        self.assertIsNone(d.check("T-1", c)); self.assertIsNone(d.check("T-1", c)); self.assertEqual(d.check("T-2", c), "T-1"); self.assertIsNone(d.check("T-3", {**c, "spec": "other"}))
    def test_stable_prefix(self):
        from nox.orch.resilience import build_prompt; from nox.common import Hold
        p1, h1 = build_prompt("Ты — роль VERIFY.", "оборот 5"); p2, h2 = build_prompt("Ты — роль VERIFY.", "оборот 6")
        self.assertEqual(h1, h2); self.assertTrue(p1.startswith("Ты — роль VERIFY."))
        with self.assertRaises(Hold): build_prompt("Сейчас 2026-12-09 17:30 ...", "x")
        with self.assertRaises(Hold): build_prompt("id 123e4567-e89b-12d3-a456-426614174000", "x")


if __name__ == "__main__": unittest.main()
