# Binary intercore envelope v1

`core_wire.py` provides a binary codec and a small dispatch boundary. It is
**NOT_INTEGRATED**: there is no transport, network endpoint, model adapter or new
scheduler, and this addition does not remove existing model prompts. It is a
foundation for replacing orchestration commands with compiled numeric contracts.

## Fixed wire schema

All integers use unsigned **big-endian/network order**, without native padding.
The header is exactly **102 bytes**, Python struct `!4sBBHH16s16sQQII32sI`.
Unknown protocol/schema versions, opcodes and payload types are rejected.

| Offset | Bytes | Field |
| --- | --- | --- |
| 0 | 4 | Magic `NOXW` |
| 4 | 1 | Protocol version, currently `1` |
| 5 | 1 | Schema version, currently `1` |
| 6 | 2 | Opcode enum |
| 8 | 2 | Payload kind enum |
| 10 | 16 | Nonzero task UUID bytes |
| 26 | 16 | Nonzero operation UUID bytes |
| 42 | 8 | Lease epoch |
| 50 | 8 | Expected state revision |
| 58 | 4 | Capability registry numeric ID |
| 62 | 4 | Runtime-profile registry numeric ID |
| 66 | 32 | SHA-256 of payload bytes |
| 98 | 4 | Payload byte count |
| 102 | count | Typed, opaque DATA |

Opcode values are `STOP=1`, `EXECUTE=2`, `RESULT=3`, `REVIEW=4`.
Payload kinds are `EMPTY=0`, `DATA=1`, `ARTIFACT_REF=2`. EMPTY carries zero bytes.
STOP requires EMPTY. There are no command strings, role strings, float parameters,
Python objects or executable expressions in the control header. Integer fields
reject negative, overflowing, boolean, string, floating-point and nonfinite values.

An artifact reference is a fixed **42-byte** payload, struct `!HQ32s`:
unsigned 16-bit artifact kind, positive unsigned 64-bit registry ID, 32-byte
artifact SHA-256. Kinds: `CODE=1`, `WEIGHTS=2`, `ADAPTER=3`, `EVIDENCE=4`, `MEMORY=5`.
The trusted registry resolves its location and immutable manifest. A reference
is data; it neither grants file access nor executes an artifact. Raw text, token
buffers or tensor buffers may be DATA, but their application schema must be
validated by the corresponding adapter. The codec does not reinterpret their
contents as an opcode or authority.

The default parser payload budget is 1 MiB and can be set explicitly with
`limit=`. This bounds parsing, not model context, artifact size or resource
admission; larger media/model artifacts should normally use references. Both
encoding and decoding check the configured limit. Decoding also rejects every
truncation, trailing byte and payload-hash mismatch. SHA-256 here is an integrity
check over the payload only: it does not cover the header and is **not sender
authentication**. The external trust boundary must authenticate the complete
frame and its sending principal.

## Dispatch and the existing queue seam

`dispatch(frame, admit=..., handlers=..., stop_handler=...)` decodes and validates
the entire frame before admission or a handler can be called. The handler map
contains compiled `Opcode` enum keys and trusted callables. STOP cannot be
registered in this generic map; it is routed to the separately supplied trusted
STOP handler. This dispatch does not itself cancel work or prove GPU release.

The required `admit(envelope)` callback must return the actual boolean `True`.
The production adapter must derive that decision from the existing authenticated
queue/controller: stable task↔operation UUID mapping, task packet/canon binding,
current lease epoch and revision, capability/profile identities, permissions,
and durable operation replay state. It must authorize the actual numeric opcode,
not merely recognize a task. The enclosing transport must protect the entire
frame and supply authenticated caller context to this callback. Numeric IDs or a matching payload hash
alone grant no authority. The codec supplies no default permit, replay database
or second queue. Admission remains responsible for coordinating an effect and
its receipt across restart/crash windows.

`self_evolution.py` may later bind these numeric registry IDs to its pinned
capability/profile/artifact manifest and receipts. This connection has not been
installed. Unknown registry entries must be rejected by the real adapter; this
codec checks their numeric range, not their existence or current eligibility.

## Local checks

```sh
python -m unittest discover -s deploy/nox_v4/tests -p test_core_wire.py -v
```

Tests cover binary roundtrips and offsets, typed artifact references, unknown
versions/opcodes/types, wrong endianness, all truncation lengths, trailing data,
digest corruption, oversized payloads, integer/UUID/type failures, reserved STOP,
and no handler call after parsing or admission rejection. A fixture admission
callback demonstrates denial of stale IDs/epochs/revisions and replay; it is
not a production replay implementation. Runtime, network and model integration
remain **NOT_RUN / NOT_INTEGRATED**.
