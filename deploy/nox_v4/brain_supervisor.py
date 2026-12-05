"""Durable numeric intent producer for the existing queue; no scheduler/executor.

Trusted controller only: protect DB, verifier key and queue adapter from models.
Signed profiles attest compatibility/measurements; signatures do not establish
OS isolation. STOP fences intents here; stopping actual workers belongs to the
existing queue. Strict modes never fall back to legacy text control.
"""
from contextlib import contextmanager
from dataclasses import dataclass
from enum import IntEnum
from hashlib import sha256
import hmac
from pathlib import Path
import sqlite3
import struct
import sys
import time
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core_wire as W
import taskpacket as T
import self_evolution as E


class Mode(IntEnum):
    STOP_PAUSED = 0
    RUNNING = 1


class JobKind(IntEnum):
    SELF_CODE = 1
    DISTILL = 2
    EVAL = 3


class ExecutionMode(IntEnum):
    STRICT_NATIVE = 1
    STRICT_TENSOR = 2
    LEGACY_TEXT_CONTROL = 3  # Recognized only to reject it explicitly.


class ArtifactRole(IntEnum):
    RECIPE = 1
    CODE = 2
    WEIGHTS = 3
    EVAL_SUITE = 4


class Phase(IntEnum):
    PREPARED = 1
    EMITTED = 2
    YIELDED = 3


