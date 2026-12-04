import sqlite3
import unittest
from dataclasses import replace
from ops_core import (Approval, EvidenceJournal, Mandate, Request, binding,
                      check_ui_claims, deployment_status, evidence_status,
                      role_status, stage2_status, verdict)


class OpsTests(unittest.TestCase):
    def setUp(self):
        self.req = Request("action-1", "task-1", "stage", "sandbox", "a"*64, "safe")
        self.ctx = dict(now=200, generation=2, allowed={"stage"})

    def test_basics(self):
        self.assertEqual(verdict(self.req, **self.ctx), "READY:READ_ONLY")
        self.assertEqual(verdict(self.req, dry_run=True, **self.ctx), "DRY_RUN")
        self.assertEqual(verdict(self.req, stopped=True, dry_run=True, **self.ctx),
                         "HOLD:KILL_SWITCH")
        self.assertEqual(verdict(replace(self.req, writes=True), owner_away=True, **self.ctx),
                         "HOLD:OWNER_AWAY")
        self.assertEqual(verdict(replace(self.req, risk="unexpected"), **self.ctx),
                         "HOLD:INVALID_REQUEST")

    def test_capability_isolation_and_expiry(self):
        ext = replace(self.req, external=True, sources=frozenset({"private", "untrusted"}))
        self.assertEqual(verdict(ext, **self.ctx), "HOLD:ISOLATE_DATA")
        self.assertEqual(verdict(replace(ext, sources=frozenset({"untrusted"})), **self.ctx),
                         "HOLD:QUARANTINED_SOURCE")
        self.assertEqual(verdict(replace(self.req, capability="other"), **self.ctx),
                         "HOLD:CAPABILITY")
        self.assertEqual(verdict(self.req, mandate=Mandate(frozenset({"stage"}), 200, 1),
                                 **self.ctx), "HOLD:MANDATE")
        self.assertEqual(verdict(self.req, mandate=Mandate(frozenset({"stage"}), 201, 0),
                                 **self.ctx), "HOLD:MANDATE")

    def test_double_approval_binds_payload_generation_and_time(self):
        req = replace(self.req, writes=True, risk="irreversible")
        a = Approval(binding(req), "key-1", 140, 240, 2)
        b = replace(a, key_id="key-2")
        self.assertEqual(verdict(req, approvals=(a, a), **self.ctx),
                         "HOLD:DUAL_APPROVAL_AND_COOLDOWN")
        self.assertEqual(verdict(req, approvals=(a, replace(b, granted_at=141)), **self.ctx),
                         "HOLD:DUAL_APPROVAL_AND_COOLDOWN")
        self.assertEqual(verdict(req, approvals=(a, replace(b, generation=1)), **self.ctx),
                         "HOLD:DUAL_APPROVAL_AND_COOLDOWN")
        self.assertEqual(verdict(replace(req, payload_sha="b"*64), approvals=(a,b), **self.ctx),
                         "HOLD:DUAL_APPROVAL_AND_COOLDOWN")
        self.assertEqual(verdict(req, approvals=(a,b), **self.ctx), "READY:REVIEWED")

    def test_evidence_does_not_accept_stdout(self):
        evidence = dict(task_id="t", run_id="run", request_id="q", profile="k1",
                        verifier_version="1", git_sha="a"*40, started_at=1, completed_at=2,
                        command_exit=0, artifact_hashes={"bundle":"a"*64},
                        independent_postcondition="staged-hash")
        evidence["stdout"] = "VERIFY PASS"
        self.assertEqual(evidence_status(evidence, lambda _:False), "FAIL:POSTCONDITION")
        self.assertEqual(evidence_status(evidence, lambda _:None), "HOLD:POSTCONDITION_UNKNOWN")
        self.assertEqual(evidence_status(evidence, lambda _:True), "SUCCESS")
        self.assertEqual(evidence_status(dict(evidence, command_exit=1), lambda _:True),
                         "FAIL:COMMAND_EXIT")
        self.assertEqual(evidence_status(dict(evidence, artifact_hashes={}), lambda _:True),
                         "HOLD:INVALID_EVIDENCE")

    def test_append_and_check_anchored_chain(self):
        j = EvidenceJournal(":memory:")
        try:
            a = j.append({"a": 1})
            b = j.append({"b": 2})
            self.assertTrue(j.verify(a))
            self.assertTrue(j.verify(b))
            self.assertFalse(j.verify((2,"a"*64)))
            with self.assertRaises(sqlite3.IntegrityError):
                j.db.execute("DELETE FROM ops_evidence_v1 WHERE seq=2")
            j.db.rollback()
            j.db.execute("DROP TRIGGER ops_evidence_no_update_v1")
            j.db.execute("UPDATE ops_evidence_v1 SET body='null' WHERE seq=1")
            self.assertFalse(j.verify(b))
        finally:
            j.close()

    def test_honest_states_and_copy(self):
        self.assertEqual(role_status(discovered=True, artifact=True, contract=True,
                         consumer=True, quality=True, activated=True), "CONTRACT_OK")
        self.assertEqual(role_status(discovered=True, artifact=True, contract=True,
                         consumer=True, quality=True, activated=True, fresh=True), "ACTIVE")
        self.assertEqual(stage2_status(finished=True, missing=["x"]), "partial")
        self.assertEqual(deployment_status(configured=True), "CONFIGURED_ONLY")
        self.assertEqual(deployment_status(staged=True, consumer=True,
                         result_verified=True), "STAGED")
        self.assertEqual(check_ui_claims(disclosure=True, live_badge=True,
                         status="ACTIVE"), ())
        self.assertEqual(check_ui_claims(live_badge=True, copy="Я живой",
                         notification="Ты меня бросила"),
                         ("MISSING_AI_DISCLOSURE", "FALSE_LIVE",
                          "UNSUPPORTED_PERSONHOOD_CLAIM", "MANIPULATIVE_NOTICE"))


if __name__ == "__main__":
    unittest.main()
