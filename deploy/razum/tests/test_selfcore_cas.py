"""RV12-01-01: stale objects and processes cannot overwrite a committed state.

Only temporary files and spawned local Python processes are used. No NOX
services, model loaders, real state directories or network calls are involved.
"""
import json
import multiprocessing
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from selfcore import Conflict, SelfCore


def _update_from_process(path, name, ready, release, results):
    try:
        core = SelfCore(path)
        expected = core.s["version"]
        ready.put((name, expected))
        if not release.wait(10):
            raise RuntimeError("test start barrier timed out")
        try:
            version = core.update(expected, project=name)
        except Conflict:
            results.put((name, "conflict", core.s["version"]))
        else:
            results.put((name, "accepted", version))
    except Exception as exc:
        results.put((name, "error", repr(exc)))


class SelfCoreCASTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = str(Path(self.directory.name) / "soznanie.json")

    def test_two_stale_instances_have_one_winner_and_preserve_fact(self):
        first, second = SelfCore(self.path), SelfCore(self.path)
        self.assertEqual((first.s["version"], second.s["version"]), (0, 0))
        fact = {"F1": {"v": "corrected fact", "ref": "test://F1"}}
        self.assertEqual(first.update(0, facts=fact), 1)
        state_before = Path(self.path).read_bytes()
        journal_before = Path(self.path + ".journal").read_bytes()

        with self.assertRaises(Conflict):
            second.update(0, identity={"name": "NOX"})

        self.assertEqual(Path(self.path).read_bytes(), state_before)
        self.assertEqual(Path(self.path + ".journal").read_bytes(), journal_before)
        self.assertEqual(second.s["version"], 1)
        # A deliberate retry against the refreshed version keeps others' data.
        self.assertEqual(second.update(1, identity={"name": "NOX"}), 2)
        restored = SelfCore(self.path)
        self.assertEqual(restored.s["facts"], fact)
        self.assertEqual(restored.s["identity"], {"name": "NOX"})
        self.assertEqual(restored.s["version"], 2)

    def test_two_processes_same_expected_version_accept_exactly_one(self):
        ctx = multiprocessing.get_context("spawn")
        ready, results = ctx.Queue(), ctx.Queue()
        release = ctx.Event()
        processes = [
            ctx.Process(target=_update_from_process,
                        args=(self.path, name, ready, release, results))
            for name in ("writer-a", "writer-b")
        ]
        try:
            for process in processes:
                process.start()
            observed = [ready.get(timeout=10) for _ in processes]
            self.assertEqual(sorted(version for _, version in observed), [0, 0])
            release.set()
            outcomes = [results.get(timeout=10) for _ in processes]
            for process in processes:
                process.join(10)
                self.assertEqual(process.exitcode, 0)
            self.assertEqual(sorted(outcome[1] for outcome in outcomes),
                             ["accepted", "conflict"], outcomes)
            winner = next(name for name, result, _ in outcomes if result == "accepted")
            restored = SelfCore(self.path)
            self.assertEqual(restored.s["version"], 1)
            self.assertEqual(restored.s["project"], winner)
            journal = [json.loads(line) for line in
                       Path(self.path + ".journal").read_text().splitlines()]
            self.assertEqual(len(journal), 1)
            self.assertEqual(journal[0]["to"], 1)
        finally:
            release.set()
            for process in processes:
                if process.is_alive():
                    process.terminate()
                if process.pid is not None:
                    process.join(5)
            for queue in (ready, results):
                queue.close()
                queue.join_thread()

    def test_stale_undo_reloads_latest_state_and_keeps_unrelated_updates(self):
        first = SelfCore(self.path)
        fact = {"F1": {"v": "preserve me"}}
        first.update(0, facts=fact)
        stale = SelfCore(self.path)
        first.update(1, project="alpha")
        first.update(2, identity={"name": "NOX"})

        self.assertEqual(stale.undo_last(), 4)

        restored = SelfCore(self.path)
        self.assertEqual(restored.s["version"], 4)
        self.assertEqual(restored.s["facts"], fact)
        self.assertEqual(restored.s["project"], "alpha")
        self.assertEqual(restored.s["identity"], {})


if __name__ == "__main__":
    unittest.main()
