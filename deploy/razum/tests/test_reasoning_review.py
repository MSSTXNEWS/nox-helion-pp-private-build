import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reasoning_review as rr

class ReviewTest(unittest.TestCase):
    def test_exact_final_source_links_and_thinking_request(self):
        for tag,alias,finish,ref,expect in [
            ("ok",rr.ALIAS,"stop","m1","advisory"),("wrong","wrong","stop","m1","unavailable"),
            ("short",rr.ALIAS,"length","m1","unavailable"),("wrong source",rr.ALIAS,"stop","m2","unavailable")]:
            def transport(req,timeout):
                self.assertIs(json.loads(req.data)["chat_template_kwargs"]["enable_thinking"],True)
                final = json.dumps({"verdict":"revise","note":"Проверить время","refs":[ref]})
                return io.BytesIO(json.dumps({"model":alias,"choices":[{"finish_reason":finish,
                    "message":{"content":final,"reasoning_content":"ignored"}}]}).encode())
            with self.subTest(tag=tag), patch.dict(os.environ,NOX_REASONING_REVIEW_URL="http://127.0.0.1:8139"), patch("urllib.request.urlopen",side_effect=transport):
                self.assertEqual(rr.review("Когда?", "Вчера", [{"id":"m1","text":"Сегодня"}])["status"],expect)

    def test_draft_accepts_only_two_distinct_final_ideas(self):
        import cpu_ideas
        for ideas, expected in [(["Тихая студия","Карта задач"],True),(["Повтор","Повтор"],False),(["Одна идея"],False)]:
            result={"model":cpu_ideas.ALIAS,"choices":[{"finish_reason":"stop","message":{"content":json.dumps(ideas)}}]}
            with patch.dict(os.environ,NOX_CPU_IDEAS_URL="http://localhost:8140"),patch("urllib.request.urlopen",return_value=io.BytesIO(json.dumps(result).encode())):
                self.assertEqual(bool(cpu_ideas.propose("Придумай интерфейс")),expected)

    def test_no_route_or_evidence(self):
        with patch.dict(os.environ,NOX_REASONING_REVIEW_URL="http://127.0.0.1:8139"):
            self.assertEqual(rr.review("Когда?", "Вчера", [])["status"],"insufficient_sources")
        with patch.dict(os.environ,NOX_REASONING_REVIEW_URL=""):
            self.assertEqual(rr.review("Когда?", "Вчера", [])["status"],"unavailable")

if __name__=="__main__":
    unittest.main()
