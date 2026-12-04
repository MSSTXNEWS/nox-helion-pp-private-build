"""One-shot K1 model selection: direct, resident and explicitly pinned loopback."""
import json
import os
from pathlib import Path
import re
import stat
import urllib.error
import urllib.request

_ORIGIN = re.compile(r"http://127\.0\.0\.1:([1-9][0-9]{0,4})/?\Z")
_LIMIT = 1024 * 1024


def _origin(value):
    match = _ORIGIN.fullmatch(value) if type(value) is str else None
    if not match or int(match[1]) > 65535:
        raise ValueError("body origin must be literal loopback HTTP with a valid port")
    return value.rstrip("/")


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate topology key")
        result[key] = value
    return result


def _invalid_constant(_):
    raise ValueError("invalid topology constant")


def _read(source):
    source = Path(source)
    if source.name != "nox_topology.json" or source.resolve(strict=True) != source.absolute():
        raise ValueError("expected nonsymlink nox_topology.json")
    fd = os.open(source, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        meta = os.fstat(stream.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size > _LIMIT:
            raise ValueError("invalid topology file")
        data = stream.read(_LIMIT + 1)
    if len(data) > _LIMIT:
        raise ValueError("oversized topology")
    return json.loads(data, object_pairs_hook=_pairs, parse_constant=_invalid_constant)


def _private_directory(path):
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("candidate directory must not traverse symlinks")
    meta = path.stat()
    if not stat.S_ISDIR(meta.st_mode) or meta.st_uid != os.geteuid() or meta.st_mode & 0o077:
        raise ValueError("candidate directory must be private")


def prepare(temp_root, source_topology, *, approved_origin):
    """Project the existing body registration into a private disposable root.

    The caller must independently pin approved_origin; never source it from
    the topology being checked. Return overrides for a clean worker env.
    This function performs no health checks, downloads, launches or requests.
    """
    approved = _origin(approved_origin)
    t = _read(source_topology)
    body = t.get("body") if type(t) is dict else None
    if (type(body) is not dict or
            (body.get("status"), body.get("via"), body.get("kind")) != ("up", "direct", "resident") or
            _origin(body.get("url")) != approved or
            (t.get("body_url") is not None and _origin(t["body_url"]) != approved)):
        raise ValueError("trusted direct resident body not confirmed")
    root = Path(temp_root).absolute()
    _private_directory(root)
    if Path(source_topology).resolve().is_relative_to(root):
        raise ValueError("source topology must be outside the disposable root")
    state = root / "state"
    state.mkdir(mode=0o700, exist_ok=True)
    _private_directory(state)
    target = state / "nox_topology.json"
    # Direct common.model_of() needs no model ID. Never copy arbitrary strings,
    # credentials, advisors, roles, routes, or resident launch settings.
    with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                          os.O_NOFOLLOW, 0o600), "w", encoding="utf-8") as stream:
        json.dump({"body_url": approved, "body": {"url": approved, "status": "up",
                                                 "via": "direct", "kind": "resident"},
                   "advisors": {}, "by_role": {}}, stream, separators=(",", ":"))
    return {"NOX_ROOT": str(root), "NOX_TOPOLOGY": str(target), "NOX_BODY_URL": approved,
            "NOX_HOST": "127.0.0.1", "NOX_SENIORS": "", "NOX_COUNCIL_LOCAL": "",
            "NOX_PORT_OPUS": "0", "NOX_PORT_GLM": "0", "NOX_PORT_CODER": "0",
            "NOX_PORT_CASCADE": "0", "NOX_DECOMP": "0", "NOX_REFINE": "0",
            "NOX_PAR_ADV": "0", "NOX_VERIFY": "0", "NOX_MEM_WRITE": "0",
            "NOX_KV_REUSE": "0", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}


class _Policy(urllib.request.BaseHandler):
    def __init__(self, target):
        self.target = target

    def http_request(self, req):
        if req.get_method() != "POST" or req.full_url != self.target:
            raise urllib.error.URLError("candidate HTTP request denied")
        return req

    https_request = http_request


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def install_candidate_http_guard(approved_origin):
    """Child-only urllib opener; no proxy or redirect; not an OS firewall."""
    approved = _origin(approved_origin)
    opener = urllib.request.OpenerDirector()
    for handler in (_Policy(approved + "/v1/chat/completions"),
                    urllib.request.HTTPHandler(), urllib.request.HTTPDefaultErrorHandler(),
                    urllib.request.HTTPErrorProcessor(), _NoRedirect()):
        opener.add_handler(handler)
    urllib.request.install_opener(opener)
    return opener
