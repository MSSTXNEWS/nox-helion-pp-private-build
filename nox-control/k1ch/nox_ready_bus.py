#!/usr/bin/env python3
"""nox_ready: bus service over the downloaded-code index. Read-only: never installs or runs anything.
EVENT ready.stats {} | ready.find {q, type?, n?}  ->  EVENT ready.result"""
import csv, os, sys, collections
sys.path.insert(0, "/workspace/nox/accel")
from nox_codec import bus, codec
NAME = "nox_ready"
IDX = "/workspace/nox/ready/INSTALL.tsv"
SRC = "service:" + NAME
cache = {"mt": 0, "rows": []}

def rows():
    mt = os.path.getmtime(IDX)
    if mt != cache["mt"]:
        with open(IDX, encoding="utf-8", errors="replace") as f:
            cache["rows"] = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
        cache["mt"] = mt
    return cache["rows"]

def reply(data):
    return codec.make("EVENT", {"name": "ready.result", "data": data}, src=SRC)

def handle(rec):
    b = rec.get("body") or {}
    d = b.get("data") or {}
    r = rows()
    if b.get("name") == "ready.find":
        words = str(d.get("q", "")).lower().split()
        hit = [x for x in r
               if all(w in (x["repo"] + " " + x["category"]).lower() for w in words)
               and (not d.get("type") or x["type"] == d["type"])]
        n = max(1, min(int(d.get("n", 20)), 100))
        return reply({"total": len(hit), "items": [[x["repo"], x["type"], x["license"]] for x in hit[:n]]})
    return reply({"total": len(r), "types": dict(collections.Counter(x["type"] for x in r))})

if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        for name, data in (("ready.stats", {}), ("ready.find", {"q": "aider", "n": 3})):
            print(bus.call(NAME, codec.make("EVENT", {"name": name, "data": data}, src="owner:cli"))["body"]["data"])
    else:
        bus.serve(NAME, handle)
