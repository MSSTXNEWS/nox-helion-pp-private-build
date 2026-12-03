# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import abilities_mind4 as M

class T(unittest.TestCase):
    def test_M008(self):
        r = M.analogize({"источник": "БД-1", "потребитель": "API-1"}, {"источник": "CSV", "потребитель": "бот"}, {"данные обновляются реже запроса": True})
        self.assertTrue(r["valid"]); self.assertEqual(r["mapping"], {"БД-1": "CSV", "API-1": "бот"}); self.assertIn("данные обновляются реже запроса", r["breaks_when"])
        self.assertFalse(M.analogize({"источник": "A", "кэш": "B"}, {"источник": "X"})["valid"])                       # роль без пары
        self.assertEqual(M.analogize({"a": 1}, {"a": 2}, {"c": False})["broken_by"], ["c"])                              # условие нарушено
        self.assertFalse(M.analogize({"a": 1}, {"a": 2}, {"c": None})["valid"])                                          # не проверено != подходит
    def test_M030(self):
        o = {"стол": (0, 1), "лампа": (1, 1), "шкаф": (3, 3)}; e, f = (0, 0), (0, 1)
        o2, e2, f2 = M.rotate_plan(o, e, f)
        self.assertEqual(M.adjacency(o), M.adjacency(o2)); self.assertEqual(M.adjacency(o), {("лампа", "стол")})
        for n in o: self.assertEqual(M.relative_to_entrance(o, e, f, n), M.relative_to_entrance(o2, e2, f2, n))
        self.assertEqual(M.relative_to_entrance(o, e, f, "шкаф"), "вперёд и вправо")
        self.assertNotEqual(M.compass(o, e, "стол"), M.compass(o2, e2, "стол"))       # контрпример: сторона света меняется, отношение к входу — нет
    def test_M051(self):
        a = M.AssocIndex(); a.add("e1", "макет сломался: подменился гарнитурой", ["макет", "вёрстка"]); a.add("e2", "бухгалтерия", ["налоги"])
        a.link("шрифты", "вёрстка"); a.link("вёрстка", "макет")
        r = a.query(["шрифты"]); self.assertEqual([x["id"] for x in r], ["e1"]); self.assertEqual(r[0]["via"][0], "шрифты")
        self.assertEqual(a.query(["налоги"])[0]["id"], "e2"); self.assertEqual(a.query(["шрифты"], hops=0), [])         # без ассоциативных шагов — только прямое совпадение понятий
        a.retire("e1"); self.assertEqual(a.query(["шрифты"]), [])                                                          # устаревший не возвращается
    def test_M053(self):
        h = M.Hier({"Сроки": ["Старт 1 марта.", "Срок идёт после приёмки акта."], "Цены": ["Цена 5 руб."]})
        ov = h.overview(); self.assertEqual(ov[0]["caveats"], [1]); self.assertEqual(ov[1]["caveats"], [])
        self.assertEqual(h.expand("Сроки", 1)["caveat"], "после приёмки"); self.assertIn("после приёмки", h.expand("Сроки", 1)["text"])
        self.assertFalse(h.expand("Нет")["found"]); self.assertFalse(h.expand("Цены", 5)["found"])
    def test_M054(self):
        eps = [{"id": "a", "key": "k", "refs": ["r1"]}, {"id": "b", "key": "k", "refs": ["r2"]}, {"id": "c", "key": "z", "refs": []}]
        r = M.consolidate(eps); self.assertEqual((r["merged"], len(r["episodes"])), (1, 2)); self.assertEqual(r["episodes"][0]["refs"], ["r1", "r2"]); self.assertEqual(r["episodes"][0]["merged_ids"], ["a", "b"])
        n = [0]
        def intr(): n[0] += 1; return n[0] > 1                               # реплика пришла после первого шага
        r = M.consolidate(eps, intr); self.assertTrue(r["yielded_to_chat"]); self.assertEqual(len(r["episodes"]), 3); self.assertFalse(r["completed"])   # ничего не потеряно
    def test_M059(self):
        m = M.ProjectMemory(); m.set_goal("P", "запуск", "2026-01-01"); m.set_goal("P", "запуск в ES", "2026-02-01"); m.decide("P", "берём вариант A", "2026-02-03"); m.decide("P", "вариант B", "2026-02-09", accepted=False)
        r = m.session_start("P"); self.assertEqual((r["goal"], r["last_decision"], r["decision_date"]), ("запуск в ES", "берём вариант A", "2026-02-03"))
        self.assertEqual(m.session_start("Q")["gaps"], ["goal", "decision"])        # чужой проект не подмешан
    def test_M060(self):
        p = M.Procedure([("strip",), ("dedupe_lines",), ("sort_lines",)], ["no_dup_lines", "sorted", "no_edge_spaces"], confirmed=True)
        r = p.run("  b\na\nb\n "); self.assertTrue(r["ok"]); self.assertEqual(r["output"], "a\nb")
        r2 = p.run("z\nz\ny"); self.assertEqual(r2["output"], "y\nz"); self.assertFalse(M.Procedure([("strip",)], [], confirmed=False).run("x")["ok"])   # неподтверждённая
        self.assertFalse(p.run("   ")["ok"])                                                                                    # вне области
        self.assertFalse(M.Procedure([("strip",)], ["sorted"], True).run("b\na")["ok"])                                       # свойство выхода нарушено -> не ok
        with self.assertRaises(ValueError): M.Procedure([("rm",)], [])
    def test_M076(self):
        w = M.WorldModel(["gpu0"]); w.enqueue("t1"); w.enqueue("t2"); self.assertTrue(w.start("t1", "gpu0")["ok"]); self.assertTrue(w.consistent()["ok"])
        r = w.start("t2", "gpu0"); self.assertFalse(r["ok"]); self.assertEqual(w.tasks["t2"]["state"], "queued")       # отказ не оставил полусостояния
        w.finish("t1"); self.assertIsNone(w.res["gpu0"]); self.assertTrue(w.start("t2", "gpu0")["ok"])
        w.res["gpu0"] = None; self.assertFalse(w.consistent()["ok"])                                                     # рассинхрон виден
    def test_M095(self):
        s = M.StrategyMemory(); s.record(["pdf", "таблица", "ru"], "извлечь по координатам", "ok", "текстовый слой есть"); s.record(["pdf", "таблица", "ru"], "извлечь по координатам", "fail", "скан")
        r = s.recall(["pdf", "таблица"])[0]; self.assertEqual((r["helped_when"], r["failed_when"]), (["текстовый слой есть"], ["скан"]))
        self.assertIsNone(s.recall(["видео"])[0]["strategy"])
    def test_M096(self):
        a = M.AgentRun("run7"); a.step("план", "p"); a.step("черновик", "d"); a.step("итог", "готово"); self.assertTrue(a.verify()["ok"]); self.assertEqual(a.verify()["final"], "итог")
        self.assertFalse(a.step("лишний", "x", run_id="run8")["ok"]); self.assertEqual(len(a.steps), 3)                  # чужой запуск
        a.steps[1]["sha"] = "подмена"; self.assertEqual(a.verify()["broken_at"], 2); self.assertFalse(M.AgentRun("r").verify()["ok"])
    def test_M104(self):
        rc = {"key": "K", "state": "SENT"}
        r = M.recover_submission(rc, [{"id": "Q1", "key": "K"}, {"id": "Q9", "key": "other"}]); self.assertEqual((r["status"], r["remote_id"], r["resend"]), ("bound", "Q1", False))
        self.assertEqual(M.recover_submission(rc, [])["status"], "unknown"); self.assertFalse(M.recover_submission(rc, [])["resend"])               # без Q задачу не закрываем
        self.assertEqual(M.recover_submission(rc, [{"id": "Q1", "key": "K"}, {"id": "Q2", "key": "K"}])["status"], "conflict")
        self.assertTrue(M.recover_submission({"key": "K", "state": "BEFORE_SEND"}, [])["resend"])
    def test_M106(self):
        r = M.self_describe({"cpu": {"value": 0.4, "ts": 1000}, "gpu": {"value": 0.9, "ts": 400}, "ram": None}, now=1010)
        self.assertEqual(r["current"], {"cpu": 0.4}); g = {x["sensor"]: x for x in r["gaps"]}; self.assertEqual(g["gpu"]["last_seen"], 400); self.assertNotIn("gpu", r["current"]); self.assertEqual(g["ram"]["note"], "нет данных")
    def test_M107(self):
        s = [(0, .1), (1, .95), (2, .1), (3, .9), (4, .9), (5, .9), (6, .9), (7, .1)]
        r = M.classify_load(s, 0.8, 3); self.assertEqual([x["kind"] for x in r], ["spike", "sustained"]); self.assertEqual(r[0]["peak"], .95); self.assertEqual(M.classify_load([(0, .1)], .8, 3), [])
    def test_M108(self):
        c = [{"subject": "срок", "values": ["1 мар", "5 мар"]}, {"subject": "цена", "values": [5, 7]}, {"subject": "срок", "values": ["5 мар", "1 мар"]}]
        a, b = M.cognitive_state(c, 0.1), M.cognitive_state(c, 0.9); self.assertEqual(a["n"], 2); self.assertEqual(a["conflicts"], b["conflicts"]); self.assertNotEqual(a["cpu"], b["cpu"])
    def test_M116(self):
        st = {"ts": 100, "load": 0.62, "name": "razum", "nested": {"J42": "x", "info": "ключ J42 тут", "a": [{"J42": 1, "b": 2}]}}
        r = M.introspect(st, ["J42"], now=110); self.assertNotIn("J42", str(r)); self.assertEqual(r["freshness"]["fresh"], True); self.assertEqual(r["load_band"], [0.5, 0.75]); self.assertNotIn("load", r)
        r = M.introspect(st, ["J42"], now=500); self.assertEqual((r["freshness"]["fresh"], r["freshness"]["last_measured"]), (False, 100)); self.assertNotIn("load_band", r)
        self.assertNotIn("J42", str(M.safe_error("не найдено поле J42", ["J42"])))
if __name__ == "__main__": unittest.main()
