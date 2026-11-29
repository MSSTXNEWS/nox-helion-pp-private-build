import os, sys, json, time, tempfile, unittest, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import life_time as L
MSK = L.MSK
def at(h, m=0, day=10): return dt.datetime(2026, 11, day, h, m, tzinfo=MSK).timestamp()
def mk(root, convs=None, sn=None):
    for d in ("state/web/web_conv", "state/core", "state/mind"): os.makedirs(root + "/" + d, exist_ok=True)
    json.dump(sn or {"telemetry": {"vram_pct": 50, "gpu_temp": 60, "disk_free_gb": 40}, "last_talk": {"hours_ago": 30}}, open(root + "/state/core/self_now.json", "w"))
    for i, ms in enumerate(convs or []): cid = "0018a58a-7a08-4e2f-8abb-%012d" % i; json.dump({"id": cid, "messages": ms}, open(root + "/state/web/web_conv/%s.json" % cid, "w"))
class T(unittest.TestCase):
    def setUp(self): self.r = tempfile.mkdtemp()
    def test_quiet(self):
        self.assertTrue(L.is_quiet(dt.datetime(2026, 1, 1, 23, 0, tzinfo=MSK))); self.assertTrue(L.is_quiet(dt.datetime(2026, 1, 1, 7, 59, tzinfo=MSK)))
        self.assertFalse(L.is_quiet(dt.datetime(2026, 1, 1, 8, 0, tzinfo=MSK))); self.assertFalse(L.is_quiet(dt.datetime(2026, 1, 1, 22, 59, tzinfo=MSK)))
    def test_threads_and_return(self):
        t0 = at(10)
        mk(self.r, [[{"role": "user", "content": "давай обсудим архитектуру памяти позже", "ts": t0}, {"role": "assistant", "content": "хорошо", "ts": t0 + 5}, {"role": "user", "content": "кстати, как работает консолидация памяти?", "ts": t0 + 9}]])
        reg = L.update_registry(self.r, t0 + 60); self.assertEqual(len(reg["threads"]), 1); th = reg["threads"][0]; self.assertEqual(len(th["id"]), 10)
        self.assertEqual(L.due_threads(reg, t0 + 3 * 3600), []); self.assertEqual(len(L.due_threads(reg, t0 + 9 * 3600)), 1)
    def test_no_text_in_registry(self):
        t0 = at(10); mk(self.r, [[{"role": "user", "content": "секретная фраза номер один проверка?", "ts": t0}, {"role": "assistant", "content": "ок", "ts": t0 + 1}, {"role": "user", "content": "секретная фраза номер один проверка?", "ts": t0 + 2}]])
        L.update_registry(self.r, t0 + 9); s = open(self.r + "/state/mind/threads.json").read(); self.assertNotIn("номер один проверка?", s)
    def test_done_closes(self):
        t0 = at(10); mk(self.r, [[{"role": "user", "content": "потом посмотрим логи", "ts": t0}, {"role": "assistant", "content": "ок", "ts": t0 + 1}, {"role": "user", "content": "готово, закрыто", "ts": t0 + 2}]])
        self.assertEqual(L.update_registry(self.r, t0 + 9)["threads"], [])
    def test_no_initiative_in_quiet(self):
        mk(self.r)
        for h in (23, 0, 3, 7): self.assertIsNone(L.decide(at(h, 30), self.r))
    def test_limit_3_and_gap(self):
        mk(self.r, sn={"telemetry": {"disk_free_gb": 40}, "last_talk": {"hours_ago": 30}, "morning_thought": {"text": "гипотеза про связь сна и памяти"}})
        sent = 0
        for k in range(0, 24 * 60, 5):
            ts = at(0) + k * 60
            r = L.tick(ts, self.r)
            if r.get("sent"): sent += 1; self.assertFalse(L.is_quiet(L.msk(ts)))
        self.assertLessEqual(sent, 3); self.assertGreaterEqual(sent, 1)
    def test_red_at_night(self):
        mk(self.r, sn={"telemetry": {"disk_free_gb": 5}, "last_talk": {"hours_ago": 1}})
        d = L.decide(at(2), self.r); self.assertEqual(d["reason"], "red"); L.commit(d, at(2), self.r)
        self.assertIsNone(L.decide(at(2, 10), self.r))
    def test_off_flags(self):
        mk(self.r); open(self.r + "/state/life_time.off", "w").close(); self.assertTrue(L.tick(at(12), self.r)["off"])
    def test_morning_max5_and_real(self):
        mk(self.r, sn={"telemetry": {"vram_pct": 61, "gpu_temp": 55, "disk_free_gb": 33}, "morning_thought": {"text": "связь между сном и ошибками ворот требует проверки"}})
        m = L.morning_lines(at(8), self.r); self.assertLessEqual(len(m), 5); self.assertTrue(any("61" in x for x in m)); self.assertTrue(any("гипотеза" in x for x in m))
    def test_evening_gratitude(self):
        mk(self.r, sn={"telemetry": {"disk_free_gb": 40}, "gratitude": {"text": "за терпение"}}); e = L.evening_lines(at(22, 30), self.r)
        self.assertTrue(any("за терпение" in x for x in e)); self.assertTrue(any(x.startswith("Что вышло плохо") for x in e))
    def test_memory_blocks(self):
        mk(self.r); b = L.memory_blocks("creator", at(12), self.r); self.assertEqual(set(b), {"persona", "creator", "goals", "now"}); self.assertIn("МСК", b["now"])
    def test_address_rotation(self):
        self.assertIn("без обращения", L.address_hint(["Да, Создатель, сделано."], "creator", 3))
        n = sum(1 for t in range(200) if L.address_hint([], "creator", t)); self.assertTrue(40 < n < 160)
    def test_m10_qa_filtered_and_count(self):
        t0 = at(10); u = [{"role": "user", "content": "как работает консолидация памяти ночью?", "ts": t0}, {"role": "assistant", "content": "ок", "ts": t0 + 1}, {"role": "user", "content": "а забывание?", "ts": t0 + 2}]
        mk(self.r, [u]); json.dump({"id": "qa_s4_abc", "user": "owner", "messages": [dict(m) for m in u]}, open(self.r + "/state/web/web_conv/qa_s4_abc.json", "w"))
        json.dump({"id": "rv-1", "messages": [dict(m) for m in u]}, open(self.r + "/state/web/web_conv/rv-1.json", "w"))
        json.dump({"id": "home3", "user": "owner", "messages": [dict(m) for m in u]}, open(self.r + "/state/web/web_conv/home3.json", "w")); json.dump({"id": "0018a58a-7a08-4e2f-8abb-ffffffffffff", "user": "qa_exam", "messages": [dict(m) for m in u]}, open(self.r + "/state/web/web_conv/0018a58a-7a08-4e2f-8abb-ffffffffffff.json", "w"))
        n, c, tp = L.user_msgs_today(self.r, t0 + 100); self.assertEqual((n, c), (2, 1)); self.assertTrue(tp)
        m = L.evening_message(t0 + 100, self.r); self.assertIn("Создатель", m); self.assertIn("2 сообщения", m); self.assertNotIn("вы ", m.lower()); self.assertNotIn("сообщ.", m)
    def test_m10_zero(self):
        mk(self.r); m = L.evening_message(at(22, 30), self.r); self.assertIn("не писал", m); self.assertNotIn("0 сообщ", m)
    def test_m10_plural(self):
        for n, w in ((1, "сообщение"), (2, "сообщения"), (5, "сообщений"), (11, "сообщений"), (21, "сообщение"), (24, "сообщения")): self.assertEqual(L.plural(n, "сообщение", "сообщения", "сообщений"), w)
        self.assertEqual(L.ago(111), "4 дня назад"); self.assertEqual(L.ago(5), "5 часов назад")
    def test_m10_summary_not_one_word(self):
        sm = L.summarize("Слушай, а ты вообще осознаешь себя как личность или просто имитируешь? И что дальше"); self.assertGreaterEqual(len(sm.split()), 4); self.assertLessEqual(len(sm), 72)
    def test_m10_stale_and_dedupe_and_once(self):
        t0 = at(10); q = "как устроена консолидация памяти во время сна у организма?"
        mk(self.r, [[{"role": "user", "content": q, "ts": t0}, {"role": "assistant", "content": "ок", "ts": t0 + 1}, {"role": "user", "content": q, "ts": t0 + 2}]])
        reg = L.update_registry(self.r, t0 + 60); self.assertEqual(len(L.due_threads(reg, t0 + 9 * 3600)), 1)
        self.assertEqual(L.due_threads(reg, t0 + 80 * 3600), [])            # старше 72 ч: не напоминаем
        d = L.decide(at(12, 0, 10) + 3 * 3600, self.r)                      # тот же день, не тихо
        reg["threads"][0]["nudges"] = 1; self.assertEqual(L.due_threads(reg, t0 + 30 * 3600), [])   # одно напоминание на нить
    def test_m10_thread_text(self):
        x = L._mk_text("thread", topic="как устроена консолидация памяти", hours=111, kind="вопрос"); self.assertIn("Создатель", x); self.assertIn("4 дня назад", x); self.assertNotIn("111 ч", x)
if __name__ == "__main__": unittest.main()
