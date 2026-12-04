# K1 candidate report gate (offline, opt-in)

`candidate_report.py` validates an authenticated producer claim, not live API
access, process isolation observed by this verifier, or an end-user cutover.
It sends no traffic, gathers no telemetry, starts no service, and writes nothing.

Use `python3 -BI candidate_report.py --policy POLICY --report REPORT --key KEY`.
All three input files must be regular, owned by the verifier, not linked and
not readable by group/others. Use trusted directories. The owner provisions
the live policy and pins the live producer key independently of the receipt.
The key is 32 random bytes stored as lowercase hexadecimal, shared only via
an already authorized protected channel with the independently observing
producer. Never put any key, private evidence or policy into GitHub or the
solver workspace. Fixtures use a separate key and profile, neither live nor
eligible for acceptance even with a PASS producer status. Never install a
test trust configuration as live. The gate cannot know the difference if the
owner installs a test key as a live trust root or the trusted producer lies.

Schema examples are the local unit fixtures (not K1 receipts):

- policy: schema `nox.canary.policy.v1`, profile, trusted producer, instance,
  run id, source commit, expected artifact SHA-256 map, producer key digest,
  model id, isolation runner id, two expected request/answer hash pairs,
  UTC run window (up to one hour).
- report: schema `nox.canary.report.v1`, mode, matching identifiers/pins,
  producer status, start/finish, isolation data and two real call receipts.
  For each call the protected producer must independently observe a genuine
  backend generation event and match timestamps, event hash, engine id,
  prompt/generation token counts and challenge request/answer hashes. Fixture,
  cache-hit, direct echo and HOLD results are not live generation. Policy
  hashes are of the bytes agreed for the respective requests and normalized
  outputs; normalization belongs to producer/runner, not this gate.
- envelope: canonical sorted UTF-8 compact JSON of the report, domain tagged
  and signed by HMAC-SHA256 with `authenticate`. Raw prompt and response are
  not included. Candidate and fixture code never get the producer key.

`PASS_ATTESTED_LIVE` means the pinned producer authenticated a complete, fresh,
ordered receipt with a loopback candidate, isolated state, unchanged and healthy
working service, candidate stopped and two individually observed live model
generations. It does not mean this tool observed any of that, or prove that
source files are running merely because a producer said so; its security rests
on producer observation and custody of the trusted policy/key. No output releases
or restarts software. Run local tests with
`python3 -B -m unittest -v test_candidate_report`.
