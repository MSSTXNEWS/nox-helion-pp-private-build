#!/usr/bin/env python3
"""Gate for an already-approved rollout, using only the ordinary owner web session.

Example (selectors must match the candidate NOX UI):
    python3 browser_accept.py --url 'https://owner.example/#/chat' \
      --state /private/owner-smoke-state.json --release <immutable-build-id> \
      --assistant '.message[data-role=assistant]'

Use a dedicated owner test session and a new test conversation. The private
Playwright storage state is provided out of band and must never be committed.
X-NOX-Release must be server-generated on authenticated chat replies.
Exit codes: 0 PASS (browser path only), 1 FAIL, 2 NOT_RUN; both nonzero block.
No transcript, credentials, page URLs or browser exception text are printed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import signal
import stat
from datetime import datetime, timezone
from urllib.parse import urlsplit

BODY_LIMIT = 128 * 1024
RELEASE = re.compile(r"[A-Za-z0-9._-]{8,80}\Z")
MARKER = re.compile(r"NOX-[0-9a-f]{24}\Z")


class Outcome(Exception):
    def __init__(self, verdict, reason):
        self.verdict, self.reason = verdict, reason


def stop(verdict, reason):
    raise Outcome(verdict, reason)


def origin(url):
    p = urlsplit(url)
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        raise ValueError("https required")
    return p.scheme, p.hostname.lower(), p.port or 443


def challenge():
    token = secrets.token_hex(12)
    return (
        ("Проверка релиза. Ответь только кодом NOX-" + token
         + ", без кавычек, Markdown и пояснений.", "NOX-" + token),
        ("Возьми 24 символа после NOX- из предыдущего сообщения с кодом. "
         "Разверни их справа налево, сохрани префикс NOX-. "
         "Ответь только новым кодом, без Markdown.", "NOX-" + token[::-1]),
    )


def parse_reply(raw, content_type):
    """Require a completed, error-free API response, not a 200 shell/fixture."""
    if len(raw) > BODY_LIMIT:
        raise ValueError("oversized")
    typ = content_type.split(";", 1)[0].strip().lower()
    if typ == "application/json":
        val = json.loads(raw)
        if (not isinstance(val, dict) or val.get("error")
                or val.get("status", "ok") not in {"ok", "done"}
                or str(val.get("path", "")).upper().startswith("HOLD")):
            raise ValueError("not a successful reply")
        final = val.get("final")
    elif typ in {"application/x-ndjson", "application/ndjson", "application/jsonl"}:
        done = None
        parts = []
        for line in raw.splitlines():
            if not line.strip():
                continue
            e = json.loads(line)
            if not isinstance(e, dict) or done is not None or e.get("t") == "error":
                raise ValueError("unexpected stream event")
            if e.get("t") == "delta":
                if not isinstance(e.get("text"), str):
                    raise ValueError("bad delta")
                parts.append(e["text"])
            if e.get("t") == "done":
                if e.get("status") != "ok" or str(e.get("path", "")).upper().startswith("HOLD"):
                    raise ValueError("incomplete stream")
                done = e
        if done is None:
            raise ValueError("no done frame")
        streamed = "".join(parts).strip()
        final = done.get("final") or streamed
        if streamed and (not isinstance(final, str) or streamed != final.strip()):
            raise ValueError("stream/final disagreement")
    else:
        raise ValueError("unsupported reply content type")
    if not isinstance(final, str) or not MARKER.fullmatch(final.strip()):
        raise ValueError("not an uncanned reply")
    return final.strip()


def load_state(path, expected_host):
    if not hasattr(os, "O_NOFOLLOW"):
        stop("NOT_RUN", "secure_storage_state_platform_required")
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as f:
            s = os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o077 or s.st_uid != os.geteuid():
                stop("NOT_RUN", "storage_state_must_be_private")
            raw = f.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            stop("NOT_RUN", "storage_state_too_large")
        state = json.loads(raw)
        cookies = state.get("cookies", [])
        origins = state.get("origins", [])
        if not isinstance(cookies, list) or not isinstance(origins, list):
            raise ValueError("storage state")
        # Use a dedicated test session, not a general browsing profile.
        if not cookies or not any(c.get("value") for c in cookies):
            stop("NOT_RUN", "owner_cookie_missing")
        for c in cookies:
            if str(c.get("domain", "")).lower().lstrip(".") != expected_host or not c.get("secure"):
                stop("NOT_RUN", "use_dedicated_secure_owner_storage_state")
        for o in origins:
            if origin(o.get("origin", ""))[1] != expected_host:
                stop("NOT_RUN", "foreign_origin_in_storage_state")
        return {"cookies": cookies, "origins": origins}
    except (OSError, ValueError, TypeError, AttributeError):
        stop("NOT_RUN", "storage_state_unavailable")


def run(a, report):
    try:
        expected_origin = origin(a.url)
    except ValueError:
        stop("NOT_RUN", "invalid_production_url")
    if (not RELEASE.fullmatch(a.release) or not a.turn_path.startswith("/")
            or a.turn_path.startswith("//") or "?" in a.turn_path
            or "#" in a.turn_path or not 1 <= a.timeout <= 120):
        stop("NOT_RUN", "invalid_gate_configuration")
    state = load_state(a.state, expected_origin[1])
    try:
        from playwright.sync_api import sync_playwright, TimeoutError as BrowserTimeout
    except ImportError:
        stop("NOT_RUN", "playwright_not_installed")
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(headless=True, chromium_sandbox=True)
        except Exception:
            stop("NOT_RUN", "chromium_secure_launch_failed")
        try:
            ctx = browser.new_context(storage_state=state, ignore_https_errors=False,
                                      viewport={"width": 1280, "height": 800})
            pg = ctx.new_page()
            errors = []
            pg.on("pageerror", lambda _: errors.append(True))
            response = pg.goto(a.url, wait_until="domcontentloaded", timeout=25000)
            if response is None or response.status in {401, 403} or origin(pg.url) != expected_origin:
                stop("NOT_RUN", "owner_session_required")
            if response.status != 200:
                stop("FAIL", "entry_not_http_200")
            inp = pg.locator(a.composer).first
            try:
                inp.wait_for(state="visible", timeout=12000)
            except BrowserTimeout:
                stop("NOT_RUN", "authenticated_composer_unavailable")
            replies = pg.locator(a.assistant)
            for msg, expected in challenge():
                if errors or origin(pg.url) != expected_origin:
                    stop("FAIL", "frontend_error_or_origin_changed")
                before = replies.count()
                def is_turn(resp):
                    try:
                        req = resp.request
                        return (
                            origin(resp.url) == expected_origin
                            and urlsplit(resp.url).path == a.turn_path
                            and req.method == "POST"
                            and isinstance(req.post_data_json, dict)
                            and req.post_data_json.get("message") == msg
                        )
                    except Exception:
                        return False
                inp.fill(msg, timeout=10000)
                with pg.expect_response(is_turn, timeout=a.timeout * 1000) as pending:
                    if a.send:
                        pg.locator(a.send).first.click(timeout=10000)
                    else:
                        inp.press("Enter", timeout=10000)
                resp = pending.value
                if resp.status in {401, 403}:
                    stop("NOT_RUN", "owner_session_no_longer_valid")
                if resp.status != 200 or resp.request.redirected_from is not None:
                    stop("FAIL", "turn_http_or_redirect_failure")
                headers = resp.headers
                if headers.get("x-nox-release") != a.release:
                    stop("FAIL", "release_not_attested_by_chat_response")
                try:
                    final = parse_reply(resp.body(), headers.get("content-type", ""))
                except (ValueError, TypeError):
                    stop("FAIL", "reply_incomplete_or_invalid")
                if final != expected:
                    stop("FAIL", "live_challenge_mismatch")
                try:
                    pg.wait_for_function(
                        """([selector, count, text]) => {
                              const rows = document.querySelectorAll(selector);
                              if (rows.length <= count) return false;
                              const last = rows[rows.length-1];
                              return !!last.getClientRects().length &&
                                  last.innerText.trim() === text;
                        }""",
                        arg=[a.assistant, before, expected], timeout=12000,
                    )
                except BrowserTimeout:
                    stop("FAIL", "matching_reply_not_rendered")
                report["turns_verified"] += 1
            if errors or origin(pg.url) != expected_origin:
                stop("FAIL", "frontend_error_or_origin_changed")
        finally:
            browser.close()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", required=True, help="ordinary production chat HTTPS entry")
    p.add_argument("--release", required=True, help="expected immutable release ID")
    p.add_argument("--state", required=True, help="private Playwright storage state to use")
    p.add_argument("--assistant", required=True, help="CSS selector for assistant-only reply nodes")
    p.add_argument("--composer", default="#inp, textarea, [contenteditable=true]")
    p.add_argument("--send", help="CSS selector for send button; default is Enter")
    p.add_argument("--turn-path", default="/api/turn")
    p.add_argument("--timeout", type=int, default=75)
    a = p.parse_args(argv)
    report = {"schema": "nox.browser.acceptance.v1", "turns_verified": 0,
              "checked_at": datetime.now(timezone.utc).isoformat()}
    try:
        signal.signal(signal.SIGALRM, lambda *_: stop("FAIL", "total_timeout"))
        signal.alarm(80 + 2 * min(120, max(1, a.timeout)))
        run(a, report)
        report.update(verdict="PASS", reason="owner_browser_two_turns", release=a.release)
    except Outcome as e:
        report.update(verdict=e.verdict, reason=e.reason)
    except Exception:
        report.update(verdict="FAIL", reason="browser_or_transport_error")
    finally:
        signal.alarm(0)
    print(json.dumps(report, ensure_ascii=True))
    return {"PASS": 0, "FAIL": 1, "NOT_RUN": 2}[report["verdict"]]


if __name__ == "__main__":
    raise SystemExit(main())
