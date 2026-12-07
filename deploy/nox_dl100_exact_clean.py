#!/usr/bin/env python3
"""NOX DL100 / ORIGINAL CODE: delete ONLY proven redundant model-weight copies.

No backups by owner request. Never delete a unique weight, a mapped canonical
file, a referenced/open file, S03, checkpoints, data, or model state. This is
not general disk cleanup. Intended for trusted root K1 and exact mapped models.
"""
from __future__ import annotations
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import time

SCHEMA = "nox.k1.dl100.cleanup.v1"
EXT = {".gguf", ".safetensors", ".onnx", ".bin", ".pt", ".pth"}
AGE_S = 2 * 3600
MAX_FILES = 80_000
MAX_DELETE_BYTES = 30_000_000_000
CHUNK = 4 << 20

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()

def under(p, root):
    return p == root or root in p.parents

def regular(p):
    try:
        s = p.lstat()
        return stat.S_ISREG(s.st_mode), s
    except OSError:
        return False, None

def observed_processes():
    """Fail closed if process descriptors or maps cannot be inspected."""
    if os.geteuid() != 0:
        raise RuntimeError("HOLD_ROOT_REQUIRED_FOR_OPEN_FILE_PROOF")
    occupied = set()
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            raw = (proc / "cmdline").read_bytes()[:8192]
        except OSError:
            continue
        argv = [os.fsdecode(v) for v in raw.split(b"\x00") if v]
        # An enclosing 'bash -lc <entire slot text>' is not a downloader.
        # Match executable argv tokens, not arbitrary grep substrings.
        if int(proc.name) != os.getpid() and argv:
            runner = Path(argv[0]).name
            scripts = {"download_all.py", "load_all_models.py",
                       "nox_sequence.py", "dl_daemon.py", "load_all_models.sh"}
            if runner.startswith("python") or runner in ("bash", "sh"):
                if any(Path(arg).name in scripts for arg in argv[1:5]
                       if "\n" not in arg and len(arg) < 400):
                    raise RuntimeError("HOLD_DOWNLOADER_ACTIVE")
        for fd in (proc / "fd",):
            try:
                for entry in fd.iterdir():
                    try:
                        occupied.add(Path(os.readlink(entry)).resolve(strict=False))
                    except (OSError, ValueError):
                        pass
            except (OSError, PermissionError):
                raise RuntimeError("HOLD_PROC_FD_UNREADABLE")
        try:
            lines = (proc / "maps").read_text(errors="replace").splitlines()
            for line in lines:
                if "/" in line:
                    occupied.add(Path(line[line.find("/"):].removesuffix(" (deleted)")).resolve(strict=False))
        except (OSError, PermissionError):
            raise RuntimeError("HOLD_PROC_MAPS_UNREADABLE")
    return occupied

