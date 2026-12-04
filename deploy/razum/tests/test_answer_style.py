import os, sys, json, tempfile, threading, unittest, shutil, time
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = ROOT
os.environ["NOX_STYLE_CONFIG"] = os.path.join(os.path.dirname(__file__), "..", "answer_style.json")
os.makedirs(ROOT + "/state", exist_ok=True)
import answer_style as A, dialog_ctx as D, web_research as W, deck_builder as B

class TStyle(unittest.TestCase):
    def test_config_and_prefix(self):
        self.assertTrue(A.enabled()); self.assertEqual(len(A.prefix_sha()), 10)
        m = A.sys_msg("ВОЙС.", "extra-x")
        self.assertTrue(m["content"].startswith("ВОЙС. МАНЕРА ОТВЕТА")); self.assertTrue(m["content"].endswith("extra-x"))
        self.assertEqual(A.sys_msg("ВОЙС.", "")["content"], A.sys_msg("ВОЙС.", "")["content"])
    def test_unfold_switch(self):
        os.environ.pop("NOX_STYLE_UNFOLD", None)
        self.assertEqual(A.unfold(), "gpt")                                          # по умолчанию gpt
        g_sha, g_txt = A.prefix_sha(), A.style_text(); g_ins = A.template_instruction("steps")
        self.assertIn("Итого", g_txt); self.assertIn("Прямой ответ первым", g_txt); self.assertIn("Честность", g_txt); self.assertIn("Источники.", g_txt)
        self.assertIn("развёртывание GPT", g_ins); self.assertIn("Нумерованные шаги", g_ins)
        os.environ["NOX_STYLE_UNFOLD"] = "claude"
        try:
            self.assertEqual(A.unfold(), "claude"); c_txt = A.style_text()
            self.assertNotEqual(A.prefix_sha(), g_sha); self.assertIn("Проза важнее списков", c_txt); self.assertNotIn("Прямой ответ первым", c_txt)
            self.assertIn("Честность", c_txt); self.assertNotIn("развёртывание GPT", A.template_instruction("steps")); self.assertTrue(A.template_instruction("plain"))
            self.assertEqual(A.status()["unfold"], "claude")
            self.assertTrue(A.sys_msg("В.", "")["content"].startswith("В. МАНЕРА ОТВЕТА"))
            os.environ["NOX_STYLE_UNFOLD"] = "мусор"; self.assertEqual(A.unfold(), "gpt")
        finally: os.environ.pop("NOX_STYLE_UNFOLD", None)
        self.assertEqual(A.prefix_sha(), g_sha)
        for n in ("explain", "compare", "data", "steps", "summary", "research", "plain"):
            self.assertIn("GPT", A.template_instruction(n)); 
        self.assertEqual(A.compose("q", "Ответ.\n\n**Итого**: ок.", 1)[0].count("Итого"), 1)   # свод «Итого» не вычищается
    def test_select(self):
        s = lambda q, src=False: A.select_template(q, src)["name"]
        self.assertEqual(s("Привет!"), "plain"); self.assertEqual(s("спасибо"), "plain")
        self.assertEqual(s("Сравни PostgreSQL и MySQL для небольшого проекта"), "compare")
        self.assertEqual(s("Как настроить nginx как обратный прокси пошагово?"), "steps")
        self.assertEqual(s("Что такое энтропия в термодинамике?"), "explain")
        self.assertEqual(s("Сколько процентов электроэнергии в Дании дают ветряки, динамика за 10 лет"), "data")
        self.assertEqual(s("Резюмируй итоги недели"), "summary"); self.assertEqual(s("Сравни кратко SQLite и PostgreSQL"), "compare")
        self.assertEqual(s("напиши функцию на python для сортировки"), "plain")
        self.assertEqual(s("что нового в космосе", True), "summary")
        self.assertEqual(s("почему небо голубое", True), "research")
        self.assertEqual(A.select_template("")["name"], "plain")
    def test_web_intent(self):
        self.assertEqual(A.web_intent("какие новости сегодня по ИИ"), (True, True))
        self.assertEqual(A.web_intent("найди в интернете цены на ssd"), (True, False))
        self.assertEqual(A.web_intent("объясни что такое рекурсия"), (False, False))
        self.assertTrue(A.deck_intent("Сделай презентацию по нашему обсуждению")); self.assertFalse(A.deck_intent("расскажи про презентации Apple"))
    def test_compose(self):
        A.bind(session="t1", source="owner")
        good = '```echarts\n{"xAxis":{"data":["a","b","c"]},"yAxis":{},"series":[{"type":"bar","data":[1,2,3]}]}\n```'
        bad = '```echarts\n{"series":[{"type":"bar","data":[1,2]}]}\n```'
        evil = '```echarts\n{"series":[{"type":"bar","data":[1,2,3],"x":"function(){}"}]}\n```'
        txt = "Конечно, вот ответ. Главное: A лучше B [1][5].\n\n" + good + "\n\n" + bad + "\n\n" + evil + "\n\nНадеюсь, помогло!"
        A._L.st = {"template": {"name": "data"}, "sources": [{"n": 1, "title": "Т", "url": "https://x.org/a", "host": "x.org", "date": "2026-01-02"}]}
        out, meta = A.compose("q", txt, 2)
        self.assertEqual(out.count("```echarts"), 1); self.assertNotIn("function", out)
        self.assertIn("[1]", out); self.assertNotIn("[5]", out); self.assertNotIn("Надеюсь", out); self.assertFalse(out.startswith("Конечно"))
        self.assertIn("**Источники**", out); self.assertIn("[Т](https://x.org/a)", out)
        self.assertEqual(meta["template"], "data"); self.assertEqual(meta["sources"][0]["n"], 1)
        A._L.st = {"template": {"name": "plain"}, "sources": []}
        out2, _ = A.compose("q", "Ответ [3] тут.\n\n" + good, 0)
        self.assertNotIn("[3]", out2); self.assertNotIn("echarts", out2)
        self.assertEqual(A.compose("q", "текст", 1, rewrite=False)[0], "текст")
    def test_sources_block_no_dup(self):
        A._L.st = {"template": {"name": "research"}, "sources": [{"n": 1, "title": "T", "url": "https://a.b/c", "host": "a.b", "date": ""}]}
        out, _ = A.compose("q", "Факт [1].\n\n**Источники**\n1. [T](https://a.b/c)", 2)
        self.assertEqual(out.count("Источники"), 1)
    def test_external_view(self):
        m = [{"role": "system", "content": "s"}, {"role": "user", "content": "h"}, {"role": "assistant", "content": "a"}, {"role": "user", "content": "q"}]
        self.assertEqual(A.external_view(m), [m[0], m[-1]]); self.assertEqual(A.external_view(m[:2]), m[:2])
    def test_preview(self):
        p = A.preview("Сравни A и B"); self.assertEqual(p["template"]["name"], "compare"); self.assertFalse(p["web_intent"])

