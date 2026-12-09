import json, os, tempfile, unittest
from pathlib import Path
from _env import make_env, make_services, sign

def _metrics():
    from nox.orch.resource_gate import Metrics, GIB
    return Metrics(64 * GIB, 32 * GIB, 500 * GIB, 60, 900, False)

class Cycle(unittest.TestCase):
    def _loop(self, **kw):
        d, key = make_env(); (d / "STEP_CAP").write_text("3")
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.loop import NoxLoop; from nox.passport import queue as pq
        svc, fb = make_services(); admin = TaskAdmin(); svc.admin = admin
        rep = pq.ingest(admin, types=["SVC"], limit=2)
        return NoxLoop(svc, admin, _metrics, card_fn=pq.make_card_fn(), repo_root=Path(tempfile.mkdtemp()), **kw), admin, fb, d, key, rep
    def test_passport_to_proposal(self):
        loop, admin, fb, d, key, rep = self._loop()
        self.assertEqual(rep["queued_new"], 2)
        r = loop.run_turn()
        self.assertEqual(r.status, "HOLD"); self.assertNotEqual(r.verdict, "PASS")
        props = list((d / "proposals").glob("vibe_*.json")); self.assertTrue(props)
        p = json.loads(props[0].read_text()); self.assertFalse(p["applied"]); self.assertEqual(p["direction"], "server"); self.assertIn("builder-c", fb.calls)
        self.assertEqual(p["apply_requires"], "OWNER_APPROVAL+TL4+patch_gate")
    def test_stop_fail_closed_between_turns(self):
        loop, admin, fb, d, key, rep = self._loop()
        from nox.safety import stop
        stop.engage("t"); n = len(fb.calls)
        self.assertEqual(loop.run_turn().status, "STOPPED"); self.assertEqual(len(fb.calls), n)      # ни одного вызова модели после STOP
    def test_mandate_budget_exhaustion_halts(self):
        make_env(budget={"seconds": 1e6, "tokens": 10, "units": 1e5})
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.loop import NoxLoop; from nox.passport import queue as pq
        svc, fb = make_services(); admin = TaskAdmin(); svc.admin = admin; pq.ingest(admin, types=["SVC"], limit=1)
        (Path(os.environ["NOX_STATE_DIR"]) / "STEP_CAP").write_text("3")
        loop = NoxLoop(svc, admin, _metrics, card_fn=pq.make_card_fn(), repo_root=Path(tempfile.mkdtemp()))
        r = loop.run_turn(); self.assertTrue(r.status in ("HOLD", "ERROR") or r.detail.get("mandate"))
        r2 = loop.run_turn(); self.assertIn(r2.status, ("HOLD", "STOPPED", "ERROR"))

class OpGuardsT(unittest.TestCase):
    def _v(self, free):
        class V: f_bavail = free; f_frsize = 1 << 30; f_files = 1000; f_favail = 900
        return lambda p: V
    def test_disabled_without_signed_flags(self):
        d, key = make_env(); from nox.orch.opguards import OpGuards, load_flags
        (d / "owner_opguards.json").write_text(json.dumps({"storage": {"on": True, "paths": ["/x"]}, "mac": "bad"}))     # неподписанный флаг игнорируется
        self.assertEqual(load_flags(), {}); self.assertIsNone(OpGuards(statvfs=self._v(0)).pre_turn())
    def test_signed_flags_enable_hold_and_yield(self):
        d, key = make_env(); from nox.orch.opguards import OpGuards, load_flags
        (d / "owner_opguards.json").write_text(json.dumps(sign({"storage": {"on": True, "paths": ["/x"], "min_free_gib": 5}, "fg_slo": {"on": True, "slo_s": 1.0}}, key)))
        g = OpGuards(statvfs=self._v(0)); self.assertEqual(g.pre_turn(), ("HOLD", "OPGUARD_STORAGE"))
        g = OpGuards(statvfs=self._v(100)); self.assertIsNone(g.pre_turn())
        for _ in range(30): g.record_fg(5.0)
        self.assertEqual(g.pre_turn(), ("YIELD", "OPGUARD_FG_SLO"))
    def test_clock_jump_holds_turn(self):
        d, key = make_env(); from nox.orch.opguards import OpGuards
        w = [100.0]; m = [10.0]
        g = OpGuards({"clock": {"on": True, "max_skew_s": 5}}, wall=lambda: w[0], mono=lambda: m[0]); self.assertIsNone(g.pre_turn())
        w[0] += 1000; self.assertEqual(g.pre_turn()[0], "HOLD")
    def test_loop_respects_opguard(self):
        d, key = make_env(); (d / "STEP_CAP").write_text("3")
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.loop import NoxLoop; from nox.orch.opguards import OpGuards; from nox.passport import queue as pq
        svc, fb = make_services(); admin = TaskAdmin(); svc.admin = admin; pq.ingest(admin, types=["SVC"], limit=1)
        loop = NoxLoop(svc, admin, _metrics, card_fn=pq.make_card_fn(), repo_root=Path(tempfile.mkdtemp()), opguards=OpGuards({"storage": {"on": True, "paths": ["/x"]}}, statvfs=self._v(0)))
        r = loop.run_turn(); self.assertEqual(r.status, "HOLD"); self.assertEqual(r.detail["reason"], "OPGUARD_STORAGE"); self.assertEqual(fb.calls, [])

