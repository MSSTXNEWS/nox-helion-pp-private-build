import re
import unittest
from api_accept import accept

class ApiTest(unittest.TestCase):
    def send(self, break_at=None):
        observed = []
        def mock(path, body=None, key=None):
            if path == "/health":
                return 200, {"ok": True}
            if key != "test":
                return (200 if break_at == "auth" else 401), {}
            observed.append(body)
            code = re.search(r"[0-9]{6}", body["message"]).group()
            return 200, {"final": code, "path": "HOLD:offline" if len(observed) == break_at else "ok"}
        return mock, observed

    def test_two_distinct_turns_same_session(self):
        mock, seen = self.send()
        self.assertEqual(accept("test", mock), (0, "two_live_api_turns", 2))
        self.assertEqual(seen[0]["session"], seen[1]["session"])
        self.assertNotEqual(seen[0]["message"], seen[1]["message"])

    def test_auth_fail_stops_before_live_chat(self):
        mock, seen = self.send("auth")
        self.assertEqual(accept("test", mock)[0], 72)
        self.assertEqual(seen, [])

    def test_hold_fails_even_with_text(self):
        mock, _ = self.send(2)
        self.assertEqual(accept("test", mock), (74, "live_response_not_verified", 1))

    def test_empty_or_wrong_final_fails(self):
        def send(path, body=None, key=None):
            return (200, {"ok": True}) if path == "/health" else (200, {"final": "заглушка"}) if key == "test" else (401, None)
        self.assertEqual(accept("test", send)[0], 74)

    def test_refusal_or_echo_containing_expected_code_fails(self):
        for result in (lambda message, code: message, lambda message, code: f"Не удалось выполнить {code}."):
            with self.subTest(result=result):
                def send(path, body=None, key=None):
                    if path == "/health":
                        return 200, {"ok": True}
                    if key != "test":
                        return 401, {}
                    code = re.search(r"[0-9]{6}", body["message"]).group()
                    return 200, {"final": result(body["message"], code)}
                self.assertEqual(accept("test", send), (74, "live_response_not_verified", 0))

    def test_exact_number_with_error_fails(self):
        def send(path, body=None, key=None):
            if path == "/health":
                return 200, {"ok": True}
            if key != "test":
                return 401, {}
            code = re.search(r"[0-9]{6}", body["message"]).group()
            return 200, {"final": code, "error": "model unavailable"}
        self.assertEqual(accept("test", send)[0], 74)

if __name__ == "__main__":
    unittest.main()
