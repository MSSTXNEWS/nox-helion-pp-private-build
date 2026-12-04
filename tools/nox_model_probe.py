#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tools/nox_model_probe.py — harness M2-16 (Лист 4): воспроизводимые fixture-suites с JSON-квитанцией. stdlib.

  python3 tools/nox_model_probe.py --suite v4-critical-path  --profile state/model_profiles/k1_v4.json --output state/eval/c2-01.json
  python3 tools/nox_model_probe.py --suite v4-strata-manifest --profile state/model_profiles/k1_v4.json --output state/eval/c2-02.json
  python3 tools/nox_model_probe.py --suite v4-all --output state/eval/v4-all.json

ЧЕСТНО: это FIXTURE-проверки структуры/контрактов. Живую модель/K1/GPU они НЕ используют: задержка, качество RU/ES, VRAM-peak, prefill reuse = NOT_RUN.
Ничего не качает, не удаляет, не обучает, не меняет живое. Квитанция содержит tree SHA кода (git), чтобы результат был привязан к точной ревизии.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V4 = os.path.join(ROOT, "deploy", "nox_v4")
sys.path.insert(0, V4)
NOT_RUN = {"live_model": "NOT_RUN", "latency": "NOT_RUN", "quality_ru_es": "NOT_RUN", "vram_peak": "NOT_RUN", "prefill_reuse": "NOT_RUN (нужна telemetry бэкенда)"}


def tree_sha():
    try:
        r = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD^{tree}"], capture_output=True, text=True, timeout=10)
        dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain", "--", "deploy", "tools"], capture_output=True, text=True, timeout=10).stdout.strip()
        if r.returncode == 0:
            return dict(tree=r.stdout.strip(), dirty=bool(dirty))
    except (OSError, subprocess.SubprocessError):
        pass
    h = hashlib.sha256()
    for dp, dn, fn in sorted(os.walk(V4)):
        for f in sorted(fn):
            if f.endswith((".py", ".json")):
                h.update(open(os.path.join(dp, f), "rb").read())
    return dict(tree="files:" + h.hexdigest()[:40], dirty=None)


