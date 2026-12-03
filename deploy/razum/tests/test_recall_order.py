import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import recall_order as ranker

class RankingTest(unittest.TestCase):
    def test_source_boundary_stable_sampling_and_no_unknowns(self):
        rows=[("memory",{"id":f"M3:{i}","text":f"owner record {i}"},40) for i in range(80)]
        a=[];b=[]
        for row in rows: ranker.sample(a,row)
        for row in reversed(rows): ranker.sample(b,row)
        self.assertEqual(sorted(a),sorted(b))
        self.assertEqual(len(a),48)
        first=types.SimpleNamespace(rank=lambda q,r,limit: {"status":"ready","hits":[{"id":"M3:79"},{"id":r[0]["id"]},{"id":"outside"}]})
        second=types.SimpleNamespace(rerank=lambda q,r: {"status":"ready","ranking":[{"id":"outside"},{"id":r[0]["id"]}]})
        with patch.dict(sys.modules,cpu_recall=first,cpu_rerank=second),patch.dict(os.environ,NOX_CPU_RERANK="1"):
            selected,receipt=ranker.rank("тема",a,[rows[-1]])
        self.assertEqual(selected[0][1]["id"],"M3:79")
        self.assertNotIn("outside",receipt["selected"])
        self.assertLessEqual(receipt["candidates"],48)

if __name__=="__main__": unittest.main()
