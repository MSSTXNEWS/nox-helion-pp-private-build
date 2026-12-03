# -*- coding: utf-8 -*-
"""Канон v10: NX10-B12-01/02/03 — отмена до всех исполнителей, два независимых диалога A/B с общим кэшем, опоздавший токен."""
import os, sys, tempfile, unittest, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import cancel as C

def setup():
    c = C.Coordinator(budget_s=0.5)
    for rid in ("A", "B"):
        c.submit(rid); c.lease(rid, "kv-cache", shared=True); c.lease(rid, f"slot-{rid}"); c.child(rid, "advisor-opus"); c.child(rid, "advisor-glm")
    return c

class T(unittest.TestCase):
    def test_01_leases_have_consumers_children_have_request(self):
        c = setup()
        self.assertEqual(c.leases["kv-cache"]["consumers"], {"A", "B"}); self.assertEqual(c.leases["slot-A"]["consumers"], {"A"})
        self.assertTrue(all(c.req[r]["children"] for r in "AB"))

    def test_02_cancel_in_each_phase(self):
        for ph in C.PHASES:
            c = setup(); c.set_phase("A", ph); killed = []
            c.req["A"]["children"]["advisor-opus"]["on_cancel"] = lambda: killed.append("opus")
            rc = c.cancel("A")
            self.assertEqual(rc["phase"], ph); self.assertTrue(rc["within_budget"]); self.assertIn("slot-A", rc["leases_released"])
            self.assertEqual(rc["leases_shared_kept"], {"kv-cache": ["B"]}); self.assertNotIn("kv-cache", rc["leases_released"])   # общий вес не освобождён у соседа
            self.assertEqual(c.audit("A"), {"running": [], "still_consumer_of": []}); self.assertEqual(killed, ["opus"])
            self.assertFalse(c.leases["kv-cache"]["released"]); self.assertEqual(c.audit("B")["running"], ["advisor-opus", "advisor-glm"])   # B продолжает
            c.deliver_token("B", "advisor-opus", "b1"); c.finish_child("B", "advisor-opus"); c.finish_child("B", "advisor-glm")
            self.assertEqual(c.complete("B"), "b1"); self.assertTrue(c.leases["kv-cache"]["released"])                 # последний потребитель освобождает

    def test_03_late_token_after_receipt(self):
        c = setup(); c.deliver_token("A", "advisor-opus", "до")
        rc = c.cancel("A"); n_children = len(c.req["A"]["children"])
        self.assertFalse(c.deliver_token("A", "advisor-opus", "ПОЗДНО"))                 # задержанная выдача токена
        self.assertFalse(c.child("A", "new-child-from-late-advisor")); self.assertEqual(len(c.req["A"]["children"]), n_children)   # ноль новых дочерних
        self.assertEqual("".join(c.req["A"]["text"]), "до"); self.assertIsNone(c.req["A"]["final"])                              # текст/финал не менялись
        self.assertEqual([e["event"] for e in c.late_log], ["late_token_dropped", "child_refused"])
        self.assertIsNone(c.complete("A"))                                                # второго финала нет
        self.assertIs(c.reattach("A")["receipt"], rc); self.assertIs(c.cancel("A"), rc)    # реконнект/повтор: та же квитанция
        self.assertFalse(c.lease("A", "kv-cache")); self.assertEqual(c.leases["kv-cache"]["consumers"], {"B"})                    # опоздавшая аренда не прилипает
        self.assertEqual(c.audit("B")["running"], ["advisor-opus", "advisor-glm"])        # B не затронут

    def test_slow_cancel_flagged_not_hidden(self):                                      # бюджет фиксируется до прогона, нарушение видно
        t = iter([0.0, 2.0]); c = C.Coordinator(budget_s=0.5, clock=lambda: next(t)); c.submit("A")
        self.assertFalse(c.cancel("A")["within_budget"])

    def test_council_stops_on_cancel(self):
        import council_bridge as cb
        c = C.Coordinator(); c.submit("Q"); calls = []
        def ask(who, msgs, mt=512, *a, **k):
            calls.append(who); c.cancel("Q"); return "ответ " + who      # отмена пришла во время этапа
        old = cb.ask; cb.ask = ask
        try:
            ev = [json.loads(l[6:]) for l in "".join(cb.run("q", "deep", scope=(c, "Q"))).split("\n\n") if l.startswith("data: ")]
        finally: cb.ask = old
        kinds = [e["event"] for e in ev]
        self.assertIn("cancelled", kinds); self.assertNotIn("final", kinds); self.assertNotIn("stage", kinds)   # свод/следующие этапы не запускались
        n = len(calls); self.assertEqual(c.audit("Q")["running"], []); self.assertGreaterEqual(n, 1)

if __name__ == "__main__": unittest.main()