class Decisions(unittest.TestCase):
    def test_overlay_only_when_signed(self):
        d, key = make_env(); from nox.passport import index, queue as pq; from nox.orch.taskadmin import TaskAdmin
        a = TaskAdmin(); base = pq.ingest(a, limit=0)["queued_new"]
        (d / "owner_decisions.json").write_text(json.dumps({"decisions": {"CAN-PROM": "BUILD"}, "mac": "x"}))
        self.assertEqual(index.decisions(), {})
        (d / "owner_decisions.json").write_text(json.dumps(sign({"decisions": {"CAN-PROM": "BUILD", "CAN-FGT": "CLOSE", "CAN-RULE": "bogus"}}, key)))
        self.assertEqual(index.decisions(), {"CAN-PROM": "BUILD", "CAN-FGT": "CLOSE"})
        prom = next(r for r in index.load().values() if r["space"] == "CAN-PROM")      # WAVE-4: решение архитектора (ARCHIVED) откатывается подписью владельца
        e = index.effective(prom); self.assertEqual(e["disposition"], "BUILD"); self.assertTrue(e["target_path"].startswith("nox/spec/"))
        from nox.safety import protected_core; self.assertFalse(protected_core.is_protected(Path("/x") / e["target_path"]))
        fgt = next(r for r in index.load().values() if r["space"] == "CAN-FGT"); self.assertEqual(index.effective(fgt)["disposition"], "ARCHIVED")
        self.assertEqual(index.card_for(prom["id"])["direction"] in ("server", "web", "studios", "general"), True)
        n = pq.ingest(a, types=["PROC"])["queued_new"]; self.assertGreater(n, 0)

class ClarifyMap(unittest.TestCase):
    def test_covered_from_clarify_have_files_and_questions_doc(self):
        make_env(); from nox.passport import index; import re
        root = Path(__file__).resolve().parent.parent; cov = [r for r in index.load().values() if r["status_raw"].startswith("HOLD_UNKNOWN") and r["disposition"] == "COVERED"]
        self.assertGreaterEqual(len(cov), 50)
        for r in cov:
            for part in re.split(r"\s*\+\s*", r["implemented_by"]): self.assertTrue((root / part.split("::")[0]).exists(), r["id"])
        q = (root / "docs/OWNER_QUESTIONS.md").read_text(encoding="utf-8")
        for sp in {r["space"] for r in index.load().values() if r["disposition"] == "CLARIFY"}: self.assertIn("### " + sp, q)

class OwnerTool(unittest.TestCase):
    def test_decide_and_opguards_commands(self):
        d = Path(tempfile.mkdtemp()); kf = d / "k.key"; import sys; sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
        import owner_tool
        base = ["--state", str(d / "s"), "--key-file", str(kf)]
        self.assertEqual(owner_tool.main(base + ["keygen"]), 0)
        self.assertEqual(owner_tool.main(base + ["decide", "CAN-PROM", "CLOSE"]), 0); self.assertEqual(owner_tool.main(base + ["opguards", "--storage", "/tmp", "--clock"]), 0)
        os.environ["NOX_STATE_DIR"] = str(d / "s"); os.environ["NOX_OWNER_MAC_KEY_FILE"] = str(kf)
        from nox.passport import index; from nox.orch.opguards import load_flags
        self.assertEqual(index.decisions(), {"CAN-PROM": "CLOSE"}); self.assertEqual(sorted(load_flags()), ["clock", "storage"])
        owner_tool.main(base + ["opguards", "--off"]); self.assertEqual(load_flags(), {})

class StepNight(unittest.TestCase):
    def test_step0_immutable(self):
        from nox.orch import step0; from nox.common import Hold
        p = step0.seal("T", "r", {"spec": "x", "acceptance": ["a"], "target_path": "nox/a.py"}); step0.verify(p)
        with self.assertRaises(Hold): step0.verify({**p, "criterion": "другое"})
    def test_morning_report_and_step0_in_journal(self):
        d, key = make_env(); (d / "STEP_CAP").write_text("3")
        from nox.orch.taskadmin import TaskAdmin; from nox.orch.loop import NoxLoop; from nox.passport import queue as pq; from nox.orch import nightly
        svc, fb = make_services(); admin = TaskAdmin(); svc.admin = admin; pq.ingest(admin, types=["SVC"], limit=1)
        NoxLoop(svc, admin, _metrics, card_fn=pq.make_card_fn(), repo_root=Path(tempfile.mkdtemp())).run_turn()
        rep = nightly.morning_report()
        self.assertTrue(rep["chain_ok"]); self.assertGreaterEqual(rep["proposals_waiting_owner"], 1); self.assertEqual(sum(rep["verdicts"].values()), 1)
        self.assertIn('"step0"', (d / "journal.jsonl").read_text(encoding="utf-8"))
        self.assertTrue((d / "morning_report.json").exists())

class Retention(unittest.TestCase):
    def test_cold_without_source_never_deleted(self):
        d, key = make_env(); from nox.models import retention; from nox.models.absorb import Registry, ModelSpec
        root = Path(tempfile.mkdtemp()); (root / "cold1").mkdir(); (root / "cold1" / "w.gguf").write_bytes(b"x")
        reg = Registry(); reg.add(ModelSpec("c1", "", "", "unknown", 1, "COLD", (), 0.0, "cold1"))
        p = retention.plan(reg, root); self.assertEqual(p["delete"], []); self.assertTrue(p["hold"])
if __name__ == "__main__": unittest.main()