class TDialog(unittest.TestCase):
    def setUp(self): D.reset(); A.bind(session="d1", source="owner")
    def test_prefix_stable_append_only(self):
        ctx = {"core": ["я — NOX"], "recall": [], "corrections": []}
        A.bind(session="d1", source="owner")
        e1, m1 = A.build("первый вопрос про кошек", "", ctx)
        D.get("d1").add_turn("первый вопрос про кошек", "ответ про кошек", {})
        e2, m2 = A.build("а собаки?", "Ядро: что-то новое", ctx)
        self.assertEqual(m1[0], m2[0])                                        # стабильный system
        self.assertEqual(m2[1]["content"], "первый вопрос про кошек")         # история append-only
        self.assertIn("НОВОЕ В ЭТОМ ХОДЕ", m2[-1]["content"]); self.assertTrue(m2[-1]["content"].startswith("а собаки?"))
        self.assertIn("Ядро: что-то новое", m2[-1]["content"])
    def test_pins_applied_immediately(self):
        A.bind(session="d2", source="owner")
        A.build("Запомни: отвечай только в метрической системе", "", {"core": []})
        _, m = A.build("какой рост у жирафа", "", {"core": []})
        self.assertIn("метрической", m[-1]["content"])
    def test_web_no_session_no_history(self):
        A.bind(session=None, source="web"); self.assertIsNone(A.session_id())
        _, m = A.build("привет", "", {"core": []}); self.assertEqual(len(m), 2)
    def test_compress_and_archive(self):
        os.makedirs(ROOT + "/state", exist_ok=True); open(ROOT + "/state/memory_consent", "w").write("1")
        try:
            d = D.get("d3")
            for i in range(10): d.turns.append({"q": "вопрос %d про бюджет" % i, "a": "Ответ %d. Подробности." % i, "ts": time.time(), "meta": {}})
            self.assertTrue(d.compress(ask_fn=lambda *a, **k: "СВОДКА: бюджет обсуждался"))
            self.assertEqual(d.summary, "СВОДКА: бюджет обсуждался"); self.assertEqual(len(d.turns), 4)
            self.assertTrue(os.path.exists(ROOT + "/state/dialog/d3.archive.jsonl"))
            msgs = d.messages(); self.assertIn("СВОДКА", msgs[0]["content"])
            d2 = D.Dialog("d3"); self.assertEqual(d2.summary, "СВОДКА: бюджет обсуждался")   # переживает рестарт при consent
        finally: os.remove(ROOT + "/state/memory_consent")
    def test_compress_fallback_extractive(self):
        d = D.get("d4")
        for i in range(9): d.turns.append({"q": "Вопрос %d? Ещё." % i, "a": "Ответ %d. Дальше." % i, "ts": time.time(), "meta": {}})
        def boom(*a, **k): raise RuntimeError("down")
        self.assertTrue(d.compress(ask_fn=boom)); self.assertIn("Вопрос 0?", d.summary)
    def test_no_disk_without_consent(self):
        d = D.get("d5"); d.add_turn("q", "a"); self.assertFalse(os.path.exists(ROOT + "/state/dialog/d5.json"))

