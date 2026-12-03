"""Exercise the two command-line entry points against scripted CPU-only HTTP peers."""
import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import unittest


SOURCE = Path(__file__).resolve().parents[1]
HOLDER = "ctx-14b-1m"
ADVISOR = "adv-fixture"


@contextlib.contextmanager
def model_server(models, responses=None, props=None):
    """Model discovery and completion are deliberately independent."""
    requests = []

    class Routes(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/v1/models":
                self.reply(200, {"data": [{"id": model} for model in models]})
            elif self.path == "/props" and props is not None:
                self.reply(200, props)
            elif self.path == "/health":
                self.reply(200, {"status": "ok"})
            else:
                self.reply(404, {})

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                self.reply(404, {})
                return
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append(payload)
            model = payload.get("model")
            match = re.search(r"(\d+)\s*\+\s*(\d+)", payload["messages"][-1]["content"])
            answer = str(sum(map(int, match.groups()))) if match else ""
            message = {"model": model, "choices": [{"message": {"content": answer}, "finish_reason": "stop"}]}
            if responses and model in responses:
                message = responses[model](message)
            self.reply(200, message)

        def reply(self, status, item):
            body = json.dumps(item).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *unused):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Routes) as server:
        thread = threading.Thread(target=lambda: server.serve_forever(poll_interval=.02), daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", server.server_port, requests
        finally:
            server.shutdown()
            thread.join(timeout=2)


def command(script, **settings):
    env = {key: value for key, value in os.environ.items() if not key.startswith("NOX_")}
    env.update(settings)
    # The rig is local even on build machines with a global HTTP proxy.
    env.update(NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
    return subprocess.run([sys.executable, str(SOURCE / script)], env=env,
                          capture_output=True, text=True, timeout=12, check=False)


class HolderReadiness(unittest.TestCase):
    def probe(self, models, responses=None, advisor=ADVISOR):
        with model_server(models, responses) as (url, _, sent):
            proc = command("holder_probe.py", NOX_SWAP_URL=url, NOX_WARM_ADVISOR=advisor)
        return proc, [request["model"] for request in sent]

    def test_readiness_needs_two_distinct_correct_completions(self):
        proc, calls = self.probe([ADVISOR, HOLDER])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(calls, [HOLDER, ADVISOR])
        proc, calls = self.probe([HOLDER], advisor=HOLDER)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(calls, [])

    def test_discovery_or_http_success_alone_is_insufficient(self):
        scenarios = [
            ("holder_missing", ["ctx-7b-1m", ADVISOR], None, []),
            ("advisor_missing", [HOLDER], None, [HOLDER]),
            ("wrong_identity", [HOLDER, ADVISOR], {HOLDER: lambda r: dict(r, model="ctx-7b-1m")}, [HOLDER]),
            ("no_identity", [HOLDER, ADVISOR], {HOLDER: lambda r: {"choices": r["choices"]}}, [HOLDER]),
            ("wrong_answer", [HOLDER, ADVISOR],
             {ADVISOR: lambda r: dict(r, choices=[{"message": {"content": "99"}}])}, [HOLDER, ADVISOR]),
            ("explanatory_error", [HOLDER, ADVISOR],
             {HOLDER: lambda r: dict(r, choices=[{"message": {"content": "Ошибка 13"}}])}, [HOLDER]),
        ]
        for name, models, replies, calls_expected in scenarios:
            with self.subTest(case=name):
                proc, calls = self.probe(models, replies)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("HOLD", proc.stdout)
                self.assertEqual(calls, calls_expected)

    def test_explicitly_incomplete_completion_is_not_ready(self):
        def stopped_for_length(reply):
            reply["choices"][0]["finish_reason"] = "length"
            return reply

        for label, change in (("truncated", lambda r: dict(r, truncated=True)),
                              ("token_limit", stopped_for_length)):
            with self.subTest(case=label):
                proc, calls = self.probe([HOLDER, ADVISOR], {HOLDER: change})
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("HOLD", proc.stdout)
                self.assertEqual(calls, [HOLDER])


class HolderDiscovery(unittest.TestCase):
    def topology(self, direct, swap, props=None):
        with tempfile.TemporaryDirectory() as tmp, model_server(direct, props=props) as a, model_server(swap) as b:
            model_map = Path(tmp, "model_map.json")
            model_map.write_text("[]", encoding="utf-8")
            topology_file = Path(tmp, "state", "nox_topology.json")
            proc = command("brain_boot.py", NOX_ROOT=tmp, NOX_MODEL_MAP=str(model_map),
                           NOX_TOPOLOGY=str(topology_file), NOX_HOST="127.0.0.1",
                           NOX_SCAN_FROM=str(a[1]), NOX_SCAN_TO=str(a[1]), NOX_SWAP_URL=b[0])
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            topology = json.loads(topology_file.read_text(encoding="utf-8"))
            self.assertEqual(a[2] + b[2], [], "discovery should only read the serving routes")
            return topology, a[0], b[0]

    def test_exact_direct_wins_over_generic_and_swap(self):
        topology, direct, _ = self.topology([HOLDER], ["ctx-7b-1m", HOLDER],
                                             {"default_generation_settings": {"n_ctx": 8192}})
        chosen = topology["context_holder"]
        self.assertEqual((chosen["model"], chosen["via"], chosen["url"]), (HOLDER, "direct", direct))
        self.assertEqual(chosen["n_ctx"], 8192)
        self.assertEqual(chosen["evidence"], "listed_in_route")

    def test_exact_swap_does_not_claim_context_from_another_server(self):
        topology, _, swap = self.topology(["ctx-7b-1m"], ["ctx-7b-1m", HOLDER],
                                          {"default_generation_settings": {"n_ctx": 8192}})
        self.assertEqual(topology["advisors"]["ctx"]["model"], "ctx-7b-1m")
        chosen = topology["context_holder"]
        self.assertEqual((chosen["model"], chosen["via"], chosen["url"]), (HOLDER, "swap", swap))
        self.assertNotIn("n_ctx", chosen)

    def test_near_match_and_health_alone_cannot_create_holder(self):
        topology, _, _ = self.topology([], ["ctx-14b-1m-backup", "ctx-7b-1m"])
        self.assertNotIn("context_holder", topology)

    def test_shared_endpoint_cannot_attribute_unlabelled_window(self):
        topology, direct, _ = self.topology(["ctx-7b-1m", HOLDER], [],
                                           {"default_generation_settings": {"n_ctx": 131072}})
        self.assertEqual(topology["context_holder"]["url"], direct)
        self.assertNotIn("n_ctx", topology["context_holder"])

    def test_explicit_props_identity_overrides_ambiguity_but_never_contradiction(self):
        same = {"model": HOLDER, "default_generation_settings": {"n_ctx": 65536}}
        topology, _, _ = self.topology(["ctx-7b-1m", HOLDER], [], same)
        self.assertEqual(topology["context_holder"]["n_ctx"], 65536)
        other = {"model": "ctx-7b-1m", "default_generation_settings": {"n_ctx": 131072}}
        topology, _, _ = self.topology([HOLDER], [], other)
        self.assertNotIn("n_ctx", topology["context_holder"])

    def test_missing_or_invalid_numeric_window_stays_unknown(self):
        for value in (None, False, 0, -1, "8192"):
            with self.subTest(n_ctx=value):
                topology, _, _ = self.topology([HOLDER], [], {"default_generation_settings": {"n_ctx": value}})
                self.assertNotIn("n_ctx", topology["context_holder"])


if __name__ == "__main__":
    unittest.main()
