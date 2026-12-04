"""Acceptance helper for Razum POST /chat (stream=true); loopback only."""
from dataclasses import dataclass
import http.client
import json
import math
import socket
import threading
import time

_ALLOWED = {"meta", "progress", "phase", "heartbeat", "delta", "done", "error"}


@dataclass(frozen=True)
class Result:
    ok: bool
    code: str
    frames: int
    first_ms: float | None
    done_ms: float | None


class Rejected(Exception):
    pass


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _substantive(text):
    return isinstance(text, str) and any(c.isalnum() for c in text)


def _failed_label(value):
    return isinstance(value, str) and value.strip().upper().startswith(
        ("HOLD", "ERROR", "CANCEL", "FAIL", "ABORT", "TIMEOUT")
    )


def probe(port, question, *, bearer=None, first_timeout=15, total_timeout=60,
          max_frame=32768, max_total=524288, max_frames=4096,
          on_first=None, identity=None, expected_final=None):
    """Return sanitized metadata; never return prompt, model output or keys."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid loopback port")
    if not isinstance(question, str) or not question.strip() or len(question.encode()) > 8192:
        raise ValueError("invalid synthetic question")
    if any(type(t) not in (int, float) or not math.isfinite(t) for t in (first_timeout, total_timeout)):
        raise ValueError("invalid deadline")
    if not 0 < first_timeout <= total_timeout <= 300:
        raise ValueError("invalid deadline order")
    if (any(type(n) is not int for n in (max_frame, max_total, max_frames))
            or not 1 <= max_frame <= min(max_total, 1048576)
            or not 1 <= max_total <= 4194304 or not 1 <= max_frames <= 8192):
        raise ValueError("invalid response limits")
    if bearer is not None and (not isinstance(bearer, str) or not 32 <= len(bearer) <= 128
                               or not all(c.isascii() and (c.isalnum() or c in "._~-") for c in bearer)):
        raise ValueError("invalid bearer")
    if expected_final is not None and (not isinstance(expected_final, str)
                                       or not expected_final or len(expected_final) > 1024):
        raise ValueError("invalid expected output")
    delta_text = []
    begin = time.monotonic()
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=first_timeout)
    frames = total = 0
    first = done = None
    pending = bytearray()
    headers = {"Content-Type": "application/json", "Accept": "application/x-ndjson",
               "Connection": "close"}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    if identity is not None:
        headers["X-NOX-Candidate-Challenge"] = identity.challenge
    lock = threading.Lock()
    first_seen = threading.Event()
    stopped = threading.Event()
    first_timer = total_timer = None
    response = None
    sock = None

    def stop_socket(first_only):
        with lock:
            if stopped.is_set() or (first_only and first_seen.is_set()):
                return
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def elapsed():
        return time.monotonic() - begin

    def deadline():
        now = elapsed()
        if first is None and now >= first_timeout:
            raise Rejected("first_token_timeout")
        if now >= total_timeout:
            raise Rejected("total_timeout")

    try:
        conn.connect()
        sock = conn.sock
        first_timer = threading.Timer(max(0, first_timeout - elapsed()), stop_socket, (True,))
        total_timer = threading.Timer(max(0, total_timeout - elapsed()), stop_socket, (False,))
        for timer in (first_timer, total_timer):
            timer.daemon = True
            timer.start()
        conn.request("POST", "/chat", body=json.dumps({"q": question, "source": "web",
                                                      "stream": True, "depth": 0}, ensure_ascii=False).encode(),
                     headers=headers)
        response = conn.getresponse()
        deadline()
        if response.status != 200:
            raise Rejected("http_status")
        if identity is not None and not identity.verifies(response.headers):
            raise Rejected("candidate_identity_not_verified")
        typ = response.getheader("Content-Type", "").partition(";")[0].strip().lower()
        if typ not in ("application/x-ndjson", "application/ndjson"):
            raise Rejected("not_ndjson")
        while True:
            deadline()
            sock.settimeout(max(0.001, (first_timeout if first is None else total_timeout) - elapsed()))
            data = response.read1(min(8192, max_total - total + 1))
            deadline()
            if not data:
                if pending:
                    raise Rejected("truncated_frame")
                if first is None:
                    raise Rejected("no_substantive_delta")
                if done is None:
                    raise Rejected("missing_done")
                break
            total += len(data)
            if total > max_total:
                raise Rejected("total_limit")
            pending.extend(data)
            while b"\n" in pending:
                end = pending.index(b"\n")
                if end > max_frame:
                    raise Rejected("frame_limit")
                line = bytes(pending[:end])
                del pending[:end + 1]
                if not line.strip():
                    continue
                frames += 1
                if frames > max_frames:
                    raise Rejected("event_limit")
                if done is not None:
                    raise Rejected("event_after_done")
                try:
                    event = json.loads(line.decode("utf-8"), object_pairs_hook=_unique)
                except (ValueError, RecursionError):
                    raise Rejected("invalid_json") from None
                if not isinstance(event, dict) or type(event.get("t")) is not str or event["t"] not in _ALLOWED:
                    raise Rejected("invalid_event")
                kind = event["t"]
                if (kind == "error" or event.get("error")
                        or _failed_label(event.get("status")) or _failed_label(event.get("path"))):
                    raise Rejected("stream_error_or_hold")
                if kind == "delta":
                    if not isinstance(event.get("text"), str):
                        raise Rejected("invalid_delta")
                    if expected_final is not None:
                        delta_text.append(event["text"])
                    if first is None and _substantive(event["text"]):
                        with lock:
                            deadline()
                            first = elapsed()
                            first_seen.set()
                        if on_first is not None:
                            on_first()
                elif kind == "done":
                    if (event.get("status") != "ok" or not _substantive(event.get("final"))
                            or _failed_label(event.get("final"))):
                        raise Rejected("invalid_done")
                    if first is None:
                        raise Rejected("no_substantive_delta")
                    if expected_final is not None and (event["final"].strip() != expected_final
                            or "".join(delta_text).strip() != expected_final):
                        raise Rejected("nonce_mismatch")
                    done = elapsed()
            if len(pending) > max_frame:
                raise Rejected("frame_limit")
    except Rejected as e:
        verdict = str(e)
    except (TimeoutError, OSError, http.client.HTTPException):
        try:
            deadline()
        except Rejected as e:
            verdict = str(e)
        else:
            verdict = "transport_error"
    else:
        verdict = "stream_verified"
    finally:
        with lock:
            stopped.set()
        for timer in (first_timer, total_timer):
            if timer is not None:
                timer.cancel()
        if response is not None:
            response.close()
        conn.close()
    return Result(verdict == "stream_verified", verdict, frames,
                  None if first is None else round(first * 1000, 3),
                  None if done is None else round(done * 1000, 3))
