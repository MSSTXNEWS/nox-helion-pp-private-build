"""WAVE-6: retention (удаление только при проверенном источнике), staticcheck, hold_unknown, resource_gate, mandate, ladder — ветки отказа. TL1."""
import json, os, tempfile, unittest
from pathlib import Path
from _env import make_env
from nox.common import Hold, TL

GIB = 2 ** 30


class Retention(unittest.TestCase):
    def setUp(self):
        self.d, self.key = make_env(); self.root = Path(tempfile.mkdtemp())
    def _spec(self, name, tier="COLD", repo="org/x", rev="a" * 40, lic="apache-2.0", ld=None):
        from nox.models.absorb import ModelSpec
        s = ModelSpec(name, repo, rev, lic, 1.0, tier); s.local_dir = ld or name; return s
    def _mk(self, rel, data="w"):
        p = self.root / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(data); return p
    def _reg(self, *specs):
        from nox.models.absorb import Registry
        r = Registry(); [r.add(s) for s in specs]; return r
    def test_plan_verified_cold_deleted_hot_kept_unverified_held(self):
        from nox.models import retention
        self._mk("cold_ok/w.bin"); self._mk("cold_nosrc/w.bin"); self._mk("hot/w.bin"); self._mk("cold_license/w.bin")
        reg = self._reg(self._spec("cold_ok"), self._spec("cold_nosrc", rev="main"), self._spec("hot", tier="HOT"), self._spec("cold_license", lic="proprietary"))
        p = retention.plan(reg, self.root)
        self.assertEqual([x["model"] for x in p["delete"]], ["cold_ok"]); self.assertEqual(p["keep"], ["hot"])
        self.assertEqual({h["model"] for h in p["hold"]}, {"cold_nosrc", "cold_license"}); self.assertTrue(all(h["reason"].startswith("HOLD_NO_SOURCE") for h in p["hold"]))
        self.assertTrue((self.root / "cold_nosrc/w.bin").exists())                                  # plan ничего не трогает
    def test_overlap_symlink_and_root_held(self):
        from nox.models import retention
        self._mk("shared/a.bin"); self._mk("shared/sub/b.bin")
        reg = self._reg(self._spec("hot", tier="HOT", ld="shared"), self._spec("cold", ld="shared/sub"))
        self.assertEqual(retention.plan(reg, self.root)["hold"], [{"model": "cold", "reason": "HOLD_OVERLAPS_KEPT_DIR"}])
        self._mk("sym/real.bin"); os.symlink(self.root / "sym/real.bin", self.root / "sym/link.bin")
        h = retention.plan(self._reg(self._spec("sym")), self.root)["hold"]; self.assertTrue(h and h[0]["reason"].startswith("HOLD_UNSAFE_ENTRY"))
        self.assertEqual(retention.plan(self._reg(self._spec("esc", ld="..")), self.root)["delete"], [])       # выход за корень не планируется
    def test_apply_gates(self):
        from nox.models import retention
        self._mk("c/w.bin"); reg = self._reg(self._spec("c")); p = retention.plan(reg, self.root)
        with self.assertRaises(Hold): retention.apply(p, reg, self.root)                           # без флага владельца
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x"); (self.d / "STOP").write_text("x")
        with self.assertRaises(Hold): retention.apply(p, reg, self.root)                           # STOP
        self.assertTrue((self.root / "c/w.bin").exists()); (self.d / "STOP").unlink()
    def test_apply_deletes_one_by_one_and_rechecks_source(self):
        from nox.models import retention
        self._mk("c/w.bin"); self._mk("c/w2.bin"); reg = self._reg(self._spec("c")); p = retention.plan(reg, self.root); (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x")
        reg.get("c").revision = "main"                                                              # источник «испортился» между планом и применением
        r = retention.apply(p, reg, self.root); self.assertEqual(r["deleted"], []); self.assertEqual(len(r["skipped"]), 2); self.assertTrue((self.root / "c/w.bin").exists())
        reg.get("c").revision = "b" * 40; got = []
        r2 = retention.apply(p, reg, self.root, deleter=lambda f: (got.append(f), os.unlink(f))); self.assertEqual(len(r2["deleted"]), 2); self.assertEqual(len(got), 2); self.assertFalse((self.root / "c").exists())     # пустой каталог убран rmdir
    def test_apply_never_deletes_if_promoted_to_hot(self):
        from nox.models import retention
        self._mk("c/w.bin"); reg = self._reg(self._spec("c")); p = retention.plan(reg, self.root); (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x"); reg.get("c").tier = "HOT"
        self.assertEqual(retention.apply(p, reg, self.root)["deleted"], []); self.assertTrue((self.root / "c/w.bin").exists())
    def test_protected_no_purge_never_planned(self):
        from nox.models import retention
        self._mk("np/w.bin"); sp = self._spec("np"); sp.no_purge = True; p = retention.plan(self._reg(sp), self.root)
        self.assertEqual((p["delete"], p["hold"]), ([], [{"model": "np", "reason": "HOLD_PROTECTED_NO_PURGE"}])); self.assertTrue((self.root / "np/w.bin").exists())
    def test_limit_truncates(self):
        from nox.models import retention
        for i in range(5): self._mk(f"c/{i}.bin")
        p = retention.plan(self._reg(self._spec("c")), self.root, limit=2); self.assertEqual((len(p["delete"]), p.get("truncated")), (2, True))


class StaticCheck(unittest.TestCase):
    def test_findings(self):
        from nox.orch.staticcheck import check_source, extract_code
        self.assertTrue(check_source("def f(:\n")[0].startswith("SYNTAX"))
        f = check_source("import subprocess, ctypes\nsubprocess.run('x', shell=True)\neval('1')\n"); [self.assertTrue(any(x.startswith(k) for x in f), k) for k in ("FORBIDDEN_CALL:eval", "FORBIDDEN_IMPORT:ctypes")]; self.assertIn("SHELL_TRUE@2", f)
        has = lambda fs, k: any(x.startswith(k) for x in fs)
        self.assertTrue(has(f, "FORBIDDEN_CALL:subprocess.run")); self.assertFalse(has(check_source("import subprocess\nsubprocess.run(['a'])\n", allow_subprocess=True), "FORBIDDEN_CALL:subprocess"))
        self.assertIn("TOUCHES_SAFETY_CORE_IMPORT", check_source("from nox.safety import stop\n")); self.assertNotIn("TOUCHES_SAFETY_CORE_IMPORT", check_source("from nox.safety import stop\n", name="nox/safety/x.py"))
        self.assertIn("TOUCHES_SAFETY_ARTIFACTS", check_source("p = 'mandate.json'\n")); self.assertTrue(any(x.startswith("SECRET:") for x in check_source("t = 'ghp_" + "a" * 36 + "'\n")))
        self.assertEqual(sorted(check_source("def a():\n    pass\ndef b():\n    raise NotImplementedError\n")), ["STUB:a", "STUB_NOTIMPL:b"]); self.assertEqual(check_source("def a():\n    pass\n", allow_stubs=True), [])
        self.assertEqual(check_source("def a():\n    '''doc'''\n"), ["STUB:a"])
        self.assertEqual(extract_code("текст\n```python\nx = 1\n```\nхвост"), "x = 1\n"); self.assertEqual(extract_code("y = 2"), "y = 2\n")


class HoldUnknown(unittest.TestCase):
    def test_verdict_matrix(self):
        from nox.safety.hold_unknown import Evidence, judge, assert_valid_verdict
        base = dict(author="a", verifier="v", source_sha="a" * 64, verifier_receipt="r")
        self.assertEqual(judge(Evidence(**base, tests_passed=True, native_receipt="n"), need_native=True), "PASS")
        self.assertEqual(judge(Evidence(**base, tests_passed=True), need_native=True), "HOLD_NATIVE_EVIDENCE"); self.assertEqual(judge(Evidence(**base, tests_passed=None), need_native=True), "HOLD_NATIVE_EVIDENCE")
        self.assertEqual(judge(Evidence(**base, tests_passed=False)), "FAIL")
        self.assertEqual(judge(Evidence(**{**base, "verifier": "a"}, tests_passed=True)), "HOLD_UNKNOWN"); self.assertEqual(judge(Evidence(**{**base, "source_sha": "bad"}, tests_passed=True)), "HOLD_UNKNOWN")
        self.assertEqual(judge(Evidence(**{**base, "verifier_receipt": ""}, tests_passed=True)), "HOLD_UNKNOWN")
        with self.assertRaises(ValueError): assert_valid_verdict("SORT_OF_PASS")


class ResourceGate(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def _m(self, **kw):
        from nox.orch.resource_gate import Metrics
        a = dict(ram_free=512 * GIB, vram_free=512 * GIB, disk_free=5000 * GIB, temp_c=50, idle_seconds=10 ** 6, chat_busy=False, observed=True); a.update(kw); return Metrics(**a)
    def test_caps_and_ladder(self):
        from nox.orch.resource_gate import max_admissible_step, Ladder, MAX_TEMP_C
        self.assertEqual(max_admissible_step(self._m(observed=False)), 0); self.assertEqual(max_admissible_step(self._m(temp_c=MAX_TEMP_C + 1)), 0); self.assertEqual(max_admissible_step(self._m(chat_busy=True)), 1)
        self.assertEqual(max_admissible_step(self._m(ram_free=0)), 0); top = max_admissible_step(self._m()); self.assertGreaterEqual(top, 1)
        l = Ladder(1); steps = [l.update(self._m()) for _ in range(6)]; self.assertEqual(steps, sorted(steps)); self.assertTrue(all(b - a <= 5 for a, b in zip(steps, steps[1:])))
        l.update(self._m(observed=False)); self.assertEqual(l.step, 0)                              # деградация немедленно
        (self.d / "STOP").write_text("x"); self.assertEqual(max_admissible_step(self._m()), 0)
    def test_probe_linux_unobserved(self):
        from nox.orch.resource_gate import probe_linux
        m = probe_linux(); self.assertFalse(m.observed); self.assertEqual(m.vram_free, 0)           # без GPU-зонда ничего не «наблюдается»


class MandateEdges(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_charge_validation_and_budget(self):
        from nox.safety import mandate
        for bad in ({"tokens": -1}, {"bogus": 1}, {"tokens": "5"}):
            with self.assertRaises(Hold): mandate.charge(**bad)
        d, k = make_env(budget={"seconds": 10, "tokens": 5, "units": 5}); mandate.charge(tokens=5)
        with self.assertRaises(Hold): mandate.charge(tokens=1)
        self.assertEqual(mandate.remaining()["tokens"], -1)
    def test_unsigned_short_key_expired_stop(self):
        from nox.safety import mandate
        d, k = make_env(ttl=-10)
        with self.assertRaises(Hold): mandate.load()
        d, k = make_env(stop=True)
        with self.assertRaises(Hold): mandate.load()
        d, k = make_env(); (d / "k.bin").write_bytes(b"short")
        with self.assertRaises(Hold): mandate.load()                                                # ключ <32 байт не принимается
        d, k = make_env(); m = json.loads((d / "mandate.json").read_text()); m["budget"]["tokens"] = 10 ** 12; (d / "mandate.json").write_text(json.dumps(m))
        with self.assertRaises(Hold): mandate.load()                                                # правка бюджета без ключа


if __name__ == "__main__": unittest.main()
