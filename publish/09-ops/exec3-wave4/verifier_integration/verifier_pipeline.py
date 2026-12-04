"""Separate invocation adapter for NOX's verifier-only evidence boundary."""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import sys
import types


BOUNDARY_SHA256 = "f5667b9e4e5668df7feb59906f78993ea5722be9436704971aa319ea8f745e09"
FORMAT = "nox.verifier.receipts.v1"
DOMAIN = b"NOX/VERIFIER/RECEIPTS/v1\0"
MAX_BYTES = 2 * 1024 * 1024
HEX64 = re.compile(r"[0-9a-f]{64}", flags=re.ASCII)
RUN = re.compile(r"[A-Za-z0-9_.-]{1,128}", flags=re.ASCII)
POLICY_FIELDS = {"run_id", "task_id", "public_sha256", "baseline", "combined", "environment", "extra"}
RECEIPT_FIELDS = {"stage", "task_id", "revision", "environment", "public_sha256", "status"}


def require(ok):
    if not ok:
        raise ValueError("invalid input")


def packed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def unique_object(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def decode(raw):
    def bad(_):
        raise ValueError("invalid constant")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=bad)


def _read(path, *, private=False, maximum=MAX_BYTES):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        require(stat.S_ISREG(meta.st_mode) and meta.st_size <= maximum)
        if private:
            require(meta.st_uid == os.geteuid() and meta.st_mode & 0o077 == 0 and meta.st_nlink == 1)
        raw = f.read(maximum + 1)
    require(len(raw) <= maximum)
    return raw


def _write_new(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())


def load_pinned(path):
    raw = _read(path)
    require(hashlib.sha256(raw).hexdigest() == BOUNDARY_SHA256)
    module = types.ModuleType("_nox_verifier_boundary")
    sys.modules[module.__name__] = module
    exec(compile(raw, "verified_boundary.py", "exec"), module.__dict__)
    return module


def _key(path):
    raw = _read(path, private=True, maximum=65).rstrip(b"\n")
    require(re.fullmatch(rb"[0-9a-f]{64}", raw))
    return bytes.fromhex(raw.decode("ascii"))


def authenticate_envelope(key, *, run_id, receipts):
    """Call only in the trusted collector that observed the named checks."""
    require(type(key) is bytes and len(key) == 32)
    require(type(run_id) is str and RUN.fullmatch(run_id))
    require(type(receipts) is list and len(receipts) <= 7)
    body = {"schema": FORMAT, "run_id": run_id, "receipts": receipts}
    return {**body, "hmac_sha256": hmac.new(key, DOMAIN + packed(body), "sha256").hexdigest()}


def _public(boundary, path):
    raw = _read(path)
    obj = decode(raw)
    require(raw == boundary.public_payload(obj))
    return raw, obj


def collect(boundary, args):
    raw, public = _public(boundary, args.public)
    policy = decode(_read(args.policy, private=True, maximum=16 * 1024))
    envelope = decode(_read(args.receipts, private=True, maximum=64 * 1024))
    require(type(policy) is dict and policy.keys() == POLICY_FIELDS)
    require(policy["task_id"] == public["id"] and policy["public_sha256"] == hashlib.sha256(raw).hexdigest())
    require(type(policy["extra"]) is list and len(policy["extra"]) <= 2
            and all(type(x) is str for x in policy["extra"])
            and len(set(policy["extra"])) == len(policy["extra"]))
    require(type(envelope) is dict and envelope.keys() == {"schema", "run_id", "receipts", "hmac_sha256"})
    require(envelope["schema"] == FORMAT and envelope["run_id"] == policy["run_id"])
    sig = envelope["hmac_sha256"]
    require(type(sig) is str and HEX64.fullmatch(sig))
    want = authenticate_envelope(_key(args.key), run_id=envelope["run_id"], receipts=envelope["receipts"])
    require(hmac.compare_digest(sig, want["hmac_sha256"]))
    evidence = []
    for row in envelope["receipts"]:
        require(type(row) is dict and row.keys() == RECEIPT_FIELDS and all(type(v) is str for v in row.values()))
        evidence.append(boundary.Evidence(**{**row, "status": boundary.Status(row["status"])}))
    return boundary.verdict(public, baseline=policy["baseline"], combined=policy["combined"],
                            environment=policy["environment"], proofs=evidence, extra=policy["extra"])


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--boundary", type=Path, required=True, help="exact reviewed wave-3 boundary source")
    sub = cli.add_subparsers(dest="step", required=True)
    for name in ("publish-public", "read-public", "collect"):
        step = sub.add_parser(name)
        step.add_argument("--public", type=Path, required=True)
        if name == "publish-public":
            step.add_argument("--private", type=Path, required=True)
            step.add_argument("--out", type=Path, required=True)
        if name == "collect":
            step.add_argument("--policy", type=Path, required=True)
            step.add_argument("--receipts", type=Path, required=True)
            step.add_argument("--key", type=Path, required=True)
    return cli


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        boundary = load_pinned(args.boundary)
        if args.step == "publish-public":
            raw = boundary.verifier_export(decode(_read(args.public)), decode(_read(args.private, private=True)))
            _write_new(args.out, raw)
            return 0
        if args.step == "read-public":
            raw, _ = _public(boundary, args.public)
            sys.stdout.buffer.write(raw + b"\n")
            return 0
        result = collect(boundary, args)
    except (OSError, ValueError, TypeError, RecursionError, UnicodeError):
        print('{"decision":"HOLD_INVALID_PIPELINE_INPUT"}')
        return 2
    print(json.dumps({"decision": result}, separators=(",", ":")))
    return 0 if result == "ACCEPTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
