"""Probe /chat on a separately launched Razum candidate. Never deploys or falls back."""
import argparse
from dataclasses import dataclass, field
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat

from nox_ndjson_acceptance import probe

CHALLENGE = "X-NOX-Candidate-Challenge"
HEADERS = ("X-NOX-Candidate-Revision", "X-NOX-Candidate-Runtime-SHA256",
           "X-NOX-Candidate-Proof")
SOURCE_LIMIT = 4 * 1024 * 1024
_EXCLUDED_PORTS = {3000, 8000, 8080, 8780, 8790, 18780}


def _revision(s):
    return isinstance(s, str) and re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", s) is not None


def _hex64(s):
    return isinstance(s, str) and re.fullmatch(r"[a-f0-9]{64}", s) is not None


def _isolated_port(port):
    # The caller selects an unallocated candidate port >= 20000; never default
    # to the working model ports. This is not a port discovery command.
    return type(port) is int and 20000 <= port <= 65535 and port not in _EXCLUDED_PORTS


def _read(path, limit, *, private=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size < 1 or meta.st_size > limit:
            raise ValueError("unusable file")
        if private and (meta.st_mode & 0o077 or meta.st_uid != os.geteuid()):
            raise ValueError("private file required")
        data = f.read(limit + 1)
        if not data or len(data) > limit:
            raise ValueError("unusable file")
        return data


def runtime_sha(path):
    return hashlib.sha256(_read(path, SOURCE_LIMIT)).hexdigest()


def proof_key(path):
    text = _read(path, 65, private=True).decode("ascii").removesuffix("\n")
    if not _hex64(text):
        raise ValueError("expected 32-byte proof key in hexadecimal")
    return bytes.fromhex(text)


def _signature(key, revision, digest, port, challenge):
    body = f"nox-exec3-isolated-chat-v1\n{revision}\n{digest}\n{port}\n{challenge}\n".encode("ascii")
    return hmac.digest(key, body, "sha256").hex()


@dataclass(frozen=True)
class CandidateRuntime:
    """The trusted candidate launcher sets values once from measured source and actual port."""
    revision: str
    digest: str
    port: int
    key: bytes = field(repr=False)

    def __post_init__(self):
        if (not _revision(self.revision) or not _hex64(self.digest) or not _isolated_port(self.port)
                or type(self.key) is not bytes or len(self.key) != 32):
            raise ValueError("invalid candidate identity")

    @classmethod
    def from_file(cls, revision, served_source, port, key):
        return cls(revision, runtime_sha(served_source), port, key)

    def signed_headers(self, request_headers):
        """Use only on the candidate's authenticated HTTP 200 /chat stream."""
        values = request_headers.get_all(CHALLENGE, [])
        if len(values) != 1 or not _hex64(values[0]):
            return {}
        signed = _signature(self.key, self.revision, self.digest, self.port, values[0])
        return dict(zip(HEADERS, (self.revision, self.digest, signed)))


def with_candidate_proof(handler_type, identity, bearer):
    """Install only in the independently started candidate, never on a proxy."""
    if not isinstance(bearer, str) or re.fullmatch(r"[A-Za-z0-9._~-]{32,128}", bearer) is None:
        raise ValueError("invalid candidate bearer")
    expected = ("Bearer " + bearer).encode("ascii")

    class WithProof(handler_type):
        _candidate_status = None

        def send_response(self, code, message=None):
            self._candidate_status = code
            super().send_response(code, message)

        def end_headers(self):
            auth = self.headers.get_all("Authorization", [])
            address = self.server.server_address
            if (self._candidate_status == 200 and self.command == "POST" and self.path == "/chat"
                    and address == ("127.0.0.1", identity.port)
                    and len(auth) == 1 and len(auth[0]) <= 135
                    and hmac.compare_digest(auth[0].encode("latin-1"), expected)):
                for key, value in identity.signed_headers(self.headers).items():
                    self.send_header(key, value)
            super().end_headers()

    return WithProof


@dataclass(frozen=True)
class ExpectedIdentity:
    runtime: CandidateRuntime
    challenge: str

    def verifies(self, response_headers):
        values = [response_headers.get_all(name, []) for name in HEADERS]
        if any(len(entry) != 1 for entry in values):
            return False
        rev, digest, signature = [entry[0] for entry in values]
        r = self.runtime
        return (rev == r.revision and digest == r.digest and _hex64(signature)
                and hmac.compare_digest(signature, _signature(r.key, rev, digest, r.port,
                                                             self.challenge)))


def run(port, revision, expected_runtime_sha, served_source, key, *, bearer, run_probe=probe):
    """Probe only after comparing the on-disk verified build to the expected hash."""
    if not _isolated_port(port):
        return {"candidate_runtime": "NOT_RUN", "reason": "explicit_isolated_port_required"}
    if not _revision(revision) or not _hex64(expected_runtime_sha):
        return {"candidate_runtime": "NOT_RUN", "reason": "invalid_release_pins"}
    try:
        runtime = CandidateRuntime.from_file(revision, served_source, port, key)
    except (OSError, ValueError):
        return {"candidate_runtime": "NOT_RUN", "reason": "candidate_source_or_key_unavailable"}
    if not hmac.compare_digest(runtime.digest, expected_runtime_sha):
        return {"candidate_runtime": "NOT_RUN", "reason": "candidate_source_hash_mismatch"}
    if not isinstance(bearer, str) or re.fullmatch(r"[A-Za-z0-9._~-]{32,128}", bearer) is None:
        return {"candidate_runtime": "NOT_RUN", "reason": "candidate_bearer_unavailable"}
    identity = ExpectedIdentity(runtime, secrets.token_hex(32))
    result = run_probe(port, "Серверная проверка: кратко объясни, что такое потоковый ответ.",
                       bearer=bearer, identity=identity)
    return {"candidate_runtime": "PASS" if result.ok else "FAIL", "reason": result.code,
            "revision": revision, "first_ms": result.first_ms, "done_ms": result.done_ms,
            "frames": result.frames, "target": "isolated_local_candidate"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, required=True, help="explicit candidate port >= 20000")
    p.add_argument("--revision", required=True, help="pinned immutable Git commit")
    p.add_argument("--runtime-sha256", required=True, help="pinned hash of the assembled service")
    p.add_argument("--source", type=Path, required=True, help="assembled candidate source")
    p.add_argument("--proof-key-file", type=Path, required=True, help="private run-specific key")
    p.add_argument("--bearer-file", type=Path, required=True, help="private isolated service bearer")
    a = p.parse_args()
    try:
        key = proof_key(a.proof_key_file)
        bearer = _read(a.bearer_file, 129, private=True).decode("ascii").removesuffix("\n")
    except (OSError, ValueError):
        result = {"candidate_runtime": "NOT_RUN", "reason": "private_inputs_unavailable"}
    else:
        result = run(a.port, a.revision, a.runtime_sha256, a.source, key, bearer=bearer)
    print(json.dumps(result, sort_keys=True))
    return {"PASS": 0, "FAIL": 1, "NOT_RUN": 65}[result["candidate_runtime"]]


if __name__ == "__main__":
    raise SystemExit(main())