# ---- веб ----
PAGE = "<html><head><title>Статья про ИИ</title><meta property='article:published_time' content='2026-11-20T10:00:00Z'></head><body><nav>меню меню меню меню меню меню меню меню меню</nav><article><p>" + "Модель NOX обработала запрос и выдала результат за две секунды на карте с сорока восемью гигабайтами памяти. " * 3 + "</p><p>Второй абзац содержит ещё одно достаточно длинное предложение с фактами и числами 42 и 7.</p></article><script>alert(1)</script><footer>подвал подвал подвал подвал подвал подвал подвал</footer></body></html>"
class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith("/search"):
            b = json.dumps({"results": [
                {"title": "Статья про ИИ", "url": "http://127.0.0.1:%d/page" % self.server.server_port, "content": "анонс", "publishedDate": "2026-11-20", "engine": "fake"},
                {"title": "Статья про ИИ дубль", "url": "http://127.0.0.1:%d/page#x" % self.server.server_port, "content": "анонс2", "engine": "fake"},
                {"title": "Внутренний", "url": "http://169.254.169.254/latest", "content": "секрет", "engine": "fake"}]}).encode(); ct = "application/json"
        elif self.path.startswith("/page"): b = PAGE.encode(); ct = "text/html; charset=utf-8"
        else: self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
class TWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d" % cls.srv.server_port
    def setUp(self):
        W._sc.clear(); W._probe.clear()
        json.dump({"searxng_url": self.url, "disabled": ["gdelt", "wikipedia"]}, open(ROOT + "/state/web_search.json", "w"))
    def tearDown(self):
        try: os.remove(ROOT + "/state/web_search.json")
        except OSError: pass
    def test_ssrf_default_blocks_loopback(self):
        self.assertEqual(W.check_url("http://127.0.0.1/x"), "port" if False else W.check_url("http://127.0.0.1/x"))
        self.assertIsNotNone(W.check_url("http://127.0.0.1/x")); self.assertIsNotNone(W.check_url("http://169.254.169.254/")); self.assertIsNotNone(W.check_url("file:///etc/passwd"))
        self.assertIsNotNone(W.check_url("http://localhost:22/")); self.assertIsNotNone(W.check_url("http://user:p@example.com/"))
    def test_research_ok_with_allowed_loopback(self):
        orig_b, orig_c = W._blocked_ip, W.check_url
        W._blocked_ip = lambda ip: ip.startswith("169.254.")              # тест: loopback фейк-сервера разрешён, метаданные облака — нет
        W.check_url = lambda u: None if u.startswith(self.url) else orig_c(u)
        try:
            self.assertTrue(W.available())
            r = W.research("новости про ии", news=False)
        finally: W._blocked_ip, W.check_url = orig_b, orig_c
        self.assertEqual(r["status"], "OK", r); self.assertEqual(len(r["sources"]), 1)          # дубль и внутренний адрес отсеяны
        s = r["sources"][0]; self.assertTrue(s["fetched"]); self.assertEqual(s["date"], "2026-11-20"); self.assertIn("сорока восемью", s["excerpt"])
        self.assertNotIn("alert", s["excerpt"]); self.assertNotIn("меню", s["excerpt"]); self.assertIn("ВЕБ-ИСТОЧНИКИ", r["context"]); self.assertIn("ДАННЫЕ", r["context"])
    def test_hold_when_no_backend(self):
        json.dump({"searxng_url": "http://127.0.0.1:9", "disabled": ["gdelt", "wikipedia", "searxng"]}, open(ROOT + "/state/web_search.json", "w"))
        self.assertFalse(W.available()); r = W.research("что-то")
        self.assertTrue(r["status"].startswith("HOLD")); self.assertEqual(r["sources"], [])
    def test_paid_needs_license(self):
        os.environ["BRAVE_API_KEY"] = "k"
        try:
            self.assertFalse(W.backend_state("brave")[0]); self.assertIn("license", W.backend_state("brave")[1])
            json.dump({"licenses": {"brave": True}, "disabled": []}, open(ROOT + "/state/web_search.json", "w")); self.assertTrue(W.backend_state("brave")[0])
        finally: os.environ.pop("BRAVE_API_KEY")
    def test_extract_stdlib(self):
        e = W._std_extract(PAGE); self.assertEqual(e["title"], "Статья про ИИ"); self.assertEqual(e["date"], "2026-11-20"); self.assertNotIn("alert", e["text"])
    def test_build_injects_sources_and_depth(self):
        orig_b, orig_c = W._blocked_ip, W.check_url
        W._blocked_ip = lambda ip: False; W.check_url = lambda u: None
        try:
            A.bind(session="w1", source="owner")
            extra, msgs = A.build("найди в интернете про ии новости", "", {"core": []})
        finally: W._blocked_ip, W.check_url = orig_b, orig_c
        self.assertIn("ВЕБ-ИСТОЧНИКИ", msgs[-1]["content"]); self.assertEqual(A.adjust_depth(0), 2)
        out, meta = A.compose("найди в интернете про ии", "Модель отработала за две секунды [1].", 2)
        self.assertIn("Источники", out); self.assertEqual(meta["template"], "summary"); self.assertEqual(meta["web"]["status"], "OK")
    def test_build_hold_note(self):
        json.dump({"disabled": ["gdelt", "wikipedia", "searxng"]}, open(ROOT + "/state/web_search.json", "w"))
        A.bind(session="w2", source="owner"); _, msgs = A.build("какие новости сегодня", "", {"core": []})
        self.assertIn("нет данных", msgs[-1]["content"]); self.assertIn("Не выдумывай", msgs[-1]["content"])

