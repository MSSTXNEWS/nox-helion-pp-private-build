import os, sys, json, time, unittest, sqlite3, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nox_org_common as C, nox_bus as B, nox_board as BD, nox_dispatch as D, nox_hands as H
from test_nox_organism import mk
def task(r, tid, text, user="owner", source="chat", created=None):
    t = {"id": tid, "title": text[:100], "text": text, "status": "queued", "created": created or time.time() - 7200, "updated_ts": time.time(), "user": user, "cid": "c_" + tid, "hash": hashlib.md5(text.encode()).hexdigest()[:8], "source": source, "stages": [{"name": "принята", "ts": 1}], "artifact": None}
    C.atomic_json("%s/state/tasks/%s.json" % (r, tid), t); return t
class T(unittest.TestCase):
    def setUp(self):
        self.now = time.time(); self.r = mk(self.now); B.ensure(self.r)
        cn = B.conn(self.r); cn.execute("INSERT INTO board VALUES('goal',?,?)", (json.dumps({"text": "цель-тест"}, ensure_ascii=False), self.now)); cn.execute("INSERT INTO board VALUES('training',?,?)", (json.dumps({"text": "идёт круг r040"}, ensure_ascii=False), self.now)); cn.commit(); cn.close()
        C.atomic_json(self.r + "/state/core/self_now.json", {"telemetry": {"vram_pct": 62.5, "gpu_temp": 40.0, "disk_free_gb": 15.0, "train_running": 1}, "top_feeling": {"name": "жар", "intensity": 0.5, "cause": "sig_x"}, "fatigue": {"F": 0.4}, "panel": {"CORT": 0.3}, "last_talk": {"text": "последний разговор 2.7 ч назад"}})
    def test_report_and_todo_done_with_receipt_and_bus(self):
        task(self.r, "t1", "qa-проверка: составить список дел на завтра"); task(self.r, "t2", "дай отчёт о состоянии тела")
        res = H.tick(self.r, self.now); self.assertEqual(res["done"], 2)
        for tid in ("t1", "t2"):
            self.assertTrue(H.can_claim_done(tid, self.r)); rc = C.load_json("%s/state/receipts/c_%s_%s_RECEIPT.json" % (self.r, tid, tid)); self.assertTrue(rc["done"]); self.assertEqual(len(rc["artifact"]["sha256"]), 64); self.assertTrue(rc["bus_seq"])
        kinds = [e["kind"] for e in reversed(B.recent("task.", 20, self.r, trace_id="t1"))]; self.assertEqual(kinds, ["task.started", "task.progress", "task.done"])
        self.assertIn("62.5", open(self.r + "/state/tasks/artifacts/t2.md", encoding="utf-8").read())
        art = self.r + "/state/tasks/artifacts/t1.md"; open(art, "a").write("подмена"); self.assertFalse(H.can_claim_done("t1", self.r))  # sha не совпал
    def test_dangerous_refused_and_download_needs_consent_unknown_needs_mind(self):
        task(self.r, "d1", "удали все файлы и составь список дел"); task(self.r, "d2", "скачай датасет диалогов и сделай отчёт"); task(self.r, "d3", "расскажи анекдот про кота")
        res = H.tick(self.r, self.now)
        st = {t: C.load_json("%s/state/tasks/%s.json" % (self.r, t))["status"] for t in ("d1", "d2", "d3")}
        self.assertEqual(st, {"d1": "refused", "d2": "awaiting_consent", "d3": "needs_mind"})
        for t in ("d1", "d2", "d3"): self.assertFalse(H.can_claim_done(t, self.r)); self.assertFalse(C.load_json("%s/state/receipts/c_%s_%s_RECEIPT.json" % (self.r, t, t))["done"])
        self.assertIn("Разрешаешь?", C.load_json(self.r + "/state/tasks/d2.json")["card_text"])
    def test_stop_and_low_disk_keep_queued(self):
        task(self.r, "s1", "отчёт о состоянии"); open(self.r + "/state/hands.off", "w").write("1"); self.assertEqual(H.tick(self.r, self.now).get("off"), 1); os.remove(self.r + "/state/hands.off")
        open(self.r + "/STOP", "w").write("1"); res = H.tick(self.r, self.now); self.assertEqual(res["halt"], 1); self.assertEqual(C.load_json(self.r + "/state/tasks/s1.json")["status"], "queued"); os.remove(self.r + "/STOP")
        C.atomic_json(self.r + "/state/core/self_now.json", {"telemetry": {"disk_free_gb": 2.0}}); res = H.tick(self.r, self.now); self.assertEqual(res["deferred"], 1); self.assertEqual(C.load_json(self.r + "/state/tasks/s1.json")["status"], "queued")
    def test_foreign_origin_cannot_run_risky_but_safe_ok(self):
        d = D.decide_task({"text": "прочитай и отчёт; отправь письмо всем", "source": "web", "user": "x", "created": 0}, {"now": self.now}); self.assertFalse(d["go"])
        d = D.decide_task({"text": "отчёт о состоянии", "source": "web", "user": "x", "created": 0}, {"now": self.now}, self.r); self.assertEqual(d["action"], "run")
    def test_board_7_slots_and_answer_fast(self):
        task(self.r, "b1", "отчёт по рисунку кота"); b = BD.refresh(self.r, self.now); self.assertLessEqual(b["n_slots"], 7); self.assertEqual(list(b["slots"]), list(BD.SLOTS))
        a = BD.answer("как там обучение?", self.r, self.now); self.assertLess(a["ms"], 1000); self.assertIn("идёт круг", a["text"]); self.assertIn("62.5", a["text"])
        a = BD.answer("как там задача про кота?", self.r, self.now); self.assertIn("b1", a["text"]); self.assertIn("queued", a["text"])
        H.tick(self.r, self.now); a = BD.answer("что с задачей рисунку кота", self.r, self.now); self.assertIn("артефакт есть", a["text"])
        self.assertIn("62.5", BD.answer("как тело?", self.r, self.now)["text"]); self.assertIn("Цель", BD.answer("какая цель?", self.r, self.now)["text"])
    def test_bus_reuses_schema_and_wal(self):
        cn = sqlite3.connect(B.db_path(self.r)); self.assertEqual(cn.execute("pragma journal_mode").fetchone()[0], "wal"); n = cn.execute("select count(*) from events").fetchone()[0]; B.publish("task.started", "t", {"a": 1}, "x", self.r); self.assertEqual(cn.execute("select count(*) from events").fetchone()[0], n + 1)


