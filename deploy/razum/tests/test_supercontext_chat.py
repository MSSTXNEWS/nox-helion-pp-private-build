"""End-to-end tests of POST /chat with a real temporary SQLite store.

The owner endpoint listens on loopback. Only the external model transport is
replaced. Each assertion runs with a fresh process so module globals never
modify other tests in the same test-discovery run.
"""
import http.client
from http.server import HTTPServer
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.error import URLError


SOURCE = Path(__file__).resolve().parents[1]


def post(handler, payload):
    with HTTPServer(("127.0.0.1", 0), handler) as server:
        worker = Thread(target=server.handle_request, daemon=True)
        worker.start()
        conn = http.client.HTTPConnection(*server.server_address, timeout=8)
        try:
            conn.request("POST", "/chat", body=json.dumps(payload).encode(),
                         headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            assert response.status == 200, response.status
            return json.load(response)
        finally:
            conn.close()
            worker.join(timeout=2)


def child(case):
    sys.path.insert(0, str(SOURCE))
    with TemporaryDirectory() as home:
        state = Path(home, "state")
        state.mkdir()
        os.environ.update(NOX_ROOT=home, NOX_TOPOLOGY=str(state/"nox_topology.json"),
                          NOX_HOLDER_WINDOW_TOKENS="32768", NOX_WORK_FILE=str(state/"nox_work.json"))
        for var in ("NOX_BODY_URL", "NOX_MICRO_RU_DIR", "NOX_MICRO_DIR"):
            os.environ.pop(var, None)
        topology = {"advisors": {"ctx": {"model": "ctx-14b-1m", "status": "up",
                                          "url": "http://127.0.0.1:8200", "via": "swap", "n_ctx": 32768}},
                    "body": {"url": "http://127.0.0.1:8104", "status": "up"}}
        (state/"nox_topology.json").write_text(json.dumps(topology))
        (state/"soznanie.json").write_text(json.dumps({"кто_я": "контрольное ядро"}))
        (state/"nox_work.json").write_text(json.dumps({"open": [{"id": "test-1"}]}))
        import razum_service
        import smart_chat
        from memory import Memory
        memory = Memory()
        for level in range(8):
            memory.add(level, "unique-level-" + str(level), src="owner")
        if case == "overflow":
            memory.add(2, "long memory "*12000, src="owner")

        holder_requests = []
        result_word = "повторить контрольное наблюдение"
        def transport(request, **kwargs):
            payload = json.loads(request.data)
            actual = payload.get("model")
            if actual == "ctx-14b-1m":
                if case == "unavailable":
                    raise URLError("captured local model did not respond")
                data = json.loads(payload["messages"][-1]["content"])
                holder_requests.append(data)
                if "check_result" in data:
                    answer = {"focus": "Показать результат измерения."}
                else:
                    answer = {"route": "body", "stance": "attentive", "focus": "Сверить с репликой владельца.",
                              "refs": ["M1:999999"] if case == "bad_ref" else [], "commitment": result_word}
                    if case in {"rates", "incomplete", "partial_input"}:
                        answer["check"] = {"kind": "pool_rates"}
                    if case == "unknown_nli_source":
                        answer["check"] = {"kind": "nli", "ref": "M7:999999", "hypothesis": "Свет включён"}
                content = json.dumps(answer, ensure_ascii=False)
            else:
                content = "Ответ локального тела."
            return io.BytesIO(json.dumps({"model": actual, "choices": [{"message": {"content": content}}]}).encode())

        questions = {"rates": "В A 1 из 2, в B 9 из 10. Какая общая доля?",
                     "incomplete": "В A 1 из 2. В B 90% без знаменателя. Какова общая доля?",
                     "partial_input": "В A 1 из 2, в B 9 из 10 и в C 20% без знаменателя. Какова общая доля всех трёх?",
                     "unknown_nli_source": "Проверь: Свет включён"}
        payload = {"q": questions.get(case, "Поручение: " + result_word), "depth": 0}
        if case == "external":
            payload["source"] = "external"
        if case == "no_memory":
            payload["memory"] = False
        with patch("urllib.request.urlopen", side_effect=transport):
            reply = post(razum_service.H, payload)
            receipt = reply.get("holder", {})
            if case in ("external", "no_memory"):
                assert not holder_requests and not receipt and not (state/"holder_episodes.db").exists()
            elif case == "unavailable":
                assert receipt["status"] == "unavailable" and receipt["episode"] == "episode:1"
            elif case == "bad_ref":
                assert receipt["status"] == "invalid_response" and not receipt["refs"]
            elif case in ("rates", "incomplete", "partial_input","unknown_nli_source"):
                check = receipt["check"]
                if case == "rates":
                    assert check["percent"] == 83.33 and check["formula"] == "10/12 = 5/6"
                    assert receipt["check_reviewed"] and holder_requests[1]["check_result"] == check
                elif case=="unknown_nli_source":
                    assert check["status"] == "unavailable_source" and "signal" not in check
                else:
                    assert check["status"] != "computed" and "percent" not in check, check
            elif case == "overflow":
                seen = receipt["coverage"]["memory"]
                assert receipt["complete"] is False and seen["included"] < seen["total"] == 9
            elif case == "continuity":
                first = holder_requests[0]["memory"]
                levels = {item["level"] for item in first["items"] if "level" in item}
                assert first["complete"] and levels == set(range(8)) and receipt["episode"] == "episode:1"
                smart_chat._connections = __import__("threading").local()  # reopen from disk
                post(razum_service.H, {"q": "Отмени обещание: " + result_word, "depth": 0})
                rows = holder_requests[-1]["memory"]["items"]
                assert any(r["id"] == "episode:1" and r["owner"] == payload["q"] for r in rows)
                assert any(r["id"] == "promise:1" and r["commitment"] == result_word for r in rows)
                smart_chat._connections = __import__("threading").local()
                post(razum_service.H, {"q": "Что осталось?", "depth": 0})
                assert not any(i["id"].startswith("promise:") for i in holder_requests[-1]["memory"]["items"])


class SupercontextChatTest(unittest.TestCase):
    def run_case(self, case):
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--case", case],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_external_and_memory_disabled(self):
        for name in ("external", "no_memory"):
            with self.subTest(name=name): self.run_case(name)

    def test_missing_holder_and_invalid_reference(self):
        for name in ("unavailable", "bad_ref", "unknown_nli_source"):
            with self.subTest(name=name): self.run_case(name)

    def test_pooled_rate_and_missing_denominator(self):
        for name in ("rates", "incomplete", "partial_input"):
            with self.subTest(name=name): self.run_case(name)

    def test_retained_levels_commitment_and_release(self):
        self.run_case("continuity")

    def test_overflow_is_reported(self):
        self.run_case("overflow")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--case":
        child(sys.argv[2])
    else:
        unittest.main()
