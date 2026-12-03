import os, sys, unittest, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import legal_ext as L
class T(unittest.TestCase):
    def test_registry(self):
        t = [0]; R = L.DomainRegistry(now=lambda: t[0]); e = dict(domain_id="legal", route="/legal", version="1", jurisdictions=["ru", "es"], models=[dict(name="m", sha="s1")], corpus_manifest="m.json", templates=[], roles=["owner"], ttl_s=60, profile="slot", ready_criterion="x")
        self.assertEqual(R.register(e)["status"], "OK"); self.assertEqual(R.register({"domain_id": "x"})["status"], "HOLD")
        M = dict(m="s1"); R.open_tab("legal", "c1", "t1", M); R.open_tab("legal", "c1", "t2", M); self.assertEqual(R.loads, 1)
        R.task("legal", "c1", 1); R.close_tab("legal", "c1", "t1"); R.close_tab("legal", "c1", "t2"); t[0] = 999; self.assertEqual(R.sweep(), [])
        R.task("legal", "c1", -1); t[0] = 1100; self.assertEqual(R.sweep(), [("legal", "c1")]); self.assertFalse(R.ready("legal", dict(m="other"))["ready"])
    def test_cases(self):
        S = L.CaseStore(); S.open("RU", country="RU"); S.open("ES", country="ES"); S.add_doc("RU", "a.txt", "договор №1 факт ru"); S.add_doc("ES", "a.txt", "договор №1 hecho es")
        self.assertEqual(len(S.search("RU", "договор")), 1); self.assertNotIn("es", S.search("RU", "договор")[0]["text"]); self.assertEqual(S.cases["RU"]["stage"], L.UNKNOWN)
        S.enqueue("ES", "gen"); S.revoked.add("ES"); self.assertEqual(S.deliver()[0]["status"], "HOLD"); self.assertTrue(all("q_sha" in x for x in S.log))
    def test_norms(self):
        acts = [dict(act_id="A", jurisdiction="ru", org="o", kind="закон", edition=str(i), published="2020-01-01", in_force_from=f, in_force_to=to, official=True, source="s%d" % i, text="t", status="official") for i, (f, to) in enumerate([("2020-01-01", "2021-12-31"), ("2022-01-01", "2023-12-31"), ("2024-01-01", None)])]
        acts.append(dict(act_id="A", jurisdiction="ru", edition="r", in_force_from="2020-01-01", reprint_of="0", source="reprint", official=False, text="t"))
        E = L.NormEngine(acts, [dict(name="Иванов", court="КС", date="2020"), ]); self.assertEqual(E.pick("A", "ru", "2022-06-01")["edition"], "1"); self.assertEqual(E.pick("A", "ru", "2025-01-01")["edition"], "2")
        self.assertEqual(E.pick("A", "es", "2022-06-01")["status"], "UNCONFIRMED"); self.assertEqual(E.pick("A", "ru", "2019-01-01")["label"], "источник не подтверждён"); self.assertEqual(E.reprints("A"), ["reprint"])
        self.assertEqual(E.case_ref("Иванов", "КС")["ref_type"], "decision"); self.assertEqual(E.case_ref("Иванов", "ВС")["status"], "UNCONFIRMED"); self.assertEqual(E.only_source("A", ["x"])["status"], "UNCONFIRMED")
        acts.append(dict(act_id="B", jurisdiction="es", org="BOE", kind="ley", edition="c", published="2020", in_force_from="2020-01-01", official=False, source="boe", text="t", status="consolidated")); self.assertEqual(L.NormEngine(acts).pick("B", "es", "2021-01-01")["text_kind"], "consolidated_info")
    def test_evidence(self):
        G = L.EvidenceGraph(); G.add_fragment("f1", "a.pdf", 1, page=2, text="Я не был там"); G.add_fragment("f2", "b.pdf", 1, text="примерно в мае"); G.add_fragment("f3", "c.pdf", 1, uncertainty=.9, text="???"); G.add_fragment("f4", "d.pdf", 1, text="Я не был там")
        G.add_claim("c1", "свидетельство_лица", "Я не был там", ["f1"]); G.add_claim("c2", "позиция_стороны", "примерно в мае", ["f2"], value=("date", "05")); G.add_claim("c3", "гипотеза", "x", ["f3"]); G.add_claim("c4", "вывод", "в июне", ["f2"], value=("date", "06"))
        self.assertTrue(G.render("c1")["negated"]); self.assertTrue(G.render("c2")["approx"]); self.assertTrue(G.render("c3")["gap"]); self.assertTrue(G.conflicts("date")["conflict"]); self.assertEqual(G.frag["f4"]["dup_of"], "f1")
    def test_arbiter(self):
        a = [dict(thesis="T", objection=None, source="s0"), ]; b = [dict(thesis="T", objection="исключение", source="norm1", falsifier="x"), dict(thesis="T2", objection="слух", source="blog")]
        r = L.arbitrate(a, b, evidence={"s0": False}, norms={"norm1": True}); self.assertEqual(len(r["kept_objections"]), 1); self.assertTrue(r["kept_objections"][0]["official_exception"]); self.assertEqual(len(r["internal_hypotheses"]), 1)
        self.assertFalse(L.independence("w", "w")["independent"])
    def test_oar(self):
        a, b = L.oar_branch("2026-06-11", letter_date="2026-07-01"), L.oar_branch("2026-06-12", letter_date="2026-07-01"); self.assertNotEqual(a["regime"], b["regime"]); self.assertEqual(a["based_on"], "formalization_date")
        c = L.oar_branch(); self.assertEqual(len(c["branches"]), 2); self.assertTrue(c["question"]); self.assertIn("HOLD", c["note"])
        self.assertEqual(L.country_info("", "2025", "x")["status"], "HOLD"); r = L.case_chronology([dict(date="2020-01-01", text="a", topic="t", speaker="user", evidence=[]), dict(date="2020-02-01", text="a2", topic="t", speaker="doc", evidence=["d"])]); self.assertIn("или", r["question"])
    def test_export(self):
        d = "Прошу ... ст. 5 ... приложение 2 ... 01.02.2026"; self.assertTrue(L.export_check(d, "ru", {"5"}, {"2"})["ok"]); self.assertFalse(L.export_check(d, "ru", {"6"}, {"2"})["ok"]); self.assertFalse(L.export_check(d + " Петров", "ru", {"5"}, {"2"}, ["Петров"])["ok"])
        X = L.Exporter(); a = X.export("c", 1, lambda: dict(f=1)); b = X.export("c", 1, lambda: dict(f=2)); self.assertTrue(b["duplicate"]); self.assertEqual(a["result_id"], b["result_id"]); X.export("c", 2, lambda: {}); self.assertIsNotNone(X.p(.95))
if __name__ == "__main__": unittest.main()
