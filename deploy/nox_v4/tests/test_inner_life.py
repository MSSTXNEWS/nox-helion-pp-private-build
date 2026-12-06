"""Synthetic offline journal tests; no model, trainer, camera or GPU is called."""
from dataclasses import replace
from hashlib import sha256
import hmac
from pathlib import Path
import sys
import tempfile
import unittest
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brain_supervisor as B
import core_wire as W
import inner_life as L

KEY = b"synthetic-inner-life-verifier-key-for-tests-only"


def ident(i):
    return UUID(int=i)


class InnerLifeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "brain.sqlite")
        self.now = 1000
        self.s = B.Supervisor(self.path, verifier_key=KEY)
        self.s.owner_mode(B.Mode.RUNNING, ident(900), expected_epoch=0)
        self.runtime = self.bound()
        self.evidence = W.artifact_ref(W.ArtifactKind.EVIDENCE, 10, b"e" * 32)

    def bound(self, **kw):
        args = dict(task_id=ident(1), producer_id=7, subject_ids=(0, 10, 11),
                    clock=lambda: self.now)
        args.update(kw)
        return L.InnerLifeRuntime(self.s, **args)

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def reopen(self):
        self.s.close()
        self.s = B.Supervisor(self.path, verifier_key=KEY)
        self.runtime = self.bound()

    def proposal(self, event=2, stream=L.Stream.IMPRESSION, **kw):
        args = dict(event_id=ident(event), task_id=ident(1), stream=stream,
                    expected_epoch=self.s.state()[1],
                    expected_revision=self.runtime.revision(stream),
                    observed_at_ms=900, subject_id=10, features=(100, -20),
                    evidence_refs=(self.evidence,), parent_ids=())
        args.update(kw)
        return L.Proposal(**args)

    def receipt(self, event, **kw):
        args = dict(task_id=event.task_id, event_id=event.event_id, epoch=event.epoch,
                    revision=event.revision, event_digest=event.digest,
                    evidence_ref=self.evidence, verifier_id=9,
                    verified_at_ms=self.now, signature=b"")
        args.update(kw)
        r = L.Verification(**args)
        return replace(r, signature=hmac.new(KEY, r.content(), sha256).digest())

    def count(self, table="inner_events"):
        return self.s.db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]

    def test_six_numeric_streams_preserve_provenance_without_prompts(self):
        for i, stream in enumerate(L.Stream, 2):
            p = self.proposal(event=i, stream=stream)
            e = self.runtime.propose(p)
            self.assertEqual(e.task_id, ident(1))
            self.assertEqual((e.subject_id, e.observed_at_ms, e.recorded_at_ms), (10, 900, 1000))
            self.assertEqual(e.revision, 1)
            self.assertEqual(e.digest, sha256(e.frame).digest())
            self.assertIn(self.evidence, e.frame)
            self.assertEqual(e.epistemic, L.Epistemic.SIMULATED if stream in
                             (L.Stream.IMAGINATION, L.Stream.DREAM_REPLAY) else L.Epistemic.UNVERIFIED)
        self.assertEqual(self.count(), 6)
        self.assertEqual(self.count("inner_facts"), 0)

    def test_replay_is_idempotent_after_restart_and_conflict_is_rejected(self):
        p = self.proposal()
        e = self.runtime.propose(p)
        self.reopen()
        self.assertEqual(self.runtime.propose(p), e)
        self.assertEqual(self.runtime.history(L.Stream.IMPRESSION), (e,))
        with self.assertRaisesRegex(L.InnerLifeError, "ID conflict"):
            self.runtime.propose(replace(p, features=(999,)))
        self.assertEqual(self.count(), 1)

    def test_independent_observation_commit_requires_trusted_bound_receipt(self):
        e = self.runtime.propose(self.proposal())
        r = self.receipt(e)
        for bad in (replace(r, signature=b"x" * 32), self.receipt(e, event_digest=b"x" * 32),
                    self.receipt(e, revision=2), self.receipt(e, task_id=ident(99)),
                    self.receipt(e, evidence_ref=W.artifact_ref(W.ArtifactKind.EVIDENCE, 11, b"z" * 32))):
            with self.subTest(receipt=bad):
                with self.assertRaises(L.InnerLifeError):
                    self.runtime.commit_fact(bad)
        self.assertEqual(self.count("inner_facts"), 0)
        fact = self.runtime.commit_fact(r)
        self.reopen()
        self.assertEqual(self.runtime.commit_fact(r), fact)
        self.assertEqual(fact.epistemic, L.Epistemic.FACT)
        self.assertEqual(self.runtime.get(e.event_id).epistemic, L.Epistemic.UNVERIFIED)
        self.assertEqual(self.count("inner_facts"), 1)

    def test_simulation_and_laundered_descendants_cannot_be_facts(self):
        imagined = self.runtime.propose(self.proposal(stream=L.Stream.IMAGINATION))
        dream = self.runtime.propose(self.proposal(event=3, stream=L.Stream.DREAM_REPLAY,
                                                   parent_ids=(imagined.event_id,)))
        laundering = self.runtime.propose(self.proposal(event=4, parent_ids=(dream.event_id,)))
        thought = self.runtime.propose(self.proposal(event=5, stream=L.Stream.THOUGHT))
        for e in (imagined, dream, laundering, thought):
            with self.subTest(stream=e.stream):
                with self.assertRaisesRegex(L.InnerLifeError, "only independently observed"):
                    self.runtime.commit_fact(self.receipt(e))
        self.assertEqual(laundering.epistemic, L.Epistemic.SIMULATED)
        independent = self.runtime.propose(self.proposal(event=6))
        self.assertEqual(self.runtime.commit_fact(self.receipt(independent)).epistemic, L.Epistemic.FACT)
        self.assertEqual(self.count("inner_facts"), 1)

    def test_stop_epoch_survives_restart_and_fences_old_proposals_and_verification(self):
        old_proposal = self.proposal()
        e = self.runtime.propose(old_proposal)
        old_receipt = self.receipt(e)
        self.s.owner_mode(B.Mode.STOP_PAUSED, ident(901))
        self.reopen()
        self.assertEqual(self.s.state(), (B.Mode.STOP_PAUSED, 2))
        self.assertEqual(self.runtime.propose(old_proposal), e)  # No new effect.
        for action in (lambda: self.runtime.propose(self.proposal(event=3)),
                       lambda: self.runtime.commit_fact(old_receipt)):
            with self.assertRaisesRegex(L.InnerLifeError, "STOP or stale"):
                action()
        self.s.owner_mode(B.Mode.RUNNING, ident(900), expected_epoch=0)  # Old command is read-only.
        self.assertEqual(self.s.state()[0], B.Mode.STOP_PAUSED)
        self.s.owner_mode(B.Mode.RUNNING, ident(902), expected_epoch=2)
        with self.assertRaises(L.InnerLifeError):
            self.runtime.commit_fact(old_receipt)
        with self.assertRaises(L.InnerLifeError):
            self.runtime.propose(replace(old_proposal, event_id=ident(3)))
        fresh = self.runtime.propose(self.proposal(event=4))
        self.runtime.commit_fact(self.receipt(fresh))
        self.assertEqual(self.count(), 2)
        self.assertEqual(self.count("inner_facts"), 1)

    def test_cancel_fences_descendants_and_does_not_duplicate_on_replay(self):
        a = self.runtime.propose(self.proposal())
        b = self.runtime.propose(self.proposal(event=3, parent_ids=(a.event_id,)))
        c = self.runtime.cancel(a.event_id, ident(400), expected_epoch=1)
        self.assertEqual(c.state, L.State.CANCELLED)
        self.reopen()
        self.assertEqual(self.runtime.cancel(a.event_id, ident(400), expected_epoch=1), c)
        with self.assertRaisesRegex(L.InnerLifeError, "cancelled"):
            self.runtime.commit_fact(self.receipt(b))
        with self.assertRaisesRegex(L.InnerLifeError, "cancelled"):
            self.runtime.propose(self.proposal(event=4, parent_ids=(a.event_id,)))
        with self.assertRaisesRegex(L.InnerLifeError, "conflict"):
            self.runtime.cancel(b.event_id, ident(400), expected_epoch=1)
        self.assertEqual(self.count("inner_cancels"), 1)

    def test_committed_fact_cannot_be_removed_by_cancel(self):
        e = self.runtime.propose(self.proposal())
        self.runtime.commit_fact(self.receipt(e))
        with self.assertRaisesRegex(L.InnerLifeError, "correction workflow"):
            self.runtime.cancel(e.event_id, ident(400), expected_epoch=1)
        self.assertEqual(self.count("inner_facts"), 1)

    def test_malicious_numeric_and_reference_fields_fail_before_mutation(self):
        p = self.proposal()
        cases = [replace(p, stream=2), replace(p, expected_epoch=True),
                 replace(p, expected_revision=-1), replace(p, subject_id=2**63),
                 replace(p, observed_at_ms=float("nan")), replace(p, observed_at_ms=1001),
                 replace(p, features=(True,)), replace(p, features=(float("inf"),)),
                 replace(p, features=("STOP",)), replace(p, features=(32768,)),
                 replace(p, features=(0,)*33), replace(p, features=[1]),
                 replace(p, evidence_refs=(b"run code",)),
                 replace(p, evidence_refs=(W.artifact_ref(W.ArtifactKind.CODE, 1, b"x"*32),)),
                 replace(p, event_id=UUID(int=0)), replace(p, parent_ids=(p.event_id,))]
        for bad in cases:
            with self.subTest(proposal=bad):
                with self.assertRaises(L.InnerLifeError):
                    self.runtime.propose(bad)
        self.assertEqual(self.count(), 0)
        self.assertEqual(self.runtime.revision(L.Stream.IMPRESSION), 0)

    def test_ancestor_of_committed_fact_cannot_be_cancelled_including_private_scope(self):
        a = self.runtime.propose(self.proposal(subject_id=0))
        b = self.runtime.propose(self.proposal(event=3, parent_ids=(a.event_id,)))
        receipt = self.receipt(b)
        fact = self.runtime.commit_fact(receipt)
        self.reopen()
        narrow = self.bound(subject_ids=(0,))
        with self.assertRaisesRegex(L.InnerLifeError, "ancestor of a verified fact"):
            narrow.cancel(a.event_id, ident(400), expected_epoch=1)
        self.assertEqual(narrow.get(a.event_id).state, L.State.PROPOSED)
        self.assertEqual(self.runtime.commit_fact(receipt), fact)
        self.assertEqual(self.count("inner_cancels"), 0)
        self.assertEqual(self.count("inner_facts"), 1)

    def test_wrong_identity_task_and_parent_scope_are_rejected(self):
        a = self.runtime.propose(self.proposal(subject_id=10))
        other = self.bound(subject_ids=(11,))
        with self.assertRaisesRegex(L.InnerLifeError, "scope"):
            other.get(a.event_id)
        self.assertEqual(other.history(L.Stream.IMPRESSION), ())
        for p in (self.proposal(event=3, subject_id=12),
                  self.proposal(event=3, task_id=ident(99)),
                  self.proposal(event=3, subject_id=11, parent_ids=(a.event_id,))):
            with self.assertRaises(L.InnerLifeError):
                self.runtime.propose(p)
        self.assertEqual(self.count(), 1)

    def test_stale_stream_revision_cannot_overwrite_and_failed_write_does_not_advance(self):
        first = self.proposal()
        concurrent = replace(first, event_id=ident(3))
        self.runtime.propose(first)
        peer = B.Supervisor(self.path, verifier_key=KEY)
        try:
            other = L.InnerLifeRuntime(peer, task_id=ident(1), producer_id=7,
                                      subject_ids=(10,), clock=lambda: self.now)
            with self.assertRaisesRegex(L.InnerLifeError, "stale stream revision"):
                other.propose(concurrent)
        finally:
            peer.close()
        self.assertEqual(self.runtime.revision(L.Stream.IMPRESSION), 1)
        self.assertEqual(self.count(), 1)

    def test_stale_or_future_verification_cannot_accept(self):
        e = self.runtime.propose(self.proposal())
        old = self.receipt(e)
        self.now += 60_001
        with self.assertRaisesRegex(L.InnerLifeError, "stale/future"):
            self.runtime.commit_fact(old)
        with self.assertRaisesRegex(L.InnerLifeError, "stale/future"):
            self.runtime.commit_fact(self.receipt(e, verified_at_ms=self.now+1))
        self.assertEqual(self.count("inner_facts"), 0)


if __name__ == "__main__":
    unittest.main()
