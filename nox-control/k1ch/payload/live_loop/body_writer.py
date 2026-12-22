#!/usr/bin/env python3
"""Пишет body_state.json раз в 5 с. Нагрузкой не управляет. При STOP не пишет (снимок стареет = UNKNOWN)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import body_state
STOPS = ("/run/nox/STOP", "/workspace/nox/STOP", "/workspace/nox/channel/STOP", "/workspace/nox/state/STOP")
while True:
    if not any(os.path.lexists(p) for p in STOPS):
        try: body_state.snapshot()
        except Exception as e: print(repr(e), file=sys.stderr, flush=True)
    time.sleep(5)
