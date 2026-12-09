import json, os, unittest, tempfile, time
from pathlib import Path
from _env import make_env, make_services

class Routing(unittest.TestCase):
    def test_direction_and_independence(self):
        from nox.orch import routing
        self.assertEqual(routing.direction_of({"name": "Студия видео: монтаж"}), "studios")
        self.assertEqual(routing.direction_of({"name": "Виджет чата UI"}), "web")
        self.assertEqual(routing.direction_of({"type": "SVC", "name": "x"}), "server")
        self.assertEqual(routing.direction_of({"name": "Функция сравнения дат"}), "general")
        self.assertEqual(routing.author_for({"direction": "web"})[:2], ("ACT-ROLE-14", "builder-d"))
        from nox.common import Hold
        with self.assertRaises(Hold): routing.direction_of({"direction": "mars"})
    def test_vibecode_uses_direction_author(self):
        d, _ = make_env(); svc, fb = make_services()
        from nox.orch.vibecode import vibecode
        root = Path(__file__).resolve().parent.parent
        for direction, model in (("server", "builder-c"), ("web", "builder-d"), ("studios", "builder-e"), ("general", "forge")):
            fb.calls.clear()
            r = vibecode({"task_id": "V" + direction, "spec": "функция add", "acceptance": ["add(1,2)==3"], "target_path": "sandbox/add.py", "direction": direction}, svc, root)
            self.assertEqual(r["direction"], direction); self.assertIn(model, fb.calls); self.assertFalse(r["applied"])
    def test_card_has_direction(self):
        from nox.passport import index
        c = index.card_for(next(i for i, r in index.load().items() if r["disposition"] == "BUILD"))
        self.assertIn(c["direction"], ("server", "web", "studios", "general"))

class Effects(unittest.TestCase):
    def test_idempotent_and_reconcile(self):
        make_env(); from nox.orch import effects; from nox.common import Hold, HoldUnknown
        r = effects.intend("T", "r1", "write", "f.py", expect_sha="a" * 64)
        self.assertEqual(effects.intend("T", "r1", "write", "f.py")["key"], r["key"])
        self.assertEqual(effects.reconcile(r["key"], lambda t: None), "REPEAT_SAFE")
        with self.assertRaises(Hold): effects.commit(r["key"], "b" * 64)               # readback не совпал
        self.assertEqual(effects.reconcile(r["key"], lambda t: "a" * 64), "COMMITTED")
        self.assertEqual(effects.intend("T", "r1", "write", "f.py")["status"], "COMMITTED")
        r2 = effects.intend("T", "r2", "write", "g.py")
        def boom(t): raise OSError("net")
        with self.assertRaises(HoldUnknown): effects.reconcile(r2["key"], boom)
        self.assertEqual(effects.state(r2["key"]), "UNKNOWN")

class Backup(unittest.TestCase):
    def test_generation_verify_restore_and_no_secrets(self):
        d, key = make_env(); from nox.heal import backup; from nox.orch.taskadmin import TaskAdmin; from nox.safety import journal
        a = TaskAdmin(); a.add("X", "r", 1, 1); journal.append("T", "t", "m")
        (d / "nox_config.json").write_text('{"k":"secret"}')
        dest = Path(tempfile.mkdtemp())
        g1 = backup.backup_state(dest, keep=2); g2 = backup.backup_state(dest, keep=2); g3 = backup.backup_state(dest, keep=2)
        self.assertEqual([g1["generation"], g3["generation"]], [1, 3]); self.assertFalse((dest / "gen_1").exists())     # keep=2
        files = {p.name for p in Path(g3["path"]).rglob("*") if p.is_file()}
        self.assertNotIn("nox_config.json", files); self.assertNotIn("k.bin", files)
        self.assertTrue(backup.verify_generation(g3["path"])["ok"]); self.assertTrue(backup.restore_check(g3["path"])["restore_ok"])
        (Path(g3["path"]) / "journal.jsonl").write_text("tamper")
        self.assertFalse(backup.verify_generation(g3["path"])["ok"]); self.assertFalse(backup.restore_check(g3["path"])["restore_ok"])

class Guards(unittest.TestCase):
    def test_storage(self):
        from nox.heal import storage_guard as sg
        class V: f_bavail = 1; f_frsize = 1 << 30; f_files = 1000; f_favail = 500
        self.assertEqual(sg.check(["/x"], statvfs=lambda p: V)["worst"], "CRITICAL")
        V.f_bavail = 100; self.assertEqual(sg.check(["/x"], statvfs=lambda p: V)["worst"], "OK")
        V.f_favail = 10; self.assertEqual(sg.check(["/x"], statvfs=lambda p: V)["worst"], "CRITICAL")
        def bad(p): raise OSError()
        self.assertFalse(sg.ok_to_write(["/x"], statvfs=bad))                              # UNKNOWN -> не пишем
    def test_cleanup_only_own_tmp(self):
        make_env(); from nox.heal import storage_guard as sg
        r = Path(tempfile.mkdtemp()); (r / "nox_t_old").mkdir(); (r / "keep.txt").write_text("x"); old = time.time() - 99999
        os.utime(r / "nox_t_old", (old, old))
        rep = sg.bounded_cleanup([r], ttl_s=60); self.assertEqual(len(rep["candidates"]), 1); self.assertTrue((r / "nox_t_old").exists())   # dry-run
    def test_clock(self):
        from nox.heal.clock_guard import ClockGuard, ntp_offset; from nox.common import HoldUnknown
        w = [1000.0]; m = [50.0]
        g = ClockGuard(5, lambda: w[0], lambda: m[0]); w[0] += 10; m[0] += 10; g.sample()
        w[0] += 400; m[0] += 10
        with self.assertRaises(HoldUnknown): g.sample()
        w[0] -= 100
        with self.assertRaises(HoldUnknown): g.sample()
        with self.assertRaises(HoldUnknown): ntp_offset(lambda: None)
    def test_context(self):
        from nox.orch import context_budget as cb; from nox.common import Hold, HoldUnknown
        self.assertEqual(cb.fit(1000, 4096, 1024), 3096)
        with self.assertRaises(Hold): cb.fit(3500, 4096, 1024)
        with self.assertRaises(HoldUnknown): cb.fit(10, None)
    def test_meters(self):
        from nox.orch.meters import BackfillMeter, FgLatency
        b = BackfillMeter(2); self.assertIsNone(b.utilization(10)); b.record(0, "T", 9); b.record(1, "", 9, real=False)
        self.assertAlmostEqual(b.utilization(10), 0.45)
        f = FgLatency(1.0); self.assertIsNone(f.breach())
        for _ in range(30): f.record(2.0)
        self.assertTrue(f.breach())

