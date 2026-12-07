#!/usr/bin/env python3
"""Fail-closed, read-only, real-byte SHA-256 proof for NOX v12.10 mini models.
Native downloader manifests are evidence only after every model weight is hashed
again and every weight has an independent (pin/main-HF) provenance flag.
Does not delete, download, start services, call GPU, or touch S03/queue.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile

ROOT = Path("/workspace/nox")
EXPECTED = {
    "silero-vad": "models/voice/silero-vad",
    "coderankembed-gguf": "models/memory/coderankembed-gguf",
    "dinov2-small": "models/vision/dinov2-small",
    "qwen3-reranker-0.6b": "models/memory/qwen3-reranker-0.6b",
}
WEIGHT_SUFFIXES = {".onnx", ".gguf", ".safetensors", ".pt", ".bin", ".pth"}
SHA = re.compile(r"[0-9a-f]{64}\Z")
MAX_FILES = 400
MAX_BYTES = 8 * 1024**3

class Hold(Exception):
    pass

def stop_guard(root):
    state = root / "state"
    if not state.is_dir() or state.is_symlink():
        raise Hold("HOLD_OWNER_STATE_UNKNOWN")
    for marker in ("STOP", "STOP_ALL", "stop.active", "stop_global", "NOX_STOP", "owner_stop.active"):
        if (state / marker).exists():
            raise Hold("HOLD_ACTIVE_STOP")

def safe_read_json(path, cap=3_500_000):
    if path.is_symlink():
        raise Hold("HOLD_SYMLINK_MANIFEST")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size > cap:
            raise Hold("HOLD_MANIFEST_SIZE_OR_TYPE")
        obj = json.load(f)
    if type(obj) is not dict:
        raise Hold("HOLD_MANIFEST_SHAPE")
    return obj

def relpath(text):
    if type(text) is not str or len(text) > 400 or not text:
        raise Hold("HOLD_MANIFEST_PATH")
    if "\\" in text:
        raise Hold("HOLD_WINDOWS_PATH")
    p = PurePosixPath(text)
    if p.is_absolute() or any(x in (".", "..") for x in text.split("/")):
        raise Hold("HOLD_PATH_TRAVERSAL")
    return Path(*p.parts)

def hash_file(path, max_bytes=MAX_BYTES):
    if path.is_symlink():
        raise Hold("HOLD_WEIGHT_SYMLINK")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    h = hashlib.sha256()
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size > max_bytes:
            raise Hold("HOLD_WEIGHT_TYPE_OR_SIZE")
        total = 0
        while True:
            data = f.read(4 * 1024 * 1024)
            if not data:
                break
            total += len(data)
            if total > max_bytes:
                raise Hold("HOLD_FILE_TOO_LARGE")
            h.update(data)
    if total != meta.st_size:
        raise Hold("HOLD_FILE_CHANGED_DURING_HASH")
    return h.hexdigest(), total

def verify(root, name):
    if name not in EXPECTED:
        raise Hold("HOLD_UNREGISTERED_MODEL")
    stop_guard(root)
    base = root / EXPECTED[name]
    if not base.is_dir() or base.is_symlink():
        raise Hold("HOLD_WEIGHTS_DIRECTORY")
    manifest = safe_read_json(root / "state/model_shas" / (name + ".json"))
    if manifest.get("name") != name or manifest.get("sha_mismatch") or manifest.get("size_anomaly"):
        raise Hold("HOLD_MANIFEST_SOURCE_CONFLICT")
    provenance = manifest.get("integrity", "")
    if not isinstance(provenance, str) or not provenance.startswith(("PINNED:", "CROSS-CHECKED:")):
        raise Hold("HOLD_NO_INDEPENDENT_SOURCE")
    files = manifest.get("files")
    if type(files) is not list or not (1 <= len(files) <= MAX_FILES):
        raise Hold("HOLD_FILE_LIST")
    expected = set()
    weights = set()
    total_bytes = 0
    for row in files:
        if type(row) is not dict:
            raise Hold("HOLD_FILE_ROW")
        rel = relpath(row.get("path"))
        key = rel.as_posix()
        if key in expected:
            raise Hold("HOLD_DUPLICATE_FILE")
        expected.add(key)
        for parent in (base, *[(base / Path(*rel.parts[:i])) for i in range(1,len(rel.parts))]):
            if parent.is_symlink():
                raise Hold("HOLD_SYMLINK_PARENT")
        target = base / rel
        digest, n = hash_file(target)
        if not SHA.fullmatch(str(row.get("sha256", ""))) or digest != row["sha256"]:
            raise Hold("HOLD_SHA256_MISMATCH")
        if type(row.get("bytes")) is not int or row["bytes"] != n:
            raise Hold("HOLD_WEIGHT_SIZE_MISMATCH")
        total_bytes += n
        if total_bytes > MAX_BYTES:
            raise Hold("HOLD_TOTAL_MODEL_TOO_LARGE")
        if target.suffix.lower() in WEIGHT_SUFFIXES:
            weights.add(key)
            if n == 0:
                raise Hold("HOLD_EMPTY_WEIGHT")
            if row.get("pin_ok") is not True:
                if row.get("ref_main_sha256_ok") is not True or not manifest.get("revision_main"):
                    raise Hold("HOLD_UNPROVEN_WEIGHT")
                if provenance.startswith("PINNED:"):
                    raise Hold("HOLD_PINNED_PROVENANCE_INCONSISTENT")
        stop_guard(root)
    if not weights:
        raise Hold("HOLD_NO_WEIGHT_FILES")
    observed_weights = set()
    for folder, dirs, names in os.walk(base, followlinks=False):
        for d in dirs:
            if (Path(folder) / d).is_symlink():
                raise Hold("HOLD_SYMLINK_DIRECTORY")
        dirs[:] = [d for d in dirs if d != ".cache"]
        for n in names:
            p = Path(folder) / n
            if p.is_symlink():
                raise Hold("HOLD_SYMLINK_FILE")
            if p.suffix.lower() in WEIGHT_SUFFIXES:
                observed_weights.add(p.relative_to(base).as_posix())
    if observed_weights != weights:
        raise Hold("HOLD_UNDECLARED_OR_MISSING_WEIGHTS")
    return {"schema": "nox.micro.weight-proof.v12.10",
            "model": name, "status": "SHA_INDEPENDENTLY_CROSSCHECKED",
            "file_count": len(files), "weight_file_count": len(weights),
            "bytes_hashed": total_bytes, "independent_provenance": "PINNED" if provenance.startswith("PINNED:") else "CROSS_CHECKED",
            "source_commit_attested": False, "native_inference_attested": False}

def selftest():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "state/model_shas").mkdir(parents=True)
        base = root / EXPECTED["silero-vad"]
        base.mkdir(parents=True)
        f = base / "model.onnx"
        f.write_bytes(b"fixture-model-weights")
        digest = hashlib.sha256(f.read_bytes()).hexdigest()
        manifest = {"name":"silero-vad","sha_mismatch":[],"size_anomaly":None,
                    "integrity":"PINNED: test", "revision_main":"fixture",
                    "files":[{"path":"model.onnx","bytes":len(f.read_bytes()),
                              "sha256":digest,"pin_ok":True}]}
        (root / "state/model_shas/silero-vad.json").write_text(json.dumps(manifest))
        assert verify(root, "silero-vad")["weight_file_count"] == 1
        f.write_bytes(b"tampered-model-weights")
        try:
            verify(root,"silero-vad")
        except Hold as e:
            assert str(e) in ("HOLD_SHA256_MISMATCH","HOLD_WEIGHT_SIZE_MISMATCH")
        else:
            raise AssertionError("tamper accepted")
        f.write_bytes(b"fixture-model-weights")
        manifest["files"][0]["pin_ok"] = False
        (root / "state/model_shas/silero-vad.json").write_text(json.dumps(manifest))
        try:
            verify(root,"silero-vad")
        except Hold as e:
            assert str(e) == "HOLD_UNPROVEN_WEIGHT"
        else:
            raise AssertionError("unproven weights accepted")
        (root / "state/STOP").touch()
        try:
            verify(root,"silero-vad")
        except Hold as e:
            assert str(e) == "HOLD_ACTIVE_STOP"
        else:
            raise AssertionError("STOP bypassed")
    return {"selftest":"PASS_4_SCENARIOS_LOCAL_ONLY", "K1":"NOT_PROBED"}

def main():
    parser = argparse.ArgumentParser()
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--verify",choices=sorted(EXPECTED))
    g.add_argument("--selftest",action="store_true")
    args = parser.parse_args()
    try:
        result = selftest() if args.selftest else verify(ROOT,args.verify)
        print(json.dumps(result,ensure_ascii=False,sort_keys=True),flush=True)
        return 0
    except (OSError,ValueError,TypeError,KeyError,Hold) as err:
        print(json.dumps({"status":"HOLD","reason":str(err) if isinstance(err,Hold) else type(err).__name__}),flush=True)
        return 75
if __name__=="__main__":
    sys.exit(main())
