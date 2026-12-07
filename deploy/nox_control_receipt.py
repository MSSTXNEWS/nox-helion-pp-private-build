#!/usr/bin/env python3
"""Bounded native observation and append-only receipts through existing Git auth.

No credentials are read, printed or added to artifacts. The optional publish
operation writes only this sanitized report to the same private repository.
It neither runs maintenance actions nor changes a production process.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request


ROOT = Path(os.environ.get("NOX_ROOT", "/workspace/nox"))


def command(args, cwd=None, timeout=15, data=None, env=None):
    result = subprocess.run(args, input=data, text=True, capture_output=True, cwd=cwd,
                            timeout=timeout, env=env)
    if result.returncode:
        # stderr can include authenticated remote URLs. Never propagate it.
        raise RuntimeError(Path(args[0]).name + " exited " + str(result.returncode))
    return result.stdout.strip()


def http_json(port, path, timeout=3):
    with urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=timeout) as response:
        raw = response.read(256 * 1024 + 1)
        if len(raw) > 256 * 1024:
            raise ValueError("response too large")
        return json.loads(raw)


def observe(nonce):
    report = {"schema": "NOX_NATIVE_RECEIPT_V1", "nonce": nonce,
              "observed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "native_observation": True, "changes_applied": False}
    repo = ROOT / "control_repo"
    try:
        report["control_commit"] = command(["git", "rev-parse", "HEAD"], cwd=repo)
    except Exception as error:
        report["control_error"] = type(error).__name__
    try:
        stat = os.statvfs(ROOT)
        report["disk"] = {"total_bytes": stat.f_blocks * stat.f_frsize, "available_bytes": stat.f_bavail * stat.f_frsize}
    except OSError:
        report["disk"] = None
    try:
        raw = command(["nvidia-smi", "--query-gpu=uuid,name,memory.total,memory.used,driver_version", "--format=csv,noheader,nounits"])
        report["gpus"] = [dict(zip(("uuid", "name", "total_mib", "used_mib", "driver"), [x.strip() for x in line.split(",")]))
                          for line in raw.splitlines()]
    except Exception as error:
        report["gpu_error"] = type(error).__name__
    for label, port in (("brain", 8790), ("web", 8080), ("body", 8104)):
        try:
            data = http_json(port, "/health")
            if not isinstance(data, dict): raise ValueError("invalid health response")
            report[label] = {k: data[k] for k in ("ok", "status", "release", "dispatch") if k in data}
            if label == "brain" and isinstance(data.get("brain"), dict):
                report[label]["state"] = data["brain"].get("state")
        except Exception as error:
            report[label] = {"reachable": False, "error": type(error).__name__}
    try:
        raw = command(["supervisorctl", "status"])
        report["services"] = [line[:250] for line in raw.splitlines() if line.startswith("nox")]
    except Exception as error:
        report["services_error"] = type(error).__name__
    try:
        queue = http_json(8790, "/canon/queue")
        report["queue"] = {k: queue[k] for k in ("status", "state", "agents", "counts", "worker_slots", "active", "mode") if k in queue}
    except Exception as error:
        report["queue"] = {"error": type(error).__name__}
    report["processes"] = []
    for path in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = path.read_bytes().split(b"\0")
            scripts = [a.decode("utf-8", "replace") for a in args if a.endswith((b"razum_service.py", b"nox_web8080.py", b"web_adapter.py", b"run_canon_queue.py", b"nox_control_poll.py"))]
            if scripts:
                report["processes"].append({"pid": int(path.parent.name), "scripts": scripts})
        except (OSError, ValueError):
            continue
    return report


def publish(report, repo):
    """Never push K1 status to a public or unverified GitHub repository."""
    url = "https://api.github.com/repos/MSSTXNEWS/nox-helion-pp-private-build"
    request = urllib.request.Request(url, headers={"Accept":"application/vnd.github+json",
                                                  "User-Agent":"NOX-receipt-private-gate"})
    try:
        with urllib.request.urlopen(request, timeout=7) as response:
            meta = json.loads(response.read(100_000))
        if meta.get("private") is not True:
            raise RuntimeError("HOLD_PUBLIC_GITHUB_RECEIPT_DESTINATION")
    except (OSError,ValueError,TypeError) as error:
        raise RuntimeError("HOLD_PRIVATE_REPO_UNVERIFIED") from error
    branch = "nox-runtime-receipts"
    ref = "refs/heads/" + branch
    parent = command(["git", "ls-remote", "--heads", "origin", ref], cwd=repo, timeout=30)
    parent = parent.split()[0] if parent else None
    if parent:
        command(["git", "fetch", "--depth", "1", "origin", ref + ":refs/remotes/origin/" + branch], cwd=repo, timeout=60)
    with tempfile.TemporaryDirectory(prefix="nox-receipt-") as temporary:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(temporary) / "index"),
                   GIT_AUTHOR_NAME="NOX runtime", GIT_AUTHOR_EMAIL="nox@localhost",
                   GIT_COMMITTER_NAME="NOX runtime", GIT_COMMITTER_EMAIL="nox@localhost")
        def git(args, data=None, timeout=30):
            return command(["git", *args], cwd=repo, data=data, timeout=timeout, env=env)
        git(["read-tree", parent] if parent else ["read-tree", "--empty"])
        payload = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        blob = git(["hash-object", "-w", "--stdin"], payload)
        path = "reports/" + report["nonce"] + ".json"
        git(["update-index", "--add", "--cacheinfo", "100644," + blob + "," + path])
        tree = git(["write-tree"])
        args = ["commit-tree", tree]
        if parent: args += ["-p", parent]
        sha = git(args, "NOX native receipt " + report["nonce"] + "\n")
        git(["push", "origin", sha + ":" + ref], timeout=60)
    return sha


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--nonce", required=True)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}", args.nonce):
        parser.error("invalid nonce")
    path = ROOT / "state/control_receipts" / (args.nonce + ".json")
    published_path = path.with_suffix(".published.json")
    if args.publish and published_path.is_file():
        prior = json.loads(published_path.read_text(encoding="utf-8"))
        if prior.get("published") is True:
            print(json.dumps({**prior, "replay": True}, ensure_ascii=False))
            return 0
    report = observe(args.nonce)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    result = {"nonce": args.nonce, "local_receipt": str(path), "published": False}
    if args.publish:
        try:
            result.update(published=True, commit=publish(report, ROOT / "control_repo"))
            published_path.write_text(json.dumps(result) + "\n", encoding="utf-8")
        except Exception as error:
            result.update(published=False, error=type(error).__name__ + ": " + str(error))
    print(json.dumps(result, ensure_ascii=False))
    return 0 if not args.publish or result["published"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
