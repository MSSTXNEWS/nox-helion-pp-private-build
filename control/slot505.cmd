#!/bin/bash
set -eu
umask 077

# One-time, read-only manifest/distribution reconciliation. Stdout is captured by the poller.
hold() {
  code=1
  if [ "$#" -gt 1 ]; then code="$2"; fi
  echo "NOX_SLOT505_HOLD $1"
  exit "$code"
}
command -v timeout >/dev/null 2>&1 || hold missing_timeout 69
bounded() { timeout --kill-after=1s 2s "$@"; }
host="$(bounded hostname 2>/dev/null | tr '[:upper:]' '[:lower:]')" || hold hostname_unavailable 64
[ "$host" = "c.62038702" ] || hold wrong_host 64
now="$(bounded date -u +%s 2>/dev/null)" || hold clock_unavailable 64
[ "$now" -lt 1796774400 ] || hold expired 75

R=/workspace/nox
REPO="$R/control_repo"
test -d "$R" && test ! -L "$R" || hold no_workspace 78
test -d "$REPO" && test ! -L "$REPO" || hold no_control_repo 78
for p in "$REPO/deploy" "$REPO/deploy/canon_tasks" \
         "$REPO/deploy/canon_tasks/tasks.jsonl" \
         "$REPO/deploy/canon_tasks/distribution.json"; do
  test ! -L "$p" || hold symlink_path 78
done
MF="$REPO/deploy/canon_tasks/tasks.jsonl"
DF="$REPO/deploy/canon_tasks/distribution.json"
test -f "$MF" && test -f "$DF" || hold missing_inputs 78

gitq() { bounded git -C "$REPO" "$@" 2>/dev/null; }
root="$(gitq rev-parse --show-toplevel)" || hold git_root_unavailable 78
[ "$root" = "$REPO" ] || hold wrong_checkout_path 78
branch="$(gitq branch --show-current)" || hold branch_unavailable 78
[ "$branch" = "ops-activate" ] || hold wrong_branch 78
head="$(gitq rev-parse HEAD)" || hold head_unavailable 78
[ "$(gitq rev-parse HEAD:deploy/canon_tasks/tasks.jsonl)" = "380b88568f95799858dab6b94a0ccece5f38bb3c" ] || hold manifest_tree_blob_mismatch 65
[ "$(gitq rev-parse HEAD:deploy/canon_tasks/distribution.json)" = "7d902f7c3512b9b743679fb025f99f29e39f4bab" ] || hold distribution_tree_blob_mismatch 65
[ "$(gitq hash-object --no-filters -- deploy/canon_tasks/tasks.jsonl)" = "380b88568f95799858dab6b94a0ccece5f38bb3c" ] || hold manifest_worktree_blob_mismatch 65
[ "$(gitq hash-object --no-filters -- deploy/canon_tasks/distribution.json)" = "7d902f7c3512b9b743679fb025f99f29e39f4bab" ] || hold distribution_worktree_blob_mismatch 65

exec timeout --kill-after=3s 25s python3 -I -S -B -u - "$MF" "$DF" "$head" <<'PY'
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import sys

MF = Path(sys.argv[1])
DF = Path(sys.argv[2])
HEAD = sys.argv[3]
TASK_BLOB = "380b88568f95799858dab6b94a0ccece5f38bb3c"
DIST_BLOB = "7d902f7c3512b9b743679fb025f99f29e39f4bab"
EXPECTED_ROWS = 2154
EXPECTED_STATUS = {
    "open": 2096,
    "historical": 47,
    "paused_by_owner": 8,
    "verified_local_partial": 3,
}
EXPECTED_PRIORITY = {"P0": 72, "P1": 154, "P2": 32, "-": 1896}
EXPECTED_OWNER_COUNTS = {
    "code_razum": 541,
    "code_studii": 173,
    "models": 127,
    "web": 269,
    "nox_selfwork": 899,
    "HOLD": 117,
    "gated": 28,
}
LANES = set(EXPECTED_OWNER_COUNTS)

