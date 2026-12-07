#!/usr/bin/env python3
"""NOX v12.4 identity observer: old+new entities get stable typed IDs.

Passive CPU-only companion to the existing owner, queue, S03 and COMBANK.
It NEVER loads weights, writes source code, invokes a task, grants permissions,
restores a service, executes inbound JSON, changes the live registry, or claims
that a registered capability is working. To run continuously, install the
separate reviewed Supervisor configuration after an actual K1 acceptance.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import time

SCHEMA = "nox.identity.observer.v12.4"
MAX_BASE = 8_000_000
MAX_SCAN = 25_000
MAX_INPUT = 3_000_000
MAX_AST = 350_000
MAX_JOURNAL = 60_000_000
MAX_RECENT_PROBLEMS = 80
VALID_ID = re.compile(r"^[A-Z][A-Z0-9]{0,15}(?:-(?:[A-Z]{2,9}-)?[0-9]{2,10}|[0-9]{2,10})$")
SAFE_PROGRAM = re.compile(r"^[A-Za-z0-9_.-]{1,110}$")
SAFE_NAME = re.compile(r"^[^\x00-\x1f\x7f]{1,400}$")
SUFFIX = re.compile(r"([0-9]{2,10})$")
EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".sh", ".mjs",
              ".cjs", ".rs", ".go", ".c", ".h", ".cpp", ".hpp",
              ".md", ".yml", ".yaml", ".html", ".css", ".toml"}
OBSERVE_ONLY = "SOURCE_OBSERVED_NOT_RUNTIME_VERIFIED"

def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def canonical_json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)

def digest(obj):
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()

def fnv32(s):
    # ID alphabet is ASCII; must match the existing 64-bit JS registry.
    h = 2166136261
    for b in s.encode("ascii"):
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h

def code64(ns, identity, namespaces):
    if not VALID_ID.fullmatch(identity) or ns not in namespaces:
        raise ValueError("ID_OR_NAMESPACE_INVALID")
    return "0x" + format((int(namespaces[ns]) << 32) | fnv32(identity), "012x")

def read_regular(path, max_bytes=MAX_INPUT):
    path = Path(path)
    try:
        # Atomic fd-based trust check: no symlink swap between lstat and open.
        fd = os.open(str(path), os.O_RDONLY | os.O_NONBLOCK |
                     getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size > max_bytes:
                raise ValueError("BAD_SOURCE_TYPE_OR_SIZE:" + path.name)
            raw = f.read(max_bytes + 1)
        if len(raw) > max_bytes:
            raise ValueError("SOURCE_EXCEEDS_BUDGET")
        return raw
    except FileNotFoundError:
        raise ValueError("SOURCE_NOT_FOUND:" + str(path))

def load_json(path, max_bytes=MAX_INPUT):
    obj = json.loads(read_regular(path, max_bytes))
    return obj

def atomic(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".nox-id-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(canonical_json(obj) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
        try:
            dfd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        except OSError:
            pass
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def clean(text, maximum=180):
    if not isinstance(text, str):
        raise ValueError("NON_STRING_IDENTITY_FIELD")
    text = text.strip()
    if not text or len(text) > maximum or not SAFE_NAME.fullmatch(text):
        raise ValueError("UNSAFE_IDENTITY_FIELD")
    return text

def safe_path(path):
    if not isinstance(path, str) or not path or len(path) > 400:
        raise ValueError("INVALID_SOURCE_PATH")
    if "\\" in path or "\x00" in path:
        raise ValueError("WINDOWS_OR_CONTROL_SOURCE_PATH")
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0] == ".":
        raise ValueError("OUT_OF_SCOPE_SOURCE_PATH")
    return p.as_posix()

def validate_base(raw):
    if not isinstance(raw, dict) or raw.get("schema") != "nox.supercode.registry.v12.4":
        raise ValueError("UNKNOWN_BASE_REGISTRY")
    namespaces = raw.get("namespace_codes")
    entries = raw.get("entries")
    if not isinstance(namespaces, dict) or not isinstance(entries, list):
        raise ValueError("INVALID_REGISTRY_SCHEMA")
    seen_ids, seen_codes, keys, maxima = set(), set(), {}, {}
    codes = list(namespaces.values())
    if not all(isinstance(v, int) and 0 < v < 65536 for v in codes) or len(codes) != len(set(codes)):
        raise ValueError("DUPLICATE_NAMESPACE_CODES")
    for e in entries:
        if not isinstance(e, dict):
            raise ValueError("INVALID_REGISTRY_ENTRY")
        ns, identity = e.get("ns"), e.get("id")
        if ns not in namespaces or not isinstance(identity, str) or not VALID_ID.fullmatch(identity):
            raise ValueError("INVALID_ENTITY_ID:" + str(identity))
        expected = code64(ns, identity, namespaces)
        if e.get("code64") != expected:
            raise ValueError("BAD_NUMERIC_CODE:" + identity)
        if identity in seen_ids or expected in seen_codes:
            raise ValueError("DUPLICATE_ID_OR_CODE:" + identity)
        seen_ids.add(identity)
        seen_codes.add(expected)
        n = SUFFIX.search(identity)
        if n:
            maxima[ns] = max(maxima.get(ns, 0), int(n.group(1)))
        if ns == "MOD":
            keys["model_map:" + clean(e.get("name", ""))] = identity
        if ns == "SRC" and e.get("source_path"):
            keys["git:" + safe_path(e["source_path"])] = identity
        if ns == "SVC" and str(e.get("name", "")).startswith("Supervisor="):
            s = e["name"].split("Supervisor=", 1)[1].split()[0]
            keys["manifest:" + clean(s)] = identity
        if ns == "AUTO":
            keys["policy:" + identity] = identity
    return {"entries": entries, "namespaces": namespaces, "ids": seen_ids,
            "codes": seen_codes, "keys": keys, "maxima": maxima}

def empty_state(base_hash):
    return {"schema": SCHEMA, "base_sha256": base_hash, "objects": {},
            "next": {}, "seq": 0, "chain": "0"*64,
            "sources": {}, "summary": {}, "last_scan": None}

def replay_events(journal, state, namespaces, strict=True):
    """Verify hash chain; heal crash after journal fsync but before snapshot."""
    if not journal.exists():
        if state.get("seq", 0):
            raise ValueError("MISSING_EXISTING_JOURNAL")
        return state
    if journal.stat().st_size > MAX_JOURNAL:
        raise ValueError("JOURNAL_EXCEEDS_BUDGET_REQUIRES_ARCHIVE")
    seq, prev, newer = 0, "0"*64, []
    with open(journal, "r", encoding="utf-8") as f:
        for line in f:
            if not line.endswith("\n"):
                raise ValueError("TRUNCATED_EVENT_LINE")
            ev = json.loads(line)
            header = {k:v for k,v in ev.items() if k != "chain"}
            current = hashlib.sha256((prev + "\n" + canonical_json(header)).encode()).hexdigest()
            seq += 1
            if ev.get("seq") != seq or ev.get("prev") != prev or ev.get("chain") != current:
                raise ValueError("JOURNAL_CHAIN_CONFLICT")
            if code64("EVT", ev["id"], namespaces) != ev.get("code64"):
                raise ValueError("JOURNAL_ID_CODE_INVALID")
            prev = current
            if seq > state.get("seq", 0):
                newer.append(ev)
    if state.get("seq", 0) > seq:
        raise ValueError("SNAPSHOT_AHEAD_OF_JOURNAL")
    if state.get("seq", 0) == seq and state.get("chain", "0"*64) != prev:
        raise ValueError("SNAPSHOT_HASH_MISMATCH")
    for ev in newer:
        after = ev.get("after")
        if not isinstance(after, dict) or not VALID_ID.fullmatch(ev.get("entity_id", "")):
            raise ValueError("BAD_JOURNAL_MUTATION")
        state["objects"][ev["entity_id"]] = after
        state["seq"], state["chain"] = ev["seq"], ev["chain"]
    return state

def state_load(state_dir, base_hash, base):
    path = state_dir / "snapshot.json"
    if path.exists():
        obj = load_json(path, MAX_JOURNAL)
        if not isinstance(obj, dict) or obj.get("schema") != SCHEMA:
            raise ValueError("UNKNOWN_SNAPSHOT_SCHEMA")
        if obj.get("base_sha256") != base_hash:
            # Base changes do not discard identities; check for stolen IDs below.
            obj["base_previous_sha256"] = obj.get("base_sha256")
            obj["base_sha256"] = base_hash
    else:
        obj = empty_state(base_hash)
    obj = replay_events(state_dir / "events.jsonl", obj, base["namespaces"])
    occupied = set(base["ids"])
    occupied_codes = set(base["codes"])
    for identity, e in obj["objects"].items():
        if identity != e.get("id"):
            raise ValueError("OBJECT_KEY_MISMATCH")
        code = code64(e["ns"], identity, base["namespaces"])
        if code != e.get("code64"):
            raise ValueError("OBJECT_CODE_MISMATCH:" + identity)
        if identity in base["ids"] and e.get("source_layer") != "base":
            raise ValueError("DYNAMIC_OBJECT_STOLE_BASE_ID:" + identity)
        if code in occupied_codes and identity not in base["ids"]:
            raise ValueError("DYNAMIC_CODE_COLLISION")
        occupied.add(identity)
        occupied_codes.add(code)
    return obj

def observed(ns, name, key, revision, scope, source_kind, **extra):
    name, key = clean(name, 400), clean(key, 400)
    if len(revision) > 130:
        raise ValueError("REVISION_TOO_LONG")
    d = {"ns": ns, "name": name, "key": key, "revision": str(revision),
         "scope": scope, "kind": source_kind}
    for k in ("source_id", "parent_id", "status", "git_blob", "model_path", "role",
              "pid", "source_sha"):
        if k in extra and extra[k] is not None:
            v = extra[k]
            d[k] = clean(v, 300) if isinstance(v, str) else v
    d["fingerprint"] = digest({k:v for k,v in d.items() if k not in ("fingerprint", "pid", "status")})
    return d

def model_scan(base_dir):
    path = base_dir / "deploy/model_map.json"
    raw = read_regular(path, MAX_BASE)
    content = json.loads(raw)
    if not isinstance(content, list) or len(content) > 500:
        raise ValueError("INVALID_MODEL_MAP")
    out = []
    names = set()
    for r in content:
        if not isinstance(r, dict):
            raise ValueError("INVALID_MODEL_ROW")
        name = clean(r.get("name"))
        if name in names:
            raise ValueError("DUPLICATE_MODEL_NAME")
        names.add(name)
        relative = safe_path(r.get("path"))
        out.append(observed("MOD", name, "model_map:" + name,
             digest(r), "model_map", "DECLARED_MODEL_NOT_LOADED",
             model_path=relative, role=r.get("fn_role", "UNDEFINED")))
    return out, hashlib.sha256(raw).hexdigest()

def manifest_scan(base_dir):
    path = base_dir / "deploy/nox_autonomic_full_boot_v12.json"
    raw = read_regular(path, MAX_BASE)
    obj = json.loads(raw)
    rows = obj.get("services") if isinstance(obj, dict) else None
    if not isinstance(rows, list) or len(rows) > 200:
        raise ValueError("INVALID_SERVICE_MANIFEST")
    out, seen = [], set()
    for r in rows:
        name = clean(r.get("name"))
        if not SAFE_PROGRAM.fullmatch(name) or name in seen:
            raise ValueError("SERVICE_NAME_INVALID_OR_DUPLICATED")
        seen.add(name)
        out.append(observed("SVC", name, "manifest:" + name, digest(r),
                            "manifest", "DECLARED_SERVICE_NOT_RUNNING"))
    return out, hashlib.sha256(raw).hexdigest()

def git_scan(repo_dir, include_functions=False):
    if not (repo_dir / ".git").exists():
        raise ValueError("GIT_CHECKOUT_NOT_FOUND")
    try:
        p = subprocess.run(["git", "-C", str(repo_dir), "ls-tree", "-rz", "HEAD"],
                           capture_output=True, timeout=16, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ValueError("GIT_READONLY_SCAN_FAILED") from e
    if p.returncode != 0 or len(p.stdout) > 5_000_000:
        raise ValueError("GIT_TREE_READ_FAILED")
    out, extra, seen = [], [], set()
    count = 0
    for item in p.stdout.split(b"\0"):
        if not item:
            continue
        count += 1
        if count > MAX_SCAN:
            raise ValueError("GIT_SOURCE_SCAN_COUNT_TOO_LARGE")
        try:
            meta, raw_path = item.split(b"\t", 1)
            mode, kind, sha = meta.decode("ascii").split(" ")
            path = safe_path(raw_path.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            raise ValueError("INVALID_GIT_PATH_OR_BLOB") from e
        if path in seen:
            raise ValueError("DUPLICATED_GIT_PATH")
        seen.add(path)
        if mode == "160000" or kind != "blob":
            continue
        if not re.fullmatch(r"[a-f0-9]{40,64}", sha):
            raise ValueError("BAD_GIT_BLOB_SHA")
        out.append(observed("SRC", path, "git:" + path, sha, "git_tree",
                            "TRACKED_SOURCE_NOT_DEPLOYED", git_blob=sha))
        if not include_functions or PurePosixPath(path).suffix != ".py":
            continue
        full = (repo_dir / path)
        if full.is_symlink() or not full.is_file() or full.stat().st_size > MAX_AST:
            continue
        try:
            tree = ast.parse(read_regular(full, MAX_AST).decode("utf-8"))
        except (SyntaxError, UnicodeError, OSError, ValueError):
            continue
        def walk(nodes, parent=""):
            for node in nodes:
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    qualifier = parent + "." + node.name if parent else node.name
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        name = (path + "::" + qualifier)
                        if len(name) <= 180:
                            version = hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()
                            extra.append(observed("CFN", name, "function:" + name,
                                version, "code_symbols", "AST_SYMBOL_NOT_EXECUTION"))
                    walk(node.body, qualifier)
        walk(tree.body)
        if len(extra) > MAX_SCAN:
            raise ValueError("AST_SYMBOL_COUNT_TOO_LARGE")
    return out, extra, digest([(x["key"], x["revision"]) for x in out])

def supervisor_scan():
    try:
        p = subprocess.run(["supervisorctl", "status"], capture_output=True,
                           text=True, timeout=8, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ValueError("SUPERVISOR_READ_ONLY_UNAVAILABLE") from e
    if p.returncode != 0:
        raise ValueError("SUPERVISOR_UNAVAILABLE")
    out, seen = [], set()
    for line in p.stdout.splitlines()[:1000]:
        terms = line.split()
        if len(terms) < 2:
            continue
        name, status = terms[:2]
        if not SAFE_PROGRAM.fullmatch(name) or name in seen:
            continue
        seen.add(name)
        m = re.search(r"\bpid\s+(\d+)\b", line)
        out.append(observed("PROC", name, "supervisor:" + name,
                    digest({"name": name, "status": status}), "supervisor",
                    "SUPERVISOR_STATUS_NOT_SEMANTIC_HEALTH",
                    status=status, pid=int(m.group(1)) if m else None))
    return out, digest([(o["key"], o["revision"]) for o in out])

def task_scan(root):
    path = root / "state/selfwork/queue.jsonl"
    raw = read_regular(path, MAX_BASE)
    out, seen = [], set()
    for line in raw.splitlines()[:10000]:
        if not line.strip():
            continue
        obj = json.loads(line)
        if not isinstance(obj, dict):
            continue
        original = obj.get("task_id") or obj.get("TaskID") or obj.get("id")
        revision = obj.get("revision") or obj.get("rev") or obj.get("source_revision")
        if not isinstance(original, str) or not isinstance(revision, (str, int)):
            continue
        # The queue's TaskID is immutable. TRUN is observational, never a new task.
        original = clean(original)
        revision = clean(str(revision))
        key = "taskrun:" + original + "@" + revision
        if key in seen:
            continue
        seen.add(key)
        out.append(observed("TRUN", original, key, revision, "task_queue",
                 "QUEUE_RECORD_NOT_ACCEPTANCE", source_id=original))
    if len(raw.splitlines()) > 10000:
        raise ValueError("TASK_QUEUE_MORE_THAN_10000_LINES")
    return out, hashlib.sha256(raw).hexdigest()

def event_scan(path, base):
    blob = load_json(path, MAX_INPUT)
    if not isinstance(blob, dict) or blob.get("schema") != "nox.identity.events.v12" \
            or not isinstance(blob.get("entities"), list):
        raise ValueError("INVALID_PRODUCER_EVENT_SCHEMA")
    entities = blob["entities"]
    if len(entities) > 2500:
        raise ValueError("EVENT_BATCH_TOO_LARGE")
    out = []
    for r in entities:
        if not isinstance(r, dict):
            raise ValueError("INVALID_EVENT_ENTITY")
        ns = r.get("category")
        unexpected = ns not in base["namespaces"]
        if unexpected:
            ns = "DISC"
        key = clean(r.get("source_key"), 400)
        title = clean(r.get("name"))
        rev = clean(str(r.get("source_revision", "UNVERIFIED")), 120)
        kind = "PROVISIONAL_HOLD_UNKNOWN_CATEGORY" if unexpected else "EXTERNAL_SOURCE_PROPOSAL_NOT_AUTHORIZED"
        ob = observed(ns, title, "external:" + key, rev, "owner_events", kind,
                      source_id=r.get("original_id") if isinstance(r.get("original_id"), str) else None)
        if unexpected:
            ob["proposed_category"] = clean(str(r.get("category", "UNKNOWN")), 60)
        out.append(ob)
    return out, digest([e["fingerprint"] for e in out])

def sequence_id(ns, n):
    width = {"SRC": 4, "CFN": 6, "DISC": 6, "EVT": 8, "TRUN": 6,
             "PROC": 6, "ADP": 6, "EDGE": 6}.get(ns, 3)
    if n > 10**max(width, 10) - 1:
        raise ValueError("ID_SEQUENCE_EXHAUSTED")
    return ns + "-" + str(n).zfill(width)

def indexes(base, state):
    keys = dict(base["keys"])
    ids = set(base["ids"])
    codes = set(base["codes"])
    maxima = dict(base["maxima"])
    for ns, n in state.get("next", {}).items():
        maxima[ns] = max(maxima.get(ns, 0), int(n))
    for identity, item in state["objects"].items():
        ids.add(identity)
        codes.add(item["code64"])
        keys[item["key"]] = identity
        n = SUFFIX.search(identity)
        if n:
            maxima[item["ns"]] = max(maxima.get(item["ns"], 0), int(n.group(1)))
    return keys, ids, codes, maxima

def reconcile(base, state, scans, at):
    """scans: [(scope, observations, source_sha)] of validated COMPLETE scopes."""
    keys, ids, codes, maxima = indexes(base, state)
    changes, problems = [], []
    for scope, rows, sha in scans:
        actual = set()
        for o in sorted(rows, key=lambda x:x["key"]):
            if o["key"] in actual:
                raise ValueError("DUPLICATE_SOURCE_KEY:" + o["key"])
            actual.add(o["key"])
            ns = o["ns"]
            if ns not in base["namespaces"]:
                raise ValueError("UNDECLARED_NAMESPACE")
            identity = keys.get(o["key"])
            if identity is None:
                maxima[ns] = maxima.get(ns, 0) + 1
                identity = sequence_id(ns, maxima[ns])
                code = code64(ns, identity, base["namespaces"])
                if identity in ids or code in codes:
                    raise ValueError("NUMERIC_COLLISION_REVIEW:" + identity)
                ids.add(identity); codes.add(code); keys[o["key"]] = identity
                item = {"id": identity, "ns": ns, "name": o["name"],
                        "key": o["key"], "code64": code, "source_layer": "overlay",
                        "aliases": [], "first_seen": at, "last_seen": at,
                        "last_revision": o["revision"], "last_fingerprint": o["fingerprint"],
                        "scope": scope, "evidence_kind": o["kind"],
                        "state": "PROPOSED_SOURCE_OBSERVED",
                        "source_id": o.get("source_id"),
                        "status": o.get("status", "UNKNOWN"),
                        "last_pid": o.get("pid")}
                # A similar name is a clue, NOT proof of semantic equality.
                name_matches = [v for v in base["entries"] if v["ns"] == ns
                                and v.get("name") == o["name"] and v["id"] != identity]
                if name_matches:
                    item["state"] = "DUPLICATE_REVIEW_REQUIRED"
                    item["possible_duplicate_of"] = [v["id"] for v in name_matches[:8]]
                    problems.append({"code": "DUPLICATE_REVIEW", "id": identity})
                changes.append(("DISCOVERED", identity, item))
            else:
                e = state["objects"].get(identity)
                if e is None:
                    # Historical code64 is never overwritten; track an observation.
                    original = next((v for v in base["entries"] if v["id"] == identity), None)
                    if original is None:
                        raise ValueError("IDENTITY_INDEX_CORRUPT")
                    e = {"id": identity, "ns": ns, "name": original.get("name", o["name"]),
                         "key": o["key"], "code64": original["code64"],
                         "source_layer": "base", "aliases": [], "first_seen": at,
                         "last_seen": at, "scope": scope,
                         "state": "BASE_SOURCE_OBSERVED_NOT_RUNTIME_VERIFIED"}
                    changes.append(("FIRST_OBSERVATION", identity, e))
                else:
                    e = dict(e)
                old_name = e.get("name")
                if old_name != o["name"]:
                    aliases = list(e.get("aliases", []))
                    if old_name not in aliases:
                        aliases.append(old_name)
                    e["aliases"] = aliases[-64:]
                    e["name"] = o["name"]
                    changes.append(("RENAMED_SAME_TRUSTED_SOURCE_KEY", identity, e))
                if e.get("last_fingerprint") != o["fingerprint"] and not any(
                         x[1] == identity for x in changes):
                    changes.append(("SOURCE_REVISION_CHANGED", identity, e))
                if e.get("state") == "ABSENT_ON_SUCCESSFUL_SCAN":
                    e["state"] = "REAPPEARED_SOURCE_OBSERVED"
                    if not any(x[1] == identity for x in changes):
                        changes.append(("REAPPEARED", identity, e))
                item = e
            item["last_seen"] = at
            item["last_revision"] = o["revision"]
            item["last_fingerprint"] = o["fingerprint"]
            item["scope"] = scope
            item["evidence_kind"] = o["kind"]
            item["status"] = o.get("status", "UNKNOWN")
            item["last_pid"] = o.get("pid")
            item["source_id"] = o.get("source_id", item.get("source_id"))
            item["source_layer"] = item.get("source_layer", "overlay")
            state["objects"][identity] = item
        # An absent source is not deleted. A FAILED scan is never in scans.
        # External event batches are DELTAS, not complete inventories.
        if scope == "owner_events":
            state["sources"][scope] = {"sha256": sha, "time": at, "count": len(actual),
                                        "read_status": "DELTA_BATCH"}
            continue
        for identity, old in list(state["objects"].items()):
            # Producer event batches are deltas, not complete source inventories.
            if old.get("scope") != scope or old.get("key") in actual:
                continue
            if old.get("state") == "ABSENT_ON_SUCCESSFUL_SCAN":
                continue
            update = dict(old, state="ABSENT_ON_SUCCESSFUL_SCAN",
                          last_missing_observation=at)
            state["objects"][identity] = update
            changes.append(("ABSENT_NOT_DELETED", identity, update))
        state["sources"][scope] = {"sha256": sha, "time": at, "count": len(actual),
                                    "read_status": "COMPLETE"}
    # Take the final object image after multiple changes to one identity.
    by_id, order = {}, []
    for kind, identity, item in changes:
        if identity not in by_id:
            order.append(identity)
        by_id[identity] = (kind, dict(state["objects"][identity]))
    state["next"] = maxima
    state["last_scan"] = at
    return [dict(action=by_id[i][0], entity_id=i, after=by_id[i][1]) for i in order], problems

def write_event_batch(journal, state, entries, namespaces):
    if not entries:
        return
    journal.parent.mkdir(parents=True, exist_ok=True)
    prev = state["chain"]
    seq = int(state["seq"])
    with open(journal, "a", encoding="utf-8") as f:
        for e in entries:
            seq += 1
            label = sequence_id("EVT", seq)
            header = dict(e, schema="nox.identity.event.v12", id=label, seq=seq,
                          ts=stamp(), prev=prev, code64=code64("EVT", label, namespaces))
            h = hashlib.sha256((prev + "\n" + canonical_json(header)).encode()).hexdigest()
            record = dict(header, chain=h)
            f.write(canonical_json(record) + "\n")
            prev = h
        f.flush(); os.fsync(f.fileno())
    state["seq"], state["chain"] = seq, prev

def validate_state(base, state):
    entries = state["objects"]
    if not isinstance(entries, dict):
        raise ValueError("MALFORMED_IDENTITY_STATE")
    ids = set(base["ids"])
    codes = set(base["codes"])
    for identity, row in entries.items():
        if identity != row.get("id"):
            raise ValueError("STATE_ID_MISMATCH")
        code = code64(row["ns"], identity, base["namespaces"])
        if row.get("code64") != code:
            raise ValueError("STATE_CODE_MISMATCH:" + identity)
        if identity in base["ids"] and row.get("source_layer") != "base":
            raise ValueError("STOLEN_BASE_ID:" + identity)
        if code in codes and identity not in base["ids"]:
            raise ValueError("OVERLAY_DUPLICATE_CODE:" + identity)
        ids.add(identity); codes.add(code)
    return True

def read_locked(root, registry_path, include_functions=False, include_supervisor=False,
                include_tasks=False, event_input=None, plan=False, max_changes=10000,
                export_passport=False):
    registry = load_json(registry_path, MAX_BASE)
    base = validate_base(registry)
    base_hash = hashlib.sha256(read_regular(registry_path, MAX_BASE)).hexdigest()
    state_dir = root / "state/nox_identity_v12"
    if not plan:
        state_dir.mkdir(parents=True, exist_ok=True)
    lockfile = state_dir / "identity.lock"
    # The canonical baseline is code-owned, while runtime observations are
    # a derived journal. Never alter the base registry from source watchers.
    # --plan never creates even a lock file, but may read an existing snapshot.
    if plan:
        from contextlib import nullcontext
        lock_context = nullcontext()
    else:
        lock_context = open(lockfile, "a")
    with lock_context as lock:
        if lock is not None:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        current = state_load(state_dir, base_hash, base)
        scans, errors = [], []
        base_dir = registry_path.parent.parent
        try:
            x, sha = model_scan(base_dir)
            scans.append(("model_map", x, sha))
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
            errors.append({"scope": "model_map", "error": str(e)})
        try:
            x, sha = manifest_scan(base_dir)
            scans.append(("manifest", x, sha))
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
            errors.append({"scope": "manifest", "error": str(e)})
        try:
            files, symbols, sha = git_scan(base_dir, include_functions)
            scans.append(("git_tree", files, sha))
            if include_functions:
                scans.append(("code_symbols", symbols,
                              digest([(s["key"], s["revision"]) for s in symbols])))
        except (OSError, ValueError) as e:
            errors.append({"scope": "git_tree", "error": str(e)})
        if include_supervisor:
            try:
                x, sha = supervisor_scan()
                scans.append(("supervisor", x, sha))
            except (OSError, ValueError) as e:
                errors.append({"scope": "supervisor", "error": str(e)})
        if include_tasks:
            try:
                x, sha = task_scan(root)
                scans.append(("task_queue", x, sha))
            except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
                errors.append({"scope": "task_queue", "error": str(e)})
        if event_input is not None:
            try:
                x, sha = event_scan(event_input, base)
                scans.append(("owner_events", x, sha))
            except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
                errors.append({"scope": "owner_events", "error": str(e)})
        changes, problems = reconcile(base, current, scans, stamp())
        if len(changes) > max_changes:
            raise ValueError("CHANGE_VOLUME_HOLD")
        validate_state(base, current)
        summary = {"schema": SCHEMA, "time": stamp(),
                   "mode": "PLAN_ONLY" if plan else "PASSIVE_OBSERVATION",
                   "baseline_registered": len(base["entries"]),
                   "observed_scopes": {scope:len(rows) for scope,rows,_ in scans},
                   "new_or_changed": len(changes), "dynamic_objects": sum(
                      1 for v in current["objects"].values() if v["source_layer"] == "overlay"),
                   "event_seq": current["seq"] + len(changes),
                   "errors": errors[:MAX_RECENT_PROBLEMS],
                   "problems": problems[:MAX_RECENT_PROBLEMS],
                   "runtime_e2e_attested": False,
                   "COMBANK_accepted": False,
                   "authority": "NEVER_EXECUTE_OR_GRANT_FROM_ID"}
        if not plan:
            write_event_batch(state_dir / "events.jsonl", current, changes,
                              base["namespaces"])
            if export_passport:
                # The export is a reviewable local candidate. It cannot grant
                # Drive credentials or claim that the owner published a delta.
                try:
                    from nox_passport_export_v12 import export as export_delta
                    summary["passport_export"] = export_delta(root, registry,
                                                                current, summary)
                except (OSError, ValueError, TypeError, ImportError) as err:
                    summary["passport_export"] = {
                        "state": "HOLD_EXPORT_FAILED",
                        "exception": type(err).__name__,
                        "drive_uploaded": False
                    }
            current["summary"] = summary
            atomic(state_dir / "snapshot.json", current)
            atomic(state_dir / "status.json", summary)
        return summary

def main(argv=None):
    a = argparse.ArgumentParser(description="NOX passive stable ID watcher")
    a.add_argument("--root", default=os.environ.get("NOX_ROOT", "/workspace/nox"))
    a.add_argument("--registry", default=None)
    mode = a.add_mutually_exclusive_group()
    mode.add_argument("--watch", action="store_true")
    mode.add_argument("--plan", action="store_true")
    a.add_argument("--interval", type=int, default=60)
    a.add_argument("--functions", action="store_true", help="AST-scan .py symbols; CPU-only")
    a.add_argument("--supervisor", action="store_true", help="Read supervisorctl status ONLY")
    a.add_argument("--tasks", action="store_true", help="Read queue IDs, never dispatch")
    a.add_argument("--export-passport", action="store_true",
                   help="Emit redacted local delta report, never upload to Drive")
    a.add_argument("--ingest", default=None, help="Local event JSON, never execute contents")
    args = a.parse_args(argv)
    if not (25 <= args.interval <= 3600):
        a.error("--interval must be 25..3600 seconds")
    root = Path(args.root).resolve()
    registry = Path(args.registry).resolve() if args.registry else \
        root / "control_repo/deploy/nox_supercode_v12_contract.json"
    if not registry.exists():
        registry = Path(__file__).resolve().with_name("nox_supercode_v12_contract.json")
    if not registry.exists():
        a.error("trusted registry not found: stop, do not generate IDs blind")
    while True:
        try:
            report = read_locked(root, registry, args.functions, args.supervisor,
                                 args.tasks, args.ingest, args.plan,
                                 export_passport=args.export_passport)
            print(canonical_json(report), flush=True)
        except (OSError, ValueError, json.JSONDecodeError) as e:
            print(canonical_json({"schema":SCHEMA, "mode":"HOLD", "error":str(e),
                                  "time":stamp(), "no_external_action":True}),flush=True)
            if not args.watch:
                return 2
        if not args.watch:
            break
        time.sleep(args.interval)
    return 0

if __name__ == "__main__":
    sys.exit(main())
