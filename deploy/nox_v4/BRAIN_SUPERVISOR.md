# Numeric brain supervisor: bounded controller foundation

This module produces typed work intents for the **existing queue owner**. It has
no scheduling loop, second task queue, subprocess execution, model calls, trainer
or deployment command. The new SQLite database is a control/intent evidence
ledger; it does not select work or own GPU leases. Status: **NOT_INTEGRATED /
NOT_DEPLOYED**. Existing `selfwork.py` still contains legacy prompt orchestration;
this dependent change does not remove or silently replace it.

## Compiled control and immutable identities

`Mode` is `STOP_PAUSED=0` or `RUNNING=1`; `JobKind` is `SELF_CODE=1`, `DISTILL=2`,
`EVAL=3`. Only `STRICT_NATIVE=1` and `STRICT_TENSOR=2` are accepted.
`LEGACY_TEXT_CONTROL=3` is explicitly rejected, with no fallback path. The trusted
adapter must verify that the selected runtime actually supports the strict mode.
Calling a legacy prompt worker behind this interface would violate the contract.

Each intent carries existing task and operation UUIDs, control epoch, per-operation
revision, packet content hash, profile digest and typed artifact references. Recipe,
code and evaluation artifacts are mandatory; DISTILL additionally requires weights.
Artifact role/type and content digests are immutable. Packet descriptions and
arbitrary command strings never become the control payload. `TaskPacket` source
IDs and descriptive text remain data in their existing store; the queue adapter
must resolve and authorize task UUID ↔ packet hash ↔ canonical revision.

The `core_wire` envelope uses EXECUTE/DATA. Its compiled payload is: kind u8,
execution-mode u8, artifact-count u16, packet SHA-256 32 bytes, runtime-profile
SHA-256 32 bytes, then count entries of role u8 + 42-byte artifact reference,
followed by checkpoint-present u8 and an optional 42-byte checkpoint reference.
All integer wire fields are big-endian. The payload is a recipe reference and
numeric contract, not executable text. The existing transport must authenticate
the whole envelope and caller; a payload digest is not that authentication.

## STOP, fences and recovery

The initial controller is STOP_PAUSED until an authenticated owner control path
arms it. `owner_mode()` is privileged controller API, not a model tool. STOP
persists immediately and advances the fence epoch; a RUNNING transition requires
the current epoch. Control event UUIDs are idempotent. Replaying a historical RUN
acknowledgement after STOP cannot unpause the controller. Wall-clock receipt times
are recorded in milliseconds, while epochs/revisions supply ordering and fencing.

Prepared work cannot emit while stopped or under an old epoch. Late queue
acknowledgements cannot override STOP, resumed work or a verified checkpoint.
STOP here fences new dispatch; actual cancellation, quiescence and GPU lease
release must be performed and independently observed by the existing queue.

A verifier-signed checkpoint binds operation, epoch, revision, exact intent and
artifact reference, and attests quiescence. It may preserve a checkpoint after
STOP without changing the mode. Resume requires that evidence and advances the
operation revision under the current controller epoch. A retry of that resume is
idempotent; an old worker's checkpoint or acknowledgement is fenced out. Before
the resumed intent enters the queue, packet binding and resource admission run
again. The collector must verify that checkpoint bytes are durable and loadable.

## Compatibility, reserve and queue ownership

A `RuntimeProfile` is signed by a trusted verifier key and binds numeric profile/
capability IDs, strict mode, job kind, exact artifact bundle, runtime/hardware
digest, expiry and **measured** peak RAM/VRAM/thread demand. The runtime digest
must identify the actual model/base/tokenizer/modality, runtime/kernel/device
configuration used by the verifier. These measurements and compatibility checks
are external evidence, not inferred from file sizes or a caller's `proven=True`.
The signing key and writable controller database must remain inaccessible to
candidate authors; this module does not establish process isolation.

Admission rejects an invalid signature, changed/expired profile, stale/future or
unhealthy telemetry, runtime mismatch, and insufficient available RAM/VRAM/threads
after the explicitly configured interactive reserve. DISTILL also requires an
idle background GPU and no active interactive boost. `interactive_boost` means
the controller's temporary priority for complex chat, not a blanket rule for
every ordinary chat message. Reserve amounts and freshness policy are trusted
inputs; no new model-count or global concurrency ceiling is introduced.

`adapter.bind(...)` must validate the real queue/task/packet/canon relationship,
job permission and strict execution support. `adapter.emit(intent, fence)` must
atomically claim the existing queue/lease, recheck current physical resource
admission and the fence, and deduplicate by operation/epoch/revision. The module's
preflight does **not** reserve resources across concurrent callers. It never writes
to a parallel queue or calls a model/trainer. An acknowledgement is accepted only
for the exact intent; unknown outcomes remain unconfirmed. If the external queue
accepted work before a crash/STOP, reconcile its operation record before retrying;
local ledger atomicity does not make external effects exactly-once.

## Training, self-rewrite and retirement limits

Native/tensor executors, model adapters, checkpoint loaders, production queue
bindings, continuous self-rewrite and idle-GPU training are **not implemented** by
this foundation. Training additionally needs verified data ancestry, compatible
teacher/student transfer, a validated trainer recipe, independent evaluation and
recovery; an emitted DISTILL intent is not proof of a trained model. The same
condition applies to self-code intents versus accepted and deployed changes.

`retirement_plan()` reuses the authenticated `self_evolution.Store` state
RETIREMENT_ELIGIBLE: accepted replacement, active runtime, teacher-absent cold
start, complete dependency evidence, zero observed leases and recovery are its
existing gates. It returns only immutable manifest/teacher/candidate/recovery/
source-set digests. It performs no unlink, catalog removal or new graph traversal.
Eligibility is historical evidence; a remover must independently revalidate the
current graph, leases, file identities and authorization before any actual effect.

Tests are offline with synthetic receipts and a queue adapter fixture. They cover
durable STOP/restart, stale control replay, late acknowledgements, checkpoint
yield/resume replay, old writers, profile/resource denial, task binding, strict
mode and artifact drift, and read-only retirement planning through real evolution
state transitions. They do not establish whole-brain or 24/7 runtime acceptance.
