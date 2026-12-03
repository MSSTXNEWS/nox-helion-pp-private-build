# -*- coding: utf-8 -*-
import os, sys, json, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import razum_service as R

class T(unittest.TestCase):
    def test_all_routes_stateless_and_json(self):
        f = R.canon_ability
        cases = {
            "analogy": {"source_roles": {"a": "X", "b": "Z"}, "target_roles": {"a": "Y"}}, "spatial": {"objects": {"a": [0, 1]}, "entrance": [0, 0], "facing": [0, 1]},
            "consolidate": {"episodes": [{"id": 1, "key": "k", "refs": []}, {"id": 2, "key": "k", "refs": []}]}, "recover": {"receipt": {"key": "K", "state": "SENT"}, "remote": []},
            "describe": {"sensors": {"gpu": {"value": 1, "ts": 0}}, "now": 999}, "load": {"samples": [[0, 1], [1, 0]], "thr": .5, "sustain_s": 3}, "cogstate": {"conflicts": [], "cpu": .1},
            "introspect": {"state": {"ts": 0, "a": "J42"}, "secrets": ["J42"], "now": 1}, "distill": {"fast": {"1": [True, 1]}, "slow": {"1": [True, 1]}}, "param": {"name": "t", "base": [1, 1], "cand": [1, .5], "hard_base": 1, "hard_cand": .5},
            "citation": {"docs": [{"doc": "d", "edition": "e", "pages": ["x"]}], "citation": {"doc": "d", "edition": "e", "page": 1, "quote": "y"}}, "toolpolicy": {"intent": "plan", "calls": [{"tool": "edit", "writes": True}]},
            "judge": {"task": {"kind": "exact"}}, "translate": {"src": "5", "back": "6"}, "pronoun": {"mentions": [{"name": "A", "project": 1}, {"name": "A", "project": 2}]}, "turn": {"text": "сделай короче", "doc_open": True},
            "genparams": {"kind": "quote"}, "variants": {"variants": ["14 мая", "15 мая"], "locked": ["14 мая"]}, "staledate": {"text": "a\nСрок 01.01.2026", "pointer": "Срок", "agreed": "02.02.2026"},
            "triage": {"kind": "failure", "deadline_h": 1}, "modulate": {"facts": {"a": 1}, "affect": {"stress": 1}}, "admit": {"profiles": [["14B", 10], ["3B", 2]], "free_gb": 3}, "cores": {"deps": {"A": ["X"]}, "down": ["X"]},
            "trace": {"events": [{"trace": "R", "seq": 1}, {"trace": "R", "seq": 3}], "trace": "R"}, "route": {"slots": [{"name": "t", "state": "busy"}], "now": 1}, "initiative": {"hour": 23, "proposal": "x"},
            "resume": {"tasks": [{"id": "a"}], "done_keys": ["a"]}, "critic": {"draft": "2 + 2 = 5"}, "moral": {"action": {"id": "B", "scope": "s"}, "grants": {}},
            "narrate": {"capability": "c", "series": []}, "legacy": {"package": {"ids": ["a"], "checksum": "z", "open_obligations": []}, "events": []}, "consciousness": {"logs": {"j": True}},
            "guard": {"urgent": True, "short": True, "wants_report": True}, "meaning": {"task": "t"}, "limits": {"required": ["f"], "available": [], "parts": {"p": "f"}},
            "candidate": {"candidate": {"hypothesis": "h", "trial": "t", "return_version": "v", "scores": {"a": 1}}, "baseline": {"a": 2}}}
        for k, b in cases.items():
            if k == "trace": b = {"events": b["events"], "trace": "R"}
            r = f(k, b); json.dumps(r, ensure_ascii=False); self.assertNotIn("error", r if isinstance(r, dict) else {}, k)
        self.assertEqual(f("recover", cases["recover"])["resend"], False); self.assertEqual(f("trace", {"events": cases["trace"]["events"], "trace": "R"})["gaps"], [2])
        self.assertNotIn("J42", json.dumps(f("introspect", cases["introspect"]))); self.assertEqual(f("toolpolicy", cases["toolpolicy"])["external_writes"], 0)
        self.assertEqual(f("candidate", cases["candidate"])["outcome"], "отменён"); self.assertEqual(f("nope", {}), {"error": "неизвестная способность"})
    def test_old_routes_intact(self):
        g = R.canon_ability("gate", {"candidate": {"score": 0.9}, "threshold": 0.85}); self.assertNotIn("error", g)
        for m in ("abilities_mind4", "abilities_mind5", "abilities_soul3"): self.assertIn(m, R.CANON_MODS)
        self.assertEqual(R.canon_ability("disagree", {"claim": "2 + 2 = 5"})["verdict"], "disagree")   # старая ручка жива
if __name__ == "__main__": unittest.main()