def git_blob(data):
    header = ("blob " + str(len(data)) + "\0").encode("ascii")
    return hashlib.sha1(header + data).hexdigest()

def out_map(label, counter):
    print(label + "=" + json.dumps(dict(sorted(counter.items())), ensure_ascii=False, sort_keys=True))

print("NOX_SLOT505_MANIFEST_DISTRIBUTION_PREFLIGHT")
print("branch=ops-activate commit=" + HEAD[:12] + " task_payloads_executed=0 queue_mutated=0")

task_raw = MF.read_bytes()
dist_raw = DF.read_bytes()
if len(task_raw) != 4862524 or git_blob(task_raw) != TASK_BLOB:
    print("HOLD manifest_bytes_or_blob_mismatch")
    sys.exit(65)
if len(dist_raw) != 38559 or git_blob(dist_raw) != DIST_BLOB:
    print("HOLD distribution_bytes_or_blob_mismatch")
    sys.exit(65)

task_lines = task_raw.splitlines()
if len(task_lines) != EXPECTED_ROWS:
    print("HOLD manifest_rows=" + str(len(task_lines)))
    sys.exit(65)

def parse_lane(lane):
    records = []
    errors = []
    for line_no in range(lane, len(task_lines), 3):
        try:
            row = json.loads(task_lines[line_no])
        except Exception:
            errors.append((line_no + 1, "json"))
            continue
        if not isinstance(row, dict):
            errors.append((line_no + 1, "row_type"))
            continue
        task_id = row.get("id")
        owner = row.get("owner")
        status = row.get("status")
        priority = row.get("priority")
        if not isinstance(task_id, str) or not task_id or task_id != task_id.strip():
            errors.append((line_no + 1, "id"))
            continue
        if not isinstance(owner, str) or owner not in LANES:
            errors.append((line_no + 1, "owner"))
            continue
        if not isinstance(status, str) or status not in EXPECTED_STATUS:
            errors.append((line_no + 1, "status"))
            continue
        if priority in (None, ""):
            priority = "-"
        if not isinstance(priority, str) or priority not in EXPECTED_PRIORITY:
            errors.append((line_no + 1, "priority"))
            continue
        records.append((task_id, owner, status, priority))
    return records, errors

with ThreadPoolExecutor(max_workers=3, thread_name_prefix="nox-reconcile") as pool:
    parsed = list(pool.map(parse_lane, range(3)))

records = [record for lane_records, _ in parsed for record in lane_records]
errors = [error for _, lane_errors in parsed for error in lane_errors]
ids = [record[0] for record in records]
duplicate_task_ids = len(ids) - len(set(ids))
rows_by_id = {record[0]: record for record in records}
status_counts = Counter(record[2] for record in records)
priority_counts = Counter(record[3] for record in records)
owner_counts = Counter(record[1] for record in records)
owner_status = {owner: Counter() for owner in LANES}
owner_priority = {owner: Counter() for owner in LANES}
for _, owner, status, priority in records:
    owner_status[owner][status] += 1
    owner_priority[owner][priority] += 1

try:
    distribution = json.loads(dist_raw)
except Exception:
    print("HOLD distribution_json_invalid")
    sys.exit(65)

roster = distribution.get("ids") if isinstance(distribution, dict) else None
counts = distribution.get("counts") if isinstance(distribution, dict) else None
priorities = distribution.get("priorities") if isinstance(distribution, dict) else None
cross_errors = []
distribution_ids = []
if not isinstance(roster, dict) or set(roster) != LANES:
    cross_errors.append("owner_keys")
