#!/usr/bin/env python3
"""Protocol and fail-closed tests; these do not claim a live browser pass."""
import argparse
import contextlib
import io
import json
import unittest
from unittest import mock

import browser_accept as gate

GOOD = "NOX-" + "0123456789ab" * 2


class BrowserGateTests(unittest.TestCase):
    def test_owner_production_origin(self):
        self.assertEqual(gate.origin("https://A.example/#/chat"), ("https", "a.example", 443))
        for url in ("http://example.test", "https://u:p@example.test", "file:///index"):
            with self.assertRaises(ValueError):
                gate.origin(url)

    def test_two_turns_have_distinct_correlated_expected_answers(self):
        with mock.patch.object(gate.secrets, "token_hex", return_value=GOOD[4:]):
            (first, expected), (second, changed) = gate.challenge()
        self.assertIn(GOOD, first)
        self.assertNotIn(GOOD, second)
        self.assertEqual(expected, GOOD)
        self.assertEqual(changed, "NOX-" + GOOD[4:][::-1])
        self.assertNotEqual(expected, changed)

    def test_supported_turn_formats(self):
        self.assertEqual(gate.parse_reply(json.dumps({"final": GOOD}).encode(),
                                         "application/json; charset=utf-8"), GOOD)
        stream = ({"t": "delta", "text": GOOD[:12]}, {"t": "delta", "text": GOOD[12:]},
                  {"t": "done", "status": "ok"})
        self.assertEqual(gate.parse_reply(b"\n".join(json.dumps(x).encode() for x in stream),
                                         "application/x-ndjson"), GOOD)

    def test_incomplete_or_fake_like_replies_cannot_pass_parser(self):
        for body, typ in (
            (b"<html>not an answer</html>", "text/html"),
            (b'{"ok":true}', "application/json"),
            (b'{"final":""}', "application/json"),
            (json.dumps({"final": GOOD, "path": "HOLD_UNAVAILABLE"}).encode(),
             "application/json"),
            (json.dumps({"t": "delta", "text": GOOD}).encode(), "application/x-ndjson"),
            (b'{"t":"error"}\n{"t":"done","status":"ok"}', "application/ndjson"),
            (b"x" * (gate.BODY_LIMIT + 1), "application/json"),
        ):
            with self.subTest(typ=typ, sample=body[:40]), self.assertRaises(ValueError):
                gate.parse_reply(body, typ)

    def test_missing_storage_state_is_not_run(self):
        args = ["--url", "https://canary.example/#/chat", "--release", "immutable000",
                "--state", "/no-such-state-for-browser-test.json", "--assistant", ".assistant"]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(gate.main(args), 2)
        report = json.loads(output.getvalue())
        self.assertEqual(report["verdict"], "NOT_RUN")
        self.assertEqual(report["turns_verified"], 0)
        self.assertNotIn("canary.example", output.getvalue())


if __name__ == "__main__":
    unittest.main()