class CtxGuard(unittest.TestCase):
    def test_backend_guard(self):
        from nox.orch.wiring import ContextGuardBackend; from nox.common import Hold
        class In:
            def generate(self, m, p, **k): return "ok"
        g = ContextGuardBackend(In(), {"m": 100}, 50)
        self.assertEqual(g.generate("m", "x" * 30), "ok"); self.assertEqual(g.generate("other", "x" * 9999), "ok")
        with self.assertRaises(Hold): g.generate("m", "x" * 300)

class Misc(unittest.TestCase):
    def test_constraints(self):
        from nox.memory import constraints as c; from nox.common import Hold
        t = "ЖЁСТКО: секреты не в код\nпросто текст " * 1 + "\nещё\nMUST: STOP fail-closed"
        out = c.compact(t, 80); self.assertEqual(c.verify_preserved(t, out), [])
        with self.assertRaises(Hold): c.compact(t, 10)
        self.assertEqual(len(c.verify_preserved(t, "ничего")), 2)
    def test_eval_guard(self):
        from nox.models import eval_guard as e; from nox.common import Hold
        tr, ho = e.split([f"i{n}" for n in range(200)], 0.2, "salt"); self.assertEqual(e.split([f"i{n}" for n in range(200)], 0.2, "salt"), (tr, ho))
        e.assert_no_leak(tr, ho)
        with self.assertRaises(Hold): e.assert_no_leak(tr, ho[:1] + tr[:1])
        with self.assertRaises(Hold): e.split(["a"], 0.2, "")
        with self.assertRaises(Hold): e.mutation_check(lambda p, a: True, [("q", "ok", "bad")])
        self.assertEqual(e.mutation_check(lambda p, a: a == "ok", [("q", "ok", "bad")])["cases"], 1)
    def test_reward(self):
        from nox.orch.reward_guard import score
        r = score([{"key": "a", "status": "COMMITTED", "native": True, "readback_sha": "x"}, {"key": "a", "status": "COMMITTED", "native": True, "readback_sha": "x"},
                   {"key": "b", "status": "PROPOSED"}, {"key": "c", "rolled_back": True}])
        self.assertEqual(r["gain"], 1.0); self.assertEqual(r["reward"], -1.0)
    def test_source_label(self):
        from nox.models.source_label import label, require_verified; from nox.common import HoldUnknown
        s = {"version": "1", "date": "2026-12-09", "license": "mit", "sha256": "a" * 64}
        self.assertEqual(label(s), "CLAIMED"); self.assertEqual(label(dict(s, observed_by_this_run=True)), "OBSERVED"); self.assertEqual(label({}), "UNVERIFIED")
        with self.assertRaises(HoldUnknown): require_verified({"name": "x"})
    def test_persona_pause(self):
        make_env(); from nox.roles import persona_pause as pp; from nox.common import Hold
        self.assertEqual(pp.pause("P02", "owner"), ["P02"]); self.assertTrue(pp.is_paused("P02"))
        for bad in ("ACT-ROLE-04", "P09"):
            with self.assertRaises(Hold): pp.pause(bad, "owner")
        with self.assertRaises(Hold): pp.pause("P01", "nox")

class Sync(unittest.TestCase):
    def test_index_carriers_and_canon_records(self):
        from nox.passport import index; import re
        recs = index.load(); root = Path(__file__).resolve().parent.parent
        self.assertTrue(any(r["type"] == "CAN" for r in recs.values())); self.assertTrue(any(r["disposition"] == "XREF" for r in recs.values()))
        for r in recs.values():
            if r["disposition"] == "BUILD": self.assertTrue(r["target_path"], r["id"])
            if r["disposition"] == "COVERED" and r["implemented_by"]:
                for part in re.split(r"\s*\+\s*", r["implemented_by"]):
                    f = part.split("::")[0].strip()
                    if f.startswith("nox/") and "*" not in f: self.assertTrue((root / f).exists(), r["id"] + " " + f)
            if r["disposition"] == "XREF":                       # цель XREF: запись индекса либо канон-ID, упомянутый в crosswalk/реализации записи индекса
                blob = " ".join(x["crosswalk"] + " " + x["link"] + " " + x["need"] for x in recs.values() if x["id"] != r["id"])
                self.assertTrue(r["crosswalk"] in recs or r["crosswalk"] in blob, r["id"])
    def test_readiness_checks_present(self):
        src = (Path(__file__).resolve().parent.parent / "nox/orch/readiness.py").read_text(encoding="utf-8")
        for n in ("storage_reserve", "state_backup_restore", "canon_crosswalk"): self.assertIn(n, src)
if __name__ == "__main__": unittest.main()
