import importlib.util
import json
import pathlib
import tempfile
import unittest
from unittest import mock

FILE=pathlib.Path(__file__).resolve().parents[1]/'nox_k1_megapatch_auto15_v13_3.py'
spec=importlib.util.spec_from_file_location('nox_v133',FILE)
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)

class FakeFleet:
    class Hold(RuntimeError): pass
    def __init__(self):self.installs=0
    def monitor_sample(self):
        return {'physical_worker_pids_verified':15,
          'physically_running_native_gated_workers':15,
          'owner_started_task_ids_from_local_heartbeats':0,
          'worker_states':[{'role':f'{i:02d}','pid':6000+i} for i in range(1,16)]}
    def install(self):
        self.installs+=1
        return {'status':'15_NATIVE_GATED_WORKER_PIDS_VERIFIED'}
    def valid_owner(self):
        return type('Port',(),{'read_attested_snapshot':lambda self: valid_owner()})()

def valid_owner(**changes):
    d={'schema':'nox.owner-auto15.v12','native_attested':True,
       'queue_is_incumbent':True,'owner_cas_healthy':True,
       'stop_healthy':True,'s03_healthy':True,'combank_healthy':True,
       'stop_active':False,'sample_age_s':2,'chat_state':'IDLE',
       'chat_idle_stable_pulses':3,'active_leases':[],
       'owner_epoch':1,'stop_epoch':1,'queue_revision':1}
    d.update(changes);return d

