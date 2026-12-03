# -*- coding: utf-8 -*-
"""#22 Инфраструктура обучения/ночного поглощения (канон §6). ОБУЧЕНИЕ НЕ ВКЛЮЧАЕТСЯ: всё тяжёлое под гейтом state/TRAIN_OK, который этот код НЕ создаёт.
Конвейер run_pipeline(): teacher -> дистилляция (SFT-набор) -> LoRA-адаптер -> ворота капсулы (душа>=0.90, ядро>=0.85) -> sha в Genesis Ledger -> удаление отработанного учителя (манифест для ре-докачки).
Без TRAIN_OK: collect()/report()/readiness() (чтение, копии с sha) и dpo_prepare() (только данные) работают; run_night/run_pipeline/dpo_run -> GATED.
Внешние исполнители подключаются командами env: NOX_LORA_CMD (обучение LoRA, получает {sft} {out}), NOX_EVAL_CMD (оценка, пишет JSON {soul,core} в {out}/eval.json), NOX_DPO_CMD ({pairs} {out}). Нет команды -> HOLD, не выдумываем."""
import glob, hashlib, json, os, shutil, subprocess, sys, time
import common
from common import ROOT, STATE, train_ok, hold
SRC = [STATE + "/razum_traces", STATE + "/studii_traces"]; DST = STATE + "/train_corpus"
SOUL_MIN, CORE_MIN = 0.90, 0.85
def _p(*a): return os.path.join(common.STATE, *a)
def _sha(path, n=64):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()[:n]
def collect():
    day = time.strftime("%F"); out = f"{common.STATE}/train_corpus/{day}"; os.makedirs(out, exist_ok=True); n = 0; idx = []
    for d in [common.STATE + "/razum_traces", common.STATE + "/studii_traces"]:
        for f in glob.glob(d + "/*.jsonl"):
            t = f"{out}/{os.path.basename(os.path.dirname(f))}__{os.path.basename(f)}"
            shutil.copyfile(f, t); h = _sha(t, 16)
            lines = sum(1 for _ in open(t, encoding="utf-8")); n += lines; idx.append(dict(file=t, sha=h, lines=lines))
    json.dump(dict(day=day, files=idx, total_sha=hashlib.sha256("".join(sorted(i["sha"] for i in idx)).encode()).hexdigest()[:16], gate="GATED" if not train_ok() else "OPEN"), open(out + "/MANIFEST.json", "w"), ensure_ascii=False, indent=1)
    return dict(day=day, files=len(idx), examples=n)
def report():
    r = dict(train_gate="OPEN" if train_ok() else "CLOSED (state/TRAIN_OK нет — обучение не запускается)")
    r["traces"] = {os.path.basename(d): sum(sum(1 for _ in open(f, encoding="utf-8")) for f in glob.glob(d + "/*.jsonl")) for d in [common.STATE + "/razum_traces", common.STATE + "/studii_traces"] if os.path.isdir(d)}
    return r
def ready(min_examples=500):
    c = sum(report()["traces"].values()); return train_ok() and c >= min_examples

# ---- 1. teacher ----
def teachers():
    """state/train/teachers.json: [{name, path, repo, role}] — кто учитель сейчас. Нет файла -> []."""
    try: return json.load(open(_p("train", "teachers.json")))
    except Exception: return []
def pick_teacher():
    for t in teachers():
        if t.get("path") and os.path.exists(t["path"]): return t
    return None

