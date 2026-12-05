"""Synthetic offline controller tests; no real queue/model/GPU is invoked."""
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
import taskpacket as T
import test_self_evolution as F

KEY = b"synthetic-controller-verifier-key-only-for-tests"


def ident(i):
    return UUID(int=i)


class Adapter:
    def __init__(self):
        self.allow, self.seen, self.calls, self.hook = True, {}, [], None

    def bind(self, task, packet, kind, mode):
        return self.allow and mode != B.ExecutionMode.LEGACY_TEXT_CONTROL

    def emit(self, intent, fence):
        if not fence(intent):
            raise B.SupervisorError("fixture queue fence denied")
        e = W.decode(intent.frame)
        key = (e.operation_id, e.lease_epoch, e.expected_revision)
        self.calls.append(key)
        receipt = self.seen.setdefault(key, B.QueueReceipt(*key, intent.digest))
        if self.hook:
            self.hook()
        return receipt


class BrainSupervisorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.path = str(self.root / "brain.sqlite")
        self.s = B.Supervisor(self.path, verifier_key=KEY)
        self.packets = T.Store(str(self.root / "packets"))
        self.packet = T.build_packet(sheet_id="fixture", canon_id="fixture", file_id="fixture",
            export_sha256="a" * 64, repo="fixture/repo", base_commit="1" * 40, files=[],
            expected_action="implement", allowed_tools=["fixture"], acceptance_ids=["test"], constraints=[], desc="data only")
        self.packets.import_packet(self.packet)
        self.artifacts = tuple((role, W.artifact_ref(W.ArtifactKind.CODE if role != B.ArtifactRole.WEIGHTS
              else W.ArtifactKind.WEIGHTS, int(role), sha256(bytes([role])).digest())) for role in B.ArtifactRole)
        self.profile = B.RuntimeProfile(5, 6, B.ExecutionMode.STRICT_TENSOR, B.JobKind.DISTILL,
            100, 100, 2, 2000, b"r" * 32, sha256(B.bundle(self.artifacts, B.JobKind.DISTILL)).digest(), b"")
        self.profile = self.signed(self.profile)
        self.telemetry = B.Telemetry(1000, 1000, 1000, 8, b"r" * 32, True, False, True)
        self.budget = B.Budget(100, 100, 2, 100)
        self.adapter = Adapter()
        self.s.owner_mode(B.Mode.RUNNING, ident(100), expected_epoch=0)

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def signed(self, p):
        return replace(p, signature=hmac.new(KEY, b"NOX/BRAIN/PROFILE/v1\0" + p.content(), sha256).digest())

    def prepare(self):
        return self.s.prepare(task_id=ident(1), operation_id=ident(2), packet_id=self.packet["packet_id"],
            packets=self.packets, profile=self.profile, artifacts=self.artifacts)

    def emit(self, revision=0, **kw):
        args = dict(revision=revision, profile=self.profile, telemetry=self.telemetry, budget=self.budget,
                    now_ms=1010, packets=self.packets, adapter=self.adapter)
        args.update(kw)
        return self.s.emit(ident(2), **args)

    def checkpoint(self):
        frame = self.s.row(ident(2))["frame"]
        e = W.decode(frame)
        r = B.CheckpointReceipt(ident(2), e.lease_epoch, e.expected_revision, sha256(frame).digest(),
            W.artifact_ref(W.ArtifactKind.WEIGHTS, 99, b"c" * 32), True, b"")
        return replace(r, signature=hmac.new(KEY, b"NOX/BRAIN/CHECKPOINT/v1\0" + r.content(), sha256).digest())

    def test_numeric_intent_no_prompt_and_emit_idempotency(self):
        intent = self.prepare()
        self.assertEqual(self.prepare(), intent)
        self.assertNotIn(b"data only", intent.frame)
        e = W.decode(intent.frame)
        self.assertEqual(e.payload[:2], bytes([B.JobKind.DISTILL, B.ExecutionMode.STRICT_TENSOR]))
        a = self.emit()
        self.assertEqual(self.emit(), a)
        self.assertEqual(len(self.adapter.calls), 1)
        self.assertFalse((self.root / "queue.jsonl").exists())

    def test_stop_survives_restart_and_old_resume_command_cannot_unpause(self):
        self.prepare()
        self.s.owner_mode(B.Mode.STOP_PAUSED, ident(101))
        self.s.close()
        self.s = B.Supervisor(self.path, verifier_key=KEY)
        self.assertEqual(self.s.state(), (B.Mode.STOP_PAUSED, 2))
        with self.assertRaises(B.SupervisorError):
            self.emit()
        self.s.owner_mode(B.Mode.RUNNING, ident(100), expected_epoch=0)  # historical replay only
        self.assertEqual(self.s.state()[0], B.Mode.STOP_PAUSED)
        with self.assertRaises(B.SupervisorError):
            self.s.owner_mode(B.Mode.RUNNING, ident(102), expected_epoch=0)
        self.assertEqual(self.adapter.calls, [])

    def test_stop_during_queue_ack_is_fenced(self):
        self.prepare()
        self.adapter.hook = lambda: self.s.owner_mode(B.Mode.STOP_PAUSED, ident(101))
        with self.assertRaisesRegex(B.SupervisorError, "late acknowledgement"):
            self.emit()
        self.assertEqual(self.s.row(ident(2))["phase"], B.Phase.PREPARED)
        self.assertEqual(self.s.state()[0], B.Mode.STOP_PAUSED)

    def test_delayed_ack_cannot_overwrite_a_newer_checkpoint(self):
        self.prepare()
        def finish_retry_then_yield():
            self.adapter.hook = None
            self.emit()
            self.s.checkpoint(self.checkpoint())
        self.adapter.hook = finish_retry_then_yield
        with self.assertRaisesRegex(B.SupervisorError, "overtaken by checkpoint"):
            self.emit()
        self.assertEqual(self.s.row(ident(2))["phase"], B.Phase.YIELDED)
        self.assertEqual(len(self.adapter.seen), 1)

    def test_signed_checkpoint_yield_restart_resume_and_late_writer(self):
        self.prepare()
        self.emit()
        old = self.checkpoint()
        self.s.owner_mode(B.Mode.STOP_PAUSED, ident(101))
        self.s.checkpoint(old)  # late observation may preserve a checkpoint, never unpause
        self.s.checkpoint(old)
        self.s.close()
        self.s = B.Supervisor(self.path, verifier_key=KEY)
        with self.assertRaises(B.SupervisorError):
            self.s.resume(ident(2), expected_revision=0)
        self.s.owner_mode(B.Mode.RUNNING, ident(102), expected_epoch=2)
        resumed = self.s.resume(ident(2), expected_revision=0)
        self.assertEqual(self.s.resume(ident(2), expected_revision=0), resumed)
        self.assertEqual(W.decode(resumed.frame).expected_revision, 1)
        with self.assertRaises(B.SupervisorError):
            self.s.checkpoint(old)
        with self.assertRaises(B.SupervisorError):
            self.emit(0)
        self.emit(1)
        self.assertEqual(len(self.adapter.seen), 2)

    def test_unproven_or_nonquiescent_checkpoint_cannot_resume(self):
        self.prepare()
        with self.assertRaises(B.SupervisorError):
            self.s.resume(ident(2), expected_revision=0)
        self.emit()
        r = self.checkpoint()
        for bad in [replace(r, signature=b"x" * 32), replace(r, quiescent=False), replace(r, intent_digest=b"x" * 32)]:
            with self.assertRaises(B.SupervisorError):
                self.s.checkpoint(bad)

    def test_hard_admission_rejects_stale_incompatible_pressure_and_idle_violation(self):
        self.prepare()
        cases = [replace(self.telemetry, observed_at_ms=1), replace(self.telemetry, observed_at_ms=1100),
                 replace(self.telemetry, runtime_digest=b"x" * 32), replace(self.telemetry, ram_available_bytes=199),
                 replace(self.telemetry, vram_available_bytes=199), replace(self.telemetry, threads_available=3),
                 replace(self.telemetry, gpu_idle=False), replace(self.telemetry, interactive_boost=True),
                 replace(self.telemetry, healthy=False), replace(self.telemetry, ram_available_bytes=float("nan"))]
        for telemetry in cases:
            with self.subTest(telemetry=telemetry):
                with self.assertRaises(B.SupervisorError):
                    self.emit(telemetry=telemetry)
        for profile in [replace(self.profile, signature=b"x" * 32), self.signed(replace(self.profile, valid_until_ms=1))]:
            with self.assertRaises(B.SupervisorError):
                self.emit(profile=profile)
        self.assertEqual(self.adapter.calls, [])

    def test_legacy_mode_artifact_drift_packet_drift_and_queue_binding_block(self):
        with self.assertRaises(B.SupervisorError):
            replace(self.profile, mode=B.ExecutionMode.LEGACY_TEXT_CONTROL).content()
        with self.assertRaises(B.SupervisorError):
            self.s.prepare(task_id=ident(1), operation_id=ident(2), packet_id=self.packet["packet_id"],
                packets=self.packets, profile=self.profile, artifacts=self.artifacts[:-1])
        self.prepare()
        self.adapter.allow = False
        with self.assertRaises(B.SupervisorError):
            self.emit()
        self.adapter.allow = True
        self.packets._set_active("fixture", "missing")
        with self.assertRaises((B.SupervisorError, T.PacketError)):
            self.emit()
        self.assertEqual(self.adapter.calls, [])

    def test_retirement_plan_reuses_complete_evolution_gate_and_is_read_only(self):
        f = F.ContractTests("test_complete_pipeline_is_evidence_only_and_survives_reopen")
        f.setUp()
        try:
            digest = bytes.fromhex(f.store.get("e1")["manifest_sha256"])
            for advance in [lambda: None, f.accept, lambda: f.move("activate", 2, f.runtime())]:
                advance()
                with self.assertRaises(B.SupervisorError):
                    B.retirement_plan(f.store, "e1", digest)
            f.move("retire", 3, f.retirement())
            before = f.store.get("e1")
            plan = B.retirement_plan(f.store, "e1", digest)
            self.assertEqual(len(plan), 5)
            self.assertTrue(all(B.hash32(x) for x in plan))
            self.assertEqual(f.store.get("e1"), before)
            with self.assertRaises(B.SupervisorError):
                B.retirement_plan(f.store, "e1", b"x" * 32)
        finally:
            f.tearDown()


if __name__ == "__main__":
    unittest.main()
