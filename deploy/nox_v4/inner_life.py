"""Offline, numeric inner-life journal over the existing brain supervisor.

This module stores model *proposals*. It does not generate thoughts, run models,
train heads, establish consciousness, or stop GPU workers. Trusted application
code owns the Supervisor, database, producer/task/subject binding and verifier
key. Never expose those objects or methods as unrestricted model tools.

The six streams carry fixed numeric features and content-addressed references;
no prompt, natural-language route or executable payload is accepted here.
Signed evidence attests an external verifier's decision, not its accuracy.
"""
from dataclasses import dataclass
from enum import IntEnum
from hashlib import sha256
import hmac
from pathlib import Path
import struct
import sys
import time
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brain_supervisor as B
import core_wire as W


class Stream(IntEnum):
    THOUGHT = 1
    IMPRESSION = 2
    INTEREST = 3
    AFFECT = 4
    IMAGINATION = 5
    DREAM_REPLAY = 6


class Epistemic(IntEnum):
    UNVERIFIED = 1
    SIMULATED = 2
    FACT = 3  # Only the separate verified fact table can contain FACT.


class State(IntEnum):
    PROPOSED = 1
    CANCELLED = 2


class InnerLifeError(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise InnerLifeError(reason)


def ident(value):
    need(type(value) is UUID and value.int != 0, "nonzero UUID required")
    return value.bytes


def number(value, bits=63):
    need(W.uint(value, bits), "integer range; booleans/floats are not IDs")
    return value


@dataclass(frozen=True)
class Proposal:
    event_id: UUID
    task_id: UUID
    stream: Stream
    expected_epoch: int
    expected_revision: int
    observed_at_ms: int
    subject_id: int
    features: tuple = ()
    evidence_refs: tuple = ()
    parent_ids: tuple = ()

    def content(self, producer_id):
        need(type(self.stream) is Stream, "compiled numeric stream required")
        for value in (self.expected_epoch, self.expected_revision,
                      self.observed_at_ms, self.subject_id):
            number(value)
        number(producer_id, 32)
        need(producer_id > 0, "registered producer required")
        need(type(self.features) is tuple and len(self.features) <= 32,
             "bounded immutable numeric features required")
        need(all(type(v) is int and -32768 <= v <= 32767 for v in self.features),
             "feature range; no text, floats, NaN or booleans")
        need(type(self.evidence_refs) is tuple and len(self.evidence_refs) <= 8,
             "bounded immutable evidence references required")
        for ref in self.evidence_refs:
            try:
                kind, _, _ = W.parse_artifact_ref(ref)
            except W.WireError as exc:
                raise InnerLifeError("invalid content-addressed evidence reference") from exc
            need(kind in (W.ArtifactKind.EVIDENCE, W.ArtifactKind.MEMORY),
                 "only evidence/memory data references accepted")
        need(len(set(self.evidence_refs)) == len(self.evidence_refs), "duplicate evidence")
        need(type(self.parent_ids) is tuple and len(self.parent_ids) <= 8,
             "bounded immutable parent IDs required")
        parents = tuple(ident(v) for v in self.parent_ids)
        need(len(set(parents)) == len(parents), "duplicate parent")
        return (b"NOX/INNER/PROPOSAL/v1\0" + ident(self.event_id) + ident(self.task_id)
                + struct.pack("!BIQQQQBBB", self.stream, producer_id,
                              self.expected_epoch, self.expected_revision,
                              self.observed_at_ms, self.subject_id,
                              len(self.features), len(self.evidence_refs), len(parents))
                + struct.pack("!" + "h" * len(self.features), *self.features)
                + b"".join(self.evidence_refs) + b"".join(parents))


@dataclass(frozen=True)
class Event:
    event_id: UUID
    task_id: UUID
    subject_id: int
    stream: Stream
    epistemic: Epistemic
    state: State
    epoch: int
    revision: int
    observed_at_ms: int
    recorded_at_ms: int
    digest: bytes
    frame: bytes


@dataclass(frozen=True)
class Verification:
    task_id: UUID
    event_id: UUID
    epoch: int
    revision: int
    event_digest: bytes
    evidence_ref: bytes
    verifier_id: int
    verified_at_ms: int
    signature: bytes

    def content(self):
        for value in (self.epoch, self.revision, self.verified_at_ms):
            number(value)
        number(self.verifier_id, 32)
        need(self.verifier_id > 0 and B.hash32(self.event_digest), "verification identity")
        try:
            kind, _, _ = W.parse_artifact_ref(self.evidence_ref)
        except W.WireError as exc:
            raise InnerLifeError("verification evidence reference") from exc
        need(kind == W.ArtifactKind.EVIDENCE, "independent evidence artifact required")
        return (b"NOX/INNER/VERIFICATION/v1\0" + ident(self.task_id) + ident(self.event_id)
                + struct.pack("!QQIQ", self.epoch, self.revision,
                              self.verifier_id, self.verified_at_ms)
                + self.event_digest + self.evidence_ref)


@dataclass(frozen=True)
class Fact:
    event_id: UUID
    revision: int
    evidence_ref: bytes
    verification_digest: bytes
    epistemic: Epistemic = Epistemic.FACT


class InnerLifeRuntime:
    """One trusted task/producer binding; many instances can share one journal.

    Subject 0 denotes unpersonalized system state. Other IDs come from the
    caller's authorized identity registry. Subject IDs alone do not authenticate
    a person; this module prevents an already-bound caller changing that scope.
    """
    def __init__(self, supervisor, *, task_id, producer_id, subject_ids=(0,), clock=None):
        need(isinstance(supervisor, B.Supervisor), "existing Supervisor required")
        ident(task_id)
        number(producer_id, 32)
        need(producer_id > 0, "registered producer required")
        need(type(subject_ids) is tuple and 0 < len(subject_ids) <= 64,
             "trusted bounded subject scope required")
        for v in subject_ids:
            number(v)
        need(len(set(subject_ids)) == len(subject_ids), "duplicate subject scope")
        need(clock is None or callable(clock), "trusted clock required")
        self.s = supervisor
        self.task_id, self.producer_id = task_id, producer_id
        self.subject_ids = subject_ids
        self.clock = clock or (lambda: time.time_ns() // 1_000_000)
        self.s.db.executescript("""
          CREATE TABLE IF NOT EXISTS inner_heads (
            task BLOB, stream INTEGER, revision INTEGER, PRIMARY KEY(task, stream));
          CREATE TABLE IF NOT EXISTS inner_events (
            id BLOB PRIMARY KEY, task BLOB, subject INTEGER, stream INTEGER,
            epistemic INTEGER, state INTEGER, epoch INTEGER, revision INTEGER,
            observed INTEGER, recorded INTEGER, digest BLOB, frame BLOB,
            parents BLOB, evidence BLOB, depth INTEGER);
          CREATE UNIQUE INDEX IF NOT EXISTS inner_stream_revision
            ON inner_events(task, stream, revision);
          CREATE TABLE IF NOT EXISTS inner_facts (
            event BLOB PRIMARY KEY, revision INTEGER, evidence BLOB, receipt BLOB);
          CREATE TABLE IF NOT EXISTS inner_cancels (
            id BLOB PRIMARY KEY, target BLOB, epoch INTEGER);
        """)

    def _time(self):
        return number(self.clock())

    def _scope(self, row):
        need(row is not None, "unknown event")
        need(row["task"] == self.task_id.bytes and row["subject"] in self.subject_ids,
             "event outside task/subject scope")
        return row

    def _row(self, event_id):
        return self._scope(self.s.db.execute(
            "SELECT * FROM inner_events WHERE id=?", (ident(event_id),)).fetchone())

    @staticmethod
    def _event(row):
        return Event(UUID(bytes=row["id"]), UUID(bytes=row["task"]), row["subject"],
                     Stream(row["stream"]), Epistemic(row["epistemic"]), State(row["state"]),
                     row["epoch"], row["revision"], row["observed"], row["recorded"],
                     row["digest"], row["frame"])

    def get(self, event_id):
        return self._event(self._row(event_id))

    def revision(self, stream):
        need(type(stream) is Stream, "compiled stream required")
        row = self.s.db.execute("SELECT revision FROM inner_heads WHERE task=? AND stream=?",
                                (self.task_id.bytes, stream)).fetchone()
        return row[0] if row else 0

    def _ancestors(self, parent_ids, subject_id):
        pending, seen, out = list(parent_ids), set(), []
        while pending:
            parent = pending.pop()
            if parent in seen:
                continue
            seen.add(parent)
            need(len(seen) <= 256, "ancestry budget exceeded")
            row = self._row(parent)
            need(row["subject"] in (0, subject_id), "cross-identity parent")
            need(row["state"] == State.PROPOSED, "cancelled ancestor")
            out.append(row)
            raw = row["parents"]
            pending.extend(UUID(bytes=raw[i:i+16]) for i in range(0, len(raw), 16))
        return out

    def _running(self, expected_epoch):
        mode, epoch = self.s.state()
        need(mode == B.Mode.RUNNING and epoch == expected_epoch, "STOP or stale epoch")

    def propose(self, proposal):
        need(type(proposal) is Proposal, "typed proposal required")
        frame = proposal.content(self.producer_id)
        need(proposal.task_id == self.task_id and proposal.subject_id in self.subject_ids,
             "proposal outside task/subject scope")
        now = self._time()
        need(proposal.observed_at_ms <= now, "future observation time")
        with self.s.transaction():
            old = self.s.db.execute("SELECT * FROM inner_events WHERE id=?",
                                    (proposal.event_id.bytes,)).fetchone()
            if old:
                self._scope(old)
                need(old["frame"] == frame, "event ID conflict")
                return self._event(old)  # Read-only replay, including while STOPped.
            self._running(proposal.expected_epoch)
            need(self.revision(proposal.stream) == proposal.expected_revision, "stale stream revision")
            need(proposal.expected_revision < (1 << 63) - 1, "revision exhausted")
            ancestors = self._ancestors(proposal.parent_ids, proposal.subject_id)
            depth = 1 + max((row["depth"] for row in ancestors), default=0)
            need(depth <= 32, "ancestry depth exceeded")
            simulated = (proposal.stream in (Stream.IMAGINATION, Stream.DREAM_REPLAY)
                         or any(row["epistemic"] == Epistemic.SIMULATED for row in ancestors))
            epistemic = Epistemic.SIMULATED if simulated else Epistemic.UNVERIFIED
            revision = proposal.expected_revision + 1
            self.s.db.execute("INSERT INTO inner_events VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (proposal.event_id.bytes, proposal.task_id.bytes, proposal.subject_id,
                 proposal.stream, epistemic, State.PROPOSED, proposal.expected_epoch,
                 revision, proposal.observed_at_ms, now, sha256(frame).digest(), frame,
                 b"".join(v.bytes for v in proposal.parent_ids),
                 b"".join(proposal.evidence_refs), depth))
            self.s.db.execute("INSERT INTO inner_heads VALUES(?,?,?) ON CONFLICT(task,stream) "
                              "DO UPDATE SET revision=excluded.revision",
                              (proposal.task_id.bytes, proposal.stream, revision))
            return self.get(proposal.event_id)

    def cancel(self, event_id, command_id, *, expected_epoch):
        number(expected_epoch)
        ident(event_id)
        ident(command_id)
        with self.s.transaction():
            row = self._row(event_id)
            old = self.s.db.execute("SELECT * FROM inner_cancels WHERE id=?",
                                    (command_id.bytes,)).fetchone()
            if old:
                need(old["target"] == event_id.bytes and old["epoch"] == expected_epoch,
                     "cancel command conflict")
                return self._event(row)
            need(self.s.state()[1] == expected_epoch, "stale cancellation epoch")
            need(not self.s.db.execute("SELECT 1 FROM inner_facts WHERE event=?",
                                      (event_id.bytes,)).fetchone(),
                 "verified facts require a separate correction workflow")
            need(not self._accepted_descendant(event_id),
                 "ancestor of a verified fact requires a separate correction workflow")
            self.s.db.execute("UPDATE inner_events SET state=? WHERE id=?",
                              (State.CANCELLED, event_id.bytes))
            self.s.db.execute("INSERT INTO inner_cancels VALUES(?,?,?)",
                              (command_id.bytes, event_id.bytes, expected_epoch))
            return self.get(event_id)

    def _accepted_descendant(self, event_id):
        # Called under the same write transaction as cancellation. Inspect
        # lineage metadata across this task, including narrower subject scopes:
        # a shared system ancestor can support a private person's observation.
        # Do not expose or materialize the descendant's content to the caller.
        facts = self.s.db.execute("SELECT e.parents FROM inner_events e "
                                 "JOIN inner_facts f ON f.event=e.id WHERE e.task=?",
                                 (self.task_id.bytes,))
        for fact in facts:
            raw, seen = fact["parents"], set()
            pending = [raw[i:i+16] for i in range(0, len(raw), 16)]
            while pending:
                parent = pending.pop()
                if parent == event_id.bytes:
                    return True
                if parent in seen:
                    continue
                seen.add(parent)
                row = self.s.db.execute("SELECT parents FROM inner_events WHERE id=? AND task=?",
                                        (parent, self.task_id.bytes)).fetchone()
                need(row is not None, "broken accepted ancestry requires correction")
                raw = row["parents"]
                pending.extend(raw[i:i+16] for i in range(0, len(raw), 16))
        return False

    def commit_fact(self, receipt):
        need(type(receipt) is Verification, "trusted verification receipt required")
        raw = receipt.content()
        need(B.hash32(receipt.signature) and hmac.compare_digest(receipt.signature,
             hmac.new(self.s.key, raw, sha256).digest()), "untrusted evidence receipt")
        need(receipt.task_id == self.task_id, "verification task mismatch")
        receipt_hash = sha256(raw + receipt.signature).digest()
        with self.s.transaction():
            row = self._row(receipt.event_id)
            old = self.s.db.execute("SELECT * FROM inner_facts WHERE event=?",
                                    (receipt.event_id.bytes,)).fetchone()
            if old:
                need(old["receipt"] == receipt_hash, "fact receipt conflict")
                return Fact(receipt.event_id, old["revision"], old["evidence"], old["receipt"])
            self._running(receipt.epoch)
            need(row["epoch"] == receipt.epoch and row["revision"] == receipt.revision
                 and row["digest"] == receipt.event_digest, "verification version mismatch")
            need(row["stream"] == Stream.IMPRESSION and row["epistemic"] == Epistemic.UNVERIFIED,
                 "only independently observed impressions may become facts; simulation cannot")
            need(row["state"] == State.PROPOSED, "cancelled observation")
            now = self._time()
            need(row["recorded"] <= receipt.verified_at_ms <= now
                 and now - receipt.verified_at_ms <= 60_000, "stale/future verification")
            refs = row["evidence"]
            need(receipt.evidence_ref in [refs[i:i+W.ARTIFACT.size]
                 for i in range(0, len(refs), W.ARTIFACT.size)], "unbound verification evidence")
            raw_parents = row["parents"]
            ancestors = self._ancestors(tuple(UUID(bytes=raw_parents[i:i+16])
                                       for i in range(0, len(raw_parents), 16)), row["subject"])
            need(not any(a["epistemic"] == Epistemic.SIMULATED for a in ancestors),
                 "simulation ancestry cannot be laundered into facts")
            self.s.db.execute("INSERT INTO inner_facts VALUES(?,?,?,?)",
                              (receipt.event_id.bytes, receipt.revision,
                               receipt.evidence_ref, receipt_hash))
            return Fact(receipt.event_id, receipt.revision, receipt.evidence_ref, receipt_hash)

    def history(self, stream, *, after_revision=0, limit=100):
        need(type(stream) is Stream, "compiled stream required")
        number(after_revision)
        number(limit, 16)
        need(0 < limit <= 1000, "history page limit")
        slots = ",".join("?" for _ in self.subject_ids)
        rows = self.s.db.execute(
            "SELECT * FROM inner_events WHERE task=? AND stream=? AND revision>? "
            f"AND subject IN ({slots}) ORDER BY revision LIMIT ?",
            (self.task_id.bytes, stream, after_revision, *self.subject_ids, limit)).fetchall()
        return tuple(self._event(row) for row in rows)
