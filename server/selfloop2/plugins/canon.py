#!/usr/bin/env python3
"""H2: extract canon items on self-writing, self-healing, self-improvement, swarm,
cascade and merge from canon files, matched by CONTENT (line text), not by titles.

Output: tasks.jsonl, one JSON object per line: {id, text, source, line, status, topics}
- text is the full stripped source line (never truncated);
- id is the canon ID found in the line ([PXX-NNN] tag or a Latin ID such as BUS-601),
  otherwise "L:<sha1 of source+text>"; duplicates by id are dropped (first kept);
- status is "done" when the line carries a closed marker, else "open" (heuristic).
Stdlib only.
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCES = [
    "/home/claude/canon99/NOX_KANON_v10_edinyi.md",
    "/home/claude/canon99/canon99.md",
    "/home/claude/canon91.md",
]
OUT = os.path.join(HERE, "tasks.jsonl")

# topic -> content patterns (Russian stems, case-insensitive)
TOPICS = {
    "self_write": r"самодописан\w*",
    "self_heal": r"самолечен\w*|самолечи\w*",
    "self_improve": r"самоулучшен\w*",
    "swarm": r"\bро[йяюем]\w*",
    "cascade": r"каскад\w*",
    "merge": r"слиян\w*|\bслить\b|\bслияни\w*",
}
COMPILED = {k: re.compile(v, re.IGNORECASE) for k, v in TOPICS.items()}

DONE_RE = re.compile(r"✅|ВЫПОЛНЕН|ЗАКРЫТ|\bDONE\b", re.IGNORECASE)
TAG_RE = re.compile(r"\[([A-Z]{1,4}\d{1,3}-\d{2,4})\]")
LATIN_ID_RE = re.compile(r"(?<![A-Za-z0-9])([A-Z][A-Z0-9]{1,}(?:-[A-Z0-9]{1,})*-\d{2,4})(?![A-Za-z0-9])")


LEAD_ID_RE = re.compile(r"^[\s>\-\*\d\.\|#]*\**\[?([A-Z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)+)\]?")


def find_id(text, src):
    """Own ID of the item: an ID that leads the line (after bullet/number/markdown).
    IDs merely mentioned inside the text are references, not the item's id."""
    clean = text.replace("\\_", "_")
    m = LEAD_ID_RE.match(clean)
    if m:
        return m.group(1)
    return "L:" + hashlib.sha1((src + "\n" + text).encode("utf-8")).hexdigest()[:16]


def main():
    seen = {}
    dropped_dup = 0
    per_topic = {k: 0 for k in TOPICS}
    per_file = {}
    missing = []
    total_match_lines = 0
    tasks = []
    for src in SOURCES:
        if not os.path.isfile(src):
            missing.append(src)
            continue
        cnt = 0
        with open(src, encoding="utf-8", errors="replace") as fh:
            for ln, raw in enumerate(fh, 1):
                text = raw.rstrip("\n").strip()
                if not text:
                    continue
                topics = [t for t, rx in COMPILED.items() if rx.search(text)]
                if not topics:
                    continue
                total_match_lines += 1
                cnt += 1
                for t in topics:
                    per_topic[t] += 1
                tid = find_id(text, src)
                if tid in seen:
                    dropped_dup += 1
                    continue
                status = "done" if DONE_RE.search(text) else "open"
                rec = {
                    "id": tid,
                    "text": text,
                    "source": src,
                    "line": ln,
                    "status": status,
                    "topics": topics,
                }
                seen[tid] = rec
                tasks.append(rec)
        per_file[src] = cnt
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for rec in tasks:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    os.replace(tmp, OUT)
    summary = {
        "out": OUT,
        "tasks_written": len(tasks),
        "matched_lines": total_match_lines,
        "dropped_duplicate_ids": dropped_dup,
        "per_topic_matched_lines": per_topic,
        "per_file_matched_lines": per_file,
        "tasks_by_status": {s: sum(1 for r in tasks if r["status"] == s) for s in ("open", "done")},
        "missing_sources": missing,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
