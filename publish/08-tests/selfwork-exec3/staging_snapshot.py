"""Read-only adapter: project a Selfwork legacy queue row into a versioned packet."""
from argparse import ArgumentParser
import json
import sys
from contracts import run_id, solver_view, task_packet

MAX_INPUT = 96 * 1024
FIELDS = ("task_id", "canon_id", "source_file_id", "source_revision", "export_sha256",
          "base_commit", "expected", "failure_example", "acceptance_ids", "tools")

def _value(row, names, message):
    present = [row[n] for n in names if n in row and row[n] not in ("", None)]
    if not present:
        raise ValueError(f"{message}: absent")
    if any(v != present[0] for v in present[1:]):
        raise ValueError(f"{message}: conflicting aliases")
    return present[0]

def snapshot(document):
    if not isinstance(document, dict):
        raise ValueError("input must be a JSON object")
    if set(document) - {"row", "contract", "previous_packet"}:
        raise ValueError("unexpected envelope field")
    row, metadata = document.get("row"), document.get("contract")
    if not isinstance(row, dict) or not isinstance(metadata, dict):
        raise ValueError("row and contract must be objects")
    if set(metadata) - set(FIELDS):
        raise ValueError("unexpected contract field")
    goal = _value(row, ("desc", "описание", "title", "task"), "goal")
    paths = _value(row, ("files", "файлы"), "files")
    if isinstance(paths, str):
        paths = [paths]
    legacy_id = row.get("id")
    packet = task_packet(**metadata, scope=paths, goal=goal)
    if legacy_id is not None and legacy_id != packet["public"]["task_id"]:
        raise ValueError("legacy row ID mismatch")
    previous = document.get("previous_packet")
    if previous is None:
        change = "NEW"
    else:
        previous_view = solver_view(previous)
        if previous_view["task_id"] != packet["public"]["task_id"]:
            raise ValueError("previous snapshot belongs to another task")
        change = "UNCHANGED" if previous["spec_sha256"] == packet["spec_sha256"] else "DRIFT"
    return {"schema": "nox.selfwork.dry-run.v1", "state": "PROPOSED",
            "change": change, "run_id": run_id(packet), "packet": packet,
            "solver_view": solver_view(packet), "queue_written": False, "code_executed": False}

def _object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON field")
        out[key] = value
    return out

def _invalid_constant(_):
    raise ValueError("nonfinite JSON value")

def main(argv=None):
    argparse = ArgumentParser(description=__doc__)
    argparse.parse_args(argv)
    try:
        # Metadata only; a Drive export's exact byte hash must come from its trusted caller.
        data = sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(data) > MAX_INPUT:
            raise ValueError("input too large")
        d = json.loads(data, object_pairs_hook=_object, parse_constant=_invalid_constant)
        result = snapshot(d)
    except (ValueError, KeyError, TypeError, RecursionError):
        print('{"state":"BLOCKED","error":"invalid snapshot input","queue_written":false,"code_executed":false}')
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
