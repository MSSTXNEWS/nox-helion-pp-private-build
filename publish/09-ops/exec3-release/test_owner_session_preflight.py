import io
import unittest
from email.message import Message
from urllib.error import HTTPError

import owner_session_preflight as check

SHA = "a" * 40
URL = "https://nox.example/owner/session"


class Response:
    def __init__(self, status, markers):
        self.status = status
        self.headers = Message()
        for marker in markers:
            self.headers["X-NOX-Release"] = marker

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


class FakeOpener:
    def __init__(self, status, markers):
        self.response = Response(status, markers)

    def open(self, request, timeout):
        assert request.full_url == URL and request.get_method() == "GET"
        assert not request.has_header("Authorization") and not request.has_header("Cookie")
        assert timeout == 10
        if self.response.status >= 300:
            raise HTTPError(URL, self.response.status, "", self.response.headers, io.BytesIO())
        return self.response


class Preflight(unittest.TestCase):
    def test_no_contract(self):
        self.assertEqual(check.probe(None, SHA, object()), (65, "owner_session_contract_missing"))

    def test_expected_denial_is_not_pass(self):
        for status in (401, 403):
            self.assertEqual(check.probe(URL, SHA, FakeOpener(status, [SHA])),
                             (65, "anonymous_denied_owner_browser_not_run"))

    def test_redirect_and_anonymous_success_do_not_pass(self):
        for status in (200, 302):
            self.assertEqual(check.probe(URL, SHA, FakeOpener(status, [SHA])),
                             (1, "anonymous_denial_not_proven"))

    def test_release_missing_invalid_or_duplicate(self):
        for markers in ([], ["b" * 40], [SHA, SHA]):
            self.assertEqual(check.probe(URL, SHA, FakeOpener(401, markers)),
                             (1, "session_endpoint_release_not_proven"))

    def test_bad_endpoints_never_sent(self):
        for url in ("http://nox.example/owner", "https://owner@nox.example/session",
                    URL + "?secret=1", URL + "#secret", "https://nox.example/../session",
                    "https://nox.example:8080/session", "https://nox.example/", URL + "\n"):
            self.assertEqual(check.probe(url, SHA, object()), (2, "invalid_owner_session_contract"))

    def test_redirect_handler_returns_none(self):
        self.assertIsNone(check.NoRedirect().redirect_request(None, None, 302, "", {}, URL))


if __name__ == "__main__":
    unittest.main()
