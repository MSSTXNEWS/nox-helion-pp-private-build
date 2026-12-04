from contextlib import contextmanager
import http.server
import json
import threading
import time
import unittest

from nox_ndjson_acceptance import probe


@contextmanager
def server(action, content_type="application/x-ndjson; charset=utf-8"):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            assert self.path == "/chat"
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert payload["stream"] is True
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.end_headers()

            def write(value):
                frame = value if isinstance(value, bytes) else json.dumps(value).encode() + b"\n"
                self.wfile.write(frame)
                self.wfile.flush()

            try:
                action(write)
            except (BrokenPipeError, ConnectionResetError):
                pass

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as service:
        thread = threading.Thread(target=lambda: service.serve_forever(poll_interval=0.01), daemon=True)
        thread.start()
        try:
            yield service.server_port
        finally:
            service.shutdown()
            thread.join(timeout=1)


D = {"t": "delta", "text": "Ответ готов"}
DONE = {"t": "done", "status": "ok", "final": "Ответ готов"}


class StreamTest(unittest.TestCase):
    def events(self, events, **kwargs):
        def send(write):
            for event in events:
                write(event)
        with server(send) as port:
            return probe(port, "Синтетическая проверка", **kwargs)

    def test_consumes_first_substantive_delta_before_server_finishes(self):
        consumed = threading.Event()
        allowed_finish = []
        def send(write):
            write({"t": "progress", "text": "это не токен"})
            write({"t": "delta", "text": " ... \n"})
            data = json.dumps(D, ensure_ascii=False).encode()
            split = data.index("О".encode()) + 1
            write(data[:split])
            write(data[split:] + b"\n")
            allowed_finish.append(consumed.wait(1))
            if allowed_finish[-1]:
                write(DONE)
        with server(send) as port:
            result = probe(port, "probe", on_first=consumed.set, first_timeout=1, total_timeout=2)
        self.assertTrue(result.ok, result)
        self.assertEqual(allowed_finish, [True])
        self.assertEqual(result.frames, 4)
        self.assertLessEqual(result.first_ms, result.done_ms)

    def test_progress_whitespace_and_final_without_substantive_delta_fail(self):
        result = self.events([{"t": "progress", "text": "готовый ответ"},
                              {"t": "delta", "text": "…\t"}, DONE])
        self.assertEqual(result.code, "no_substantive_delta")
        self.assertIsNone(result.first_ms)

    def test_error_hold_cancel_and_invalid_done_never_pass(self):
        for terminal in ({"t": "error", "error": "HOLD:body-down"},
                         dict(DONE, path="HOLD:body-down"), dict(DONE, status="cancelled"),
                         dict(DONE, final="HOLD:body-down"), dict(DONE, status=""),
                         {"t": "done", "status": "ok"}):
            with self.subTest(terminal=terminal):
                self.assertFalse(self.events([D, terminal]).ok)

    def test_eof_without_done_and_truncated_terminal_fail(self):
        self.assertEqual(self.events([D]).code, "missing_done")
        self.assertEqual(self.events([D, json.dumps(DONE).encode()]).code, "truncated_frame")
        self.assertEqual(self.events([D, DONE, D]).code, "event_after_done")

    def test_limits_and_invalid_framing(self):
        self.assertEqual(self.events([b"x" * 70], max_frame=64).code, "frame_limit")
        self.assertEqual(self.events([b"\n" * 120], max_total=100, max_frame=64).code, "total_limit")
        self.assertEqual(self.events([D, DONE], max_frames=1).code, "event_limit")
        self.assertEqual(self.events([b'{"t":"delta","t":"done"}\n']).code, "invalid_json")

    def test_first_deadline_even_with_progress_and_total_deadline_after_delta(self):
        def progress(write):
            for _ in range(20):
                write({"t": "progress", "text": "continues"})
                time.sleep(0.02)
        with server(progress) as port:
            r = probe(port, "probe", first_timeout=0.12, total_timeout=1)
        self.assertEqual(r.code, "first_token_timeout")
        def never_finishes(write):
            write(D)
            time.sleep(0.5)
            write(DONE)
        with server(never_finishes) as port:
            r = probe(port, "probe", first_timeout=0.15, total_timeout=0.22)
        self.assertEqual(r.code, "total_timeout")
        self.assertIsNotNone(r.first_ms)

    def test_json_response_is_not_a_stream(self):
        with server(lambda write: write(DONE), "application/json") as port:
            self.assertEqual(probe(port, "probe").code, "not_ndjson")


if __name__ == "__main__":
    unittest.main()
