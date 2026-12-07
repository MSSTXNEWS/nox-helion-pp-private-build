#!/usr/bin/env python3
"""Read-only NOX passport lookup by stable ID, hexadecimal code64, or decimal uint64.

Reads either the derived public compact-index JSON snapshot or the existing
NOX v12.7 compiled binary. This tool NEVER compiles/deploys, issues tasks,
changes the owner/STOP/S03/COMBANK, downloads models, or executes record text.
Dependencies: Python 3.10+ standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import struct
import sys
import zlib
from pathlib import Path
from typing import Any

COMPACT_SCHEMA = "nox.passport.compact-index.v12.7"
BINARY_SCHEMA = "nox.typed.passport.v12.7"
MAGIC = b"NOXPAS7\x00"
MAX_INDEX_BYTES = 8_000_000
MAX_RAW_BYTES = 12_000_000
ID_RE = re.compile(r"^[A-Z][A-Z0-9]{0,15}(?:-(?:[A-Z]{2,9}-)?[0-9]{2,10}|[0-9]{2,10})$")
CURRENT_SOURCE_BLOB = "2809b8f06433531d97ebe7f15e3739ab062a8028"
CURRENT_INDEX_BLOB = "2151b8f70cd25ab7cc78175c0af1ede6b2144808"


class PassportInvalid(ValueError):
    pass


def fnv32(value: str) -> int:
    h = 2166136261
    for b in value.encode("ascii"):
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def canonical_code(namespace: str, identity: str, namespace_codes: dict[str, int]) -> str:
    n = namespace_codes.get(namespace)
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n < 65536:
        raise PassportInvalid("INVALID_NAMESPACE")
    if not isinstance(identity, str) or not ID_RE.fullmatch(identity):
        raise PassportInvalid("INVALID_ID")
    return "0x" + format((n << 32) | fnv32(identity), "012x")


def read_regular(path: str | Path, limit: int = MAX_INDEX_BYTES) -> bytes:
    """Use O_NOFOLLOW + fstat to fail closed on symlinks/non-regular/oversize."""
    fd = os.open(str(path), os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
    try:
        with os.fdopen(fd, "rb") as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size > limit:
                raise PassportInvalid("UNTRUSTED_OR_OVERSIZED_FILE")
            data = f.read(limit + 1)
    except BaseException:
        # fd ownership transfers to fdopen; its context closes on errors.
        raise
    if len(data) > limit:
        raise PassportInvalid("FILE_EXCEEDS_BUDGET")
    return data


def _decompress_verified(packet: bytes) -> dict[str, Any]:
    if not packet.startswith(MAGIC) or len(packet) < 48:
        raise PassportInvalid("BAD_BINARY_HEADER")
    compressed_size, raw_size = struct.unpack(">II", packet[8:16])
    if not 0 < compressed_size <= MAX_INDEX_BYTES or not 0 < raw_size <= MAX_RAW_BYTES:
        raise PassportInvalid("BAD_BINARY_SIZE")
    if len(packet) != 48 + compressed_size:
        raise PassportInvalid("TRUNCATED_OR_EXTRA_BINARY_BYTES")
    expected = packet[16:48]
    decompressor = zlib.decompressobj()
    raw = decompressor.decompress(packet[48:], MAX_RAW_BYTES + 1)
    if (len(raw) != raw_size or decompressor.unconsumed_tail
            or not decompressor.eof or decompressor.unused_data):
        raise PassportInvalid("BAD_BINARY_PAYLOAD")
    if hashlib.sha256(raw).digest() != expected:
        raise PassportInvalid("BINARY_SHA_MISMATCH")
    result = json.loads(raw)
    if not isinstance(result, dict) or result.get("schema") != BINARY_SCHEMA:
        raise PassportInvalid("BAD_BINARY_SCHEMA")
    return result


def normalize_code(query: str | int) -> str | None:
    if isinstance(query, bool):
        return None
    if isinstance(query, int):
        n = query
    elif isinstance(query, str) and re.fullmatch(r"0[xX][0-9a-fA-F]{1,16}", query):
        n = int(query, 16)
    elif isinstance(query, str) and re.fullmatch(r"[0-9]{1,20}", query):
        n = int(query, 10)
    else:
        return None
    if not 0 <= n < (1 << 64):
        return None
    return "0x" + format(n, "012x")


class PassportLookup:
    def __init__(self, data: dict[str, Any], *, expected_count: int | None = 4498,
                 source_blob: str | None = CURRENT_SOURCE_BLOB):
        self.by_id: dict[str, dict[str, Any]] = {}
        self.by_code: dict[str, dict[str, Any]] = {}
        self.aliases: dict[str, str] = {}
        self.schema = data.get("schema")
        self.origin: dict[str, Any] = {}
        self.namespaces: dict[str, int] = {}
        if self.schema == COMPACT_SCHEMA:
            self.origin = data.get("origin", {})
            if not isinstance(self.origin, dict):
                raise PassportInvalid("INVALID_SOURCE_METADATA")
            if source_blob is not None and self.origin.get("source_blob") != source_blob:
                raise PassportInvalid("SOURCE_BLOB_MISMATCH")
            self.namespaces = data.get("namespace_codes", {})
            rows = data.get("rows", [])
            if not isinstance(self.namespaces, dict) or not isinstance(rows, list):
                raise PassportInvalid("INVALID_INDEX")
            self._read_compact(rows)
            if data.get("columns") != ["id", "code64", "namespace", "name", "optional_legacy_alias"]:
                raise PassportInvalid("COLUMN_SCHEMA_MISMATCH")
            counts = data.get("counts", {})
            if (not isinstance(counts, dict) or counts.get("entities") != len(self.by_id)
                    or counts.get("namespaces_defined") != len(self.namespaces)
                    or counts.get("namespaces_populated") != len({v["ns"] for v in self.by_id.values()})):
                raise PassportInvalid("COUNT_MISMATCH")
        elif self.schema == BINARY_SCHEMA:
            self.origin = {"type": "EXISTING_NOX_COMPILED_BINARY",
                           "source_sha256": data.get("source_sha256")}
            rows = data.get("entries", [])
            if not isinstance(rows, list):
                raise PassportInvalid("INVALID_BINARY_ENTRIES")
            for row in rows:
                if not isinstance(row, dict):
                    raise PassportInvalid("INVALID_BINARY_RECORD")
                self._put_record(row)
            aliases = data.get("old_aliases", {})
            if not isinstance(aliases, dict):
                raise PassportInvalid("INVALID_BINARY_ALIASES")
            for alias, ident in aliases.items():
                self._put_alias(alias, ident)
        else:
            raise PassportInvalid("UNKNOWN_FORMAT")
        if expected_count is not None and len(self.by_id) != expected_count:
            raise PassportInvalid("INCOMPLETE_REGISTRY")

    def _put_alias(self, alias: str, identity: str) -> None:
        if not isinstance(alias, str) or not isinstance(identity, str):
            raise PassportInvalid("INVALID_ALIAS")
        if alias in self.by_id and alias != identity:
            raise PassportInvalid("ALIAS_SHADOWS_CANONICAL_ID")
        if identity not in self.by_id:
            raise PassportInvalid("ALIAS_TARGET_NOT_FOUND")
        if alias in self.aliases and self.aliases[alias] != identity:
            raise PassportInvalid("AMBIGUOUS_ALIAS")
        self.aliases[alias] = identity

    def _put_record(self, record: dict[str, Any]) -> None:
        identity, code = record.get("id"), record.get("code64")
        if not isinstance(identity, str) or not ID_RE.fullmatch(identity):
            raise PassportInvalid("INVALID_RECORD_ID")
        if not isinstance(code, str) or not re.fullmatch(r"0x[0-9a-f]{12,16}", code):
            raise PassportInvalid("INVALID_RECORD_CODE")
        if identity in self.by_id or code in self.by_code:
            raise PassportInvalid("DUPLICATE_ID_OR_CODE")
        self.by_id[identity] = record
        self.by_code[code] = record

    def _read_compact(self, rows: list[Any]) -> None:
        codes = list(self.namespaces.values())
        if any(not isinstance(n, int) or isinstance(n, bool) or not 0 < n < 65536 for n in codes):
            raise PassportInvalid("BAD_NAMESPACE_CODES")
        if len(set(codes)) != len(codes):
            raise PassportInvalid("COLLIDING_NAMESPACES")
        for row in rows:
            if not isinstance(row, list) or not 4 <= len(row) <= 5:
                raise PassportInvalid("INVALID_COMPACT_ROW")
            identity, code, namespace, name = row[:4]
            if not isinstance(namespace, str) or not isinstance(name, str):
                raise PassportInvalid("INVALID_COMPACT_FIELDS")
            if code != canonical_code(namespace, identity, self.namespaces):
                raise PassportInvalid("CODE64_CALCULATION_MISMATCH")
            record = {"id": identity, "code64": code, "ns": namespace, "name": name}
            self._put_record(record)
            if len(row) == 5:
                self._put_alias(row[4], identity)

    def get(self, identity_or_code: str | int) -> dict[str, Any] | None:
        code = normalize_code(identity_or_code)
        if code is not None:
            return self.by_code.get(code)
        key = str(identity_or_code)
        return self.by_id.get(self.aliases.get(key, key))

    def summary(self) -> dict[str, Any]:
        return {"schema": self.schema, "total": len(self.by_id),
                "unique_code64": len(self.by_code), "aliases": len(self.aliases),
                "namespaces_defined": len(self.namespaces) if self.namespaces else None,
                "namespaces_populated": len({v.get("ns") for v in self.by_id.values()}),
                "origin": self.origin,
                "authority": "READ_ONLY_INDEX_NO_EXECUTION_NO_K1_ATTESTATION"}


def git_blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\x00" + raw).hexdigest()


def load(path: str | Path, *, expected_count: int | None = 4498,
         source_blob: str | None = CURRENT_SOURCE_BLOB,
         index_blob: str | None = CURRENT_INDEX_BLOB) -> PassportLookup:
    raw = read_regular(path)
    if index_blob is not None and not raw.startswith(MAGIC) and git_blob_sha1(raw) != index_blob:
        raise PassportInvalid("PINNED_COMPACT_SNAPSHOT_BLOB_MISMATCH")
    obj = _decompress_verified(raw) if raw.startswith(MAGIC) else json.loads(raw)
    if not isinstance(obj, dict):
        raise PassportInvalid("INDEX_MUST_BE_OBJECT")
    return PassportLookup(obj, expected_count=expected_count, source_blob=source_blob)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="NOX read-only compact passport lookup")
    p.add_argument("--index", required=True, help="Compact JSON or existing NOXPAS7 binary")
    p.add_argument("--summary", action="store_true")
    p.add_argument("--lookup", nargs="*", default=[], help="Text ID, legacy alias, hex/decimal code64")
    args = p.parse_args(argv)
    try:
        index = load(args.index)
        if args.summary:
            payload = index.summary()
        elif args.lookup:
            payload = {"status": "SOURCE_ONLY_NOT_K1_ACCEPTED", "results": [
                {"query": q, "found": (r := index.get(q)) is not None, "record": r}
                for q in args.lookup]}
        else:
            p.error("Select --summary or --lookup ID [ID ...]")
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        return 0
    except (OSError, ValueError, UnicodeError, json.JSONDecodeError, zlib.error, struct.error) as exc:
        print(json.dumps({"status": "HOLD", "error": type(exc).__name__ + ":" + str(exc)[:140],
                          "no_changes": True}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
