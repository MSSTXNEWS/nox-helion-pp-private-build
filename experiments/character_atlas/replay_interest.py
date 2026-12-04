"""Run real SVG experiments with a deterministic virtual UTC clock; export both outcomes."""
import argparse
import json
from pathlib import Path
import tempfile

import interest_journal as journal


def replay(output):
    t0 = 1767225600
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        journal.grant(root, "atlas-demo", "ATLAS-LABEL-1", approved=True, now=t0)
        runs = [journal.tick(root, now=t0 + i * 86400) for i in range(4)]
        verified = journal.inspect(root, verify=True)
        assert verified["all_receipts_valid"] and runs[-1]["state"] == "verified"
        exports = [journal.export_atlas(root, r["receipt_sha256"], output) for r in (runs[0], runs[-1])]
        return {"virtual_clock": True, "gaps_px": [r["geometry"]["gap_px"] for r in runs],
                "final_state": runs[-1]["state"], "exports": exports}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(replay(args.output), ensure_ascii=False, indent=2))
