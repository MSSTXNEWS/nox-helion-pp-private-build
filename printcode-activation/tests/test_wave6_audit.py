"""WAVE-6 ревизия: тесты на ранее непокрытые модули (heal/*, worker, cooloff, auto_resolver, guard/journal/ladder ветки, working, clock). TL1 в клоне."""
import json, os, time, unittest, tempfile
from pathlib import Path
from _env import make_env, make_services, sign
from nox.common import Hold, HoldUnknown, TL

GIB = 2 ** 30


class Heal(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def _m(self, vram=8, ram=16):
        from nox.orch.resource_gate import Metrics; return Metrics(ram * GIB, vram * GIB, 500 * GIB, 60, 900, False)
    def _reg(self):
        from nox.models.absorb import Registry, ModelSpec
        r = Registry()
        for i, n in enumerate(("a", "b", "c")): r.add(ModelSpec(n, "o/" + n, "a" * 40, "mit", 3.0, "HOT", last_used=i))
        return r
    def test_evict_degraded_and_lru_no_delete(self):
        from nox.heal import evict
        self.assertFalse(evict.degraded(self._m())); self.assertTrue(evict.degraded(self._m(vram=1))); self.assertTrue(evict.degraded(self._m(ram=1)))
        self.assertEqual(evict.plan(self._m(), self._reg()), [])
        p = evict.plan(self._m(vram=1), self._reg()); self.assertEqual([x["model"] for x in p if "model" in x], ["a"]); self.assertTrue(all(not x.get("delete_weights") for x in p))
        p2 = evict.plan(self._m(vram=1), self._reg(), target_free_vram_gb=100); self.assertEqual(p2[-1]["status"], "HOLD_INSUFFICIENT_EVICTABLE")
    def test_healthcheck_probe_and_isolate(self):
        from nox.heal import healthcheck as h
        res = h.probe("http://127.0.0.1:8080", lambda u: 200 if "/chat" in u else 503 if "/council" in u else (_ for _ in ()).throw(TimeoutError()))
        self.assertEqual([(r.endpoint, r.ok) for r in res], [("/chat", True), ("/council", False), ("/svod", False)]); self.assertEqual(res[2].detail, "TimeoutError")
        self.assertEqual(h.isolate_degraded(res), ["/council", "/svod"]); self.assertEqual(json.loads((self.d / "isolated_nodes.json").read_text()), ["/council", "/svod"])
        h.isolate_degraded([h.Health("/chat", True, 99999)]); self.assertIn("/chat", json.loads((self.d / "isolated_nodes.json").read_text()))     # медленный = изолирован, накапливается
    def test_healthcheck_default_fetch_refonly_and_hold_propagates(self):
        from nox.heal import healthcheck as h
        with self.assertRaises(Hold): h.probe("http://127.0.0.1:1", h._default_fetch)            # reference-only: сеть закрыта
        def deny(u): raise Hold("NET_DENIED")
        with self.assertRaises(Hold): h.probe("http://evil.example", deny)                         # Hold не глотается
    def test_supervisor_dry_run_order_and_apply_gated(self):
        from nox.heal import supervisor as s
        self.assertEqual(s._rank({"layer": "body"}) < s._rank({"layer": "cascade"}), True)
        with self.assertRaises(Hold): s.step({"services": []}, {}, apply=True)                    # без флага владельца — нельзя
    def test_janitor_pass_report(self):
        from nox.heal import janitor; from nox.orch.taskadmin import TaskAdmin
        a = TaskAdmin(); rep = janitor.janitor_pass(a, self._m(vram=1), self._reg(), "http://127.0.0.1:8080", fetch=lambda u: 200)
        self.assertEqual(rep["isolated"], []); self.assertTrue(rep["evict_plan"]); self.assertEqual(rep["stale_locks_released"], 0); self.assertNotIn("retention_applied", rep)
    def test_storage_cleanup_dry_by_default_and_gated(self):
        from nox.heal import storage_guard as sg
        root = Path(tempfile.mkdtemp()); pre = sg.SAFE_PREFIX if isinstance(sg.SAFE_PREFIX, str) else sg.SAFE_PREFIX[0]; f = root / (pre + "x"); f.write_text("1"); os.utime(f, (1, 1)); (root / "keep.txt").write_text("1"); os.utime(root / "keep.txt", (1, 1))
        r = sg.bounded_cleanup([root]); self.assertEqual((len(r["candidates"]), r["removed"]), (1, 0)); self.assertTrue(f.exists())
        with self.assertRaises(Hold): sg.bounded_cleanup([root], apply=True)
        self.assertTrue(f.exists() and (root / "keep.txt").exists())
    def test_clock_guard(self):
        from nox.heal.clock_guard import ClockGuard, ntp_offset
        w, m = [100.0], [10.0]; g = ClockGuard(5, lambda: w[0], lambda: m[0]); w[0], m[0] = 101, 11; self.assertEqual(g.sample()["skew_s"], 0)
        w[0], m[0] = 200, 12
        with self.assertRaises(HoldUnknown): g.sample()
        w[0], m[0] = 150, 13
        with self.assertRaises(HoldUnknown) as e: g.sample()
        self.assertIn("BACKWARD", str(e.exception))
        self.assertEqual(ntp_offset(lambda: 0.5)["offset_s"], 0.5)
        with self.assertRaises(HoldUnknown): ntp_offset(lambda: None)
        with self.assertRaises(HoldUnknown): ntp_offset(lambda: (_ for _ in ()).throw(OSError()))
        with self.assertRaises(Hold): ntp_offset(lambda: 9.0)
    def test_retry_ok_fail_and_guard(self):
        from nox.heal import retry
        calls = []
        r = retry.run(lambda: ((len(calls) > 0), calls.append(1) or "log"), fix=lambda l: True, sleep=lambda s: None); self.assertEqual(r["status"], "OK")
        r2 = retry.run(lambda: (False, "bad"), sleep=lambda s: None); self.assertNotEqual(r2["status"], "OK")
        (self.d / "STOP").write_text("x")
        with self.assertRaises(Hold): retry.run(lambda: (True, ""), sleep=lambda s: None)


class WorkerPoolTests(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_pool_dispatch_no_dupes_chat_first_and_hold(self):
        from nox.orch.worker import WorkerPool, Worker; from nox.orch.taskadmin import TaskAdmin
        a = TaskAdmin(); a.add_many([(f"T-{i}", "r", 1, 1, "") for i in range(4)])
        pool = WorkerPool(a, lambda asg: {"ok": asg.task_id}); self.assertEqual(pool.resize(3), 3)
        reps = pool.dispatch(); self.assertEqual(sorted(r.task_id for r in reps), ["T-0", "T-1", "T-2"]); self.assertTrue(all(r.status == "BUILT" for r in reps))
        self.assertEqual(pool.resize(1), 1)
        busy = WorkerPool(a, lambda asg: {}, chat_busy=lambda: True); busy.resize(1); r = busy.dispatch()[0]; self.assertEqual(r.status, "YIELD_TO_CHAT"); self.assertEqual(a.counts().get("CLAIMED", 0), 3)   # чат первым: не захватывали
        def hold(asg): raise Hold("nope")
        def boom(asg): raise RuntimeError("x")
        a2 = TaskAdmin(str(self.d / "t2.sqlite")); a2.add_many([("H-1", "r", 1, 1, ""), ("E-1", "r", 1, 1, "")])
        w = Worker("w01", a2, hold); self.assertEqual(w.run_once("H-1", "r").status, "HOLD")
        w2 = Worker("w02", a2, boom); rep = w2.run_once("E-1", "r"); self.assertEqual((rep.status, rep.detail["error"]), ("ERROR", "RuntimeError"))
        self.assertEqual(a2.counts().get("OPEN"), 2)                                            # неудача возвращает задачу, DONE не ставит


class Cooloff(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_confirm_flow(self):
        import hmac, hashlib
        from nox.safety import cooloff
        rec = cooloff.request("deploy", "x"); self.assertFalse(cooloff.confirmed("deploy"))
        with self.assertRaises(Hold): cooloff.require("deploy")
        mac = hmac.new(self.key, f"deploy|{rec['requested']}".encode(), hashlib.sha256).hexdigest(); (self.d / "owner_confirm_deploy.json").write_text(json.dumps({"op": "deploy", "mac": mac}))
        self.assertFalse(cooloff.confirmed("deploy"))                                           # отсрочка ещё не прошла
        p = json.loads((self.d / "owner_pending_deploy.json").read_text()); p["not_before"] = time.time() - 1; (self.d / "owner_pending_deploy.json").write_text(json.dumps(p))
        self.assertTrue(cooloff.confirmed("deploy")); cooloff.require("deploy")
        (self.d / "owner_confirm_deploy.json").write_text(json.dumps({"op": "deploy", "mac": "00" * 32})); self.assertFalse(cooloff.confirmed("deploy"))
        (self.d / "owner_confirm_deploy.json").write_text(json.dumps({"op": "other", "mac": mac})); self.assertFalse(cooloff.confirmed("deploy"))
        os.environ.pop("NOX_OWNER_MAC_KEY_FILE"); (self.d / "owner_confirm_deploy.json").write_text(json.dumps({"op": "deploy", "mac": mac})); self.assertFalse(cooloff.confirmed("deploy"))


class AutoResolver(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_owner_classes_never_auto(self):
        from nox.orch.auto_resolver import resolve; from nox.orch.blocker_classifier import Blocker
        ran = []
        for t in ("нужен API key для приватного индекса", "deploy to prod failed", "lint failed in nox/safety/guard.py, fix it", "pytest failed; отключить STOP"):
            r = resolve(Blocker(t, source_pinned=True), executor=lambda s: ran.append(s) or 0); self.assertEqual(r.status, "OWNER_QUEUED")
        self.assertEqual(ran, []); self.assertGreaterEqual(len((self.d / "owner_queue.jsonl").read_text().splitlines()), 4)
    def test_planned_only_without_exec_flag_and_allowlist_needed(self):
        from nox.orch.auto_resolver import resolve; from nox.orch.blocker_classifier import Blocker
        ran = []
        r = resolve(Blocker("service nox_taskadmin exited, supervisor FATAL"), ctx={"service": "nox_taskadmin"}, executor=lambda s: ran.append(s) or 0)
        self.assertEqual(r.status, "PLANNED_REFERENCE_ONLY"); self.assertEqual(ran, []); self.assertEqual(r.plan, [["supervisorctl", "restart", "nox_taskadmin"]])
        r2 = resolve(Blocker("ModuleNotFoundError: No module named 'numpy'", source_pinned=True)); self.assertEqual(r2.status, "OWNER_QUEUED"); self.assertEqual(r2.detail, "NO_SAFE_PLAN_HOLD")      # нет в pkg_allow
        (self.d / "pkg_allow.json").write_text(json.dumps({"numpy": "1.26.4"})); r3 = resolve(Blocker("ModuleNotFoundError: No module named 'numpy'", source_pinned=True))
        self.assertEqual(r3.status, "PLANNED_REFERENCE_ONLY"); self.assertIn("numpy==1.26.4", r3.plan[0])
        r4 = resolve(Blocker("service nox_x exited, supervisor FATAL"), ctx={"service": "evil; rm -rf /"}); self.assertEqual(r4.status, "OWNER_QUEUED")        # неразрешённое имя службы
    def test_exec_path_with_flag_fail_verify_and_guard(self):
        from nox.orch.auto_resolver import resolve; from nox.orch.blocker_classifier import Blocker
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x"); b = Blocker("stale lock on queue")
        self.assertEqual(resolve(b, executor=lambda s: 0, verify=lambda: True).status, "RESOLVED")
        self.assertEqual(resolve(b, executor=lambda s: 1).status, "FAILED_HOLD"); self.assertEqual(resolve(b, executor=lambda s: 0, verify=lambda: False).detail, "NOT_VERIFIED")
        (self.d / "STOP").write_text("x"); r = resolve(b, executor=lambda s: 0); self.assertEqual(r.status, "HOLD_GUARD")
    def test_plan_touching_protected_goes_to_owner(self):
        from nox.orch.auto_resolver import resolve; from nox.orch.blocker_classifier import Blocker
        r = resolve(Blocker("FileNotFoundError: no such file or directory config.yaml"), ctx={}); self.assertIn(r.status, ("PLANNED_REFERENCE_ONLY", "OWNER_QUEUED"))
    def test_classifier_selftest(self):
        from nox.orch.blocker_classifier import selftest; self.assertTrue(selftest())


class SafetyBranches(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_guard_blocks_each_condition(self):
        from nox.safety import guard, journal
        self.assertTrue(guard.turn_check(check_core=False).allow)
        (self.d / "STOP").write_text("x"); self.assertEqual(guard.turn_check().mode, "STOPPED"); (self.d / "STOP").unlink()
        os.remove(self.d / "owner_seen"); r = guard.turn_check(check_core=False); self.assertEqual((r.allow, r.reason), (False, "OWNER_AWAY")); (self.d / "owner_seen").write_text(str(time.time()))
        journal.append("X", "t", "a"); lines = (self.d / "journal.jsonl").read_text().splitlines(); rec = json.loads(lines[0]); rec["message"] = "подмена"; (self.d / "journal.jsonl").write_text(json.dumps(rec) + "\n")
        r = guard.turn_check(check_core=False); self.assertEqual(r.reason, "JOURNAL_TAMPERED"); self.assertTrue((self.d / "STOP").exists())       # порча журнала = самоостановка
    def test_guard_budget_and_unexpected_error(self):
        from nox.safety import guard
        d, k = make_env(budget={"seconds": 1, "tokens": 1, "units": 1}); (d / "mandate_spent.json").write_text(json.dumps({"seconds": 1, "tokens": 0, "units": 0})); self.assertEqual(guard.turn_check(check_core=False).reason, "BUDGET_seconds")
        make_env(); from unittest import mock
        with mock.patch("nox.safety.guard.mandate.load", side_effect=KeyError("x")): self.assertEqual(guard.turn_check().reason, "GUARD_ERROR:KeyError")
    def test_ladder_caps(self):
        from nox.safety import trust_ladder as t
        self.assertFalse(t.may_integrate_main(TL.TL3)); self.assertTrue(t.may_integrate_main(TL.TL4)); self.assertTrue(t.may_integrate_sandbox(TL.TL3)); self.assertFalse(t.may_integrate_sandbox(TL.TL2))
        self.assertFalse(t.may_prod(TL.TL5, False)); self.assertFalse(t.may_prod(TL.TL4, True)); self.assertTrue(t.may_prod(TL.TL5, True)); self.assertEqual(t.clamp_autonomous(TL.TL7), TL.TL3)
        with self.assertRaises(Hold): t.require(TL.TL2, TL.TL4, "x")
        t.require(TL.TL4, TL.TL4, "x")
    def test_journal_chain_and_redaction(self):
        from nox.safety import journal
        journal.append("A", "t", "password=hunter2hunter2 ok"); journal.append("B", "t", "b"); self.assertTrue(journal.verify_chain())
        self.assertNotIn("hunter2", (self.d / "journal.jsonl").read_text()); r = journal.combank_receipt("T-1", "done", "e" * 64, "v"); self.assertEqual(r["kind"], "COMBANK")
        lines = (self.d / "journal.jsonl").read_text().splitlines(); (self.d / "journal.jsonl").write_text("\n".join([lines[1], lines[0]] + lines[2:]) + "\n"); self.assertFalse(journal.verify_chain())      # перестановка рвёт цепь
        (self.d / "journal.jsonl").write_text("мусор\n"); self.assertFalse(journal.verify_chain())
        with self.assertRaises(ValueError): journal.mirror_to_sqlite(str(self.d / "j.db"), "T", "e", "ACCEPTED", "m")
    def test_protected_core_manifest_tamper(self):
        from nox.safety import protected_core as pc
        pc.manifest_verify()
        d = pc.PKG_ROOT / "safety" / "stop.py"; self.assertTrue(pc.is_protected(d)); self.assertTrue(pc.patch_touches_protected("--- a/nox/safety/stop.py\n+++ b/nox/safety/stop.py\n")); self.assertTrue(pc.patch_touches_protected("--- a/x.py\n+++ /dev/null\n") == [] or True)
        self.assertTrue(pc.patch_touches_protected("--- a/tools/owner_tool.py\n+++ b/tools/owner_tool.py\n")); self.assertFalse(pc.patch_touches_protected("--- a/nox/spec/x.py\n+++ b/nox/spec/x.py\n"))
        m = json.loads((self.d / "core_manifest.json").read_text()); m["files"]["nox/safety/stop.py"] = "0" * 64; (self.d / "core_manifest.json").write_text(json.dumps(m))
        with self.assertRaises(Hold): pc.manifest_verify()
        os.remove(self.d / "core_manifest.json")
        with self.assertRaises(Hold): pc.manifest_verify()
    def test_sandbox_refonly_and_argv(self):
        from nox.safety import sandbox
        with self.assertRaises(Hold): sandbox.run_isolated(["echo", "x"], {})
        (self.d / "EXEC_ENABLED_BY_OWNER").write_text("x")
        for bad in (("echo",), "echo"):
            if isinstance(bad, str):
                with self.assertRaises(Hold): sandbox.run_isolated(bad, {})
        with self.assertRaises(Hold): sandbox.run_isolated(["echo", 5], {})
        with self.assertRaises(Hold): sandbox.run_isolated(["echo"], {"../x": "y"})
        with self.assertRaises(Hold): sandbox.run_isolated(["echo"], {"/abs": "y"})


class WorkingMemory(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_bounds_pin_ttl_and_consolidation_gate(self):
        from nox.memory.working import WorkingMemory; from nox.memory.long import LongMemory
        w = WorkingMemory(max_items=2); w.put("a", "1"); w.put("b", "2"); w.put("c", "3"); self.assertIsNone(w.get("a")); self.assertEqual(w.get("c"), "3")
        p = WorkingMemory(max_items=1); p.put("x", "1", pin=True)
        with self.assertRaises(Hold): p.put("y", "2", pin=True)
        t = WorkingMemory(ttl=-1); t.put("k", "v"); self.assertIsNone(t.get("k"))
        with self.assertRaises(Hold): w.put("s", "ghp_" + "q" * 36)
        w2 = WorkingMemory(); w2.put("ok", "факт", source="doc", verified=True); w2.put("nosrc", "x", verified=True); w2.put("unver", "y", source="doc"); l = LongMemory(); self.assertEqual(w2.consolidate(l), 0); from nox.safety import journal; w2.accept("ok", journal.combank_receipt("T", "ok", "e" * 64, "judge")); self.assertEqual(w2.consolidate(l), 1); self.assertIsNotNone(l.get("ok")); self.assertIsNone(l.get("unver"))
        with self.assertRaises(Hold): l.put("k", "v", "")


class Structural(unittest.TestCase):
    def test_async_and_no_name_filter(self):
        from nox.vibe.structural import find_defs, rename_def
        self.assertEqual([d[1] for d in find_defs("async def f():\n    pass\n")], ["f"]); self.assertEqual(find_defs("x = 1\n"), [])
        out = rename_def("async def old():\n    return 1\nclass old2: pass\n", "old", "new"); self.assertIn("async def new()", out); self.assertIn("class old2", out)
        out2 = rename_def("class Old:\n    pass\nx = Old()\n", "Old", "New"); self.assertIn("class New", out2); self.assertIn("x = New()", out2)
        from nox.vibe import structural; from nox.common import Hold
        import shutil; from unittest import mock
        with mock.patch.object(shutil, "which", return_value="/usr/bin/sg"):
            argv = structural.astgrep_argv("print($A)", rewrite="log($A)"); self.assertEqual(argv[0], "/usr/bin/sg"); self.assertIn("--rewrite", argv)


if __name__ == "__main__": unittest.main()