# ---- 2. дистилляция: SFT-набор из трасс ----
def build_sft(out_dir):
    """Из собранного корпуса -> sft.jsonl {prompt, response}. Берутся записи, где есть пара user/reply или brief/text; дубликаты по sha отбрасываются."""
    os.makedirs(out_dir, exist_ok=True); seen = set(); n = 0; p = out_dir + "/sft.jsonl"
    days = sorted(glob.glob(common.STATE + "/train_corpus/*/")); files = glob.glob(days[-1] + "*.jsonl") if days else []
    with open(p, "w", encoding="utf-8") as o:
        for f in files:
            for line in open(f, encoding="utf-8"):
                try: r = json.loads(line)
                except Exception: continue
                q = r.get("user") or r.get("brief") or r.get("prompt"); a = r.get("reply") or r.get("text") or r.get("response")
                if not (isinstance(q, str) and isinstance(a, str) and q.strip() and a.strip()): continue
                k = hashlib.sha256((q + "\0" + a).encode()).hexdigest()
                if k in seen: continue
                seen.add(k); n += 1; o.write(json.dumps(dict(prompt=q, response=a), ensure_ascii=False) + "\n")
    return dict(path=p, examples=n, sha=_sha(p, 16))

# ---- 3. LoRA ----
def _cmd(var, **kw):
    c = os.environ.get(var)
    if not c: return None
    for k, v in kw.items(): c = c.replace("{%s}" % k, v)
    r = subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=86400); return r.returncode == 0, (r.stdout + r.stderr)[-600:]
def train_lora(sft, out_dir):
    os.makedirs(out_dir, exist_ok=True); r = _cmd("NOX_LORA_CMD", sft=sft["path"], out=out_dir)
    if r is None: return hold("NOX_LORA_CMD не задан (исполнитель LoRA не подключён)")
    if not r[0]: return hold("LoRA-обучение упало: " + r[1])
    ad = sorted(glob.glob(out_dir + "/*.safetensors") + glob.glob(out_dir + "/adapter*"))
    return dict(status="OK", adapter=ad[0], sha=_sha(ad[0])) if ad and os.path.isfile(ad[0]) else hold("LoRA: адаптер не найден в " + out_dir)

# ---- 4. ворота капсулы ----
def capsule_gate(out_dir):
    """Оценка адаптера: eval.json {soul, core}. Пропуск только если душа>=0.90 И ядро>=0.85. Нет оценки -> HOLD (не пускаем)."""
    r = _cmd("NOX_EVAL_CMD", out=out_dir)
    if r is None: return hold("NOX_EVAL_CMD не задан — ворота не проверены, адаптер НЕ пускается")
    try: e = json.load(open(out_dir + "/eval.json")); soul, core = float(e["soul"]), float(e["core"])
    except Exception: return hold("нет/битый eval.json — адаптер НЕ пускается")
    ok = soul >= SOUL_MIN and core >= CORE_MIN
    return dict(status="PASS" if ok else "FAIL", soul=soul, core=core, need=dict(soul=SOUL_MIN, core=CORE_MIN))

