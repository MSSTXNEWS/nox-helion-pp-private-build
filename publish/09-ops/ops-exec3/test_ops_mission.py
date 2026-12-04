import unittest
from ops_mission import FuelLedger, agent_graph, bridge_snapshot, checkpoint, inspect_mission


class MissionTests(unittest.TestCase):
    def test_stale_data_never_live(self):
        for observed in (None, 101, 9):
            b = bridge_snapshot(now=100, observed_at=observed, states={"planner":"ACTIVE"},
                                counters={"queued":1, "text":"private"})
            self.assertNotEqual(b["freshness"],"LIVE")
            self.assertEqual(b["roles"]["planner"],"HOLD")
            self.assertEqual(b["metrics"],{"queued":1})
            self.assertEqual(inspect_mission(b),("HOLD:TELEMETRY_NOT_CURRENT",))

    def test_inspector_and_checkpoint(self):
        b = bridge_snapshot(now=100,observed_at=99,states={"agent":"FAIL"},
                            counters={"disk_free_bytes":0})
        self.assertEqual(inspect_mission(b),("WARN:DISK_LOW","WARN:ROLE_FAILED"))
        self.assertEqual(checkpoint(b),checkpoint(dict(reversed(list(b.items())))))

    def test_graph_projected_only(self):
        result = agent_graph([{"seq":1,"actor":"a","state":"running","text":"private"},
                              {"seq":3,"actor":"b","state":"done","parent":"a"}])
        self.assertTrue(result["gap"])
        self.assertNotIn("text",result["events"][0])
        self.assertEqual(result["next_cursor"],3)
        self.assertEqual(agent_graph([{"seq":1,"actor":"a","state":"running"}],
                                     cursor=1)["events"],[])

    def test_budget_guards(self):
        f = FuelLedger(":memory:")
        try:
            f.open("today",{"gpu":3,"tools":1})
            self.assertEqual(f.reserve("today","a","gpu",-1),"HOLD:INVALID_BUDGET_REQUEST")
            self.assertEqual(f.reserve("today","a","gpu",True),"HOLD:INVALID_BUDGET_REQUEST")
            self.assertEqual(f.reserve("today","a","gpu",2),"RESERVED")
            self.assertEqual(f.reserve("today","a","gpu",2),"REPLAY")
            self.assertEqual(f.reserve("today","a","gpu",1),"HOLD:CONFLICT")
            self.assertEqual(f.reserve("today","b","gpu",2),"HOLD:UNAVAILABLE_BUDGET")
            self.assertEqual(f.reserve("today","b","tools",1),"RESERVED")
            f.open("today",{"gpu":3,"tools":1})
            with self.assertRaises(ValueError):
                f.open("today",{"gpu":30})
        finally:
            f.close()


if __name__ == "__main__":
    unittest.main()