class Tests(unittest.TestCase):
    def test_selftest(self):self.assertEqual(M.selftest()['K1'],'NOT_PROBED')
    def test_pins_are_git40(self):self.assertEqual(len(M.PINNED),3)
    def test_poll_not_restarted(self):self.assertNotIn('nox_control_poll',M.SERVICES)
    def test_s03_not_restarted(self):self.assertNotIn('nox_s03',M.SERVICES)
    def test_no_host_restart(self):self.assertEqual(len(M.SERVICES),5)
    def test_receipt_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(M,'REPORTS',pathlib.Path(d)), mock.patch.object(M,'RECEIPT',pathlib.Path(d)/'r.json'):
                M.write_receipt({'value':'ok'})
                self.assertEqual(json.loads((pathlib.Path(d)/'r.json').read_text())['value'],'ok')
    def test_15_distinct_pids(self):self.assertEqual(M.fleet_summary(FakeFleet())['physical_worker_pids_verified'],15)
    def test_14_is_not_15(self):
        f=FakeFleet();f.monitor_sample=lambda:dict(FakeFleet().monitor_sample(),physical_worker_pids_verified=14)
        with self.assertRaisesRegex(M.Hold,'15_PHYSICAL'):M.fleet_summary(f)
    def test_pid_duplicate_fails(self):
        f=FakeFleet();z=f.monitor_sample();z['worker_states'][0]['pid']=z['worker_states'][1]['pid'];f.monitor_sample=lambda:z
        with self.assertRaisesRegex(M.Hold,'DUPLICATE'):M.fleet_summary(f)
    def test_owner_valid(self):self.assertEqual(M.validated_owner_snapshot(FakeFleet())['active_leases'],0)
    def test_owner_not_attested(self):
        f=FakeFleet();f.valid_owner=lambda: (_ for _ in ()).throw(f.Hold('not bound'))
        with self.assertRaisesRegex(M.Hold,'OWNER_NOT_ATTESTED'):M.validated_owner_snapshot(f)
    def test_owner_not_idle(self):
        f=FakeFleet();f.valid_owner=lambda:type('P',(),{'read_attested_snapshot':lambda self: valid_owner(chat_state='BUSY')})()
        with self.assertRaisesRegex(M.Hold,'CHAT_NOT_IDLE'):M.validated_owner_snapshot(f)
    def test_owner_stop_active(self):
        f=FakeFleet();f.valid_owner=lambda:type('P',(),{'read_attested_snapshot':lambda self: valid_owner(stop_active=True)})()
        with self.assertRaisesRegex(M.Hold,'STOP'):M.validated_owner_snapshot(f)
    def test_owner_active_task_held(self):
        f=FakeFleet();f.valid_owner=lambda:type('P',(),{'read_attested_snapshot':lambda self: valid_owner(active_leases=[{'task_id':'T1'}])})()
        with self.assertRaisesRegex(M.Hold,'ACTIVE_NATIVE_LEASES'):M.validated_owner_snapshot(f)
    def test_owner_stale(self):
        f=FakeFleet();f.valid_owner=lambda:type('P',(),{'read_attested_snapshot':lambda self: valid_owner(sample_age_s=999)})()
        with self.assertRaisesRegex(M.Hold,'STALE'):M.validated_owner_snapshot(f)
    def test_owner_epoch_zero(self):
        f=FakeFleet();f.valid_owner=lambda:type('P',(),{'read_attested_snapshot':lambda self: valid_owner(owner_epoch=0)})()
        with self.assertRaisesRegex(M.Hold,'EPOCH'):M.validated_owner_snapshot(f)
    def test_stop_file_check(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(M,'STATE',pathlib.Path(d)):
                M.stop_check();(pathlib.Path(d)/'STOP').write_text('1')
                with self.assertRaisesRegex(M.Hold,'STOP_ACTIVE'):M.stop_check()
    def test_mocked_apply_full_path(self):
        with tempfile.TemporaryDirectory() as d:
            f=FakeFleet();captured=[]
            with mock.patch.object(M,'REPORTS',pathlib.Path(d)), mock.patch.object(M,'RECEIPT',pathlib.Path(d)/'receipt.json'),\
                 mock.patch.object(M,'stop_check'),mock.patch.object(M,'pin_sources',return_value={'x':'y'}),\
                 mock.patch.object(M,'resource_preflight',return_value={'free_disk_gib':10}),\
                 mock.patch.object(M,'supervisor',return_value={'mock':'RUNNING'}),\
                 mock.patch.object(M,'load_existing_fleet',return_value=f),\
                 mock.patch.object(M,'guarded_core_restart',side_effect=lambda f,r:captured.append('restart') or True):
                rc=M.apply();receipt=json.loads((pathlib.Path(d)/'receipt.json').read_text())
                self.assertEqual(rc,0);self.assertEqual(receipt['worker_pids_verified'],15)
                self.assertTrue(receipt['system_restarted']);self.assertFalse(receipt['native_combank_accepted']);self.assertEqual(captured,['restart'])
    def test_mocked_apply_held_restart_not_fake_success(self):
        with tempfile.TemporaryDirectory() as d:
            f=FakeFleet()
            with mock.patch.object(M,'REPORTS',pathlib.Path(d)), mock.patch.object(M,'RECEIPT',pathlib.Path(d)/'receipt.json'),\
                 mock.patch.object(M,'stop_check'),mock.patch.object(M,'pin_sources',return_value={'x':'y'}),\
                 mock.patch.object(M,'resource_preflight',return_value={'free_disk_gib':10}),\
                 mock.patch.object(M,'supervisor',return_value={'mock':'RUNNING'}),\
                 mock.patch.object(M,'load_existing_fleet',return_value=f),\
                 mock.patch.object(M,'guarded_core_restart',side_effect=M.Hold('HOLD_NO_OWNER')):
                rc=M.apply();receipt=json.loads((pathlib.Path(d)/'receipt.json').read_text())
                self.assertEqual(rc,75);self.assertEqual(receipt['worker_pids_verified'],15)
                self.assertFalse(receipt['system_restarted']);self.assertFalse(receipt['native_combank_accepted'])
    def test_no_live_actions_in_status(self):
        with mock.patch.object(M,'load_existing_fleet',return_value=FakeFleet()),mock.patch.object(M,'pin_sources',side_effect=AssertionError('unexpected')):
            self.assertEqual(M.status_probe()['state'],'15_PIDS_OBSERVED_NO_COMBANK_INFERENCE')

if __name__=='__main__':unittest.main()
