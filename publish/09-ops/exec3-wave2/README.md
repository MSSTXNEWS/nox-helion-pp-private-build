# NOX Exec3 — server-only continuation

Work is scoped to the confirmed Sheet 3 backlog. The versioned Wave 1 manifest
lists 107 original IDs (68 NOT_RUN, 37 PARTIAL_LOCAL_TEST, 2 EXISTING_STATIC_ONLY
in that snapshot). That is not evidence of an exact 122 remaining items and it
is not a current production status per card.

This branch does not change control slots, restart a service, or use a browser.
Treat each supplied module as a candidate until it is linked into the applicable
runtime and independently accepted on the intended version.

The API acceptance patch under `api_patch` verifies an exact challenge response
rather than a substring. It is not a replacement for the immutable `slot422`
payload on K1. The endpoint still targets the existing protected live lane and
cannot certify that Exec3 itself has been activated.

## Contents

- `api_patch`: strict API acceptance regression (6 unit tests).
- `CASCADE-016-V4-01`: typed claim provenance and independent arithmetic checks.
- `LIFE-017`: cohort confidence calibration and explicit abstention.
- `LIFE-025`: boundaries policy adapter, without a classifier or live wiring.
- `SELFWORK-008`: validator for the existing 72-run performance artifact.

```sh
python3 -B -m unittest -v test_selfwork_008 test_cascade_016_provenance life_017_test test_life_025
(cd api_patch && python3 -B -m unittest -v)
```

