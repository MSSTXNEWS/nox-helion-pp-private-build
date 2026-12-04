#!/usr/bin/env python3
"""Read-only negative preflight. This tool cannot authorize a production switch."""
import argparse
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

NOT_RUN = 65


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def endpoint_ok(url):
    try:
        parts = urllib.parse.urlsplit(url)
        return bool(
            url.startswith("https://")
            and parts.hostname and not parts.username and not parts.password
            and parts.port in (None, 443)
            and "?" not in url and "#" not in url
            and re.fullmatch(r"/[A-Za-z0-9._~/-]{1,240}", parts.path)
            and not any(p in {"", ".", ".."} for p in parts.path[1:].split("/"))
            and not any(ord(ch) < 33 or ord(ch) > 126 or ch == "\\" for ch in url)
            and "@" not in parts.netloc
        )
    except ValueError:
        return False


def probe(url, release, opener=None):
    if not url or not release:
        return NOT_RUN, "owner_session_contract_missing"
    if not endpoint_ok(url) or not re.fullmatch(r"[a-f0-9]{40}", release):
        return 2, "invalid_owner_session_contract"
    if opener is None:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        req = urllib.request.Request(
            url, method="GET", headers={"Accept": "application/json", "Cache-Control": "no-cache"}
        )
        with opener.open(req, timeout=10) as res:
            status, markers = res.status, (res.headers.get_all("X-NOX-Release") or [])
    except urllib.error.HTTPError as err:
        with err:
            status, markers = err.code, (err.headers.get_all("X-NOX-Release") or [])
    except (OSError, ValueError):
        return 1, "session_endpoint_unreachable"
    if status not in (401, 403):
        return 1, "anonymous_denial_not_proven"
    if markers != [release]:
        return 1, "session_endpoint_release_not_proven"
    return NOT_RUN, "anonymous_denied_owner_browser_not_run"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--owner-session-url", help="Existing, approved HTTPS owner identity endpoint")
    p.add_argument("--expected-release", help="Expected 40-char commit returned by that endpoint")
    args = p.parse_args(argv)
    code, reason = probe(args.owner_session_url, args.expected_release)
    print("VERIFY owner_session_wiring " + ("NOT_RUN" if code == NOT_RUN else "FAIL") + " " + reason)
    return code


if __name__ == "__main__":
    sys.exit(main())
