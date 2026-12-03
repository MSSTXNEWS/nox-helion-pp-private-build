import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import self_reflect as sr

def state(status="down", model=None):
    return {"ts": 100, "время_чата": 95, "время_топологии": 98,
            "последний_путь_чата": "body(no-advisors)", "топология_роли":{"coder":status},
            "модели_ролей":{"coder":model}, "модели_swap":["adv-coder-30b"], "тело":"up"}

FRAME={"complete":True, "coverage":{"история":"доступна"}, "items":[{"id":"old","text":"Прежде наблюдали иной случай."}]}
def proposal(**extra):
    return json.dumps({"действие":"rescan_topology", "цель":"coder", "основания":["role:coder","swap:models"],
                       "гипотеза":"возможно устаревшая карта", "проверка":"повторить запрос", **extra}, ensure_ascii=False)

class DiagnosisTests(unittest.TestCase):
    def test_missing_memory_abstains_even_available_model(self):
        with patch.object(sr,'ask_holder') as ask:
            for frame in (None,{},dict(FRAME,complete=False),{"complete":True}):
                with self.subTest(frame=frame):
                    a=sr.reflect(state(),frame)
                    self.assertEqual(a["через"], "observed_only")
                    self.assertIsNone(a["причина"])
                    self.assertEqual(a["действие"],"observe")
                    self.assertIn("swap:models",a["наблюдения"])
            ask.assert_not_called()

    def test_hallucination_unknown_action_or_wrong_holder_cannot_authorize(self):
        for response,holder in [(proposal(**{"основания":["file:no-such-file"]}),"ctx-14b-1m"),
                                (proposal(**{"действие":"restart_brain"}),"ctx-14b-1m"),
                                (proposal(),"body"),("{}", "ctx-14b-1m"),("bad", "ctx-14b-1m"),
                                (proposal(**{"действие":{}}),"ctx-14b-1m")]:
            with self.subTest(response=response,holder=holder),patch.object(sr,"ask_holder",return_value=(response,holder)):
                a=sr.reflect(state(),FRAME)
                self.assertEqual((a["через"],a["действие"],a["причина"]),("observed_only","observe",None))

    def test_model_cannot_confirm_cause_and_receives_real_memory(self):
        with patch.object(sr,"ask_holder",return_value=(proposal(**{"причина":"GPU сломан","уверенность":1.0}),"ctx-14b-1m")) as ask:
            a=sr.reflect(state(),FRAME)
            payload=json.loads(ask.call_args.args[0][1]["content"])
            self.assertEqual(payload["память"],FRAME)
            self.assertEqual(a["статус_причины"],"гипотеза")
            self.assertIsNone(a["причина"])
            self.assertEqual(a["действие"],"rescan_topology")

    def test_without_observed_disagreement_action_not_authorized(self):
        incomplete=state();incomplete["модели_swap"]=["some-other-model"]
        with patch.object(sr,"ask_holder",return_value=(proposal(),"ctx-14b-1m")):
            self.assertEqual(sr.reflect(incomplete,FRAME)["действие"],"observe")

    def test_uncertain_run_cannot_repeat_or_replace_foreign_kombank_fields(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(sr,"STATE",tmp),patch.object(sr,"KOMBANK",tmp+"/kombank.json"),patch.object(sr,"trace"),patch.object(sr,"memory_frame",return_value=FRAME),patch.object(sr,"ask_holder",return_value=(proposal(),"ctx-14b-1m")),patch.object(sr,"self_state",return_value=state()),patch.object(sr,"act",return_value={"код":0}) as action,redirect_stdout(StringIO()):
            p=Path(sr.KOMBANK); p.write_text(json.dumps({"other":{"owner":"untouched"}}))
            a,b=sr.cycle(),sr.cycle()
            self.assertEqual(a["итог"]["статус"],"unconfirmed")
            self.assertEqual(b["итог"]["статус"],"already_attempted")
            self.assertEqual(action.call_count,1)
            bank=json.loads(p.read_text())
            self.assertEqual(bank["other"],{"owner":"untouched"})
            self.assertEqual(len(bank["само_осознание"]),1)
            self.assertEqual(bank["само_осознание"][0]["итог"]["статус"],"unconfirmed")

    def test_invalid_kombank_preserved_no_action(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(sr,"STATE",tmp),patch.object(sr,"KOMBANK",tmp+"/kombank.json"),patch.object(sr,"trace"),patch.object(sr,"memory_frame",return_value=FRAME),patch.object(sr,"ask_holder",return_value=(proposal(),"ctx-14b-1m")),patch.object(sr,"self_state",return_value=state()),patch.object(sr,"act") as action,redirect_stdout(StringIO()):
            p=Path(sr.KOMBANK);p.write_text("broken")
            self.assertEqual(sr.cycle()["итог"]["статус"],"unavailable")
            self.assertEqual(p.read_text(),"broken");action.assert_not_called()

    def test_state_change_before_action_suppresses_side_effect(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(sr,"STATE",tmp),patch.object(sr,"KOMBANK",tmp+"/kombank.json"),patch.object(sr,"trace"),patch.object(sr,"memory_frame",return_value=FRAME),patch.object(sr,"ask_holder",return_value=(proposal(),"ctx-14b-1m")),patch.object(sr,"self_state",side_effect=[state(),state("up","adv-coder-30b")]),patch.object(sr,"act") as action,redirect_stdout(StringIO()):
            self.assertEqual(sr.cycle()["итог"]["статус"],"changed_before_action")
            action.assert_not_called()

    def test_effect_requires_up_and_exact_target_and_success(self):
        for recovered,rc,status in [(state("up","adv-coder-30b"),0,"route_verified"),(state("up","another"),0,"unconfirmed"),(state("up","adv-coder-30b"),1,"unconfirmed")]:
            with self.subTest(status=status,rc=rc),tempfile.TemporaryDirectory() as tmp,patch.object(sr,"STATE",tmp),patch.object(sr,"KOMBANK",tmp+"/kombank.json"),patch.object(sr,"trace"),patch.object(sr,"memory_frame",return_value=FRAME),patch.object(sr,"ask_holder",return_value=(proposal(),"ctx-14b-1m")),patch.object(sr,"self_state",side_effect=[state(),state(),recovered]),patch.object(sr,"act",return_value={"код":rc}),redirect_stdout(StringIO()):
                self.assertEqual(sr.cycle()["итог"]["статус"],status)

    def test_writer_busy_does_not_sense_or_act(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(sr,"STATE",tmp),patch.object(sr,"self_state") as sense,redirect_stdout(StringIO()),sr._lock(tmp+"/self_reflect.run.lock"):
            self.assertEqual(sr.cycle()["итог"]["статус"],"already_running")
            sense.assert_not_called()

if __name__ == "__main__":
    unittest.main()
