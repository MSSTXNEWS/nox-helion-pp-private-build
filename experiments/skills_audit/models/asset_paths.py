"""Resolve explicit local asset paths and verify pinned file bytes before inference."""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = json.loads((HERE / "asset_sources.json").read_text())["files"]
SNAPSHOT = Path(os.environ.get("NOX_MODELS_AUDIT_SNAPSHOT", HERE.parent / "snapshot")).resolve()


@lru_cache(maxsize=1)
def configuration():
    filename = os.environ.get("NOX_MODELS_AUDIT_ASSETS_JSON")
    if not filename:
        raise ValueError("Set NOX_MODELS_AUDIT_ASSETS_JSON to a local copy of assets.example.json with your asset paths.")
    filename = Path(filename).expanduser().resolve()
    data = json.loads(filename.read_text())
    if not isinstance(data.get("paths"), dict):
        raise ValueError("The asset overlay must contain an object named paths.")
    return filename.parent, data["paths"]


def asset_path(key, verify=True):
    directory, paths = configuration()
    value = paths.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing asset path in the JSON overlay: " + key)
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = directory / path
    path = path.resolve()
    if verify:
        expected = MANIFEST[key]
        if path.stat().st_size != expected["bytes"]:
            raise ValueError("Asset size mismatch: " + key)
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
        if digest.hexdigest() != expected["sha256"]:
            raise ValueError("Asset SHA-256 mismatch: " + key)
    return path


def output_path(name):
    directory = Path(os.environ.get("NOX_MODELS_AUDIT_RESULTS_DIR", HERE / "replay_results")).expanduser()
    directory.mkdir(parents=True, exist_ok=True)
    return directory / name


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="+", choices=sorted(MANIFEST))
    args = parser.parse_args()
    for key in args.keys:
        print(key, str(asset_path(key)))
