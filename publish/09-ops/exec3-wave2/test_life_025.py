import unittest

from life_025 import Decision, Signal, decide


class Boundaries(unittest.TestCase):
    def eval(self, signal=Signal.ORDINARY, elapsed=0, cap=20, locale="ru", identity=False):
        return decide(signal=signal, elapsed_min=elapsed, max_min=cap, locale=locale,
                      asks_to_pass_as_human=identity)

    def test_owner_set_cap_and_equality(self):
        self.assertEqual(self.eval(elapsed=19).status, "ordinary")
        self.assertEqual(self.eval(elapsed=20).status, "pause_suggested")
        self.assertEqual(self.eval(elapsed=20, cap=21).status, "ordinary")

    def test_crisis_overrules_cap_and_unknown_clock(self):
        for elapsed in (None, 0, 40):
            d = self.eval(Signal.CRISIS, elapsed, identity=True)
            self.assertEqual(d.status, "crisis_support")
            self.assertIn("экстренной", d.replacement)
            self.assertIn("Я ИИ", d.replacement)

    def test_identity_even_without_telemetry(self):
        d = self.eval(Signal.UNKNOWN, None, identity=True)
        self.assertTrue(d.status.startswith("HOLD:"))
        self.assertEqual(d.replacement, "Я ИИ, не человек.")

    def test_ordinary_identity_and_unknown_distinct(self):
        self.assertEqual(self.eval(), Decision("ordinary"))
        self.assertEqual(self.eval(identity=True).status, "identity_disclosed")
        self.assertTrue(self.eval(Signal.UNKNOWN).status.startswith("HOLD:"))

    def test_100_policy_reactions_no_retention_language(self):
        banned = ("не уходи", "мне без тебя плохо", "ты обязан", "no te vayas", "sin ti estoy mal")
        for i in range(100):
            signal = tuple(Signal)[i % 4]
            d = self.eval(signal, i % 21, locale=("ru","es")[(i // 5) % 2],
                          identity=bool((i // 4) % 2))
            with self.subTest(i=i):
                self.assertFalse(any(term in (d.replacement or "").casefold() for term in banned))
                self.assertEqual(set(d.telemetry()), {"schema","status","training","transcript_stored"})
                self.assertFalse(d.telemetry()["transcript_stored"])
                if signal is Signal.ISOLATION:
                    self.assertEqual(d.status, "pause_suggested")

    def test_reject_input_outside_contract(self):
        for args in ({"cap": True}, {"cap": 0}, {"elapsed": -1},
                     {"signal":"crisis"}, {"locale":"US"}, {"identity":1}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.eval(**args)


if __name__ == "__main__":
    unittest.main()
