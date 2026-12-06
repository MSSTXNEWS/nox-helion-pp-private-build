#!/bin/bash
set -eu
umask 077

# One-time, read-only manifest preflight. The poller captures stdout privately.
case "$(hostname | tr '[:upper:]' '[:lower:]')" in
  c.62038702) ;;
  *) echo "NOX_SLOT504_HOLD wrong_host"; exit 64 ;;
esac
test "$(date -u +%s)" -lt 1796774400 || { echo "NOX_SLOT504_HOLD expired"; exit 75; }

R=/workspace/nox
REPO="$R/control_repo"
test -d "$R" && test ! -L "$R" || { echo "NOX_SLOT504_HOLD no_workspace"; exit 78; }
test -d "$REPO" && test ! -L "$REPO" || { echo "NOX_SLOT504_HOLD no_control_repo"; exit 78; }
test "$(git -C "$REPO" branch --show-current)" = "ops-activate" || { echo "NOX_SLOT504_HOLD wrong_branch"; exit 78; }
git -C "$REPO" merge-base --is-ancestor 5dea0e4e738931e1d1505b05f0672c8db07cb008 HEAD || { echo "NOX_SLOT504_HOLD unexpected_checkout_lineage"; exit 78; }

M="$REPO/deploy/canon_tasks/tasks.jsonl"
test -f "$M" && test ! -L "$M" || { echo "NOX_SLOT504_HOLD no_manifest"; exit 78; }
BLOB="$(git -C "$REPO" hash-object -- deploy/canon_tasks/tasks.jsonl)"
test "$BLOB" = "380b88568f95799858dab6b94a0ccece5f38bb3c" || { echo "NOX_SLOT504_HOLD manifest_blob_mismatch"; exit 65; }

exec timeout 120s python3 -I -B - "$M" "$REPO" <<'PY'
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
import json
import os
import re
import subprocess
import sys

MANIFEST = Path(sys.argv[1])
REPO = Path(sys.argv[2])
EXPECTED_BYTES = 4862524
EXPECTED_ROWS = 2154
EXPECTED_STATUS = {
    "open": 2096,
    "historical": 47,
    "paused_by_owner": 8,
    "verified_local_partial": 3,
}
EXPECTED_PRIORITY = {"P0": 72, "P1": 154, "P2": 32, "UNSET": 1896}
EXPECTED_BLOB = "380b88568f95799858dab6b94a0ccece5f38bb3c"

print("NOX_SLOT504_CANONICAL_PREFLIGHT")
print("scope=tracked_source_reference_scan; task_payloads_executed=0; repo_files_written=0")

raw = MANIFEST.read_bytes()
if len(raw) != EXPECTED_BYTES:
    print("HOLD manifest_size_mismatch bytes=" + str(len(raw)))
    sys.exit(65)
lines = raw.splitlines()
if len(lines) != EXPECTED_ROWS:
    print("HOLD manifest_row_count_mismatch rows=" + str(len(lines)))
    sys.exit(65)

def parse_lane(lane):
    ids = []
    statuses = Counter()
    priorities = Counter()
    open_rows = []
    errors = []
    for line_no in range(lane, len(lines), 3):
        try:
            row = json.loads(lines[line_no])
        except Exception:
            errors.append((line_no + 1, "json"))
            continue
        if not isinstance(row, dict):
            errors.append((line_no + 1, "row_type"))
            continue
        task_id = row.get("id")
        status = row.get("status")
        priority = row.get("priority")
        if not isinstance(task_id, str) or not task_id or task_id != task_id.strip():
            errors.append((line_no + 1, "id"))
            continue
        if status not in EXPECTED_STATUS:
            errors.append((line_no + 1, "status"))
            continue
        if priority in (None, ""):
            priority = "UNSET"
        if priority not in EXPECTED_PRIORITY:
            errors.append((line_no + 1, "priority"))
            continue
        ids.append(task_id)
        statuses[status] += 1
        priorities[priority] += 1
        if status == "open":
            open_rows.append((priority, task_id))
    return ids, statuses, priorities, open_rows, errors

with ThreadPoolExecutor(max_workers=3, thread_name_prefix="nox-preflight") as pool:
    lanes = list(pool.map(parse_lane, range(3)))

all_ids = []
status_counts = Counter()
priority_counts = Counter()
open_rows = []
errors = []
for ids, statuses, priorities, rows, lane_errors in lanes:
    all_ids.extend(ids)
    status_counts.update(statuses)
    priority_counts.update(priorities)
    open_rows.extend(rows)
    errors.extend(lane_errors)

duplicates = len(all_ids) - len(set(all_ids))
status_ok = dict(status_counts) == EXPECTED_STATUS
priority_ok = dict(priority_counts) == EXPECTED_PRIORITY
registry_ok = (
    len(all_ids) == EXPECTED_ROWS
    and duplicates == 0
    and not errors
    and status_ok
    and priority_ok
)
print("manifest_blob=" + EXPECTED_BLOB)
print("records=" + str(len(all_ids)) + " unique_ids=" + str(len(set(all_ids))) + " duplicate_ids=" + str(duplicates))
print("status_counts=" + json.dumps(dict(sorted(status_counts.items())), sort_keys=True))
print("priority_counts=" + json.dumps(dict(sorted(priority_counts.items())), sort_keys=True))
print("manifest_integrity=" + ("PASS" if registry_ok else "HOLD"))
if errors:
    print("schema_errors=" + str(len(errors)) + " first_error_line=" + str(errors[0][0]) + " code=" + errors[0][1])
