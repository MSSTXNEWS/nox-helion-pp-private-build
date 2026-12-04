# NOX isolated staging decision ledger

This library does not run shell commands, apply files, invoke code runners,
launch jobs, push to GitHub or deploy. It records an **isolated staging
decision only**. Never connect this decision to the live control poller.

A trusted producer independent of the author must verify the exact candidate
against the exact isolated stage base and exact changed-path/hash manifest.
It can use an existing independent verifier but must confirm the result and
bind the original result digest into the separate signed envelope. A raw
`slot422 rc=0`, untrusted self-report, old route response, or Wave 5 fixture
result is not a qualifying receipt; there is no automatic conversion from
any previous proof format. No trusted verifier is provisioned by this module.

* Proposal: `{author, base, candidate, files}`, where `files` is a map of
  changed repository-relative code paths to SHA-256 contents.
* Receipt: `{schema, author, verifier, run_id, checked_at, scope, status, base,
  candidate, manifest_sha256, evidence_sha256}`. Schema is
  `nox.isolated-stage.receipt.v1`, scope `isolated-staging`, status `PASS`.
  Source identities are configured by the operator and use canonical account
  IDs. The producer must have read its evidence independently.
* Envelope: `{receipt, hmac_sha256}`. The isolated verifier signs with 32
  bytes held only by its trusted producer/verification service, never in the
  checkout, public slot, candidate process, chat or ledger. The signer may
  use `seal(key, receipt)`; it must not sign a proposal on demand.
* Caller: `append_acceptance(path, proposal, envelope, current_base,
  trusted_verifiers)`. `current_base` is freshly verified by the trusted
  caller, not from inference or a proposal. Correlation is exactly base,
  candidate, author and canonical path/hash manifest; receipts expire after
  10 minutes. An unchanged retry is idempotent while proof remains valid.

Use a private operator-owned directory and ledger file. The locked
append-only JSONL detects truncation mid-record, broken chains and conflicting
replays. It is not proof against an administrator rewriting/deleting the
whole history; checkpoint chain heads separately if needed. The ledger
contains only decision metadata and evidence digests, never verifier keys.
Consumers must not trust an event object alone: independently re-run
`candidate_record` against the original signed proof and current base.
Any future applier would also have to verify the whole diff, modes, pins and
a separate disposable destination. This package provides no applier.

`python3 -B -m unittest -v` runs offline with temporary files and fixture keys.
