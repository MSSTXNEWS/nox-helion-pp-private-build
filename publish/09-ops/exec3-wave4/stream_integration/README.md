# NOX Exec3 isolated streaming acceptance

This server-side tool does **not** deploy, start a process, restart NOX, or
modify working slots. It supplements, rather than replaces, the existing
live-backend smoke. It cannot run candidate acceptance using that backend.

## Trusted isolated launcher contract

1. Verify the pinned stage first; obtain the expected immutable source commit
   and independently pinned SHA-256 of the assembled service. Use an owned,
   read-only staged source and its matching dependencies.
2. Start the staged handler separately, not as a proxy to the old chat; use
   isolated data/state and a dedicated unallocated 127.0.0.1 port >= 20000.
   The normal stage owner guard still applies. Separately provision a fresh
   32-byte proof key as 64 hex digits and a temporary owner test bearer,
   in operator-owned 0600 files outside the checkout; do not log them.
3. In the actual candidate process, compute
   `CandidateRuntime.from_file(pinned_revision, loaded_razum_service_path, port, key)`
   and wrap the loaded handler with
   `with_candidate_proof(loaded_handler, runtime, test_bearer)`.
   Do not wrap a proxy; proof attests the code identity selected by the
   trusted launcher, not all libraries or GPU weights.
4. Run from this directory:

   ```sh
   python3 -B candidate_stream_accept.py --port <candidate-port> \
       --revision <immutable-git-commit> --runtime-sha256 <pinned-service-sha256> \
       --source <staged-razum_service.py> --proof-key-file <private-key-file> \
       --bearer-file <private-bearer-file>
   ```

The check binds a fresh HMAC challenge to the served commit, exact source
digest and candidate port in the **same authenticated streaming HTTP
response** whose first substantive delta, terminal success and clean EOF
are then checked. The verifier sends no expected version/hash headers.
It does not trust a plain marker, stale proof, an unsigned legacy lane or
a locally correct file if the actual responder is unverified.
Exit 65 is NOT_RUN (missing or mismatched local inputs); exit 1 is FAIL
(endpoint could not meet the contract); exit 0 only marks this candidate
stream test as PASS, not the entire combined deployment.

The launcher must load the same immutable checked file it measures and
must not give the proof key to a proxy or deployed old service. Model
identity, full stage integrity, and unrelated readiness proofs remain
independent.

`python3 -B -m unittest -v` runs offline against synthetic, local loopback
fixtures; it does not contact a working server.
