# NOX v12.11 — first practical source-level autonomy convergence

Canonical IDs reused: C01–C08, S03, AUTO-01…15, CODER-01/02/03,
MOD-004/MOD-029, ROL-006/011/013/014/017, the existing owner and COMBANK.

## Implemented in source

- deploy/razum/selfwork.py: blocked/staged work never writes local done.json.
  pending_review.json is a derived staging status, not a second queue.
  Legacy done.json is left untouched for exact reconciliation.
- deploy/nox_coder_fastlane_v12_9.py: HTTP GET or failed POST can no longer
  return a successful inference-ready process code.
- deploy/razum/council_run.py: stable task key and unique council run attempt.
- deploy/nox_v4/autonomy_fabric_v12_11.py: strict Step0 evidence and leaf
  actions, existing TaskID lineage, 12-stage evidence-based council,
  bounded concurrent model pool planning, chat-first and swap permission,
  guarded automatic blocker remediation, separate distillation dataset
  selection and reversible self-repair candidate gates.
- deploy/nox_autonomy_audit_v12_11.py and control/slot608.cmd: read-only
  source-pinned K1 census to inspect CODE route/service/owner blockers.

## NOT implemented or attested

- This code does not become an independently privileged dispatcher or owner.
- No native task claim / code execution / browser effect / COMBANK accepted
  result / 15 real jobs / GPU swap / training / fine-tuned model is claimed.
- K1 does not gain self-edit permission by publication of this source.
- Production autonomous training is held until private, independently
  accepted COMBANK episodes, privacy/license checks, HELD-OUT evaluation,
  A/B, GPU budget and rollback. Never train from proposed/failed episodes.

## Next real native work

1. Read the slot608 report from /workspace/nox/control_reports/slot608.txt
   and /workspace/nox/control_reports/NOX_AUTONOMY_V12_11_K1.json.
2. Reconcile live selfwork source SHA; do not blindly copy into live path.
3. On existing native OwnerPort: one correct READY TaskPacket, lease/STOP/CAS;
   measured coder POST; sandbox → actual diff → tests → independent reviewer.
4. Only native incumbent COMBANK reader can certify original TaskID acceptance.
5. Apply same code path to WEB preview/browser/release and recover from STOP.
6. Ramp true overlap 1→3→6→10→15 under measured resource budget, preserve chat.
7. Night distillation is a *proposed candidate stage*, never an unverified
   weight rewrite or runtime learning claim.

Every source change requires real offline checks and source SHA readback.
Slot608 performs a read-only physical census; its process existence or
model index 200 is not a PASS of production tasks.