def read_config_refs(root):
    paths = [root / "serve", root / "config", root / "state",
             root / "control_repo/deploy/serve",
             root / "control_repo/deploy",
             Path("/etc/supervisor/conf.d")]
    suffixes = {".yaml", ".yml", ".json", ".env", ".conf", ".toml"}
    texts = []
    total = 0
    for folder in paths:
        if not folder.is_dir():
            continue
        try:
            for p in folder.iterdir():
                if p.suffix.lower() not in suffixes or p.is_symlink() or not p.is_file():
                    continue
                size = p.stat().st_size
                if size > 1_000_000:
                    continue
                total += size
                if total > 12_000_000:
                    raise RuntimeError("HOLD_CONFIG_SCAN_LIMIT")
                texts.append(p.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            raise RuntimeError("HOLD_CONFIG_SCAN_UNREADABLE")
    return "\n".join(texts)

def collect(root):
    source = root / "control_repo/deploy/model_map.json"
    ok, _ = regular(source)
    if not ok:
        raise RuntimeError("HOLD_MODEL_MAP_NOT_REGULAR")
    obj = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(obj, list) or len(obj) < 80:
        raise RuntimeError("HOLD_MODEL_MAP_INCOMPLETE")
    base = (root / "models").resolve(strict=True)
    mapped = []
    for row in obj:
        if not isinstance(row, dict) or not isinstance(row.get("path"), str):
            continue
        candidate = Path(row["path"])
        p = (root / candidate).resolve(strict=False) if not candidate.is_absolute() else candidate.resolve(strict=False)
        if under(p, base):
            mapped.append(p)
    if not mapped:
        raise RuntimeError("HOLD_NO_MAPPED_MODELS")
    canonical, others = {}, []
    count = 0
    for dirname, dirs, files in os.walk(base, followlinks=False):
        dirs[:] = [d for d in dirs if not Path(dirname, d).is_symlink()
                   and d not in ("_to_delete", "checkpoints", "train", ".cache", "lora", "adapters")]
        for name in files:
            count += 1
            if count > MAX_FILES:
                raise RuntimeError("HOLD_MODEL_SCAN_LIMIT")
            path = Path(dirname) / name
            ok, s = regular(path)
            if not ok or path.suffix.lower() not in EXT or s.st_size <= 0:
                continue
            if any(part.lower() in ("train", "checkpoint", "checkpoints", "lora", "adapters") for part in path.parts):
                continue
            if any(under(path, m) for m in mapped):
                canonical.setdefault(s.st_size, []).append(path)
            else:
                others.append((path, s.st_size, s.st_mtime_ns))
    return canonical, others, mapped

def run(root, apply):
    root = root.resolve(strict=True)
    if root.is_symlink() or not (root / "state").is_dir():
        raise RuntimeError("HOLD_NOX_ROOT_NOT_ATTESTED")
    lock_path = root / "state/nox_dl100_exact_cleanup.lock"
    with lock_path.open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        open_paths = observed_processes()
        config = read_config_refs(root)
        canonical, others, _ = collect(root)
        digest_cache = {}
        candidates, skipped = [], []
        now = time.time()
        for path, size, mtime_ns in others:
            if size not in canonical:
                continue
            if now - mtime_ns / 1e9 < AGE_S:
                skipped.append((str(path), "TOO_RECENT"))
                continue
            if path.resolve(strict=False) in open_paths:
                skipped.append((str(path), "IN_USE"))
                continue
            if str(path) in config or str(path.relative_to(root)) in config:
                skipped.append((str(path), "CONFIG_REFERENCE"))
                continue
            actual = sha(path)
            match = None
            for reference in canonical[size]:
                if reference.is_symlink() or not reference.is_file():
                    continue
                if reference not in digest_cache:
                    digest_cache[reference] = sha(reference)
                if digest_cache[reference] == actual:
                    match = reference
                    break
            if match:
                candidates.append((path, size, mtime_ns, actual, match))
        total = 0
        deleted = []
        manifest = root / "state/nox_dl100_exact_cleanup.tsv"
        if apply and candidates:
            with manifest.open("a", encoding="utf-8") as out:
                for path, size, mtime_ns, hexdigest, match in candidates:
                    if total + size > MAX_DELETE_BYTES:
                        skipped.append((str(path), "DELETE_WAVE_LIMIT"))
                        continue
                    ok, st = regular(path)
                    if not ok or st.st_size != size or st.st_mtime_ns != mtime_ns:
                        skipped.append((str(path), "SOURCE_CHANGED"))
                        continue
                    if not match.is_file() or sha(match) != hexdigest or sha(path) != hexdigest:
                        skipped.append((str(path), "CANONICAL_SOURCE_CHANGED"))
                        continue
                    if path.resolve(strict=False) in observed_processes():
                        skipped.append((str(path), "BECAME_OPEN"))
                        continue
                    row = "\t".join((datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                     str(path), str(match), str(size), hexdigest, "DELETE_EXACT_DUPLICATE"))
                    out.write(row + "\n")
                    out.flush()
                    os.fsync(out.fileno())
                    path.unlink()
                    deleted.append(str(path.relative_to(root)))
                    total += size
        result = {
            "schema": SCHEMA, "observed_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "mode": "APPLY" if apply else "PLAN",
            "canonical_dir_count": len([k for x in canonical.values() for k in x]),
            "candidates_count": len(candidates),
            "candidate_bytes": sum(x[1] for x in candidates),
            "deleted_count": len(deleted), "deleted_bytes": total,
            "deleted_paths": deleted,
            "skipped": skipped[:25],
            "unique_weight_deleted": False, "model_map_changed": False,
            "no_backups_created": True,
        }
        target = root / "control_reports/nox_dl100_cleanup.json"
        if not target.parent.is_dir():
            raise RuntimeError("HOLD_REPORT_DIR_MISSING")
        target.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="/workspace/nox")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(run(Path(args.root), args.apply), ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD","reason":str(exc)[:160],
                          "deleted_count":"UNVERIFIED"},ensure_ascii=False))
        raise SystemExit(75)

if __name__ == "__main__":
    main()
