# -*- coding: utf-8 -*-
"""#22 Инфраструктура обучения/ночного поглощения. ОБУЧЕНИЕ НЕ ВКЛЮЧАЕТСЯ: всё под гейтом state/TRAIN_OK, который этот код НЕ создаёт.
collect(): собирает трассы razum/studii в state/train_corpus/<дата>/ (копии с sha, оригиналы не трогает).
report(): сводка объёма; ready(): ворота (TRAIN_OK + минимум примеров). run_night(): только под гейтом -> вызывает deploy/night_absorb.py."""
import glob, hashlib, json, os, shutil, subprocess, sys, time
from common import ROOT, STATE, train_ok
SRC = [STATE + "/razum_traces", STATE + "/studii_traces"]; DST = STATE + "/train_corpus"
def collect():
    day = time.strftime("%F"); out = f"{DST}/{day}"; os.makedirs(out, exist_ok=True); n = 0; idx = []
    for d in SRC:
        for f in glob.glob(d + "/*.jsonl"):
            t = f"{out}/{os.path.basename(os.path.dirname(f))}__{os.path.basename(f)}"
            shutil.copyfile(f, t); h = hashlib.sha256(open(t, "rb").read()).hexdigest()[:16]
            lines = sum(1 for _ in open(t, encoding="utf-8")); n += lines; idx.append(dict(file=t, sha=h, lines=lines))
    json.dump(dict(day=day, files=idx, total_sha=hashlib.sha256("".join(sorted(i["sha"] for i in idx)).encode()).hexdigest()[:16], gate="GATED" if not train_ok() else "OPEN"), open(out + "/MANIFEST.json", "w"), ensure_ascii=False, indent=1)
    return dict(day=day, files=len(idx), examples=n)
def report():
    r = dict(train_gate="OPEN" if train_ok() else "CLOSED (state/TRAIN_OK нет — обучение не запускается)")
    r["traces"] = {os.path.basename(d): sum(sum(1 for _ in open(f, encoding="utf-8")) for f in glob.glob(d + "/*.jsonl")) for d in SRC if os.path.isdir(d)}
    return r
def ready(min_examples=500):
    c = sum(report()["traces"].values()); return train_ok() and c >= min_examples
def run_night():
    if not train_ok(): return dict(status="GATED", reason="нет state/TRAIN_OK")
    collect(); r = subprocess.run([sys.executable, ROOT + "/deploy/night_absorb.py"], capture_output=True, text=True, timeout=86400)
    return dict(status="RAN", out=r.stdout[-1500:])
if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "report"
    print(json.dumps(collect() if c == "collect" else run_night() if c == "night" else report(), ensure_ascii=False, indent=1))
