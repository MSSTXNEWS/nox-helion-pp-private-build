#!/usr/bin/env python3
"""Source-level regression tests; never touch K1 or claim native readiness."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

NAME='nox_v25_test_module'
SRC=Path(__file__).with_name('nox_v25_oneprint_k1.py')
if not SRC.is_file():
    SRC=Path(__file__).with_name('NOX_V25_ONEPRINT_K1.py')
spec=importlib.util.spec_from_file_location(NAME,SRC)
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

class OnePrintV25(unittest.TestCase):
    def test_selftest(self):
        self.assertEqual(v.selftest()['selftest'],'PASS_LOCAL_SOURCE_ONLY')
    def test_audit_other_host(self):
        with patch.object(v,'ROOT',Path('/__none__k1__')):
            self.assertEqual(v.physical_probe()['status'],'NOT_K1_ENVIRONMENT')
    def test_no_remote_refuses_upload(self):
        self.assertEqual(v.deliver({},'START',None)['state'],'HOLD_NO_PREAPPROVED_PERSONAL_DRIVE')
    def test_sanitized_is_technical_only(self):
        d={'run_id':'abc','source':{'self_git_blob':'f'*40},'stages':[{'id':'S','state':'UNKNOWN'}]}
        enc=json.dumps(v.sanitized(d,'FINAL'))
        for forbidden in ('password','task_contents','api_key','combank_rows','private_email'):
            self.assertNotIn(forbidden,enc)
        self.assertIn('"host_wide_restart": false',enc)
    def test_atomic_save_and_readback(self):
        with TemporaryDirectory() as td:
            f=Path(td)/'receipt.json'
            v.atomic_json(f,{'state':'INTENT_UNKNOWN_EFFECT'})
            self.assertEqual(v.read_json(f)['state'],'INTENT_UNKNOWN_EFFECT')
    def test_symlink_refused(self):
        with TemporaryDirectory() as td:
            a=Path(td)/'source'
            a.write_text('{}')
            b=Path(td)/'link'
            b.symlink_to(a)
            with self.assertRaises(v.Hold):v.safe_regular(b)
            self.assertIsNone(v.read_json(b))
    def test_stop_active_fail_closed(self):
        with patch.object(v,'stop_markers',return_value=['STOP']):
            with self.assertRaisesRegex(v.Hold,'STOP'):v.budget_gate()
    def test_low_disk_fail_closed(self):
        with patch.object(v,'stop_markers',return_value=[]), \
             patch.object(v,'resources',return_value={'ram_free_gib':10,'disk_free_gib':1,'free_inodes':1000}):
            with self.assertRaisesRegex(v.Hold,'RAM_DISK'):v.budget_gate()
    def test_prior_unresolved_v24_blocks(self):
        with patch.object(v,'read_json',side_effect=lambda p,*x: {'status':'RUNNING_PARTIAL_NOT_ACCEPTED'} if str(p).endswith('NOX_V24_ONEPRINT_NATIVE.json') else None):
            self.assertEqual(v.prior_v24_unknown(),'HOLD_PRIOR_V24_INTENT_UNRESOLVED')
    def test_restart_requires_no_leases(self):
        with patch.object(v,'native_owner',return_value={'active_leases':[{'task_id':'T'}]}):
            with self.assertRaisesRegex(v.Hold,'ACTIVE_NATIVE_LEASES'):v.restart_permission()
    def test_restart_requires_idle_chat(self):
        with patch.object(v,'native_owner',return_value={'active_leases':[],'chat_state':'ACTIVE','chat_idle_stable_pulses':3}):
            with self.assertRaisesRegex(v.Hold,'CHAT_NOT_IDLE'):v.restart_permission()
    def test_stage_time_remaining(self):
        with TemporaryDirectory() as td, \
             patch.object(v,'JOURNAL',Path(td)/'intent.json'), \
             patch.object(v,'REPORT',Path(td)/'receipt.json'), \
             patch.object(v,'budget_gate'):
            report={'stages':[]}
            ok=v.perform_stage('AUTO15_EXISTING',120,report,0)
            self.assertFalse(ok)
            self.assertEqual(report['stages'][-1]['state'],'HOLD_TIME_REMAINING')
    def test_stage_uncertain_no_blind_replay(self):
        with TemporaryDirectory() as td, \
             patch.object(v,'JOURNAL',Path(td)/'intent.json'), \
             patch.object(v,'REPORT',Path(td)/'receipt.json'), \
             patch.object(v,'budget_gate'), \
             patch.object(v,'run',side_effect=v.Hold('HOLD_TIMEOUT_POSSIBLE_EFFECT')), \
             patch.object(v.time,'monotonic',return_value=10):
            report={'stages':[]}
            self.assertFalse(v.perform_stage('AUTO15_EXISTING',50,report,100))
            self.assertEqual(v.read_json(v.JOURNAL)['records']['AUTO15_EXISTING']['state'],'HOLD_UNCERTAIN_EFFECT')
            self.assertFalse(v.perform_stage('AUTO15_EXISTING',50,report,100))
            self.assertEqual(report['stages'][-1]['state'],'HOLD_PRIOR_INTENT_RECONCILIATION_REQUIRED')
    def test_stage_nonzero_marks_possible_effect(self):
        with TemporaryDirectory() as td, \
             patch.object(v,'JOURNAL',Path(td)/'intent.json'), \
             patch.object(v,'REPORT',Path(td)/'receipt.json'), \
             patch.object(v,'budget_gate'), \
             patch.object(v,'run',return_value=SimpleNamespace(returncode=75,stdout=b'hello',stderr=b'x')), \
             patch.object(v.time,'monotonic',return_value=10):
            report={'stages':[]}
            self.assertFalse(v.perform_stage('AUTO15_EXISTING',50,report,100))
            self.assertEqual(v.read_json(v.JOURNAL)['records']['AUTO15_EXISTING']['state'],'HOLD_NONZERO_POSSIBLE_EFFECT')
    def test_stage_rc0_source_only_not_acceptance(self):
        with TemporaryDirectory() as td, \
             patch.object(v,'JOURNAL',Path(td)/'intent.json'), \
             patch.object(v,'REPORT',Path(td)/'receipt.json'), \
             patch.object(v,'budget_gate'), \
             patch.object(v,'run',return_value=SimpleNamespace(returncode=0,stdout=b'',stderr=b'')), \
             patch.object(v.time,'monotonic',return_value=10):
            report={'stages':[]}
            self.assertTrue(v.perform_stage('AUTO15_EXISTING',50,report,100))
            self.assertEqual(v.read_json(v.JOURNAL)['records']['AUTO15_EXISTING']['state'],'DONE_RC0')
    def test_stage_done_attest_skip(self):
        with TemporaryDirectory() as td, \
             patch.object(v,'JOURNAL',Path(td)/'intent.json'), \
             patch.object(v,'REPORT',Path(td)/'receipt.json'), \
             patch.object(v,'stage_proven',return_value=True), \
             patch.object(v,'run') as r:
            v.atomic_json(v.JOURNAL,{'schema':v.SCHEMA,'records':{'AUTO15_EXISTING':{'state':'DONE_RC0'}}})
            report={'stages':[]}
            self.assertTrue(v.perform_stage('AUTO15_EXISTING',50,report,100))
            self.assertEqual(report['stages'][-1]['state'],'EXISTING_EFFECT_REATTESTED')
            r.assert_not_called()
    def test_drive_readback_proves_exact_bytes(self):
        with TemporaryDirectory() as td, patch.object(v,'REPORTS',Path(td)):
            captured={}
            def fake_run(cmd,*a,**kw):
                if 'copyto' in cmd:
                    captured['raw']=Path(cmd[2]).read_bytes()
                    return SimpleNamespace(returncode=0,stdout=b'',stderr=b'')
                return SimpleNamespace(returncode=0,stdout=captured['raw'],stderr=b'')
            with patch.object(v,'run',side_effect=fake_run):
                d={'run_id':'aa12cc','status':'HOLD','source':{'self_git_blob':'a'*40},'stages':[]}
                result=v.deliver(d,'FINAL',{'remote':'private','conf':'/tmp/rclone.conf'})
                self.assertEqual(result['state'],'REMOTE_READBACK_VERIFIED')
                self.assertIn(b'no_private_queue_or_memory_data',captured['raw'])
    def test_drive_mismatched_readback_holds(self):
        with TemporaryDirectory() as td, patch.object(v,'REPORTS',Path(td)), \
             patch.object(v,'run',side_effect=[SimpleNamespace(returncode=0,stdout=b'',stderr=b''),SimpleNamespace(returncode=0,stdout=b'false',stderr=b'')]):
            d={'run_id':'aa12cc','status':'HOLD','source':{'self_git_blob':'a'*40},'stages':[]}
            self.assertEqual(v.deliver(d,'FINAL',{'remote':'private','conf':'/tmp/rclone.conf'})['state'],'HOLD_DRIVE_READBACK_MISMATCH')
    def test_no_v23_without_remote(self):
        with TemporaryDirectory() as td,patch.object(v,'PASSPORT',Path(td)/'none'):
            with self.assertRaisesRegex(v.Hold,'NO_APPROVED_REMOTE'):v.download_v23(None)
    def test_passport_real_bytes_match(self):
        p=SRC.with_name('NOX_HELION_ONECANON_V23_PRINT.py')
        if p.exists():
            with patch.object(v,'PASSPORT',p):
                self.assertEqual(v.download_v23(None)['state'],'ALREADY_SHA_VERIFIED')
    def test_full_restart_is_rejected(self):
        self.assertEqual(v.main(['--full-restart']),75)

if __name__=='__main__':unittest.main(verbosity=2)
