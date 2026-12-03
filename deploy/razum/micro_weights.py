"""Explicit local installation and verification of pinned NOX micro-model artifacts."""
import hashlib
import os
import tempfile
import urllib.request
from pathlib import Path


def verify_pinned(path, artifact, spec):
    size, expected = spec
    if path.stat().st_size != size:
        raise ValueError(f"Incorrect length for {artifact}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(512 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {artifact}")


def install_pinned(root, model, revision, files):
    """Explicitly fetch, verify and atomically publish each pinned artifact."""
    import fcntl
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".install.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for artifact, spec in files.items():
            expected_size, _ = spec
            path = root / artifact
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_file():
                try:
                    verify_pinned(path, artifact, spec)
                    continue
                except ValueError:
                    pass
            endpoint = f"https://huggingface.co/{model}/resolve/{revision}/{artifact}"
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                tmp = Path(stream.name)
            try:
                with urllib.request.urlopen(endpoint, timeout=60) as response, tmp.open("wb") as out:
                    remaining = expected_size
                    while remaining:
                        chunk = response.read(min(remaining, 512 * 1024))
                        if not chunk:
                            raise ValueError(f"Incomplete download of {artifact}")
                        out.write(chunk)
                        remaining -= len(chunk)
                    if response.read(1):
                        raise ValueError(f"Overlong download of {artifact}")
                    out.flush()
                    os.fsync(out.fileno())
                verify_pinned(tmp, artifact, spec)
                os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)
    return root