class SupervisorError(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise SupervisorError(reason)


def hash32(value):
    return type(value) is bytes and len(value) == 32


def uid(value):
    need(isinstance(value, UUID) and value.int != 0, "nonzero UUID required")
    return value.bytes


def bundle(artifacts, kind):
    need(type(artifacts) is tuple and artifacts, "immutable artifact tuple required")
    roles, out = set(), bytearray()
    for item in artifacts:
        need(type(item) is tuple and len(item) == 2, "typed artifact pair required")
        role, ref = item
        need(isinstance(role, ArtifactRole) and role not in roles, "artifact role")
        artifact_kind, _, _ = W.parse_artifact_ref(ref)
        allowed = {ArtifactRole.RECIPE: {W.ArtifactKind.CODE}, ArtifactRole.CODE: {W.ArtifactKind.CODE},
                   ArtifactRole.WEIGHTS: {W.ArtifactKind.WEIGHTS, W.ArtifactKind.ADAPTER},
                   ArtifactRole.EVAL_SUITE: {W.ArtifactKind.CODE, W.ArtifactKind.EVIDENCE}}
        need(artifact_kind in allowed[role], "artifact role/type mismatch")
        roles.add(role)
        out.extend(struct.pack("!B", role) + ref)
    required = {ArtifactRole.RECIPE, ArtifactRole.CODE, ArtifactRole.EVAL_SUITE}
    if kind == JobKind.DISTILL:
        required.add(ArtifactRole.WEIGHTS)
    need(required <= roles, "recipe/code/evaluation/weights coverage")
    return bytes(out)


@dataclass(frozen=True)
class RuntimeProfile:
    profile_id: int
    capability_id: int
    mode: ExecutionMode
    kind: JobKind
    peak_ram_bytes: int
    peak_vram_bytes: int
    threads: int
    valid_until_ms: int
    runtime_digest: bytes
    artifacts_digest: bytes
    signature: bytes

    def content(self):
        need(isinstance(self.mode, ExecutionMode) and self.mode != ExecutionMode.LEGACY_TEXT_CONTROL
             and isinstance(self.kind, JobKind), "strict compiled execution mode required")
        for value, bits in [(self.profile_id, 32), (self.capability_id, 32), (self.peak_ram_bytes, 64),
                            (self.peak_vram_bytes, 64), (self.threads, 32), (self.valid_until_ms, 64)]:
            need(W.uint(value, bits), "profile numeric range")
        need(self.threads > 0 and hash32(self.runtime_digest) and hash32(self.artifacts_digest), "profile identity")
        return struct.pack("!IIBBQQIQ32s32s", self.profile_id, self.capability_id, self.mode, self.kind,
                           self.peak_ram_bytes, self.peak_vram_bytes, self.threads, self.valid_until_ms,
                           self.runtime_digest, self.artifacts_digest)


@dataclass(frozen=True)
class Telemetry:
    observed_at_ms: int
    ram_available_bytes: int
    vram_available_bytes: int
    threads_available: int
    runtime_digest: bytes
    gpu_idle: bool
    interactive_boost: bool
    healthy: bool


@dataclass(frozen=True)
class Budget:
    reserve_ram_bytes: int
    reserve_vram_bytes: int
    reserve_threads: int
    max_age_ms: int


def admission(profile, telemetry, budget, now_ms, key):
    need(isinstance(profile, RuntimeProfile) and isinstance(telemetry, Telemetry)
         and isinstance(budget, Budget), "typed admission inputs required")
    raw = profile.content()
    need(hash32(profile.signature) and hmac.compare_digest(profile.signature,
         hmac.new(key, b"NOX/BRAIN/PROFILE/v1\0" + raw, sha256).digest()), "untrusted compatibility profile")
    for value in [now_ms, telemetry.observed_at_ms, telemetry.ram_available_bytes, telemetry.vram_available_bytes,
                  telemetry.threads_available, budget.reserve_ram_bytes, budget.reserve_vram_bytes,
                  budget.reserve_threads, budget.max_age_ms]:
        need(W.uint(value, 64), "telemetry/budget numeric range")
    need(budget.max_age_ms > 0 and 0 <= now_ms - telemetry.observed_at_ms <= budget.max_age_ms
         and now_ms <= profile.valid_until_ms, "stale telemetry/profile")
    need(telemetry.runtime_digest == profile.runtime_digest, "runtime/profile mismatch")
    need(all(type(v) is bool for v in [telemetry.gpu_idle, telemetry.interactive_boost, telemetry.healthy])
         and telemetry.healthy, "unknown/unhealthy runtime")
    need(telemetry.ram_available_bytes >= profile.peak_ram_bytes + budget.reserve_ram_bytes
         and telemetry.vram_available_bytes >= profile.peak_vram_bytes + budget.reserve_vram_bytes
         and telemetry.threads_available >= profile.threads + budget.reserve_threads, "resource reserve")
    if profile.kind == JobKind.DISTILL:
        need(telemetry.gpu_idle and not telemetry.interactive_boost, "distillation requires available background GPU")
    return sha256(raw).digest()


@dataclass(frozen=True)
class WorkIntent:
    frame: bytes
    digest: bytes


@dataclass(frozen=True)
class QueueReceipt:
    operation_id: UUID
    epoch: int
    revision: int
    intent_digest: bytes


@dataclass(frozen=True)
class CheckpointReceipt:
    operation_id: UUID
    epoch: int
    revision: int
    intent_digest: bytes
    artifact_ref: bytes
    quiescent: bool
    signature: bytes

    def content(self):
        need(W.uint(self.epoch, 64) and W.uint(self.revision, 64) and hash32(self.intent_digest)
             and self.quiescent is True, "checkpoint identity/quiescence")
        W.parse_artifact_ref(self.artifact_ref)
        return uid(self.operation_id) + struct.pack("!QQ", self.epoch, self.revision) + self.intent_digest + self.artifact_ref


class Supervisor:
    def __init__(self, path, *, verifier_key):
        need(type(verifier_key) is bytes and len(verifier_key) >= 32, "trusted verifier key required")
        self.key = verifier_key
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS control (id INTEGER PRIMARY KEY, mode INTEGER, epoch INTEGER);
          INSERT OR IGNORE INTO control VALUES(1,0,0);
          CREATE TABLE IF NOT EXISTS commands (id BLOB PRIMARY KEY, mode INTEGER, expected INTEGER, epoch INTEGER, recorded_at_ms INTEGER);
          CREATE TABLE IF NOT EXISTS intents (id BLOB PRIMARY KEY, packet_id TEXT, profile BLOB, base BLOB,
            frame BLOB, phase INTEGER, checkpoint BLOB, checkpoint_receipt BLOB, recorded_at_ms INTEGER);
        """)

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def state(self):
        row = self.db.execute("SELECT mode,epoch FROM control WHERE id=1").fetchone()
        return Mode(row["mode"]), row["epoch"]

    def owner_mode(self, mode, event_id, *, expected_epoch=None):
        need(isinstance(mode, Mode), "numeric owner mode required")
        need(expected_epoch is None or W.uint(expected_epoch, 63), "control epoch range")
        if mode == Mode.RUNNING:
            need(W.uint(expected_epoch, 63), "RUNNING requires current control epoch")
        with self.transaction():
            old = self.db.execute("SELECT * FROM commands WHERE id=?", (uid(event_id),)).fetchone()
            if old:
                need(old["mode"] == mode and old["expected"] == expected_epoch, "owner event conflict")
                return Mode(old["mode"]), old["epoch"]  # historical replay, no new mode change
            _, epoch = self.state()
            need(mode == Mode.STOP_PAUSED or epoch == expected_epoch, "stale owner resume")
            self.db.execute("UPDATE control SET mode=?,epoch=? WHERE id=1", (mode, epoch + 1))
            self.db.execute("INSERT INTO commands VALUES(?,?,?,?,?)", (uid(event_id), mode, expected_epoch, epoch + 1, time.time_ns() // 1000000))
            return mode, epoch + 1

    def row(self, operation_id):
        row = self.db.execute("SELECT * FROM intents WHERE id=?", (uid(operation_id),)).fetchone()
        need(row is not None, "unknown operation")
        return row

    def packet(self, packets, packet_id):
        need(isinstance(packets, T.Store), "existing TaskPacket store required")
        p = packets.get(packet_id)
        need(p and packets.verify(packet_id) and not T.validate_packet(p)
             and packets.issue(p["sheet_id"])["packet_id"] == packet_id, "inactive/corrupt TaskPacket")
        return bytes.fromhex(p["content_hash"])

    def prepare(self, *, task_id, operation_id, packet_id, packets, profile, artifacts):
        need(isinstance(profile, RuntimeProfile), "typed profile required")
        raw = profile.content()
        refs = bundle(artifacts, profile.kind)
        need(sha256(refs).digest() == profile.artifacts_digest, "artifact set drift")
        packet_hash = self.packet(packets, packet_id)
        payload = struct.pack("!BBH", profile.kind, profile.mode, len(artifacts)) + packet_hash + sha256(raw).digest() + refs + b"\x00"
        with self.transaction():
            mode, epoch = self.state()
            need(mode == Mode.RUNNING, "owner STOP is durable")
            frame = W.encode(W.Envelope(W.Opcode.EXECUTE, W.PayloadKind.DATA, task_id, operation_id,
                epoch, 0, profile.capability_id, profile.profile_id, payload))
            old = self.db.execute("SELECT * FROM intents WHERE id=?", (uid(operation_id),)).fetchone()
            if old:
                original = W.decode(old["base"])
                need(original.task_id == task_id and original.payload == payload, "immutable operation conflict")
                return WorkIntent(old["frame"], sha256(old["frame"]).digest())
            self.db.execute("INSERT INTO intents VALUES(?,?,?,?,?,?,NULL,NULL,?)",
                (uid(operation_id), packet_id, sha256(raw).digest(), frame, frame, Phase.PREPARED, time.time_ns() // 1000000))
            return WorkIntent(frame, sha256(frame).digest())

    def current(self, intent):
        e = W.decode(intent.frame)
        mode, epoch = self.state()
        row = self.row(e.operation_id)
        return mode == Mode.RUNNING and e.lease_epoch == epoch and row["frame"] == intent.frame

    def emit(self, operation_id, *, revision, profile, telemetry, budget, now_ms, packets, adapter):
        row = self.row(operation_id)
        intent = WorkIntent(row["frame"], sha256(row["frame"]).digest())
        e = W.decode(intent.frame)
        need(self.current(intent) and e.expected_revision == revision, "stale/stopped intent")
        need(admission(profile, telemetry, budget, now_ms, self.key) == row["profile"], "profile changed")
        need(self.packet(packets, row["packet_id"]) == e.payload[4:36], "TaskPacket changed")
        need(adapter.bind(e.task_id, e.payload[4:36], JobKind(e.payload[0]), ExecutionMode(e.payload[1])) is True,
             "queue task/packet/canon binding denied")
        if row["phase"] == Phase.EMITTED:
            return QueueReceipt(e.operation_id, e.lease_epoch, e.expected_revision, intent.digest)
        need(row["phase"] == Phase.PREPARED, "checkpoint must resume explicitly")
        receipt = adapter.emit(intent, self.current)  # Existing queue must atomically claim/deduplicate/fence.
        need(isinstance(receipt, QueueReceipt) and receipt == QueueReceipt(e.operation_id,
             e.lease_epoch, e.expected_revision, intent.digest), "queue acknowledgement mismatch/unknown")
        with self.transaction():
            need(self.current(intent), "late acknowledgement after STOP/resume")
            need(self.row(operation_id)["phase"] in (Phase.PREPARED, Phase.EMITTED), "acknowledgement overtaken by checkpoint")
            self.db.execute("UPDATE intents SET phase=? WHERE id=?", (Phase.EMITTED, uid(operation_id)))
        return receipt

    def checkpoint(self, receipt):
        need(isinstance(receipt, CheckpointReceipt), "typed checkpoint receipt")
        raw = receipt.content()
        need(hash32(receipt.signature) and hmac.compare_digest(receipt.signature,
             hmac.new(self.key, b"NOX/BRAIN/CHECKPOINT/v1\0" + raw, sha256).digest()), "checkpoint proof")
        with self.transaction():
            row = self.row(receipt.operation_id)
            e = W.decode(row["frame"])
            need((e.lease_epoch, e.expected_revision, sha256(row["frame"]).digest()) ==
                 (receipt.epoch, receipt.revision, receipt.intent_digest), "stale checkpoint writer")
            if row["phase"] == Phase.YIELDED:
                need(row["checkpoint_receipt"] == sha256(raw).digest(), "checkpoint replay conflict")
                return
            need(row["phase"] == Phase.EMITTED, "unconfirmed work cannot checkpoint")
            self.db.execute("UPDATE intents SET phase=?,checkpoint=?,checkpoint_receipt=? WHERE id=?",
                (Phase.YIELDED, receipt.artifact_ref, sha256(raw).digest(), uid(receipt.operation_id)))

    def resume(self, operation_id, *, expected_revision):
        with self.transaction():
            mode, epoch = self.state()
            row = self.row(operation_id)
            e = W.decode(row["frame"])
            need(W.uint(expected_revision, 64), "resume revision range")
            if (mode == Mode.RUNNING and e.lease_epoch == epoch and e.expected_revision == expected_revision + 1
                    and row["phase"] in (Phase.PREPARED, Phase.EMITTED) and row["checkpoint"] is not None):
                return WorkIntent(row["frame"], sha256(row["frame"]).digest())
            need(mode == Mode.RUNNING and e.expected_revision == expected_revision
                 and row["phase"] == Phase.YIELDED, "resume requires current revision and proven checkpoint")
            base = W.decode(row["base"])
            frame = W.encode(W.Envelope(base.opcode, base.payload_kind, e.task_id, e.operation_id,
                epoch, e.expected_revision + 1, e.capability_id, e.profile_id, base.payload[:-1] + b"\x01" + row["checkpoint"]))
            self.db.execute("UPDATE intents SET frame=?,phase=? WHERE id=?", (frame, Phase.PREPARED, uid(operation_id)))
            return WorkIntent(frame, sha256(frame).digest())  # emit must recheck fresh admission before queueing


def retirement_plan(store, evolution_id, manifest_digest):
    need(isinstance(store, E.Store) and hash32(manifest_digest), "trusted evolution store/reference required")
    snapshot = store.get(evolution_id)
    need(snapshot["state"] == "RETIREMENT_ELIGIBLE" and bytes.fromhex(snapshot["manifest_sha256"]) == manifest_digest,
         "accepted teacher-off/cold/recovery/dependency evidence required")
    m = snapshot["manifest"]
    return tuple(bytes.fromhex(value) for value in [snapshot["manifest_sha256"], m["teacher"]["sha256"],
        m["candidate"]["sha256"], m["retirement"]["restore_sha256"], E.digest(m["retirement"]["source_files"])])
