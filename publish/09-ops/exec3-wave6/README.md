# One resident-model canary

This opt-in control slot checks the known local llama listener, its readiness and
recent chat activity before sending one synthetic, 24-token-capped request from
the separately started pinned Exec3 candidate. The process runs in read-only
filesystem/PID isolation with only temporary state writable. It does not start
a model, restart NOX, open an external port, or promote a release.

The relay constrains the one inference request and confirms SSE content plus the
terminal frame. Revision and answer are additionally checked by the existing
candidate proof harness. A successful result is one live turn only, not a
production cutover, throughput measurement, or completion of all 107 tasks.

Run tests with `TEST_NOX_STAGE=/path/to/assembled/python/modules python3 -B -m unittest -v`.
Tests use a synthetic upstream only.
