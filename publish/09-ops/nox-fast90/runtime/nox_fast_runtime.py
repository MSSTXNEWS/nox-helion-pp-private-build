"""Opt-in selfwork adapter. No model launches, networking, or configuration writes."""
import json
import os
from pathlib import Path
import re
import stat


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _secure_json(path):
    path = Path(path)
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("policy path is not private")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        mode = os.fstat(f.fileno())
        if not stat.S_ISREG(mode.st_mode) or mode.st_uid != os.geteuid() or mode.st_mode & 0o077:
            raise ValueError("policy is not owner-only")
        blob = f.read(262145)
    if len(blob) > 262144:
        raise ValueError("policy too large")
    return json.loads(blob, object_pairs_hook=_unique)


def _route(value):
    m = re.fullmatch(r"http://127\.0\.0\.1:([1-9][0-9]{0,4})",value) if type(value) is str else None
    return bool(m and 1024 <= int(m[1]) <= 65535)


def selection(state, models, *, active_chat, broker_ready, derive=None):
    """Return bounded available direct writers; never auto-load from the catalog."""
    if active_chat or not broker_ready:
        return [], "chat_active_or_shared_admission_unavailable"
    try:
        if derive is None:
            from capacity_limit import derive
        root = Path(state) / "selfwork"
        data = _secure_json(root / "fast90_profile.json")
        if type(data) is not dict or set(data) != {"expected_profile","config","observations","routes"}:
            raise ValueError("invalid policy fields")
        opts=data["config"]
        if type(opts) is not dict or set(opts)-{"chat_reserve_mib","chat_p95_limit_ms","hard_writer_max","hard_cpu_max"}:
            raise ValueError("invalid limits")
        ready = derive(data["observations"],expected_profile=data["expected_profile"], **opts)
        cap = ready.writer_cap
        if ready.status != "READY" or type(cap) is not int or not 1 <= cap <= 128:
            return [], "no_fresh_positive_measured_limit"
        rows = data["routes"]
        if type(rows) is not list or not 1 <= len(rows) <= 128:
            raise ValueError("invalid loaded-model routes")
        known=set()
        for item in rows:
            if type(item) is not dict or set(item) != {"url","model"} or not _route(item["url"]):
                raise ValueError("invalid loaded-model route")
            model=item["model"]
            if type(model) is not str or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./:_-]{0,159}",model) is None:
                raise ValueError("invalid model id")
            if (item["url"],model) in known:
                raise ValueError("duplicate route")
            known.add((item["url"],model))
        chosen=[]
        seen=set()
        for m in models:
            if (m.get("via")=="direct" and (m.get("url"),m.get("model")) in known
                    and m["url"] not in seen):
                chosen.append(m); seen.add(m["url"])
                if len(chosen)==cap:
                    break
        return chosen, "eligible_resident_models" if chosen else "no_eligible_resident_models"
    except (ImportError, OSError, TypeError, ValueError, KeyError, AttributeError, RecursionError):
        return [], "capacity_or_model_profile_unavailable"
