"""NOX v12.11 autonomy fabric contract tests. Offline; never K1 PASS."""
import pathlib
import sys
import unittest

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import autonomy_fabric_v12_11 as F

class TestRefiner(unittest.TestCase):
    def packet(self):
        return dict(sheet_id="TASK-017", canon_id="UC-0017",
            desc="Fix a reproducible NOX issue",
            expected_action="patch", source={"file_id":"drive",
                "export_sha256":"a"*64},content_hash="b"*64,
            repo="owner/repo",base_commit="c"*40,
            files=["deploy/a.py"],constraints=["do not change STOP"],
            allowed_tools=["repo.read","repo.patch"],
            acceptance_ids=["negative-test-01"],
            permission={"granted":True})

    def action(self):
        return dict(effect="blocked does not appear in DONE",
            target="deploy/a.py",handler="CODE",
            positive_test="blocked appears as blocked",
            negative_test="no blocked item in done.json",
            rollback_or_reconcile="restore original SHA",
            evidence_refs=["src:sha"])

    def test_refine_does_not_mint_native_ready(self):
        out=F.refine(self.packet(),{"actions":[self.action()]})
        self.assertEqual(out["state"],"STEP0_CANDIDATE_NEEDS_NATIVE_OWNER")
        self.assertFalse(out["native_ready"])
        self.assertEqual(out["canonical_task_id"],"TASK-017")

    def test_refine_missing_handler(self):
        step=self.action();step.pop("handler")
        out=F.refine(self.packet(),{"actions":[step]})
        self.assertIn("INCOMPLETE_LEAF_ACTIONS",out["holds"])
        self.assertIn("WAIT_HANDLER",out["actions"][0]["holds"])

    def test_no_scope_increase_by_wow(self):
        out=F.refine(self.packet(),{"actions":[self.action()],
            "improvement_candidates":[{"category":"FUNCTIONALITY",
                "proposal":"better useful behavior","evidence_ref":"src:sha",
                "test":"test-x"}]})
        self.assertEqual(out["optional_improvements"][0]["state"],
                         "OPTIONAL_PROPOSED_NO_SCOPE_EXPANSION")

    def test_invalid_revision_blocks(self):
        packet=self.packet()
        packet["source"]={}
        got=F.refine(packet,{"actions":[self.action()]})
        self.assertIn("SOURCE_FILE_ID_MISSING",got["holds"])

    def test_dag_invalid_blocks(self):
        with self.assertRaises(F.ContractError):
            F.refine(self.packet(),{"actions":[dict(self.action(),depends_on=[9])]})

    def test_no_new_canonical_id(self):
        a=F.refine(self.packet(),{"actions":[self.action()]})
        b=F.refine(self.packet(),{"actions":[self.action()]})
        self.assertEqual(a["task_key"],b["task_key"])

class TestWaveScheduling(unittest.TestCase):
    def test_all_profiles_bound(self):
        self.assertEqual({name: F.wave_plan(name)["planned_waves"]
            for name in F.PROFILES}, {
                "fast":1,"deep":5,"pro":7,"mega":12,"max":12})

    def test_max_extra_only_with_evidence(self):
        out=F.wave_plan("max",[{"checkable":False,
            "decision_changing":True,"evidence_target":"x"}])
        self.assertEqual(out["planned_waves"],12)

    def test_unique_attempt_and_stable_task(self):
        self.assertNotEqual(F.council_attempt_id(),F.council_attempt_id())

    def test_no_majority_based_decision(self):
        self.assertEqual(F.choose_next_wave([],remaining_compute=10)
                         ["decision"],"STOP_OPTIONAL_WAVES")

class TestConcurrencyAndSafety(unittest.TestCase):
    def test_owner_missing_holds(self):
        self.assertEqual(F.model_pool([],{})["state"],"HOLD_OWNER_OR_STOP")

    def test_shared_model_not_15_copies(self):
        plan=F.model_pool([dict(model_id="MOD-004",post_verified=True,
            resident=True,free_slots=4,total_slots=4)],dict(
            native_owner_healthy=True,stop_clear=True,
            gpu_owner_healthy=True,sample_age_s=3,
            ram_headroom_gib=8,disk_free_gib=17,chat_active=False,
            active_gpu_leases=1))
        self.assertEqual(plan["worker_contexts_max"],15)
        self.assertEqual(plan["effective_model_calls"],4)
        self.assertEqual(plan["active_routes"][0]["physical_copy_count"],1)

    def test_chat_yields_gpu(self):
        plan=F.model_pool([dict(model_id="MOD-004",post_verified=True,
            resident=True,free_slots=4,total_slots=4)],dict(
            native_owner_healthy=True,stop_clear=True,
            gpu_owner_healthy=True,sample_age_s=3,
            ram_headroom_gib=8,disk_free_gib=17,chat_active=True))
        self.assertEqual(plan["effective_model_calls"],0)

    def test_stop_and_unknown_effect_never_repaired(self):
        for s in ("STOP_CHANGED","UNKNOWN_EXTERNAL_EFFECT",
                  "OWNER_NATIVE_UNBOUND","COMBANK_ACK_UNKNOWN"):
            self.assertEqual(F.blocker_action(s)["automatic_execution"],False)
            self.assertEqual(F.blocker_action(s)["state"],"HOLD_PROTECTED_BOUNDARY")

    def test_repeated_approach_rejected(self):
        x=F.blocker_action("TEST_FAILED",owner_verified=True,
            stop_clear=True,capability_granted=True,
            previous_approach="x",proposed_approach="x")
        self.assertEqual(x["state"],"HOLD_IDENTICAL_FAILED_APPROACH")

    def test_no_unverified_training(self):
        event=dict(task_id="TASK-017",state="COMBANK_ACCEPTED",
            readback_verified=True,independent_review_verified=True,
            artifact_sha256="b"*64,source_sha256="a"*64,
            contains_sensitive=False)
        plan=F.distill_plan([event],min_accepted=1,
            privacy_approved=True,license_approved=True,
            eval_suite_pinned=True)
        self.assertEqual(plan["state"],"DATASET_SELECTION_CANDIDATE")
        self.assertFalse(plan["weights_trained"])
        self.assertFalse(plan["model_promoted"])

    def test_self_repair_core_protected(self):
        x=F.self_repair_gate(task_packet={},target_paths=["ops/owner.py"],
            independent_review=True,owner_permit=True,
            release_capability=True,sandbox_proven=True)
        self.assertEqual(x["state"],"HOLD_SELF_MODIFY_PROTECTED_BOUNDARY")

if __name__=="__main__":
    unittest.main()
