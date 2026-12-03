"""Install pinned, checksum-verified RU/ES lexicons and the optional Silero VAD model."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import urllib.request

MANIFEST = Path(__file__).with_name("micro_models.json")


def install_file(item, dest):
    path = dest / item["name"]
    if (
        path.is_file()
        and path.stat().st_size == item["bytes"]
        and hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
    ):
        return
    request = urllib.request.Request(
        item["url"], headers={"User-Agent": "NOX-micro-models/1"}
    )
    with tempfile.NamedTemporaryFile(dir=dest, delete=False) as handle:
        stage = Path(handle.name)
    try:
        h = hashlib.sha256()
        count = 0
        with (
            urllib.request.urlopen(request, timeout=30) as response,
            stage.open("wb") as sink,
        ):
            while chunk := response.read(65536):
                count += len(chunk)
                if count > item["bytes"]:
                    raise ValueError(f"oversized resource: {item['name']}")
                h.update(chunk)
                sink.write(chunk)
            sink.flush()
            os.fsync(sink.fileno())
        if count != item["bytes"] or h.hexdigest() != item["sha256"]:
            raise ValueError(f"integrity mismatch: {item['name']}")
        os.replace(stage, path)
    finally:
        stage.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--directory",
        type=Path,
        default=Path(
            os.environ.get(
                "NOX_MICRO_DIR",
                Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
                / "models/micro/signals",
            )
        ),
    )
    parser.add_argument(
        "--groups", nargs="+", choices=("ru", "es", "vad"), default=("ru", "es")
    )
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    resources = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for group in dict.fromkeys(args.groups):
        record = resources[group]
        # Install attribution before making the data available for inference.
        for item in reversed(record["files"]):
            install_file(item, args.directory)
        print(
            group, record["revision"], record["files"][0]["sha256"], record["license"]
        )


if __name__ == "__main__":
    main()
