"""Binary control envelope, not a transport or an authorization service.

Payload bytes are DATA, never executable authority. The trusted queue adapter
must authenticate callers, resolve numeric registry IDs and enforce live
lease/revision/replay policy before returning True from admit().
"""
from dataclasses import dataclass
from enum import IntEnum
from hashlib import sha256
import struct
from uuid import UUID

MAGIC, PROTOCOL, SCHEMA = b"NOXW", 1, 1
HEADER = struct.Struct("!4sBBHH16s16sQQII32sI")
ARTIFACT = struct.Struct("!HQ32s")
DEFAULT_LIMIT = 1 << 20  # Configurable parser budget, not a model context limit.


class Opcode(IntEnum):
    STOP = 1
    EXECUTE = 2
    RESULT = 3
    REVIEW = 4


class PayloadKind(IntEnum):
    EMPTY = 0
    DATA = 1
    ARTIFACT_REF = 2


class ArtifactKind(IntEnum):
    CODE = 1
    WEIGHTS = 2
    ADAPTER = 3
    EVIDENCE = 4
    MEMORY = 5


class WireError(ValueError):
    pass


@dataclass(frozen=True)
class Envelope:
    opcode: Opcode
    payload_kind: PayloadKind
    task_id: UUID
    operation_id: UUID
    lease_epoch: int
    expected_revision: int
    capability_id: int
    profile_id: int
    payload: bytes = b""


def require(ok, reason):
    if not ok:
        raise WireError(reason)


def uint(value, bits):
    return type(value) is int and 0 <= value < (1 << bits)


def artifact_ref(kind, registry_id, artifact_sha256):
    require(isinstance(kind, ArtifactKind) and uint(registry_id, 64) and registry_id > 0, "artifact type/id")
    require(type(artifact_sha256) is bytes and len(artifact_sha256) == 32, "artifact digest")
    return ARTIFACT.pack(kind, registry_id, artifact_sha256)


def parse_artifact_ref(payload):
    require(type(payload) is bytes and len(payload) == ARTIFACT.size, "artifact reference size")
    kind, registry_id, artifact_hash = ARTIFACT.unpack(payload)
    try:
        kind = ArtifactKind(kind)
    except ValueError as exc:
        raise WireError("unknown artifact type") from exc
    require(registry_id > 0, "artifact registry id")
    return kind, registry_id, artifact_hash


def checked(e, limit):
    require(uint(limit, 32), "payload limit")
    require(isinstance(e, Envelope), "envelope type")
    require(isinstance(e.opcode, Opcode) and isinstance(e.payload_kind, PayloadKind), "compiled enums required")
    require(all(isinstance(x, UUID) and x.int != 0 for x in (e.task_id, e.operation_id)), "nonzero UUIDs required")
    require(uint(e.lease_epoch, 64) and uint(e.expected_revision, 64), "epoch/revision range")
    require(uint(e.capability_id, 32) and uint(e.profile_id, 32), "registry id range")
    require(type(e.payload) is bytes and len(e.payload) <= limit, "payload type/limit")
    if e.payload_kind == PayloadKind.EMPTY:
        require(not e.payload, "EMPTY payload must be empty")
    if e.opcode == Opcode.STOP:
        require(e.payload_kind == PayloadKind.EMPTY, "STOP carries no data commands")
    if e.payload_kind == PayloadKind.ARTIFACT_REF:
        parse_artifact_ref(e.payload)
    return e


def encode(envelope, *, limit=DEFAULT_LIMIT):
    e = checked(envelope, limit)
    return HEADER.pack(MAGIC, PROTOCOL, SCHEMA, e.opcode, e.payload_kind,
                       e.task_id.bytes, e.operation_id.bytes, e.lease_epoch,
                       e.expected_revision, e.capability_id, e.profile_id,
                       sha256(e.payload).digest(), len(e.payload)) + e.payload


def decode(frame, *, limit=DEFAULT_LIMIT):
    require(uint(limit, 32), "payload limit")
    require(type(frame) is bytes and len(frame) >= HEADER.size, "truncated/nonbytes header")
    require(len(frame) <= HEADER.size + limit, "frame exceeds limit")
    magic, protocol, schema, op, kind, task, operation, epoch, revision, cap, profile, digest, size = HEADER.unpack_from(frame)
    require((magic, protocol, schema) == (MAGIC, PROTOCOL, SCHEMA), "unknown protocol/schema")
    require(size <= limit, "payload exceeds limit")
    require(len(frame) == HEADER.size + size, "truncated/trailing payload")
    try:
        opcode, payload_kind = Opcode(op), PayloadKind(kind)
    except ValueError as exc:
        raise WireError("unknown opcode/payload type") from exc
    payload = frame[HEADER.size:]
    require(sha256(payload).digest() == digest, "payload digest mismatch")
    return checked(Envelope(opcode, payload_kind, UUID(bytes=task), UUID(bytes=operation),
                            epoch, revision, cap, profile, payload), limit)


def dispatch(frame, *, admit, handlers, stop_handler, limit=DEFAULT_LIMIT):
    e = decode(frame, limit=limit)
    require(type(handlers) is dict and all(isinstance(k, Opcode) and k != Opcode.STOP
            and callable(v) for k, v in handlers.items()), "compiled handler map; STOP is reserved")
    handler = stop_handler if e.opcode == Opcode.STOP else handlers.get(e.opcode)
    require(callable(admit) and callable(handler), "admission/handler unavailable")
    require(admit(e) is True, "queue admission denied")
    return handler(e)
