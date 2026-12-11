"""Offline binary protocol tests. Admission callbacks are fixtures, not a queue."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import struct
import sys
import unittest
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core_wire as W


class CoreWireTests(unittest.TestCase):
    def setUp(self):
        self.e = W.Envelope(W.Opcode.EXECUTE, W.PayloadKind.DATA,
            UUID("00000000-0000-0000-0000-000000000001"),
            UUID("00000000-0000-0000-0000-000000000002"), 7, 9, 11, 13, b"data")

    def altered_header(self, frame, field, value):
        values = list(W.HEADER.unpack_from(frame))
        values[field] = value
        return W.HEADER.pack(*values) + frame[W.HEADER.size:]

    def test_roundtrip_fixed_network_order_and_numeric_fields(self):
        frame = W.encode(self.e)
        self.assertEqual(W.HEADER.size, 102)
        self.assertEqual(frame[:10], b"NOXW\x01\x01\x00\x02\x00\x01")
        self.assertEqual(frame[42:50], (7).to_bytes(8, "big"))
        self.assertEqual(W.decode(frame), self.e)
        limits = replace(self.e, lease_epoch=(1 << 64) - 1, expected_revision=0,
                         capability_id=(1 << 32) - 1, profile_id=0)
        self.assertEqual(W.decode(W.encode(limits)), limits)

    def test_typed_artifact_reference_roundtrip_and_shape(self):
        digest = sha256(b"artifact fixture").digest()
        payload = W.artifact_ref(W.ArtifactKind.CODE, 42, digest)
        self.assertEqual(len(payload), 42)
        e = replace(self.e, payload_kind=W.PayloadKind.ARTIFACT_REF, payload=payload)
        decoded = W.decode(W.encode(e))
        self.assertEqual(W.parse_artifact_ref(decoded.payload), (W.ArtifactKind.CODE, 42, digest))
        for bad in [payload[:-1], payload + b"x", W.ARTIFACT.pack(999, 42, digest),
                    W.ARTIFACT.pack(1, 0, digest)]:
            with self.subTest(payload=bad):
                # Correct outer digest must not make an invalid typed reference valid.
                raw = W.encode(replace(self.e, payload=bad))
                raw = self.altered_header(raw, 4, int(W.PayloadKind.ARTIFACT_REF))
                with self.assertRaises(W.WireError):
                    W.decode(raw)

    def test_rejects_unknown_version_opcode_type_magic_and_little_endian(self):
        frame = W.encode(self.e)
        malformed = [self.altered_header(frame, field, value) for field, value in
            [(0, b"BAD!"), (1, 2), (2, 2), (3, 0), (3, 65535), (4, 65535)]]
        malformed.append(struct.Struct(W.HEADER.format.replace("!", "<")).pack(
            *W.HEADER.unpack_from(frame)) + self.e.payload)
        for raw in malformed:
            with self.subTest(frame=raw[:10]):
                with self.assertRaises(W.WireError):
                    W.decode(raw)

    def test_rejects_all_truncations_trailing_corruption_and_oversize(self):
        frame = W.encode(self.e)
        malformed = [frame[:i] for i in range(len(frame))]
        malformed += [frame + b"extra", frame[:-1] + b"X",
                      self.altered_header(frame, 11, b"\x00" * 32),
                      self.altered_header(frame, 12, 0),
                      self.altered_header(frame, 12, (1 << 32) - 1)]
        for raw in malformed:
            with self.subTest(length=len(raw)):
                with self.assertRaises(W.WireError):
                    W.decode(raw)
        with self.assertRaises(W.WireError):
            W.decode(frame, limit=3)
        with self.assertRaises(W.WireError):
            W.encode(self.e, limit=3)

    def test_invalid_numeric_fields_uuid_and_freeform_controls_reject(self):
        for field in ["lease_epoch", "expected_revision", "capability_id", "profile_id"]:
            for value in [-1, 1 << 64, 1.0, float("nan"), float("inf"), True, "1"]:
                with self.subTest(field=field, value=value):
                    with self.assertRaises(W.WireError):
                        W.encode(replace(self.e, **{field: value}))
        for field, value in [("opcode", "EXECUTE"), ("opcode", 2),
                             ("payload_kind", "DATA"), ("task_id", UUID(int=0)),
                             ("operation_id", "some task"), ("payload", "text")]:
            with self.subTest(field=field, value=value):
                with self.assertRaises(W.WireError):
                    W.encode(replace(self.e, **{field: value}))
        for field in ["capability_id", "profile_id"]:
            with self.assertRaises(W.WireError):
                W.encode(replace(self.e, **{field: 1 << 32}))
        for limit in [-1, 1 << 32, 1.0, True]:
            with self.assertRaises(W.WireError):
                W.decode(W.encode(self.e), limit=limit)

    def test_rejected_frame_calls_neither_admission_nor_handler(self):
        calls = []
        frame = W.encode(self.e)
        for bad in [frame[:-1], frame + b"x", frame[:-1] + b"X",
                    self.altered_header(frame, 3, 65535), self.altered_header(frame, 1, 2)]:
            with self.assertRaises(W.WireError):
                W.dispatch(bad, admit=lambda e: calls.append("admit") or True,
                    handlers={W.Opcode.EXECUTE: lambda e: calls.append("run")},
                    stop_handler=lambda e: calls.append("stop"))
        self.assertEqual(calls, [])

    def test_queue_denies_stale_identity_revision_and_replay_before_handler(self):
        seen, calls = set(), []
        def fixture_admit(e):
            if (e.task_id, e.lease_epoch, e.expected_revision, e.capability_id, e.profile_id) != (
                    self.e.task_id, 7, 9, 11, 13) or e.operation_id in seen:
                return False
            seen.add(e.operation_id)
            return True
        def dispatch(e):
            return W.dispatch(W.encode(e), admit=fixture_admit,
                handlers={W.Opcode.EXECUTE: lambda e: calls.append(e.operation_id)}, stop_handler=lambda e: None)
        for field, value in [("task_id", UUID(int=3)), ("lease_epoch", 6),
                             ("expected_revision", 8), ("capability_id", 12), ("profile_id", 14)]:
            with self.assertRaises(W.WireError):
                dispatch(replace(self.e, **{field: value}))
        self.assertEqual(calls, [])
        dispatch(self.e)
        with self.assertRaises(W.WireError):
            dispatch(self.e)
        self.assertEqual(calls, [self.e.operation_id])

    def test_stop_is_reserved_and_opaque_payload_is_only_data(self):
        calls = []
        stop = replace(self.e, opcode=W.Opcode.STOP, payload_kind=W.PayloadKind.EMPTY, payload=b"")
        W.dispatch(W.encode(stop), admit=lambda e: True,
            handlers={W.Opcode.EXECUTE: lambda e: calls.append("execute")},
            stop_handler=lambda e: calls.append("compiled-stop"))
        self.assertEqual(calls, ["compiled-stop"])
        with self.assertRaises(W.WireError):
            W.dispatch(W.encode(stop), admit=lambda e: True,
                handlers={W.Opcode.STOP: lambda e: calls.append("override")}, stop_handler=lambda e: None)
        with self.assertRaises(W.WireError):
            W.encode(replace(self.e, opcode=W.Opcode.STOP))
        payload = b"STOP; eval('anything'); role=owner"
        decoded = W.decode(W.encode(replace(self.e, payload=payload)))
        self.assertEqual(decoded.opcode, W.Opcode.EXECUTE)
        self.assertEqual(decoded.payload, payload)
        for verdict in [None, 1, {"ok": True}]:
            with self.assertRaises(W.WireError):
                W.dispatch(W.encode(self.e), admit=lambda e: verdict,
                    handlers={W.Opcode.EXECUTE: lambda e: calls.append("bad")}, stop_handler=lambda e: None)
        self.assertEqual(calls, ["compiled-stop"])


if __name__ == "__main__":
    unittest.main()