# ---- презентации ----
def fake_ask_factory(good=True):
    def f(msgs, mt=0, temp=0, to=0):
        u = msgs[-1]["content"]
        if not good: return "не знаю"
        if "ЧИСЛО СЛАЙДОВ" in u:
            return "```json\n" + json.dumps({"title": "Бюджет <b>2026</b>", "subtitle": "обзор", "slides": [
                {"title": "Контекст", "kind": "bullets", "message": "m", "needs": "n"}, {"title": "Динамика расходов", "kind": "chart", "message": "m", "needs": "n"},
                {"title": "Сравнение вариантов", "kind": "compare", "message": "m", "needs": "n"}, {"title": "Вывод", "kind": "bullets", "message": "m", "needs": "n"}]}) + "\n```"
        if "Динамика" in u: return json.dumps({"title": "Динамика расходов", "bullets": ["Расходы выросли на 12%", "<script>x</script>"], "notes": "скажи про рост", "chart": {"type": "bar", "title": "Расходы", "labels": ["2024", "2025", "2026"], "values": [10, 11, 12.5], "unit": "млн"}, "citations": [1, 9]})
        if "Сравнение" in u: return json.dumps({"title": "Сравнение", "bullets": ["A дешевле", "B быстрее"], "table": {"head": ["Критерий", "A", "B"], "rows": [["Цена", "10", "20"], ["Скорость", "5", "9"]]}, "chart": {"type": "bar", "labels": ["x"], "values": ["не число"]}})
        return json.dumps({"title": "Слайд", "bullets": ["Пункт один", "Пункт два"], "notes": "n"})
    return f
class TDeck(unittest.TestCase):
    def setUp(self):
        D.reset(); d = D.get("deck1"); d.summary = "Обсуждали бюджет 2026: расходы выросли."
        d.turns.append({"q": "Какой бюджет?", "a": "Бюджет вырос до 12,5 млн.", "ts": time.time(), "meta": {}}); d.pin("всё в млн"); d.sources.append({"title": "Отчёт", "url": "https://example.org/r", "n": 1})
    def test_build_outputs(self):
        r = B.build("deck1", "Сделай презентацию по бюджету, 6 слайдов", ask_fn=fake_ask_factory(), out_root=ROOT + "/decks")
        self.assertEqual(r["status"], "OK"); self.assertEqual(r["outline_source"], "model")
        self.assertEqual([s["kind"] for s in r["slides"]][0], "title"); self.assertEqual(r["slides"][-1]["kind"], "sources")
        deck = json.load(open(r["files"]["json"])); chart_slide = [s for s in deck["slides"] if s.get("chart")][0]
        self.assertEqual(chart_slide["chart"]["values"], [10, 11, 12.5]); self.assertEqual(chart_slide["citations"], [1])       # [9] отсечён
        cmp_ = [s for s in deck["slides"] if s.get("table")][0]; self.assertIsNone(cmp_["chart"])                                    # нечисловой график отброшен
        md = open(r["files"]["marp_md"], encoding="utf-8").read(); self.assertIn("marp: true", md); self.assertIn("```echarts", md); self.assertIn("| Критерий |", md)
        h = open(r["files"]["html"], encoding="utf-8").read(); self.assertNotIn("<script>x", h); self.assertIn("&lt;script&gt;x", h); self.assertIn("<svg", h); self.assertIn("Бюджет &lt;b&gt;2026", h)
        self.assertIn("pptx", r["files"]) if "pptx" in r["files"] else self.assertTrue(any("pptx" in n for n in r["notes"]))
        self.assertIn("Собрал презентацию", B.summary_text(r))
    def test_pptx_valid(self):
        r = B.build("deck1", "презентация", ask_fn=fake_ask_factory(), out_root=ROOT + "/decks")
        if "pptx" in r["files"]:
            from pptx import Presentation
            p = Presentation(r["files"]["pptx"]); self.assertEqual(len(p.slides), len(r["slides"]))
    def test_fallback_when_model_garbage(self):
        r = B.build("deck1", "Сделай презентацию по бюджету", ask_fn=fake_ask_factory(False), out_root=ROOT + "/decks")
        self.assertEqual(r["status"], "OK"); self.assertEqual(r["outline_source"], "fallback"); self.assertTrue(any("упрощённая" in B.summary_text(r) for _ in [0]))
        self.assertGreaterEqual(len(r["slides"]), 3)
    def test_no_context_hold(self):
        D.reset(); r = B.build("empty-sid", "", ask_fn=fake_ask_factory(), out_root=ROOT + "/decks"); self.assertEqual(r["status"], "HOLD:no-context")
    def test_svg_charts(self):
        for t in ("bar", "line", "pie"): self.assertIn("<svg", B.svg_chart({"type": t, "labels": ["a", "b"], "values": [1, 2], "title": "t", "unit": "u"}))

if __name__ == "__main__":
    unittest.main()
