from copy import deepcopy
from contracts import (task_packet, solver_view, run_id, verified_lesson,
                       eligible_profiles, gate_transition)
import unittest

class ContractsTests(unittest.TestCase):
    def setUp(self):
        self.args = dict(task_id="T1", canon_id="K1", source_file_id="drive-file",
                         base_commit="a"*40, goal="Fix", scope=["src/main.py"],
                         expected="User receives result", failure_example="Result absent",
                         acceptance_ids=["A1", "A2"], tools=["read_repo", "verify_staging"],
                         export_sha256="b"*64)
        self.p = task_packet(**self.args)
        self.e = dict(spec_sha256=self.p["spec_sha256"], patch_commit="c"*40,
                      tested_commit="c"*40, reviewed_commit="c"*40, accepted_commit="c"*40,
                      outcome="PASS", kind="behavioral", executor_family="executor",
                      verifier_family="verifier", passed_acceptance_ids=["A1", "A2"],
                      evidence_id="E1", review_receipt_id="R1", acceptance_receipt_id="AC1",
                      environment_sha256="d"*64)

    def test_hash_scope_acceptance_and_provenance(self):
        for k, v in (("scope", ["src/other.py"]), ("acceptance_ids", ["A1"]), ("export_sha256", "e"*64)):
            self.assertNotEqual(run_id(task_packet(**(self.args | {k:v}))), run_id(self.p))
        self.assertEqual(self.p, task_packet(**(self.args | {"acceptance_ids":["A2", "A1"]})))

    def test_no_traversal_or_unlisted_tool(self):
        for scope in (["../value"], ["/value"], ["x//y"], ["x/.git/config"]):
            with self.assertRaises(ValueError):
                task_packet(**(self.args | {"scope":scope}))
        with self.assertRaises(ValueError):
            task_packet(**(self.args | {"tools":["shell"]}))

    def test_view_and_tamper(self):
        p = deepcopy(self.p)
        p["closed_test"] = "NEVER COPY"
        self.assertNotIn("NEVER COPY", str(solver_view(p)))
        self.assertNotIn("drive-file", str(solver_view(p)))
        p["public"]["goal"] = "changed"
        with self.assertRaises(ValueError):
            solver_view(p)

    def test_lesson_accepted_same_artifact(self):
        def lesson(e):
            return verified_lesson(self.p, e, reason="Verified correction", applicability="Scope X")
        self.assertEqual(lesson(self.e)["status"], "verified")
        for k, v in (("tested_commit", "f"*40), ("accepted_commit", None),
                     ("kind", "syntax"), ("outcome", "TIMEOUT"), ("verifier_family", "Executor"),
                     ("passed_acceptance_ids", ["A1"]), ("environment_sha256", None)):
            with self.assertRaises(ValueError):
                lesson(self.e | {k:v})

    def test_no_state_skip(self):
        self.assertEqual(gate_transition("queued", "leased"), "leased")
        with self.assertRaises(ValueError):
            gate_transition("patch_ready", "accepted")

    def test_profiles_require_real_evidence(self):
        p = dict(family="A", checkpoint="Q", healthy=True, license_accepted=True,
                 runtime_profile="sm75", evidence={"code":{"ru":"PASS"}})
        all_profiles = [p | {"id":"a"}, p | {"id":"b"}, p | {"id":"c", "healthy":None},
                        p | {"id":"d", "checkpoint":"X"}, p | {"id":"e","evidence":{}}]
        selected, rejected = eligible_profiles(all_profiles, role="code", language="ru", excluded_ids={"X"})
        self.assertEqual(selected, ["a"])
        self.assertEqual(rejected, {"b":"checkpoint_alias", "c":"health_not_confirmed",
                                    "d":"excluded", "e":"role_language_not_proven"})
