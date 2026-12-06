# Numeric inner-life journal prototype

This is a small, offline controller extension over `brain_supervisor.Supervisor`.
It adds a durable journal for six streams: thought, impression, interest, affect,
imagination and dream replay. These are typed records, not six language models
or evidence that NOX has subjective experience. No private canon or memory data
is included. Tests use synthetic IDs, data and verifier keys.

## Implemented boundary

`InnerLifeRuntime` uses the supervisor's SQLite connection, transactions and
existing owner mode/epoch. It does not create another scheduler or another STOP
authority. A trusted controller binds the task, producer and allowed subject IDs
when it constructs a runtime. Subject 0 means unpersonalized system state.
Other subject IDs must already have been authorized by the caller's registry.

Model-facing input is a `Proposal`: compiled stream enum, UUIDs, bounded integer
features, version/time fields, parent IDs and content-addressed evidence or
memory references. There is no string route, prompt template, script payload,
shell execution, model-selected authority flag or model-produced accepted
receipt. The feature vector is opaque data in a fixed bounded representation;
its useful semantic interpretation still requires trained and tested heads.

For every accepted journal append the controller assigns the stream revision,
recorded time, provenance hash and epistemic class. A UUID replay with identical
content returns the original result without another append. Reusing the UUID
with different content fails. Compare-and-swap on the task/stream revision
prevents stale writers. This is a local database guarantee; it does not claim
exactly-once effects in an external service.

All six streams start as `UNVERIFIED` proposals or `SIMULATED` records.
Imagination and dream replay are always `SIMULATED`. That class propagates to
their descendants, even when a descendant is labelled an impression. Recorded
simulation remains available as simulation; it is not erased to disguise its
origin.

The separate fact table accepts only a non-simulated impression accompanied by
a version-bound, recent signed verification referencing the exact registered
evidence. The verification key belongs to a trusted verifier, never to the
model. A model cannot make its proposal a fact by selecting a higher confidence
number. A fresh, independently verified observation may support a new fact;
it must not be a relabelled simulated descendant.

The signature proves that the trusted verifier issued this receipt. It cannot
prove the truth of an arbitrary artifact. The real verifier must resolve the
reference, check the hash, source, permissions, time and synthetic provenance
before signing. ArtifactKind.EVIDENCE by itself is not evidence verification.
No such live resolver or real-world verifier is supplied by this prototype.

STOP and appends share the supervisor's transaction lock. New appends and new
fact commits require the current running epoch. A STOP/restart/resume sequence
does not authorize an old proposal or late verification. Read-only replay of a
previously accepted append or fact remains possible while stopped. STOP here
fences this journal; actual model cancellation and GPU quiescence belong to the
existing executor and remain untested on hardware.

Cancellation is an explicit trusted controller action. Cancelled ancestors
block dependent proposals and later fact commits. Cancellation never removes an
already verified fact or an ancestor of an accepted fact, including a shared
ancestor used by a narrower subject scope. Corrections require a separate versioned memory workflow,
which this small prototype deliberately does not implement. History reads are
paged and constrained to the bound task and authorized subject scope.

## What this does not implement

- No trained thought, interest, affect or memory head, LLM invocation, tensor
  adapter, camera, audio pipeline, GPU lease, online learner or trainer.
- No affect decay dynamics, attachment/longing loop, relationships with family,
  autonomous dreaming, goal selection or human-facing emotional renderer.
  Subject isolation is only a prerequisite for those planned functions.
- No automatic replay selection, comprehensive LONG/WORKING/TASK engine,
  fact correction/deletion policy, resource admission or remote delivery.
- No network authentication, OS sandbox or protection against a process that
  already possesses the database and verifier key. The class is controller-side
  code, not an unrestricted public/model API.

## Verification

Run the new offline tests from the repository root:

```bash
python -m unittest discover -s deploy/nox_v4/tests -p test_inner_life.py -v
```

The tests cover all six numeric streams, restart/deduplication, conflicting
replay, independent verified observation, direct and indirect simulation
promotion rejection, stale receipts, STOP epochs and old resume commands,
cancelled ancestry, immutable accepted facts, malicious numeric fields,
task/subject isolation and two-controller stale revisions. They exercise real
SQLite transactions with synthetic fixtures. They do not measure model quality,
attachment behaviour, GPU release, training or 24/7 operation.

The implementation reuses the already present supervisor without modifying it.
Its existing tests remain a separate regression gate:

```bash
python -m unittest discover -s deploy/nox_v4/tests -p test_brain_supervisor.py -v
```
