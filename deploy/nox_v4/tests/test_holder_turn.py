import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import holder_turn as H
class T(unittest.TestCase):
    def test_simple_answer_exactly_one_holder_no_auto_stages(self):
        p = H.plan_turn(dict(text="Объясни, что делает функция sort()", type="text")); self.assertEqual((p["path"], p["holder_calls"]), ("single_holder", 1))
        for s in H.AUTOMATIC_STAGES_FORBIDDEN: self.assertNotIn(s, p["stages"])
    def test_tool_turn_needs_integration_not_unverified_draft(self):
        a = H.plan_turn(dict(text="найди баг", type="code", tools=["rg"])); b = H.plan_turn(dict(text="найди баг", type="code", tools=["rg"]), dict(tool_results=True))
        self.assertEqual(a["stages"], ["holder_tool_plan"]); self.assertEqual(b["stages"], ["holder_integrate"])
    def test_critic_only_on_conflict_or_risk(self):
        self.assertFalse(H.plan_turn(dict(text="привет"))["critic"]); self.assertTrue(H.plan_turn(dict(text="привет"), dict(conflict=True))["critic"])
        r = H.plan_turn(dict(text="составь иск и договор")); self.assertTrue(r["critic"]); self.assertEqual(r["stages"], ["holder_answer", "critic"])
        self.assertEqual(H.plan_turn(dict(text="созови совет по теме"))["path"], "council")
    def test_risk_regex_no_false_positive_on_plain_words(self):
        for t in ("Выпиши ключевые пункты из текста", "включи свет на кухне", "выключи звук"): self.assertFalse(H.plan_turn(dict(text=t))["critic"], t)
        for t in ("покажи мой пароль", "сгенерируй api key", "сними приватный ключ"): self.assertTrue(H.plan_turn(dict(text=t))["critic"], t)
    def test_mechanical_no_llm(self):
        for t in ("stop", "deliver_accepted"): self.assertEqual(H.plan_turn(dict(type=t))["holder_calls"], 0)
    def test_ledger_fields_and_depth(self):
        L = H.Ledger("t1"); L.record("holder_answer", "ответ", 900, 250); L.record("events", "cpu", 0, 0, llm=False); s = L.summary()
        self.assertEqual((s["model_calls"], s["sequential_depth"], s["input_tokens"]), (1, 1, 900)); self.assertTrue(s["all_have_purpose_and_receipt"])
        L2 = H.Ledger("t2"); L2.record("a", "x", 1, 1, group=0); L2.record("b", "y", 1, 1, group=0); L2.record("c", "z", 1, 1, group=1); self.assertEqual(L2.summary()["sequential_depth"], 2)
    def test_before_after_saves_calls(self):
        c = H.compare(H.LEGACY[2], H.plan_turn(dict(text="проще вопрос"))); self.assertGreater(c["saved_calls"], 0); self.assertGreater(c["saved_depth"], 0)
    def test_flag_gate_and_depth_mapping(self):
        os.environ.pop("NOX_V4_HOLDER_TURN", None); self.assertEqual(H.effective_depth(2, "вопрос"), (2, None))
        os.environ["NOX_V4_HOLDER_TURN"] = "1"
        try:
            self.assertEqual(H.effective_depth(2, "вопрос")[0], 0); self.assertEqual(H.effective_depth(3, "созови совет")[0], 3); self.assertEqual(H.effective_depth(3, "проверь договор")[0], 1)
        finally: os.environ.pop("NOX_V4_HOLDER_TURN", None)
    def test_typed_request_and_parallel_cpu(self):
        r = H.typed_request([dict(text="a"), dict(text="b", type="code")]); self.assertTrue(r["one_call"]); self.assertEqual(len(r["items"]), 2)
        self.assertEqual(H.cpu_prepare(dict(x=lambda: 1, y=lambda: 2)), dict(x=1, y=2))
if __name__ == "__main__": unittest.main()