# ---- 5. Genesis Ledger ----
def ledger_append(rec):
    """Append-only цепочка: у записи sha = sha256(prev_sha + json(rec)). Ничего не перезаписывается."""
    p = _p("genesis_ledger.jsonl"); os.makedirs(common.STATE, exist_ok=True); prev = "GENESIS"
    if os.path.exists(p):
        ls = [l for l in open(p, encoding="utf-8").read().splitlines() if l.strip()]
        if ls: prev = json.loads(ls[-1])["sha"]
    body = dict(rec, prev=prev, ts=time.time()); body["sha"] = hashlib.sha256((prev + json.dumps(rec, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
    with open(p, "a", encoding="utf-8") as f: f.write(json.dumps(body, ensure_ascii=False) + "\n")
    return body["sha"]
def ledger_verify():
    p = _p("genesis_ledger.jsonl"); prev = "GENESIS"
    if not os.path.exists(p): return dict(ok=True, n=0)
    n = 0
    for l in open(p, encoding="utf-8"):
        if not l.strip(): continue
        b = json.loads(l); rec = {k: v for k, v in b.items() if k not in ("prev", "sha", "ts")}
        if b["prev"] != prev or b["sha"] != hashlib.sha256((prev + json.dumps(rec, sort_keys=True, ensure_ascii=False)).encode()).hexdigest(): return dict(ok=False, n=n)
        prev = b["sha"]; n += 1
    return dict(ok=True, n=n)

# ---- 6. удаление отработанного учителя ----
def retire_teacher(t, ledger_sha):
    """Только после PASS ворот и записи в ledger. Сначала манифест ре-докачки (repo, файл, размер, sha256), проверка что он записан, потом удаление. Только внутри ROOT/models."""
    p = t.get("path") or ""; models = os.path.realpath(ROOT + "/models") + os.sep
    if not ledger_sha: return hold("нет записи в Genesis Ledger — учителя не удаляем")
    rp = os.path.realpath(p)
    if not (rp + os.sep).startswith(models) or rp + os.sep == models: return hold("учитель вне ROOT/models — не удаляем: " + p)
    files = [rp] if os.path.isfile(rp) else [f for f in glob.glob(rp + "/**/*", recursive=True) if os.path.isfile(f)]
    if not files: return hold("учитель отсутствует на диске: " + p)
    man = dict(name=t.get("name"), repo=t.get("repo"), path=p, ledger=ledger_sha, ts=time.time(), files=[dict(file=f, size=os.path.getsize(f), sha256=_sha(f)) for f in files])
    os.makedirs(_p("train", "teacher_manifests"), exist_ok=True); mp = _p("train", "teacher_manifests", "%s.manifest.json" % (t.get("name") or "teacher"))
    json.dump(man, open(mp, "w"), ensure_ascii=False, indent=1)
    try: assert len(json.load(open(mp))["files"]) == len(files)
    except Exception: return hold("манифест не записался — не удаляем")
    open(_p("reDL_manifest.txt"), "a").write("".join("%s %s sha=%s\n" % (t.get("repo", ""), f["file"], f["sha256"][:16]) for f in man["files"]))
    shutil.rmtree(rp) if os.path.isdir(rp) else os.remove(rp)
    return dict(status="OK", removed=p, manifest=mp, files=len(files))

# ---- полный конвейер ----
def run_pipeline(min_examples=500):
    if not train_ok(): return dict(status="GATED", reason="нет state/TRAIN_OK")
    st = []; day = time.strftime("%F-%H%M"); wd = _p("train", day)
    c = collect(); st.append(("collect", c))
    if c["examples"] < min_examples: return dict(status="HOLD", reason="мало примеров %d<%d" % (c["examples"], min_examples), stages=st)
    t = pick_teacher()
    if not t: return dict(status="HOLD", reason="нет учителя (state/train/teachers.json)", stages=st)
    st.append(("teacher", t.get("name"))); sft = build_sft(wd); st.append(("distill", sft))
    ad = train_lora(sft, wd + "/lora"); st.append(("lora", ad))
    if ad.get("status") != "OK": return dict(status="HOLD", reason=ad["reason"], stages=st)
    g = capsule_gate(wd + "/lora"); st.append(("capsule_gate", g))
    if g["status"] != "PASS": return dict(status="REJECTED" if g["status"] == "FAIL" else "HOLD", stages=st, reason=g.get("reason", "ворота капсулы не пройдены (адаптер не принят, учитель сохранён)"))
    sha = ledger_append(dict(kind="adapter", adapter_sha=ad["sha"], sft_sha=sft["sha"], teacher=t.get("name"), soul=g["soul"], core=g["core"])); st.append(("ledger", sha))
    r = retire_teacher(t, sha); st.append(("retire_teacher", r))
    return dict(status="DONE", ledger=sha, stages=st)
def run_night():
    """Ночной цикл под гейтом: конвейер NOX; legacy-поглощение deploy/night_absorb.py вызывается только если конвейер не настроен (HOLD по исполнителям)."""
    if not train_ok(): return dict(status="GATED", reason="нет state/TRAIN_OK")
    r = run_pipeline()
    if r["status"] == "DONE": return dict(status="RAN", pipeline=r)
    legacy = ROOT + "/deploy/night_absorb.py"
    if os.path.exists(legacy):
        o = subprocess.run([sys.executable, legacy], capture_output=True, text=True, timeout=86400); return dict(status="RAN", pipeline=r, out=o.stdout[-1500:])
    return dict(status="RAN", pipeline=r)

# ---- DPO из 👍/👎 ----
FEEDBACK = "feedback.jsonl"   # {prompt, reply, vote: "up"|"down"|"👍"|"👎"}
def _vote(v): return "up" if str(v).lower() in ("up", "👍", "+1", "1", "like") else "down" if str(v).lower() in ("down", "👎", "-1", "0", "dislike") else None
def dpo_prepare(out=None):
    """Данные для DPO: пары (prompt, chosen=👍, rejected=👎) по одному prompt. Только подготовка файла — не обучение; работает и без TRAIN_OK."""
    p = _p(FEEDBACK); by = {}
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            try: r = json.loads(l)
            except Exception: continue
            v = _vote(r.get("vote")); q, a = r.get("prompt"), r.get("reply")
            if v and isinstance(q, str) and isinstance(a, str): by.setdefault(q, {"up": [], "down": []})[v].append(a)
    pairs = [dict(prompt=q, chosen=u, rejected=d) for q, v in by.items() for u in v["up"][:3] for d in v["down"][:3]]
    out = out or _p("train", "dpo_pairs.jsonl"); os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for x in pairs: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return dict(pairs=len(pairs), prompts=len(by), path=out)
def dpo_run(min_pairs=200):
    """Запуск DPO — только под TRAIN_OK. Результат идёт через те же ворота капсулы и ledger (адаптер без ворот не принимается)."""
    if not train_ok(): return dict(status="GATED", reason="нет state/TRAIN_OK", prepared=dpo_prepare())
    d = dpo_prepare()
    if d["pairs"] < min_pairs: return dict(status="HOLD", reason="пар %d<%d" % (d["pairs"], min_pairs), prepared=d)
    out = _p("train", "dpo-" + time.strftime("%F-%H%M")); os.makedirs(out, exist_ok=True); r = _cmd("NOX_DPO_CMD", pairs=d["path"], out=out)
    if r is None: return hold("NOX_DPO_CMD не задан", prepared=d)
    if not r[0]: return hold("DPO упал: " + r[1])
    g = capsule_gate(out)
    if g["status"] != "PASS": return dict(status="REJECTED" if g["status"] == "FAIL" else "HOLD", gate=g)
    ad = sorted(glob.glob(out + "/*.safetensors") + glob.glob(out + "/adapter*"))
    return dict(status="DONE", ledger=ledger_append(dict(kind="dpo_adapter", adapter_sha=_sha(ad[0]) if ad else None, pairs=d["pairs"], soul=g["soul"], core=g["core"])))

def readiness():
    """Что готово, что ждёт TRAIN_OK (для slot8). Ничего не запускает."""
    ex = report()
    return dict(gate=ex["train_gate"], traces=ex["traces"], teacher=(pick_teacher() or {}).get("name"), teachers_listed=len(teachers()),
                executors=dict(lora=bool(os.environ.get("NOX_LORA_CMD")), eval=bool(os.environ.get("NOX_EVAL_CMD")), dpo=bool(os.environ.get("NOX_DPO_CMD"))),
                dpo_pairs=dpo_prepare()["pairs"], ledger=ledger_verify(), gates=dict(soul=SOUL_MIN, core=CORE_MIN),
                ready_to_run=True if train_ok() else False,
                pending=["state/TRAIN_OK (владелец)"] + [("исполнитель %s (env NOX_%s_CMD)" % (k, k.upper())) for k, v in dict(lora=1, eval=1).items() if not os.environ.get("NOX_%s_CMD" % k.upper())] + ([] if teachers() else ["state/train/teachers.json"]))
if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "report"
    print(json.dumps(collect() if c == "collect" else run_night() if c == "night" else dpo_prepare() if c == "dpo-prepare" else dpo_run() if c == "dpo" else readiness() if c == "readiness" else report(), ensure_ascii=False, indent=1))