def suite_critical_path(cases_path=None):
    import holder_turn as H
    cases = [
        dict(id="text-simple", request=dict(type="text", text="Объясни кратко, что такое индекс в БД"), legacy=2, expect=dict(path="single_holder", calls=1)),
        dict(id="code-simple", request=dict(type="code", text="Напиши функцию sum_list"), legacy=2, expect=dict(path="single_holder", calls=1)),
        dict(id="doc-simple", request=dict(type="doc", text="Выпиши ключевые пункты из текста"), legacy=1, expect=dict(path="single_holder", calls=1)),
        dict(id="voice-simple", request=dict(type="voice", text="включи свет на кухне"), legacy=0, expect=dict(path="single_holder", calls=1)),
        dict(id="tool-plan", request=dict(type="code", text="найди баг в модуле", tools=["rg"]), legacy=2, expect=dict(path="single_holder", calls=1, stages=["holder_tool_plan"])),
        dict(id="tool-integrate", request=dict(type="code", text="найди баг в модуле", tools=["rg"]), signals=dict(tool_results=True), legacy=2, expect=dict(path="single_holder", calls=1, stages=["holder_integrate"])),
        dict(id="conflict", request=dict(type="text", text="источники противоречат друг другу"), signals=dict(conflict=True), legacy=2, expect=dict(path="single_holder", calls=2, critic=True)),
        dict(id="risk-legal", request=dict(type="text", text="проверь договор и иск"), legacy=3, expect=dict(path="single_holder", calls=2, critic=True)),
        dict(id="owner-council", request=dict(type="text", text="созови совет по этому вопросу"), legacy=3, expect=dict(path="council")),
        dict(id="stop", request=dict(type="stop"), legacy=0, expect=dict(path="mechanical", calls=0)),
        dict(id="deliver-accepted", request=dict(type="deliver_accepted"), legacy=0, expect=dict(path="mechanical", calls=0)),
    ]
    if cases_path and os.path.exists(cases_path):
        cases += [json.loads(l) for l in open(cases_path, encoding="utf-8") if l.strip()]
    rows, fails = [], []
    for c in cases:
        p = H.plan_turn(c["request"], c.get("signals")); cmp_ = H.compare(H.LEGACY[c.get("legacy", 2)], p); ex = c.get("expect", {}); bad = []
        if "path" in ex and p["path"] != ex["path"]: bad.append("path %s != %s" % (p["path"], ex["path"]))
        if "calls" in ex and p["holder_calls"] != ex["calls"]: bad.append("calls %s != %s" % (p["holder_calls"], ex["calls"]))
        if "stages" in ex and p["stages"] != ex["stages"]: bad.append("stages %s" % p["stages"])
        if "critic" in ex and p["critic"] != ex["critic"]: bad.append("critic")
        if p["path"] == "single_holder" and not p["critic"] and any(s in p["stages"] for s in H.AUTOMATIC_STAGES_FORBIDDEN): bad.append("автоматическая стадия")
        rows.append(dict(id=c["id"], plan=dict(path=p["path"], holder_calls=p["holder_calls"], stages=p["stages"], critic=p["critic"]), before_after=cmp_, ok=not bad, bad=bad))
        if bad: fails.append(c["id"])
    simple = [r for r in rows if r["plan"]["path"] == "single_holder" and not r["plan"]["critic"] and len(r["plan"]["stages"]) == 1]
    return dict(status="PASS" if not fails else "FAIL", failed=fails, rows=rows, profile=H.minimal_calls_profile([dict(id=c["id"], request=c["request"], signals=c.get("signals")) for c in cases]),
                aggregate=dict(cases=len(rows), simple_single_holder=len(simple), saved_calls_total=sum(r["before_after"]["saved_calls"] for r in rows), saved_depth_total=sum(r["before_after"]["saved_depth"] for r in rows)),
                note="before = прежняя последовательность стадий smart_chat (статически из кода), НЕ измерение")


def suite_strata_manifest():
    import strata_manifest as S
    m = S.load(); sets = S.disk_sets(m); fails = []
    exp = {"balanced+q4": 34.16, "balanced+q8": 44.40, "ultra+q4": 39.60, "ultra+q8": 49.84}
    if sets != exp: fails.append("disk_sets %s" % sets)
    neg = {"без PLE": dict(pack="ultra", tokenizer_pinned=True), "две PLE": dict(pack="ultra", ple=["q4", "q8"], tokenizer_pinned=True), "два pack": dict(pack=["ultra", "balanced"], ple="q8", tokenizer_pinned=True),
           "vision без projector/probe": dict(pack="ultra", ple="q8", vision=True, tokenizer_pinned=True), "MTP без kernel": dict(pack="ultra", ple="q8", mtp=True, tokenizer_pinned=True),
           "tokenizer другого pack": dict(pack="ultra", ple="q8", tokenizer_pinned=True, tokenizer_from="balanced"), "без tokenizer": dict(pack="ultra", ple="q8")}
    res = {k: S.resolve(v, m)["status"] for k, v in neg.items()}
    for k, st in res.items():
        if st == "COMPLETE": fails.append("негативный случай %r принят" % k)
    ok = S.resolve(dict(pack="ultra", ple="q8", tokenizer_pinned=True), m)
    if ok["status"] != "COMPLETE" or ok["disk_gb_total"] != 49.84 or ok["fit_claim"] is not None: fails.append("ultra+q8 text-only")
    if any(f["role"].startswith("optional") for f in ok["files"]): fails.append("optional в text-only")
    return dict(status="PASS" if not fails else "FAIL", failed=fails, disk_sets=sets, negative=res, text_only=dict(status=ok["status"], disk_gb=ok["disk_gb_total"], categories=ok["categories"]),
                source=m["source"], download=S.download_plan(dict(pack="ultra", ple="q8"), m), sha_status="CARD_CLAIMED_UNVERIFIED (сверить с LFS при загрузке)")


