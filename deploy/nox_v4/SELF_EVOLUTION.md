# Self-evolution evidence contract

`self_evolution.py` is a small, stdlib-only contract store and CLI. It freezes an
experiment before evaluation, authenticates independent observations, and records
state changes with SQLite transactions and version CAS. It does not execute
candidate code, train a model, deploy a service, append to KOMBANK, or remove files.
The existing task queue and runtime remain responsible for those effects.

## Scope and trust boundary

Run the store in a trusted verifier/controller process. The model and candidate
author must not be able to read verifier keys, replace the trust configuration,
write the database, change the evaluator, or forge its observations. HMAC detects
receipt tampering only inside that boundary. Different process names, local
files, signatures and this library do not establish OS isolation or production
authorization. There is intentionally no receipt-signing CLI.

The caller supplies trusted verifier keys and a receipt freshness policy. The
manifest pins the verifier identity; the author must have another identity.
Tests use a visibly synthetic fixture key. No credentials are shipped.

## Frozen manifest and acceptance

The schema is `nox.self_evolution.v1`. `evolution_id` selects one immutable
manifest; another hypothesis, candidate, suite or threshold requires a new ID.
SHA-256 identities bind the baseline, teacher and candidate (the student artifact).
Artifact kind is explicit. Modes are `native_code`, `distill`, `adapter` and
`expert`. Integrating an expert does not claim that its knowledge moved into
another model's weights. An adapter may continue to require its base model.
Text-based distillation may use `text_retokenized`; different tokenizers do not
make all distillation impossible.

The manifest includes the hypothesis, full repository base commit, existing
`task_id` and `packet_id`, capabilities, metric directions and allowed regression
tolerances, positive objective gain, required checks and measured phases, explicit
peak RAM/VRAM budgets, target deployment identity, and a recovery plan. These are
inputs fixed before evaluation, not global model or resource limits.
The evaluator implementation, full evaluation dataset and promotion holdout each
have their own SHA-256 identity in addition to the suite bundle. Receipts must
match all of them; a changed grader or held-out split cannot reuse an old PASS.
Statistical intervals, relative improvements, contamination checks and experiment
validity must be computed by that pinned evaluator and represented in the fixed
required checks. This contract validates the reported scalars and check outcomes;
it does not itself compute significance or prove a scientific breakthrough.

The compatibility profile includes artifact/base/tokenizer/vocabulary/template/
projector hashes, modality, runtime and kernel hashes, dtype, attention backend,
GPU compute capability and alignment mode. Non-applicable components are explicit
nulls or `not_applicable`; native code does not invent a tokenizer. The independent
receipt must attest the exact profile and transfer evidence. This library checks
bindings, not mathematical equivalence or kernel support by itself.

`Store.propose(manifest, taskpacket.Store(...))` verifies the existing active,
intact Step 0 packet, exact base commit and inclusion of its acceptance IDs. It
does not enqueue anything. `queue_binding(id)` supplies the existing queue with
task/packet IDs, manifest digest, state, version and transfer mode. The execution
adapter must still issue the task through the existing queue, apply its current
drift/permission policy, isolate the worktree and collect real outcomes. It must
bind `task_id → packet_id → canon revision` at begin and acceptance: this module
checks the packet at proposal but does not inspect the actual queue or claim that
the supplied task ID already names a real queued task. Activation only records
an independent observation; it does not deploy or restart the target. That
runtime adapter is not installed by this change.

## States and receipts

| Transition | Required evidence |
| --- | --- |
| `PROPOSED → EVALUATING` | Version CAS and unique event ID; identities are already frozen. |
| `EVALUATING → ACCEPTED` | Authenticated test receipt, exact baseline/candidate/suite/environment, all required checks, complete capability coverage, no regression beyond the preregistered tolerance, positive objective gain, compatible transfer, measured peak footprint. |
| `ACCEPTED → ACTIVE` | A separate runtime observation of the pinned deployment, environment and actually running candidate artifact, with a runtime epoch. A test receipt cannot activate it. |
| `ACTIVE → ACTIVE` | Fresh signed activation observation after a runtime epoch changes. |
| `ACTIVE → RETIREMENT_ELIGIBLE` | Matching active epoch, zero observed leases, exact source file identities, complete fresh dependency inventory and transitive closure, teacher-absent cold-start coverage, and a verified durable recovery reference. |

