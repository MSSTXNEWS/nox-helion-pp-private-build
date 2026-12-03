"""Public chat regression for creative decisions, revisable style ratings and acquired checks.

Each owner turn runs in a new interpreter against the same SQLite files.
Only the two model replies are fixtures. The HTTP handler, prompts, check
implementation, body handoff and database transaction are the real code.
"""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
IDEAS = {"explore": "Сделать прогулку героя через три разных двора.",
         "combine": "Рассказать одну сцену через письмо и фотографию.",
         "refine": "Оставить одну вещь, по которой герой узнаёт дом."}


def child():
    state = Path(os.environ["NOX_ROOT"]) / "state"
    request = json.load(sys.stdin)
    opts = request.pop("fixture")
    sys.path.insert(0, str(SOURCE))
    from test_supercontext_chat import post
    import creative_choice
    import razum_service
    from memory import Memory
    if not (state/"razum_memory.db").exists():
        Memory().add(3, "В сюжете место действия — старый дом.", src="owner")
    holder_inputs, body_input = [], []

    def transport(url_request, **kwargs):
        data = json.loads(url_request.data)
        model = data.get("model")
        messages = data["messages"]
        if model == "ctx-14b-1m":
            turn = json.loads(messages[-1]["content"])
            if "check_result" in turn:
                content = {"focus": "Ответить по проверенным числам."}
            else:
                ratings = turn.get("previous_method_ratings", [])
                memory_ids = [row["id"] for row in turn["memory"]["items"]]
                holder_inputs.append({"ratings": ratings, "memory_ids": memory_ids})
                content = {"focus": "Подготовить идею.", "stance": "curious", "route": "body",
                           "refs": ["M3:1"] if "M3:1" in memory_ids else []}
                if opts.get("choice"):
                    count = opts.get("option_count", 3)
                    preferred = next((r["style"] for r in ratings if r["preferred"]), None)
                    selected = opts.get("selected") or preferred or "explore"
                    choices = [{"style": style, "text": idea} for style, idea in IDEAS.items()][:count]
                    if opts.get("duplicate"):
                        choices[1]["text"] = choices[0]["text"]
                    content["choice"] = {"selected": selected, "options": choices,
                                         "criterion": "Сохранить место действия из предыдущего эпизода.",
                                         "tradeoff": "Сократить предысторию, чтобы уделить место герою."}
                if opts.get("rates"):
                    content["check"] = {"kind": "pool_rates"}
            answer = json.dumps(content, ensure_ascii=False)
        else:
            material = {}
            if len(messages) > 2:
                material = json.loads(messages[-2]["content"])
            body_input.append(material)
            answer = material.get("творческий_выбор", {}).get("idea", "Обычный ответ.")
        raw = {"model": model, "choices": [{"message": {"content": answer}}]}
        return io.BytesIO(json.dumps(raw, ensure_ascii=False).encode())

    with patch("urllib.request.urlopen", side_effect=transport):
        response = post(razum_service.H, request)
    print(json.dumps({"response": response, "holder_inputs": holder_inputs, "body_input": body_input,
                      "state": creative_choice.state(state)}, ensure_ascii=False))


class CreativeChoiceChatTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state = self.root / "state"
        self.state.mkdir()
        topology = {"advisors": {"ctx": {"model": "ctx-14b-1m", "via": "swap", "n_ctx": 65536,
                                          "status": "up", "url": "http://127.0.0.1:8200"}},
                    "body": {"status": "up", "url": "http://127.0.0.1:8104"}}
        for name, value in (("nox_topology.json", topology), ("soznanie.json", {"кто_я": "NOX"}),
                            ("nox_work.json", {"open": []})):
            (self.state / name).write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def turn(self, question, *, memory=True, source="owner", **fixture):
        env = {k: v for k, v in os.environ.items() if not k.startswith("NOX_")}
        env.update(NOX_ROOT=str(self.root), NOX_TOPOLOGY=str(self.state/"nox_topology.json"),
                   NOX_WORK_FILE=str(self.state/"nox_work.json"))
        payload = {"q": question, "source": source, "depth": 0, "memory": memory, "fixture": fixture}
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--one-turn"],
                                input=json.dumps(payload), capture_output=True, text=True, timeout=12, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_options_selection_and_memory_reach_the_body(self):
        for count in (2,3):
            row = self.turn("Придумай сцену возвращения домой.", choice=True, option_count=count, selected="combine")
            receipt = row["response"]["holder"]
            choice = receipt["choice"]
            self.assertEqual(len(choice["options"]), count)
            self.assertEqual(choice["selected"], "combine")
            self.assertEqual(choice["idea"], IDEAS["combine"])
            self.assertTrue(choice["criterion"] and choice["tradeoff"])
            self.assertEqual(row["body_input"][0]["творческий_выбор"], choice)
            self.assertIn("M3:1", receipt["refs"])
            self.assertEqual(row["response"]["final"], IDEAS["combine"])
        bad = self.turn("Придумай другую сцену.", choice=True, option_count=2, duplicate=True)
        self.assertIsNone(bad["response"]["holder"]["choice"])
        self.assertNotIn("творческий_выбор", bad["body_input"][0])

    def test_instruction_scope_excludes_negative_and_quoted_requests(self):
        prompts = ("Не придумывай детали. Назови только проверенный факт.",
                   "Автор написал: «Придумай сцену». Сколько слов в цитате?",
                   "El autor escribió «inventa una historia». Traduce la cita.")
        for prompt in prompts:
            with self.subTest(prompt=prompt):
                result = self.turn(prompt, choice=True, selected="combine")
                self.assertIsNone(result["response"]["holder"]["choice"])
                self.assertNotIn("творческий_выбор", result["body_input"][0])
        prompt = "Придумай сцену по записке «Дом пуст»."
        self.assertEqual(self.turn(prompt, choice=True, selected="combine")["response"]["holder"]["choice"]["selected"], "combine")

    def test_separate_ratings_survive_restart_and_reversal(self):
        def choose(**options):
            return self.turn("Придумай финал сцены.", choice=True, **options)
        first = choose(selected="refine")["response"]["holder"]["episode"].split(":")[-1]
        second = choose(selected="refine")["response"]["holder"]["episode"].split(":")[-1]
        one = self.turn("Оценка выбора #" + first + ": лучше, яснее финал")["state"]["methods"][0]
        self.assertEqual((one["rated_episodes"], one["net"], one["preferred"]), (1,1,False))
        repeated = self.turn("Оценка выбора #" + first + ": лучше")["state"]["methods"][0]
        self.assertEqual((repeated["rated_episodes"], repeated["net"]), (1,1))
        self.turn("Оценка выбора #" + second + ": лучше")
        preferred = choose()
        self.assertEqual(preferred["holder_inputs"][0]["ratings"][0]["preferred"], True)
        self.assertEqual(preferred["response"]["holder"]["choice"]["selected"], "refine")
        self.assertEqual(choose(selected="combine")["response"]["holder"]["choice"]["selected"], "combine")
        changed = self.turn("Оценка выбора #" + first + ": хуже, слишком коротко")["state"]["methods"][0]
        self.assertEqual((changed["rated_episodes"], changed["net"], changed["preferred"]), (2,0,False))
        self.assertEqual(choose()["response"]["holder"]["choice"]["selected"], "explore")

    def test_two_distinct_reviewed_examples_enable_a_new_question(self):
        a = self.turn("Общая доля: 1 из 2 и 2 из 8.", rates=True)
        self.assertTrue(a["response"]["holder"]["check_reviewed"])
        self.assertEqual((a["state"]["rate_examples"], a["state"]["rate_active"]), (1,False))
        replay = self.turn("Какая общая доля: 2 из 8 и 1 из 2?", rates=True)
        self.assertEqual(replay["state"]["rate_examples"], 1)
        still_off = self.turn("Какова общая доля: 4 из 4 и 1 из 6?")
        self.assertIsNone(still_off["response"]["holder"]["check"])
        b = self.turn("Общая доля: 4 из 4 и 1 из 6.", rates=True)
        self.assertEqual((b["state"]["rate_examples"], b["state"]["rate_active"]), (2,True))
        novel = self.turn("Общая доля: 1 из 5 и 8 из 15.")
        receipt = novel["response"]["holder"]
        self.assertEqual((receipt["check_origin"], receipt["check"]["percent"], receipt["check_reviewed"]),
                         ("learned",45.0,True))

    def test_pause_freezes_acquisition_and_automatic_use_until_resume(self):
        self.turn("Общая доля: 1 из 2 и 3 из 8.", rates=True)
        self.turn("Общая доля: 2 из 2 и 2 из 8.", rates=True)
        self.turn("Приостанови обучение общей доле")
        paused = self.turn("Какая общая доля: 4 из 5 и 2 из 5?")
        self.assertTrue(paused["state"]["paused"])
        self.assertIsNone(paused["response"]["holder"]["check"])
        explicit = self.turn("Общая доля: 4 из 5 и 2 из 5.", rates=True)
        self.assertEqual(explicit["response"]["holder"]["check"]["percent"], 60.0)
        self.assertEqual(explicit["state"]["rate_examples"], 2)
        self.turn("Возобнови обучение общей доле")
        again = self.turn("Общая доля: 3 из 4 и 1 из 6.")
        self.assertEqual(again["response"]["holder"]["check_origin"], "learned")
        self.assertFalse(again["state"]["paused"])

    def test_disabled_memory_and_external_turn_do_not_teach(self):
        owner_choice = self.turn("Придумай форму истории.", choice=True)
        key = owner_choice["response"]["holder"]["episode"].split(":")[-1]
        for kw in ({"memory":False}, {"source":"external"}):
            creative = self.turn("Придумай ещё одну сцену.",choice=True, **kw)
            self.assertNotIn("holder", creative["response"])
            self.assertEqual(creative["holder_inputs"], [])
            rating = self.turn("Оценка выбора #" + key + ": лучше", **kw)
            self.assertEqual(rating["state"]["methods"], [])
            rate = self.turn("Общая доля: 1 из 2 и 3 из 8.", rates=True, **kw)
            self.assertEqual(rate["state"]["rate_examples"], 0)


if __name__ == "__main__":
    if sys.argv[1:] == ["--one-turn"]:
        child()
    else:
        unittest.main()
