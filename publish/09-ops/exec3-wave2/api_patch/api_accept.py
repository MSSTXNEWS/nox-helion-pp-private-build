"""K1 live-backend smoke only; does not execute or attest the staged candidate."""
import argparse
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import stat

KEY = Path("/workspace/nox/state/exec3_protected_live/owner.token")
MAX = 1024 * 1024


def read_private_key(path=KEY):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.geteuid() or meta.st_mode & 0o077:
            raise ValueError("private file required")
        data = f.read(130).strip()
    if not re.fullmatch(rb"[A-Za-z0-9._~-]{32,128}", data):
        raise ValueError("invalid credential file")
    return data.decode("ascii")


def request(path, payload=None, key=None):
    con = http.client.HTTPConnection("127.0.0.1", 18780, timeout=40)
    headers = {"Content-Type": "application/json"}
    if key is not None:
        headers["Authorization"] = "Bearer " + key
    try:
        con.request("GET" if payload is None else "POST", path,
                    None if payload is None else json.dumps(payload).encode(), headers)
        res = con.getresponse()
        if path == "/api/turn" and key is None:
            return res.status, None
        raw = res.read(MAX + 1)
        if len(raw) > MAX:
            return 0, None
        return res.status, json.loads(raw)
    except (OSError, ValueError, http.client.HTTPException):
        return 0, None
    finally:
        con.close()


def accept(key, send=request):
    status, health = send("/health")
    if status != 200 or not isinstance(health, dict) or health.get("ok") is not True:
        return 71, "api_health_failed", 0
    session = "exec3-api-check-" + secrets.token_hex(12)
    challenge = {"message": "Служебная проверка API.", "session": session, "depth": 0}
    if send("/api/turn", challenge)[0] != 401 or send("/api/turn", challenge, secrets.token_urlsafe(34))[0] != 401:
        return 72, "unauthorized_not_rejected", 0
    first = secrets.randbelow(900000) + 100000
    second = first + 1 if first < 999999 else first - 1
    for done, code in enumerate((first, second)):
        prompt = {"message": f"Служебная проверка. В ответе выведи только число {code}.",
                  "session": session, "depth": 0}
        status, response = send("/api/turn", prompt, key)
        if status != 200 or not isinstance(response, dict):
            return 73, "live_response_unavailable", done
        final = response.get("final")
        path = str(response.get("path") or "").upper()
        if (not isinstance(final, str) or final.strip() != str(code)
                or bool(response.get("error"))
                or path.startswith(("HOLD", "ERROR", "CANCEL"))):
            return 74, "live_response_not_verified", done
    return 0, "two_live_api_turns", 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        key = read_private_key()
    except (OSError, ValueError):
        print("VERIFY K1_API NOT_RUN private_owner_lane_unavailable candidate_runtime=NOT_RUN")
        return 75
    result, reason, turns = accept(key)
    print(f"VERIFY K1_API {'PASS' if result == 0 else 'FAIL'} {reason} turns={turns} "
          "target=existing_live_backend stage_activation=false candidate_runtime=NOT_RUN")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