Receipt fields bind schema, evolution and manifest identity, candidate, action,
event ID, expected version, observation time and independent run ID. Acceptance
records per-phase peak RAM/VRAM **bytes**, CPU/GPU utilization over measured
intervals, tested input/concurrency shape and device/driver identity. File size
and a generic health response are not runtime peak measurements.

The controller rejects a live direct or transitive dependency on the teacher.
It also rejects newly discovered teacher capabilities outside the pinned
replacement coverage. Recovery evidence binds the durable location, archive hash,
restored teacher artifact and recovery-run receipt. The independent collector is
responsible for discovering the real full dependency graph and checking files;
this module cannot establish completeness by examining submitted JSON alone.

`RETIREMENT_ELIGIBLE` records evidence at an observation time. It is not a deletion
permit: the existing removal mechanism must acquire the relevant exclusive
leases, recheck current graph/inventory and file identities, and honor the
current authorization. This module never invokes that mechanism. Its safety
checks do not supersede a later owner's instructions or permission state.

## Restart and crash boundaries

SQLite commits the state transition and event receipt together. Two processes
using one expected version cannot both advance it. The same event ID and exact
request can be replayed after restart without another acceptance event; changing
the request under that ID is rejected. A replay returns a **historical** result,
not fresh runtime admission. External callers must not execute an effect again
merely because a historical result was returned.

This solves local contract atomicity, not exactly-once external side effects:

1. Before an external effect: keep the existing queue operation pending, using
   its stable operation ID and execution lease.
2. After an effect but before its receipt: reconcile the actual target state;
   leave the outcome unknown until verified. Do not retry a non-idempotent effect
   blindly or manufacture a success receipt.
3. After the contract append: replay its event ID to recover the committed
   result. A future KOMBANK adapter must deduplicate by that identity; this change
   does not claim that adapter or end-to-end single-lesson delivery exists.

## CLI and local verification

The trusted JSON configuration contains `max_receipt_age_s` and a
`verifier_key_files` mapping. Protect it and the referenced files outside the
candidate sandbox. Choose the age policy for the real collector and workload;
it is not a universal service guarantee.

```sh
python deploy/nox_v4/self_evolution.py --db /trusted/evolution.sqlite --trust /trusted/verifiers.json propose /trusted/manifest.json --packet-root /existing/selfwork
python deploy/nox_v4/self_evolution.py --db /trusted/evolution.sqlite --trust /trusted/verifiers.json binding evolution-id
python deploy/nox_v4/self_evolution.py --db /trusted/evolution.sqlite --trust /trusted/verifiers.json transition evolution-id begin --version 0 --event-id start-id
python deploy/nox_v4/self_evolution.py --db /trusted/evolution.sqlite --trust /trusted/verifiers.json transition evolution-id accept --version 1 --event-id eval-id --receipt /trusted/evaluation.json
python -m unittest discover -s deploy/nox_v4/tests -p test_self_evolution.py -v
```

Contract failures return `HOLD`; no failure is converted into acceptance. Failed
experiments remain in `EVALUATING` with external evidence retained by their
existing run archive; terminal rejection/rollback and archive indexing are
future adapters, not silently implemented here. The test module is a complete
synthetic manifest/receipt example. It exercises real SQLite transactions,
separate processes, restart replay and the CLI, without model or production
access. Production integration, live resource measurements, training, deployment,
KOMBANK delivery and physical retirement are **NOT_RUN / NOT_DEPLOYED**.