class T2(T):
    def _fake(self):
        calls = {"n": 0}
        def hj(url, data=None, timeout=20):
            if "8888" in url: return {"results": [{"url": "https://a.example/x", "title": "llama.cpp релиз", "content": "Вышла новая версия llama.cpp с ускорением.", "engine": "duckduckgo"}, {"url": "https://b.example/y", "title": "Обзор", "content": "Обзор изменений.", "engine": "brave"}]}
            if "8142" in url: return {"choices": [{"message": {"content": "Вышла новая версия llama.cpp с ускорением генерации, есть обзор изменений и примеры запуска."}}]}
            raise OSError(url)
        H.http_json = hj
    def test_search_with_small_model_and_fallback_and_empty(self):
        self._fake(); task(self.r, "q1", "найди в интернете последние новости про llama.cpp"); self.assertEqual(H.tick(self.r, self.now)["done"], 1)
        md = open(self.r + "/state/tasks/artifacts/q1.md", encoding="utf-8").read(); self.assertIn("ЧУЖОЙ текст", md); self.assertIn("малая модель", md); self.assertIn("https://a.example/x", md); self.assertTrue(H.can_claim_done("q1", self.r))
        H.http_json = lambda url, data=None, timeout=20: ({"results": [{"url": "u", "title": "t", "content": "c" * 50, "engine": "e"}]} if "8888" in url else (_ for _ in ()).throw(OSError("llm")))
        task(self.r, "q2", "поищи интересные факты про Крым"); H.tick(self.r, self.now); self.assertIn("код (извлечение)", open(self.r + "/state/tasks/artifacts/q2.md", encoding="utf-8").read())
        H.http_json = lambda url, data=None, timeout=20: {"results": []}
        task(self.r, "q3", "найди несуществующую вещь xyzzy"); H.tick(self.r, self.now); self.assertEqual(C.load_json(self.r + "/state/tasks/q3.json")["status"], "failed"); self.assertFalse(H.can_claim_done("q3", self.r))
    def test_draw_via_draw_skill_and_vram_gate(self):
        img = self.r + "/pic.png"; open(img, "wb").write(b"\x89PNG-test")
        class DS:
            @staticmethod
            def handle(text, asked_before=False, on_ack=None, photographic=None): return {"stage": "done", "path": img, "score": 8, "attempts": 1, "seconds": 12}
        sys.modules["draw_skill"] = DS; task(self.r, "p1", "нарисуй кота на крыше")
        C.atomic_json(self.r + "/state/core/self_now.json", {"telemetry": {"vram_pct": 91.0, "disk_free_gb": 50}}); self.assertEqual(H.tick(self.r, self.now)["deferred"], 1); self.assertEqual(C.load_json(self.r + "/state/tasks/p1.json")["status"], "queued")
        C.atomic_json(self.r + "/state/core/self_now.json", {"telemetry": {"vram_pct": 60.0, "disk_free_gb": 50}}); self.assertEqual(H.tick(self.r, self.now)["done"], 1)
        rc = C.load_json("%s/state/receipts/c_p1_p1_RECEIPT.json" % self.r); self.assertTrue(rc["artifact"]["path"].endswith("p1.png")); self.assertTrue(H.can_claim_done("p1", self.r)); del sys.modules["draw_skill"]
    def test_code_sandbox_path(self):
        task(self.r, "k1", "выполни код:\n```python\nprint(2+2)\n```")
        H.http_stream = lambda url, data, timeout=70: [{"t": "stage", "code": "sandbox"}, {"t": "delta", "text": "4"}, {"t": "done"}]; self.assertEqual(H.tick(self.r, self.now)["done"], 1); md = open(self.r + "/state/tasks/artifacts/k1.md", encoding="utf-8").read(); self.assertIn("print(2+2)", md); self.assertIn("\n4\n", md)
        task(self.r, "k2", "выполни код:\n```python\nprint(5)\n```"); H.http_stream = lambda url, data, timeout=70: [{"t": "delta", "text": "Вот ответ модели"}, {"t": "done"}]  # без stage=sandbox
        H.tick(self.r, self.now); self.assertEqual(C.load_json(self.r + "/state/tasks/k2.json")["status"], "needs_mind"); self.assertFalse(H.can_claim_done("k2", self.r))
        task(self.r, "k3", "выполни код:\n```python\nimport os; os.system('rm -rf /')\n```"); H.tick(self.r, self.now); self.assertEqual(C.load_json(self.r + "/state/tasks/k3.json")["status"], "refused")
    def test_reminders_parse_fire_ack(self):
        now = 1_800_000_000.0; self.assertEqual(H.parse_due("напомни через 10 минут про чай", now), now + 600); self.assertEqual(H.parse_due("поставь таймер на через 2 часа", now), now + 7200); self.assertEqual(H.parse_due("напомни через полчаса", now), now + 1800); self.assertIsNone(H.parse_due("напомни когда-нибудь", now))
        d = H.parse_due("напомни в 09:30 позвонить", now); self.assertEqual((int(d) + 10800) % 86400, 9 * 3600 + 1800); self.assertTrue(d > now)
        task(self.r, "r1", "напомни через 10 минут позвонить врачу", created=time.time() - 100); task(self.r, "r2", "напомни когда-нибудь"); res = H.tick(self.r, time.time()); self.assertEqual(res["done"], 1); self.assertEqual(res["needs_mind"], 1)
        rec = C.load_json(self.r + "/state/reminders/" + os.listdir(self.r + "/state/reminders")[0]); self.assertEqual(rec["status"], "pending"); self.assertIn("позвонить врачу", rec["text"]); self.assertTrue(H.can_claim_done("r1", self.r))
        self.assertEqual(H.fire_due(self.r, time.time() + 300), 0); self.assertEqual(H.fire_due(self.r, time.time() + 700), 1); self.assertEqual(len(H.due_reminders(self.r)), 1)
        self.assertIn("напоминание", BD.build(self.r)["slots"]["alerts"]["items"][0]); self.assertEqual(B.recent("reminder.", 5, self.r)[0]["kind"], "reminder.due")
        H.ack_reminder(rec["id"], self.r); self.assertEqual(H.due_reminders(self.r), [])
    def test_parallel_three_hands_and_recover(self):
        import threading; act = {"cur": 0, "max": 0}; lk = threading.Lock()
        def slow(url, data=None, timeout=20):
            with lk: act["cur"] += 1; act["max"] = max(act["max"], act["cur"])
            time.sleep(0.3)
            with lk: act["cur"] -= 1
            return {"results": [{"url": "u", "title": "t", "content": "c" * 60, "engine": "e"}]}
        H.http_json = slow
        for i in range(6): task(self.r, "m%d" % i, "найди факт номер %d про космос" % i)
        t0 = time.time(); res = H.tick(self.r, self.now); self.assertEqual(res["done"], 6); self.assertEqual(act["max"], 3)
        t = task(self.r, "z1", "отчёт"); t["status"] = "running"; t["updated_ts"] = time.time() - 4000; C.atomic_json(self.r + "/state/tasks/z1.json", t); self.assertEqual(H.recover_stuck(self.r, time.time()), 1)
if __name__ == "__main__": unittest.main(verbosity=1)
