# SRV-SELFWORK-013-V4-01 · staging contract

Offline trial against one `kombank.json`. `ingest` only promotes a passing receipt
and an effect reference after the caller validates them through an independent,
trusted verifier. `retrieve` cannot return proposals, superseded or excluded lessons.
`reflect` and `ingest` share a lock and atomic whole-document replacement, keep
unrelated sections, retain full lesson history and expose only a 50-entry projection.
Verifier calls must be bounded and must not re-enter this bank while holding its lock.
Files are administered within an owner-only state directory.

`python3 -B -m unittest -v test_combank` runs offline with temporary files. This is
not wired to `self_reflect.to_kombank` or the official review authority yet. Do not mix
with unported lock-free writers. The existing self_reflect hardcoded warm path is
unchanged and is not invoked. Runtime retrieval decisions, two actual related
episodes and comparative model/tool/time improvement remain NOT_RUN.