if not registry_ok:
    sys.exit(65)

# Deterministic three-lane plan for open IDs; this writes no queue and runs no task.
rank = {"P0": 0, "P1": 1, "P2": 2, "UNSET": 3}
planned = [{"count": 0, "priority": Counter()} for _ in range(3)]
for index, (priority, task_id) in enumerate(sorted(open_rows, key=lambda x: (rank[x[0]], x[1]))):
    lane = index % 3
    planned[lane]["count"] += 1
    planned[lane]["priority"][priority] += 1
for lane, item in enumerate(planned, 1):
    print("planned_lane_" + str(lane) + "_open=" + str(item["count"]) +
          " by_priority=" + json.dumps(dict(sorted(item["priority"].items())), sort_keys=True))

# Scan tracked source/test files as data only. No project modules are imported or executed.
result = subprocess.run(
    ["git", "-C", str(REPO), "ls-files", "-z"],
    capture_output=True,
    timeout=15,
    check=True,
)
suffixes = {
    ".py", ".pyi", ".sh", ".bash", ".js", ".mjs", ".cjs", ".ts", ".tsx",
    ".jsx", ".go", ".rs", ".java", ".c", ".h", ".cc", ".cpp", ".cs",
    ".rb", ".php", ".sql", ".vue", ".svelte",
}
skip_parts = {
    ".git", "vendor", "node_modules", "dist", "build", "venv",
    ".venv", "__pycache__", "third_party", "fixtures",
}
test_parts = {"test", "tests", "testing", "spec", "specs"}
files = []
skipped = 0
total_bytes = 0
for raw_path in result.stdout.split(b"\0"):
    if not raw_path:
        continue
    path = os.fsdecode(raw_path)
    pure = PurePosixPath(path)
    parts = [part.lower() for part in pure.parts]
    if pure.suffix.lower() not in suffixes or any(part in skip_parts for part in parts):
        continue
    full = REPO / path
    try:
        if full.is_symlink() or not full.is_file():
            skipped += 1
            continue
        size = full.stat().st_size
    except OSError:
        skipped += 1
        continue
    if size > 2000000 or total_bytes + size > 256000000:
        skipped += 1
        continue
    total_bytes += size
    is_test = any(part in test_parts for part in parts) or pure.name.lower().startswith("test_") or "_test." in pure.name.lower()
    files.append((path, size, is_test))

task_ids = sorted(all_ids, key=lambda value: (-len(value), value))
alternation = "|".join(re.escape(value) for value in task_ids)
pattern = re.compile(r"(?<![A-Za-z0-9-])(" + alternation + r")(?![A-Za-z0-9-])")

def scan_files(lane):
    mine = files[lane::3]
    source_refs = Counter()
    test_refs = Counter()
    scanned = 0
    byte_count = 0
    read_errors = 0
    for path, size, is_test in mine:
        try:
            text = (REPO / path).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            read_errors += 1
            continue
        scanned += 1
        byte_count += size
        target = test_refs if is_test else source_refs
        for match in pattern.finditer(text):
            target[match.group(1)] += 1
    return source_refs, test_refs, scanned, byte_count, read_errors

with ThreadPoolExecutor(max_workers=3, thread_name_prefix="nox-source-scan") as pool:
    scans = list(pool.map(scan_files, range(3)))

source_refs = Counter()
test_refs = Counter()
scanned_files = scanned_bytes = read_errors = 0
for source, tests, count, byte_count, errors_count in scans:
    source_refs.update(source)
    test_refs.update(tests)
    scanned_files += count
    scanned_bytes += byte_count
    read_errors += errors_count

source_ids = set(source_refs)
test_ids = set(test_refs)
print("source_scan_files=" + str(scanned_files) + " bytes=" + str(scanned_bytes) +
      " skipped_by_bounds_or_io=" + str(skipped + read_errors))
print("exact_id_refs_source=" + str(len(source_ids)) +
      " exact_id_refs_tests=" + str(len(test_ids)) +
      " in_both=" + str(len(source_ids & test_ids)) +
      " no_source_or_test_ref=" + str(len(set(all_ids) - source_ids - test_ids)))
for lane, (source, tests, count, byte_count, errors_count) in enumerate(scans, 1):
    print("scan_lane_" + str(lane) + "_files=" + str(count) +
          " ids_source=" + str(len(source)) + " ids_tests=" + str(len(tests)))
print("reference_hits_are_not_implementation_or_acceptance=true")
print("execution_started=false; queue_mutated=false; downloads=none; services_touched=none")
print("RESULT=PASS" if read_errors == 0 else "RESULT=PARTIAL_READ_ERRORS")
PY
