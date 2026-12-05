"""Offline-only fixtures; no command is run on K1."""
import contextlib
import io
import pathlib
import tempfile
import unittest
from unittest.mock import patch

from deploy.nox_v4 import k1_passport as passport


class IdentityTests(unittest.TestCase):
    def test_label_is_not_identity(self):
        with patch.object(passport, 'command') as command:
            result = passport.collect('/workspace', 'K1')
        self.assertEqual(result['status'], 'NOT_RUN')
        self.assertNotIn('gpu', result)
        command.assert_not_called()

    def test_wrong_host_does_not_probe_hardware(self):
        with (
            patch.object(passport.platform, 'system', return_value='Linux'),
            patch.object(passport.socket, 'gethostname', return_value='review-host'),
            patch.object(passport, 'command') as command,
        ):
            result = passport.collect('/workspace', 'K1', 'expected-host')
        self.assertEqual(result['reason'], 'target_hostname_mismatch')
        command.assert_not_called()

    def test_unmatched_gpu_does_not_return_other_host_hardware(self):
        with (
            patch.object(passport.platform, 'system', return_value='Linux'),
            patch.object(passport.socket, 'gethostname', return_value='expected-host'),
            patch.object(passport, 'command', return_value={
                'status': 'OBSERVED', 'stdout': '0, Tesla V100, 32768, 0, 32768, 555.5, 0:00'
            }) as command,
        ):
            result = passport.collect('/workspace', 'K1', 'expected-host')
        self.assertEqual(result['status'], 'UNAVAILABLE')
        self.assertNotIn('gpu', result)
        command.assert_called_once_with(passport.GPU_QUERY)

    def test_gpu_requires_exact_name_nominal_size_and_success(self):
        gpu = {'status': 'OBSERVED', 'stdout': '0, Quadro RTX 8000, 49140, 0, 49140, 555.5, 0:00'}
        self.assertTrue(passport.observed_gpu(gpu))
        self.assertFalse(passport.observed_gpu({**gpu, 'status': 'COMMAND_FAILED'}))
        self.assertFalse(passport.observed_gpu({**gpu, 'stdout': gpu['stdout'].replace('49140', '32768')}))
        self.assertFalse(passport.observed_gpu({**gpu, 'stdout': gpu['stdout'].replace('49140', 'unknown')}))


class CollectionTests(unittest.TestCase):
    def test_cgroup_mount_root_and_visible_ancestors_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'nested').mkdir()
            (root / 'cpu.max').write_text('300000 100000\n')
            (root / 'nested' / 'cpu.max').write_text('max 100000\n')
            original = passport.read

            def stub(path, limit=65536):
                if str(path) == '/proc/self/cgroup':
                    return {'value': '0::/delegated/nested\n'}
                if str(path) == '/proc/self/mountinfo':
                    return {'value': f'42 21 0:9 /delegated {root} rw - cgroup2 cgroup rw\n'}
                return original(path, limit)

            with patch.object(passport, 'read', side_effect=stub):
                result = passport.cgroup_v2_snapshot(['cpu.max'])
            self.assertTrue(result['resolved'])
            self.assertEqual(result['groups'][0]['files']['cpu.max']['value'], 'max 100000\n')
            self.assertEqual(result['groups'][1]['files']['cpu.max']['value'], '300000 100000\n')
            self.assertEqual(result['scope'], 'VISIBLE_NAMESPACE_ONLY')
            self.assertEqual(result['effective_budget_status'], 'UNKNOWN_NOT_COMPUTED')

    def test_reads_truncate_output(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / 'data'
            p.write_text('a' * 1000)
            self.assertEqual(passport.read(p, 8), {'status': 'OBSERVED', 'value': 'a' * 8, 'truncated': True})

    def test_non_k1_never_creates_requested_passport_file(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            target = pathlib.Path(tmp) / 'passport.json'
            with patch('sys.argv', ['passport', '--label', 'K1', '--output', str(target)]):
                self.assertEqual(passport.main(), 2)
            self.assertFalse(target.exists())

    def test_confirmed_fixture_never_overwrites_earlier_passport(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            target = pathlib.Path(tmp) / 'passport.json'
            target.write_text('previous evidence')
            with (
                patch('sys.argv', ['passport', '--output', str(target)]),
                patch.object(passport, 'collect', return_value={'status': 'OBSERVED'}),
            ):
                with self.assertRaises(FileExistsError):
                    passport.main()
            self.assertEqual(target.read_text(), 'previous evidence')
