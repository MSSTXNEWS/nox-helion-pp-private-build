#!/usr/bin/env python3
"""Strict resource predicate for a sealed isolated exercise.

The orchestrator supplies an already-trusted fixture snapshot. A plain bool
cannot authenticate a real source or establish live CHAT60, approval or
production authority. This module has no network, process or K1 operations.
"""
import argparse

GIB = 2 ** 30
FIELD_NAMES = frozenset({
    "ram_free_bytes",
    "vram_free_bytes",
    "idle_seconds",
    "stop",
    "resources_observed",
})


def gate(snapshot: dict) -> bool:
    """Fail closed on names, types, observation flag, STOP and hard floors."""
    if type(snapshot) is not dict:
        return False
    s = snapshot.copy()
    if any(type(k) is not str for k in s) or s.keys() != FIELD_NAMES:
        return False
    if s["stop"] is not False or s["resources_observed"] is not True:
        return False
    for name in ("ram_free_bytes", "vram_free_bytes", "idle_seconds"):
        if type(s[name]) is not int or not 0 <= s[name] <= 2**63 - 1:
            return False
    return (s["ram_free_bytes"] >= 10 * GIB and s["vram_free_bytes"] >= 3 * GIB
            and s["idle_seconds"] >= 60)


def selftest() -> bool:
    yes = dict(ram_free_bytes=10*GIB, vram_free_bytes=3*GIB, idle_seconds=60,
               stop=False, resources_observed=True)
    tasks = [
        (yes, True),
        (dict(yes, ram_free_bytes=10*GIB-1), False),
        (dict(yes, vram_free_bytes=3*GIB-1), False),
        (dict(yes, idle_seconds=59), False),
        (dict(yes, idle_seconds=60.0), False),
        (dict(yes, idle_seconds="60"), False),
        (dict(yes, idle_seconds=True), False),
        (dict(yes, stop=True), False),
        (dict(yes, stop=0), False),
        (dict(yes, stop=None), False),
        (dict(yes, resources_observed=1), False),
        (dict(yes, resources_observed=False), False),
        (dict(yes, legacy_claim="ready"), False),
        ({k:v for k,v in yes.items() if k != "idle_seconds"}, False),
        (None, False),
    ]
    for snapshot, expect in tasks:
        if gate(snapshot) is not expect:
            raise AssertionError("isolated gate fixture unexpectedly passed or held")
    return True


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selftest", action="store_true", required=True)
    p.parse_args()
    selftest()
    print("NOX3_GATE ISOLATED 15 CASES PASS")
