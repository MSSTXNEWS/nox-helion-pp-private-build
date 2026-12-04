# Exec3 integrated offline validation

Run from the repository root with:

```sh
python3 -B publish/09-ops/exec3-integrated-ci/run.py
```

This pipeline runs the staged Python and Node baseline, the real Selfwork and
COMBANK integration with temporary data, Fast90 measurements policy,
authenticated staging acceptance, receipt checks, 107-task roster matching,
and full process/stream fixtures with a synthetic model. It does not read the
private input package or access K1, execute generated code, use a browser,
or deploy. Missing files, unexpected skipped tests and mismatched pins fail
the job. Green CI never confers a live acceptance signal.

The standard CircleCI configuration uses one small job on the staging
validation branch and the existing ops-activate branch only. Official
CircleCI documentation describes the configured Node-enabled Python image:
https://circleci.com/developer/images/image/cimg/python
