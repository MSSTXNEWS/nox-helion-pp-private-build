#!/usr/bin/env python3
"""Offline tests. NOT a live K1/S03/COMBANK acceptance.

Run: python -m unittest discover -s tests -p test_nox_identity_autoreg_v12.py -v
"""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

DEPLOY=Path(__file__).resolve().parents[1]/"deploy"

def module(name, filename):
    spec=importlib.util.spec_from_file_location(name,DEPLOY/filename)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

idmod=module("nox_identity_autoreg_v12","nox_identity_autoreg_v12.py")
passmod=module("nox_passport_export_v12","nox_passport_export_v12.py")
NAMESPACES={"MOD":7,"SVC":8,"SRC":14,"DISC":44,"EVT":45,"PROC":46,"CFN":51,"TRUN":53}

def entity(ns,key,name):
    return {"id":key,"ns":ns,"name":name,
            "code64":idmod.code64(ns,key,NAMESPACES)}

class IdentityAutoreg(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.repo=self.root/"control_repo"
        deploy=self.repo/"deploy"
        deploy.mkdir(parents=True)
        self.registry=deploy/"nox_supercode_v12_contract.json"
        self.base={
            "schema":"nox.supercode.registry.v12.4",
            "namespace_codes":NAMESPACES,
            "entries":[
                entity("MOD","MOD-001","body"),
                entity("SVC","SVC-001","Supervisor=nox_channels"),
                dict(entity("SRC","SRC-0001","deploy/old.py"),
                     source_path="deploy/old.py")
            ],
            "data_sources":{"master":"https://docs.google.com/document/d/verified-id/edit"},
            "counts":{"MOD":1,"SVC":1,"SRC":1}
        }
        self.save(self.registry,self.base)

    def save(self,path,obj):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(obj,ensure_ascii=False),encoding="utf-8")

    def index(self):
        return idmod.validate_base(idmod.load_json(self.registry))

    def state(self):
        return idmod.empty_state("test-hash")

    def observation(self,name="body",key="model_map:body",revision="rev1"):
        return idmod.observed("MOD",name,key,revision,"model_map",
                              "DECLARED_MODEL_NOT_LOADED")

    def test_numeric_id_is_stable(self):
        self.assertEqual(idmod.code64("MOD","MOD-001",NAMESPACES),
                         idmod.code64("MOD","MOD-001",NAMESPACES))
        self.assertNotEqual(idmod.code64("MOD","MOD-001",NAMESPACES),
                            idmod.code64("MOD","MOD-002",NAMESPACES))

    def test_source_links_preserve_old_ids(self):
        idx=self.index()
        self.assertEqual(idx["keys"]["model_map:body"],"MOD-001")
        self.assertEqual(idx["keys"]["manifest:nox_channels"],"SVC-001")
        self.assertEqual(idx["keys"]["git:deploy/old.py"],"SRC-0001")

    def test_duplicate_baseline_rejected(self):
        self.base["entries"].append(dict(self.base["entries"][0]))
        self.save(self.registry,self.base)
        with self.assertRaises(ValueError):self.index()

    def test_forged_code_rejected(self):
        self.base["entries"][0]["code64"]="0x0000deadbeef"
        self.save(self.registry,self.base)
        with self.assertRaises(ValueError):self.index()

    def test_existing_id_is_not_reallocated(self):
        st=self.state()
        d,problems=idmod.reconcile(self.index(),st,
                 [("model_map",[self.observation()],"sha")],"t1")
        self.assertEqual(len(d),1)
        self.assertEqual(d[0]["entity_id"],"MOD-001")
        self.assertEqual(problems,[])

    def test_new_id_preserves_old(self):
        st=self.state()
        d,_=idmod.reconcile(self.index(),st,
                   [("model_map",[self.observation(),
                    self.observation("new","model_map:new")],"sha")],"t1")
        self.assertEqual({e["entity_id"] for e in d},{"MOD-001","MOD-002"})

    def test_same_scan_idempotent(self):
        st=self.state();base=self.index()
        idmod.reconcile(base,st,[("model_map",[self.observation()],"sha")],"t1")
        d,_=idmod.reconcile(base,st,[("model_map",[self.observation()],"sha")],"t2")
        self.assertEqual(d,[])
        self.assertEqual(set(st["objects"]),{"MOD-001"})

    def test_rename_saves_alias(self):
        st=self.state();base=self.index()
        idmod.reconcile(base,st,[("model_map",[self.observation()],"r1")],"t1")
        d,_=idmod.reconcile(base,st,[("model_map",[
            self.observation("renamed","model_map:body","r2")],"r2")],"t2")
        self.assertEqual(d[0]["entity_id"],"MOD-001")
        self.assertIn("body",st["objects"]["MOD-001"]["aliases"])

    def test_duplicate_name_different_source_holds(self):
        st=self.state()
        d,issues=idmod.reconcile(self.index(),st,
            [("model_map",[self.observation("body","model_map:new")],"sha")],"t1")
        self.assertEqual(d[0]["entity_id"],"MOD-002")
        self.assertEqual(st["objects"]["MOD-002"]["state"],
                         "DUPLICATE_REVIEW_REQUIRED")
        self.assertTrue(issues)

    def test_absence_tombstone_but_never_delete(self):
        st=self.state();base=self.index()
        idmod.reconcile(base,st,[("model_map",[self.observation()],"sha")],"t1")
        d,_=idmod.reconcile(base,st,[("model_map",[],"sha2")],"t2")
        self.assertEqual(d[0]["action"],"ABSENT_NOT_DELETED")
        self.assertIn("MOD-001",st["objects"])

    def test_failed_scope_not_a_deletion(self):
        st=self.state();base=self.index()
        idmod.reconcile(base,st,[("model_map",[self.observation()],"sha")],"t1")
        d,_=idmod.reconcile(base,st,[],"t2")
        self.assertEqual(d,[])
        self.assertNotEqual(st["objects"]["MOD-001"]["state"],
                            "ABSENT_ON_SUCCESSFUL_SCAN")

    def test_external_batches_are_deltas(self):
        st=self.state();base=self.index()
        ob=idmod.observed("DISC","idea","external:idea","rev1",
                          "owner_events","EXTERNAL_SOURCE_PROPOSAL_NOT_AUTHORIZED")
        idmod.reconcile(base,st,[("owner_events",[ob],"sha1")],"t1")
        delta,_=idmod.reconcile(base,st,[("owner_events",[],"sha2")],"t2")
        self.assertEqual(delta,[])
        self.assertEqual(st["objects"]["DISC-000001"]["state"],
                         "PROPOSED_SOURCE_OBSERVED")

    def test_log_hash_chain_crash_replay(self):
        st=self.state();base=self.index()
        changes,_=idmod.reconcile(base,st,
                  [("model_map",[self.observation()],"sha")],"t1")
        journal=self.root/"events.jsonl"
        idmod.write_event_batch(journal,st,changes,base["namespaces"])
        replay=idmod.empty_state("test-hash")
        idmod.replay_events(journal,replay,base["namespaces"])
        self.assertEqual(replay["seq"],1)
        self.assertEqual(replay["objects"]["MOD-001"]["name"],"body")
        self.assertEqual(replay["chain"],st["chain"])

    def test_tampered_event_fails(self):
        st=self.state();base=self.index()
        changes,_=idmod.reconcile(base,st,
                   [("model_map",[self.observation()],"sha")],"t1")
        journal=self.root/"events.jsonl"
        idmod.write_event_batch(journal,st,changes,base["namespaces"])
        lines=journal.read_text().splitlines()
        rec=json.loads(lines[0]);rec["after"]["name"]="attacker"
        journal.write_text(json.dumps(rec)+"\n")
        with self.assertRaises(ValueError):
            idmod.replay_events(journal,idmod.empty_state("test-hash"),base["namespaces"])

    def test_plan_has_no_state_writes(self):
        self.save(self.repo/"deploy/model_map.json",[
           {"name":"body","path":"models/body","fn_role":"body"}])
        self.save(self.repo/"deploy/nox_autonomic_full_boot_v12.json",{
           "services":[{"name":"nox_channels"}]})
        status=idmod.read_locked(self.root,self.registry,plan=True,
                                 export_passport=True)
        self.assertEqual(status["mode"],"PLAN_ONLY")
        self.assertFalse((self.root/"state/nox_identity_v12").exists())
        self.assertFalse((self.root/"control_reports").exists())

    def test_private_task_id_never_in_passport(self):
        st=self.state()
        task={"id":"TRUN-000001","ns":"TRUN","name":"Secret User Task 123",
             "code64":idmod.code64("TRUN","TRUN-000001",NAMESPACES),
             "source_layer":"overlay"}
        st["objects"][task["id"]]=task
        obs={"schema":idmod.SCHEMA,"errors":[]}
        encoded,md=passmod.render(self.base,st,obs)
        self.assertNotIn(b"Secret User Task",encoded)
        self.assertNotIn(b"Secret User Task",md)

    def test_safe_delta_export_only_reports_local(self):
        st=self.state()
        obs={"schema":idmod.SCHEMA,"errors":[]}
        receipt=passmod.export(self.root,self.base,st,obs)
        self.assertFalse(receipt["drive_uploaded"])
        self.assertTrue((self.root/"control_reports/NOX_MASTER_PASSPORT_DELTA_V12.md").exists())

if __name__=="__main__":
    unittest.main()
