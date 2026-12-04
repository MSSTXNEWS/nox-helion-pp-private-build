"""Start exact pinned Razum in a disposable fixture environment, not production."""
import argparse
import hashlib
import hmac
import http.server
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import secrets
import select
import signal
import socket
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
# Isolated Python deliberately excludes script dir.
sys.path.insert(0, str(HERE))
from candidate_stream_accept import (CandidateRuntime, ExpectedIdentity,
                                     with_candidate_proof, _isolated_port)
from nox_ndjson_acceptance import probe

ENTRY = "razum_service.py"
MAX_FILE = 4 * 1024 * 1024
MAX_BUNDLE = 32 * 1024 * 1024
MAX_PINS = 128
READY = b"R"
MISSING = b"M"
MODEL = b"U"


class Reject(Exception):
    pass


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _read(fd, cap):
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or not 1 <= meta.st_size <= cap:
            raise Reject("invalid_input_file")
        data = f.read(cap + 1)
        if not 1 <= len(data) <= cap:
            raise Reject("invalid_input_file")
        return data


def _readfile(path, cap):
    return _read(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), cap)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _is_sha(s):
    return isinstance(s, str) and re.fullmatch(r"[a-f0-9]{64}", s) is not None


def _layout(manifest_file, stage, revision, runtime_sha, target):
    if (not isinstance(revision, str) or re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", revision) is None
            or not _is_sha(runtime_sha)):
        raise Reject("invalid_release_pins")
    try:
        manifest = json.loads(_readfile(manifest_file, 24576), object_pairs_hook=_unique)
    except (ValueError, RecursionError, UnicodeError):
        raise Reject("invalid_manifest") from None
    if not isinstance(manifest, dict) or set(manifest) != {"revision", "files"} or manifest["revision"] != revision:
        raise Reject("manifest_revision_mismatch")
    pins = manifest["files"]
    if not isinstance(pins, dict) or not 1 <= len(pins) <= MAX_PINS:
        raise Reject("invalid_manifest")
    if pins.get(ENTRY) != runtime_sha:
        raise Reject("candidate_entry_pin_mismatch")
    for name, digest in pins.items():
        if (re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,100}\.(?:py|json)", name) is None
                or name in {"candidate_fixture_harness.py", "candidate_stream_accept.py",
                            "nox_ndjson_acceptance.py", "model_config.py"}
                or not _is_sha(digest)):
            raise Reject("invalid_manifest_path_or_hash")
    total = 0
    dfd = os.open(stage, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name, digest in sorted(pins.items()):
            source = _read(os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dfd), MAX_FILE)
            total += len(source)
            if total > MAX_BUNDLE:
                raise Reject("candidate_bundle_limit")
            if not hmac.compare_digest(_sha(source), digest):
                raise Reject("candidate_file_hash_mismatch")
            with (target / name).open("xb") as f:
                f.write(source)
    finally:
        os.close(dfd)
    return len(pins)


def _write_private(path, data):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as file:
        file.write(data)


def _socket():
    for _ in range(8):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", 0))
            if _isolated_port(s.getsockname()[1]):
                return s
        except BaseException:
            s.close()
            raise
        s.close()
    raise Reject("candidate_port_unavailable")


def _worker(runtime, sock_fd, ready_fd):
    conn = socket.socket(fileno=sock_fd)
    with conn:
        port = conn.getsockname()[1]
        if conn.getsockname()[0] != "127.0.0.1" or not _isolated_port(port):
            return 65
        config = json.loads(_readfile(runtime.parent / "private.json", 4096))
        if config["port"] != port:
            return 65
        try:
            import model_config
            model_config.install_candidate_http_guard(config["fixture_origin"])
        except (ModuleNotFoundError, AttributeError):
            os.write(ready_fd, MISSING)
            return 66
        except (OSError, ValueError):
            os.write(ready_fd, MODEL)
            return 67
        # Avoid Razum __main__: no boot, seed, watcher or nightly jobs.
        sys.path.insert(0, str(runtime))
        try:
            # Load the exact approved entry file, not python search fallback.
            spec = importlib.util.spec_from_file_location("razum_service", runtime / ENTRY)
            if spec is None or spec.loader is None:
                raise ModuleNotFoundError(ENTRY)
            candidate = importlib.util.module_from_spec(spec)
            sys.modules["razum_service"] = candidate
            source = _readfile(runtime / ENTRY, MAX_FILE)
            digest = _sha(source)
            if not hmac.compare_digest(config["runtime_sha"], digest):
                return 68
            exec(compile(source, str(runtime / ENTRY), "exec"), candidate.__dict__)
        except (ModuleNotFoundError, ImportError):
            os.write(ready_fd, MISSING)
            return 66
        if not hasattr(candidate, "H") or not getattr(candidate, "_OWNER_GUARD", None):
            return 68
        r = CandidateRuntime(config["revision"], digest, port, bytes.fromhex(config["proof"]))
        typ = with_candidate_proof(candidate.H, r, config["bearer"])
        with http.server.ThreadingHTTPServer(("127.0.0.1", port), typ, bind_and_activate=False) as service:
            service.socket.close()
            service.socket = conn
            service.server_address = conn.getsockname()
            service.server_name = "localhost"
            service.server_port = port
            service.server_activate()
            os.write(ready_fd, READY)
            os.close(ready_fd)
            service.serve_forever(poll_interval=0.1)
    return 0


