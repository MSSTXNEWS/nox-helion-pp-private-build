"""Run against the patched pinned tree; no network, K1 or full self-reflect cycle."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
from unittest.mock import patch


def import_at(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main(checkout):
    deploy = checkout / "deploy"
    sentinel_v4common = types.ModuleType("v4common")
    with patch.dict(sys.modules, {"common": None, "self_skill": None, "v4common": sentinel_v4common}):
        sys.path.insert(0, str(deploy / "razum"))
        try:
            reflection = import_at(deploy / "razum/self_reflect.py", "integration_self_reflect")
            capability = import_at(deploy / "nox_v4/capability.py", "integration_capability")
            bank = import_at(deploy / "razum/nox_combank_state.py", "integration_bank")
            with tempfile.TemporaryDirectory() as directory:
                state = Path(directory)
                p = state / "kombank.json"
                p.write_text(json.dumps({"unrelated":{"enabled":True}}), encoding="utf-8")
                reflection.STATE, reflection.KOMBANK = str(state), str(p)
                capability.load_evidence = lambda _root: {
                    ("test-model","code","ru","test-engine"):
                    {"s":1,"f":0,"failures":[],"receipts":["r1"]}
                }
                event = dict(id="evt1", task_id="task1", spec_id="spec1", kind="verified",
                             applies=["test"], excludes=[], cause="test-only",
                             patch_ref="repo:patch", outcome="pass", model_role="checker",
                             runtime_ms=2, cost_micros=0, review_receipt="r:1",
                             evidence=["fixture:test"], supersedes=None)
                with ThreadPoolExecutor(12) as pool:
                    jobs = [pool.submit(reflection.to_kombank, {"note":i}) for i in range(55)]
                    jobs += [pool.submit(capability.sync_kombank, str(state)) for _ in range(10)]
                    jobs += [pool.submit(bank.ingest, p, event, verify=lambda e: e == event)]
                    for f in jobs:
                        f.result(timeout=10)
                data = json.loads(p.read_text(encoding="utf-8"))
                assert data["unrelated"] == {"enabled":True}
                assert len(data["само_осознание"]) == 50
                assert data["компетенции_v4"][0]["successes"] == 1
                assert bank.retrieve(p, ["test"])[0]["id"] == "evt1"
                assert type(data["обновлён"]) is int
                assert (state / "kombank.json.lock").is_file()
                p.write_text("invalid json", encoding="utf-8")
                for writer, argument in ((reflection.to_kombank, {}), (capability.sync_kombank, str(state))):
                    try:
                        writer(argument)
                    except ValueError:
                        assert p.read_text(encoding="utf-8") == "invalid json"
                    else:
                        raise AssertionError("corruption was silently reset")
            print("PASS COMBANK: both pinned real writers, shared lock, 55+10 concurrent writes, independent lesson, corruption preserved")
        finally:
            sys.path.remove(str(deploy / "razum"))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
