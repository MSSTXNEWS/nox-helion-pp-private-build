# SRV-LIFE-017 calibration starter

Deterministic, stdlib-only helper (Python 3.10+). It calibrates an independently
derived evidence score and a plan forecast in separate coarse bins by language
(RU/ES), task class and exact model/version. Sparse bins produce UNKNOWN
(represented as JSON null). Execution status is independent and defaults to
UNKNOWN; only a caller-verified action receipt may supply an observation.
A confidence score cannot turn an absent action into SUCCESS.

Labels must be observed outcomes. Do not feed model self-confidence or answer
text. Upstream must create stable nonprivate sample IDs, deduplicate equivalent
examples and pin training and holdout revisions. ECE and Brier are computed on
answered held-out items, reported with coverage over all labeled items in the
selected cohort; zero coverage produces undefined error metrics, not good error.

Run `python3 -B -m unittest -v life_017_test` beside these files. Unit fixtures
are synthetic. This does not wire into NOX, perform calibration on real held-out
RU/ES data, establish ECE <= 0.1 over 200 questions, test abstention suggestions,
or deploy a weekly report. Task remains partial until those checks and runtime
integration pass.