else:
    for owner in sorted(LANES):
        owner_ids = roster.get(owner)
        if not isinstance(owner_ids, list) or any(not isinstance(value, str) for value in owner_ids):
            cross_errors.append("ids_type:" + owner)
            continue
        distribution_ids.extend(owner_ids)
        if len(owner_ids) != EXPECTED_OWNER_COUNTS[owner]:
            cross_errors.append("owner_count:" + owner)
        if not isinstance(counts, dict) or counts.get(owner) != len(owner_ids):
            cross_errors.append("distribution_count:" + owner)
        if not isinstance(priorities, dict) or not isinstance(priorities.get(owner), dict):
            cross_errors.append("priority_map:" + owner)
            continue
        expected = priorities[owner]
        if any(not isinstance(k, str) or not isinstance(v, int) for k, v in expected.items()):
            cross_errors.append("priority_values:" + owner)
            continue
        if dict(owner_priority[owner]) != expected:
            cross_errors.append("priority_mismatch:" + owner)
        for task_id in owner_ids:
            record = rows_by_id.get(task_id)
            if record is None:
                cross_errors.append("extra_id:" + owner)
            elif record[1] != owner:
                cross_errors.append("owner_mismatch:" + owner)
dist_duplicates = len(distribution_ids) - len(set(distribution_ids))
missing_ids = len(set(ids) - set(distribution_ids))
extra_ids = len(set(distribution_ids) - set(ids))
if dist_duplicates:
    cross_errors.append("distribution_duplicate_ids")
if missing_ids:
    cross_errors.append("missing_ids")
if extra_ids:
    cross_errors.append("extra_ids")
if not isinstance(distribution, dict) or distribution.get("total") != EXPECTED_ROWS:
    cross_errors.append("distribution_total")

registry_ok = (
    len(records) == EXPECTED_ROWS
    and duplicate_task_ids == 0
    and not errors
    and dict(status_counts) == EXPECTED_STATUS
    and dict(priority_counts) == EXPECTED_PRIORITY
    and dict(owner_counts) == EXPECTED_OWNER_COUNTS
    and not cross_errors
)
print("task_blob=" + TASK_BLOB + " distribution_blob=" + DIST_BLOB)
print("tasks=" + str(len(records)) + " unique_ids=" + str(len(set(ids))) +
      " duplicate_ids=" + str(duplicate_task_ids))
out_map("status_counts_manifest_only", status_counts)
out_map("priority_counts", priority_counts)
out_map("owner_counts", owner_counts)
print("distribution_ids=" + str(len(distribution_ids)) +
      " duplicate_ids=" + str(dist_duplicates) +
      " missing_from_distribution=" + str(missing_ids) +
      " extra_in_distribution=" + str(extra_ids))
print("distribution_status_field=false; status_totals_source=tasks.jsonl")
if errors:
    print("schema_errors=" + str(len(errors)) + " first_line=" + str(errors[0][0]) + " code=" + errors[0][1])
if cross_errors:
    print("distribution_crosscheck_errors=" + str(len(cross_errors)) +
          " first=" + cross_errors[0])
print("reconciliation=" + ("PASS" if registry_ok else "HOLD"))

# Candidate analysis slices only. HOLD, gated, and non-open records are excluded.
groups = {
    "lane_1_code": {"code_razum", "code_studii"},
    "lane_2_models_web": {"models", "web"},
    "lane_3_selfwork_staging_only": {"nox_selfwork"},
}
for label, owners in groups.items():
    selected = [record for record in records if record[1] in owners and record[2] == "open"]
    priorities_by_lane = Counter(record[3] for record in selected)
    print(label + "_open_candidates=" + str(len(selected)) +
          " priorities=" + json.dumps(dict(sorted(priorities_by_lane.items())), sort_keys=True))
excluded_hold_open = sum(1 for r in records if r[1] == "HOLD" and r[2] == "open")
excluded_gated_open = sum(1 for r in records if r[1] == "gated" and r[2] == "open")
excluded_nonopen = sum(1 for r in records if r[2] != "open")
print("excluded_open_hold=" + str(excluded_hold_open) +
      " excluded_open_gated=" + str(excluded_gated_open) +
      " excluded_nonopen=" + str(excluded_nonopen))
print("candidate_slices_are_not_execution_or_acceptance=true")
print("RESULT=PASS" if registry_ok else "RESULT=HOLD")
if not registry_ok:
    sys.exit(65)
PY
