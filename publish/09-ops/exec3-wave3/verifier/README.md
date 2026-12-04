# SRV-SELFWORK-014-V4-01 verifier boundary

Export only curated public data from the verifier side using `verifier_export`.
The solver receives just the returned bytes, parsed as JSON. It must not be a
callable in the verifier process and must be denied read/write access to the
verifier workspace, files, environment, credentials, and retained reports.
This module is a data boundary, not a sandbox or process launcher. Fail closed
in the real runner until that OS/container boundary has independently passed.

The independent reviewer validates behavior before the solver. A baseline red
test must actually fail. Candidate public, neighboring and closed checks must
pass; native UI/rollback receipts are required when relevant. Match task id,
revision, environment digest and public payload digest from the trusted
collector. This module verifies the metadata shape and consistency, not receipt
authenticity. Keep private materials, test output and artifacts away from solver.
The duplicate scan catches verbatim copies of substantial private text, not
paraphrases. The reviewer must curate the public bundle without closed answers.

Run `python3 -B -m unittest -v test_verifier_boundary` in this directory. These
are unit fixtures only. No K1/current studio wiring, OS isolation proof, fresh
20 closed + 20 historical public tasks, independent acceptance receipts, actual
UI/rollback, or 14/20 pilot claim are included.
