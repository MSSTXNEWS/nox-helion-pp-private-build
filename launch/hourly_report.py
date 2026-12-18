#!/usr/bin/env python3
"""Hourly report: appends docs/runlog/RUN_<ts>.md in /workspace/nox/state/runlog/ (pushed by channel/git step) and copies to channel dir for Drive."""
import json, os, sys, time, subprocess
sys.path.insert(0, os.environ.get("NOX_SVC", "/workspace/nox/services"))
from nox_svc.common import *
d = {"ts": iso(), "reserves": reserves(), "stop": stop_active(), "pilot": jload(f"{STATE}/pilot/summary.json"), "panel": (jload(f"{STATE}/self_panel.json") or {}).get("panel"), "tests": (jload(f"{STATE}/self_tests.json") or {}).get("tests"), "k7_k10": jload(f"{STATE}/k7_k10.json"),
     "hb": {n: health(n) for n in ("nox_selfheal", "nox_life", "nox_selfimprove", "nox_advisor_scan", "nox_swap", "nox_absorb", "nox_bus", "nox_pilot")}}
os.makedirs(f"{STATE}/runlog", exist_ok=True); p = f"{STATE}/runlog/RUN_{time.strftime('%Y%m%dT%H%M', time.gmtime())}.json"; atomic_write(p, json.dumps(d, ensure_ascii=False, indent=1))
os.makedirs(f"{ROOT}/channel", exist_ok=True); atomic_write(f"{ROOT}/channel/runlog_latest.json", json.dumps(d, ensure_ascii=False)); print(p)