def _stop(process):
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=2)


def _execute(stage, manifest, revision, runtime_sha, topology, fixture_origin, start_timeout, turn_timeout):
    if any(type(n) not in (int, float) or not math.isfinite(n) or not 0 < n <= 45 for n in (start_timeout, turn_timeout)):
        raise Reject("invalid_timeout")
    try:
        import model_config
    except ImportError:
        raise Reject("missing_model_config_dependency") from None
    with tempfile.TemporaryDirectory(prefix="nox-exec3-fixture-") as workdir, _socket() as sock:
        temp = Path(workdir)
        runtime = temp / "runtime"
        runtime.mkdir(mode=0o700)
        count = _layout(manifest, stage, revision, runtime_sha, runtime)
        try:
            overrides = model_config.prepare(temp, topology, approved_origin=fixture_origin)
        except Exception:
            raise Reject("unsupported_or_missing_fixture_model") from None
        if not isinstance(overrides, dict) or overrides.get("NOX_ROOT") != str(temp):
            raise Reject("fixture_environment_not_isolated")
        # Selected config helper, not a shell env/source from the stage.
        home = temp / "home"
        home.mkdir()
        port = sock.getsockname()[1]
        proof = secrets.token_bytes(32)
        bearer = secrets.token_urlsafe(34)
        private = {"port": port, "proof": proof.hex(), "bearer": bearer, "revision": revision,
                   "runtime_sha": runtime_sha, "fixture_origin": fixture_origin}
        _write_private(temp / "private.json", json.dumps(private).encode())
        env = {
            "PATH": "/usr/bin:/bin", "HOME": str(home), "LANG": "C.UTF-8",
            "TMPDIR": str(temp), **overrides, "NOX_BACKEND_013": "1",
            "NOX_WORLD_BOARD_DB": str(temp / "state" / "board.sqlite3"),
            "NOX_STREAM": "1", "NOX_STYLE": "0", "NOX_ILLUSTRATE": "0",
            "NOX_WEB_SEARCH": "0", "NOX_MEM_WRITE": "0",
            "NOX_OWNER_KEYRING": json.dumps([{"sha256": _sha(bearer.encode()),
                                              "principal": "fixture", "scope": "write"}]),
        }
        read_fd, ready_fd = os.pipe()
        try:
            process = subprocess.Popen([sys.executable, "-IB", str(HERE / Path(__file__).name),
                                        "_worker", str(runtime), str(sock.fileno()), str(ready_fd)],
                                       cwd=temp, env=env, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       start_new_session=True, pass_fds=(sock.fileno(), ready_fd))
            try:
                os.close(ready_fd)
                ready_fd = -1
                sock.close()
                if not select.select([read_fd], [], [], start_timeout)[0]:
                    raise Reject("candidate_start_timeout")
                started = os.read(read_fd, 1)
                if started != READY:
                    raise Reject({MISSING: "missing_candidate_dependency", MODEL: "unsupported_fixture_model"}
                                 .get(started, "candidate_start_failed"))
                identity = ExpectedIdentity(CandidateRuntime(revision, runtime_sha, port, proof),
                                            secrets.token_hex(32))
                nonce = str(secrets.randbelow(900000) + 100000)
                answer = probe(port, "Служебная проверка: выведи только число " + nonce + ".",
                               bearer=bearer, identity=identity, expected_final=nonce,
                               first_timeout=min(10, turn_timeout), total_timeout=turn_timeout)
                return {"fixture_runtime": "PASS" if answer.ok else "FAIL", "reason": answer.code,
                        "source_revision": revision, "candidate_files": count,
                        "first_ms": answer.first_ms, "frames": answer.frames,
                        "model_scope": "synthetic_fixture_only", "live_candidate": "NOT_RUN"}
            finally:
                _stop(process)
        finally:
            os.close(read_fd)
            if ready_fd >= 0:
                os.close(ready_fd)


def execute(stage, manifest, revision, runtime_sha, topology, fixture_origin, *,
            start_timeout=8, turn_timeout=15):
    try:
        return _execute(stage, manifest, revision, runtime_sha, topology, fixture_origin,
                        start_timeout, turn_timeout)
    except (OSError, Reject) as e:
        return {"fixture_runtime": "FAIL", "reason": str(e) if isinstance(e, Reject) else "unavailable_inputs_or_os",
                "model_scope": "synthetic_fixture_only", "live_candidate": "NOT_RUN"}


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "_worker":
        return _worker(Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", type=Path, required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--revision", required=True)
    p.add_argument("--runtime-sha256", required=True)
    p.add_argument("--fixture-topology", type=Path, required=True)
    p.add_argument("--fixture-origin", required=True)
    a = p.parse_args()
    result = execute(a.stage, a.manifest, a.revision, a.runtime_sha256,
                     a.fixture_topology, a.fixture_origin)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["fixture_runtime"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
