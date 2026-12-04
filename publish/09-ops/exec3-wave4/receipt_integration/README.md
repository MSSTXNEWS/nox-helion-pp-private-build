# Paired receipt replacement preflight and fixture

This package has no live write, command-execution, service restart, or network
entry point. `preflight` reads only known dedicated Supervisor configurations
and the known poller/router files on disk. A successful result explicitly does
not attest the code loaded in a running process, or health. Unexpected paths,
permissions, digests or mixed legacy/candidate versions hold. Alternate
Supervisor config layout is not auto-discovered and holds without proof.

Use the wave-3 receipt directory as `--candidate-dir`. Baseline means the
unchanged directory containing the two pinned original files:

```sh
python3 -B receipt_pair_install.py fixture --baseline-dir ORIGINAL_DEPLOY_DIR --candidate-dir WAVE3_RECEIPT_DIR
python3 -B receipt_pair_install.py preflight --candidate-dir WAVE3_RECEIPT_DIR
python3 -B -m unittest -v test_receipt_pair_install
```

Fixture creates a private temporary system-root replica itself; it backs up all
three possible source copies with mode 0600, replaces each atomically, checks
the installed pair, and restores original bytes and permissions. It separately
injects a failure after the first write and verifies rollback. Fixture success
does not activate NOX. A future live procedure must quiesce the actual poller
and router or otherwise guarantee a paired transition, update live-managed
files only after independently verifying their provenance, then verify both new
processes and a new explicit-UTC receipt through an approved private route.
No such production operation is implemented or authorized here.
