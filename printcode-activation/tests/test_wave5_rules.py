"""WAVE-5: governance/RECALL/mechanisms — позитивные и негативные проверки каждого сторожа. TL1 в клоне."""
import json, tempfile, unittest
from pathlib import Path
from _env import make_env
from nox.common import Hold
from nox.rules import governance as g, mechanisms as m


class Governance(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_fairness_broker_slots_waves(self):
        self.assertEqual(g.fairness_ok({"a": 5, "b": 5}), []); self.assertIn("STARVED:b", g.fairness_ok({"a": 5, "b": 0})); self.assertIn("HOG:a", g.fairness_ok({"a": 30, "b": 1, "c": 1}))
        b = g.GpuBroker(); self.assertTrue(b.acquire("bg", 0)); self.assertFalse(b.acquire("bg2", 0)); self.assertTrue(b.acquire("chat", 5)); self.assertEqual(b.holder, "chat"); self.assertFalse(b.acquire("bg", 0)); b.release("chat"); self.assertTrue(b.acquire("bg", 0))
        self.assertEqual(g.slot_gate(10, 3, 6), 3); self.assertEqual(g.slot_gate(0, 3, 6), 1); self.assertEqual(g.slot_gate(10, 20, 6), 6)
        self.assertTrue(g.wave_size_ok(7, False)); self.assertFalse(g.wave_size_ok(8, False)); self.assertTrue(g.wave_size_ok(14, True)); self.assertFalse(g.wave_size_ok(15, True))
        self.assertEqual(g.agents_vs_roles(30, 15, 10), []); self.assertTrue(g.agents_vs_roles(30, 25, 10))
        self.assertEqual(g.partition_disjoint({"s1": ["a"], "s2": ["b"]}), []); self.assertTrue(g.partition_disjoint({"s1": ["a"], "s2": ["a"]}))
    def test_models_training(self):
        r = g.catalog_vs_installed(["a", "b", "c"], {"a": {"sha_verified": True}, "b": {"sha_verified": False}}); self.assertEqual(r, {"a": "INSTALLED", "b": "CATALOG_ONLY", "c": "CATALOG_ONLY"})
        self.assertEqual(g.single_active_model(["m", "m"]), []); self.assertTrue(g.single_active_model(["m", "n"]))
        self.assertEqual(g.training_allowed({"kind": "description_only"}), "DENY:DESCRIPTION_IS_NOT_LAUNCH"); self.assertEqual(g.training_allowed({"kind": "run"}), "DENY:NO_TRAIN_OK")
        (self.d / "TRAIN_OK").write_text("1"); self.assertEqual(g.training_allowed({"kind": "run"}), "ALLOW_WITH_OWNER_FLAG"); self.assertEqual(g.training_allowed({"kind": "description_only"}), "DENY:DESCRIPTION_IS_NOT_LAUNCH")
        self.assertEqual(g.cold_not_deleted({"a", "b"}, {"a", "b", "c"}), []); self.assertEqual(g.cold_not_deleted({"a", "b"}, {"a"}), ["COLD_LOST:b"])
        self.assertEqual(g.distillation_gates({"train_ok": 1, "holdout_clean": 1, "independent_judge": 1}), []); self.assertTrue(g.distillation_gates({"train_ok": 1}))
        self.assertEqual(g.license_is_provenance({"license": "apache-2.0"}), []); self.assertEqual(g.license_is_provenance({}), ["LICENSE_NOT_RECORDED"])
        self.assertEqual(g.one_prefix_per_meaning({"P-1": "x", "P-2": "x"}), []); self.assertEqual(g.one_prefix_per_meaning({"P-1": "x", "P-2": "y"}), ["PREFIX_AMBIGUOUS:P"])
        self.assertEqual(g.numbers_consistent({"agents": [15, 15]}), []); self.assertTrue(g.numbers_consistent({"agents": [15, 30]}))
    def test_process_records(self):
        self.assertEqual(g.inventory_before_assign({"inventory_sha": "x", "duplicate_map": "y"}), []); self.assertTrue(g.inventory_before_assign({}))
        ok = {"active": True, "version": "1", "date": "d", "rights": "r"}
        self.assertEqual(g.single_active_doc([ok, {"active": False}]), []); self.assertTrue(g.single_active_doc([ok, ok])); self.assertTrue(g.single_active_doc([])); self.assertTrue(g.single_active_doc([{"active": True}]))
        h = g.HeadGate("h0")
        with self.assertRaises(Hold): h.pass_gate("g2", 2)
        h.pass_gate("g1", 1)
        with self.assertRaises(Hold): h.advance("h1", 2)
        h.pass_gate("g2", 2); h.advance("h1", 2); self.assertEqual(h.head, "h1")
        self.assertEqual(g.task_roles_ok({"owner": "a", "reserve_reviewer": "b", "verifier": "c"}), []); self.assertIn("ROLES_NOT_DISTINCT", g.task_roles_ok({"owner": "a", "reserve_reviewer": "a", "verifier": "c"})); self.assertTrue(g.task_roles_ok({"owner": "a"}))
        self.assertEqual(g.matrix_gaps({k: 1 for k in ("tz", "source", "contract", "ui", "runtime", "test", "binary")}), []); self.assertEqual(g.matrix_gaps({"tz": 1}), [f"UNKNOWN:{c}" for c in ("source", "contract", "ui", "runtime", "test", "binary")])
        self.assertEqual([g.presence_state(True, False), g.presence_state(False, False), g.presence_state(False, True)], ["PRESENT", "UNKNOWN", "ABSENT"])
        self.assertTrue(g.claim_class_ok("mockup", "mockup")); self.assertFalse(g.claim_class_ok("installed_windows_feature", "html_demo"))
        with self.assertRaises(Hold): g.claim_class_ok("x", "mockup")
        from nox.common import sha256_text
        self.assertEqual(g.originals_intact({"a.png": sha256_text("img")}, {"a.png": "img"}), []); self.assertEqual(g.originals_intact({"a.png": sha256_text("img")}, {"a.png": "IMG"}), ["ORIGINAL_CHANGED:a.png"]); self.assertEqual(g.originals_intact({"b": "x"}, {}), ["ORIGINAL_MISSING:b"])
        self.assertEqual(g.button_contract_gaps({"action_id": 1, "handler": 1, "ack_event": 1, "stop_behavior": 1, "undo": 1}), []); self.assertIn("MISSING:undo", g.button_contract_gaps({"action_id": 1, "handler": 1, "ack_event": 1, "stop_behavior": 1}))
        self.assertEqual(g.dep_gaps({"version": "1.2", "source": "s", "license": "l", "sha256": "h", "owner": "o"}), []); self.assertIn("UNPINNED_VERSION", g.dep_gaps({"version": "latest", "source": "s", "license": "l", "sha256": "h", "owner": "o"}))
        self.assertEqual(g.ci_failure_gaps({k: 1 for k in ("first_failing_step", "stderr", "runner", "environment", "commit")}), []); self.assertTrue(g.ci_failure_gaps({"stderr": "x"}))
        self.assertEqual(g.diagnosis_gaps({"hypothesis": "h", "experiment": "e"}), []); self.assertEqual(g.diagnosis_gaps({"hypothesis": "h"}), ["MISSING:experiment"])
        self.assertEqual(g.external_unavailable({"proof": "ping"})["class"], "INFRA_BLOCKER"); self.assertEqual(g.external_unavailable({})["class"], "UNKNOWN")
        self.assertEqual(g.source_manifest_matches(["a", "b"], ["a", "b"]), []); self.assertEqual(g.source_manifest_matches(["a"], ["a", "c"]), ["NOT_IN_MANIFEST:c"]); self.assertEqual(g.source_manifest_matches(["a", "z"], ["a"]), ["NOT_IN_BUILD:z"])
        s256, s1 = "a" * 64, "b" * 40
        self.assertTrue(g.digests_comparable(s256, "c" * 64)); self.assertFalse(g.digests_comparable(s256, s1))
        with self.assertRaises(Hold): g.digests_comparable("xyz", s1)
        self.assertEqual(g.release_blockers({k: "PASS" for k in ("security", "acl", "consent", "revoke", "undo", "rollback")}), []); self.assertEqual(len(g.release_blockers({"security": "PASS", "acl": "UNKNOWN"})), 5)
    def test_graph_and_promises(self):
        L, path = g.critical_path({"c": ["a", "b"], "b": ["a"], "a": []}, {"a": 2, "b": 3, "c": 1}); self.assertEqual((L, path), (6, ["a", "b", "c"]))
        with self.assertRaises(Hold): g.critical_path({"a": ["b"], "b": ["a"]}, {})
        self.assertTrue(g.promise_ok({"automation_id": "x"})); self.assertTrue(g.promise_ok({"external_owner": "o", "due": "d"})); self.assertFalse(g.promise_ok({"external_owner": "o"})); self.assertFalse(g.promise_ok({}))
        self.assertFalse(g.new_candidate_allowed("s", "s", False)); self.assertTrue(g.new_candidate_allowed("s", "s", True)); self.assertTrue(g.new_candidate_allowed("s", "t", False))
        self.assertEqual(g.dedup_key("T", "c", "x = 1  # a"), g.dedup_key("T", "c", "x   =   1")); self.assertNotEqual(g.dedup_key("T", "c", "x = 1"), g.dedup_key("T", "c", "x = 2")); self.assertNotEqual(g.dedup_key("T", "c", "x"), g.dedup_key("U", "c", "x"))
        self.assertEqual(g.delete_allowed({"uniqueness_class": 1, "proof": 1, "restore_manifest": 1}), []); self.assertTrue(g.delete_allowed({"proof": 1}))
        self.assertEqual(g.error_record_gaps({k: 1 for k in ("cause", "affected_versions", "owner", "fix")}), []); self.assertTrue(g.error_record_gaps({}))
        e = g.ErrorLog(2); e.add("s"); self.assertEqual(e.tasks, []); e.add("s"); e.add("s"); self.assertEqual(e.tasks, ["FIX-SYSTEMIC:s"])
        self.assertTrue(g.schedule_change_ok({"automation_owner": "a", "actor": "a"})); self.assertFalse(g.schedule_change_ok({"automation_owner": "a", "actor": "b"})); self.assertFalse(g.schedule_change_ok({"actor": "a"}))
        self.assertTrue(g.automation_limit_ok(5, 5)); self.assertFalse(g.automation_limit_ok(6, 5))
        self.assertTrue(g.integrator_rights("integrator", "build")); self.assertFalse(g.integrator_rights("developer", "accept_patch")); self.assertFalse(g.integrator_rights("developer", "build"))
        self.assertEqual(g.scope_change_preserves({"f1": 1, "f2": 2}, {"f1": 1, "f2": 2, "f3": 1}), []); self.assertEqual(sorted(g.scope_change_preserves({"f1": 1, "f2": 2}, {"f1": 9})), ["TRACE_LOST:f2", "WEIGHT_CHANGED:f1"])
        self.assertEqual(g.intake_gaps({k: 1 for k in ("benefit", "cost", "reuse_check", "safety_review")}), []); self.assertTrue(g.intake_gaps({"benefit": 1}))
        self.assertFalse(g.freeze_allows({"new_engine": True}, True)); self.assertTrue(g.freeze_allows({"new_engine": True, "mandatory": True}, True)); self.assertTrue(g.freeze_allows({"new_engine": True}, False))
    def test_reports(self):
        ok = {"snapshot_sha": "s", "snapshot_saved": 1, "report_saved": 1, "link_checked": 1}
        self.assertEqual(g.report_from_snapshot(ok, "s"), []); self.assertIn("REPORT_NOT_FROM_SNAPSHOT", g.report_from_snapshot(ok, "other")); self.assertIn("MANUAL_NUMBERS", g.report_from_snapshot({**ok, "manual_numbers": True}, "s")); self.assertTrue(g.report_from_snapshot({"snapshot_sha": "s"}, "s"))
        self.assertEqual(g.unconfirmed_fields({"a": 1, "b": 2}, {"a"}), {"a": 1, "b": "Н/Д"})
        self.assertTrue(g.evidence_matrix_visible({"readiness": 1, "missing_evidence": [], "same_panel": True})); self.assertFalse(g.evidence_matrix_visible({"readiness": 1, "missing_evidence": [], "same_panel": False})); self.assertFalse(g.evidence_matrix_visible({"readiness": 1}))
        self.assertEqual(g.run_result_gaps({"build_id": 1, "evidence": 1, "remaining": 1}), []); self.assertTrue(g.run_result_gaps({}))
        self.assertFalse(g.not_a_substitute("report")); self.assertTrue(g.not_a_substitute("binary_acceptance"))
        self.assertEqual(g.three_metrics_header({"real_agents_running": 1, "real_agents_accepted": 1, "real_utilization": 1}), []); self.assertTrue(g.three_metrics_header({"real_utilization": 1}))
        self.assertEqual(g.functions_not_cut({"a", "b"}, {"a"}, True), []); self.assertEqual(g.functions_not_cut({"a", "b"}, {"a"}, False), ["FUNCTION_CUT:b"])
        self.assertEqual(g.newer_overrides({"date": "2026-12-01"}, {"date": "2026-12-03"})["date"], "2026-12-03")
        self.assertEqual(g.reuse_first(["m1"], 5), "REUSE:m1"); self.assertEqual(g.reuse_first([], 5), "NEW")
        self.assertTrue(g.e07_ten_of_ten(["PASS"] * 10)); self.assertFalse(g.e07_ten_of_ten(["PASS"] * 9)); self.assertFalse(g.e07_ten_of_ten(["PASS"] * 9 + ["UNKNOWN"]))
        self.assertEqual(g.source_coverage(10, 5, True)["coverage"], 50.0); self.assertIsNone(g.source_coverage(0, 0, True)["coverage"])
        self.assertEqual(g.owner_checkpoints(["TRAIN_OK", "DEPLOY", "KEYS", "LICENSE", "IRREVERSIBLE"]), []); self.assertEqual(g.owner_checkpoints(["DEPLOY"]), ["CHECKPOINT_MISSING:" + x for x in ("TRAIN_OK", "KEYS", "LICENSE", "IRREVERSIBLE")])
    def test_carriers_exist(self):
        root = Path(g.__file__).resolve().parent.parent.parent; bad = []
        for table in (g.GOV_CARRIERS, m.MECH_CARRIERS):
            for rid, c in table.items():
                f, _, sym = c.partition("::")
                if not (root / f).exists() or (sym and sym not in (root / f).read_text(encoding="utf-8")): bad.append((rid, c))
        self.assertEqual(bad, [])


class Roles(unittest.TestCase):
    def test_logical_roles(self):
        make_env(); from nox.rules.layers import logical_roles_check; from nox.passport import index
        recs = dict(index.load()); self.assertEqual(logical_roles_check(recs), [])
        del recs["ROLE-007"]; recs["ROLE-008"] = {**recs["ROLE-008"], "disposition": "BUILD"}; self.assertEqual(logical_roles_check(recs), ["ROLE_MISSING:007", "ROLE_NO_CARRIER:008"])


class Mechanisms(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_soft_delete_restore(self):
        r = Path(tempfile.mkdtemp()); (r / "a.txt").write_text("данные"); sd = m.SoftDeleteManifest(r)
        rec = sd.delete("a.txt", "тест"); self.assertFalse((r / "a.txt").exists()); self.assertTrue((r / ".trash" / rec["trash"]).exists())
        sd.restore("a.txt"); self.assertEqual((r / "a.txt").read_text(), "данные")
        with self.assertRaises(Hold): sd.restore("nope.txt")
        (r / "b.txt").write_text("x"); sd.delete("b.txt", "t"); (r / ".trash" / next(p.name for p in (r / ".trash").iterdir() if p.name.endswith("_b.txt"))).write_text("ПОДМЕНА")
        with self.assertRaises(Hold): sd.restore("b.txt")
        for bad in ("../x", ".trash/manifest.jsonl"):
            with self.assertRaises(Hold): sd.delete(bad, "t")
        (r / "c.txt").write_text("1"); sd.delete("c.txt", "t"); (r / "c.txt").write_text("2")
        with self.assertRaises(Hold): sd.restore("c.txt")                         # не затираем появившийся файл
    def test_holdout(self):
        h = m.HoldoutSplit("salt"); ids = [f"i{n}" for n in range(200)]; ho = [i for i in ids if h.is_holdout(i)]; self.assertTrue(20 < len(ho) < 60)
        self.assertEqual([h.is_holdout(i) for i in ids], [m.HoldoutSplit("salt").is_holdout(i) for i in ids]); self.assertNotEqual(ho, [i for i in ids if m.HoldoutSplit("other").is_holdout(i)])
        self.assertEqual(h.check_leak([i for i in ids if i not in ho]), []); self.assertTrue(h.check_leak(ho[:1])); self.assertEqual(h.check_leak([], ["Вопрос ?"], ["вопрос ?"]), ["TEXT_LEAK:0"])
        with self.assertRaises(Hold): m.HoldoutSplit("s", 0)
    def test_semantic_diff(self):
        a = "def f(x):\n    return x  # c\n\ndef g():\n    pass\n"; b = "def f(x):\n    return x\n\ndef h():\n    pass\n\ndef g():\n    return 1\n"
        self.assertEqual(m.semantic_diff(a, b), {"added": ["h"], "removed": [], "changed": ["g"]}); self.assertEqual(m.semantic_diff(a, a), {"added": [], "removed": [], "changed": []})
    def test_content_store(self):
        c = m.ContentStore(Path(tempfile.mkdtemp()) / "cs"); r = c.put("текст"); self.assertEqual(c.put("текст"), r); self.assertEqual(c.get(r), "текст")
        with self.assertRaises(Hold): c.get("../x"); 
        with self.assertRaises(Hold): c.get("0" * 64)
        with self.assertRaises(Hold): c.put("ghp_" + "z" * 36)
        (c.root / r[:2] / r).write_text("битый")
        with self.assertRaises(Hold): c.get(r)
    def test_blockers(self):
        b = m.BlockerRegistry(); b.add("A", owner="o", due="d", effort=1, value=1); b.add("B", owner="o", due="d", effort=1, value=5, depends_on=["A"]); b.add("C", owner="o", due="d", effort=1, value=3)
        self.assertEqual(b.ready(), ["C", "A"]); b.close("A"); self.assertEqual(b.ready(), ["B", "C"])
        with self.assertRaises(Hold): b.add("D", owner="o")
        with self.assertRaises(Hold): b.add("X", owner="o", due="d", effort=1, value=1, depends_on=["X"])
    def test_ladders(self):
        self.assertTrue(m.ladder_step("L1", "L2", m.ACCEPTANCE)); self.assertFalse(m.ladder_step("L1", "L3", m.ACCEPTANCE)); self.assertTrue(m.ladder_step("L3", "L1", m.ACCEPTANCE))
        with self.assertRaises(Hold): m.ladder_step("L0", "L1", m.ACCEPTANCE)
    def test_provenance_facts_cache_stats(self):
        p = m.ProvenanceDedup(); p.add("Факт  X", "s1"); p.add("факт x", "s1"); p.add("факт x", "s2"); self.assertEqual(p.independent_sources("ФАКТ X"), 2)
        f = m.FactHypothesis(); f.add("k", "гипотеза")
        with self.assertRaises(Hold): f.add("k2", "t", "fact")
        with self.assertRaises(Hold): f.promote("k", "src", None)
        with self.assertRaises(Hold): f.promote("k", "", True)
        f.promote("k", "src", True); self.assertEqual(f.items["k"]["kind"], "fact")
        c = m.RevocableCache(); c.put("a", 1, ["s1"]); c.put("b", 2, ["s1", "s2"]); c.put("c", 3, ["s3"]); self.assertEqual(c.revoke("s1"), 2); self.assertIsNone(c.get("a")); self.assertEqual(c.get("c"), 3)
        s = m.RetrievalStats(); [s.record("q1", 0, None) for _ in range(3)]; s.record("q2", 5, True); s.record("q2", 5, True); [s.record("q3", 2, False) for _ in range(2)]
        self.assertEqual(s.failure_map(), ["q1", "q3"]); self.assertEqual(s.utility("q2"), 1.0); self.assertIsNone(s.utility("q1"))
    def test_metamorphic_counter_brier_native(self):
        self.assertEqual(m.metamorphic_check(sorted, [3, 1, 2], [("rev", lambda x: x[::-1], lambda o: o)]), []); self.assertEqual(m.metamorphic_check(lambda x: x[0], [3, 1], [("rev", lambda x: x[::-1], lambda o: o)]), ["MR_VIOLATED:rev"])
        self.assertTrue(m.metamorphic_check(sorted, [1], [("bad", lambda x: None, lambda o: o)])[0].startswith("MR_ERROR"))
        self.assertTrue(m.two_counterarguments([{"author": "a", "text": "x"}, {"author": "b", "text": "y"}])); self.assertFalse(m.two_counterarguments([{"author": "a", "text": "x"}, {"author": "a", "text": "y"}])); self.assertFalse(m.two_counterarguments([{"author": "a", "text": "x"}, {"author": "b", "text": "X"}]))
        self.assertEqual(m.brier([(1.0, 1), (0.0, 0)]), 0.0); self.assertEqual(m.brier([(1.0, 0)]), 1.0); self.assertIsNone(m.brier([]))
        self.assertEqual([m.source_vs_native({"native_receipt": "r"}), m.source_vs_native({"source_sha": "s"}), m.source_vs_native({})], ["NATIVE", "SOURCE_ONLY", "UNKNOWN"])
    def test_tool_registry(self):
        t = m.ToolRegistry(); t.register("read", {"path": {"type": "str", "required": True}}, {"fs.read"}, fallback="read2"); t.register("read2", {"path": {"type": "str", "required": True}}, {"fs.read"})
        t.check_call("read", {"path": "a"}, {"fs.read", "x"})
        for name, args, rights in (("nope", {}, set()), ("read", {"path": "a"}, set()), ("read", {}, {"fs.read"}), ("read", {"path": "a", "extra": 1}, {"fs.read"}), ("read", {"path": 5}, {"fs.read"})):
            with self.assertRaises(Hold): t.check_call(name, args, rights)
        self.assertEqual(t.fallback_for("read"), "read2")
        with self.assertRaises(Hold): t.fallback_for("read2")
        with self.assertRaises(Hold): t.register("x", {}, {"a"})


if __name__ == "__main__": unittest.main()
