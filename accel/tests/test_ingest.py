import os, sys, yaml
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ingest"))
import ingest_pipeline as I
def cfg(tmp):
    d = tmp / "docs"; d.mkdir(); (d / "a.md").write_text("A\n" * 2000); (d / "b.md").write_text("short")
    return {"ledger": str(tmp / "l.db"), "sink": {"type": "jsonl", "path": str(tmp / "o.jsonl")},
            "sources": [{"name": "s", "priority": 1, "glob": str(d / "*.md")}, {"name": "gone", "glob": str(d / "*.zzz")}]}, d
def test_idempotent_and_verify(tmp_path):
    c, d = cfg(tmp_path); got = []
    s1 = I.run(c, send=lambda k, r: got.append(r)); assert s1["new"] > 1 and s1["missing"] == ["gone"]
    s2 = I.run(c, send=lambda k, r: got.append(r)); assert s2["new"] == 0 and s2["skipped"] == s1["new"]
    assert I.verify(c) == []
    (d / "b.md").write_text("changed"); s3 = I.run(c, send=lambda k, r: got.append(r)); assert s3["new"] == 1
    (d / "a.md").write_text("A\n" * 100); I.run(c, send=lambda k, r: None); assert I.verify(c) == []
def test_plan_is_dry(tmp_path):
    c, _ = cfg(tmp_path); I.run(c, dry=True); assert not os.path.exists(c["sink"]["path"]) and I.verify(c) != []
