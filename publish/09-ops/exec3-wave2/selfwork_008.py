"""Read-only validation of the existing NOX night perf report. Never calls NOX."""
import argparse
import json
import math
import statistics
import sys

TASK = "SRV-SELFWORK-008"
MAX_BYTES = 1 << 20


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _number(value):
    return type(value) in (float, int) and 0 <= value <= 86400 and math.isfinite(value)


def validate(report):
    if (type(report) is not dict or report.get("check") != "perf"
            or report.get("ok") is not True
            or type(report.get("expected_runs")) is not int or report["expected_runs"] != 72
            or type(report.get("got_runs")) is not int or report["got_runs"] != 72
            or type(report.get("runs")) is not list or len(report["runs"]) != 72
            or type(report.get("summary")) is not dict or set(report["summary"]) != {"0","1","2","3"}):
        raise ValueError("expected complete 72-run legacy perf report")
    metrics = {}
    for depth in range(4):
        runs = report["runs"][depth * 18:(depth + 1) * 18]
        if any(type(r) is not dict or type(r.get("d")) is not int or r["d"] != depth or
               type(r.get("ok")) is not bool or "err" in r or not _number(r.get("secs"))
               for r in runs):
            raise ValueError("invalid or errored run")
        timings = sorted(r["secs"] for r in runs)
        null_share = round(sum(not r["ok"] for r in runs) / 18, 3)
        peak = timings[-1]
        legacy_middle = timings[9]  # existing probe uses upper-middle, not statistical median
        shown = report["summary"][str(depth)]
        if (type(shown) is not dict or type(shown.get("n")) is not int or shown["n"] != 18
                or not _number(shown.get("null_share")) or shown["null_share"] != null_share
                or not _number(shown.get("median_s")) or shown["median_s"] != legacy_middle
                or not _number(shown.get("p_max_s")) or shown["p_max_s"] != peak):
            raise ValueError("summary mismatch")
        metrics[str(depth)] = {"runs": 18, "null_share": null_share,
                               "median_s": statistics.median(timings), "max_s": peak}
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", help="Existing state/night/perf_baseline.json copy")
    args = parser.parse_args()
    base = {"task": TASK, "scope": "provided_report_only", "live_verified": False}
    try:
        with open(args.report, "rb") as report:
            raw = report.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("oversized report")
        result = validate(json.loads(raw, object_pairs_hook=_unique))
    except (OSError, ValueError, RecursionError):
        print(json.dumps({**base, "status": "HOLD", "reason": "invalid_or_missing_report"}))
        return 2
    print(json.dumps({**base, "status": "REPORT_VALID", "metrics": result}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
