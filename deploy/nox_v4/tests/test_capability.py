import importlib.util, json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import capability as C, v4common as V
def ev(kw):  # (model,role) -> (s,f)
    return {(m, r, "any", "any"): dict(s=s, f=f, receipts=[], failures=["x"] if f else []) for (m, r), (s, f) in kw.items()}
class T(unittest.TestCase):
    def reg(self, evidence=None, live=None): return C.build_registry(None, live, evidence)
    def test_catalog_and_exclusions(self):
        mp, cand, pol = C.load_catalog(); names = {e["name"] for e in mp}; ex = [x["name"] for x in pol["retired_by_owner"]]
        # Exec4 v4.2 has 92 historical catalog decisions. The retired
        # gpt-oss-120b tombstone is intentionally absent from the runtime map.
        self.assertEqual(len(mp), len(names))
        self.assertEqual(len(names | {"gpt-oss-120b"}), 92)
        self.assertNotIn("gpt-oss-120b", names)
        self.assertEqual(len(ex), 23)
        self.assertEqual(set(ex) - names, {"gpt-oss-120b", "mmarco-rerank", "qwen35-4b-critic", "qwen35-0.8b"})
        self.assertEqual(len(set(ex) & names), 19)
        self.assertNotIn("e5-small", ex)
        spec = importlib.util.spec_from_file_location("cr", os.path.join(HERE, "..", "..", "nox_consolidate_remove.py")); m = importlib.util.module_from_spec(spec); sys.argv = ["x"]; spec.loader.exec_module(m)
        self.assertEqual({i["name"] for i in m.ITEMS} | {"gpt-oss-120b"}, set(ex))      # согласовано с pinned ITEMS
        r = self.reg(); self.assertEqual(r["bge-m3"]["state"], "unavailable"); self.assertIn("RETIRED_BY_OWNER", r["bge-m3"]["why"]); self.assertEqual(r["ornith-1.5-35b-a3b"]["state"], "unavailable"); self.assertIn("owner_consent", r["ornith-1.5-35b-a3b"]["why"])
    def test_health_none_is_not_ready_and_no_regex(self):
        r = self.reg(live={"coder-30b": dict(up=True, health=None), "devstral-small-2-24b": dict(up=True, health=200)})
        self.assertIn("НЕ доказана", r["coder-30b"]["why"]); self.assertIn("health=200", r["devstral-small-2-24b"]["why"]); self.assertEqual(r["coder-30b"]["state"], "unknown")
        self.assertTrue(C.eligible(r["body"], "code"))                       # модель без coder в имени допущена
        self.assertTrue(C.eligible(r["sweep-next-edit-1.5b"], "edit_apply"))
    def test_unknown_not_best_and_composition_changes_by_measured_skill(self):
        e = ev({("qwen25-coder-7b", "edit_apply"): (9, 1), ("sweep-next-edit-1.5b", "edit_apply"): (2, 8), ("devstral-small-2-24b", "code"): (8, 2), ("coder-30b", "code"): (3, 7),
                  ("compassverifier-3b", "independent_review"): (9, 0), ("qwen3-vl-8b", "ui_vision"): (7, 1), ("ui-tars-1.5-7b", "ui_vision"): (1, 6)})
        r = self.reg(e); a = C.assign(dict(id="t1", type="small_edit"), r); b = C.assign(dict(id="t2", type="multi_file"), r); c = C.assign(dict(id="t3", type="ui"), r)
        pick = lambda tr, role: [x["name"] for x in next(q for q in tr["roles"] if q["role"] == role)["chosen"]]
        self.assertEqual(pick(a, "edit_apply")[0], "qwen25-coder-7b"); self.assertEqual(pick(b, "code")[0], "devstral-small-2-24b"); self.assertEqual(pick(c, "ui_vision")[0], "qwen3-vl-8b")
        self.assertNotEqual([len(x["roles"]) for x in (a, b)], [len(a["roles"])] * 2)                  # состав зависит от типа задачи
        self.assertEqual(pick(c, "ui_vision")[0] != "ui-tars-1.5-7b", True)
        top = next(q for q in a["roles"] if q["role"] == "edit_apply")["chosen"][0]; self.assertEqual(top["state"], "measured"); self.assertGreater(top["confidence"], 0.5)
    def test_reviewer_independence_alias_and_family(self):
        r = self.reg(); a = r["qwen3-vl-8b"]; b = r["qwen3-vl-8b-mmproj"]; self.assertEqual(C.independence(a, b), 0.0)      # alias одного checkpoint
        self.assertEqual(C.independence(r["coder-30b"], r["qwen25-coder-7b"]), 0.5)                                       # семейство Qwen: явная корреляция
        self.assertEqual(C.independence(r["devstral-small-2-24b"], r["compassverifier-3b"]), 1.0)
        tr = C.assign(dict(id="t", type="feature"), self.reg(ev({("devstral-small-2-24b", "code"): (9, 1), ("compassverifier-3b", "independent_review"): (8, 1)})))
        ri = tr["reviewer_independent"]; self.assertTrue(ri["independent"]); self.assertNotEqual(ri["author"], ri["reviewer"])
    def test_revise_changes_approach_not_prompt(self):
        r = self.reg(ev({("devstral-small-2-24b", "code"): (5, 5), ("coder-30b", "code"): (6, 2)})); tr = C.assign(dict(id="t", type="feature"), r)
        rv = C.revise(tr, r, "code", "devstral-small-2-24b", "patch_format"); self.assertEqual(rv["action"], "swap_specialist"); self.assertNotEqual(rv["replacement"], "devstral-small-2-24b")
        self.assertNotEqual(r[rv["replacement"]]["checkpoint"], r["devstral-small-2-24b"]["checkpoint"])
        with self.assertRaises(ValueError): C.revise(tr, r, "code", "devstral-small-2-24b", "retry_same_prompt")
    def test_outcomes_kombank_idempotent_and_hypotheses(self):
        root = tempfile.mkdtemp(); k = dict(task_id="t", receipt_id="r1", ok=False, failure="ломает multi-file apply", verified_by="reviewer:compass", root=root)
        self.assertEqual(C.record_outcome("coder-30b", "edit_apply", **k), "recorded"); self.assertEqual(C.record_outcome("coder-30b", "edit_apply", **k), "duplicate")
        self.assertEqual(C.record_outcome("coder-30b", "edit_apply", task_id="t", receipt_id=None, ok=True, root=root), "hypothesis")
        V.jsave_atomic(root + "/kombank.json", {"само_осознание": [1]}); self.assertEqual(C.sync_kombank(root), 1); kb = V.jload(root + "/kombank.json")
        self.assertEqual(kb["само_осознание"], [1]); self.assertEqual(kb["компетенции_v4"][0]["failures"], 1)
        r = C.build_registry(None, None, C.load_evidence(root)); q, conf, n = C.quality(r["coder-30b"], "edit_apply"); self.assertEqual(n, 1); self.assertEqual(r["coder-30b"]["state"], "partial")
        tr = C.assign(dict(id="t", type="small_edit"), r)       # урок влияет на будущее решение: coder-30b с негативным опытом не выбирается для edit_apply первым
        self.assertNotEqual(next(q for q in tr["roles"] if q["role"] == "edit_apply")["chosen"][0]["name"], "coder-30b")
    def test_coverage_every_entry_has_assignment_or_hold(self):
        cov = C.coverage_report(self.reg())
        self.assertNotIn("gpt-oss-120b", cov)
        self.assertEqual(len(set(cov) | {"gpt-oss-120b"}), 95)
        self.assertTrue(all(v["assigned"] or v["hold"] for v in cov.values()))
    def test_rank_live_models_not_by_size(self):
        r = self.reg(ev({("qwen25-coder-7b", "code"): (9, 1)}))
        live = [dict(name="coder-30b", model="coder-30b", url="u1", via="swap", vram_gb=18), dict(name="qwen25-coder-7b", model="qwen25-coder-7b", url="u2", via="direct", vram_gb=4), dict(name="mystery", model="mystery", url="u3", via="direct")]
        out = C.rank_live_models(live, r); self.assertEqual(out[0]["name"], "qwen25-coder-7b"); self.assertIn("mystery", [m["name"] for m in out])
if __name__ == "__main__": unittest.main()
