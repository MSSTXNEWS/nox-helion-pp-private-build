# Independent verifier pipeline (staging adapter)

This adapter covers one task result and never executes solver output,
candidate code or tests. The existing `deploy/studii/vibe_code.py` evaluator
calls the solver callback in-process; its fresh temporary test directories are
not an OS privilege boundary. Do not route a closed corpus through that driver.

Run the following separately in CI or on K1 behind distinct least-privilege
identities and mount allowlists. Before enabling the protected lane, verify its
mount/effective-user policy. The untrusted solver receives only the exported
public file and the explicitly public software inputs. It cannot reach the
verifier workspace, key, report inbox, processes, logs, or protected files.

1. Trusted verifier: `python3 -BI verifier_pipeline.py --boundary BOUNDARY publish-public --public INPUT.json --private HIDDEN.json --out EXCHANGE.json`.
   Both source input schemas must be curated before export; `HIDDEN.json`
   must be owner-only. Outputs are canonical JSON, newly created only.
2. Solver-side reader: `python3 -BI verifier_pipeline.py --boundary BOUNDARY read-public --public EXCHANGE.json`.
   This subcommand opens only the pinned public boundary module and the public
   bundle. No private parameters and no network/solver execution.
3. Trusted independent collector: after independently observing stages,
   create the authenticated receipt envelope with Python
   `authenticate_envelope(key, run_id=..., receipts=[...])` from this module.
   Use an independently provisioned random 32-byte HMAC key; store as lowercase
   hex in an owner-only file, never in the exchange or source control. The
   solver never sets any evidence or signs anything.
4. Trusted verifier: `python3 -BI verifier_pipeline.py --boundary BOUNDARY collect --public EXCHANGE.json --policy POLICY.json --receipts RECEIPTS.json --key KEY`.
   Owner-only policy and receipts are required; match explicit run id, task id,
   exact revision, environment digest and canonical public SHA-256. Receipt
   JSON shape is exercised by `test_verifier_pipeline.py`. A HOLD, rejected
   candidate, or harness error is nonzero and is not a successful acceptance.

The `BOUNDARY` file is the exact Wave-3 `verifier_boundary.py` checked into
the earlier staging package; its SHA-256 is compiled into this adapter. To run
the fixture battery set `NOX_VERIFIER_BOUNDARY` to that file and run
`python3 -B -m unittest -v test_verifier_pipeline`. Tests use real distinct
process invocations with synthetic evidence but no separate-UID/K1 proof.
No solver runner, K1 hookup, canonical corpus, UI, rollback or pilot PASS.