def run_unittest(path, env_extra=None):
    import tempfile
    env = dict(os.environ, NOX_ROOT=tempfile.mkdtemp(prefix="nox_probe_"), **(env_extra or {}))   # свежий корень на каждый прогон: тесты не делят состояние
    r = subprocess.run([sys.executable, path], cwd=os.path.dirname(path), capture_output=True, text=True, timeout=600, env=env)
    out = r.stdout + r.stderr; m = re.search(r"Ran (\d+) tests?", out); ok = re.search(r"^OK", out, re.M) is not None
    return dict(test=os.path.relpath(path, ROOT), rc=r.returncode, tests=int(m.group(1)) if m else None, ok=ok and r.returncode == 0, tail=out.strip().splitlines()[-1][:120] if out.strip() else "")


def suite_all():
    tests = sorted(os.path.join(V4, "tests", f) for f in os.listdir(os.path.join(V4, "tests")) if f.startswith("test_") and f.endswith(".py"))
    tests += [os.path.join(ROOT, "deploy", "studii", "tests", "test_vibe_code.py")]
    rows = [run_unittest(t) for t in tests]
    sw = os.path.join(ROOT, "deploy", "razum", "tests", "test_selfwork.py")
    if os.path.exists(sw):
        rows.append(dict(run_unittest(sw, {"NOX_SELFWORK_V4": "0"}), test="deploy/razum/tests/test_selfwork.py [NOX_SELFWORK_V4=0]"))
        rows.append(dict(run_unittest(sw, {"NOX_SELFWORK_V4": "1"}), test="deploy/razum/tests/test_selfwork.py [NOX_SELFWORK_V4=1]"))
    comp = subprocess.run([sys.executable, "-m", "py_compile"] + [os.path.join(dp, f) for dp, dn, fn in os.walk(V4) for f in fn if f.endswith(".py")] + [os.path.join(ROOT, "deploy", "nox_consolidate_remove.py"), os.path.join(ROOT, "deploy", "razum", "selfwork.py"),
                          os.path.join(ROOT, "deploy", "razum", "smart_chat.py"), os.path.join(ROOT, "deploy", "studii", "vibe_code.py")], capture_output=True, text=True)
    bad = [r["test"] for r in rows if not r["ok"]]
    return dict(status="PASS" if not bad and comp.returncode == 0 else "FAIL", failed=bad, py_compile=dict(rc=comp.returncode, err=comp.stderr[-300:]), tests=rows, total_tests=sum(r["tests"] or 0 for r in rows))


SUITES = {"v4-critical-path": suite_critical_path, "v4-strata-manifest": suite_strata_manifest, "v4-all": suite_all}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0]); ap.add_argument("--suite", required=True, choices=sorted(SUITES)); ap.add_argument("--profile"); ap.add_argument("--output"); ap.add_argument("--cases")
    a = ap.parse_args(argv); t0 = time.time()
    prof = None
    if a.profile:
        try: prof = json.load(open(a.profile, encoding="utf-8"))
        except (OSError, ValueError): prof = None
    res = SUITES[a.suite](a.cases) if a.suite == "v4-critical-path" else SUITES[a.suite]()
    rec = dict(schema="nox.model_probe.receipt.v1", suite=a.suite, ts=time.strftime("%FT%TZ", time.gmtime()), took_s=round(time.time() - t0, 2), code=tree_sha(), profile=dict(path=a.profile, loaded=prof is not None, note="K1-профиль не обязателен для fixture-suites"),
               result=res, live=NOT_RUN, gates=dict(training="OFF", selfwork_applied=False, model_removal="not performed", downloads="not performed"))
    out = json.dumps(rec, ensure_ascii=False, indent=1)
    if a.output:
        os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True); open(a.output, "w", encoding="utf-8").write(out + "\n")
    print(json.dumps(dict(suite=a.suite, status=res["status"], failed=res.get("failed"), output=a.output), ensure_ascii=False))
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
